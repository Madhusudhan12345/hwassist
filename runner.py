"""Safe, allow-listed, read-only command runner.

The LLM never sees or builds a shell command. It can only pick a tool name,
and every tool maps to a fixed argv list defined here (no shell=True).
"""
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

# name -> fixed argv. This dict IS the allow-list.
ALLOWED = {
    "lscpu_json": ["lscpu", "-J"],
    "free": ["free", "-b"],
    "lsblk_json": ["lsblk", "-J", "-b", "-o", "NAME,TYPE,SIZE,ROTA,TRAN,MODEL"],
    "lspci": ["lspci", "-mm"],
    "dmidecode_memory": ["dmidecode", "-t", "memory"],
    "dmidecode_system": ["dmidecode", "-t", "system", "-t", "baseboard", "-t", "bios"],
}

# Commands that need root to return data.
NEEDS_ROOT = {"dmidecode_memory", "dmidecode_system"}

TIMEOUT_SECONDS = 10


@dataclass
class Result:
    ok: bool
    stdout: str = ""
    error: Optional[str] = None  # missing | needs_root | timeout | failed | unknown_command
    detail: str = ""


def _fixture(name: str) -> Optional[Result]:
    """If HWASSIST_FIXTURES is set, read recorded output instead of running anything.
    Lets you develop and test on a machine that isn't the target laptop."""
    folder = os.environ.get("HWASSIST_FIXTURES")
    if not folder:
        return None
    path = Path(folder) / f"{name}.txt"
    if not path.exists():
        return Result(False, error="missing", detail=f"no fixture {path}")
    return Result(True, stdout=path.read_text(encoding="utf-8"))


def run(name: str) -> Result:
    if name not in ALLOWED:
        return Result(False, error="unknown_command", detail=name)

    fx = _fixture(name)
    if fx is not None:
        return fx

    argv = list(ALLOWED[name])
    if shutil.which(argv[0]) is None:
        return Result(False, error="missing", detail=f"{argv[0]} is not installed")

    if name in NEEDS_ROOT and os.geteuid() != 0:
        # Try passwordless sudo only (-n = never prompt). Otherwise report needs_root.
        argv = ["sudo", "-n"] + argv

    env = {**os.environ, "LC_ALL": "C"}  # stable, English output for parsing
    try:
        p = subprocess.run(
            argv, capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
            env=env, shell=False,
        )
    except subprocess.TimeoutExpired:
        return Result(False, error="timeout", detail=f"{name} timed out")

    if p.returncode != 0:
        if name in NEEDS_ROOT:
            return Result(False, error="needs_root", detail=p.stderr.strip())
        return Result(False, error="failed", detail=p.stderr.strip())
    return Result(True, stdout=p.stdout)