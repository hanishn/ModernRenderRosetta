from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class RuntimeTuningAssemblyTests(unittest.TestCase):
    def test_checked_in_runtime_tuning_is_assembled_from_parts(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/assemble_runtime_tuning.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "pass")

    def test_check_mode_reports_stale_output(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root / "manifest.json"
            part = root / "part.json"
            output = root / "runtime-tuning.json"
            part.write_text(json.dumps({"scenes": ["triangle"]}), encoding="utf-8")
            output.write_text(json.dumps({"$schema": "schema.json", "scenes": ["stale"]}, indent=2) + "\n", encoding="utf-8")
            manifest.write_text(
                json.dumps({
                    "output": "runtime-tuning.json",
                    "rootSchema": "schema.json",
                    "parts": [{"path": "part.json", "keys": ["scenes"]}],
                }),
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "assemble_runtime_tuning.py"),
                    "--manifest",
                    str(manifest),
                    "--output",
                    str(output),
                    "--check",
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(proc.returncode, 1)
            self.assertIn("stale", proc.stdout)


if __name__ == "__main__":
    unittest.main()
