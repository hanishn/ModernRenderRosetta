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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "pipeline-cache-hash-foundation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-cache-hash-foundation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-cache-hash-foundation.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-cache-hash-foundation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-cache-hash-foundation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["pipeline-cache-hash-validate", "shader-interface-linkage", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "pipelineCacheHashFoundationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"pipelineCacheHashFoundationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimePipelineCacheBehaviorChanged") is not False:
        errors.append("pipelineCacheHashFoundationSource.policy.runtimePipelineCacheBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("pipelineCacheHashFoundationSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "stableHashInputsRequired",
        "shaderInterfaceHashRequired",
        "resourceBindingHashRequired",
        "webgpuCompatibleHashInputsRequired",
    ):
        if policy.get(key) is not True:
            errors.append(f"pipelineCacheHashFoundationSource.policy.{key} must be true")

    input_ids = [row.get("id") for row in source.get("hashInputs", [])]
    if len(input_ids) != len(set(input_ids)):
        errors.append("pipelineCacheHashFoundationSource.hashInputs contains duplicate ids")
    input_set = set(input_ids)
    required_core_inputs = {"shader-bytecode", "shader-interface", "resource-binding-layout"}
    missing_core_inputs = sorted(required_core_inputs - input_set)
    if missing_core_inputs:
        errors.append(f"pipelineCacheHashFoundationSource.hashInputs missing required inputs: {', '.join(missing_core_inputs)}")
    for row in source.get("hashInputs", []):
        input_id = row.get("id")
        if row.get("stable") is not True:
            errors.append(f"pipelineCacheHashFoundationSource.hashInputs.{input_id}.stable must be true")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"pipelineCacheHashFoundationSource.hashInputs.{input_id}.webgpuCompatible must be true")

    variant_ids = [row.get("variantFamily") for row in source.get("variantHashRows", [])]
    if len(variant_ids) != len(set(variant_ids)):
        errors.append("pipelineCacheHashFoundationSource.variantHashRows contains duplicate variant families")
    for row in source.get("variantHashRows", []):
        variant_id = row.get("variantFamily")
        row_inputs = set(row.get("hashInputs", []))
        unknown_inputs = sorted(row_inputs - input_set)
        if unknown_inputs:
            errors.append(f"pipelineCacheHashFoundationSource.variantHashRows.{variant_id} references unknown inputs: {', '.join(unknown_inputs)}")
        if row.get("runtimeCacheReady") is not False:
            errors.append(f"pipelineCacheHashFoundationSource.variantHashRows.{variant_id}.runtimeCacheReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendHashRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"pipelineCacheHashFoundationSource.backendHashRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("pipelineCacheHashFoundationSource.backendHashRows contains duplicate backends")
    for row in source.get("backendHashRows", []):
        backend = row.get("backend")
        if row.get("runtimeCacheReady") is not False:
            errors.append(f"pipelineCacheHashFoundationSource.backendHashRows.{backend}.runtimeCacheReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"pipelineCacheHashFoundationSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    inventory_path = ROOT / source.get("sourceInventory", "")
    shader_interface_path = ROOT / source.get("shaderInterfaceFoundation", "")
    if not inventory_path.exists():
        return [f"pipelineCacheHashFoundationSource.sourceInventory missing: {repo_relative(inventory_path)}"]
    if not shader_interface_path.exists():
        return [f"pipelineCacheHashFoundationSource.shaderInterfaceFoundation missing: {repo_relative(shader_interface_path)}"]
    inventory = load_json(inventory_path)
    shader_interface = load_json(shader_interface_path)
    if inventory.get("policy", {}).get("pipelineCacheHashRequired") is not True:
        errors.append("pipelineCacheHashFoundationSource.sourceInventory pipelineCacheHashRequired must be true")
    if inventory.get("policy", {}).get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineCacheHashFoundationSource.sourceInventory runtimePipelineBehaviorChanged must be false")
    if shader_interface.get("policy", {}).get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineCacheHashFoundationSource.shaderInterfaceFoundation runtimePipelineBehaviorChanged must be false")

    input_rows = source.get("hashInputs", [])
    inputs_for_class = {
        pipeline_class: {row.get("id") for row in input_rows if pipeline_class in row.get("requiredFor", [])}
        for pipeline_class in {row.get("id") for row in inventory.get("pipelineClasses", [])}
    }
    source_variant_rows = {row.get("variantFamily"): row for row in source.get("variantHashRows", [])}
    for family in inventory.get("variantFamilies", []):
        family_id = family.get("id")
        pipeline_class = family.get("pipelineClass")
        source_row = source_variant_rows.get(family_id)
        if not source_row:
            errors.append(f"pipelineCacheHashFoundationSource.variantHashRows missing variant family {family_id}")
            continue
        if source_row.get("pipelineClass") != pipeline_class:
            errors.append(f"pipelineCacheHashFoundationSource.variantHashRows.{family_id}.pipelineClass must be {pipeline_class}")
        required_inputs = inputs_for_class.get(pipeline_class, set())
        row_inputs = set(source_row.get("hashInputs", []))
        missing_inputs = sorted(required_inputs - row_inputs)
        if missing_inputs:
            errors.append(f"pipelineCacheHashFoundationSource.variantHashRows.{family_id} missing required inputs: {', '.join(missing_inputs)}")

    backend_ids = {row.get("backend") for row in source.get("backendHashRows", [])}
    inventory_backend_ids = {row.get("backend") for row in inventory.get("backendRows", [])}
    if backend_ids != inventory_backend_ids:
        errors.append(
            "pipelineCacheHashFoundationSource.backendHashRows must match inventory backend rows: "
            f"{sorted(backend_ids)} != {sorted(inventory_backend_ids)}"
        )
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceFoundation": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "shaderInterfaceFoundation": source["shaderInterfaceFoundation"],
        "policy": source["policy"],
        "hashInputs": source["hashInputs"],
        "variantHashRows": source["variantHashRows"],
        "backendHashRows": source["backendHashRows"],
        "counts": {
            "hashInputs": len(source["hashInputs"]),
            "variantHashRows": len(source["variantHashRows"]),
            "backendHashRows": len(source["backendHashRows"]),
            "runtimeReadyVariantCaches": sum(1 for row in source["variantHashRows"] if row["runtimeCacheReady"]),
            "runtimeReadyBackendCaches": sum(1 for row in source["backendHashRows"] if row["runtimeCacheReady"]),
            "stableHashInputs": sum(1 for row in source["hashInputs"] if row["stable"]),
            "webgpuCompatibleHashInputs": sum(1 for row in source["hashInputs"] if row["webgpuCompatible"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "pipelineCacheHashFoundation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"pipelineCacheHashFoundation.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyVariantCaches") != 0:
        errors.append("pipelineCacheHashFoundation.runtimeReadyVariantCaches must remain 0")
    if counts.get("runtimeReadyBackendCaches") != 0:
        errors.append("pipelineCacheHashFoundation.runtimeReadyBackendCaches must remain 0")
    if counts.get("stableHashInputs") != counts.get("hashInputs"):
        errors.append("pipelineCacheHashFoundation hash inputs must all be stable")
    if counts.get("webgpuCompatibleHashInputs") != counts.get("hashInputs"):
        errors.append("pipelineCacheHashFoundation hash inputs must all be WebGPU compatible")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Pipeline Cache Hash Foundation",
        "",
        "Generated from `data/render-graph/pipeline-cache-hash-foundation.json`. Do not hand-edit.",
        "",
        f"- Runtime pipeline cache behavior changed: `{report['policy']['runtimePipelineCacheBehaviorChanged']}`",
        f"- Runtime header change allowed: `{report['policy']['generatedRuntimeHeaderChangeAllowed']}`",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Shader interface foundation: `{report['shaderInterfaceFoundation']}`",
        "",
        "## Hash Inputs",
        "",
        "| Input | Category | Required for | Source | Stable | WebGPU compatible |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["hashInputs"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{', '.join(row['requiredFor'])}` | "
            f"`{row['source']}` | `{row['stable']}` | `{row['webgpuCompatible']}` |"
        )
    lines.extend(["", "## Variant Hash Rows", "", "| Variant | Class | Hash inputs | Runtime cache ready |", "|---|---|---|---|"])
    for row in report["variantHashRows"]:
        lines.append(
            f"| `{row['variantFamily']}` | `{row['pipelineClass']}` | `{', '.join(row['hashInputs'])}` | "
            f"`{row['runtimeCacheReady']}` |"
        )
    lines.extend(["", "## Backend Hash Rows", "", "| Backend | Cache artifact | Runtime cache ready |", "|---|---|---|"])
    for row in report["backendHashRows"]:
        lines.append(f"| `{row['backend']}` | `{row['cacheArtifact']}` | `{row['runtimeCacheReady']}` |")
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
        errors.extend(f"stale generated pipeline cache hash artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "hashInputs": report["counts"]["hashInputs"],
        "variantHashRows": report["counts"]["variantHashRows"],
        "backendHashRows": report["counts"]["backendHashRows"],
        "runtimeReadyVariantCaches": report["counts"]["runtimeReadyVariantCaches"],
        "runtimeReadyBackendCaches": report["counts"]["runtimeReadyBackendCaches"],
        "webgpuCompatibleHashInputs": report["counts"]["webgpuCompatibleHashInputs"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
