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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "resource-binding-architecture-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-architecture-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-architecture-inventory.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source_inventory(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "resourceBindingArchitectureInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"resourceBindingArchitectureInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeBindingBehaviorChanged") is not False:
        errors.append("resourceBindingArchitectureInventorySource.policy.runtimeBindingBehaviorChanged must be false")
    if policy.get("sharedBindingSchemaRequired") is not True:
        errors.append("resourceBindingArchitectureInventorySource.policy.sharedBindingSchemaRequired must be true")
    if policy.get("boundedFallbackRequired") is not True:
        errors.append("resourceBindingArchitectureInventorySource.policy.boundedFallbackRequired must be true")
    if policy.get("unboundedBindlessAllowed") is not False:
        errors.append("resourceBindingArchitectureInventorySource.policy.unboundedBindlessAllowed must be false")
    if policy.get("webgpuProductBaselineRequired") is not True:
        errors.append("resourceBindingArchitectureInventorySource.policy.webgpuProductBaselineRequired must be true")
    backend_ids = [backend.get("id") for backend in source.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingArchitectureInventorySource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("resourceBindingArchitectureInventorySource.backends contains duplicate backend ids")
    for backend in source.get("backends", []):
        backend_id = backend.get("id")
        if backend.get("commercialBaseline") is not True:
            errors.append(f"resourceBindingArchitectureInventorySource.backends.{backend_id}.commercialBaseline must be true")
        if backend.get("webgpuCompatible") is not True:
            errors.append(f"resourceBindingArchitectureInventorySource.backends.{backend_id}.webgpuCompatible must be true")
        if backend.get("runtimeImplementationReady") is not False:
            errors.append(f"resourceBindingArchitectureInventorySource.backends.{backend_id}.runtimeImplementationReady must be false")
        if backend.get("requiresBoundedFallback") is not True:
            errors.append(f"resourceBindingArchitectureInventorySource.backends.{backend_id}.requiresBoundedFallback must be true")
    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for required_gate in ("binding-schema-validate", "webgpu-fallback-path", "runtime-unchanged"):
        if required_gate not in gate_ids:
            errors.append(f"resourceBindingArchitectureInventorySource.readinessGates missing {required_gate}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    features = load_json(ROOT / "data" / "roadmap" / "features.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    phase_id = roadmap.get("phase")
    feature_id = roadmap.get("feature")
    phase_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    feature_ids = {feature.get("id") for feature in features.get("features", [])}
    if phase_id not in phase_ids:
        errors.append(f"resourceBindingArchitectureInventorySource.roadmap.phase references unknown milestone: {phase_id}")
    if feature_id not in feature_ids:
        errors.append(f"resourceBindingArchitectureInventorySource.roadmap.feature references unknown feature: {feature_id}")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"resourceBindingArchitectureInventorySource.roadmap.{dependency} must be accepted")
    return errors


def build_inventory(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    backend_rows = []
    for backend in source["backends"]:
        backend_rows.append({
            "backend": backend["id"],
            "bindingModel": backend["bindingModel"],
            "primaryMechanism": backend["primaryMechanism"],
            "layoutMechanism": backend["layoutMechanism"],
            "fallbackMechanism": backend["fallbackMechanism"],
            "commercialBaseline": backend["commercialBaseline"],
            "webgpuCompatible": backend["webgpuCompatible"],
            "runtimeImplementationReady": backend["runtimeImplementationReady"],
            "requiresBoundedFallback": backend["requiresBoundedFallback"],
            "notes": backend["notes"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "bindingClasses": source["bindingClasses"],
        "backendRows": backend_rows,
        "counts": {
            "bindingClasses": len(source["bindingClasses"]),
            "backends": len(source["backends"]),
            "webgpuCompatibleBackends": sum(1 for backend in source["backends"] if backend["webgpuCompatible"]),
            "runtimeReadyBackends": sum(1 for backend in source["backends"] if backend["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated_inventory(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "resourceBindingArchitectureInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"resourceBindingArchitectureInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    backend_ids = [backend.get("backend") for backend in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingArchitectureInventory.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    policy = report.get("policy", {})
    if policy.get("runtimeBindingBehaviorChanged") is not False:
        errors.append("resourceBindingArchitectureInventory.policy.runtimeBindingBehaviorChanged must remain false")
    if policy.get("unboundedBindlessAllowed") is not False:
        errors.append("resourceBindingArchitectureInventory.policy.unboundedBindlessAllowed must remain false")
    if report.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("resourceBindingArchitectureInventory.runtimeReadyBackends must remain 0 in readiness inventory")
    for backend in report.get("backendRows", []):
        backend_id = backend.get("backend")
        if backend.get("webgpuCompatible") is not True:
            errors.append(f"resourceBindingArchitectureInventory.{backend_id}.webgpuCompatible must be true")
        if backend.get("requiresBoundedFallback") is not True:
            errors.append(f"resourceBindingArchitectureInventory.{backend_id}.requiresBoundedFallback must be true")
        if backend.get("runtimeImplementationReady") is not False:
            errors.append(f"resourceBindingArchitectureInventory.{backend_id}.runtimeImplementationReady must be false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Resource Binding Architecture Inventory",
        "",
        "Generated from `data/render-graph/resource-binding-architecture-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Roadmap feature: `{report['roadmap']['feature']}`",
        f"- Runtime binding behavior changed: `{report['policy']['runtimeBindingBehaviorChanged']}`",
        f"- Bounded fallback required: `{report['policy']['boundedFallbackRequired']}`",
        f"- Unbounded bindless allowed: `{report['policy']['unboundedBindlessAllowed']}`",
        f"- WebGPU product baseline required: `{report['policy']['webgpuProductBaselineRequired']}`",
        "",
        "## Binding Classes",
        "",
        "| Class | Resource | Visibility | Intent | Fallback |",
        "|---|---|---|---|---|",
    ]
    for binding_class in report["bindingClasses"]:
        lines.append(
            f"| `{binding_class['id']}` | `{binding_class['resourceKind']}` | "
            f"`{', '.join(binding_class['shaderVisibility'])}` | `{binding_class['bindlessIntent']}` | "
            f"`{binding_class['fallbackModel']}` |"
        )
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Binding model | Primary mechanism | Fallback | WebGPU compatible | Runtime ready |",
        "|---|---|---|---|---|---|",
    ])
    for backend in report["backendRows"]:
        lines.append(
            f"| `{backend['backend']}` | `{backend['bindingModel']}` | `{backend['primaryMechanism']}` | "
            f"`{backend['fallbackMechanism']}` | `{backend['webgpuCompatible']}` | "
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
        errors.extend(f"stale generated resource binding artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(row["backend"] for row in report["backendRows"]),
        "bindingClasses": report["counts"]["bindingClasses"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
