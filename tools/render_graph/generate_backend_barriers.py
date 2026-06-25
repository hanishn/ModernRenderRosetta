#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_state_trace import generated_traces
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_state_trace import generated_traces
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from .validate_render_graph import validate


BACKENDS = ("vulkan", "dx12", "webgpu")
BACKEND_SEMANTICS = {
    "vulkan": {
        "barrierModel": "VkImageMemoryBarrier2/VkBufferMemoryBarrier2",
        "queueSync": "queue family ownership plus timeline-style ordering",
    },
    "dx12": {
        "barrierModel": "D3D12 resource barriers",
        "queueSync": "command queue fences",
    },
    "webgpu": {
        "barrierModel": "implicit usage transitions from pass/resource usage declarations",
        "queueSync": "single exposed queue with validated command encoder ordering",
    },
}
USAGE_MAP = {
    "vulkan": {
        "undefined": "VK_IMAGE_LAYOUT_UNDEFINED",
        "color-attachment": "VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL",
        "depth-read": "VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL",
        "depth-write": "VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL",
        "present-write": "VK_IMAGE_LAYOUT_PRESENT_SRC_KHR",
        "sampled": "VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL",
        "storage-read": "VK_ACCESS_2_SHADER_STORAGE_READ_BIT",
        "storage-write": "VK_ACCESS_2_SHADER_STORAGE_WRITE_BIT",
    },
    "dx12": {
        "undefined": "D3D12_RESOURCE_STATE_COMMON",
        "color-attachment": "D3D12_RESOURCE_STATE_RENDER_TARGET",
        "depth-read": "D3D12_RESOURCE_STATE_DEPTH_READ",
        "depth-write": "D3D12_RESOURCE_STATE_DEPTH_WRITE",
        "present-write": "D3D12_RESOURCE_STATE_PRESENT",
        "sampled": "D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE",
        "storage-read": "D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE",
        "storage-write": "D3D12_RESOURCE_STATE_UNORDERED_ACCESS",
    },
    "webgpu": {
        "undefined": "uninitialized",
        "color-attachment": "RENDER_ATTACHMENT",
        "depth-read": "TEXTURE_BINDING",
        "depth-write": "RENDER_ATTACHMENT",
        "present-write": "current texture attachment",
        "sampled": "TEXTURE_BINDING",
        "storage-read": "STORAGE_BINDING read",
        "storage-write": "STORAGE_BINDING write",
    },
}


def build_backend_plan(trace: dict[str, Any]) -> dict[str, Any]:
    plan: dict[str, Any] = {
        "graph": trace["graph"],
        "sourceTrace": "docs/render-graph/bootstrap-state-trace.json",
        "backends": {},
    }
    transition_events = [event for event in trace["events"] if event["transitionRequired"]]
    for backend in BACKENDS:
        backend_plan = {
            "barrierModel": BACKEND_SEMANTICS[backend]["barrierModel"],
            "queueSync": BACKEND_SEMANTICS[backend]["queueSync"],
            "barriers": [],
        }
        for event in transition_events:
            backend_plan["barriers"].append({
                "sequence": event["sequence"],
                "pass": event["pass"],
                "resource": event["resource"],
                "queue": event["queue"],
                "fallbackQueue": event["fallbackQueue"],
                "before": event["before"],
                "after": event["after"],
                "backendBefore": USAGE_MAP[backend][event["before"]],
                "backendAfter": USAGE_MAP[backend][event["after"]],
            })
        plan["backends"][backend] = backend_plan
    return plan


def validate_backend_plan(plan: dict[str, Any], trace: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    transition_count = sum(1 for event in trace["events"] if event["transitionRequired"])
    for backend in BACKENDS:
        backend_plan = plan.get("backends", {}).get(backend)
        if not backend_plan:
            errors.append(f"backend barrier plan missing backend: {backend}")
            continue
        barriers = backend_plan.get("barriers", [])
        if len(barriers) != transition_count:
            errors.append(f"{backend} barrier count {len(barriers)} does not match transition count {transition_count}")
        for barrier in barriers:
            for field in ("backendBefore", "backendAfter", "resource", "pass"):
                if not barrier.get(field):
                    errors.append(f"{backend} barrier sequence {barrier.get('sequence')} missing {field}")
    return errors


def generated_plans(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    traces = generated_traces(data)
    plans: dict[str, dict[str, Any]] = {}
    for graph_id, trace in traces.items():
        plan = build_backend_plan(trace)
        errors = validate_backend_plan(plan, trace)
        if errors:
            raise ValueError("\n".join(errors))
        plans[graph_id] = plan
    return plans


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-backend-barriers.json"):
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
        plans = generated_plans(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    paths = artifact_paths(data)
    outputs = {paths[graph_id]: json.dumps(plan, indent=2) + "\n" for graph_id, plan in plans.items() if graph_id in paths}
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "plans": len(outputs),
        "barriers": sum(len(plan["backends"]["vulkan"]["barriers"]) for plan in plans.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
