#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import json
import subprocess
from pathlib import Path
from typing import Any

import tool_discovery


DEFAULT_PRESET = "ninja-debug-compile-db"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def preset_exists(root: Path, preset: str) -> bool:
    presets_path = root / "CMakePresets.json"
    if not presets_path.exists():
        return False
    data = json.loads(presets_path.read_text(encoding="utf-8"))
    return any(item.get("name") == preset for item in data.get("configurePresets", []))


def compile_commands_path(root: Path, preset: str) -> Path:
    return root / "build" / preset / "compile_commands.json"


def _newest_existing_child(root: Path) -> Path | None:
    if not root.exists():
        return None
    children = sorted((path for path in root.iterdir() if path.is_dir()), key=lambda path: path.name, reverse=True)
    return children[0] if children else None


def discover_library_dirs() -> dict[str, Any]:
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    program_files_x86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    msvc_root = _newest_existing_child(program_files / "Microsoft Visual Studio" / "2022" / "Community" / "VC" / "Tools" / "MSVC")
    sdk_root = _newest_existing_child(program_files_x86 / "Windows Kits" / "10" / "Lib")
    dirs: list[Path] = []
    if msvc_root:
        dirs.append(msvc_root / "lib" / "x64")
    if sdk_root:
        dirs.extend([sdk_root / "um" / "x64", sdk_root / "ucrt" / "x64"])
    existing = [path for path in dirs if path.exists()]
    return {
        "msvcRoot": str(msvc_root) if msvc_root else None,
        "windowsSdkLibRoot": str(sdk_root) if sdk_root else None,
        "libDirs": [str(path) for path in existing],
    }


def tool_environment(tool_paths: list[str | None], lib_dirs: list[str]) -> dict[str, str]:
    env = os.environ.copy()
    path_dirs: list[str] = []
    for tool_path in tool_paths:
        if tool_path:
            parent = str(Path(tool_path).parent)
            if parent not in path_dirs:
                path_dirs.append(parent)
    if path_dirs:
        env["PATH"] = os.pathsep.join([*path_dirs, env.get("PATH", "")])
    if lib_dirs:
        env["LIB"] = os.pathsep.join([*lib_dirs, env.get("LIB", "")])
    return env


def configure_compile_database(
    root: Path,
    preset: str,
    require_tool: bool = False,
    cmake_name: str = "cmake",
    ninja_name: str = "ninja",
    cxx_compiler_name: str = "cl",
    linker_name: str = "link",
    rc_name: str = "rc",
    mt_name: str = "mt",
) -> dict[str, Any]:
    cmake_discovery = tool_discovery.discover_tool(cmake_name)
    ninja_discovery = tool_discovery.discover_tool(ninja_name)
    cxx_discovery = tool_discovery.discover_tool(cxx_compiler_name)
    linker_discovery = tool_discovery.discover_tool(linker_name)
    rc_discovery = tool_discovery.discover_tool(rc_name)
    mt_discovery = tool_discovery.discover_tool(mt_name)
    cmake = cmake_discovery["path"]
    ninja = ninja_discovery["path"]
    cxx_compiler = cxx_discovery["path"]
    linker = linker_discovery["path"]
    rc = rc_discovery["path"]
    mt = mt_discovery["path"]
    library_discovery = discover_library_dirs()
    lib_dirs = library_discovery["libDirs"]
    compile_commands = compile_commands_path(root, preset)
    missing: list[str] = []
    setup: list[str] = []

    if cmake is None:
        missing.append(f"{cmake_name} was not found by tool discovery")
        setup.append("Install CMake and ensure cmake is available on PATH.")
    if ninja is None:
        missing.append(f"{ninja_name} was not found by tool discovery")
        setup.append("Install Ninja, or install LLVM/Visual Studio components that include ninja.exe, then rerun this check.")
    if not preset_exists(root, preset):
        missing.append(f"CMake configure preset {preset} was not found")
        setup.append(f"Add configure preset {preset} to CMakePresets.json with CMAKE_EXPORT_COMPILE_COMMANDS=ON.")

    if missing:
        return {
            "status": "fail" if require_tool else "skipped",
            "preset": preset,
            "compileCommands": str(compile_commands),
            "reasons": missing,
            "cmakeDiscovery": cmake_discovery,
            "ninjaDiscovery": ninja_discovery,
            "cxxCompilerDiscovery": cxx_discovery,
            "linkerDiscovery": linker_discovery,
            "rcDiscovery": rc_discovery,
            "mtDiscovery": mt_discovery,
            "libraryDiscovery": library_discovery,
            "setup": setup,
        }

    command = [cmake, "--preset", preset, f"-DCMAKE_MAKE_PROGRAM={ninja}"]
    if cxx_compiler:
        command.append(f"-DCMAKE_CXX_COMPILER={cxx_compiler}")
    if linker:
        command.append(f"-DCMAKE_LINKER={linker}")
    if rc:
        command.append(f"-DCMAKE_RC_COMPILER={rc}")
    if mt:
        command.append(f"-DCMAKE_MT={mt}")

    proc = subprocess.run(
        command,
        cwd=root,
        env=tool_environment([ninja, cxx_compiler, linker, rc, mt], lib_dirs),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    exists = compile_commands.exists()
    status = "pass" if proc.returncode == 0 and exists else ("fail" if require_tool else "skipped")
    reasons: list[str] = []
    if proc.returncode != 0:
        reasons.append(f"cmake --preset {preset} returned {proc.returncode}")
    if not exists:
        reasons.append(f"compile_commands.json was not written at {compile_commands}")
    setup: list[str] = []
    if status != "pass":
        setup.extend([
            "Run this from a Visual Studio Developer PowerShell/Command Prompt so rc.exe and mt.exe are available.",
            "Alternatively pass explicit --ninja and --cxx-compiler paths from a complete compiler toolchain.",
            "Use --require-tool in CI once the compile database toolchain is fully available.",
        ])
    return {
        "status": status,
        "preset": preset,
        "compileCommands": str(compile_commands),
        "cmakeDiscovery": cmake_discovery,
        "ninjaDiscovery": ninja_discovery,
        "cxxCompilerDiscovery": cxx_discovery,
        "linkerDiscovery": linker_discovery,
        "rcDiscovery": rc_discovery,
        "mtDiscovery": mt_discovery,
        "libraryDiscovery": library_discovery,
        "command": command,
        "returncode": proc.returncode,
        "reasons": reasons,
        "setup": setup,
        "stdoutTail": proc.stdout.splitlines()[-20:],
        "stderrTail": proc.stderr.splitlines()[-20:],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", default=DEFAULT_PRESET)
    parser.add_argument("--cmake", default="cmake")
    parser.add_argument("--ninja", default="ninja")
    parser.add_argument("--cxx-compiler", default="cl")
    parser.add_argument("--linker", default="link")
    parser.add_argument("--rc", default="rc")
    parser.add_argument("--mt", default="mt")
    parser.add_argument("--require-tool", action="store_true")
    args = parser.parse_args()

    result = configure_compile_database(
        repo_root(),
        args.preset,
        require_tool=args.require_tool,
        cmake_name=args.cmake,
        ninja_name=args.ninja,
        cxx_compiler_name=args.cxx_compiler,
        linker_name=args.linker,
        rc_name=args.rc,
        mt_name=args.mt,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["status"] in {"pass", "skipped"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
