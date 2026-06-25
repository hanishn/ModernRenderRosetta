#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_activation_transition_checklist import OUTPUT as TRANSITION_CHECKLIST
    from tools.render_graph.generate_async_activation_transition_checklist import build_checklist
    from tools.render_graph.generate_async_backend_activation_matrix import build_matrix
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
    from tools.render_graph.generate_async_readiness_summary import build_summary
    from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_activation_transition_checklist import OUTPUT as TRANSITION_CHECKLIST
    from .generate_async_activation_transition_checklist import build_checklist
    from .generate_async_backend_activation_matrix import build_matrix
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_readiness_summary import build_summary
    from .generate_async_scheduler_activation_preflight import build_preflight
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-activation-dependency-graph.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-activation-dependency-graph.md"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-activation-dependency-graph.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]

PREDECESSOR_NODES = [
    ("readiness-summary", "artifact", "docs/render-graph/bootstrap-async-readiness-summary.json", "generated-doc", "blocked"),
    ("activation-preflight", "artifact", "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json", "generated-doc", "denied"),
    ("backend-plan-adapters", "artifact", "docs/render-graph/bootstrap-async-backend-plan-adapters.json", "generated-doc", "fallback-only"),
    ("backend-activation-matrix", "artifact", "docs/render-graph/bootstrap-async-backend-activation-matrix.json", "generated-doc", "fallback-only"),
    ("truth-table", "artifact", "data/render-graph/async-device-truth-table.json", "data", "missing-measurement"),
    ("timing-samples", "artifact", "tests/fixtures/render-graph/async-timing-samples.json", "data", "blocked"),
    ("ingestion-contract", "artifact", "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json", "generated-doc", "denied"),
    ("runtime-header", "artifact", "include/vksample/generated/RenderGraphContract.hpp", "runtime", "fallback-only"),
    ("runtime-scheduler", "artifact", "include/vksample/VulkanRendererUtils.hpp", "runtime", "fallback-only"),
    ("scenario-expectations", "artifact", "tests/scenarios/headless_textured_cubes.json", "scenario", "fallback-only"),
    ("scenario-validator", "gate", "tools/run_scenario.py", "scenario", "blocked"),
    ("activation-invariant-report", "artifact", "build/qa/async-activation-invariant-report.json", "qa-report", "denied"),
    ("transition-checklist", "artifact", repo_relative(TRANSITION_CHECKLIST), "qa-report", "blocked"),
]

DEPENDENCIES = {
    "activation-preflight-global-allowed": ["readiness-summary", "activation-preflight"],
    "activation-preflight-global-decision": ["readiness-summary", "activation-preflight"],
    "activation-preflight-backend-allowed": ["readiness-summary", "activation-preflight"],
    "activation-preflight-denial-reasons": ["readiness-summary", "activation-preflight"],
    "backend-matrix-global-allowed": ["activation-preflight", "backend-plan-adapters", "backend-activation-matrix"],
    "backend-matrix-effective-mode": ["activation-preflight", "backend-plan-adapters", "backend-activation-matrix"],
    "backend-matrix-effective-async": ["activation-preflight", "backend-plan-adapters", "backend-activation-matrix"],
    "truth-table-measured-devices": ["truth-table", "timing-samples", "ingestion-contract"],
    "timing-sample-fixture": ["timing-samples", "ingestion-contract"],
    "ingestion-write-guard": ["truth-table", "timing-samples", "ingestion-contract"],
    "runtime-header-preflight": ["activation-preflight", "runtime-header"],
    "runtime-header-effective-async": ["backend-activation-matrix", "runtime-header"],
    "runtime-scheduler-entry": ["activation-preflight", "runtime-header", "runtime-scheduler"],
    "scenario-plan-activation": ["runtime-header", "runtime-scheduler", "scenario-expectations", "scenario-validator"],
    "scenario-backend-effective-async": ["backend-activation-matrix", "runtime-header", "scenario-expectations", "scenario-validator"],
    "scenario-validators": ["transition-checklist", "scenario-validator"],
    "activation-invariant": ["activation-preflight", "backend-activation-matrix", "scenario-expectations", "activation-invariant-report"],
    "transition-checklist-quality-gate": ["transition-checklist", "activation-invariant-report"],
}

