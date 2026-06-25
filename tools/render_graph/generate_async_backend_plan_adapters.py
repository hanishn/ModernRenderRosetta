#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_capability_policy import generated_policies
    from tools.render_graph.generate_async_measured_defaults import generated_defaults
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_capability_policy import generated_policies
    from .generate_async_measured_defaults import generated_defaults
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_ADAPTERS = ROOT / "data" / "render-graph" / "async-backend-plan-adapters.json"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-backend-plan-adapters-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-backend-plan-adapters.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)


def validate_source_adapters(adapters: dict[str, Any], graph_ids: set[str]) -> list[str]:
    errors = validate_schema_subset(adapters, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncBackendPlanAdaptersSource")
    if adapters.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncBackendPlanAdaptersSource.$schema must be {SOURCE_SCHEMA_REF}: {adapters.get('$schema')}")
    if adapters.get("graph") not in graph_ids:
        errors.append(f"asyncBackendPlanAdaptersSource.graph references unknown graph: {adapters.get('graph')}")
    policy = adapters.get("adapterPolicy", {})
    if policy.get("sharedPlanRequired") is not True:
        errors.append("asyncBackendPlanAdaptersSource.adapterPolicy.sharedPlanRequired must be true")
    if policy.get("fallbackExecutionRequired") is not True:
        errors.append("asyncBackendPlanAdaptersSource.adapterPolicy.fallbackExecutionRequired must be true")
    if policy.get("backendAsyncExecutionEnabled") is not False:
        errors.append("asyncBackendPlanAdaptersSource.adapterPolicy.backendAsyncExecutionEnabled must be false")
    backend_ids = [backend.get("id") for backend in adapters.get("backends", [])]
    if sorted(backend_ids) != ["dx12", "vulkan", "webgpu"]:
        errors.append(f"asyncBackendPlanAdaptersSource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncBackendPlanAdaptersSource.backends contains duplicate backend ids")
    for backend in adapters.get("backends", []):
        if backend.get("requiredExecutionQueue") != "graphics":
            errors.append(f"asyncBackendPlanAdaptersSource.backends.{backend.get('id')}.requiredExecutionQueue must be graphics")
    return errors


def build_adapters(
    adapters: dict[str, Any],
    capability_policy: dict[str, Any],
    measured_defaults: dict[str, Any],
    source_adapters_path: Path,
) -> dict[str, Any]:
    capability_by_backend = {backend["id"]: backend for backend in capability_policy["backends"]}
    candidate_defaults = measured_defaults["candidateDefaults"]
    backend_adapters = []
    for backend in adapters["backends"]:
        capability = capability_by_backend[backend["id"]]
        candidate_plans = []
        for candidate in candidate_defaults:
            execution_queue = candidate["fallbackQueue"] if not candidate["asyncEnabledByDefault"] else candidate["queue"]
            candidate_plans.append({
                "pass": candidate["pass"],
                "requestedQueue": candidate["queue"],
                "executionQueue": execution_queue,
                "fallbackQueue": candidate["fallbackQueue"],
                "mode": candidate["mode"],
                "asyncEnabled": candidate["asyncEnabledByDefault"],
            })
        backend_adapters.append({
            "backend": backend["id"],
            "adapter": backend["adapter"],
            "queueFamilyModel": backend["queueFamilyModel"],
            "asyncCapability": capability["asyncCapability"],
            "requestedQueue": candidate_plans[0]["requestedQueue"],
            "executionQueue": candidate_plans[0]["executionQueue"],
            "fallbackQueue": candidate_plans[0]["fallbackQueue"],
            "mode": candidate_plans[0]["mode"],
            "asyncEnabled": candidate_plans[0]["asyncEnabled"],
            "sharedPlanCompatible": True,
            "fallbackCompatible": candidate_plans[0]["executionQueue"] == backend["requiredExecutionQueue"],
            "candidatePlans": candidate_plans,
            "notes": backend["notes"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": adapters["graph"],
        "sourceAdapters": repo_relative(source_adapters_path),
        "sourceCapabilityPolicy": "docs/render-graph/bootstrap-async-capability-policy.json",
        "sourceMeasuredDefaults": "docs/render-graph/bootstrap-async-measured-defaults.json",
        "adapterPolicy": adapters["adapterPolicy"],
        "backendAdapters": backend_adapters,
    }


def validate_generated_adapters(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncBackendPlanAdapters")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncBackendPlanAdapters.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    backend_ids = [backend.get("backend") for backend in report.get("backendAdapters", [])]
    if sorted(backend_ids) != ["dx12", "vulkan", "webgpu"]:
        errors.append(f"asyncBackendPlanAdapters.backendAdapters must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    for backend in report.get("backendAdapters", []):
        if backend.get("asyncEnabled") is not False:
            errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')} must keep async disabled")
        if backend.get("executionQueue") != "graphics":
            errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')} executionQueue must be graphics")
        if backend.get("fallbackQueue") != "graphics":
            errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')} fallbackQueue must be graphics")
        if backend.get("sharedPlanCompatible") is not True:
            errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')} sharedPlanCompatible must be true")
        if backend.get("fallbackCompatible") is not True:
            errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')} fallbackCompatible must be true")
        for candidate in backend.get("candidatePlans", []):
            if candidate.get("asyncEnabled") is not False:
                errors.append(f"asyncBackendPlanAdapters.{backend.get('backend')}.{candidate.get('pass')} must keep async disabled")
            if candidate.get("executionQueue") != candidate.get("fallbackQueue"):
                errors.append(
                    f"asyncBackendPlanAdapters.{backend.get('backend')}.{candidate.get('pass')} must execute on fallback queue"
                )
    return errors


def generated_adapters(data: dict[str, Any], adapters_path: Path = DEFAULT_ADAPTERS) -> dict[str, dict[str, Any]]:
    source_adapters = load_json(adapters_path)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    source_errors = validate_source_adapters(source_adapters, graph_ids)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    graph_id = source_adapters["graph"]
    capability_policy = generated_policies(data)[graph_id]
    measured_defaults = generated_defaults(data)[graph_id]
    report = build_adapters(source_adapters, capability_policy, measured_defaults, adapters_path)
    report_errors = validate_generated_adapters(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {graph_id: report}


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-async-backend-plan-adapters.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Backend Plan Adapters",
        "",
        "Generated from `data/render-graph/async-backend-plan-adapters.json`, async capability policy, and measured defaults. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source adapters: `{report['sourceAdapters']}`",
        f"- Source capability policy: `{report['sourceCapabilityPolicy']}`",
        f"- Source measured defaults: `{report['sourceMeasuredDefaults']}`",
        f"- Shared plan required: `{report['adapterPolicy']['sharedPlanRequired']}`",
        f"- Backend async execution enabled: `{report['adapterPolicy']['backendAsyncExecutionEnabled']}`",
        "",
        "## Backend Adapters",
        "",
        "| Backend | Adapter | Async capability | Requested | Execution | Fallback | Async | Compatible |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for backend in report["backendAdapters"]:
        lines.append(
            f"| `{backend['backend']}` | `{backend['adapter']}` | `{backend['asyncCapability']}` | "
            f"`{backend['requestedQueue']}` | `{backend['executionQueue']}` | `{backend['fallbackQueue']}` | "
            f"`{backend['asyncEnabled']}` | `{backend['fallbackCompatible']}` |"
        )
    lines.extend([
        "",
        "## Candidate Plans",
        "",
        "| Backend | Pass | Requested | Execution | Fallback | Mode | Async |",
        "|---|---|---|---|---|---|---|",
    ])
    for backend in report["backendAdapters"]:
        for candidate in backend["candidatePlans"]:
            lines.append(
                f"| `{backend['backend']}` | `{candidate['pass']}` | `{candidate['requestedQueue']}` | "
                f"`{candidate['executionQueue']}` | `{candidate['fallbackQueue']}` | `{candidate['mode']}` | "
                f"`{candidate['asyncEnabled']}` |"
            )
    return "\n".join(lines) + "\n"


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
    parser.add_argument("--adapters", type=Path, default=DEFAULT_ADAPTERS)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    adapters_path = args.adapters if args.adapters.is_absolute() else ROOT / args.adapters
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        adapters = generated_adapters(data, adapters_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    json_paths = artifact_paths(data)
    outputs: dict[Path, str] = {}
    for graph_id, report in adapters.items():
        if graph_id in json_paths:
            json_path = json_paths[graph_id]
            outputs[json_path] = json.dumps(report, indent=2) + "\n"
            outputs[json_path.with_suffix(".md")] = render_markdown(report)
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "adapters": len(adapters),
        "backendAdapters": sum(len(report["backendAdapters"]) for report in adapters.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
