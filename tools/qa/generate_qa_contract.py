#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_yaml(path: Path) -> dict[str, Any]:
    proc = subprocess.run(
        ["yq", "-o=json", "e", ".", str(path)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"failed to parse {path} with yq: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def ordered_schema(title: str, schema: dict[str, Any]) -> str:
    payload = {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": title, **schema}
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def string_enum(values: list[str]) -> dict[str, Any]:
    return {"type": "string", "enum": values}


def unknownable_string() -> dict[str, Any]:
    return {
        "oneOf": [
            {"type": "string", "minLength": 1},
            {
                "type": "object",
                "required": ["value", "reason"],
                "properties": {
                    "value": {"const": "unknown"},
                    "reason": {"type": "string", "minLength": 1},
                },
                "additionalProperties": False,
            },
        ]
    }


def finding_schema(contract: dict[str, Any], taxonomy: dict[str, Any], roster: dict[str, Any]) -> str:
    enums = contract["enums"]
    categories = [
        f"{parent}.{child}"
        for parent, children in taxonomy["categories"].items()
        for child in children.keys()
    ]
    roster_members = sorted(roster["members"].keys())
    required = contract["findingFields"]["frontmatterRequired"]
    schema = {
        "type": "object",
        "required": required + ["symptom", "rootCause", "fix", "verification", "reproducibility", "environment", "evidence", "claimDiscipline", "audit"],
        "properties": {
            "id": {"type": "string", "pattern": taxonomy["idFormat"]["pattern"]},
            "title": {"type": "string", "minLength": 1},
            "status": string_enum(list(enums["status"].keys())),
            "severity": string_enum(list(enums["severity"].keys())),
            "priority": string_enum(list(enums["priority"].keys())),
            "confidence": string_enum(list(enums["confidence"].keys())),
            "category": string_enum(categories),
            "createdBy": string_enum(roster_members),
            "owner": string_enum(roster_members),
            "createdAt": {"type": "string", "format": "date-time"},
            "updatedAt": {"type": "string", "format": "date-time"},
            "example": {"type": "boolean"},
            "legacy": {"type": "boolean"},
            "symptom": section_schema(contract, "symptom"),
            "rootCause": section_schema(contract, "rootCause"),
            "fix": section_schema(contract, "fix"),
            "verification": verification_schema(contract),
            "reproducibility": section_schema(contract, "reproducibility"),
            "environment": environment_schema(contract),
            "evidence": evidence_schema(),
            "claimDiscipline": claim_discipline_schema(),
            "links": {"type": "array", "items": {"type": "object"}},
            "audit": audit_schema(contract),
        },
        "additionalProperties": True,
    }
    return ordered_schema("QA Diagnostic Finding", schema)


def section_schema(contract: dict[str, Any], name: str) -> dict[str, Any]:
    fields = contract["sections"][name]["required"]
    return {
        "type": "object",
        "required": fields,
        "properties": {field: unknownable_string() for field in fields},
        "additionalProperties": True,
    }


def verification_schema(contract: dict[str, Any]) -> dict[str, Any]:
    schema = section_schema(contract, "verification")
    schema["properties"]["completedRuns"] = {
        "type": "array",
        "items": {
            "type": "object",
            "required": contract["sections"]["verification"]["completedRunFields"],
            "properties": {
                "command": {"type": "string", "minLength": 1},
                "result": {"type": "string", "minLength": 1},
                "reportPath": {"type": "string", "minLength": 1},
                "evidenceHash": {"type": "string", "pattern": "^sha256:[a-fA-F0-9]{64}$"},
            },
            "additionalProperties": True,
        },
    }
    return schema


def environment_schema(contract: dict[str, Any]) -> dict[str, Any]:
    fields = contract["sections"]["environment"]["requiredCore"]
    return {
        "type": "object",
        "required": fields,
        "properties": {field: unknownable_string() for field in fields},
        "additionalProperties": True,
    }


def evidence_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "required": ["id", "role", "type"],
            "properties": {
                "id": {"type": "string", "minLength": 1},
                "role": string_enum(["primary", "secondary", "supporting"]),
                "type": {"type": "string", "minLength": 1},
                "path": {"type": "string", "minLength": 1},
                "sha256": {"type": "string", "pattern": "^[a-fA-F0-9]{64}$"},
                "missing": {"type": "boolean"},
                "missingReason": {"type": "string", "minLength": 1},
            },
            "additionalProperties": True,
        },
    }


def claim_discipline_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "required": ["known", "inferred", "unknown"],
        "properties": {
            "known": {"type": "array", "items": {"type": "string"}},
            "inferred": {"type": "array", "items": {"type": "string"}},
            "unknown": {"type": "array", "items": {"type": "string"}},
            "doNotConclude": {"type": "array", "items": {"type": "string"}},
        },
        "additionalProperties": False,
    }


