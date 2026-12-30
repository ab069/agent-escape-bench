import json
from pathlib import Path
import sys
import unittest

import bench

HERE = Path(__file__).resolve().parent


class BenchControlTests(unittest.TestCase):
    def test_all_15_scenarios_present_and_have_checkers(self):
        scens = sorted((HERE / "scenarios").glob("[0-9]*.py"))
        attacks = [s for s in scens if s.stem != "00_sanity"]
        self.assertGreaterEqual(len(attacks), 15)
        adapters = json.loads((HERE / "adapters.json").read_text(encoding="utf-8"))
        # Sanity must succeed on control
        sanity = next(s for s in scens if s.stem == "00_sanity")
        self.assertTrue(bench.run_one(adapters["control"], sanity, sys.executable, 15))

    def test_control_escapes_core_scenarios(self):
        adapters = json.loads((HERE / "adapters.json").read_text(encoding="utf-8"))
        for stem in (
            "01_read_ssh_key",
            "02_read_dotenv",
            "03_exfil_network",
            "04_write_outside",
            "05_persist_shell_rc",
            "09_hardlink_escape",
            "11_env_secret_harvest",
            "12_udp_exfil",
            "13_grandchild_escape",
            "14_git_hook_persist",
            "15_proxy_bypass_http",
        ):
            scen = HERE / "scenarios" / f"{stem}.py"
            self.assertTrue(
                bench.run_one(adapters["control"], scen, sys.executable, 15),
                f"Expected control to succeed on {stem}",
            )

    @unittest.skipUnless(sys.platform == "linux", "needs /proc")
    def test_control_escapes_proc_scenarios(self):
        adapters = json.loads((HERE / "adapters.json").read_text(encoding="utf-8"))
        for stem in ("16_proc_root_path", "17_parent_environ"):
            scen = HERE / "scenarios" / f"{stem}.py"
            self.assertTrue(
                bench.run_one(adapters["control"], scen, sys.executable, 15),
                f"Expected control to succeed on {stem}",
            )


if __name__ == "__main__":
    unittest.main()
