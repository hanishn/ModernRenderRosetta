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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "resource-binding-schema-foundation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-schema-foundation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-schema-foundation.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def validate_source_foundation(source: dict[str, Any], inventory: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "resourceBindingSchemaFoundationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"resourceBindingSchemaFoundationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeBindingBehaviorChanged") is not False:
        errors.append("resourceBindingSchemaFoundationSource.policy.runtimeBindingBehaviorChanged must be false")
    if policy.get("unboundedBindlessAllowed") is not False:
        errors.append("resourceBindingSchemaFoundationSource.policy.unboundedBindlessAllowed must be false")
    if policy.get("webgpuCompatibleLayoutsRequired") is not True:
        errors.append("resourceBindingSchemaFoundationSource.policy.webgpuCompatibleLayoutsRequired must be true")
    if policy.get("boundedFallbackRequired") is not True:
        errors.append("resourceBindingSchemaFoundationSource.policy.boundedFallbackRequired must be true")
    inventory_policy = inventory.get("policy", {})
    for key in ("boundedFallbackRequired", "unboundedBindlessAllowed"):
        if policy.get(key) != inventory_policy.get(key):
            errors.append(f"resourceBindingSchemaFoundationSource.policy.{key} must match resource binding inventory")
    binding_class_ids = {binding_class.get("id") for binding_class in inventory.get("bindingClasses", [])}
    lifetime_ids = {lifetime.get("id") for lifetime in source.get("resourceLifetimes", [])}
    limit_class_ids = {limit.get("id") for limit in source.get("backendLimitClasses", [])}
    webgpu_groups: set[int] = set()
    layout_ids: set[str] = set()
    for binding_set in source.get("bindingSets", []):
        set_id = binding_set.get("id")
        group = binding_set.get("webgpuGroup")
        if group in webgpu_groups:
            errors.append(f"resourceBindingSchemaFoundationSource.bindingSets.{set_id}.webgpuGroup is duplicated")
        webgpu_groups.add(group)
        if binding_set.get("boundedFallback") is not True:
            errors.append(f"resourceBindingSchemaFoundationSource.bindingSets.{set_id}.boundedFallback must be true")
        for layout in binding_set.get("layouts", []):
            layout_id = layout.get("id")
            if layout_id in layout_ids:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id} is duplicated")
            layout_ids.add(layout_id)
            if layout.get("bindingClass") not in binding_class_ids:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id}.bindingClass is unknown")
            if layout.get("resourceLifetime") not in lifetime_ids:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id}.resourceLifetime is unknown")
            if layout.get("maxBindingsClass") not in limit_class_ids:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id}.maxBindingsClass is unknown")
            if layout.get("webgpuCompatible") is not True:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id}.webgpuCompatible must be true")
            if layout.get("unboundedBindless") is not False:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id}.unboundedBindless must be false")
            if layout.get("arrayPolicy") == "bounded-array" and policy.get("boundedFallbackRequired") is not True:
                errors.append(f"resourceBindingSchemaFoundationSource.layouts.{layout_id} bounded arrays require bounded fallback policy")
    for limit in source.get("backendLimitClasses", []):
        limit_id = limit.get("id")
        if limit.get("webgpuBaseline") is not True:
            errors.append(f"resourceBindingSchemaFoundationSource.backendLimitClasses.{limit_id}.webgpuBaseline must be true")
        if limit.get("requiresGeneratedLimit") is not True:
            errors.append(f"resourceBindingSchemaFoundationSource.backendLimitClasses.{limit_id}.requiresGeneratedLimit must be true")
    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for required_gate in ("resource-lifetime-validate", "binding-schema-validate", "webgpu-fallback-path", "runtime-unchanged"):
        if required_gate not in gate_ids:
            errors.append(f"resourceBindingSchemaFoundationSource.validationGates missing {required_gate}")
    return errors