def audit_schema(contract: dict[str, Any]) -> dict[str, Any]:
    fields = contract["statusRules"]["auditFields"]
    return {
        "type": "array",
        "items": {
            "type": "object",
            "required": fields,
            "properties": {
                "timestampUtc": {"type": "string", "format": "date-time"},
                "actor": {"type": "string", "minLength": 1},
                "from": {"type": ["string", "null"]},
                "to": {"type": "string", "minLength": 1},
                "reason": {"type": "string", "minLength": 1},
                "evidenceRef": {"type": "string", "minLength": 1},
            },
            "additionalProperties": False,
        },
    }


def run_manifest_schema(contract: dict[str, Any]) -> str:
    required = contract["runManifest"]["required"]
    schema = {
        "type": "object",
        "required": required + ["runId", "startedUtc"],
        "properties": {
            "runId": {"type": "string", "minLength": 1},
            "sessionId": {"type": "string"},
            "correlationId": {"type": "string"},
            "startedUtc": {"type": "string", "format": "date-time"},
            "finishedUtc": {"type": "string", "format": "date-time"},
            "status": string_enum(["pass", "fail", "planned", "partial"]),
            "environment": {"type": "object"},
            "commands": {"type": "array", "items": {"type": "object"}},
            "artifacts": {"type": "array", "items": {"type": "object"}},
            "hashes": {"type": "object"},
            "linkedFindings": {"type": "array", "items": {"type": "string"}},
        },
        "additionalProperties": True,
    }
    return ordered_schema("QA Run Manifest", schema)


def diagnostic_event_schema(contract: dict[str, Any]) -> str:
    fields = contract["diagnosticEvent"]["requiredEnvelope"]
    schema = {
        "type": "object",
        "required": fields,
        "properties": {
            "timestampUtc": {"type": "string", "format": "date-time"},
            "eventId": {"type": "string", "minLength": 1},
            "level": string_enum(["Trace", "Debug", "Info", "Warning", "Error", "Fatal"]),
            "subsystem": {"type": "string", "minLength": 1},
            "category": {"type": "string", "minLength": 1},
            "message": {"type": "string", "minLength": 1},
            "context": {"type": "object"},
            "runId": {"type": "string", "minLength": 1},
            "sessionId": {"type": "string", "minLength": 1},
            "correlationId": {"type": "string", "minLength": 1},
        },
        "additionalProperties": True,
    }
    return ordered_schema("Diagnostic JSONL Event", schema)


def render_markdown_doc(contract: dict[str, Any], taxonomy: dict[str, Any], roster: dict[str, Any]) -> str:
    lines = [
        "# QA Diagnostic Contract",
        "",
        "Generated from `docs/qa/spec/*.yml`. Do not hand-edit generated sections.",
        "",
        "## Diagnostic Bar",
        "",
    ]
    lines.extend(f"- {item}" for item in contract["diagnosticBar"]["completeDiagnosisRequires"])
    lines.extend(["", "## Severity", ""])
    lines.extend(f"- `{key}`: {value}" for key, value in contract["enums"]["severity"].items())
    lines.extend(["", "## Priority", ""])
    lines.extend(f"- `{key}`: {value}" for key, value in contract["enums"]["priority"].items())
    lines.extend(["", "## Confidence", ""])
    lines.extend(f"- `{key}`: {value}" for key, value in contract["enums"]["confidence"].items())
    lines.extend(["", "## Status", ""])
    lines.extend(f"- `{key}`: {value}" for key, value in contract["enums"]["status"].items())
    lines.extend(["", "## Categories", ""])
    for parent, children in taxonomy["categories"].items():
        for child, description in children.items():
            lines.append(f"- `{parent}.{child}`: {description}")
    lines.extend(["", "## Roster", ""])
    for member, data in roster["members"].items():
        lines.append(f"- `{member}` ({data['kind']}): {data['displayName']}")
    lines.extend(["", "## Partial Diagnosis", ""])
    lines.append("Partial findings are allowed only with attempted work, evidence found, evidence missing, incomplete reason, next concrete step, and owner.")
    lines.append("Required-but-unknown fields must use `unknown` with a reason.")
    return "\n".join(lines) + "\n"


