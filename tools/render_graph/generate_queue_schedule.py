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
    from tools.render_graph.generate_state_trace import pass_order
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .generate_state_trace import pass_order
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


QUEUE_SCHEDULE_SCHEMA_PATH = Path("schemas") / "render-graph" / "queue-schedule.schema.json"
QUEUE_SCHEDULE_SCHEMA_REF = repo_relative(ROOT / QUEUE_SCHEDULE_SCHEMA_PATH)


def build_schedule(graph: dict[str, Any]) -> dict[str, Any]:
    queues = {queue["id"]: queue for queue in graph["queues"]}
    slot_by_pass: dict[str, int] = {}
    entries: list[dict[str, Any]] = []
    for render_pass in pass_order(graph):
        dependency_slots = [slot_by_pass[dependency] for dependency in render_pass["dependencies"]]
        slot = max(dependency_slots, default=-1) + 1
        queue = queues[render_pass["queue"]]
        fallback_queue = queue["fallback"]
        async_candidate = queue["kind"] == "compute"
        entry = {
            "slot": slot,
            "pass": render_pass["id"],
            "queue": queue["id"],
            "queueKind": queue["kind"],
            "fallbackQueue": fallback_queue,
            "effectiveFallbackQueue": fallback_queue if async_candidate else None,
            "asyncCandidate": async_candidate,
            "dependencies": render_pass["dependencies"],
            "acceptanceGates": render_pass["acceptanceGates"],
        }
        entries.append(entry)
        slot_by_pass[render_pass["id"]] = slot
    return {
        "$schema": QUEUE_SCHEDULE_SCHEMA_REF,
        "graph": graph["id"],
        "source": graph["_sourcePath"],
        "policy": {
            "asyncRequiresExplicitQueue": True,
            "fallbackRequiredForCompute": True,
            "webgpuMayCollapseToFallback": True,
        },
        "entries": entries,
    }


def validate_schedule_schema(schedule: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(schedule, load_json(ROOT / QUEUE_SCHEDULE_SCHEMA_PATH), "queueSchedule")
    if schedule.get("$schema") != QUEUE_SCHEDULE_SCHEMA_REF:
        errors.append(f"queueSchedule.$schema must be {QUEUE_SCHEDULE_SCHEMA_REF}: {schedule.get('$schema')}")
    return errors


def validate_schedule(schedule: dict[str, Any], graph: dict[str, Any]) -> list[str]:
    errors: list[str] = validate_schedule_schema(schedule)
    entries = schedule["entries"]
    by_pass = {entry["pass"]: entry for entry in entries}
    if len(by_pass) != len(entries):
        errors.append(f"{graph['id']} queue schedule contains duplicate pass entries")
    graph_pass_ids = {render_pass["id"] for render_pass in graph["passes"]}
    if set(by_pass) != graph_pass_ids:
        errors.append(f"{graph['id']} queue schedule pass set does not match graph pass set")
    for entry in entries:
        for dependency in entry["dependencies"]:
            if dependency not in by_pass:
                errors.append(f"{graph['id']} schedule entry {entry['pass']} depends on missing pass: {dependency}")
                continue
            if by_pass[dependency]["slot"] >= entry["slot"]:
                errors.append(f"{graph['id']} schedule entry {entry['pass']} is not after dependency {dependency}")
        if entry["queueKind"] == "compute" and not entry["fallbackQueue"]:
            errors.append(f"{graph['id']} compute schedule entry {entry['pass']} missing fallback queue")
        if entry["asyncCandidate"] and "async-eligibility-declared" not in entry["acceptanceGates"]:
            errors.append(f"{graph['id']} async candidate {entry['pass']} missing async-eligibility-declared gate")
    if not any(entry["asyncCandidate"] for entry in entries):
        errors.append(f"{graph['id']} queue schedule must expose at least one async candidate")
    return errors


def generated_schedules(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    schedules: dict[str, dict[str, Any]] = {}
    for graph in data["graphs"]:
        schedule = build_schedule(graph)
        errors = validate_schedule(schedule, graph)
        if errors:
            raise ValueError("\n".join(errors))
        schedules[graph["id"]] = schedule
    return schedules


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-queue-schedule.json"):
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
        schedules = generated_schedules(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    paths = artifact_paths(data)
    outputs = {paths[graph_id]: json.dumps(schedule, indent=2) + "\n" for graph_id, schedule in schedules.items() if graph_id in paths}
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "schedules": len(outputs),
        "entries": sum(len(schedule["entries"]) for schedule in schedules.values()),
        "asyncCandidates": sum(1 for schedule in schedules.values() for entry in schedule["entries"] if entry["asyncCandidate"]),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
