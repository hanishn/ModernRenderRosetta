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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.schema.json"
COMMAND_MATRIX = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
RUNNER_CAPABILITY_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_FIELDS = [
    "backend",
    "viewport",
    "scenario",
    "mode",
    "outputRoot",
    "metadataPath",
    "logPath",
    "reproCommandPath",
    "hashPath",
    "deviceIdentity",
    "driverIdentity",
    "runtimeVersion",
    "expectedArtifacts",
    "failurePolicy",
    "captureTimeout",
    "validationCommand",
]
UNKNOWN_ALLOWED_FIELDS = {"deviceIdentity", "driverIdentity", "runtimeVersion"}
REQUIRED_READINESS_GATES = ["tool-schema-validate", "tool-screenshot-smoke", "runtime-unchanged", "execution-preflight"]
SEVERITY_VALUES = ["blocker", "critical", "major", "minor", "info"]
PRIORITY_VALUES = ["critical", "high", "medium", "low", "none"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokeExecutionPreflightRequestContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(
            "screenshotSmokeExecutionPreflightRequestContractSource.roadmap.requiredAcceptedDependencies must be "
            f"{REQUIRED_DEPENDENCIES}"
        )
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokeExecutionPreflightRequestContractSource.roadmap.acceptanceGates must match Phase 9 gates")

    policy = source.get("policy", {})
    for key in (
        "captureExecutionEnabled",
        "artifactWritesAllowed",
        "preflightRuntimeBehaviorChanged",
        "preflightRuntimeAuthoritative",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.policy.{key} must be false")
    for key in (
        "schemaBackedRequestRequired",
        "dataDrivenRequestFieldsRequired",
        "executionRequiresExplicitFutureGate",
        "unknownValuesRequireReason",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.policy.{key} must be true")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    errors.extend(_duplicate_errors("screenshotSmokeExecutionPreflightRequestContractSource.readinessGates", gate_ids))
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.readinessGates missing {gate_id}")
    if not any(gate.get("status") == "blocked" for gate in source.get("readinessGates", [])):
        errors.append("screenshotSmokeExecutionPreflightRequestContractSource.readinessGates must include a blocked gate")

    field_ids = [row.get("id") for row in source.get("requestFieldRows", [])]
    errors.extend(_duplicate_errors("screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows", field_ids))
    if field_ids != REQUIRED_FIELDS:
        errors.append("screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows must match required field order")
    for row in source.get("requestFieldRows", []):
        row_id = row.get("id")
        if row.get("severity") not in SEVERITY_VALUES:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.severity is invalid")
        if row.get("priority") not in PRIORITY_VALUES:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.priority is invalid")
        if row.get("requiredBeforeExecution") is not True:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.requiredBeforeExecution must be true")
        if row.get("executableNow") is not False:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.executableNow must be false")
        if row.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.artifactWritesAllowed must be false")
        if row.get("researchOnly") is not False:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.researchOnly must be false")
        if row.get("broadHardwareRelevance") is not True:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.broadHardwareRelevance must be true")
        if row.get("backendPortabilityRequired") is not True:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.backendPortabilityRequired must be true")
        if row_id in UNKNOWN_ALLOWED_FIELDS:
            if row.get("allowUnknown") is not True:
                errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.allowUnknown must be true")
            if row.get("unknownRequiresReason") is not True:
                errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.unknownRequiresReason must be true")
            if len(str(row.get("unknownAllowedReason", "")).strip()) < 24:
                errors.append(
                    f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.unknownAllowedReason must be concrete"
                )
        elif row.get("allowUnknown") is not False:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.allowUnknown must be false")
        for key in ("blockedReason", "validationCommand", "commercialRelevance"):
            value = str(row.get(key, "")).strip()
            if len(value) < 24 or value.lower() in VAGUE_RELEVANCE:
                errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.{row_id}.{key} must be concrete")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if source.get("roadmap", {}).get("phase") not in milestone_ids:
        errors.append(
            "screenshotSmokeExecutionPreflightRequestContractSource.roadmap.phase references unknown milestone: "
            f"{source.get('roadmap', {}).get('phase')}"
        )
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokeExecutionPreflightRequestContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies() -> list[str]:
    errors: list[str] = []
    if not COMMAND_MATRIX.exists():
        errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource missing command matrix: {repo_relative(COMMAND_MATRIX)}")
    else:
        matrix = load_json(COMMAND_MATRIX)
        counts = matrix.get("counts", {})
        if counts.get("commandRows") != 648 or counts.get("executableRows") != 0:
            errors.append("screenshotSmokeExecutionPreflightRequestContractSource command matrix must have 648 rows and 0 executable rows")
    if not RUNNER_CAPABILITY_CONTRACT.exists():
        errors.append(
            f"screenshotSmokeExecutionPreflightRequestContractSource missing runner capability contract: {repo_relative(RUNNER_CAPABILITY_CONTRACT)}"
        )
    else:
        runner = load_json(RUNNER_CAPABILITY_CONTRACT)
        counts = runner.get("counts", {})
        if counts.get("capabilityRows") != 12 or counts.get("implementedExecutionCapabilities") != 0:
            errors.append("screenshotSmokeExecutionPreflightRequestContractSource runner capability contract must remain blocked")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokeExecutionPreflightRequestContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    else:
        report = load_json(PHASE9_ACCEPTANCE_REPORT)
        if report.get("status") != "blocked" or report.get("milestone", {}).get("roadmapStatus") != "planned":
            errors.append("screenshotSmokeExecutionPreflightRequestContractSource requires blocked planned Phase 9 acceptance report")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    matrix = load_json(COMMAND_MATRIX)
    runner = load_json(RUNNER_CAPABILITY_CONTRACT)
    rows = source["requestFieldRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceCommandMatrix": repo_relative(COMMAND_MATRIX),
        "sourceRunnerCapabilityContract": repo_relative(RUNNER_CAPABILITY_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "readinessGates": source["readinessGates"],
        "requestFieldRows": rows,
        "counts": {
            "requestFieldRows": len(rows),
            "requiredBeforeExecutionRows": sum(1 for row in rows if row["requiredBeforeExecution"]),
            "allowUnknownRows": sum(1 for row in rows if row["allowUnknown"]),
            "unknownRequiresReasonRows": sum(1 for row in rows if row["unknownRequiresReason"]),
            "executablePreflightRows": sum(1 for row in rows if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in rows if row["artifactWritesAllowed"]),
            "runtimeBehaviorChanged": source["policy"]["preflightRuntimeBehaviorChanged"],
            "researchOnlyFields": sum(1 for row in rows if row["researchOnly"]),
            "commercialRelevanceRows": sum(1 for row in rows if row["commercialRelevance"]),
            "severityPriorityRows": sum(1 for row in rows if row["severity"] and row["priority"]),
            "commandMatrixRows": matrix.get("counts", {}).get("commandRows", 0),
            "commandMatrixExecutableRows": matrix.get("counts", {}).get("executableRows", 0),
            "runnerCapabilityRows": runner.get("counts", {}).get("capabilityRows", 0),
            "runnerImplementedExecutionCapabilities": runner.get("counts", {}).get("implementedExecutionCapabilities", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokeExecutionPreflightRequestContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokeExecutionPreflightRequestContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("requestFieldRows") != len(REQUIRED_FIELDS):
        errors.append(f"screenshotSmokeExecutionPreflightRequestContract.requestFieldRows must be {len(REQUIRED_FIELDS)}")
    if counts.get("requiredBeforeExecutionRows") != counts.get("requestFieldRows"):
        errors.append("screenshotSmokeExecutionPreflightRequestContract.requiredBeforeExecutionRows must match requestFieldRows")
    if counts.get("allowUnknownRows") != len(UNKNOWN_ALLOWED_FIELDS):
        errors.append("screenshotSmokeExecutionPreflightRequestContract.allowUnknownRows must match environment identity fields")
    if counts.get("unknownRequiresReasonRows") != counts.get("allowUnknownRows"):
        errors.append("screenshotSmokeExecutionPreflightRequestContract.unknownRequiresReasonRows must match allowUnknownRows")
    for key in (
        "executablePreflightRows",
        "artifactWriteRowsEnabled",
        "researchOnlyFields",
        "commandMatrixExecutableRows",
        "runnerImplementedExecutionCapabilities",
    ):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokeExecutionPreflightRequestContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokeExecutionPreflightRequestContract.runtimeBehaviorChanged must remain false")
    if counts.get("commercialRelevanceRows") != counts.get("requestFieldRows"):
        errors.append("screenshotSmokeExecutionPreflightRequestContract.fields must all include commercial relevance")
    if counts.get("severityPriorityRows") != counts.get("requestFieldRows"):
        errors.append("screenshotSmokeExecutionPreflightRequestContract.fields must all include severity and priority")
    if counts.get("commandMatrixRows") != 648:
        errors.append("screenshotSmokeExecutionPreflightRequestContract.commandMatrixRows must remain 648")
    if counts.get("runnerCapabilityRows") != 12:
        errors.append("screenshotSmokeExecutionPreflightRequestContract.runnerCapabilityRows must remain 12")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Screenshot Smoke Execution Preflight Request Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-execution-preflight-request-contract.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Request field rows: `{counts['requestFieldRows']}`",
        f"- Allow-unknown rows: `{counts['allowUnknownRows']}`",
        f"- Executable preflight rows: `{counts['executablePreflightRows']}`",
        f"- Artifact write rows enabled: `{counts['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{counts['runtimeBehaviorChanged']}`",
        "",
        "## Request Fields",
        "",
        "| Field | Category | Unknown Allowed | Executable | Severity | Priority |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["requestFieldRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['allowUnknown']}` | `{row['executableNow']}` | "
            f"`{row['severity']}` | `{row['priority']}` |"
        )
    lines.extend(["", "## Readiness Gates", "", "| Gate | Status | Evidence |", "|---|---|---|"])
    for gate in report["readinessGates"]:
        lines.append(f"| `{gate['id']}` | `{gate['status']}` | {gate['evidence']} |")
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
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies()]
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
        errors.extend(f"stale generated screenshot smoke execution preflight request contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "requestFieldRows": report["counts"]["requestFieldRows"],
        "allowUnknownRows": report["counts"]["allowUnknownRows"],
        "unknownRequiresReasonRows": report["counts"]["unknownRequiresReasonRows"],
        "executablePreflightRows": report["counts"]["executablePreflightRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
        "commandMatrixRows": report["counts"]["commandMatrixRows"],
        "runnerCapabilityRows": report["counts"]["runnerCapabilityRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
