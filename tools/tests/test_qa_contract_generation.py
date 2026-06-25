from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class QaContractGenerationTests(unittest.TestCase):
    def test_generated_outputs_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/qa/generate_qa_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_finding_schema_contains_required_enums(self) -> None:
        schema = json.loads((ROOT / "docs/qa/schema/diagnostic-finding.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]
        self.assertEqual(props["severity"]["enum"], ["blocker", "critical", "major", "minor", "info"])
        self.assertEqual(props["priority"]["enum"], ["P0", "P1", "P2", "P3"])
        self.assertIn("graphics-developer", props["createdBy"]["enum"])
        self.assertIn("render.frame_capture", props["category"]["enum"])

    def test_template_preserves_unknown_with_reason_guidance(self) -> None:
        template = (ROOT / "docs/qa/templates/diagnostic-finding.md").read_text(encoding="utf-8")
        self.assertIn("unknown (reason: diagnosis has not established root cause)", template)
        self.assertIn("Every status change requires timestampUtc", template)


if __name__ == "__main__":
    unittest.main()
