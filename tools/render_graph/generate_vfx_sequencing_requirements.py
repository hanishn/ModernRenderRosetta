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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "vfx-sequencing-requirements.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vfx-sequencing-requirements-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vfx-sequencing-requirements.schema.json"
PHASE7_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase7-image-quality-pipeline-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-8-vfx-sequencing"
REQUIRED_DEPENDENCIES = ["phase-7-image-quality-pipeline"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["vfx-requirements-approved", "sequence-schema-validate"]
REQUIRED_REQUIREMENT_CATEGORIES = ["authoring", "composition", "playback", "sequence-schema", "simulation"]
REQUIRED_TRACK_CATEGORIES = ["composition", "material", "simulation", "spawn", "transform"]
REQUIRED_READINESS_GATES = ["runtime-unchanged", "sequence-schema-validate", "vfx-requirements-approved"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "vfxSequencingRequirementsSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"vfxSequencingRequirementsSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVfxBehaviorChanged") is not False:
        errors.append("vfxSequencingRequirementsSource.policy.runtimeVfxBehaviorChanged must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("vfxSequencingRequirementsSource.policy.researchOnlyFeaturesAllowed must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("vfxSequencingRequirementsSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "dataDrivenSequenceSchemaRequired",
        "dataDrivenTimingRequired",
        "deterministicPlaybackRequired",
        "transparentCompositionPolicyRequired",
        "backendNeutralExecutionRequired",
        "asyncHooksAllowedOnlyWhenMeasured",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"vfxSequencingRequirementsSource.policy.{key} must be true")

    requirement_ids = [row.get("id") for row in source.get("requirementRows", [])]
    errors.extend(_duplicate_errors("vfxSequencingRequirementsSource.requirementRows", requirement_ids))
    requirement_categories = sorted(row.get("category") for row in source.get("requirementRows", []))
    if requirement_categories != REQUIRED_REQUIREMENT_CATEGORIES:
        errors.append(
            f"vfxSequencingRequirementsSource.requirementRows categories must be {REQUIRED_REQUIREMENT_CATEGORIES}: {requirement_categories}"
        )
    for row in source.get("requirementRows", []):
        requirement_id = row.get("id")
        if row.get("acceptanceGate") not in REQUIRED_GATES:
            errors.append(f"vfxSequencingRequirementsSource.requirementRows.{requirement_id}.acceptanceGate must match Phase 8 gates")
        if row.get("humanTweakable") is not True:
            errors.append(f"vfxSequencingRequirementsSource.requirementRows.{requirement_id}.humanTweakable must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequencingRequirementsSource.requirementRows.{requirement_id}.runtimeImplementationReady must be false")

    field_ids = [row.get("id") for row in source.get("sequenceSchemaFields", [])]
    errors.extend(_duplicate_errors("vfxSequencingRequirementsSource.sequenceSchemaFields", field_ids))
    for row in source.get("sequenceSchemaFields", []):
        field_id = row.get("id")
        if row.get("required") is not True:
            errors.append(f"vfxSequencingRequirementsSource.sequenceSchemaFields.{field_id}.required must be true")
        if row.get("humanTweakable") is not True:
            errors.append(f"vfxSequencingRequirementsSource.sequenceSchemaFields.{field_id}.humanTweakable must be true")
        if "schema" not in str(row.get("schemaPath", "")):
            errors.append(f"vfxSequencingRequirementsSource.sequenceSchemaFields.{field_id}.schemaPath must reference schema")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequencingRequirementsSource.sequenceSchemaFields.{field_id}.runtimeImplementationReady must be false")

    track_ids = [row.get("id") for row in source.get("trackTypeRows", [])]
    errors.extend(_duplicate_errors("vfxSequencingRequirementsSource.trackTypeRows", track_ids))
    track_categories = sorted(row.get("category") for row in source.get("trackTypeRows", []))
    if track_categories != REQUIRED_TRACK_CATEGORIES:
        errors.append(f"vfxSequencingRequirementsSource.trackTypeRows categories must be {REQUIRED_TRACK_CATEGORIES}: {track_categories}")
    for row in source.get("trackTypeRows", []):
        track_id = row.get("id")
        if row.get("deterministicPlaybackRequired") is not True:
            errors.append(f"vfxSequencingRequirementsSource.trackTypeRows.{track_id}.deterministicPlaybackRequired must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequencingRequirementsSource.trackTypeRows.{track_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"vfxSequencingRequirementsSource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("vfxSequencingRequirementsSource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        async_policy = str(row.get("asyncPolicy", ""))
        if "measured" not in async_policy and backend != "webgpu":
            errors.append(f"vfxSequencingRequirementsSource.backendParityRows.{backend}.asyncPolicy must require measured evidence")
        if backend == "webgpu" and row.get("asyncPolicy") != "full-rate-single-queue-baseline":
            errors.append("vfxSequencingRequirementsSource.backendParityRows.webgpu.asyncPolicy must be full-rate-single-queue-baseline")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequencingRequirementsSource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"vfxSequencingRequirementsSource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"vfxSequencingRequirementsSource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"vfxSequencingRequirementsSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("vfxSequencingRequirementsSource.roadmap.acceptanceGates must match Phase 8 gates")
    dependencies = roadmap.get("requiredAcceptedDependencies", [])
    if dependencies != REQUIRED_DEPENDENCIES:
        errors.append(f"vfxSequencingRequirementsSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if status_for(task_export, MILESTONE_ID) != "accepted":
        errors.append("vfxSequencingRequirementsSource.roadmap.phase must be accepted after acceptance report promotion")
    for dependency in dependencies:
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"vfxSequencingRequirementsSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    if not PHASE7_ACCEPTANCE_REPORT.exists():
        return [f"vfxSequencingRequirementsSource missing Phase 7 acceptance report: {repo_relative(PHASE7_ACCEPTANCE_REPORT)}"]
    report = load_json(PHASE7_ACCEPTANCE_REPORT)
    milestone = report.get("milestone", {})
    errors: list[str] = []
    if report.get("status") != "pass" or milestone.get("id") != "phase-7-image-quality-pipeline" or milestone.get("roadmapStatus") != "accepted":
        errors.append("vfxSequencingRequirementsSource requires accepted passing Phase 7 acceptance report")
    if milestone.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("phase7ImageQualityPipelineAcceptanceReport.runtimeImageQualityBehaviorChanged must remain false")
    if milestone.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("phase7ImageQualityPipelineAcceptanceReport.runtimeVrsBehaviorChanged must remain false")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "requirementRows": source["requirementRows"],
        "sequenceSchemaFields": source["sequenceSchemaFields"],
        "trackTypeRows": source["trackTypeRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "requirementRows": len(source["requirementRows"]),
            "sequenceSchemaFields": len(source["sequenceSchemaFields"]),
            "requiredSequenceSchemaFields": sum(1 for row in source["sequenceSchemaFields"] if row["required"]),
            "humanTweakableSequenceFields": sum(1 for row in source["sequenceSchemaFields"] if row["humanTweakable"]),
            "trackTypeRows": len(source["trackTypeRows"]),
            "deterministicTrackTypes": sum(1 for row in source["trackTypeRows"] if row["deterministicPlaybackRequired"]),
            "backendParityRows": len(source["backendParityRows"]),
            "asyncMeasuredOnlyBackends": sum(
                1
                for row in source["backendParityRows"]
                if "measured" in row["asyncPolicy"] or row["asyncPolicy"] == "full-rate-single-queue-baseline"
            ),
            "runtimeReadyRequirements": sum(1 for row in source["requirementRows"] if row["runtimeImplementationReady"]),
            "runtimeReadySequenceFields": sum(1 for row in source["sequenceSchemaFields"] if row["runtimeImplementationReady"]),
            "runtimeReadyTrackTypes": sum(1 for row in source["trackTypeRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "vfxSequencingRequirements")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"vfxSequencingRequirements.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("requiredSequenceSchemaFields") != counts.get("sequenceSchemaFields"):
        errors.append("vfxSequencingRequirements sequence schema fields must all be required")
    if counts.get("humanTweakableSequenceFields") != counts.get("sequenceSchemaFields"):
        errors.append("vfxSequencingRequirements sequence schema fields must all be human tweakable")
    if counts.get("deterministicTrackTypes") != counts.get("trackTypeRows"):
        errors.append("vfxSequencingRequirements track types must all require deterministic playback")
    if counts.get("asyncMeasuredOnlyBackends") != counts.get("backendParityRows"):
        errors.append("vfxSequencingRequirements backend rows must all require measured async policy or WebGPU baseline")
    for key in ("runtimeReadyRequirements", "runtimeReadySequenceFields", "runtimeReadyTrackTypes", "runtimeReadyBackends"):
        if counts.get(key) != 0:
            errors.append(f"vfxSequencingRequirements.{key} must remain 0")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# VFX Sequencing Requirements",
        "",
        "Generated from `data/render-graph/vfx-sequencing-requirements.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime VFX behavior changed: `{report['policy']['runtimeVfxBehaviorChanged']}`",
        f"- Data-driven sequence schema required: `{report['policy']['dataDrivenSequenceSchemaRequired']}`",
        f"- Deterministic playback required: `{report['policy']['deterministicPlaybackRequired']}`",
        f"- Transparent composition policy required: `{report['policy']['transparentCompositionPolicyRequired']}`",
        f"- Backend-neutral execution required: `{report['policy']['backendNeutralExecutionRequired']}`",
        "",
        "## Requirements",
        "",
        "| Requirement | Category | Gate | Human tweakable | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["requirementRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['acceptanceGate']}` | "
            f"`{row['humanTweakable']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Sequence Schema Fields", "", "| Field | Path | Type | Required | Human tweakable | Runtime ready |", "|---|---|---|---|---|---|"])
    for row in report["sequenceSchemaFields"]:
        lines.append(
            f"| `{row['id']}` | `{row['jsonPath']}` | `{row['dataType']}` | `{row['required']}` | "
            f"`{row['humanTweakable']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Track Types", "", "| Track | Category | Deterministic | Runtime ready |", "|---|---|---|---|"])
    for row in report["trackTypeRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['deterministicPlaybackRequired']}` | "
            f"`{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Async policy | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | "
            f"`{row['asyncPolicy']}` | `{row['runtimeImplementationReady']}` |"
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated VFX sequencing requirements artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "requirementRows": report["counts"]["requirementRows"],
        "sequenceSchemaFields": report["counts"]["sequenceSchemaFields"],
        "trackTypeRows": report["counts"]["trackTypeRows"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadyRequirements": report["counts"]["runtimeReadyRequirements"],
        "runtimeReadySequenceFields": report["counts"]["runtimeReadySequenceFields"],
        "runtimeReadyTrackTypes": report["counts"]["runtimeReadyTrackTypes"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
