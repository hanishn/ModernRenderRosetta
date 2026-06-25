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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-runner-capability-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-runner-capability-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-runner-capability-contract.schema.json"
COMMAND_MATRIX = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_CAPABILITIES = [
    "capture-execution",
    "backend-selection",
    "viewport-selection",
    "scenario-selection",
    "mode-selection",
    "artifact-hash",
    "metadata-write",
    "log-write",
    "output-path-resolution",
    "runner-config-validation",
    "non-executing-dry-run",
    "failure-reporting",
]
REQUIRED_READINESS_GATES = ["tool-schema-validate", "tool-screenshot-smoke", "runtime-unchanged", "capture-execution"]
SEVERITY_VALUES = ["blocker", "critical", "major", "minor", "info"]
PRIORITY_VALUES = ["critical", "high", "medium", "low", "none"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokeRunnerCapabilityContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokeRunnerCapabilityContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokeRunnerCapabilityContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(
            "screenshotSmokeRunnerCapabilityContractSource.roadmap.requiredAcceptedDependencies must be "
            f"{REQUIRED_DEPENDENCIES}"
        )
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokeRunnerCapabilityContractSource.roadmap.acceptanceGates must match Phase 9 gates")

    policy = source.get("policy", {})
    for key in (
        "captureExecutionEnabled",
        "runnerRuntimeBehaviorChanged",
        "runnerRuntimeAuthoritative",
        "artifactWritesAllowed",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.policy.{key} must be false")
    for key in (
        "capabilityDefinitionsDataDriven",
        "schemaBackedCapabilitiesRequired",
        "dryRunOnly",
        "executionRequiresExplicitFutureGate",
        "realScreenshotArtifactsRequiredBeforeAcceptance",
        "backendParityEvidenceRequiredBeforeAcceptance",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.policy.{key} must be true")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    errors.extend(_duplicate_errors("screenshotSmokeRunnerCapabilityContractSource.readinessGates", gate_ids))
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.readinessGates missing {gate_id}")
    if not any(gate.get("status") == "blocked" for gate in source.get("readinessGates", [])):
        errors.append("screenshotSmokeRunnerCapabilityContractSource.readinessGates must include a blocked gate")

    capability_ids = [row.get("id") for row in source.get("capabilityRows", [])]
    errors.extend(_duplicate_errors("screenshotSmokeRunnerCapabilityContractSource.capabilityRows", capability_ids))
    if capability_ids != REQUIRED_CAPABILITIES:
        errors.append("screenshotSmokeRunnerCapabilityContractSource.capabilityRows must match required capability order")
    for row in source.get("capabilityRows", []):
        row_id = row.get("id")
        if row.get("severity") not in SEVERITY_VALUES:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.severity is invalid")
        if row.get("priority") not in PRIORITY_VALUES:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.priority is invalid")
        if row.get("executableNow") is not False:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.executableNow must be false")
        if row.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.artifactWritesAllowed must be false")
        if row.get("researchOnly") is not False:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.researchOnly must be false")
        if row.get("broadHardwareRelevance") is not True:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.broadHardwareRelevance must be true")
        if row.get("backendPortabilityRequired") is not True:
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.backendPortabilityRequired must be true")
        for key in ("blockedReason", "validationCommand", "commercialRelevance"):
            value = str(row.get(key, "")).strip()
            if len(value) < 24 or value.lower() in VAGUE_RELEVANCE:
                errors.append(f"screenshotSmokeRunnerCapabilityContractSource.capabilityRows.{row_id}.{key} must be concrete")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if source.get("roadmap", {}).get("phase") not in milestone_ids:
        errors.append(
            "screenshotSmokeRunnerCapabilityContractSource.roadmap.phase references unknown milestone: "
            f"{source.get('roadmap', {}).get('phase')}"
        )
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokeRunnerCapabilityContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokeRunnerCapabilityContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies() -> list[str]:
    errors: list[str] = []
    if not COMMAND_MATRIX.exists():
        errors.append(f"screenshotSmokeRunnerCapabilityContractSource missing command matrix: {repo_relative(COMMAND_MATRIX)}")
    else:
        matrix = load_json(COMMAND_MATRIX)
        counts = matrix.get("counts", {})
        if counts.get("commandRows") != 648 or counts.get("executableRows") != 0:
            errors.append("screenshotSmokeRunnerCapabilityContractSource command matrix must have 648 rows and 0 executable rows")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokeRunnerCapabilityContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    else:
        report = load_json(PHASE9_ACCEPTANCE_REPORT)
        if report.get("status") != "blocked" or report.get("milestone", {}).get("roadmapStatus") != "planned":
            errors.append("screenshotSmokeRunnerCapabilityContractSource requires blocked planned Phase 9 acceptance report")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    matrix = load_json(COMMAND_MATRIX)
    capability_rows = source["capabilityRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceCommandMatrix": repo_relative(COMMAND_MATRIX),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "readinessGates": source["readinessGates"],
        "capabilityRows": capability_rows,
        "counts": {
            "capabilityRows": len(capability_rows),
            "requiredBeforeExecutionRows": sum(1 for row in capability_rows if row["requiredBeforeExecution"]),
            "implementedRows": sum(1 for row in capability_rows if row["implemented"]),
            "implementedExecutionCapabilities": sum(
                1 for row in capability_rows if row["implemented"] and row["requiredBeforeExecution"]
            ),
            "executableRows": sum(1 for row in capability_rows if row["executableNow"]),
            "artifactWriteCapabilitiesEnabled": sum(1 for row in capability_rows if row["artifactWritesAllowed"]),
            "blockedCapabilities": sum(1 for row in capability_rows if row["blockedReason"]),
            "runtimeBehaviorChanged": source["policy"]["runnerRuntimeBehaviorChanged"],
            "researchOnlyCapabilities": sum(1 for row in capability_rows if row["researchOnly"]),
            "commercialRelevanceRows": sum(1 for row in capability_rows if row["commercialRelevance"]),
            "severityPriorityRows": sum(1 for row in capability_rows if row["severity"] and row["priority"]),
            "commandMatrixRows": matrix.get("counts", {}).get("commandRows", 0),
            "commandMatrixExecutableRows": matrix.get("counts", {}).get("executableRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokeRunnerCapabilityContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokeRunnerCapabilityContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("capabilityRows") != len(REQUIRED_CAPABILITIES):
        errors.append(f"screenshotSmokeRunnerCapabilityContract.capabilityRows must be {len(REQUIRED_CAPABILITIES)}")
    for key in (
        "implementedExecutionCapabilities",
        "executableRows",
        "artifactWriteCapabilitiesEnabled",
        "researchOnlyCapabilities",
        "commandMatrixExecutableRows",
    ):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokeRunnerCapabilityContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokeRunnerCapabilityContract.runtimeBehaviorChanged must remain false")
    if counts.get("blockedCapabilities") != counts.get("capabilityRows"):
        errors.append("screenshotSmokeRunnerCapabilityContract.blockedCapabilities must match capabilityRows")
    if counts.get("commercialRelevanceRows") != counts.get("capabilityRows"):
        errors.append("screenshotSmokeRunnerCapabilityContract.capabilities must all include commercial relevance")
    if counts.get("severityPriorityRows") != counts.get("capabilityRows"):
        errors.append("screenshotSmokeRunnerCapabilityContract.capabilities must all include severity and priority")
    if counts.get("commandMatrixRows") != 648:
        errors.append("screenshotSmokeRunnerCapabilityContract.commandMatrixRows must remain 648")
    for row in report.get("capabilityRows", []):
        row_id = row.get("id")
        if row.get("id") != "non-executing-dry-run" and row.get("implemented") is not False:
            errors.append(f"screenshotSmokeRunnerCapabilityContract.capabilityRows.{row_id}.implemented must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Screenshot Smoke Runner Capability Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-runner-capability-contract.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Capability rows: `{counts['capabilityRows']}`",
        f"- Implemented execution capabilities: `{counts['implementedExecutionCapabilities']}`",
        f"- Executable rows: `{counts['executableRows']}`",
        f"- Artifact write capabilities enabled: `{counts['artifactWriteCapabilitiesEnabled']}`",
        f"- Runtime behavior changed: `{counts['runtimeBehaviorChanged']}`",
        "",
        "## Capabilities",
        "",
        "| Capability | Category | Implemented | Executable | Severity | Priority |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["capabilityRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['implemented']}` | `{row['executableNow']}` | "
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
        errors.extend(f"stale generated screenshot smoke runner capability contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "capabilityRows": report["counts"]["capabilityRows"],
        "implementedExecutionCapabilities": report["counts"]["implementedExecutionCapabilities"],
        "executableRows": report["counts"]["executableRows"],
        "artifactWriteCapabilitiesEnabled": report["counts"]["artifactWriteCapabilitiesEnabled"],
        "blockedCapabilities": report["counts"]["blockedCapabilities"],
        "commandMatrixRows": report["counts"]["commandMatrixRows"],
        "commandMatrixExecutableRows": report["counts"]["commandMatrixExecutableRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
