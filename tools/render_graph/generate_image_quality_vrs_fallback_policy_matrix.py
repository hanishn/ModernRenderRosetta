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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "image-quality-vrs-fallback-policy-matrix-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-7-image-quality-pipeline"
REQUIRED_DEPENDENCIES = ["phase-6-visibility-gpu-work-submission", "feature-vrs"]
REQUIRED_GATES = ["image-quality-goldens", "vrs-fallback-policy"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_READINESS_GATES = ["runtime-unchanged", "vrs-fallback-policy", "webgpu-full-rate-baseline"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _root_path(path: str) -> Path:
    return (ROOT / path).resolve() if not Path(path).is_absolute() else Path(path)


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "imageQualityVrsFallbackPolicyMatrixSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.policy.runtimeImageQualityBehaviorChanged must be false")
    if policy.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.policy.runtimeVrsBehaviorChanged must be false")
    if policy.get("vrsRequiredForCorrectnessAllowed") is not False:
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.policy.vrsRequiredForCorrectnessAllowed must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.policy.researchOnlyFeaturesAllowed must be false")
    for key in (
        "vrsOptionalFeatureFlagRequired",
        "fullRateFallbackRequired",
        "webgpuFullRateBaselineRequired",
        "dataDrivenVrsPolicyRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.policy.{key} must be true")

    category_ids = [row.get("id") for row in source.get("categoryFallbackRows", [])]
    category_refs = [row.get("goldenCategory") for row in source.get("categoryFallbackRows", [])]
    errors.extend(_duplicate_errors("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows", category_ids))
    errors.extend(_duplicate_errors("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.goldenCategory", category_refs))
    for row in source.get("categoryFallbackRows", []):
        row_id = row.get("id")
        if row.get("vrsRequiredForCorrectness") is not False:
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.{row_id}.vrsRequiredForCorrectness must be false")
        if not row.get("fallbackMode"):
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.{row_id}.fallbackMode must be non-empty")
        if row.get("webgpuBaseline") != "full-rate":
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.{row_id}.webgpuBaseline must be full-rate")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.{row_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendCapabilityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows contains duplicate backends")
    for row in source.get("backendCapabilityRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows.{backend}.fallbackWhenUnavailable must be non-empty")
        if backend == "webgpu" and row.get("supportsVrsWhenAvailable") is not False:
            errors.append("imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows.webgpu.supportsVrsWhenAvailable must be false")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    errors: list[str] = []
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("imageQualityVrsFallbackPolicyMatrixSource.roadmap.acceptanceGates must match Phase 7 gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    inventory_path = _root_path(source.get("sourceInventory", ""))
    vrs_path = _root_path(source.get("sourceVrsAcceptance", ""))
    errors: list[str] = []
    if not inventory_path.exists():
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.sourceInventory missing: {repo_relative(inventory_path)}")
    if not vrs_path.exists():
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.sourceVrsAcceptance missing: {repo_relative(vrs_path)}")
    if errors:
        return errors
    inventory = load_json(inventory_path)
    vrs_report = load_json(vrs_path)
    inventory_categories = sorted(row.get("id") for row in inventory.get("goldenCategories", []))
    matrix_categories = sorted(row.get("goldenCategory") for row in source.get("categoryFallbackRows", []))
    if matrix_categories != inventory_categories:
        errors.append(f"imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows must cover image-quality golden categories exactly: {matrix_categories} != {inventory_categories}")
    if inventory.get("policy", {}).get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("imageQualityGoldenInventory.runtimeImageQualityBehaviorChanged must remain false")
    if inventory.get("counts", {}).get("runtimeReadyGoldenCategories") != 0:
        errors.append("imageQualityGoldenInventory.runtimeReadyGoldenCategories must remain 0")
    feature = vrs_report.get("feature", {})
    if vrs_report.get("status") != "pass" or feature.get("id") != "feature-vrs" or feature.get("roadmapStatus") != "accepted":
        errors.append("featureVrsAcceptanceReport must be passing and accepted")
    if feature.get("runtimeVrsBehaviorChanged") is not False or feature.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("featureVrsAcceptanceReport runtime behavior changed flags must remain false")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "sourceVrsAcceptance": source["sourceVrsAcceptance"],
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "categoryFallbackRows": source["categoryFallbackRows"],
        "backendCapabilityRows": source["backendCapabilityRows"],
        "counts": {
            "categoryFallbackRows": len(source["categoryFallbackRows"]),
            "backendCapabilityRows": len(source["backendCapabilityRows"]),
            "vrsEligibleRows": sum(1 for row in source["categoryFallbackRows"] if row["vrsEligible"]),
            "vrsRequiredForCorrectnessRows": sum(1 for row in source["categoryFallbackRows"] if row["vrsRequiredForCorrectness"]),
            "fullRateWebgpuBaselineRows": sum(1 for row in source["categoryFallbackRows"] if row["webgpuBaseline"] == "full-rate"),
            "fallbackCategoryRows": sum(1 for row in source["categoryFallbackRows"] if row["fallbackMode"]),
            "fallbackBackendRows": sum(1 for row in source["backendCapabilityRows"] if row["fallbackWhenUnavailable"]),
            "runtimeReadyCategories": sum(1 for row in source["categoryFallbackRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendCapabilityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "imageQualityVrsFallbackPolicyMatrix")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"imageQualityVrsFallbackPolicyMatrix.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("vrsRequiredForCorrectnessRows") != 0:
        errors.append("imageQualityVrsFallbackPolicyMatrix.vrsRequiredForCorrectnessRows must remain 0")
    if counts.get("runtimeReadyCategories") != 0:
        errors.append("imageQualityVrsFallbackPolicyMatrix.runtimeReadyCategories must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("imageQualityVrsFallbackPolicyMatrix.runtimeReadyBackends must remain 0")
    if counts.get("fullRateWebgpuBaselineRows") != counts.get("categoryFallbackRows"):
        errors.append("imageQualityVrsFallbackPolicyMatrix category rows must all keep full-rate WebGPU baselines")
    if counts.get("fallbackCategoryRows") != counts.get("categoryFallbackRows"):
        errors.append("imageQualityVrsFallbackPolicyMatrix category rows must all declare fallback modes")
    if counts.get("fallbackBackendRows") != counts.get("backendCapabilityRows"):
        errors.append("imageQualityVrsFallbackPolicyMatrix backend rows must all declare fallback modes")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Image Quality VRS Fallback Policy Matrix",
        "",
        "Generated from `data/render-graph/image-quality-vrs-fallback-policy-matrix.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime image-quality behavior changed: `{report['policy']['runtimeImageQualityBehaviorChanged']}`",
        f"- Runtime VRS behavior changed: `{report['policy']['runtimeVrsBehaviorChanged']}`",
        f"- VRS required for correctness allowed: `{report['policy']['vrsRequiredForCorrectnessAllowed']}`",
        f"- WebGPU full-rate baseline required: `{report['policy']['webgpuFullRateBaselineRequired']}`",
        "",
        "## Category Fallback Rows",
        "",
        "| Category | VRS eligible | Required for correctness | Fallback | WebGPU baseline | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["categoryFallbackRows"]:
        lines.append(
            f"| `{row['goldenCategory']}` | `{row['vrsEligible']}` | `{row['vrsRequiredForCorrectness']}` | "
            f"`{row['fallbackMode']}` | `{row['webgpuBaseline']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Capability Rows", "", "| Backend | Supports VRS | Default | Fallback | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendCapabilityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['supportsVrsWhenAvailable']}` | `{row['productDefault']}` | "
            f"`{row['fallbackWhenUnavailable']}` | `{row['runtimeImplementationReady']}` |"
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
        errors.extend(f"stale generated image quality VRS fallback policy matrix artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "categoryFallbackRows": report["counts"]["categoryFallbackRows"],
        "backendCapabilityRows": report["counts"]["backendCapabilityRows"],
        "vrsEligibleRows": report["counts"]["vrsEligibleRows"],
        "vrsRequiredForCorrectnessRows": report["counts"]["vrsRequiredForCorrectnessRows"],
        "fullRateWebgpuBaselineRows": report["counts"]["fullRateWebgpuBaselineRows"],
        "fallbackCategoryRows": report["counts"]["fallbackCategoryRows"],
        "fallbackBackendRows": report["counts"]["fallbackBackendRows"],
        "runtimeReadyCategories": report["counts"]["runtimeReadyCategories"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
