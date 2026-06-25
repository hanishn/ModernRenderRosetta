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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "pipeline-shader-architecture-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-shader-architecture-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-shader-architecture-inventory.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-shader-architecture-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-shader-architecture-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_STAGES = ["compute", "fragment", "vertex"]
REQUIRED_GATES = ["shader-contract-validate", "pipeline-cache-hash-validate", "runtime-unchanged"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source_inventory(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "pipelineShaderArchitectureInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"pipelineShaderArchitectureInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineShaderArchitectureInventorySource.policy.runtimePipelineBehaviorChanged must be false")
    for key in (
        "dataDrivenPipelineSchemaRequired",
        "shaderInterfaceReflectionRequired",
        "pipelineCacheHashRequired",
        "webgpuProductBaselineRequired",
        "commercialHardwareOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"pipelineShaderArchitectureInventorySource.policy.{key} must be true")
    stage_ids = [stage.get("id") for stage in source.get("shaderStages", [])]
    if sorted(stage_ids) != REQUIRED_STAGES:
        errors.append(f"pipelineShaderArchitectureInventorySource.shaderStages must cover compute, fragment, vertex exactly: {stage_ids}")
    if len(stage_ids) != len(set(stage_ids)):
        errors.append("pipelineShaderArchitectureInventorySource.shaderStages contains duplicate ids")
    for stage in source.get("shaderStages", []):
        if stage.get("reflectionRequired") is not True:
            errors.append(f"pipelineShaderArchitectureInventorySource.shaderStages.{stage.get('id')}.reflectionRequired must be true")
    pipeline_class_ids = {row.get("id") for row in source.get("pipelineClasses", [])}
    if pipeline_class_ids != {"graphics", "compute"}:
        errors.append(f"pipelineShaderArchitectureInventorySource.pipelineClasses must cover graphics and compute exactly: {sorted(pipeline_class_ids)}")
    for row in source.get("pipelineClasses", []):
        if row.get("webgpuCompatible") is not True:
            errors.append(f"pipelineShaderArchitectureInventorySource.pipelineClasses.{row.get('id')}.webgpuCompatible must be true")
        if not row.get("cacheHashInputs"):
            errors.append(f"pipelineShaderArchitectureInventorySource.pipelineClasses.{row.get('id')}.cacheHashInputs must not be empty")
        for required_stage in row.get("requiredStages", []):
            if required_stage not in stage_ids:
                errors.append(f"pipelineShaderArchitectureInventorySource.pipelineClasses.{row.get('id')} references unknown stage {required_stage}")
    for family in source.get("variantFamilies", []):
        family_id = family.get("id")
        if family.get("pipelineClass") not in pipeline_class_ids:
            errors.append(f"pipelineShaderArchitectureInventorySource.variantFamilies.{family_id} references unknown pipeline class")
        if family.get("runtimeImplementationReady") is not False:
            errors.append(f"pipelineShaderArchitectureInventorySource.variantFamilies.{family_id}.runtimeImplementationReady must be false")
        if family.get("cacheHashPolicy") != "stable-contract-hash":
            errors.append(f"pipelineShaderArchitectureInventorySource.variantFamilies.{family_id}.cacheHashPolicy must be stable-contract-hash")
    backend_ids = [backend.get("id") for backend in source.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"pipelineShaderArchitectureInventorySource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("pipelineShaderArchitectureInventorySource.backends contains duplicate backend ids")
    for backend in source.get("backends", []):
        backend_id = backend.get("id")
        if backend.get("commercialBaseline") is not True:
            errors.append(f"pipelineShaderArchitectureInventorySource.backends.{backend_id}.commercialBaseline must be true")
        if backend.get("webgpuCompatible") is not True:
            errors.append(f"pipelineShaderArchitectureInventorySource.backends.{backend_id}.webgpuCompatible must be true")
        if backend.get("runtimeImplementationReady") is not False:
            errors.append(f"pipelineShaderArchitectureInventorySource.backends.{backend_id}.runtimeImplementationReady must be false")
        if not backend.get("compiledTargets"):
            errors.append(f"pipelineShaderArchitectureInventorySource.backends.{backend_id}.compiledTargets must not be empty")
    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for required_gate in REQUIRED_GATES:
        if required_gate not in gate_ids:
            errors.append(f"pipelineShaderArchitectureInventorySource.readinessGates missing {required_gate}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    phase_id = roadmap.get("phase")
    if phase_id not in milestone_ids:
        errors.append(f"pipelineShaderArchitectureInventorySource.roadmap.phase references unknown milestone: {phase_id}")
    if roadmap.get("acceptanceGates") != ["shader-contract-validate", "pipeline-cache-hash-validate"]:
        errors.append("pipelineShaderArchitectureInventorySource.roadmap.acceptanceGates must match Phase 3 gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"pipelineShaderArchitectureInventorySource.roadmap.{dependency} must be accepted")
    return errors


def build_inventory(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    backend_rows = []
    for backend in source["backends"]:
        backend_rows.append({
            "backend": backend["id"],
            "shaderInputs": backend["shaderInputs"],
            "compiledTargets": backend["compiledTargets"],
            "pipelineObject": backend["pipelineObject"],
            "layoutContract": backend["layoutContract"],
            "cacheMechanism": backend["cacheMechanism"],
            "reflectionSource": backend["reflectionSource"],
            "commercialBaseline": backend["commercialBaseline"],
            "webgpuCompatible": backend["webgpuCompatible"],
            "runtimeImplementationReady": backend["runtimeImplementationReady"],
            "notes": backend["notes"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "shaderStages": source["shaderStages"],
        "pipelineClasses": source["pipelineClasses"],
        "variantFamilies": source["variantFamilies"],
        "backendRows": backend_rows,
        "counts": {
            "shaderStages": len(source["shaderStages"]),
            "pipelineClasses": len(source["pipelineClasses"]),
            "variantFamilies": len(source["variantFamilies"]),
            "backends": len(source["backends"]),
            "webgpuCompatibleBackends": sum(1 for backend in source["backends"] if backend["webgpuCompatible"]),
            "runtimeReadyBackends": sum(1 for backend in source["backends"] if backend["runtimeImplementationReady"]),
            "runtimeReadyVariantFamilies": sum(1 for family in source["variantFamilies"] if family["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated_inventory(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "pipelineShaderArchitectureInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"pipelineShaderArchitectureInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    backend_ids = [backend.get("backend") for backend in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"pipelineShaderArchitectureInventory.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    policy = report.get("policy", {})
    if policy.get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineShaderArchitectureInventory.policy.runtimePipelineBehaviorChanged must remain false")
    if report.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("pipelineShaderArchitectureInventory.runtimeReadyBackends must remain 0 in readiness inventory")
    if report.get("counts", {}).get("runtimeReadyVariantFamilies") != 0:
        errors.append("pipelineShaderArchitectureInventory.runtimeReadyVariantFamilies must remain 0 in readiness inventory")
    for backend in report.get("backendRows", []):
        backend_id = backend.get("backend")
        if backend.get("webgpuCompatible") is not True:
            errors.append(f"pipelineShaderArchitectureInventory.{backend_id}.webgpuCompatible must be true")
        if backend.get("runtimeImplementationReady") is not False:
            errors.append(f"pipelineShaderArchitectureInventory.{backend_id}.runtimeImplementationReady must be false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Pipeline Shader Architecture Inventory",
        "",
        "Generated from `data/render-graph/pipeline-shader-architecture-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Runtime pipeline behavior changed: `{report['policy']['runtimePipelineBehaviorChanged']}`",
        f"- Shader interface reflection required: `{report['policy']['shaderInterfaceReflectionRequired']}`",
        f"- Pipeline cache hash required: `{report['policy']['pipelineCacheHashRequired']}`",
        f"- WebGPU product baseline required: `{report['policy']['webgpuProductBaselineRequired']}`",
        "",
        "## Pipeline Classes",
        "",
        "| Class | Stages | Binding contract | Cache hash inputs | WebGPU compatible |",
        "|---|---|---|---|---|",
    ]
    for pipeline_class in report["pipelineClasses"]:
        lines.append(
            f"| `{pipeline_class['id']}` | `{', '.join(pipeline_class['requiredStages'])}` | "
            f"`{pipeline_class['bindingContract']}` | `{', '.join(pipeline_class['cacheHashInputs'])}` | "
            f"`{pipeline_class['webgpuCompatible']}` |"
        )
    lines.extend(["", "## Variant Families", "", "| Variant | Class | Cache hash policy | Runtime ready |", "|---|---|---|---|"])
    for family in report["variantFamilies"]:
        lines.append(
            f"| `{family['id']}` | `{family['pipelineClass']}` | `{family['cacheHashPolicy']}` | "
            f"`{family['runtimeImplementationReady']}` |"
        )
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Inputs | Targets | Pipeline object | Layout contract | Cache | Runtime ready |",
        "|---|---|---|---|---|---|---|",
    ])
    for backend in report["backendRows"]:
        lines.append(
            f"| `{backend['backend']}` | `{', '.join(backend['shaderInputs'])}` | "
            f"`{', '.join(backend['compiledTargets'])}` | `{backend['pipelineObject']}` | "
            f"`{backend['layoutContract']}` | `{backend['cacheMechanism']}` | "
            f"`{backend['runtimeImplementationReady']}` |"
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
    errors = [*validate_source_inventory(source), *validate_roadmap(source)]
    report = build_inventory(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated_inventory(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated pipeline shader artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(row["backend"] for row in report["backendRows"]),
        "pipelineClasses": report["counts"]["pipelineClasses"],
        "variantFamilies": report["counts"]["variantFamilies"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
        "runtimeReadyVariantFamilies": report["counts"]["runtimeReadyVariantFamilies"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
