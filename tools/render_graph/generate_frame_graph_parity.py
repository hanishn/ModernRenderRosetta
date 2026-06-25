#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import REQUIRED_FRAME_GRAPH_MAPPING_GATES, validate
else:
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import REQUIRED_FRAME_GRAPH_MAPPING_GATES, validate


PARITY_SCHEMA_PATH = Path("schemas") / "render-graph" / "frame-graph-parity.schema.json"
PARITY_SCHEMA_REF = repo_relative(ROOT / PARITY_SCHEMA_PATH)


def build_parity_inventory(graph: dict[str, Any]) -> dict[str, Any]:
    passes = {render_pass["id"]: render_pass for render_pass in graph["passes"]}
    mappings = []
    for mapping in graph.get("runtimeMappings", {}).get("frameGraphPasses", []):
        render_graph_pass = mapping["renderGraphPass"]
        gates = passes.get(render_graph_pass, {}).get("acceptanceGates", [])
        mappings.append({
            "frameGraphPass": mapping["frameGraphPass"],
            "renderGraphPass": render_graph_pass,
            "renderGraphPassGates": gates,
            "requiredGates": sorted(REQUIRED_FRAME_GRAPH_MAPPING_GATES),
            "gateCoverage": {
                gate: gate in gates
                for gate in sorted(REQUIRED_FRAME_GRAPH_MAPPING_GATES)
            },
        })
    return {
        "$schema": PARITY_SCHEMA_REF,
        "graph": graph["id"],
        "source": graph["_sourcePath"],
        "requiredGates": sorted(REQUIRED_FRAME_GRAPH_MAPPING_GATES),
        "mappings": mappings,
    }


def validate_schema_subset(value: Any, schema: dict[str, Any], label: str) -> list[str]:
    errors: list[str] = []
    expected_type = schema.get("type")
    if isinstance(expected_type, list):
        if not any(
            (item == "null" and value is None)
            or (item == "object" and isinstance(value, dict))
            or (item == "array" and isinstance(value, list))
            or (item == "string" and isinstance(value, str))
            or (item == "boolean" and isinstance(value, bool))
            or (item == "integer" and isinstance(value, int) and not isinstance(value, bool))
            for item in expected_type
        ):
            return [f"{label} must be one of types {expected_type}"]
        if value is None:
            return []
    if expected_type == "object" and not isinstance(value, dict):
        return [f"{label} must be an object"]
    if expected_type == "array" and not isinstance(value, list):
        return [f"{label} must be an array"]
    if expected_type == "string" and not isinstance(value, str):
        return [f"{label} must be a string"]
    if expected_type == "boolean" and not isinstance(value, bool):
        return [f"{label} must be a boolean"]
    if expected_type == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        return [f"{label} must be an integer"]
    enum = schema.get("enum")
    if isinstance(enum, list) and value not in enum:
        errors.append(f"{label} must be one of {enum}")
    if expected_type == "object":
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{label} missing required property {key}")
        additional_properties = schema.get("additionalProperties")
        if additional_properties is False:
            for key in sorted(set(value) - set(properties)):
                errors.append(f"{label} has unexpected property {key}")
        elif isinstance(additional_properties, dict):
            for key, child in value.items():
                if key not in properties:
                    errors.extend(validate_schema_subset(child, additional_properties, f"{label}.{key}"))
        for key, child_schema in properties.items():
            if key in value:
                errors.extend(validate_schema_subset(value[key], child_schema, f"{label}.{key}"))
    if expected_type == "array":
        min_items = schema.get("minItems")
        if isinstance(min_items, int) and len(value) < min_items:
            errors.append(f"{label} must contain at least {min_items} item(s)")
        items_schema = schema.get("items")
        if isinstance(items_schema, dict):
            for index, item in enumerate(value):
                errors.extend(validate_schema_subset(item, items_schema, f"{label}[{index}]"))
    if expected_type == "string":
        min_length = schema.get("minLength")
        if isinstance(min_length, int) and len(value) < min_length:
            errors.append(f"{label} must contain at least {min_length} character(s)")
    if expected_type == "integer":
        minimum = schema.get("minimum")
        if isinstance(minimum, int) and value < minimum:
            errors.append(f"{label} must be at least {minimum}")
    return errors


def validate_inventory_schema(inventory: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(inventory, load_json(ROOT / PARITY_SCHEMA_PATH), "frameGraphParity")
    if inventory.get("$schema") != PARITY_SCHEMA_REF:
        errors.append(f"frameGraphParity.$schema must be {PARITY_SCHEMA_REF}: {inventory.get('$schema')}")
    return errors


def validate_parity_inventory(inventory: dict[str, Any]) -> list[str]:
    errors: list[str] = validate_inventory_schema(inventory)
    if not inventory["mappings"]:
        errors.append(f"{inventory['graph']} frame graph parity inventory must include at least one mapping")
    for mapping in inventory["mappings"]:
        missing = [gate for gate, covered in mapping["gateCoverage"].items() if not covered]
        if missing:
            errors.append(
                f"{inventory['graph']} frame graph pass {mapping['frameGraphPass']} "
                f"missing parity gates: {', '.join(missing)}"
            )
    return errors


def generated_inventories(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    inventories: dict[str, dict[str, Any]] = {}
    for graph in data["graphs"]:
        inventory = build_parity_inventory(graph)
        errors = validate_parity_inventory(inventory)
        if errors:
            raise ValueError("\n".join(errors))
        inventories[graph["id"]] = inventory
    return inventories


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-frame-graph-parity.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def write_outputs(outputs: dict[Path, str], check: bool) -> list[str]:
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
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        inventories = generated_inventories(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    paths = artifact_paths(data)
    outputs = {
        paths[graph_id]: json.dumps(inventory, indent=2) + "\n"
        for graph_id, inventory in inventories.items()
        if graph_id in paths
    }
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "inventories": len(outputs),
        "mappings": sum(len(inventory["mappings"]) for inventory in inventories.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
