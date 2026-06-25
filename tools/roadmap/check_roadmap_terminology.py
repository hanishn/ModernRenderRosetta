#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.roadmap.roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from tools.roadmap.validate_roadmap import validate
else:
    from .roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from .validate_roadmap import validate


INLINE_CODE_PATTERN = re.compile(r"`[^`]*`")


def strip_markdown_code(text: str) -> str:
    lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            lines.append("")
            continue
        if in_fence:
            lines.append("")
            continue
        lines.append(INLINE_CODE_PATTERN.sub("", line))
    return "\n".join(lines)


def expand_patterns(patterns: list[str]) -> list[Path]:
    paths: set[Path] = set()
    for pattern in patterns:
        paths.update(path for path in ROOT.glob(pattern) if path.is_file())
    return sorted(paths)


def is_excluded(path: Path, patterns: list[str]) -> bool:
    rel = repo_relative(path)
    return any(fnmatch.fnmatch(rel, pattern) for pattern in patterns)


def scanned_files(terminology: dict[str, Any]) -> list[Path]:
    scan = terminology["scan"]
    return [path for path in expand_patterns(scan["include"]) if not is_excluded(path, scan["exclude"])]


def lint_forbidden_terms(files: list[Path], terminology: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in files:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            prose = INLINE_CODE_PATTERN.sub("", line)
            for rule in terminology["preferredSpellings"]:
                for forbidden in rule["forbidden"]:
                    if forbidden in prose:
                        findings.append({
                            "path": repo_relative(path),
                            "line": line_number,
                            "term": forbidden,
                            "canonical": rule["canonical"],
                            "reason": rule["reason"],
                        })
    return findings


def lint_glossary_coverage(files: list[Path], data: dict[str, Any]) -> list[dict[str, Any]]:
    coverage = data["terminology"]["requiredGlossaryCoverage"]
    coverage_files = [path for path in expand_patterns(coverage["paths"]) if not is_excluded(path, data["terminology"]["scan"]["exclude"])]
    text = "\n".join(strip_markdown_code(path.read_text(encoding="utf-8")) for path in coverage_files)
    findings: list[dict[str, Any]] = []
    for term in data["glossary"]["terms"]:
        spellings = [term["term"]]
        if coverage["allowAliases"]:
            spellings.extend(term.get("aliases", []))
        if not any(spelling in text for spelling in spellings):
            findings.append({
                "termId": term["id"],
                "term": term["term"],
                "searched": spellings,
                "paths": [repo_relative(path) for path in coverage_files],
            })
    return findings


def lint(data: dict[str, Any]) -> dict[str, Any]:
    files = scanned_files(data["terminology"])
    forbidden = lint_forbidden_terms(files, data["terminology"])
    missing_glossary = lint_glossary_coverage(files, data)
    findings = {
        "forbiddenTerms": forbidden,
        "missingGlossaryCoverage": missing_glossary,
    }
    return {
        "status": "pass" if not forbidden and not missing_glossary else "fail",
        "files": [repo_relative(path) for path in files],
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()

    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_roadmap(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1

    result = lint(data)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
