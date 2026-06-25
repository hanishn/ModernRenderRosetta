from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import configure_compile_database


class ConfigureCompileDatabaseTests(unittest.TestCase):
    def test_preset_exists_reads_cmake_presets(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "CMakePresets.json").write_text(
                json.dumps({
                    "version": 6,
                    "configurePresets": [
                        {"name": "ninja-debug-compile-db"},
                    ],
                }),
                encoding="utf-8",
            )

            self.assertTrue(configure_compile_database.preset_exists(root, "ninja-debug-compile-db"))
            self.assertFalse(configure_compile_database.preset_exists(root, "missing"))

    def test_missing_tools_skip_by_default_with_setup_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = configure_compile_database.configure_compile_database(root, "missing")

            self.assertEqual(result["status"], "skipped")
            self.assertTrue(result["reasons"])
            self.assertIn("cmakeDiscovery", result)
            self.assertIn("ninjaDiscovery", result)
            self.assertIn("cxxCompilerDiscovery", result)
            self.assertIn("rcDiscovery", result)
            self.assertIn("mtDiscovery", result)
            self.assertTrue(result["setup"])

    def test_missing_tools_fail_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = configure_compile_database.configure_compile_database(root, "missing", require_tool=True)

            self.assertEqual(result["status"], "fail")
            self.assertIn("cmakeDiscovery", result)
            self.assertIn("ninjaDiscovery", result)
            self.assertIn("cxxCompilerDiscovery", result)
            self.assertIn("rcDiscovery", result)
            self.assertIn("mtDiscovery", result)


if __name__ == "__main__":
    unittest.main()
