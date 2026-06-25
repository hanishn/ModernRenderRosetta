from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_scenario
import write_scenario_schema


class WriteScenarioSchemaTests(unittest.TestCase):
    def test_check_schema_reference_passes_for_generated_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scenario-schema.md"
            path.write_text(run_scenario.scenario_schema_reference(), encoding="utf-8")

            self.assertEqual(write_scenario_schema.check_schema_reference(path), [])

    def test_check_schema_reference_reports_missing_doc(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            errors = write_scenario_schema.check_schema_reference(Path(temp) / "missing.md")

            self.assertTrue(any("missing schema reference" in error for error in errors))

    def test_check_schema_reference_reports_stale_doc(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scenario-schema.md"
            path.write_text("stale\n", encoding="utf-8")

            errors = write_scenario_schema.check_schema_reference(path)

            self.assertTrue(any("stale" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
