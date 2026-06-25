#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import tool_discovery


DEFAULT_ANALYSIS_FILES = (
    Path("src") / "App.cpp",
    Path("src") / "GpuTriangle.cpp",
    Path("src") / "Log.cpp",
    Path("src") / "VulkanRendererUtils.cpp",
    Path("tests") / "gpu_resource_contract.cpp",
)
DEFAULT_COMPILE_DATABASE_PRESET = "ninja-debug-compile-db"
MIN_CLANG_TIDY_MAJOR = 17
CLANG_TIDY_SETUP = [
    "Install LLVM/clang-tidy and ensure clang-tidy is available on PATH.",
    f"Use clang-tidy {MIN_CLANG_TIDY_MAJOR} or newer with the current MSVC toolset.",
    "Run python tools/configure_compile_database.py to generate build/ninja-debug-compile-db/compile_commands.json.",
    "Run python tools/check_static_analysis.py --preset ninja-debug-compile-db --require-tool --require-compile-commands once tooling is installed.",
]


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def compile_commands_path(root: Path, preset: str) -> Path:
    return root / "build" / preset / "compile_commands.json"


def resolve_analysis_files(root: Path, paths: list[Path]) -> list[Path]:
    selected = paths or list(DEFAULT_ANALYSIS_FILES)
    result: list[Path] = []
    for path in selected:
        resolved = path if path.is_absolute() else root / path
        if resolved.exists() and resolved.suffix == ".cpp":
            result.append(resolved)
    return sorted(set(result))


def run_clang_tidy(clang_tidy: str, root: Path, preset: str, files: list[Path]) -> list[dict[str, Any]]:
    build_dir = root / "build" / preset
    results: list[dict[str, Any]] = []
    for path in files:
        proc = subprocess.run(
            [clang_tidy, str(path), "-p", str(build_dir)],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        results.append({
            "path": str(path),
            "status": "pass" if proc.returncode == 0 else "fail",
            "returncode": proc.returncode,
            "stdoutTail": proc.stdout.splitlines()[-20:],
            "stderrTail": proc.stderr.splitlines()[-20:],
        })
    return results


def clang_tidy_version(tool: str) -> dict[str, Any]:
    proc = subprocess.run(
        [tool, "--version"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    text = "\n".join(part for part in (proc.stdout, proc.stderr) if part)
    match = re.search(r"(?:LLVM|clang) version ([0-9]+)(?:\.([0-9]+))?(?:\.([0-9]+))?", text)
    major = int(match.group(1)) if match else None
    return {
        "returncode": proc.returncode,
        "major": major,
        "text": text.splitlines(),
    }


def check_static_analysis(
    root: Path,
    preset: str,
    paths: list[Path],
    require_tool: bool = False,
    require_compile_commands: bool = False,
    clang_tidy: str = "clang-tidy",
) -> dict[str, Any]:
    discovery = tool_discovery.discover_tool(clang_tidy)
    tool = discovery["path"]
    files = resolve_analysis_files(root, paths)
    compile_commands = compile_commands_path(root, preset)
    missing_reasons: list[str] = []
    if tool is None:
        missing_reasons.append(f"{clang_tidy} was not found by tool discovery")
    if not compile_commands.exists():
        missing_reasons.append(f"compile_commands.json was not found at {compile_commands}")
    version: dict[str, Any] | None = None
    if tool is not None:
        version = clang_tidy_version(tool)
        major = version.get("major")
        if major is None:
            missing_reasons.append(f"{tool} version could not be parsed")
        elif major < MIN_CLANG_TIDY_MAJOR:
            missing_reasons.append(
                f"{tool} is LLVM/clang-tidy {major}; this MSVC toolset requires clang-tidy {MIN_CLANG_TIDY_MAJOR} or newer"
            )
    if missing_reasons:
        hard_failure = ((tool is None or version is not None) and require_tool) or (not compile_commands.exists() and require_compile_commands)
        return {
            "status": "fail" if hard_failure else "skipped",
            "tool": clang_tidy if tool is None else tool,
            "preset": preset,
            "compileCommands": str(compile_commands),
            "reasons": missing_reasons,
            "toolDiscovery": discovery,
            "toolVersion": version,
            "minimumMajorVersion": MIN_CLANG_TIDY_MAJOR,
            "setup": CLANG_TIDY_SETUP,
            "filesDiscovered": len(files),
            "filesChecked": 0,
            "failures": [],
        }

    results = run_clang_tidy(tool, root, preset, files)
    failures = [result for result in results if result["status"] != "pass"]
    return {
        "status": "pass" if not failures else "fail",
        "tool": tool,
        "preset": preset,
        "compileCommands": str(compile_commands),
        "toolDiscovery": discovery,
        "filesDiscovered": len(files),
        "filesChecked": len(results),
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--preset", default=DEFAULT_COMPILE_DATABASE_PRESET)
    parser.add_argument("--clang-tidy", default="clang-tidy")
    parser.add_argument("--require-tool", action="store_true")
    parser.add_argument("--require-compile-commands", action="store_true")
    args = parser.parse_args()

    result = check_static_analysis(
        repo_root(),
        args.preset,
        args.paths,
        require_tool=args.require_tool,
        require_compile_commands=args.require_compile_commands,
        clang_tidy=args.clang_tidy,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in {"pass", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
