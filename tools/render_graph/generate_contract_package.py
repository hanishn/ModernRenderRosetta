#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_backend_barriers import generated_plans
    from tools.render_graph.generate_queue_schedule import generated_schedules
    from tools.render_graph.generate_state_trace import generated_traces
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_backend_barriers import generated_plans
    from .generate_queue_schedule import generated_schedules
    from .generate_state_trace import generated_traces
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from .validate_render_graph import validate


PACKAGE_VERSION = 1


def stable_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def stable_hash(value: Any) -> str:
    return hashlib.sha256(stable_json(value).encode("utf-8")).hexdigest()


def graph_without_private_fields(graph: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in graph.items() if not key.startswith("_")}


def build_package(data: dict[str, Any]) -> dict[str, Any]:
    traces = generated_traces(data)
    barrier_plans = generated_plans(data)
    schedules = generated_schedules(data)
    graphs: list[dict[str, Any]] = []
    for graph in data["graphs"]:
        graph_id = graph["id"]
        source_graph = graph_without_private_fields(graph)
        sections = {
            "graph": source_graph,
            "stateTrace": traces[graph_id],
            "backendBarriers": barrier_plans[graph_id],
            "queueSchedule": schedules[graph_id],
        }
        graphs.append({
            "id": graph_id,
            "source": graph["_sourcePath"],
            "sections": sections,
            "hashes": {key: stable_hash(value) for key, value in sections.items()},
        })
    package = {
        "packageVersion": PACKAGE_VERSION,
        "sourceManifest": repo_relative(DEFAULT_MANIFEST),
        "graphs": graphs,
    }
    package["packageHash"] = stable_hash({"packageVersion": package["packageVersion"], "graphs": package["graphs"]})
    return package


def validate_package(package: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if package.get("packageVersion") != PACKAGE_VERSION:
        errors.append(f"contract package version is invalid: {package.get('packageVersion')}")
    graph_ids = [graph.get("id") for graph in package.get("graphs", [])]
    if len(graph_ids) != len(set(graph_ids)):
        errors.append("contract package contains duplicate graph ids")
    for graph in package.get("graphs", []):
        sections = graph.get("sections", {})
        hashes = graph.get("hashes", {})
        for section in ("graph", "stateTrace", "backendBarriers", "queueSchedule"):
            if section not in sections:
                errors.append(f"{graph.get('id')} package missing section: {section}")
                continue
            expected = stable_hash(sections[section])
            if hashes.get(section) != expected:
                errors.append(f"{graph.get('id')} package hash mismatch for section: {section}")
        if sections.get("stateTrace", {}).get("graph") != graph.get("id"):
            errors.append(f"{graph.get('id')} state trace graph id does not match package graph id")
        if sections.get("backendBarriers", {}).get("graph") != graph.get("id"):
            errors.append(f"{graph.get('id')} backend barrier graph id does not match package graph id")
        if sections.get("queueSchedule", {}).get("graph") != graph.get("id"):
            errors.append(f"{graph.get('id')} queue schedule graph id does not match package graph id")
    expected_package_hash = stable_hash({
        "packageVersion": package.get("packageVersion"),
        "graphs": package.get("graphs", []),
    })
    if package.get("packageHash") != expected_package_hash:
        errors.append("contract package hash mismatch")
    return errors


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-contract-package.json"):
            paths["package"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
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
    package = build_package(data)
    package_errors = validate_package(package)
    if package_errors:
        print(json.dumps({"status": "fail", "errors": package_errors}, indent=2))
        return 1
    paths = artifact_paths(data)
    outputs = {paths["package"]: json.dumps(package, indent=2) + "\n"}
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "graphs": len(package["graphs"]),
        "packageHash": package["packageHash"],
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
