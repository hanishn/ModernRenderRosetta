#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / "tools" / "magic-number-policy.json"
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?(?:\d+\.\d+|\d+)(?:f)?(?![A-Za-z0-9_])")
STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')


def repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def strip_comments_and_strings(line: str) -> str:
    line = STRING_RE.sub('""', line)
    comment_index = line.find("//")
    if comment_index >= 0:
        line = line[:comment_index]
    return line


def load_policy(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def compile_allowlist(policy: dict[str, Any]) -> list[dict[str, Any]]:
    rules = []
    for item in policy.get("allow", []):
        rules.append({
            "path": item["path"].replace("\\", "/"),
            "pattern": re.compile(item["pattern"]),
            "reason": item.get("reason", ""),
        })
    return rules


def is_allowed(rel_path: str, line: str, rules: list[dict[str, Any]]) -> bool:
    for rule in rules:
        if rule["path"] == rel_path and rule["pattern"].search(line):
            return True
    return False


def scan_file(root: Path, path: Path, rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rel_path = repo_relative(root, path)
    violations = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        check_line = strip_comments_and_strings(raw_line)
        matches = list(NUMBER_RE.finditer(check_line))
        if not matches:
            continue
        if is_allowed(rel_path, check_line, rules):
            continue
        for match in matches:
            violations.append({
                "path": rel_path,
                "line": line_number,
                "literal": match.group(0),
                "text": raw_line.strip(),
            })
    return violations


def scan(root: Path, policy: dict[str, Any], paths: list[str] | None = None) -> dict[str, Any]:
    scanned = paths if paths is not None else policy.get("scannedPaths", [])
    rules = compile_allowlist(policy)
    violations: list[dict[str, Any]] = []
    checked = []
    missing = []
    for item in scanned:
        path = root / item
        if not path.exists():
            missing.append(item)
            continue
        checked.append(item.replace("\\", "/"))
        violations.extend(scan_file(root, path, rules))
    status = "pass" if not violations and not missing else "fail"
    return {
        "status": status,
        "policy": repo_relative(root, DEFAULT_POLICY),
        "filesChecked": len(checked),
        "checkedPaths": checked,
        "missingPaths": missing,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--path", action="append", dest="paths", help="Repo-relative path to scan; may be repeated.")
    args = parser.parse_args()

    root = args.root.resolve()
    policy_path = args.policy if args.policy.is_absolute() else root / args.policy
    result = scan(root, load_policy(policy_path), args.paths)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
