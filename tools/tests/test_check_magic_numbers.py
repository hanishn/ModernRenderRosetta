from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "tools" / "check_magic_numbers.py"


class MagicNumberCheckerTests(unittest.TestCase):
    def test_checker_rejects_unlisted_numeric_literal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "Example.cpp"
            source.parent.mkdir(parents=True)
            source.write_text("float animationSpeed = 0.68f;\n", encoding="utf-8")
            policy = root / "policy.json"
            policy.write_text(json.dumps({"scannedPaths": ["src/Example.cpp"], "allow": []}), encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(CHECKER), "--root", str(root), "--policy", str(policy)],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(proc.returncode, 1)
            result = json.loads(proc.stdout)
            self.assertEqual(result["status"], "fail")
            self.assertEqual(result["violations"][0]["literal"], "0.68f")

    def test_checker_honors_audited_allowlist_rule(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "Adapter.cpp"
            source.parent.mkdir(parents=True)
            source.write_text("return {source.position[0], source.position[1], source.position[2]};\n", encoding="utf-8")
            policy = root / "policy.json"
            policy.write_text(
                json.dumps({
                    "scannedPaths": ["src/Adapter.cpp"],
                    "allow": [{
                        "path": "src/Adapter.cpp",
                        "pattern": "\\[[0-2]\\]",
                        "reason": "Vector component indexing.",
                    }],
                }),
                encoding="utf-8",
            )

            proc = subprocess.run(
                [sys.executable, str(CHECKER), "--root", str(root), "--policy", str(policy)],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
