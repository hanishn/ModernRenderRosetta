from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = ROOT / "data" / "roadmap" / "manifest.json"


def repo_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_roadmap(manifest_path: Path = DEFAULT_MANIFEST) -> tuple[dict[str, Any], list[str]]:
    manifest = load_json(manifest_path)
    base_dir = manifest_path.parent
    data: dict[str, Any] = {"manifest": manifest}
    errors: list[str] = []
    seen_keys: set[str] = set()
    for part in manifest.get("parts", []):
        part_path = base_dir / part.get("path", "")
        key = part.get("key")
        if not key:
            errors.append("roadmap manifest part missing key")
            continue
        if key in seen_keys:
            errors.append(f"roadmap manifest key is duplicated: {key}")
            continue
        seen_keys.add(key)
        if not part_path.exists():
            errors.append(f"missing roadmap part: {part.get('path')}")
            continue
        fragment = load_json(part_path)
        if key not in fragment:
            errors.append(f"{part.get('path')} does not define declared key: {key}")
            continue
        extra_keys = sorted(item for item in fragment.keys() if item != "$schema" and item != key)
        if extra_keys:
            errors.append(f"{part.get('path')} defines keys not declared in manifest: {', '.join(extra_keys)}")
        data[key] = fragment[key]
    return data, errors