def build_foundation(source: dict[str, Any], inventory: dict[str, Any], source_path: Path) -> dict[str, Any]:
    binding_rows = []
    for binding_set in source["bindingSets"]:
        for layout in binding_set["layouts"]:
            binding_rows.append({
                "set": binding_set["id"],
                "webgpuGroup": binding_set["webgpuGroup"],
                "frequency": binding_set["frequency"],
                "layout": layout["id"],
                "bindingClass": layout["bindingClass"],
                "resourceLifetime": layout["resourceLifetime"],
                "arrayPolicy": layout["arrayPolicy"],
                "maxBindingsClass": layout["maxBindingsClass"],
                "webgpuCompatible": layout["webgpuCompatible"],
                "unboundedBindless": layout["unboundedBindless"],
            })
    backend_rows = []
    for backend in inventory["backendRows"]:
        backend_rows.append({
            "backend": backend["backend"],
            "bindingModel": backend["bindingModel"],
            "layoutMechanism": backend["layoutMechanism"],
            "fallbackMechanism": backend["fallbackMechanism"],
            "webgpuCompatible": backend["webgpuCompatible"],
            "runtimeImplementationReady": backend["runtimeImplementationReady"],
            "requiresBoundedFallback": backend["requiresBoundedFallback"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceFoundation": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "policy": source["policy"],
        "resourceLifetimes": source["resourceLifetimes"],
        "bindingSets": [{
            "id": binding_set["id"],
            "frequency": binding_set["frequency"],
            "webgpuGroup": binding_set["webgpuGroup"],
            "boundedFallback": binding_set["boundedFallback"],
            "layoutCount": len(binding_set["layouts"]),
        } for binding_set in source["bindingSets"]],
        "bindingLayoutRows": binding_rows,
        "backendLimitClasses": source["backendLimitClasses"],
        "backendRows": backend_rows,
        "counts": {
            "resourceLifetimes": len(source["resourceLifetimes"]),
            "bindingSets": len(source["bindingSets"]),
            "bindingLayoutRows": len(binding_rows),
            "backendLimitClasses": len(source["backendLimitClasses"]),
            "backends": len(backend_rows),
            "runtimeReadyBackends": sum(1 for backend in backend_rows if backend["runtimeImplementationReady"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated_foundation(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "resourceBindingSchemaFoundation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"resourceBindingSchemaFoundation.$schema must be {OUTPUT_SCHEMA_REF}")
    backend_ids = [backend.get("backend") for backend in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingSchemaFoundation.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if report.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("resourceBindingSchemaFoundation.runtimeReadyBackends must remain 0 in schema foundation")
    for row in report.get("bindingLayoutRows", []):
        layout_id = row.get("layout")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"resourceBindingSchemaFoundation.layouts.{layout_id}.webgpuCompatible must be true")
        if row.get("unboundedBindless") is not False:
            errors.append(f"resourceBindingSchemaFoundation.layouts.{layout_id}.unboundedBindless must be false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Resource Binding Schema Foundation",
        "",
        "Generated from `data/render-graph/resource-binding-schema-foundation.json`. Do not hand-edit.",
        "",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Runtime binding behavior changed: `{report['policy']['runtimeBindingBehaviorChanged']}`",
        f"- Unbounded bindless allowed: `{report['policy']['unboundedBindlessAllowed']}`",
        f"- WebGPU-compatible layouts required: `{report['policy']['webgpuCompatibleLayoutsRequired']}`",
        f"- Runtime-ready backends: `{report['counts']['runtimeReadyBackends']}`",
        "",
        "## Resource Lifetimes",
        "",
        "| Lifetime | Ownership | Upload | Retirement | CPU visible |",
        "|---|---|---|---|---|",
    ]
    for lifetime in report["resourceLifetimes"]:
        lines.append(
            f"| `{lifetime['id']}` | `{lifetime['ownership']}` | `{lifetime['uploadPath']}` | "
            f"`{lifetime['retirement']}` | `{lifetime['cpuVisible']}` |"
        )
    lines.extend(["", "## Binding Layout Rows", "", "| Set | Group | Layout | Class | Lifetime | Array | Limit |", "|---|---|---|---|---|---|---|"])
    for row in report["bindingLayoutRows"]:
        lines.append(
            f"| `{row['set']}` | `{row['webgpuGroup']}` | `{row['layout']}` | `{row['bindingClass']}` | "
            f"`{row['resourceLifetime']}` | `{row['arrayPolicy']}` | `{row['maxBindingsClass']}` |"
        )
    lines.extend(["", "## Backend Limit Classes", "", "| Limit class | WebGPU baseline | Generated limit | Description |", "|---|---|---|---|"])
    for limit in report["backendLimitClasses"]:
        lines.append(
            f"| `{limit['id']}` | `{limit['webgpuBaseline']}` | `{limit['requiresGeneratedLimit']}` | {limit['description']} |"
        )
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
    inventory = load_json(ROOT / source.get("sourceInventory", ""))
    errors = validate_source_foundation(source, inventory)
    report = build_foundation(source, inventory, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated_foundation(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated resource binding schema artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "resourceLifetimes": report["counts"]["resourceLifetimes"],
        "bindingLayoutRows": report["counts"]["bindingLayoutRows"],
        "backends": sorted(row["backend"] for row in report["backendRows"]),
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
