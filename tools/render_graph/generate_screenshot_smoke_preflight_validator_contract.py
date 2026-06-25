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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-validator-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-validator-contract.schema.json"
PREFLIGHT_REQUEST_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json"
FIXTURE_MATRIX = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_RULES = [
    "backend-in-command-matrix",
    "mode-in-command-matrix",
    "viewport-in-artifact-manifest",
    "scenario-in-artifact-manifest",
    "unknown-field-has-reason",
    "output-root-under-build",
    "expected-artifacts-non-empty",
    "capture-timeout-data-defined",
]
VALIDATOR_COMMAND = "python tools/render_graph/generate_screenshot_smoke_preflight_validator_contract.py --check"
SEVERITY_VALUES = {"blocker", "critical", "major", "minor", "info"}
PRIORITY_VALUES = {"critical", "high", "medium", "low", "none"}
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightValidatorContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightValidatorContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightValidatorContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightValidatorContractSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightValidatorContractSource.roadmap.acceptanceGates must match Phase 9 gates")

    policy = source.get("policy", {})
    for key in (
        "captureExecutionEnabled",
        "artifactWritesAllowed",
        "validatorRuntimeBehaviorChanged",
        "validatorRuntimeAuthoritative",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.policy.{key} must be false")
    for key in (
        "schemaBackedValidatorRequired",
        "fixtureResultsRequired",
        "negativeFixturesMustFail",
        "positiveFixturesMustPass",
        "unknownValuesRequireReason",
        "executionRequiresExplicitFutureGate",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.policy.{key} must be true")

    rules = source.get("validationRuleRows", [])
    rule_ids = [row.get("id") for row in rules]
    errors.extend(_duplicate_errors("screenshotSmokePreflightValidatorContractSource.validationRuleRows", rule_ids))
    if rule_ids != REQUIRED_RULES:
        errors.append("screenshotSmokePreflightValidatorContractSource.validationRuleRows must match required rule order")
    for row in rules:
        row_id = row.get("id")
        if row.get("severity") not in SEVERITY_VALUES:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.severity is invalid")
        if row.get("priority") not in PRIORITY_VALUES:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.priority is invalid")
        if len(str(row.get("expectedError", "")).strip()) < 8:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.expectedError must be concrete")
        if str(row.get("validationCommand", "")).strip() != VALIDATOR_COMMAND:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.validationCommand must use validator contract check")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.commercialRelevance must be concrete")
        for key in ("researchOnly", "executableNow", "artifactWritesAllowed"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.{key} must be false")
        for key in ("broadHardwareRelevance", "backendPortabilityRequired"):
            if row.get(key) is not True:
                errors.append(f"screenshotSmokePreflightValidatorContractSource.validationRuleRows.{row_id}.{key} must be true")

    results = source.get("validatorResultRows", [])
    result_ids = [row.get("fixture") for row in results]
    errors.extend(_duplicate_errors("screenshotSmokePreflightValidatorContractSource.validatorResultRows", result_ids))
    for row in results:
        fixture = row.get("fixture")
        expected_status = row.get("expectedStatus")
        expected_error = str(row.get("expectedError", "")).strip()
        if expected_status == "pass" and expected_error:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.expectedError must be empty")
        if expected_status == "fail" and len(expected_error) < 8:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.expectedError must be concrete")
        if expected_status == "blocked":
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.expectedStatus must not be blocked")
        if row.get("reproCommand") != VALIDATOR_COMMAND:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.reproCommand must use validator contract check")
        if row.get("executableNow") is not False:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.executableNow must be false")
        if row.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture}.artifactWritesAllowed must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if source.get("roadmap", {}).get("phase") not in milestone_ids:
        errors.append(f"screenshotSmokePreflightValidatorContractSource.roadmap.phase references unknown milestone: {source.get('roadmap', {}).get('phase')}")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightValidatorContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightValidatorContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for label, path in (
        ("preflight request contract", PREFLIGHT_REQUEST_CONTRACT),
        ("fixture matrix", FIXTURE_MATRIX),
        ("Phase 9 report", PHASE9_ACCEPTANCE_REPORT),
    ):
        if not path.exists():
            errors.append(f"screenshotSmokePreflightValidatorContractSource missing {label}: {repo_relative(path)}")
    if errors:
        return errors
    preflight = load_json(PREFLIGHT_REQUEST_CONTRACT)
    fixtures = load_json(FIXTURE_MATRIX)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if preflight.get("counts", {}).get("requestFieldRows") != 16 or preflight.get("counts", {}).get("executablePreflightRows") != 0:
        errors.append("screenshotSmokePreflightValidatorContractSource preflight request contract must remain blocked")
    if fixtures.get("counts", {}).get("fixtureRows") != 12 or fixtures.get("counts", {}).get("executableFixtureRows") != 0:
        errors.append("screenshotSmokePreflightValidatorContractSource fixture matrix must remain blocked")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightValidatorContractSource requires blocked planned Phase 9 acceptance report")

    fixture_by_id = {row["id"]: row for row in fixtures.get("fixtureRows", [])}
    rule_errors = {row["expectedError"] for row in source.get("validationRuleRows", [])}
    result_by_fixture = {row["fixture"]: row for row in source.get("validatorResultRows", [])}
    if list(result_by_fixture) != list(fixture_by_id):
        errors.append("screenshotSmokePreflightValidatorContractSource.validatorResultRows must cover fixture matrix order exactly")
    for fixture_id, fixture in fixture_by_id.items():
        result = result_by_fixture.get(fixture_id)
        if not result:
            continue
        expected_status = "pass" if fixture.get("kind") == "positive" else "fail"
        if result.get("expectedStatus") != expected_status:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture_id}.expectedStatus must be {expected_status}")
        if result.get("expectedError") != fixture.get("expectedError"):
            errors.append(f"screenshotSmokePreflightValidatorContractSource.validatorResultRows.{fixture_id}.expectedError must match fixture matrix")
        if fixture.get("kind") == "negative" and fixture.get("expectedError") not in rule_errors:
            errors.append(f"screenshotSmokePreflightValidatorContractSource.fixtureRows.{fixture_id}.expectedError has no validation rule")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    preflight = load_json(PREFLIGHT_REQUEST_CONTRACT)
    fixtures = load_json(FIXTURE_MATRIX)
    rules = source["validationRuleRows"]
    results = source["validatorResultRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourcePreflightRequestContract": repo_relative(PREFLIGHT_REQUEST_CONTRACT),
        "sourceFixtureMatrix": repo_relative(FIXTURE_MATRIX),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "validationRuleRows": rules,
        "validatorResultRows": results,
        "counts": {
            "validationRuleRows": len(rules),
            "validatorResultRows": len(results),
            "passResultRows": sum(1 for row in results if row["expectedStatus"] == "pass"),
            "failResultRows": sum(1 for row in results if row["expectedStatus"] == "fail"),
            "blockedResultRows": sum(1 for row in results if row["expectedStatus"] == "blocked"),
            "expectedErrorRows": sum(1 for row in results if row["expectedError"]),
            "runtimeBehaviorChanged": source["policy"]["validatorRuntimeBehaviorChanged"],
            "executableValidatorRows": sum(1 for row in results if row["executableNow"]) + sum(1 for row in rules if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in results if row["artifactWritesAllowed"]) + sum(1 for row in rules if row["artifactWritesAllowed"]),
            "researchOnlyRules": sum(1 for row in rules if row["researchOnly"]),
            "fixtureRowsConsumed": fixtures.get("counts", {}).get("fixtureRows", 0),
            "preflightRequestFieldRowsConsumed": preflight.get("counts", {}).get("requestFieldRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightValidatorContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightValidatorContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    expected_counts = {
        "validationRuleRows": 8,
        "validatorResultRows": 12,
        "passResultRows": 4,
        "failResultRows": 8,
        "expectedErrorRows": 8,
        "fixtureRowsConsumed": 12,
        "preflightRequestFieldRowsConsumed": 16,
    }
    for key, expected in expected_counts.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightValidatorContract.{key} must be {expected}")
    for key in ("blockedResultRows", "executableValidatorRows", "artifactWriteRowsEnabled", "researchOnlyRules"):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokePreflightValidatorContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightValidatorContract.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Screenshot Smoke Preflight Validator Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-validator-contract.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Validation rule rows: `{counts['validationRuleRows']}`",
        f"- Validator result rows: `{counts['validatorResultRows']}`",
        f"- Pass result rows: `{counts['passResultRows']}`",
        f"- Fail result rows: `{counts['failResultRows']}`",
        f"- Executable validator rows: `{counts['executableValidatorRows']}`",
        f"- Artifact write rows enabled: `{counts['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{counts['runtimeBehaviorChanged']}`",
        "",
        "## Validation Rules",
        "",
        "| Rule | Expected Error | Severity | Priority | Executable |",
        "|---|---|---|---|---|",
    ]
    for row in report["validationRuleRows"]:
        lines.append(f"| `{row['id']}` | `{row['expectedError']}` | `{row['severity']}` | `{row['priority']}` | `{row['executableNow']}` |")
    lines.extend(["", "## Fixture Results", "", "| Fixture | Expected Status | Expected Error | Executable |", "|---|---|---|---|"])
    for row in report["validatorResultRows"]:
        lines.append(f"| `{row['fixture']}` | `{row['expectedStatus']}` | `{row['expectedError']}` | `{row['executableNow']}` |")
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
        errors.extend(f"stale generated screenshot smoke preflight validator contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "validationRuleRows": report["counts"]["validationRuleRows"],
        "validatorResultRows": report["counts"]["validatorResultRows"],
        "passResultRows": report["counts"]["passResultRows"],
        "failResultRows": report["counts"]["failResultRows"],
        "expectedErrorRows": report["counts"]["expectedErrorRows"],
        "executableValidatorRows": report["counts"]["executableValidatorRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
        "fixtureRowsConsumed": report["counts"]["fixtureRowsConsumed"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
