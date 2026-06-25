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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "vfx-sequence-schema-validation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vfx-sequence-schema-validation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vfx-sequence-schema-validation.schema.json"
REQUIREMENTS_REPORT = ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.json"
OUTPUT = ROOT / "docs" / "render-graph" / "vfx-sequence-schema-validation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "vfx-sequence-schema-validation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-8-vfx-sequencing"
REQUIRED_DEPENDENCIES = ["phase-7-image-quality-pipeline"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["vfx-requirements-approved", "sequence-schema-validate"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def _requirements() -> dict[str, Any]:
    return load_json(REQUIREMENTS_REPORT)


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "vfxSequenceSchemaValidationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"vfxSequenceSchemaValidationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVfxBehaviorChanged") is not False:
        errors.append("vfxSequenceSchemaValidationSource.policy.runtimeVfxBehaviorChanged must be false")
    if policy.get("sampleSequencesAreRuntimeAuthoritative") is not False:
        errors.append("vfxSequenceSchemaValidationSource.policy.sampleSequencesAreRuntimeAuthoritative must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("vfxSequenceSchemaValidationSource.policy.researchOnlyFeaturesAllowed must be false")
    for key in (
        "deterministicPlaybackRequired",
        "dataDrivenTimingRequired",
        "dataDrivenEasingRequired",
        "compositionPolicyCoverageRequired",
        "backendParityRequired",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"vfxSequenceSchemaValidationSource.policy.{key} must be true")

    sample_ids = [row.get("id") for row in source.get("sampleSequenceRows", [])]
    errors.extend(_duplicate_errors("vfxSequenceSchemaValidationSource.sampleSequenceRows", sample_ids))
    for row in source.get("sampleSequenceRows", []):
        sample_id = row.get("id")
        if row.get("durationSeconds", 0) <= 0:
            errors.append(f"vfxSequenceSchemaValidationSource.sampleSequenceRows.{sample_id}.durationSeconds must be positive")
        if not row.get("deterministicPlaybackFixture"):
            errors.append(f"vfxSequenceSchemaValidationSource.sampleSequenceRows.{sample_id}.deterministicPlaybackFixture must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequenceSchemaValidationSource.sampleSequenceRows.{sample_id}.runtimeImplementationReady must be false")

    timing_ids = [row.get("id") for row in source.get("timingValidationRows", [])]
    errors.extend(_duplicate_errors("vfxSequenceSchemaValidationSource.timingValidationRows", timing_ids))
    for row in source.get("timingValidationRows", []):
        timing_id = row.get("id")
        if row.get("failureMode") != "reject":
            errors.append(f"vfxSequenceSchemaValidationSource.timingValidationRows.{timing_id}.failureMode must be reject")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequenceSchemaValidationSource.timingValidationRows.{timing_id}.runtimeImplementationReady must be false")

    easing_ids = [row.get("id") for row in source.get("easingValidationRows", [])]
    errors.extend(_duplicate_errors("vfxSequenceSchemaValidationSource.easingValidationRows", easing_ids))
    for row in source.get("easingValidationRows", []):
        easing_id = row.get("id")
        if row.get("requiresDataDefinition") is not True:
            errors.append(f"vfxSequenceSchemaValidationSource.easingValidationRows.{easing_id}.requiresDataDefinition must be true")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"vfxSequenceSchemaValidationSource.easingValidationRows.{easing_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequenceSchemaValidationSource.easingValidationRows.{easing_id}.runtimeImplementationReady must be false")

    composition_ids = [row.get("id") for row in source.get("compositionPolicyRows", [])]
    errors.extend(_duplicate_errors("vfxSequenceSchemaValidationSource.compositionPolicyRows", composition_ids))
    for row in source.get("compositionPolicyRows", []):
        policy_id = row.get("id")
        for key in ("blendMode", "sortPolicy", "depthPolicy"):
            if not row.get(key):
                errors.append(f"vfxSequenceSchemaValidationSource.compositionPolicyRows.{policy_id}.{key} must be non-empty")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"vfxSequenceSchemaValidationSource.compositionPolicyRows.{policy_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequenceSchemaValidationSource.compositionPolicyRows.{policy_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"vfxSequenceSchemaValidationSource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("vfxSequenceSchemaValidationSource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenAsyncUnavailable"):
            errors.append(f"vfxSequenceSchemaValidationSource.backendParityRows.{backend}.fallbackWhenAsyncUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vfxSequenceSchemaValidationSource.backendParityRows.{backend}.runtimeImplementationReady must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"vfxSequenceSchemaValidationSource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"vfxSequenceSchemaValidationSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("vfxSequenceSchemaValidationSource.roadmap.acceptanceGates must match Phase 8 gates")
    dependencies = roadmap.get("requiredAcceptedDependencies", [])
    if dependencies != REQUIRED_DEPENDENCIES:
        errors.append(f"vfxSequenceSchemaValidationSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if status_for(task_export, MILESTONE_ID) != "accepted":
        errors.append("vfxSequenceSchemaValidationSource.roadmap.phase must be accepted after acceptance report promotion")
    for dependency in dependencies:
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"vfxSequenceSchemaValidationSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    if not REQUIREMENTS_REPORT.exists():
        return [f"vfxSequenceSchemaValidationSource missing VFX requirements report: {repo_relative(REQUIREMENTS_REPORT)}"]
    requirements = _requirements()
    errors: list[str] = []
    if requirements.get("id") != "phase-8-vfx-sequencing-requirements":
        errors.append("vfxSequenceSchemaValidationSource requires Phase 8 VFX sequencing requirements report")
    if requirements.get("policy", {}).get("runtimeVfxBehaviorChanged") is not False:
        errors.append("vfxSequencingRequirements.runtimeVfxBehaviorChanged must remain false")
    if requirements.get("counts", {}).get("runtimeReadySequenceFields") != 0:
        errors.append("vfxSequencingRequirements.runtimeReadySequenceFields must remain 0")
    required_fields = {row.get("id") for row in requirements.get("sequenceSchemaFields", [])}
    required_tracks = {row.get("id") for row in requirements.get("trackTypeRows", [])}
    covered_fields = {field for row in source.get("sampleSequenceRows", []) for field in row.get("coveredSchemaFields", [])}
    covered_tracks = {track for row in source.get("sampleSequenceRows", []) for track in row.get("coveredTrackTypes", [])}
    if covered_fields != required_fields:
        errors.append("vfxSequenceSchemaValidationSource.sampleSequenceRows must cover requirements sequence schema fields exactly")
    if covered_tracks != required_tracks:
        errors.append("vfxSequenceSchemaValidationSource.sampleSequenceRows must cover requirements track types exactly")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    covered_fields = {field for row in source["sampleSequenceRows"] for field in row["coveredSchemaFields"]}
    covered_tracks = {track for row in source["sampleSequenceRows"] for track in row["coveredTrackTypes"]}
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "sourceRequirements": source["sourceRequirements"],
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "sampleSequenceRows": source["sampleSequenceRows"],
        "timingValidationRows": source["timingValidationRows"],
        "easingValidationRows": source["easingValidationRows"],
        "compositionPolicyRows": source["compositionPolicyRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "sampleSequences": len(source["sampleSequenceRows"]),
            "timingValidationRows": len(source["timingValidationRows"]),
            "easingValidationRows": len(source["easingValidationRows"]),
            "compositionPolicyRows": len(source["compositionPolicyRows"]),
            "backendParityRows": len(source["backendParityRows"]),
            "schemaFieldsCovered": len(covered_fields),
            "trackTypesCovered": len(covered_tracks),
            "deterministicPlaybackFixtures": sum(1 for row in source["sampleSequenceRows"] if row["deterministicPlaybackFixture"]),
            "rejectingTimingRules": sum(1 for row in source["timingValidationRows"] if row["failureMode"] == "reject"),
            "dataDefinedEasingRows": sum(1 for row in source["easingValidationRows"] if row["requiresDataDefinition"]),
            "webgpuCompatibleEasingRows": sum(1 for row in source["easingValidationRows"] if row["webgpuCompatible"]),
            "webgpuCompatibleCompositionRows": sum(1 for row in source["compositionPolicyRows"] if row["webgpuCompatible"]),
            "fallbackBackendRows": sum(1 for row in source["backendParityRows"] if row["fallbackWhenAsyncUnavailable"]),
            "runtimeReadySampleSequences": sum(1 for row in source["sampleSequenceRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyTimingRows": sum(1 for row in source["timingValidationRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyEasingRows": sum(1 for row in source["easingValidationRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyCompositionRows": sum(1 for row in source["compositionPolicyRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "vfxSequenceSchemaValidation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"vfxSequenceSchemaValidation.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("deterministicPlaybackFixtures") != counts.get("sampleSequences"):
        errors.append("vfxSequenceSchemaValidation sample sequences must all declare deterministic playback fixtures")
    if counts.get("rejectingTimingRules") != counts.get("timingValidationRows"):
        errors.append("vfxSequenceSchemaValidation timing validation rows must all reject invalid data")
    if counts.get("dataDefinedEasingRows") != counts.get("easingValidationRows"):
        errors.append("vfxSequenceSchemaValidation easing rows must all require data definitions")
    if counts.get("webgpuCompatibleEasingRows") != counts.get("easingValidationRows"):
        errors.append("vfxSequenceSchemaValidation easing rows must all be WebGPU compatible")
    if counts.get("webgpuCompatibleCompositionRows") != counts.get("compositionPolicyRows"):
        errors.append("vfxSequenceSchemaValidation composition rows must all be WebGPU compatible")
    if counts.get("fallbackBackendRows") != counts.get("backendParityRows"):
        errors.append("vfxSequenceSchemaValidation backend rows must all declare async fallback")
    for key in (
        "runtimeReadySampleSequences",
        "runtimeReadyTimingRows",
        "runtimeReadyEasingRows",
        "runtimeReadyCompositionRows",
        "runtimeReadyBackends",
    ):
        if counts.get(key) != 0:
            errors.append(f"vfxSequenceSchemaValidation.{key} must remain 0")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# VFX Sequence Schema Validation",
        "",
        "Generated from `data/render-graph/vfx-sequence-schema-validation.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime VFX behavior changed: `{report['policy']['runtimeVfxBehaviorChanged']}`",
        f"- Sample sequences runtime authoritative: `{report['policy']['sampleSequencesAreRuntimeAuthoritative']}`",
        f"- Data-driven timing required: `{report['policy']['dataDrivenTimingRequired']}`",
        f"- Data-driven easing required: `{report['policy']['dataDrivenEasingRequired']}`",
        "",
        "## Sample Sequences",
        "",
        "| Sample | Duration | Track coverage | Runtime ready |",
        "|---|---|---|---|",
    ]
    for row in report["sampleSequenceRows"]:
        lines.append(f"| `{row['id']}` | `{row['durationSeconds']}` | `{', '.join(row['coveredTrackTypes'])}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Timing Rules", "", "| Rule | Path | Failure | Runtime ready |", "|---|---|---|---|"])
    for row in report["timingValidationRows"]:
        lines.append(f"| `{row['id']}` | `{row['jsonPath']}` | `{row['failureMode']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Easing Rules", "", "| Easing | Category | Data-defined | WebGPU | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["easingValidationRows"]:
        lines.append(f"| `{row['id']}` | `{row['category']}` | `{row['requiresDataDefinition']}` | `{row['webgpuCompatible']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Composition Policies", "", "| Policy | Blend | Sort | Depth | WebGPU | Runtime ready |", "|---|---|---|---|---|---|"])
    for row in report["compositionPolicyRows"]:
        lines.append(f"| `{row['id']}` | `{row['blendMode']}` | `{row['sortPolicy']}` | `{row['depthPolicy']}` | `{row['webgpuCompatible']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Async fallback | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | `{row['fallbackWhenAsyncUnavailable']}` | `{row['runtimeImplementationReady']}` |")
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
        errors.extend(f"stale generated VFX sequence schema validation artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "sampleSequences": report["counts"]["sampleSequences"],
        "timingValidationRows": report["counts"]["timingValidationRows"],
        "easingValidationRows": report["counts"]["easingValidationRows"],
        "compositionPolicyRows": report["counts"]["compositionPolicyRows"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadySampleSequences": report["counts"]["runtimeReadySampleSequences"],
        "runtimeReadyTimingRows": report["counts"]["runtimeReadyTimingRows"],
        "runtimeReadyEasingRows": report["counts"]["runtimeReadyEasingRows"],
        "runtimeReadyCompositionRows": report["counts"]["runtimeReadyCompositionRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
