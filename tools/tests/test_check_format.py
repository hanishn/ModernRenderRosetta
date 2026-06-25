from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_format


class CheckFormatTests(unittest.TestCase):
    def test_discover_cpp_files_finds_default_source_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "include" / "vksample").mkdir(parents=True)
            (root / "src").mkdir()
            (root / "build").mkdir()
            header = root / "include" / "vksample" / "One.hpp"
            source = root / "src" / "One.cpp"
            generated = root / "build" / "Skip.cpp"
            header.write_text("#pragma once\n", encoding="utf-8")
            source.write_text("int main() { return 0; }\n", encoding="utf-8")
            generated.write_text("int skipped;\n", encoding="utf-8")

            files = check_format.discover_cpp_files(root, [])

            self.assertEqual(files, [header, source])

    def test_missing_tool_skips_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = check_format.check_format(Path(temp), [], clang_format="definitely-not-clang-format")

            self.assertEqual(result["status"], "skipped")
            self.assertEqual(result["filesChecked"], 0)
            self.assertIn("toolDiscovery", result)
            self.assertTrue(any("Install LLVM" in step for step in result["setup"]))

    def test_missing_tool_fails_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = check_format.check_format(Path(temp), [], require_tool=True, clang_format="definitely-not-clang-format")

            self.assertEqual(result["status"], "fail")
            self.assertIn("not found", result["reason"])
            self.assertIn("toolDiscovery", result)
            self.assertTrue(result["setup"])


if __name__ == "__main__":
    unittest.main()
