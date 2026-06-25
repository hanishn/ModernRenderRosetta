from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Iterable


def _with_exe_name(name: str) -> str:
    return name if Path(name).suffix else f"{name}.exe"


def _candidate_dirs(tool_name: str) -> list[Path]:
    program_files = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")]
    dirs: list[Path] = []
    for root_value in program_files:
        if not root_value:
            continue
        root = Path(root_value)
        dirs.extend([
            root / "LLVM" / "bin",
            root / "Microsoft Visual Studio" / "2022" / "Community" / "VC" / "Tools" / "Llvm" / "x64" / "bin",
            root / "Microsoft Visual Studio" / "2022" / "Professional" / "VC" / "Tools" / "Llvm" / "x64" / "bin",
            root / "Microsoft Visual Studio" / "2022" / "Enterprise" / "VC" / "Tools" / "Llvm" / "x64" / "bin",
            root / "Microsoft Visual Studio" / "2022" / "BuildTools" / "VC" / "Tools" / "Llvm" / "x64" / "bin",
        ])
        if tool_name.lower().startswith("ninja"):
            dirs.extend([
                root / "Microsoft Visual Studio" / "2022" / "Community" / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja",
                root / "Microsoft Visual Studio" / "2022" / "Professional" / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja",
                root / "Microsoft Visual Studio" / "2022" / "Enterprise" / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja",
                root / "Microsoft Visual Studio" / "2022" / "BuildTools" / "Common7" / "IDE" / "CommonExtensions" / "Microsoft" / "CMake" / "Ninja",
            ])
        if tool_name.lower() in {"rc", "mt"}:
            kits_root = root / "Windows Kits" / "10" / "bin"
            for version in ("10.0.22621.0", "10.0.19041.0", ""):
                if version:
                    dirs.append(kits_root / version / "x64")
                else:
                    dirs.append(kits_root / "x64")
        if tool_name.lower() in {"cl", "cl.exe", "link", "link.exe"}:
            msvc_root = root / "Microsoft Visual Studio" / "2022" / "Community" / "VC" / "Tools" / "MSVC"
            if msvc_root.exists():
                versions = sorted((path for path in msvc_root.iterdir() if path.is_dir()), key=lambda path: path.name, reverse=True)
                dirs.extend(version / "bin" / "Hostx64" / "x64" for version in versions)
    return dirs


def _record(path: Path, source: str) -> dict[str, Any]:
    return {
        "path": str(path),
        "source": source,
        "exists": path.exists(),
    }


def discover_tool(requested: str, extra_candidate_dirs: Iterable[Path] = ()) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []
    requested_path = Path(requested)
    has_path = requested_path.is_absolute() or any(separator in requested for separator in ("/", "\\"))
    if has_path:
        candidates.append(_record(requested_path, "explicit"))
        return {
            "requested": requested,
            "path": str(requested_path) if requested_path.exists() else None,
            "source": "explicit" if requested_path.exists() else None,
            "candidates": candidates,
        }

    path_match = shutil.which(requested)
    if path_match:
        resolved = Path(path_match)
        candidates.append(_record(resolved, "PATH"))
        return {
            "requested": requested,
            "path": str(resolved),
            "source": "PATH",
            "candidates": candidates,
        }

    executable_name = _with_exe_name(requested)
    seen: set[Path] = set()
    for directory in [*extra_candidate_dirs, *_candidate_dirs(requested)]:
        candidate = directory / executable_name
        if candidate in seen:
            continue
        seen.add(candidate)
        candidates.append(_record(candidate, "known-location"))
        if candidate.exists():
            return {
                "requested": requested,
                "path": str(candidate),
                "source": "known-location",
                "candidates": candidates,
            }

    return {
        "requested": requested,
        "path": None,
        "source": None,
        "candidates": candidates,
    }
