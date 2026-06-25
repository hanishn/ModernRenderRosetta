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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "visibility-gpu-work-submission-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visibility-gpu-work-submission-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visibility-gpu-work-submission-inventory.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-6-visibility-gpu-work-submission"
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["visibility-correctness", "gpu-work-telemetry", "runtime-unchanged"]
ROADMAP_GATES = ["visibility-correctness", "gpu-work-telemetry"]
REQUIRED_VISIBILITY_CATEGORIES = [
    "camera-frustum-culling",
    "instance-transform-culling",
    "lod-selection-policy",
    "material-visibility-buckets",
    "mesh-bounds-validation",
]
REQUIRED_SUBMISSION_WORK_ITEMS = [
    "asset-bounds-upload-plan",
    "draw-batch-building",
    "gpu-work-budget-rows",
    "per-pass-draw-counts",
    "visible-instance-compaction",
]
REQUIRED_TELEMETRY_ROWS = [
    "cpu-cull-time",
    "culled-instance-count",
    "draw-count",
    "gpu-pass-time",
    "visible-instance-count",
]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "visibilityGpuWorkSubmissionInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"visibilityGpuWorkSubmissionInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVisibilityBehaviorChanged") is not False:
        errors.append("visibilityGpuWorkSubmissionInventorySource.policy.runtimeVisibilityBehaviorChanged must be false")
    if policy.get("runtimeSubmissionBehaviorChanged") is not False:
        errors.append("visibilityGpuWorkSubmissionInventorySource.policy.runtimeSubmissionBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("visibilityGpuWorkSubmissionInventorySource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "dataDrivenVisibilityRequired",
        "gpuWorkTelemetryRequired",
        "backendParityRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.policy.{key} must be true")

    visibility_ids = [row.get("id") for row in source.get("visibilityCategories", [])]
    if sorted(visibility_ids) != REQUIRED_VISIBILITY_CATEGORIES:
        errors.append(
            "visibilityGpuWorkSubmissionInventorySource.visibilityCategories must be "
            f"{REQUIRED_VISIBILITY_CATEGORIES}: {visibility_ids}"
        )
    errors.extend(_duplicate_errors("visibilityGpuWorkSubmissionInventorySource.visibilityCategories", visibility_ids))
    visibility_set = set(visibility_ids)
    for row in source.get("visibilityCategories", []):
        category_id = row.get("id")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.visibilityCategories.{category_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(
                f"visibilityGpuWorkSubmissionInventorySource.visibilityCategories.{category_id}.runtimeImplementationReady must be false"
            )

    submission_ids = [row.get("id") for row in source.get("submissionWorkItems", [])]
    if sorted(submission_ids) != REQUIRED_SUBMISSION_WORK_ITEMS:
        errors.append(
            "visibilityGpuWorkSubmissionInventorySource.submissionWorkItems must be "
            f"{REQUIRED_SUBMISSION_WORK_ITEMS}: {submission_ids}"
        )
    errors.extend(_duplicate_errors("visibilityGpuWorkSubmissionInventorySource.submissionWorkItems", submission_ids))
    for row in source.get("submissionWorkItems", []):
        item_id = row.get("id")
        visibility_category = row.get("visibilityCategory")
        if visibility_category not in visibility_set:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.{item_id} references unknown visibility category")
        if row.get("telemetryRequired") is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.{item_id}.telemetryRequired must be true")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.{item_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(
                f"visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.{item_id}.runtimeImplementationReady must be false"
            )

    telemetry_ids = [row.get("id") for row in source.get("telemetryRows", [])]
    if sorted(telemetry_ids) != REQUIRED_TELEMETRY_ROWS:
        errors.append(f"visibilityGpuWorkSubmissionInventorySource.telemetryRows must be {REQUIRED_TELEMETRY_ROWS}: {telemetry_ids}")
    errors.extend(_duplicate_errors("visibilityGpuWorkSubmissionInventorySource.telemetryRows", telemetry_ids))
    for row in source.get("telemetryRows", []):
        telemetry_id = row.get("id")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.telemetryRows.{telemetry_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.telemetryRows.{telemetry_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"visibilityGpuWorkSubmissionInventorySource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("visibilityGpuWorkSubmissionInventorySource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.backendParityRows.{backend}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"visibilityGpuWorkSubmissionInventorySource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"visibilityGpuWorkSubmissionInventorySource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != ROADMAP_GATES:
        errors.append("visibilityGpuWorkSubmissionInventorySource.roadmap.acceptanceGates must match Phase 6 gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"visibilityGpuWorkSubmissionInventorySource.roadmap.{dependency} must be accepted")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "visibilityCategories": source["visibilityCategories"],
        "submissionWorkItems": source["submissionWorkItems"],
        "telemetryRows": source["telemetryRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "visibilityCategories": len(source["visibilityCategories"]),
            "submissionWorkItems": len(source["submissionWorkItems"]),
            "telemetryRows": len(source["telemetryRows"]),
            "backendParityRows": len(source["backendParityRows"]),
            "webgpuCompatibleVisibilityCategories": sum(1 for row in source["visibilityCategories"] if row["webgpuCompatible"]),
            "telemetryRequiredSubmissionWorkItems": sum(1 for row in source["submissionWorkItems"] if row["telemetryRequired"]),
            "webgpuCompatibleTelemetryRows": sum(1 for row in source["telemetryRows"] if row["webgpuCompatible"]),
            "runtimeReadyVisibilityCategories": sum(1 for row in source["visibilityCategories"] if row["runtimeImplementationReady"]),
            "runtimeReadySubmissionWorkItems": sum(1 for row in source["submissionWorkItems"] if row["runtimeImplementationReady"]),
            "runtimeReadyTelemetryRows": sum(1 for row in source["telemetryRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "visibilityGpuWorkSubmissionInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"visibilityGpuWorkSubmissionInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyVisibilityCategories") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadyVisibilityCategories must remain 0")
    if counts.get("runtimeReadySubmissionWorkItems") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadySubmissionWorkItems must remain 0")
    if counts.get("runtimeReadyTelemetryRows") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadyTelemetryRows must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadyBackends must remain 0")
    if counts.get("webgpuCompatibleVisibilityCategories") != counts.get("visibilityCategories"):
        errors.append("visibilityGpuWorkSubmissionInventory visibility categories must all be WebGPU compatible")
    if counts.get("telemetryRequiredSubmissionWorkItems") != counts.get("submissionWorkItems"):
        errors.append("visibilityGpuWorkSubmissionInventory submission work items must all require telemetry")
    if counts.get("webgpuCompatibleTelemetryRows") != counts.get("telemetryRows"):
        errors.append("visibilityGpuWorkSubmissionInventory telemetry rows must all be WebGPU compatible")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Visibility and GPU Work Submission Inventory",
        "",
        "Generated from `data/render-graph/visibility-gpu-work-submission-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime visibility behavior changed: `{report['policy']['runtimeVisibilityBehaviorChanged']}`",
        f"- Runtime submission behavior changed: `{report['policy']['runtimeSubmissionBehaviorChanged']}`",
        f"- GPU work telemetry required: `{report['policy']['gpuWorkTelemetryRequired']}`",
        "",
        "## Visibility Categories",
        "",
        "| Category | Source | Evidence | WebGPU compatible | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["visibilityCategories"]:
        lines.append(
            f"| `{row['id']}` | `{row['source']}` | `{row['correctnessEvidence']}` | "
            f"`{row['webgpuCompatible']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Submission Work Items", "", "| Work item | Visibility category | Output | Telemetry | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["submissionWorkItems"]:
        lines.append(
            f"| `{row['id']}` | `{row['visibilityCategory']}` | `{row['submissionOutput']}` | "
            f"`{row['telemetryRequired']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Telemetry Rows", "", "| Row | Metric | Scope | Runtime ready |", "|---|---|---|---|"])
    for row in report["telemetryRows"]:
        lines.append(f"| `{row['id']}` | `{row['metric']}` | `{row['requiredScope']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | `{row['runtimeImplementationReady']}` |")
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_roadmap(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated visibility GPU work submission artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "visibilityCategories": report["counts"]["visibilityCategories"],
        "submissionWorkItems": report["counts"]["submissionWorkItems"],
        "telemetryRows": report["counts"]["telemetryRows"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadyVisibilityCategories": report["counts"]["runtimeReadyVisibilityCategories"],
        "runtimeReadySubmissionWorkItems": report["counts"]["runtimeReadySubmissionWorkItems"],
        "runtimeReadyTelemetryRows": report["counts"]["runtimeReadyTelemetryRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
