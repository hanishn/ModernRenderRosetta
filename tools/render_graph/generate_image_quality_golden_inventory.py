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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "image-quality-golden-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "image-quality-golden-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "image-quality-golden-inventory.schema.json"
VRS_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "feature-vrs-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "image-quality-golden-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "image-quality-golden-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-7-image-quality-pipeline"
REQUIRED_DEPENDENCIES = ["phase-6-visibility-gpu-work-submission", "feature-vrs"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["image-quality-goldens", "vrs-fallback-policy"]
REQUIRED_CATEGORIES = ["bloom", "color-grading", "exposure", "temporal-history", "ui-composition"]
REQUIRED_CONTROL_CATEGORIES = ["bloom", "color-grading", "exposure", "temporal-history", "ui-composition"]
REQUIRED_READINESS_GATES = ["image-quality-goldens", "runtime-unchanged", "vrs-fallback-policy"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "imageQualityGoldenInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"imageQualityGoldenInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("imageQualityGoldenInventorySource.policy.runtimeImageQualityBehaviorChanged must be false")
    if policy.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("imageQualityGoldenInventorySource.policy.runtimeVrsBehaviorChanged must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("imageQualityGoldenInventorySource.policy.researchOnlyFeaturesAllowed must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("imageQualityGoldenInventorySource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "dataDrivenImageQualityConfigRequired",
        "dataDrivenTolerancePolicyRequired",
        "vrsFallbackPolicyRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"imageQualityGoldenInventorySource.policy.{key} must be true")

    control_ids = [row.get("id") for row in source.get("tweakableControls", [])]
    errors.extend(_duplicate_errors("imageQualityGoldenInventorySource.tweakableControls", control_ids))
    control_categories = sorted(row.get("category") for row in source.get("tweakableControls", []))
    if control_categories != REQUIRED_CONTROL_CATEGORIES:
        errors.append(f"imageQualityGoldenInventorySource.tweakableControls categories must be {REQUIRED_CONTROL_CATEGORIES}: {control_categories}")
    for row in source.get("tweakableControls", []):
        control_id = row.get("id")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityGoldenInventorySource.tweakableControls.{control_id}.runtimeImplementationReady must be false")
        if "schema" not in str(row.get("schemaPath", "")):
            errors.append(f"imageQualityGoldenInventorySource.tweakableControls.{control_id}.schemaPath must reference schema")

    tolerance_ids = [row.get("id") for row in source.get("toleranceProfiles", [])]
    errors.extend(_duplicate_errors("imageQualityGoldenInventorySource.toleranceProfiles", tolerance_ids))
    tolerance_set = set(tolerance_ids)
    tolerance_categories = sorted({category for row in source.get("toleranceProfiles", []) for category in row.get("appliesToCategories", [])})
    if tolerance_categories != REQUIRED_CATEGORIES:
        errors.append(f"imageQualityGoldenInventorySource.toleranceProfiles must cover categories {REQUIRED_CATEGORIES}: {tolerance_categories}")
    for row in source.get("toleranceProfiles", []):
        tolerance_id = row.get("id")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"imageQualityGoldenInventorySource.toleranceProfiles.{tolerance_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityGoldenInventorySource.toleranceProfiles.{tolerance_id}.runtimeImplementationReady must be false")

    category_ids = [row.get("id") for row in source.get("goldenCategories", [])]
    if sorted(category_ids) != REQUIRED_CATEGORIES:
        errors.append(f"imageQualityGoldenInventorySource.goldenCategories must be {REQUIRED_CATEGORIES}: {category_ids}")
    errors.extend(_duplicate_errors("imageQualityGoldenInventorySource.goldenCategories", category_ids))
    for row in source.get("goldenCategories", []):
        category_id = row.get("id")
        if row.get("toleranceProfile") not in tolerance_set:
            errors.append(f"imageQualityGoldenInventorySource.goldenCategories.{category_id}.toleranceProfile references unknown profile")
        if row.get("requiresVrsDisabledBaseline") is not True:
            errors.append(f"imageQualityGoldenInventorySource.goldenCategories.{category_id}.requiresVrsDisabledBaseline must be true")
        if row.get("requiresFullRateShading") is not True:
            errors.append(f"imageQualityGoldenInventorySource.goldenCategories.{category_id}.requiresFullRateShading must be true")
        if row.get("deterministic") is not True:
            errors.append(f"imageQualityGoldenInventorySource.goldenCategories.{category_id}.deterministic must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityGoldenInventorySource.goldenCategories.{category_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"imageQualityGoldenInventorySource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("imageQualityGoldenInventorySource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenVrsUnavailable"):
            errors.append(f"imageQualityGoldenInventorySource.backendParityRows.{backend}.fallbackWhenVrsUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityGoldenInventorySource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"imageQualityGoldenInventorySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"imageQualityGoldenInventorySource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"imageQualityGoldenInventorySource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("imageQualityGoldenInventorySource.roadmap.acceptanceGates must match Phase 7 gates")
    dependencies = roadmap.get("requiredAcceptedDependencies", [])
    if dependencies != REQUIRED_DEPENDENCIES:
        errors.append(f"imageQualityGoldenInventorySource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    for dependency in dependencies:
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"imageQualityGoldenInventorySource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    if not VRS_ACCEPTANCE_REPORT.exists():
        return [f"imageQualityGoldenInventorySource missing VRS acceptance report: {repo_relative(VRS_ACCEPTANCE_REPORT)}"]
    report = load_json(VRS_ACCEPTANCE_REPORT)
    feature = report.get("feature", {})
    errors: list[str] = []
    if report.get("status") != "pass" or feature.get("id") != "feature-vrs" or feature.get("roadmapStatus") != "accepted":
        errors.append("imageQualityGoldenInventorySource requires accepted passing feature-vrs acceptance report")
    if feature.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("featureVrsAcceptanceReport.runtimeImageQualityBehaviorChanged must remain false")
    if feature.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("featureVrsAcceptanceReport.runtimeVrsBehaviorChanged must remain false")
    if feature.get("runtimeReadyPolicyBackends") != 0 or feature.get("runtimeReadyFixtureBackends") != 0:
        errors.append("featureVrsAcceptanceReport runtime-ready backend counts must remain 0")
    policy = source.get("policy", {})
    if policy.get("vrsFallbackPolicyRequired") is not True:
        errors.append("imageQualityGoldenInventorySource.policy.vrsFallbackPolicyRequired must be true")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "tweakableControls": source["tweakableControls"],
        "toleranceProfiles": source["toleranceProfiles"],
        "goldenCategories": source["goldenCategories"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "tweakableControls": len(source["tweakableControls"]),
            "toleranceProfiles": len(source["toleranceProfiles"]),
            "goldenCategories": len(source["goldenCategories"]),
            "backendParityRows": len(source["backendParityRows"]),
            "deterministicGoldenCategories": sum(1 for row in source["goldenCategories"] if row["deterministic"]),
            "vrsDisabledBaselineCategories": sum(1 for row in source["goldenCategories"] if row["requiresVrsDisabledBaseline"]),
            "fullRateCategories": sum(1 for row in source["goldenCategories"] if row["requiresFullRateShading"]),
            "fallbackBackendRows": sum(1 for row in source["backendParityRows"] if row["fallbackWhenVrsUnavailable"]),
            "webgpuCompatibleToleranceProfiles": sum(1 for row in source["toleranceProfiles"] if row["webgpuCompatible"]),
            "runtimeReadyControls": sum(1 for row in source["tweakableControls"] if row["runtimeImplementationReady"]),
            "runtimeReadyToleranceProfiles": sum(1 for row in source["toleranceProfiles"] if row["runtimeImplementationReady"]),
            "runtimeReadyGoldenCategories": sum(1 for row in source["goldenCategories"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "imageQualityGoldenInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"imageQualityGoldenInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyControls") != 0:
        errors.append("imageQualityGoldenInventory.runtimeReadyControls must remain 0")
    if counts.get("runtimeReadyToleranceProfiles") != 0:
        errors.append("imageQualityGoldenInventory.runtimeReadyToleranceProfiles must remain 0")
    if counts.get("runtimeReadyGoldenCategories") != 0:
        errors.append("imageQualityGoldenInventory.runtimeReadyGoldenCategories must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("imageQualityGoldenInventory.runtimeReadyBackends must remain 0")
    if counts.get("deterministicGoldenCategories") != counts.get("goldenCategories"):
        errors.append("imageQualityGoldenInventory golden categories must all be deterministic")
    if counts.get("vrsDisabledBaselineCategories") != counts.get("goldenCategories"):
        errors.append("imageQualityGoldenInventory golden categories must all require VRS-disabled baselines")
    if counts.get("fullRateCategories") != counts.get("goldenCategories"):
        errors.append("imageQualityGoldenInventory golden categories must all require full-rate shading")
    if counts.get("fallbackBackendRows") != counts.get("backendParityRows"):
        errors.append("imageQualityGoldenInventory backend rows must all declare VRS fallback behavior")
    if counts.get("webgpuCompatibleToleranceProfiles") != counts.get("toleranceProfiles"):
        errors.append("imageQualityGoldenInventory tolerance profiles must all be WebGPU compatible")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Image Quality Golden Inventory",
        "",
        "Generated from `data/render-graph/image-quality-golden-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime image-quality behavior changed: `{report['policy']['runtimeImageQualityBehaviorChanged']}`",
        f"- Runtime VRS behavior changed: `{report['policy']['runtimeVrsBehaviorChanged']}`",
        f"- Data-driven tolerance policy required: `{report['policy']['dataDrivenTolerancePolicyRequired']}`",
        f"- VRS fallback policy required: `{report['policy']['vrsFallbackPolicyRequired']}`",
        "",
        "## Tweakable Controls",
        "",
        "| Control | Category | Type | Default | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["tweakableControls"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['dataType']}` | `{row['defaultValue']}` | "
            f"`{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Tolerance Profiles", "", "| Profile | Metric | Categories | Mean | Pixel | Ratio | Runtime ready |", "|---|---|---|---|---|---|---|"])
    for row in report["toleranceProfiles"]:
        lines.append(
            f"| `{row['id']}` | `{row['metric']}` | `{', '.join(row['appliesToCategories'])}` | "
            f"`{row['maxMeanDelta']}` | `{row['maxPixelDelta']}` | `{row['maxFailingPixelRatio']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Golden Categories", "", "| Category | Scenario | Tolerance | VRS-disabled | Full rate | Deterministic | Runtime ready |", "|---|---|---|---|---|---|---|"])
    for row in report["goldenCategories"]:
        lines.append(
            f"| `{row['id']}` | `{row['scenario']}` | `{row['toleranceProfile']}` | "
            f"`{row['requiresVrsDisabledBaseline']}` | `{row['requiresFullRateShading']}` | `{row['deterministic']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | VRS fallback | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | "
            f"`{row['fallbackWhenVrsUnavailable']}` | `{row['runtimeImplementationReady']}` |"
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
        errors.extend(f"stale generated image quality golden inventory artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "tweakableControls": report["counts"]["tweakableControls"],
        "toleranceProfiles": report["counts"]["toleranceProfiles"],
        "goldenCategories": report["counts"]["goldenCategories"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadyControls": report["counts"]["runtimeReadyControls"],
        "runtimeReadyToleranceProfiles": report["counts"]["runtimeReadyToleranceProfiles"],
        "runtimeReadyGoldenCategories": report["counts"]["runtimeReadyGoldenCategories"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
