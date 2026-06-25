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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "content-pipeline-foundation-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "content-pipeline-foundation-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "content-pipeline-foundation-inventory.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "content-pipeline-foundation-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "content-pipeline-foundation-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["asset-build-reproducible", "asset-report-schema", "runtime-unchanged"]
REQUIRED_SOURCE_CATEGORIES = ["animation-clip", "gltf-scene", "material-description", "mesh-geometry", "texture-image"]
REQUIRED_DERIVED_CATEGORIES = [
    "runtime-animation-package",
    "runtime-material-package",
    "runtime-mesh-buffer",
    "runtime-scene-manifest",
    "runtime-texture-package",
]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "contentPipelineFoundationInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"contentPipelineFoundationInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("contentPipelineFoundationInventorySource.policy.runtimeAssetLoadingBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("contentPipelineFoundationInventorySource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "dataDrivenAssetPipelineRequired",
        "reproducibleAssetBuildRequired",
        "assetReportSchemaRequired",
        "artifactHashingRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"contentPipelineFoundationInventorySource.policy.{key} must be true")

    source_ids = [row.get("id") for row in source.get("sourceAssetCategories", [])]
    if sorted(source_ids) != REQUIRED_SOURCE_CATEGORIES:
        errors.append(f"contentPipelineFoundationInventorySource.sourceAssetCategories must be {REQUIRED_SOURCE_CATEGORIES}: {source_ids}")
    if len(source_ids) != len(set(source_ids)):
        errors.append("contentPipelineFoundationInventorySource.sourceAssetCategories contains duplicate ids")
    source_set = set(source_ids)
    for row in source.get("sourceAssetCategories", []):
        category_id = row.get("id")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"contentPipelineFoundationInventorySource.sourceAssetCategories.{category_id}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"contentPipelineFoundationInventorySource.sourceAssetCategories.{category_id}.runtimeImplementationReady must be false")

    derived_ids = [row.get("id") for row in source.get("derivedAssetCategories", [])]
    if sorted(derived_ids) != REQUIRED_DERIVED_CATEGORIES:
        errors.append(f"contentPipelineFoundationInventorySource.derivedAssetCategories must be {REQUIRED_DERIVED_CATEGORIES}: {derived_ids}")
    if len(derived_ids) != len(set(derived_ids)):
        errors.append("contentPipelineFoundationInventorySource.derivedAssetCategories contains duplicate ids")
    for row in source.get("derivedAssetCategories", []):
        category_id = row.get("id")
        unknown_sources = sorted(set(row.get("sourceCategories", [])) - source_set)
        if unknown_sources:
            errors.append(f"contentPipelineFoundationInventorySource.derivedAssetCategories.{category_id} references unknown source categories: {', '.join(unknown_sources)}")
        if row.get("hashRequired") is not True:
            errors.append(f"contentPipelineFoundationInventorySource.derivedAssetCategories.{category_id}.hashRequired must be true")
        if row.get("reportRequired") is not True:
            errors.append(f"contentPipelineFoundationInventorySource.derivedAssetCategories.{category_id}.reportRequired must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"contentPipelineFoundationInventorySource.derivedAssetCategories.{category_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"contentPipelineFoundationInventorySource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("contentPipelineFoundationInventorySource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"contentPipelineFoundationInventorySource.backendParityRows.{backend}.webgpuCompatible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"contentPipelineFoundationInventorySource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"contentPipelineFoundationInventorySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    phase_id = roadmap.get("phase")
    if phase_id not in milestone_ids:
        errors.append(f"contentPipelineFoundationInventorySource.roadmap.phase references unknown milestone: {phase_id}")
    if roadmap.get("acceptanceGates") != ["asset-build-reproducible", "asset-report-schema"]:
        errors.append("contentPipelineFoundationInventorySource.roadmap.acceptanceGates must match Phase 5 gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"contentPipelineFoundationInventorySource.roadmap.{dependency} must be accepted")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "sourceAssetCategories": source["sourceAssetCategories"],
        "derivedAssetCategories": source["derivedAssetCategories"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "sourceAssetCategories": len(source["sourceAssetCategories"]),
            "derivedAssetCategories": len(source["derivedAssetCategories"]),
            "backendParityRows": len(source["backendParityRows"]),
            "webgpuCompatibleSourceCategories": sum(1 for row in source["sourceAssetCategories"] if row["webgpuCompatible"]),
            "hashRequiredDerivedCategories": sum(1 for row in source["derivedAssetCategories"] if row["hashRequired"]),
            "reportRequiredDerivedCategories": sum(1 for row in source["derivedAssetCategories"] if row["reportRequired"]),
            "runtimeReadySourceCategories": sum(1 for row in source["sourceAssetCategories"] if row["runtimeImplementationReady"]),
            "runtimeReadyDerivedCategories": sum(1 for row in source["derivedAssetCategories"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "contentPipelineFoundationInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"contentPipelineFoundationInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadySourceCategories") != 0:
        errors.append("contentPipelineFoundationInventory.runtimeReadySourceCategories must remain 0")
    if counts.get("runtimeReadyDerivedCategories") != 0:
        errors.append("contentPipelineFoundationInventory.runtimeReadyDerivedCategories must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("contentPipelineFoundationInventory.runtimeReadyBackends must remain 0")
    if counts.get("webgpuCompatibleSourceCategories") != counts.get("sourceAssetCategories"):
        errors.append("contentPipelineFoundationInventory source categories must all be WebGPU compatible")
    if counts.get("hashRequiredDerivedCategories") != counts.get("derivedAssetCategories"):
        errors.append("contentPipelineFoundationInventory derived categories must all require hashes")
    if counts.get("reportRequiredDerivedCategories") != counts.get("derivedAssetCategories"):
        errors.append("contentPipelineFoundationInventory derived categories must all require reports")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Content Pipeline Foundation Inventory",
        "",
        "Generated from `data/render-graph/content-pipeline-foundation-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime asset loading behavior changed: `{report['policy']['runtimeAssetLoadingBehaviorChanged']}`",
        f"- Reproducible asset build required: `{report['policy']['reproducibleAssetBuildRequired']}`",
        f"- Asset report schema required: `{report['policy']['assetReportSchemaRequired']}`",
        "",
        "## Source Asset Categories",
        "",
        "| Category | Source format | Required metadata | WebGPU compatible | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["sourceAssetCategories"]:
        lines.append(
            f"| `{row['id']}` | `{row['sourceFormat']}` | `{', '.join(row['requiredMetadata'])}` | "
            f"`{row['webgpuCompatible']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Derived Asset Categories", "", "| Category | Derived format | Sources | Hash | Report | Runtime ready |", "|---|---|---|---|---|---|"])
    for row in report["derivedAssetCategories"]:
        lines.append(
            f"| `{row['id']}` | `{row['derivedFormat']}` | `{', '.join(row['sourceCategories'])}` | "
            f"`{row['hashRequired']}` | `{row['reportRequired']}` | `{row['runtimeImplementationReady']}` |"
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
        errors.extend(f"stale generated content pipeline foundation artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "sourceAssetCategories": report["counts"]["sourceAssetCategories"],
        "derivedAssetCategories": report["counts"]["derivedAssetCategories"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "runtimeReadySourceCategories": report["counts"]["runtimeReadySourceCategories"],
        "runtimeReadyDerivedCategories": report["counts"]["runtimeReadyDerivedCategories"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
        "hashRequiredDerivedCategories": report["counts"]["hashRequiredDerivedCategories"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
