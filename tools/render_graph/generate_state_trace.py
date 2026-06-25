#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from .validate_render_graph import validate


INITIAL_STATE = "undefined"


def pass_order(graph: dict[str, Any]) -> list[dict[str, Any]]:
    passes = {render_pass["id"]: render_pass for render_pass in graph["passes"]}
    ordered: list[dict[str, Any]] = []
    visited: set[str] = set()

    def visit(pass_id: str) -> None:
        if pass_id in visited:
            return
        for dependency in passes[pass_id]["dependencies"]:
            visit(dependency)
        visited.add(pass_id)
        ordered.append(passes[pass_id])

    for render_pass in graph["passes"]:
        visit(render_pass["id"])
    return ordered


def access_mode(access_kind: str, usage: str) -> str:
    if access_kind == "writes":
        return "write"
    if usage.endswith("-read") or usage in {"sampled", "storage-read"}:
        return "read"
    return access_kind.removesuffix("s")


def build_trace(graph: dict[str, Any]) -> dict[str, Any]:
    queue_by_id = {queue["id"]: queue for queue in graph["queues"]}
    state_by_resource = {resource["id"]: INITIAL_STATE for resource in graph["resources"]}
    events: list[dict[str, Any]] = []
    sequence = 0
    for render_pass in pass_order(graph):
        queue = queue_by_id[render_pass["queue"]]
        effective_queue = queue["id"]
        queue_fallback = queue["fallback"] if queue["kind"] == "compute" else None
        for access_kind in ("reads", "writes"):
            for access in render_pass[access_kind]:
                before = state_by_resource[access["resource"]]
                after = access["usage"]
                transition_required = before != after
                events.append({
                    "sequence": sequence,
                    "pass": render_pass["id"],
                    "queue": queue["id"],
                    "effectiveQueue": effective_queue,
                    "fallbackQueue": queue_fallback,
                    "resource": access["resource"],
                    "access": access_mode(access_kind, access["usage"]),
                    "before": before,
                    "after": after,
                    "transitionRequired": transition_required,
                })
                state_by_resource[access["resource"]] = after
                sequence += 1
    return {
        "graph": graph["id"],
        "source": graph["_sourcePath"],
        "initialState": INITIAL_STATE,
        "events": events,
        "finalStates": state_by_resource,
    }


def validate_trace(trace: dict[str, Any], graph: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    known_passes = {render_pass["id"] for render_pass in graph["passes"]}
    known_resources = {resource["id"] for resource in graph["resources"]}
    expected_sequence = list(range(len(trace["events"])))
    actual_sequence = [event["sequence"] for event in trace["events"]]
    if actual_sequence != expected_sequence:
        errors.append(f"{graph['id']} trace sequence is not contiguous: {actual_sequence}")
    if not any(event["transitionRequired"] for event in trace["events"]):
        errors.append(f"{graph['id']} trace must contain at least one required transition")
    for event in trace["events"]:
        if event["pass"] not in known_passes:
            errors.append(f"{graph['id']} trace references unknown pass: {event['pass']}")
        if event["resource"] not in known_resources:
            errors.append(f"{graph['id']} trace references unknown resource: {event['resource']}")
        if event["before"] == event["after"] and event["transitionRequired"]:
            errors.append(f"{graph['id']} trace marks no-op transition as required at sequence {event['sequence']}")
    return errors


def generated_traces(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    traces: dict[str, dict[str, Any]] = {}
    for graph in data["graphs"]:
        trace = build_trace(graph)
        errors = validate_trace(trace, graph)
        if errors:
            raise ValueError("\n".join(errors))
        traces[graph["id"]] = trace
    return traces


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-state-trace.json"):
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
        traces = generated_traces(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    paths = artifact_paths(data)
    outputs = {paths[graph_id]: json.dumps(trace, indent=2) + "\n" for graph_id, trace in traces.items() if graph_id in paths}
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "traces": len(outputs),
        "events": sum(len(trace["events"]) for trace in traces.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