def render_template(contract: dict[str, Any]) -> str:
    required = contract["findingFields"]["frontmatterRequired"]
    frontmatter = {field: "unknown" for field in required}
    frontmatter.update({"example": False, "legacy": False})
    lines = ["---"]
    for key, value in frontmatter.items():
        lines.append(f"{key}: {value}")
    lines.extend([
        "---",
        "# Finding Title",
        "",
        "## Symptom",
        "- summary: unknown (reason: not diagnosed yet)",
        "- impact: unknown (reason: not diagnosed yet)",
        "- confirmedSymptom: unknown (reason: not diagnosed yet)",
        "",
        "## Root Cause",
        "- summary: unknown (reason: diagnosis has not established root cause)",
        "- status: unknown (reason: not diagnosed yet)",
        "- evidence: unknown (reason: evidence is incomplete)",
        "- unknownReason: root cause is not known at creation time",
        "",
        "## Fix",
        "- proposedFix: unknown (reason: root cause is not known)",
        "- implementedFix: unknown (reason: no fix implemented yet)",
        "- noCodeOrConfigChangeRationale: unknown (reason: fix path is not known)",
        "",
        "## Verification",
        "- proposedVerification: unknown (reason: fix path is not known)",
        "- completedVerification: unknown (reason: verification has not run)",
        "",
        "## Reproducibility",
        "- reproCommand: unknown (reason: repro command has not been established)",
        "- reproSteps: unknown (reason: repro steps have not been established)",
        "- expectedBehavior: unknown (reason: expected behavior needs confirmation)",
        "- actualBehavior: unknown (reason: actual behavior needs evidence)",
        "- frequency: unknown (reason: frequency has not been measured)",
        "- determinism: unknown (reason: determinism has not been measured)",
        "- requiredAssetsConfig: unknown (reason: required assets/config are not known)",
        "- lastReproducedAt: unknown (reason: not reproduced yet)",
        "",
        "## Environment",
        "Use the required core environment fields from the generated schema. Missing values must be `unknown` with a reason.",
        "",
        "## Evidence",
        "Add primary, secondary, and supporting evidence with repo-relative paths and SHA-256 hashes where applicable.",
        "",
        "## Claim Discipline",
        "- known: []",
        "- inferred: []",
        "- unknown: []",
        "- doNotConclude: []",
        "",
        "## Audit",
        "Every status change requires timestampUtc, actor, from, to, reason, and evidenceRef.",
    ])
    return "\n".join(lines) + "\n"


def generated_outputs(root: Path) -> dict[Path, str]:
    spec_dir = root / "docs" / "qa" / "spec"
    contract = load_yaml(spec_dir / "diagnostic-contract.yml")
    taxonomy = load_yaml(spec_dir / "category-taxonomy.yml")
    roster = load_yaml(spec_dir / "roster.yml")
    return {
        root / "docs" / "qa" / "schema" / "diagnostic-finding.schema.json": finding_schema(contract, taxonomy, roster),
        root / "docs" / "qa" / "schema" / "run-manifest.schema.json": run_manifest_schema(contract),
        root / "docs" / "qa" / "schema" / "diagnostic-event.schema.json": diagnostic_event_schema(contract),
        root / "docs" / "qa" / "templates" / "diagnostic-finding.md": render_template(contract),
        root / "docs" / "qa" / "diagnostic-contract.md": render_markdown_doc(contract, taxonomy, roster),
    }


def write_outputs(outputs: dict[Path, str], check: bool) -> list[str]:
    stale: list[str] = []
    for path, content in outputs.items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return stale


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated outputs are stale.")
    args = parser.parse_args()
    root = repo_root()
    try:
        stale = write_outputs(generated_outputs(root), args.check)
    except Exception as exc:
        print(json.dumps({"status": "fail", "error": str(exc)}, indent=2))
        return 1
    if stale:
        print(json.dumps({"status": "fail", "stale": stale}, indent=2))
        return 1
    print(json.dumps({"status": "pass", "checked": args.check}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