RELATIONS = {
    "readiness-summary": "proves",
    "activation-preflight": "guards",
    "backend-plan-adapters": "proves",
    "backend-activation-matrix": "guards",
    "truth-table": "unblocks",
    "timing-samples": "unblocks",
    "ingestion-contract": "guards",
    "runtime-header": "regenerates",
    "runtime-scheduler": "guards",
    "scenario-expectations": "proves",
    "scenario-validator": "validates",
    "activation-invariant-report": "validates",
    "transition-checklist": "guards",
}


def checklist_items(checklist: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {**item, "section": section["id"]}
        for section in checklist["sections"]
        for item in section["items"]
    ]


def node(
    node_id: str,
    kind: str,
    surface: str,
    owner_surface: str,
    current_state: str,
    target_state: str,
) -> dict[str, str]:
    return {
        "id": node_id,
        "kind": kind,
        "surface": surface,
        "ownerSurface": owner_surface,
        "currentState": current_state,
        "targetState": target_state,
    }


def build_dependency_graph(checklist: dict[str, Any]) -> dict[str, Any]:
    items = checklist_items(checklist)
    nodes = [
        node(node_id, kind, surface, owner_surface, current_state, "measured opt-in predecessor satisfied")
        for node_id, kind, surface, owner_surface, current_state in PREDECESSOR_NODES
    ]
    nodes.extend(
        node(
            f"checklist:{item['id']}",
            "checklist-item",
            item["surface"],
            item["ownerSurface"],
            item["currentState"],
            item["targetValue"],
        )
        for item in items
    )
    edges = [
        {
            "from": predecessor,
            "to": f"checklist:{item['id']}",
            "relation": RELATIONS[predecessor],
            "requiredForOptIn": True,
            "verification": item["verification"],
        }
        for item in items
        for predecessor in DEPENDENCIES.get(item["id"], [])
    ]
    return {
        "$schema": SCHEMA_REF,
        "graph": checklist["graph"],
        "status": checklist["status"],
        "transition": checklist["transition"],
        "sourceChecklist": repo_relative(TRANSITION_CHECKLIST),
        "requiredBackends": checklist["requiredBackends"],
        "nodes": nodes,
        "edges": edges,
    }


