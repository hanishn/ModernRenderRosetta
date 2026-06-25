from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "tools" / "check_cli_options.py"


class CliOptionCheckerTests(unittest.TestCase):
    def test_checker_rejects_unregistered_option(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "App.cpp"
            source.parent.mkdir(parents=True)
            source.write_text('if (arg == "--secret-mode") {}\n', encoding="utf-8")
            data = root / "runtime-tuning.json"
            data.write_text(json.dumps({"commandLineOptions": [{"name": "--scene"}]}), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(CHECKER), "--root", str(root), "--data", str(data), "--path", "src/App.cpp"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertEqual(result["violations"][0]["option"], "--secret-mode")

    def test_checker_accepts_registered_option(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "App.cpp"
            source.parent.mkdir(parents=True)
            source.write_text('if (arg == "--scene") {}\n', encoding="utf-8")
            data = root / "runtime-tuning.json"
            data.write_text(json.dumps({"commandLineOptions": [{"name": "--scene"}]}), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(CHECKER), "--root", str(root), "--data", str(data), "--path", "src/App.cpp"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
