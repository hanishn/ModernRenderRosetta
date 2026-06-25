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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "shader-interface-schema-foundation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "shader-interface-schema-foundation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "shader-interface-schema-foundation.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "shader-interface-schema-foundation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "shader-interface-schema-foundation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["shader-contract-validate", "resource-binding-linkage", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "shaderInterfaceSchemaFoundationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"shaderInterfaceSchemaFoundationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimePipelineBehaviorChanged") is not False:
        errors.append("shaderInterfaceSchemaFoundationSource.policy.runtimePipelineBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("shaderInterfaceSchemaFoundationSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("shaderInterfaceReflectionRequired", "resourceBindingContractRequired", "webgpuCompatibleLayoutsRequired"):
        if policy.get(key) is not True:
            errors.append(f"shaderInterfaceSchemaFoundationSource.policy.{key} must be true")

    interface_ids = [row.get("id") for row in source.get("shaderInterfaces", [])]
    if len(interface_ids) != len(set(interface_ids)):
        errors.append("shaderInterfaceSchemaFoundationSource.shaderInterfaces contains duplicate ids")
    interface_set = set(interface_ids)
    for interface in source.get("shaderInterfaces", []):
        interface_id = interface.get("id")
        if interface.get("runtimeImplementationReady") is not False:
            errors.append(f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface_id}.runtimeImplementationReady must be false")
        descriptor_count = sum(1 for row in source.get("descriptorBindings", []) if row.get("interface") == interface_id)
        vertex_count = sum(1 for row in source.get("vertexInputs", []) if row.get("interface") == interface_id)
        vertex_bindings = {row.get("binding") for row in source.get("vertexInputs", []) if row.get("interface") == interface_id}
        if descriptor_count != interface.get("descriptorBindingCount"):
            errors.append(
                f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface_id}.descriptorBindingCount "
                f"{interface.get('descriptorBindingCount')} must match descriptor bindings {descriptor_count}"
            )
        if vertex_count != interface.get("vertexAttributeCount"):
            errors.append(
                f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface_id}.vertexAttributeCount "
                f"{interface.get('vertexAttributeCount')} must match vertex inputs {vertex_count}"
            )
        if len(vertex_bindings) != interface.get("vertexBindingCount"):
            errors.append(
                f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface_id}.vertexBindingCount "
                f"{interface.get('vertexBindingCount')} must match unique vertex bindings {len(vertex_bindings)}"
            )

    for rows_name, rows in (("descriptorBindings", source.get("descriptorBindings", [])), ("vertexInputs", source.get("vertexInputs", []))):
        seen: set[tuple[str, int]] = set()
        location_key = "binding" if rows_name == "descriptorBindings" else "location"
        for row in rows:
            interface_id = row.get("interface")
            if interface_id not in interface_set:
                errors.append(f"shaderInterfaceSchemaFoundationSource.{rows_name}.{row.get('name')} references unknown interface {interface_id}")
            key = (str(interface_id), int(row.get(location_key, -1)))
            if key in seen:
                errors.append(f"shaderInterfaceSchemaFoundationSource.{rows_name} duplicate {location_key} {key[1]} for {interface_id}")
            seen.add(key)
            if row.get("webgpuCompatible") is not True:
                errors.append(f"shaderInterfaceSchemaFoundationSource.{rows_name}.{row.get('name')}.webgpuCompatible must be true")

    backend_ids = [row.get("backend") for row in source.get("backendReflection", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"shaderInterfaceSchemaFoundationSource.backendReflection must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    for row in source.get("backendReflection", []):
        backend = row.get("backend")
        if row.get("validatesDescriptorBindings") is not True:
            errors.append(f"shaderInterfaceSchemaFoundationSource.backendReflection.{backend}.validatesDescriptorBindings must be true")
        if row.get("validatesVertexInputs") is not True:
            errors.append(f"shaderInterfaceSchemaFoundationSource.backendReflection.{backend}.validatesVertexInputs must be true")
        if row.get("runtimeReflectionReady") is not False:
            errors.append(f"shaderInterfaceSchemaFoundationSource.backendReflection.{backend}.runtimeReflectionReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"shaderInterfaceSchemaFoundationSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    inventory_path = ROOT / source.get("sourceInventory", "")
    binding_path = ROOT / source.get("resourceBindingContract", "")
    if not inventory_path.exists():
        return [f"shaderInterfaceSchemaFoundationSource.sourceInventory missing: {repo_relative(inventory_path)}"]
    if not binding_path.exists():
        return [f"shaderInterfaceSchemaFoundationSource.resourceBindingContract missing: {repo_relative(binding_path)}"]
    inventory = load_json(inventory_path)
    binding_contract = load_json(binding_path)
    if inventory.get("policy", {}).get("runtimePipelineBehaviorChanged") is not False:
        errors.append("shaderInterfaceSchemaFoundationSource.sourceInventory runtimePipelineBehaviorChanged must be false")
    variant_families = {row.get("id") for row in inventory.get("variantFamilies", [])}
    for interface in source.get("shaderInterfaces", []):
        if interface.get("variantFamily") not in variant_families:
            errors.append(f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface.get('id')} references unknown variant family")
    binding_layouts = {row.get("layout") for row in binding_contract.get("layoutRows", [])}
    binding_sets = set(binding_contract.get("bindingSets", []))
    for interface in source.get("shaderInterfaces", []):
        if interface.get("descriptorSet") not in binding_sets:
            errors.append(f"shaderInterfaceSchemaFoundationSource.shaderInterfaces.{interface.get('id')} descriptorSet not in binding contract")
    for binding in source.get("descriptorBindings", []):
        if binding.get("bindingLayout") not in binding_layouts:
            errors.append(f"shaderInterfaceSchemaFoundationSource.descriptorBindings.{binding.get('name')} bindingLayout not in binding contract")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceFoundation": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "resourceBindingContract": source["resourceBindingContract"],
        "policy": source["policy"],
        "shaderInterfaces": source["shaderInterfaces"],
        "descriptorBindings": source["descriptorBindings"],
        "vertexInputs": source["vertexInputs"],
        "backendReflection": source["backendReflection"],
        "counts": {
            "shaderInterfaces": len(source["shaderInterfaces"]),
            "descriptorBindings": len(source["descriptorBindings"]),
            "vertexInputs": len(source["vertexInputs"]),
            "backendReflectionRows": len(source["backendReflection"]),
            "runtimeReadyInterfaces": sum(1 for row in source["shaderInterfaces"] if row["runtimeImplementationReady"]),
            "runtimeReadyReflectionBackends": sum(1 for row in source["backendReflection"] if row["runtimeReflectionReady"]),
            "webgpuCompatibleDescriptorBindings": sum(1 for row in source["descriptorBindings"] if row["webgpuCompatible"]),
            "webgpuCompatibleVertexInputs": sum(1 for row in source["vertexInputs"] if row["webgpuCompatible"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "shaderInterfaceSchemaFoundation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"shaderInterfaceSchemaFoundation.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyInterfaces") != 0:
        errors.append("shaderInterfaceSchemaFoundation.runtimeReadyInterfaces must remain 0")
    if counts.get("runtimeReadyReflectionBackends") != 0:
        errors.append("shaderInterfaceSchemaFoundation.runtimeReadyReflectionBackends must remain 0")
    if counts.get("webgpuCompatibleDescriptorBindings") != counts.get("descriptorBindings"):
        errors.append("shaderInterfaceSchemaFoundation descriptor bindings must all be WebGPU compatible")
    if counts.get("webgpuCompatibleVertexInputs") != counts.get("vertexInputs"):
        errors.append("shaderInterfaceSchemaFoundation vertex inputs must all be WebGPU compatible")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Shader Interface Schema Foundation",
        "",
        "Generated from `data/render-graph/shader-interface-schema-foundation.json`. Do not hand-edit.",
        "",
        f"- Runtime pipeline behavior changed: `{report['policy']['runtimePipelineBehaviorChanged']}`",
        f"- Runtime header change allowed: `{report['policy']['generatedRuntimeHeaderChangeAllowed']}`",
        f"- Resource binding contract: `{report['resourceBindingContract']}`",
        "",
        "## Shader Interfaces",
        "",
        "| Interface | Variant | Version | Descriptor bindings | Vertex attributes | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for interface in report["shaderInterfaces"]:
        lines.append(
            f"| `{interface['id']}` | `{interface['variantFamily']}` | `{interface['version']}` | "
            f"`{interface['descriptorBindingCount']}` | `{interface['vertexAttributeCount']}` | "
            f"`{interface['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Descriptor Bindings", "", "| Name | Binding | Layout | Type | Stages | WebGPU compatible |", "|---|---|---|---|---|---|"])
    for binding in report["descriptorBindings"]:
        lines.append(
            f"| `{binding['name']}` | `{binding['binding']}` | `{binding['bindingLayout']}` | "
            f"`{binding['descriptorType']}` | `{', '.join(binding['stages'])}` | `{binding['webgpuCompatible']}` |"
        )
    lines.extend(["", "## Vertex Inputs", "", "| Name | Location | Binding | Format | Rate | WebGPU compatible |", "|---|---|---|---|---|---|"])
    for vertex_input in report["vertexInputs"]:
        lines.append(
            f"| `{vertex_input['name']}` | `{vertex_input['location']}` | `{vertex_input['binding']}` | "
            f"`{vertex_input['format']}` | `{vertex_input['rate']}` | `{vertex_input['webgpuCompatible']}` |"
        )
    lines.extend(["", "## Backend Reflection", "", "| Backend | Source | Descriptor validation | Vertex validation | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendReflection"]:
        lines.append(
            f"| `{row['backend']}` | `{row['reflectionSource']}` | `{row['validatesDescriptorBindings']}` | "
            f"`{row['validatesVertexInputs']}` | `{row['runtimeReflectionReady']}` |"
        )
    lines.extend(["", "## Validation Gates", "", "| Gate | Status | Evidence |", "|---|---|---|"])
    for gate in report["validationGates"]:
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
    errors = [*validate_source(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated shader interface artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "shaderInterfaces": report["counts"]["shaderInterfaces"],
        "descriptorBindings": report["counts"]["descriptorBindings"],
        "vertexInputs": report["counts"]["vertexInputs"],
        "backendReflectionRows": report["counts"]["backendReflectionRows"],
        "runtimeReadyInterfaces": report["counts"]["runtimeReadyInterfaces"],
        "runtimeReadyReflectionBackends": report["counts"]["runtimeReadyReflectionBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
