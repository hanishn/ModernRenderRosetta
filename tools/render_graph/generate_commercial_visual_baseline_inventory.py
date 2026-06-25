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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "commercial-visual-baseline-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "commercial-visual-baseline-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "commercial-visual-baseline-inventory.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "commercial-visual-baseline-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "commercial-visual-baseline-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["visual-baseline-goldens", "webgpu-parity", "runtime-unchanged"]
REQUIRED_CATEGORIES = ["golden-tests", "hdr-post", "lighting", "materials", "shadows"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "commercialVisualBaselineInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"commercialVisualBaselineInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVisualBehaviorChanged") is not False:
        errors.append("commercialVisualBaselineInventorySource.policy.runtimeVisualBehaviorChanged must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("commercialVisualBaselineInventorySource.policy.researchOnlyFeaturesAllowed must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("commercialVisualBaselineInventorySource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("dataDrivenVisualConfigRequired", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"commercialVisualBaselineInventorySource.policy.{key} must be true")

    feature_ids = [row.get("id") for row in source.get("featureGroups", [])]
    if len(feature_ids) != len(set(feature_ids)):
        errors.append("commercialVisualBaselineInventorySource.featureGroups contains duplicate ids")
    feature_set = set(feature_ids)
    required_feature_categories = {"material", "lighting", "shadow", "post"}
    actual_feature_categories = {row.get("category") for row in source.get("featureGroups", [])}
    if actual_feature_categories != required_feature_categories:
        errors.append(f"commercialVisualBaselineInventorySource.featureGroups categories must be {sorted(required_feature_categories)}")
    for row in source.get("featureGroups", []):
        feature_id = row.get("id")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"commercialVisualBaselineInventorySource.featureGroups.{feature_id}.webgpuCompatible must be true")
        if row.get("broadHardwareReady") is not True:
            errors.append(f"commercialVisualBaselineInventorySource.featureGroups.{feature_id}.broadHardwareReady must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"commercialVisualBaselineInventorySource.featureGroups.{feature_id}.runtimeImplementationReady must be false")

    category_ids = [row.get("id") for row in source.get("visualCategories", [])]
    if sorted(category_ids) != REQUIRED_CATEGORIES:
        errors.append(f"commercialVisualBaselineInventorySource.visualCategories must be {REQUIRED_CATEGORIES}: {category_ids}")
    if len(category_ids) != len(set(category_ids)):
        errors.append("commercialVisualBaselineInventorySource.visualCategories contains duplicate ids")
    for row in source.get("visualCategories", []):
        category_id = row.get("id")
        unknown_features = sorted(set(row.get("featureGroups", [])) - feature_set)
        if unknown_features:
            errors.append(f"commercialVisualBaselineInventorySource.visualCategories.{category_id} references unknown features: {', '.join(unknown_features)}")
        if row.get("goldenTestRequired") is not True:
            errors.append(f"commercialVisualBaselineInventorySource.visualCategories.{category_id}.goldenTestRequired must be true")
        if row.get("webgpuParityRequired") is not True:
            errors.append(f"commercialVisualBaselineInventorySource.visualCategories.{category_id}.webgpuParityRequired must be true")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"commercialVisualBaselineInventorySource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("commercialVisualBaselineInventorySource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"commercialVisualBaselineInventorySource.backendParityRows.{backend}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"commercialVisualBaselineInventorySource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"commercialVisualBaselineInventorySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    phase_id = roadmap.get("phase")
    if phase_id not in milestone_ids:
        errors.append(f"commercialVisualBaselineInventorySource.roadmap.phase references unknown milestone: {phase_id}")
    if roadmap.get("acceptanceGates") != ["visual-baseline-goldens", "webgpu-parity"]:
        errors.append("commercialVisualBaselineInventorySource.roadmap.acceptanceGates must match Phase 4 gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"commercialVisualBaselineInventorySource.roadmap.{dependency} must be accepted")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "featureGroups": source["featureGroups"],
        "visualCategories": source["visualCategories"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "featureGroups": len(source["featureGroups"]),
            "visualCategories": len(source["visualCategories"]),
            "backendParityRows": len(source["backendParityRows"]),
            "webgpuCompatibleFeatureGroups": sum(1 for row in source["featureGroups"] if row["webgpuCompatible"]),
            "broadHardwareFeatureGroups": sum(1 for row in source["featureGroups"] if row["broadHardwareReady"]),
            "runtimeReadyFeatureGroups": sum(1 for row in source["featureGroups"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
            "goldenTestCategories": sum(1 for row in source["visualCategories"] if row["goldenTestRequired"]),
            "webgpuParityCategories": sum(1 for row in source["visualCategories"] if row["webgpuParityRequired"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "commercialVisualBaselineInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"commercialVisualBaselineInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyFeatureGroups") != 0:
        errors.append("commercialVisualBaselineInventory.runtimeReadyFeatureGroups must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("commercialVisualBaselineInventory.runtimeReadyBackends must remain 0")
    if counts.get("webgpuCompatibleFeatureGroups") != counts.get("featureGroups"):
        errors.append("commercialVisualBaselineInventory feature groups must all be WebGPU compatible")
    if counts.get("broadHardwareFeatureGroups") != counts.get("featureGroups"):
        errors.append("commercialVisualBaselineInventory feature groups must all be broad-hardware ready")
    if counts.get("goldenTestCategories") != counts.get("visualCategories"):
        errors.append("commercialVisualBaselineInventory visual categories must all require golden tests")
    if counts.get("webgpuParityCategories") != counts.get("visualCategories"):
        errors.append("commercialVisualBaselineInventory visual categories must all require WebGPU parity")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Commercial Visual Baseline Inventory",
        "",
        "Generated from `data/render-graph/commercial-visual-baseline-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime visual behavior changed: `{report['policy']['runtimeVisualBehaviorChanged']}`",
        f"- WebGPU product baseline required: `{report['policy']['webgpuProductBaselineRequired']}`",
        f"- Research-only features allowed: `{report['policy']['researchOnlyFeaturesAllowed']}`",
        "",
        "## Feature Groups",
        "",
        "| Feature | Category | Baseline | Broad hardware | WebGPU compatible | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["featureGroups"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['baseline']}` | "
            f"`{row['broadHardwareReady']}` | `{row['webgpuCompatible']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Visual Categories", "", "| Category | Feature groups | Golden required | WebGPU parity required |", "|---|---|---|---|"])
    for row in report["visualCategories"]:
        lines.append(
            f"| `{row['id']}` | `{', '.join(row['featureGroups'])}` | `{row['goldenTestRequired']}` | "
            f"`{row['webgpuParityRequired']}` |"
        )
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
        errors.extend(f"stale generated commercial visual baseline artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "featureGroups": report["counts"]["featureGroups"],
        "visualCategories": report["counts"]["visualCategories"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadyFeatureGroups": report["counts"]["runtimeReadyFeatureGroups"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
        "webgpuCompatibleFeatureGroups": report["counts"]["webgpuCompatibleFeatureGroups"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
