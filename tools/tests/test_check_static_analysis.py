from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_static_analysis


class CheckStaticAnalysisTests(unittest.TestCase):
    def test_resolve_analysis_files_uses_existing_cpp_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "src" / "App.cpp"
            header = root / "src" / "App.hpp"
            source.parent.mkdir(parents=True)
            source.write_text("int f() { return 1; }\n", encoding="utf-8")
            header.write_text("#pragma once\n", encoding="utf-8")

            files = check_static_analysis.resolve_analysis_files(root, [Path("src/App.cpp"), Path("src/App.hpp"), Path("missing.cpp")])

            self.assertEqual(files, [source])

    def test_missing_tool_and_compile_commands_skip_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = check_static_analysis.check_static_analysis(
                Path(temp),
                "vs2022-debug",
                [],
                clang_tidy="definitely-not-clang-tidy",
            )

            self.assertEqual(result["status"], "skipped")
            self.assertTrue(result["reasons"])
            self.assertIn("toolDiscovery", result)
            self.assertTrue(any("configure_compile_database.py" in step for step in result["setup"]))

    def test_missing_tool_fails_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = check_static_analysis.check_static_analysis(
                Path(temp),
                "vs2022-debug",
                [],
                require_tool=True,
                clang_tidy="definitely-not-clang-tidy",
            )

            self.assertEqual(result["status"], "fail")
            self.assertIn("toolDiscovery", result)
            self.assertTrue(result["setup"])

    def test_missing_compile_commands_fails_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = check_static_analysis.check_static_analysis(
                Path(temp),
                "vs2022-debug",
                [],
                require_compile_commands=True,
                clang_tidy="definitely-not-clang-tidy",
            )

            self.assertEqual(result["status"], "fail")

    def test_old_clang_tidy_skips_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            compile_commands = root / "build" / "preset" / "compile_commands.json"
            compile_commands.parent.mkdir(parents=True)
            compile_commands.write_text("[]\n", encoding="utf-8")
            original_discover = check_static_analysis.tool_discovery.discover_tool
            original_version = check_static_analysis.clang_tidy_version
            try:
                check_static_analysis.tool_discovery.discover_tool = lambda _tool: {
                    "requested": "clang-tidy",
                    "path": "C:/LLVM/bin/clang-tidy.exe",
                    "source": "test",
                    "candidates": [],
                }
                check_static_analysis.clang_tidy_version = lambda _tool: {
                    "returncode": 0,
                    "major": 11,
                    "text": ["LLVM version 11.0.0"],
                }

                result = check_static_analysis.check_static_analysis(root, "preset", [])

                self.assertEqual(result["status"], "skipped")
                self.assertIn("minimumMajorVersion", result)
                self.assertTrue(any("requires clang-tidy" in reason for reason in result["reasons"]))
            finally:
                check_static_analysis.tool_discovery.discover_tool = original_discover
                check_static_analysis.clang_tidy_version = original_version

    def test_old_clang_tidy_fails_when_tool_required(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            compile_commands = root / "build" / "preset" / "compile_commands.json"
            compile_commands.parent.mkdir(parents=True)
            compile_commands.write_text("[]\n", encoding="utf-8")
            original_discover = check_static_analysis.tool_discovery.discover_tool
            original_version = check_static_analysis.clang_tidy_version
            try:
                check_static_analysis.tool_discovery.discover_tool = lambda _tool: {
                    "requested": "clang-tidy",
                    "path": "C:/LLVM/bin/clang-tidy.exe",
                    "source": "test",
                    "candidates": [],
                }
                check_static_analysis.clang_tidy_version = lambda _tool: {
                    "returncode": 0,
                    "major": 11,
                    "text": ["LLVM version 11.0.0"],
                }

                result = check_static_analysis.check_static_analysis(root, "preset", [], require_tool=True)

                self.assertEqual(result["status"], "fail")
            finally:
                check_static_analysis.tool_discovery.discover_tool = original_discover
                check_static_analysis.clang_tidy_version = original_version

    def test_default_preset_targets_compile_database_build(self) -> None:
        self.assertEqual(check_static_analysis.DEFAULT_COMPILE_DATABASE_PRESET, "ninja-debug-compile-db")


if __name__ == "__main__":
    unittest.main()
