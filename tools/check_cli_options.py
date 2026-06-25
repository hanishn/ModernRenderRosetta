#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data" / "runtime-tuning.json"
DEFAULT_PATHS = [
    "src/App.cpp",
    "tools/verify_render.py",
    "tools/run_scenario.py",
]
OPTION_RE = re.compile(r"--[A-Za-z0-9][A-Za-z0-9-]*")


def repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def registered_options(data: dict[str, Any]) -> set[str]:
    return {option["name"] for option in data.get("commandLineOptions", []) if isinstance(option, dict) and isinstance(option.get("name"), str)}


def scan_path(root: Path, rel_path: str, known: set[str]) -> list[dict[str, Any]]:
    path = root / rel_path
    violations: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        for match in OPTION_RE.finditer(line):
            option = match.group(0)
            if option not in known:
                violations.append({
                    "path": rel_path.replace("\\", "/"),
                    "line": line_number,
                    "option": option,
                    "text": line.strip(),
                })
    return violations


def scan(root: Path, data_path: Path, paths: list[str]) -> dict[str, Any]:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    known = registered_options(data)
    missing = [path for path in paths if not (root / path).exists()]
    violations: list[dict[str, Any]] = []
    for path in paths:
        if (root / path).exists():
            violations.extend(scan_path(root, path, known))
    status = "pass" if not violations and not missing else "fail"
    return {
        "status": status,
        "data": repo_relative(root, data_path),
        "filesChecked": len(paths) - len(missing),
        "checkedPaths": [path.replace("\\", "/") for path in paths if path not in missing],
        "registeredOptions": len(known),
        "missingPaths": missing,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--path", action="append", dest="paths")
    args = parser.parse_args()

    root = args.root.resolve()
    data_path = args.data if args.data.is_absolute() else root / args.data
    result = scan(root, data_path, args.paths or DEFAULT_PATHS)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
