#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "runtime" / "manifest.json"


def repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def assemble(manifest_path: Path) -> tuple[dict[str, Any], list[str]]:
    manifest = load_json(manifest_path)
    base_dir = manifest_path.parent
    assembled: dict[str, Any] = {"$schema": manifest["rootSchema"]}
    errors: list[str] = []
    seen_keys: set[str] = set()

    for part in manifest.get("parts", []):
        part_path = base_dir / part["path"]
        if not part_path.exists():
            errors.append(f"missing runtime tuning part: {part['path']}")
            continue
        fragment = load_json(part_path)
        for key in part["keys"]:
            if key in seen_keys:
                errors.append(f"runtime tuning key is declared by multiple parts: {key}")
                continue
            if key not in fragment:
                errors.append(f"{part['path']} does not define declared key: {key}")
                continue
            assembled[key] = fragment[key]
            seen_keys.add(key)
        extra_keys = sorted(key for key in fragment.keys() if key != "$schema" and key not in part["keys"])
        if extra_keys:
            errors.append(f"{part['path']} defines keys not declared in manifest: {', '.join(extra_keys)}")

    return assembled, errors


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    manifest = load_json(manifest_path)
    output = args.output if args.output else manifest_path.parent / manifest["output"]
    output = output if output.is_absolute() else ROOT / output
    assembled, errors = assemble(manifest_path)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1

    if args.check:
        current = output.read_text(encoding="utf-8") if output.exists() else ""
        expected = json.dumps(assembled, indent=2) + "\n"
        status = "pass" if current == expected else "fail"
        result: dict[str, Any] = {
            "status": status,
            "checked": True,
            "manifest": repo_relative(ROOT, manifest_path),
            "output": repo_relative(ROOT, output),
        }
        if status == "fail":
            result["errors"] = ["assembled runtime tuning output is stale"]
        print(json.dumps(result, indent=2))
        return 0 if status == "pass" else 1

    write_json(output, assembled)
    print(json.dumps({
        "status": "pass",
        "manifest": repo_relative(ROOT, manifest_path),
        "assembled": repo_relative(ROOT, output),
        "keys": [key for key in assembled.keys() if key != "$schema"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
