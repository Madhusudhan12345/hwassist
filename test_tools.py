"""Offline tests. They run against recorded fixtures, so they work on any OS."""
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["HWASSIST_FIXTURES"] = os.path.join(HERE, "fixtures")

import runner  # noqa: E402
import tools  # noqa: E402


class ToolTests(unittest.TestCase):
    def test_cpu(self):
        r = tools.get_cpu_info()
        self.assertTrue(r["ok"])
        self.assertEqual(r["logical_cpus"], 12)
        self.assertIn("i5-12500H", r["model"])

    def test_memory_slots(self):
        r = tools.get_memory_info()
        self.assertTrue(r["ok"])
        self.assertEqual(r["slots"]["total"], 2)
        self.assertEqual(r["slots"]["used"], 1)
        self.assertEqual(r["slots"]["free"], 1)
        self.assertEqual(r["slots"]["max_supported_human"], "64 GB")

    def test_ram_upgrade_is_not_overstated(self):
        # 1 free slot and a 64 GB cap with 16 GB installed must NOT report 48 GB addable.
        s = tools.get_memory_info()["slots"]
        self.assertEqual(s["estimated_max_per_slot_human"], "32 GB")
        self.assertEqual(s["estimated_max_addable_human"], "32 GB")

    def test_disks(self):
        disks = {d["name"]: d for d in tools.get_disk_info()["disks"]}
        self.assertEqual(disks["nvme0n1"]["type"], "NVMe SSD")
        self.assertEqual(disks["sda"]["type"], "HDD (spinning)")
        self.assertEqual(len(disks), 2)  # partitions are not listed

    def test_gpu_excludes_audio(self):
        gpus = tools.get_gpu_info()["gpus"]
        self.assertEqual(len(gpus), 2)
        self.assertTrue(all("Audio" not in g["class"] for g in gpus))

    def test_system_info_hides_serials(self):
        r = tools.get_system_info()
        self.assertTrue(r["ok"])
        self.assertEqual(r["board_product"], "LNVNB161216")
        self.assertEqual(r["bios_version"], "K5CN35WW")
        self.assertNotIn("SN-FAKE", str(r))


class SafetyTests(unittest.TestCase):
    READ_ONLY_BINARIES = {"lscpu", "free", "lsblk", "lspci", "dmidecode"}

    def test_allow_list_is_read_only_binaries(self):
        for name, argv in runner.ALLOWED.items():
            self.assertIn(argv[0], self.READ_ONLY_BINARIES, name)

    def test_unknown_command_rejected(self):
        r = runner.run("rm -rf /")
        self.assertFalse(r.ok)
        self.assertEqual(r.error, "unknown_command")

    def test_missing_data_reports_error_not_guess(self):
        old = os.environ["HWASSIST_FIXTURES"]
        os.environ["HWASSIST_FIXTURES"] = os.path.join(HERE, "no_such_folder")
        try:
            r = tools.get_cpu_info()
            self.assertFalse(r["ok"])
            self.assertIn("hint", r)
        finally:
            os.environ["HWASSIST_FIXTURES"] = old


if __name__ == "__main__":
    unittest.main()