#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ALIAS_PATTERN = re.compile(r"using\s+(UniqueVk[A-Za-z0-9_]+)\s*=")
DESTROY_PATTERN = re.compile(r"\b(?:f->)?Destroy[A-Za-z0-9_]+\s*\(")
ALLOWED_DESTROY_FILES = {Path("src") / "VulkanRendererUtils.cpp"}
ALLOWED_NON_VULKAN_DESTROYS = {"DestroyWindow"}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def unique_aliases(header_text: str) -> list[str]:
    return sorted(set(ALIAS_PATTERN.findall(header_text)))


def missing_doc_aliases(aliases: list[str], doc_text: str) -> list[str]:
    return [alias for alias in aliases if f"`{alias}`" not in doc_text]


def missing_contract_aliases(aliases: list[str], contract_text: str) -> list[str]:
    return [alias for alias in aliases if f"vksample::{alias}" not in contract_text]


def unauthorized_destroy_calls(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for directory in (root / "include", root / "src", root / "tests"):
        if not directory.exists():
            continue
        for path in sorted(directory.rglob("*")):
            if path.suffix not in {".cpp", ".hpp"}:
                continue
            relative = path.relative_to(root)
            for line_number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                for match in DESTROY_PATTERN.finditer(line):
                    name = match.group(0).split("(", 1)[0].replace("f->", "")
                    if name in ALLOWED_NON_VULKAN_DESTROYS:
                        continue
                    if relative in ALLOWED_DESTROY_FILES:
                        continue
                    findings.append({"path": str(relative), "line": line_number, "call": name.strip()})
    return findings


def check_lifetime_policy(root: Path) -> dict[str, Any]:
    header_path = root / "include" / "vksample" / "VulkanRendererUtils.hpp"
    doc_path = root / "docs" / "renderer-lifetime-policy.md"
    contract_path = root / "tests" / "gpu_resource_contract.cpp"
    aliases = unique_aliases(header_path.read_text(encoding="utf-8"))
    doc_text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
    contract_text = contract_path.read_text(encoding="utf-8") if contract_path.exists() else ""
    missing_docs = missing_doc_aliases(aliases, doc_text)
    missing_contracts = missing_contract_aliases(aliases, contract_text)
    destroy_findings = unauthorized_destroy_calls(root)
    errors: list[str] = []
    if missing_docs:
        errors.append("RAII aliases missing from docs: " + ", ".join(missing_docs))
    if missing_contracts:
        errors.append("RAII aliases missing from contract tests: " + ", ".join(missing_contracts))
    if destroy_findings:
        errors.append("Vulkan destroy calls found outside centralized deleters")
    return {
        "status": "pass" if not errors else "fail",
        "aliases": aliases,
        "missingDocAliases": missing_docs,
        "missingContractAliases": missing_contracts,
        "unauthorizedDestroyCalls": destroy_findings,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    result = check_lifetime_policy(repo_root())
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
