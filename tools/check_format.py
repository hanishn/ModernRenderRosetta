#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import tool_discovery


CPP_SUFFIXES = {".cpp", ".hpp"}
DEFAULT_FORMAT_PATHS = ("include", "src", "tests")
CLANG_FORMAT_SETUP = [
    "Install LLVM/clang-format and ensure clang-format is available on PATH.",
    "Run python tools/check_format.py --require-tool once clang-format is installed to promote missing tooling to a failure.",
]


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def discover_cpp_files(root: Path, paths: list[Path]) -> list[Path]:
    search_paths = paths or [Path(path) for path in DEFAULT_FORMAT_PATHS]
    files: list[Path] = []
    for search_path in search_paths:
        resolved = search_path if search_path.is_absolute() else root / search_path
        if resolved.is_file() and resolved.suffix in CPP_SUFFIXES:
            files.append(resolved)
        elif resolved.is_dir():
            files.extend(path for path in resolved.rglob("*") if path.is_file() and path.suffix in CPP_SUFFIXES)
    return sorted(set(files))


def check_one_file(clang_format: str, path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        [clang_format, "--dry-run", "--Werror", str(path)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return {
        "path": str(path),
        "status": "pass" if proc.returncode == 0 else "fail",
        "returncode": proc.returncode,
        "stdoutTail": proc.stdout.splitlines()[-10:],
        "stderrTail": proc.stderr.splitlines()[-10:],
    }


def check_format(root: Path, paths: list[Path], require_tool: bool = False, clang_format: str = "clang-format") -> dict[str, Any]:
    discovery = tool_discovery.discover_tool(clang_format)
    tool = discovery["path"]
    files = discover_cpp_files(root, paths)
    if tool is None:
        return {
            "status": "fail" if require_tool else "skipped",
            "tool": clang_format,
            "reason": f"{clang_format} was not found by tool discovery",
            "toolDiscovery": discovery,
            "setup": CLANG_FORMAT_SETUP,
            "filesChecked": 0,
            "filesDiscovered": len(files),
            "failures": [],
        }
    results = [check_one_file(tool, path) for path in files]
    failures = [result for result in results if result["status"] != "pass"]
    return {
        "status": "pass" if not failures else "fail",
        "tool": tool,
        "toolDiscovery": discovery,
        "filesChecked": len(results),
        "filesDiscovered": len(files),
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--require-tool", action="store_true")
    parser.add_argument("--clang-format", default="clang-format")
    args = parser.parse_args()

    result = check_format(repo_root(), args.paths, require_tool=args.require_tool, clang_format=args.clang_format)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in {"pass", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
