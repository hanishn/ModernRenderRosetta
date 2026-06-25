#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POLICY = ROOT / "data" / "qa" / "gputriangle-runtime-literal-audit.json"
DEFAULT_OUTPUT = ROOT / "build" / "qa" / "gputriangle-runtime-literal-audit-report.json"
STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"')
FUNCTION_RE = re.compile(r"^(?:[A-Za-z_][A-Za-z0-9_:<>*&\s]+)\s+([A-Za-z_][A-Za-z0-9_:]*)\s*\([^;]*\)\s*(?:const\s*)?\{?\s*$")


def repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def decode_cpp_string(token: str) -> str:
    try:
        return bytes(token[1:-1], "utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        return token[1:-1]


def strip_include_lines(lines: list[str]) -> list[tuple[int, str]]:
    return [(index, line) for index, line in enumerate(lines, start=1) if not line.lstrip().startswith("#include")]


def lines_with_context(lines: list[str]) -> list[tuple[int, str, str]]:
    current_function = ""
    contextual: list[tuple[int, str, str]] = []
    for line_number, line in strip_include_lines(lines):
        stripped = line.strip()
        match = FUNCTION_RE.match(stripped)
        if match and not stripped.startswith(("if ", "for ", "while ", "switch ")):
            current_function = match.group(1)
        contextual.append((line_number, line, f"{line} {current_function}"))
    return contextual


def compile_classifiers(policy: dict[str, Any]) -> list[dict[str, Any]]:
    classifiers = []
    allowed = set(policy["allowedCategories"])
    for item in policy["classifiers"]:
        category = item["category"]
        if category not in allowed:
            raise ValueError(f"classifier category is not allowed: {category}")
        classifiers.append({
            "category": category,
            "reason": item["reason"],
            "literalPrefixes": item.get("literalPrefixes", []),
            "literalSuffixes": item.get("literalSuffixes", []),
            "linePatterns": [re.compile(pattern) for pattern in item.get("linePatterns", [])],
        })
    return classifiers


def classify_literal(literal: str, line: str, classifiers: list[dict[str, Any]]) -> dict[str, str] | None:
    for classifier in classifiers:
        if any(literal.startswith(prefix) for prefix in classifier["literalPrefixes"]):
            return {"category": classifier["category"], "reason": classifier["reason"]}
        if any(literal.endswith(suffix) for suffix in classifier["literalSuffixes"]):
            return {"category": classifier["category"], "reason": classifier["reason"]}
        if any(pattern.search(line) for pattern in classifier["linePatterns"]):
            return {"category": classifier["category"], "reason": classifier["reason"]}
    return None


def policy_sources(root: Path, policy: dict[str, Any]) -> list[Path]:
    if "sources" in policy:
        return [root / source for source in policy["sources"]]
    return [root / policy["source"]]


def scan(root: Path, policy_path: Path) -> dict[str, Any]:
    policy = json.loads(policy_path.read_text(encoding="utf-8"))
    sources = policy_sources(root, policy)
    classifiers = compile_classifiers(policy)
    literals: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    category_counts = {category: 0 for category in policy["allowedCategories"]}

    for source in sources:
        for line_number, line, context_line in lines_with_context(source.read_text(encoding="utf-8").splitlines()):
            for match in STRING_RE.finditer(line):
                literal = decode_cpp_string(match.group(0))
                classification = classify_literal(literal, context_line, classifiers)
                record = {
                    "path": repo_relative(root, source),
                    "line": line_number,
                    "literal": literal,
                    "text": line.strip(),
                }
                if classification is None:
                    unknown.append(record)
                    continue
                record.update(classification)
                category_counts[classification["category"]] += 1
                literals.append(record)

    candidate_categories = {candidate["category"] for candidate in policy["knownCleanupCandidates"]}
    missing_candidate_categories = sorted(category for category in candidate_categories if category_counts.get(category, 0) == 0)
    errors = [f"unclassified literal at {item['path']}:{item['line']}: {item['literal']}" for item in unknown]
    errors.extend(f"cleanup candidate category has no classified literals: {category}" for category in missing_candidate_categories)

    return {
        "status": "pass" if not errors else "fail",
        "policy": repo_relative(root, policy_path),
        "sources": [repo_relative(root, source) for source in sources],
        "counts": {
            "literals": len(literals) + len(unknown),
            "classified": len(literals),
            "unclassified": len(unknown),
            "cleanupCandidates": len(policy["knownCleanupCandidates"]),
        },
        "categoryCounts": category_counts,
        "knownCleanupCandidates": policy["knownCleanupCandidates"],
        "unknown": unknown,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    policy_path = args.policy if args.policy.is_absolute() else root / args.policy
    output = args.output if args.output.is_absolute() else root / args.output
    report = scan(root, policy_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "categoryCounts": report["categoryCounts"],
        "report": repo_relative(root, output),
        "errors": report["errors"][:20],
    }))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
