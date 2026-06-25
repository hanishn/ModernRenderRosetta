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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "pipeline-state-schema-foundation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-state-schema-foundation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "pipeline-state-schema-foundation.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-state-schema-foundation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "pipeline-state-schema-foundation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GRAPHICS_FAMILIES = [
    "blend-state",
    "depth-state",
    "multisample-state",
    "primitive-topology",
    "raster-state",
    "render-target-format",
]
REQUIRED_COMPUTE_FAMILIES = ["workgroup-layout"]
REQUIRED_GATES = ["pipeline-state-schema-validate", "pipeline-cache-hash-linkage", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "pipelineStateSchemaFoundationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"pipelineStateSchemaFoundationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineStateSchemaFoundationSource.policy.runtimePipelineBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("pipelineStateSchemaFoundationSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "pipelineStateDataDrivenRequired",
        "cacheHashLinkageRequired",
        "webgpuCompatibleStatesRequired",
        "commercialHardwareOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"pipelineStateSchemaFoundationSource.policy.{key} must be true")

    family_ids = [row.get("id") for row in source.get("stateFamilies", [])]
    if len(family_ids) != len(set(family_ids)):
        errors.append("pipelineStateSchemaFoundationSource.stateFamilies contains duplicate ids")
    family_set = set(family_ids)
    graphics_families = sorted(row.get("id") for row in source.get("stateFamilies", []) if row.get("pipelineClass") == "graphics")
    compute_families = sorted(row.get("id") for row in source.get("stateFamilies", []) if row.get("pipelineClass") == "compute")
    if graphics_families != REQUIRED_GRAPHICS_FAMILIES:
        errors.append(f"pipelineStateSchemaFoundationSource.stateFamilies graphics must be {REQUIRED_GRAPHICS_FAMILIES}: {graphics_families}")
    if compute_families != REQUIRED_COMPUTE_FAMILIES:
        errors.append(f"pipelineStateSchemaFoundationSource.stateFamilies compute must be {REQUIRED_COMPUTE_FAMILIES}: {compute_families}")
    for row in source.get("stateFamilies", []):
        family_id = row.get("id")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"pipelineStateSchemaFoundationSource.stateFamilies.{family_id}.runtimeImplementationReady must be false")

    state_ids = [row.get("id") for row in source.get("stateRows", [])]
    if len(state_ids) != len(set(state_ids)):
        errors.append("pipelineStateSchemaFoundationSource.stateRows contains duplicate ids")
    row_families = {row.get("family") for row in source.get("stateRows", [])}
    missing_rows = sorted(family_set - row_families)
    if missing_rows:
        errors.append(f"pipelineStateSchemaFoundationSource.stateRows missing rows for families: {', '.join(missing_rows)}")
    for row in source.get("stateRows", []):
        row_id = row.get("id")
        if row.get("family") not in family_set:
            errors.append(f"pipelineStateSchemaFoundationSource.stateRows.{row_id} references unknown family")
        if row.get("webgpuCompatible") is not True:
            errors.append(f"pipelineStateSchemaFoundationSource.stateRows.{row_id}.webgpuCompatible must be true")
        if row.get("stableForHash") is not True:
            errors.append(f"pipelineStateSchemaFoundationSource.stateRows.{row_id}.stableForHash must be true")

    variant_ids = [row.get("variantFamily") for row in source.get("variantStateRows", [])]
    if len(variant_ids) != len(set(variant_ids)):
        errors.append("pipelineStateSchemaFoundationSource.variantStateRows contains duplicate variant families")
    for row in source.get("variantStateRows", []):
        variant_id = row.get("variantFamily")
        unknown_families = sorted(set(row.get("stateFamilies", [])) - family_set)
        if unknown_families:
            errors.append(f"pipelineStateSchemaFoundationSource.variantStateRows.{variant_id} references unknown families: {', '.join(unknown_families)}")
        if row.get("runtimeStateReady") is not False:
            errors.append(f"pipelineStateSchemaFoundationSource.variantStateRows.{variant_id}.runtimeStateReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendStateRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"pipelineStateSchemaFoundationSource.backendStateRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("pipelineStateSchemaFoundationSource.backendStateRows contains duplicate backends")
    for row in source.get("backendStateRows", []):
        backend = row.get("backend")
        if row.get("runtimeStateReady") is not False:
            errors.append(f"pipelineStateSchemaFoundationSource.backendStateRows.{backend}.runtimeStateReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"pipelineStateSchemaFoundationSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    inventory_path = ROOT / source.get("sourceInventory", "")
    cache_path = ROOT / source.get("pipelineCacheHashFoundation", "")
    if not inventory_path.exists():
        return [f"pipelineStateSchemaFoundationSource.sourceInventory missing: {repo_relative(inventory_path)}"]
    if not cache_path.exists():
        return [f"pipelineStateSchemaFoundationSource.pipelineCacheHashFoundation missing: {repo_relative(cache_path)}"]
    inventory = load_json(inventory_path)
    cache = load_json(cache_path)
    if inventory.get("policy", {}).get("runtimePipelineBehaviorChanged") is not False:
        errors.append("pipelineStateSchemaFoundationSource.sourceInventory runtimePipelineBehaviorChanged must be false")
    if cache.get("policy", {}).get("runtimePipelineCacheBehaviorChanged") is not False:
        errors.append("pipelineStateSchemaFoundationSource.pipelineCacheHashFoundation runtimePipelineCacheBehaviorChanged must be false")

    cache_inputs = {row.get("id") for row in cache.get("hashInputs", [])}
    for family in source.get("stateFamilies", []):
        family_id = family.get("id")
        if family.get("hashInput") not in cache_inputs:
            errors.append(f"pipelineStateSchemaFoundationSource.stateFamilies.{family_id}.hashInput not in cache hash foundation")

    families_for_class = {
        pipeline_class: {row.get("id") for row in source.get("stateFamilies", []) if row.get("pipelineClass") == pipeline_class}
        for pipeline_class in {"graphics", "compute"}
    }
    source_variant_rows = {row.get("variantFamily"): row for row in source.get("variantStateRows", [])}
    for family in inventory.get("variantFamilies", []):
        family_id = family.get("id")
        pipeline_class = family.get("pipelineClass")
        source_row = source_variant_rows.get(family_id)
        if not source_row:
            errors.append(f"pipelineStateSchemaFoundationSource.variantStateRows missing variant family {family_id}")
            continue
        if source_row.get("pipelineClass") != pipeline_class:
            errors.append(f"pipelineStateSchemaFoundationSource.variantStateRows.{family_id}.pipelineClass must be {pipeline_class}")
        expected_families = families_for_class.get(pipeline_class, set())
        actual_families = set(source_row.get("stateFamilies", []))
        missing_families = sorted(expected_families - actual_families)
        if missing_families:
            errors.append(f"pipelineStateSchemaFoundationSource.variantStateRows.{family_id} missing state families: {', '.join(missing_families)}")

    backend_ids = {row.get("backend") for row in source.get("backendStateRows", [])}
    inventory_backend_ids = {row.get("backend") for row in inventory.get("backendRows", [])}
    if backend_ids != inventory_backend_ids:
        errors.append(
            "pipelineStateSchemaFoundationSource.backendStateRows must match inventory backend rows: "
            f"{sorted(backend_ids)} != {sorted(inventory_backend_ids)}"
        )
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceFoundation": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "pipelineCacheHashFoundation": source["pipelineCacheHashFoundation"],
        "policy": source["policy"],
        "stateFamilies": source["stateFamilies"],
        "stateRows": source["stateRows"],
        "variantStateRows": source["variantStateRows"],
        "backendStateRows": source["backendStateRows"],
        "counts": {
            "stateFamilies": len(source["stateFamilies"]),
            "stateRows": len(source["stateRows"]),
            "variantStateRows": len(source["variantStateRows"]),
            "backendStateRows": len(source["backendStateRows"]),
            "runtimeReadyStateFamilies": sum(1 for row in source["stateFamilies"] if row["runtimeImplementationReady"]),
            "runtimeReadyVariantStates": sum(1 for row in source["variantStateRows"] if row["runtimeStateReady"]),
            "runtimeReadyBackendStates": sum(1 for row in source["backendStateRows"] if row["runtimeStateReady"]),
            "stableStateRows": sum(1 for row in source["stateRows"] if row["stableForHash"]),
            "webgpuCompatibleStateRows": sum(1 for row in source["stateRows"] if row["webgpuCompatible"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "pipelineStateSchemaFoundation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"pipelineStateSchemaFoundation.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyStateFamilies") != 0:
        errors.append("pipelineStateSchemaFoundation.runtimeReadyStateFamilies must remain 0")
    if counts.get("runtimeReadyVariantStates") != 0:
        errors.append("pipelineStateSchemaFoundation.runtimeReadyVariantStates must remain 0")
    if counts.get("runtimeReadyBackendStates") != 0:
        errors.append("pipelineStateSchemaFoundation.runtimeReadyBackendStates must remain 0")
    if counts.get("stableStateRows") != counts.get("stateRows"):
        errors.append("pipelineStateSchemaFoundation state rows must all be stable for hash")
    if counts.get("webgpuCompatibleStateRows") != counts.get("stateRows"):
        errors.append("pipelineStateSchemaFoundation state rows must all be WebGPU compatible")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Pipeline State Schema Foundation",
        "",
        "Generated from `data/render-graph/pipeline-state-schema-foundation.json`. Do not hand-edit.",
        "",
        f"- Runtime pipeline behavior changed: `{report['policy']['runtimePipelineBehaviorChanged']}`",
        f"- Runtime header change allowed: `{report['policy']['generatedRuntimeHeaderChangeAllowed']}`",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Pipeline cache hash foundation: `{report['pipelineCacheHashFoundation']}`",
        "",
        "## State Families",
        "",
        "| Family | Class | Hash input | Category | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["stateFamilies"]:
        lines.append(
            f"| `{row['id']}` | `{row['pipelineClass']}` | `{row['hashInput']}` | "
            f"`{row['stateCategory']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## State Rows", "", "| Row | Family | Value | Stable | WebGPU compatible |", "|---|---|---|---|---|"])
    for row in report["stateRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['family']}` | `{row['value']}` | "
            f"`{row['stableForHash']}` | `{row['webgpuCompatible']}` |"
        )
    lines.extend(["", "## Variant State Rows", "", "| Variant | Class | State families | Runtime ready |", "|---|---|---|---|"])
    for row in report["variantStateRows"]:
        lines.append(
            f"| `{row['variantFamily']}` | `{row['pipelineClass']}` | `{', '.join(row['stateFamilies'])}` | "
            f"`{row['runtimeStateReady']}` |"
        )
    lines.extend(["", "## Backend State Rows", "", "| Backend | State object | Layout source | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendStateRows"]:
        lines.append(f"| `{row['backend']}` | `{row['stateObject']}` | `{row['layoutSource']}` | `{row['runtimeStateReady']}` |")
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
        errors.extend(f"stale generated pipeline state artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "stateFamilies": report["counts"]["stateFamilies"],
        "stateRows": report["counts"]["stateRows"],
        "variantStateRows": report["counts"]["variantStateRows"],
        "backendStateRows": report["counts"]["backendStateRows"],
        "runtimeReadyStateFamilies": report["counts"]["runtimeReadyStateFamilies"],
        "runtimeReadyVariantStates": report["counts"]["runtimeReadyVariantStates"],
        "runtimeReadyBackendStates": report["counts"]["runtimeReadyBackendStates"],
        "webgpuCompatibleStateRows": report["counts"]["webgpuCompatibleStateRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
