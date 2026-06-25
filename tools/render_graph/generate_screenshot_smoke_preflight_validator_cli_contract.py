#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, load_json, repo_relative


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.schema.json"
VALIDATOR_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_CLI_ROWS = [
    "valid-vulkan-color-smoke-dry-run",
    "valid-webgpu-metadata-dry-run",
    "invalid-backend-dry-run",
    "unknown-device-without-reason-dry-run",
]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightValidatorCliContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightValidatorCliContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightValidatorCliContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightValidatorCliContractSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightValidatorCliContractSource.roadmap.acceptanceGates must match Phase 9 gates")

    policy = source.get("policy", {})
    for key in ("captureExecutionEnabled", "artifactWritesAllowed", "cliRuntimeBehaviorChanged", "cliRuntimeAuthoritative", "researchOnlyFeaturesAllowed", "generatedRuntimeHeaderChangeAllowed"):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.policy.{key} must be false")
    for key in ("schemaBackedCliRequired", "deterministicJsonRequired", "fixtureArgumentRequired", "reproCommandRequired", "executionRequiresExplicitFutureGate", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.policy.{key} must be true")

    rows = source.get("cliRows", [])
    row_ids = [row.get("id") for row in rows]
    if row_ids != REQUIRED_CLI_ROWS:
        errors.append("screenshotSmokePreflightValidatorCliContractSource.cliRows must match required CLI row order")
    if len(row_ids) != len(set(row_ids)):
        errors.append("screenshotSmokePreflightValidatorCliContractSource.cliRows contains duplicate ids")
    for row in rows:
        row_id = row.get("id")
        expected_command = f"python tools/screenshot_smoke.py --preflight-validate --fixture {row.get('fixture')}"
        if row.get("command") != expected_command:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.command must match fixture dry-run command")
        if row.get("expectedProcessStatus") != "pass":
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.expectedProcessStatus must be pass")
        if row.get("expectedValidationStatus") == "fail" and len(str(row.get("expectedError", "")).strip()) < 8:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.expectedError must be concrete")
        if row.get("expectedValidationStatus") == "pass" and row.get("expectedError"):
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.expectedError must be empty")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.commercialRelevance must be concrete")
        for key in ("researchOnly", "executableNow", "artifactWritesAllowed"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.{key} must be false")
        for key in ("broadHardwareRelevance", "backendPortabilityRequired"):
            if row.get(key) is not True:
                errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row_id}.{key} must be true")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightValidatorCliContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not VALIDATOR_CONTRACT.exists():
        errors.append(f"screenshotSmokePreflightValidatorCliContractSource missing validator contract: {repo_relative(VALIDATOR_CONTRACT)}")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokePreflightValidatorCliContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    if errors:
        return errors
    validator = load_json(VALIDATOR_CONTRACT)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if validator.get("counts", {}).get("validatorResultRows") != 12 or validator.get("counts", {}).get("executableValidatorRows") != 0:
        errors.append("screenshotSmokePreflightValidatorCliContractSource validator contract must remain blocked")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightValidatorCliContractSource requires blocked planned Phase 9 acceptance report")
    validator_rows = {row["fixture"]: row for row in validator.get("validatorResultRows", [])}
    for row in source.get("cliRows", []):
        validator_row = validator_rows.get(row.get("fixture"))
        if not validator_row:
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row.get('id')}.fixture must reference validator result")
            continue
        if row.get("expectedValidationStatus") != validator_row.get("expectedStatus"):
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row.get('id')}.expectedValidationStatus must match validator result")
        if row.get("expectedError") != validator_row.get("expectedError"):
            errors.append(f"screenshotSmokePreflightValidatorCliContractSource.cliRows.{row.get('id')}.expectedError must match validator result")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    validator = load_json(VALIDATOR_CONTRACT)
    rows = source["cliRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceValidatorContract": repo_relative(VALIDATOR_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "cliRows": rows,
        "counts": {
            "cliRows": len(rows),
            "positiveCliRows": sum(1 for row in rows if row["expectedValidationStatus"] == "pass"),
            "negativeCliRows": sum(1 for row in rows if row["expectedValidationStatus"] == "fail"),
            "expectedErrorRows": sum(1 for row in rows if row["expectedError"]),
            "runtimeBehaviorChanged": source["policy"]["cliRuntimeBehaviorChanged"],
            "executableCliRows": sum(1 for row in rows if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in rows if row["artifactWritesAllowed"]),
            "validatorResultRowsConsumed": validator.get("counts", {}).get("validatorResultRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightValidatorCliContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightValidatorCliContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {"cliRows": 4, "positiveCliRows": 2, "negativeCliRows": 2, "expectedErrorRows": 2, "validatorResultRowsConsumed": 12}.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightValidatorCliContract.{key} must be {expected}")
    for key in ("executableCliRows", "artifactWriteRowsEnabled"):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokePreflightValidatorCliContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightValidatorCliContract.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Screenshot Smoke Preflight Validator CLI Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-validator-cli-contract.json`. Do not hand-edit.",
        "",
        f"- CLI rows: `{counts['cliRows']}`",
        f"- Positive CLI rows: `{counts['positiveCliRows']}`",
        f"- Negative CLI rows: `{counts['negativeCliRows']}`",
        f"- Executable CLI rows: `{counts['executableCliRows']}`",
        f"- Artifact write rows enabled: `{counts['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{counts['runtimeBehaviorChanged']}`",
        "",
        "| Row | Fixture | Validation Status | Expected Error | Command |",
        "|---|---|---|---|---|",
    ]
    for row in report["cliRows"]:
        lines.append(f"| `{row['id']}` | `{row['fixture']}` | `{row['expectedValidationStatus']}` | `{row['expectedError']}` | `{row['command']}` |")
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(report, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(report)}
    stale: list[str] = []
    for path, content in outputs.items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(repo_relative(path))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return stale


def load_valid_report(source_path: Path = DEFAULT_SOURCE) -> tuple[dict[str, Any], list[str]]:
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    return report, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    report, errors = load_valid_report(source_path)
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated screenshot smoke preflight validator CLI contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "cliRows": report["counts"]["cliRows"],
        "positiveCliRows": report["counts"]["positiveCliRows"],
        "negativeCliRows": report["counts"]["negativeCliRows"],
        "expectedErrorRows": report["counts"]["expectedErrorRows"],
        "executableCliRows": report["counts"]["executableCliRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
