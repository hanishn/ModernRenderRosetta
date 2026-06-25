from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tool_discovery


class ToolDiscoveryTests(unittest.TestCase):
    def test_explicit_existing_path_is_used(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            tool = Path(temp) / "tool.exe"
            tool.write_text("", encoding="utf-8")

            result = tool_discovery.discover_tool(str(tool))

            self.assertEqual(result["path"], str(tool))
            self.assertEqual(result["source"], "explicit")
            self.assertEqual(result["candidates"][0]["source"], "explicit")

    def test_extra_candidate_dir_is_checked_after_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            candidate_dir = Path(temp)
            tool = candidate_dir / "sample-tool.exe"
            tool.write_text("", encoding="utf-8")

            result = tool_discovery.discover_tool("sample-tool", extra_candidate_dirs=[candidate_dir])

            self.assertEqual(result["path"], str(tool))
            self.assertEqual(result["source"], "known-location")
            self.assertTrue(any(candidate["path"] == str(tool) for candidate in result["candidates"]))

    def test_missing_tool_reports_candidates(self) -> None:
        result = tool_discovery.discover_tool("definitely-not-a-vulkan-sample-tool")

        self.assertIsNone(result["path"])
        self.assertIsNone(result["source"])
        self.assertIsInstance(result["candidates"], list)

    def test_windows_sdk_resource_tools_have_known_candidates(self) -> None:
        result = tool_discovery.discover_tool("rc")

        self.assertTrue(any("Windows Kits" in candidate["path"] for candidate in result["candidates"]))


if __name__ == "__main__":
    unittest.main()
