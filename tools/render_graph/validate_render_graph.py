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
else:
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative


ALLOWED_USAGES = {
    "color-attachment",
    "depth-read",
    "depth-write",
    "present-write",
    "sampled",
    "storage-read",
    "storage-write",
}
REQUIRED_BACKENDS = {"vulkan", "dx12", "webgpu"}
REQUIRED_GATES = {"render-graph-validate"}
REQUIRED_FRAME_GRAPH_MAPPING_GATES = {"frame-graph-validate", "dual-path-parity"}
REQUIRED_SHADER_LOCATIONS = {"position", "normal", "color", "uv", "instanceTransform", "instanceMaterial"}
REQUIRED_DESCRIPTOR_BINDINGS = {"sceneTexture", "sceneSampler", "cameraUniform", "lightingUniform"}
ALLOWED_DESCRIPTOR_TYPES = {"sampled-image", "sampler", "uniform-buffer"}
ALLOWED_DESCRIPTOR_STAGES = {"vertex", "fragment"}


def validate_unique(path: str, values: list[str], errors: list[str]) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            errors.append(f"{path} contains duplicate id: {value}")
        seen.add(value)


def detect_cycles(nodes: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str, stack: list[str]) -> None:
        if node_id in visited:
            return
        if node_id in visiting:
            errors.append(f"pass dependency cycle detected: {' -> '.join([*stack, node_id])}")
            return
        visiting.add(node_id)
        for dependency in nodes[node_id].get("dependencies", []):
            if dependency in nodes:
                visit(dependency, [*stack, node_id])
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id, [])
    return errors


