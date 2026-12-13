"""Hardware inspection tools. Each returns structured data, never raw text.

Every tool returns a dict with "ok": True/False. On failure it includes
"error" and "hint" so the assistant can say "I don't know" honestly.
"""
import json
import re
import shlex

from runner import run

UNITS = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}


def human(n):
    if n is None:
        return None
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}".replace(".0 ", " ")
        n /= 1024


def _to_bytes(text):
    m = re.match(r"\s*(\d+)\s*(KB|MB|GB|TB)", text or "", re.I)
    return int(m.group(1)) * UNITS[m.group(2).upper()] if m else None


def _fail(result, what):
    hints = {
        "missing": f"The tool needed for {what} is not installed on this system.",
        "needs_root": f"{what} needs root. Re-run the assistant with sudo to get it.",
        "timeout": f"The command for {what} timed out.",
        "failed": f"The command for {what} failed: {result.detail}",
    }
    return {"ok": False, "error": result.error, "hint": hints.get(result.error, result.detail)}


# ---------- CPU ----------
def get_cpu_info():
    r = run("lscpu_json")
    if not r.ok:
        return _fail(r, "CPU info")
    fields = {f["field"].rstrip(":").strip(): f["data"] for f in json.loads(r.stdout)["lscpu"]}
    return {
        "ok": True,
        "model": fields.get("Model name"),
        "architecture": fields.get("Architecture"),
        "logical_cpus": int(fields["CPU(s)"]) if "CPU(s)" in fields else None,
        "cores_per_socket": fields.get("Core(s) per socket"),
        "threads_per_core": fields.get("Thread(s) per core"),
        "sockets": fields.get("Socket(s)"),
        "max_mhz": fields.get("CPU max MHz"),
    }


# ---------- Memory ----------
def _dmi_blocks(text):
    """Split dmidecode output into (title, {key: value}) blocks."""
    blocks = []
    for block in text.split("\n\n"):
        lines = [l for l in block.splitlines() if l.strip() and not l.startswith("Handle")]
        if not lines:
            continue
        kv = {}
        for l in lines[1:]:
            if ":" in l:
                k, v = l.split(":", 1)
                kv[k.strip()] = v.strip()
        blocks.append((lines[0].strip(), kv))
    return blocks


def _parse_dmidecode_memory(text):
    blocks = _dmi_blocks(text)
    arrays = [kv for title, kv in blocks if title == "Physical Memory Array"]
    devices = [kv for title, kv in blocks if title == "Memory Device"]
    return arrays, devices


def get_memory_info():
    r = run("free")
    if not r.ok:
        return _fail(r, "memory info")
    mem = next(l for l in r.stdout.splitlines() if l.startswith("Mem:")).split()
    out = {
        "ok": True,
        "total_bytes": int(mem[1]),
        "total_human": human(int(mem[1])),
        "available_human": human(int(mem[6])) if len(mem) > 6 else None,
    }

    d = run("dmidecode_memory")
    if not d.ok:
        out["slots"] = None
        out["slots_note"] = _fail(d, "RAM slot and maximum-capacity info")["hint"]
        return out

    arrays, devices = _parse_dmidecode_memory(d.stdout)
    slots = []
    installed_bytes = 0
    for dev in devices:
        size = _to_bytes(dev.get("Size"))
        installed_bytes += size or 0
        slots.append({
            "locator": dev.get("Locator"),
            "installed": size is not None,
            "size_human": human(size) if size else None,
            "type": dev.get("Type") if size else None,
            "speed": dev.get("Speed") if size else None,
        })
    max_bytes = _to_bytes(arrays[0].get("Maximum Capacity")) if arrays else None
    used = sum(1 for s in slots if s["installed"])
    free = len(slots) - used
    per_slot = max_bytes // len(slots) if max_bytes and slots else None
    addable = None
    if max_bytes and per_slot is not None:
        # Most you could add: limited by free slots x per-slot estimate AND by the total cap.
        addable = min(max(max_bytes - installed_bytes, 0), free * per_slot)
    out["slots"] = {
        "total": len(slots),
        "used": used,
        "free": free,
        "max_supported_human": human(max_bytes),
        "estimated_max_per_slot_human": human(per_slot),
        "estimated_max_addable_human": human(addable),
        "upgrade_note": (
            "The system data does not say the largest single module a slot accepts. "
            "estimated_max_per_slot_human and estimated_max_addable_human are estimates, not "
            "system facts. When asked how much RAM can be added, state estimated_max_addable_human "
            "as the most that could be added, labeled as an estimate. Do not subtract installed "
            "memory from the maximum total yourself and present that as what can be added."
        ),
        "devices": slots,
    }
    return out


# ---------- Disks ----------
def get_disk_info():
    r = run("lsblk_json")
    if not r.ok:
        return _fail(r, "disk info")
    disks = []
    for dev in json.loads(r.stdout)["blockdevices"]:
        if dev.get("type") != "disk":
            continue
        name, tran = dev["name"], (dev.get("tran") or "")
        rota = str(dev.get("rota")).lower() in ("1", "true")
        if name.startswith("nvme") or tran == "nvme":
            kind = "NVMe SSD"
        elif rota:
            kind = "HDD (spinning)"
        else:
            kind = "SSD (SATA/other)"
        disks.append({
            "name": name,
            "model": (dev.get("model") or "").strip() or None,
            "size_human": human(int(dev["size"])),
            "type": kind,
            "transport": tran or None,
        })
    return {"ok": True, "disks": disks}


# ---------- GPU ----------
def get_gpu_info():
    r = run("lspci")
    if not r.ok:
        return _fail(r, "GPU info")
    gpus = []
    for line in r.stdout.splitlines():
        parts = shlex.split(line)
        if len(parts) >= 4 and any(k in parts[1] for k in ("VGA", "3D controller", "Display controller")):
            gpus.append({"slot": parts[0], "class": parts[1], "vendor": parts[2], "device": parts[3]})
    return {"ok": True, "gpus": gpus}


# ---------- Motherboard / system / BIOS ----------
def get_system_info():
    r = run("dmidecode_system")
    if not r.ok:
        return _fail(r, "motherboard, system and BIOS info")
    by_title = {title: kv for title, kv in _dmi_blocks(r.stdout)}
    system = by_title.get("System Information", {})
    board = by_title.get("Base Board Information", {})
    bios = by_title.get("BIOS Information", {})
    # Serial numbers and UUIDs are deliberately NOT returned (privacy).
    return {
        "ok": True,
        "system_manufacturer": system.get("Manufacturer"),
        "system_product": system.get("Product Name"),
        "system_version": system.get("Version"),
        "board_manufacturer": board.get("Manufacturer"),
        "board_product": board.get("Product Name"),
        "bios_vendor": bios.get("Vendor"),
        "bios_version": bios.get("Version"),
        "bios_date": bios.get("Release Date"),
    }


# Registry the LLM will see in step 2.
TOOLS = {
    "get_cpu_info": (get_cpu_info, "CPU model, cores, threads, architecture, max frequency."),
    "get_memory_info": (get_memory_info, "Installed RAM, plus slot usage and max supported capacity if available."),
    "get_disk_info": (get_disk_info, "Physical disks: model, size, and whether each is NVMe, SATA SSD or HDD."),
    "get_gpu_info": (get_gpu_info, "Graphics adapters (integrated and discrete)."),
    "get_system_info": (get_system_info, "Laptop model, motherboard model and manufacturer, BIOS vendor, version and date."),
}