def validate_dependency_graph(graph: dict[str, Any], checklist: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(graph, load_json(ROOT / SCHEMA_PATH), "asyncActivationDependencyGraph")
    if graph.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncActivationDependencyGraph.$schema must be {SCHEMA_REF}: {graph.get('$schema')}")
    if graph.get("status") != "blocked_until_measured_opt_in":
        errors.append("asyncActivationDependencyGraph.status must be blocked_until_measured_opt_in")
    if graph.get("transition") != "denied-fallback-to-measured-opt-in":
        errors.append("asyncActivationDependencyGraph.transition must be denied-fallback-to-measured-opt-in")
    if graph.get("sourceChecklist") != repo_relative(TRANSITION_CHECKLIST):
        errors.append("asyncActivationDependencyGraph.sourceChecklist must match generated transition checklist")
    if graph.get("requiredBackends") != REQUIRED_BACKENDS:
        errors.append("asyncActivationDependencyGraph.requiredBackends must be dx12, vulkan, webgpu")

    items = checklist_items(checklist)
    item_ids = [item["id"] for item in items]
    dependency_ids = sorted(DEPENDENCIES)
    if sorted(item_ids) != dependency_ids:
        missing = sorted(set(item_ids) - set(DEPENDENCIES))
        extra = sorted(set(DEPENDENCIES) - set(item_ids))
        errors.append(f"asyncActivationDependencyGraph dependencies must cover checklist items exactly: missing={missing} extra={extra}")

    node_ids = [node_row.get("id") for node_row in graph.get("nodes", [])]
    if len(node_ids) != len(set(node_ids)):
        errors.append("asyncActivationDependencyGraph node ids must be unique")
    node_id_set = set(node_ids)
    expected_item_nodes = {f"checklist:{item_id}" for item_id in item_ids}
    actual_item_nodes = {node_id for node_id in node_ids if isinstance(node_id, str) and node_id.startswith("checklist:")}
    if actual_item_nodes != expected_item_nodes:
        errors.append("asyncActivationDependencyGraph checklist item nodes must match transition checklist")

    incoming_by_item = {item_id: 0 for item_id in item_ids}
    for edge in graph.get("edges", []):
        source = edge.get("from")
        target = edge.get("to")
        if source not in node_id_set:
            errors.append(f"asyncActivationDependencyGraph edge source is unknown: {source}")
        if target not in node_id_set:
            errors.append(f"asyncActivationDependencyGraph edge target is unknown: {target}")
        if edge.get("requiredForOptIn") is not True:
            errors.append(f"asyncActivationDependencyGraph edge {source}->{target} must be required for opt-in")
        if isinstance(target, str) and target.startswith("checklist:"):
            incoming_by_item[target.removeprefix("checklist:")] += 1
        if "python " not in edge.get("verification", ""):
            errors.append(f"asyncActivationDependencyGraph edge {source}->{target} must carry a Python verification command")
    for item_id, incoming_count in incoming_by_item.items():
        if incoming_count == 0:
            errors.append(f"asyncActivationDependencyGraph checklist item has no predecessor: {item_id}")

    forbidden_async = [
        node_row["id"]
        for node_row in graph.get("nodes", [])
        if node_row.get("currentState") not in {"blocked", "missing-measurement", "denied", "fallback-only"}
    ]
    if forbidden_async:
        errors.append(f"asyncActivationDependencyGraph nodes must remain blocked/fallback-only: {forbidden_async}")
    return errors


def render_markdown(graph: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Activation Dependency Graph",
        "",
        "Generated from the async activation transition checklist. Do not hand-edit.",
        "",
        f"- Graph: `{graph['graph']}`",
        f"- Status: `{graph['status']}`",
        f"- Transition: `{graph['transition']}`",
        f"- Source checklist: `{graph['sourceChecklist']}`",
        f"- Nodes: {len(graph['nodes'])}",
        f"- Edges: {len(graph['edges'])}",
        "",
        "## Nodes",
        "",
        "| Node | Kind | Surface | Owner | Current | Target |",
        "|---|---|---|---|---|---|",
    ]
    for node_row in graph["nodes"]:
        lines.append(
            f"| `{node_row['id']}` | `{node_row['kind']}` | `{node_row['surface']}` | "
            f"`{node_row['ownerSurface']}` | `{node_row['currentState']}` | {node_row['targetState']} |"
        )
    lines.extend([
        "",
        "## Edges",
        "",
        "| From | To | Relation | Required | Verification |",
        "|---|---|---|---|---|",
    ])
    for edge in graph["edges"]:
        lines.append(
            f"| `{edge['from']}` | `{edge['to']}` | `{edge['relation']}` | "
            f"`{edge['requiredForOptIn']}` | `{edge['verification']}` |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(graph: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(graph, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(graph)}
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
        preflight = build_preflight(build_summary(data))
        matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    checklist = build_checklist(preflight, matrix)
    dependency_graph = build_dependency_graph(checklist)
    graph_errors = validate_dependency_graph(dependency_graph, checklist)
    if graph_errors:
        print(json.dumps({"status": "fail", "errors": graph_errors}, indent=2))
        return 1
    stale = write_outputs(dependency_graph, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "dependencyGraph": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "nodes": len(dependency_graph["nodes"]),
        "edges": len(dependency_graph["edges"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