def validate_graph(graph: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    graph_id = graph.get("id", "<unknown>")
    queues = {queue.get("id"): queue for queue in graph.get("queues", [])}
    resources = {resource.get("id"): resource for resource in graph.get("resources", [])}
    passes = {render_pass.get("id"): render_pass for render_pass in graph.get("passes", [])}

    validate_unique(f"{graph_id}.queues", [queue.get("id") for queue in graph.get("queues", [])], errors)
    validate_unique(f"{graph_id}.resources", [resource.get("id") for resource in graph.get("resources", [])], errors)
    validate_unique(f"{graph_id}.passes", [render_pass.get("id") for render_pass in graph.get("passes", [])], errors)

    for queue_id, queue in queues.items():
        fallback = queue.get("fallback")
        if fallback is not None and fallback not in queues:
            errors.append(f"{graph_id}.queues.{queue_id} fallback references unknown queue: {fallback}")

    for pass_id, render_pass in passes.items():
        if render_pass.get("queue") not in queues:
            errors.append(f"{graph_id}.passes.{pass_id} references unknown queue: {render_pass.get('queue')}")
        for dependency in render_pass.get("dependencies", []):
            if dependency not in passes:
                errors.append(f"{graph_id}.passes.{pass_id} depends on unknown pass: {dependency}")
        for access_kind in ("reads", "writes"):
            for access in render_pass.get(access_kind, []):
                resource_id = access.get("resource")
                usage = access.get("usage")
                if resource_id not in resources:
                    errors.append(f"{graph_id}.passes.{pass_id}.{access_kind} references unknown resource: {resource_id}")
                if usage not in ALLOWED_USAGES:
                    errors.append(f"{graph_id}.passes.{pass_id}.{access_kind} uses unknown resource usage: {usage}")
        if not render_pass.get("acceptanceGates"):
            errors.append(f"{graph_id}.passes.{pass_id}.acceptanceGates must be non-empty")

    errors.extend(detect_cycles(passes))

    backend_keys = set(graph.get("backendMappings", {}))
    missing_backends = sorted(REQUIRED_BACKENDS - backend_keys)
    if missing_backends:
        errors.append(f"{graph_id}.backendMappings missing backends: {', '.join(missing_backends)}")
    for backend, mapping in graph.get("backendMappings", {}).items():
        if mapping.get("status") != "supported":
            errors.append(f"{graph_id}.backendMappings.{backend} must be supported for the Phase 1 contract")
        if not mapping.get("notes"):
            errors.append(f"{graph_id}.backendMappings.{backend}.notes must be non-empty")

    all_gates = {gate for render_pass in passes.values() for gate in render_pass.get("acceptanceGates", [])}
    missing_gates = sorted(REQUIRED_GATES - all_gates)
    if missing_gates:
        errors.append(f"{graph_id} missing required acceptance gates: {', '.join(missing_gates)}")

    frame_graph_mappings = graph.get("runtimeMappings", {}).get("frameGraphPasses", [])
    if not frame_graph_mappings:
        errors.append(f"{graph_id}.runtimeMappings.frameGraphPasses must declare at least one runtime frame graph mapping")
    validate_unique(
        f"{graph_id}.runtimeMappings.frameGraphPasses",
        [mapping.get("frameGraphPass") for mapping in frame_graph_mappings],
        errors,
    )
    for mapping in frame_graph_mappings:
        render_graph_pass = mapping.get("renderGraphPass")
        if render_graph_pass not in passes:
            errors.append(
                f"{graph_id}.runtimeMappings.frameGraphPasses.{mapping.get('frameGraphPass')} "
                f"references unknown render graph pass: {render_graph_pass}"
            )
            continue
        gates = set(passes[render_graph_pass].get("acceptanceGates", []))
        missing_mapping_gates = sorted(REQUIRED_FRAME_GRAPH_MAPPING_GATES - gates)
        if missing_mapping_gates:
            errors.append(
                f"{graph_id}.runtimeMappings.frameGraphPasses.{mapping.get('frameGraphPass')} "
                f"mapped pass {render_graph_pass} missing gates: {', '.join(missing_mapping_gates)}"
            )

    pipeline_variants = graph.get("runtimeMappings", {}).get("pipelineVariants", [])
    if not pipeline_variants:
        errors.append(f"{graph_id}.runtimeMappings.pipelineVariants must declare at least one runtime pipeline variant")
    validate_unique(
        f"{graph_id}.runtimeMappings.pipelineVariants",
        [mapping.get("pipelineVariant") for mapping in pipeline_variants],
        errors,
    )
    for mapping in pipeline_variants:
        if not mapping.get("pipelineVariant"):
            errors.append(f"{graph_id}.runtimeMappings.pipelineVariants contains an empty pipeline variant id")

    runtime_mappings = graph.get("runtimeMappings", {})
    shader_interface = runtime_mappings.get("sceneShaderInterface", {})
    shader_locations = shader_interface.get("locations", {})
    missing_locations = sorted(REQUIRED_SHADER_LOCATIONS - set(shader_locations))
    if missing_locations:
        errors.append(f"{graph_id}.runtimeMappings.sceneShaderInterface.locations missing: {', '.join(missing_locations)}")
    location_values = [shader_locations.get(location) for location in REQUIRED_SHADER_LOCATIONS if location in shader_locations]
    if len(location_values) != len(set(location_values)):
        errors.append(f"{graph_id}.runtimeMappings.sceneShaderInterface.locations contains duplicate shader locations")
    vertex_attribute_count = shader_interface.get("vertexAttributeCount")
    if isinstance(vertex_attribute_count, int):
        for location_name, location in shader_locations.items():
            if isinstance(location, int) and location >= vertex_attribute_count:
                errors.append(
                    f"{graph_id}.runtimeMappings.sceneShaderInterface.locations.{location_name} "
                    f"must be less than vertexAttributeCount {vertex_attribute_count}"
                )
    descriptor_binding_count = shader_interface.get("descriptorBindingCount")
    if isinstance(descriptor_binding_count, int) and descriptor_binding_count < 1:
        errors.append(f"{graph_id}.runtimeMappings.sceneShaderInterface.descriptorBindingCount must be positive")
    texture_descriptors = runtime_mappings.get("textureDescriptors", {})
    descriptor_bindings = texture_descriptors.get("bindings", [])
    descriptor_names = [binding.get("name") for binding in descriptor_bindings]
    descriptor_indices = [binding.get("binding") for binding in descriptor_bindings]
    if texture_descriptors.get("set") != shader_interface.get("descriptorSet"):
        errors.append(
            f"{graph_id}.runtimeMappings.textureDescriptors.set must match "
            f"sceneShaderInterface.descriptorSet {shader_interface.get('descriptorSet')}"
        )
    if isinstance(descriptor_binding_count, int) and len(descriptor_bindings) != descriptor_binding_count:
        errors.append(
            f"{graph_id}.runtimeMappings.textureDescriptors.bindings count {len(descriptor_bindings)} "
            f"must match sceneShaderInterface.descriptorBindingCount {descriptor_binding_count}"
        )
    missing_descriptor_bindings = sorted(REQUIRED_DESCRIPTOR_BINDINGS - set(descriptor_names))
    if missing_descriptor_bindings:
        errors.append(f"{graph_id}.runtimeMappings.textureDescriptors.bindings missing: {', '.join(missing_descriptor_bindings)}")
    validate_unique(f"{graph_id}.runtimeMappings.textureDescriptors.bindings.names", descriptor_names, errors)
    validate_unique(f"{graph_id}.runtimeMappings.textureDescriptors.bindings.indices", descriptor_indices, errors)
    for binding in descriptor_bindings:
        index = binding.get("binding")
        if isinstance(descriptor_binding_count, int) and isinstance(index, int) and index >= descriptor_binding_count:
            errors.append(
                f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')} "
                f"must be less than sceneShaderInterface.descriptorBindingCount {descriptor_binding_count}"
            )
        if binding.get("descriptorType") not in ALLOWED_DESCRIPTOR_TYPES:
            errors.append(
                f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')} "
                f"uses unsupported descriptorType: {binding.get('descriptorType')}"
            )
        if not isinstance(binding.get("descriptorCount"), int) or binding.get("descriptorCount") < 1:
            errors.append(
                f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')} descriptorCount must be >= 1"
            )
        stages = binding.get("stages", [])
        if not stages:
            errors.append(f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')} stages must be non-empty")
        validate_unique(f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')}.stages", stages, errors)
        for stage in stages:
            if stage not in ALLOWED_DESCRIPTOR_STAGES:
                errors.append(
                    f"{graph_id}.runtimeMappings.textureDescriptors.bindings.{binding.get('name')} "
                    f"uses unsupported shader stage: {stage}"
                )
    scene_pipeline = runtime_mappings.get("scenePipeline", {})
    for key in ("depthTest", "depthWrite"):
        if key not in scene_pipeline:
            errors.append(f"{graph_id}.runtimeMappings.scenePipeline.{key} is required")
        elif not isinstance(scene_pipeline.get(key), bool):
            errors.append(f"{graph_id}.runtimeMappings.scenePipeline.{key} must be a boolean")
    return errors


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not data.get("graphs"):
        errors.append("render graph manifest must include at least one graph")
    for graph in data.get("graphs", []):
        errors.extend(validate_graph(graph))
    generated_docs = data.get("manifest", {}).get("generatedDocs", [])
    if not generated_docs:
        errors.append("render graph manifest generatedDocs must be non-empty")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "manifest": repo_relative(manifest_path), "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "manifest": repo_relative(manifest_path),
        "graphs": len(data["graphs"]),
        "passes": sum(len(graph["passes"]) for graph in data["graphs"]),
        "resources": sum(len(graph["resources"]) for graph in data["graphs"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
