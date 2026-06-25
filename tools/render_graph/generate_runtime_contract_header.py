#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_backend_activation_matrix import build_matrix
    from tools.render_graph.generate_async_activation_dependency_graph import build_dependency_graph
    from tools.render_graph.generate_async_activation_transition_checklist import build_checklist
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
    from tools.render_graph.generate_async_device_identity_capture import generated_capture_plans
    from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from tools.render_graph.generate_async_measurement_ingestion_artifact_manifest import (
        OUTPUT as ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST,
        build_artifact_manifest,
        validate_artifact_manifest,
    )
    from tools.render_graph.generate_async_measurement_ingestion_report import (
        OUTPUT as ASYNC_MEASUREMENT_INGESTION_REPORT,
        build_report,
        validate_report,
    )
    from tools.render_graph.generate_async_measurement_truth_table_patch import (
        OUTPUT as ASYNC_MEASUREMENT_TRUTH_TABLE_PATCH,
        build_patch_preview,
        validate_patch_preview,
    )
    from tools.render_graph.generate_async_scheduler_core_contract import (
        DEFAULT_CONTRACT as ASYNC_SCHEDULER_CORE_SOURCE_CONTRACT,
        build_contract as build_async_scheduler_core_contract,
        validate_generated_contract as validate_async_scheduler_core_contract,
    )
    from tools.render_graph.generate_async_device_truth_table import generated_truth_tables
    from tools.render_graph.generate_async_measured_defaults import generated_defaults
    from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
    from tools.render_graph.generate_async_timing_evidence_capture import generated_capture_plans as generated_timing_capture_plans
    from tools.render_graph.generate_contract_package import build_package, validate_package
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_activation_matrix import build_matrix
    from .generate_async_activation_dependency_graph import build_dependency_graph
    from .generate_async_activation_transition_checklist import build_checklist
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_device_identity_capture import generated_capture_plans
    from .generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from .generate_async_measurement_ingestion_artifact_manifest import (
        OUTPUT as ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST,
    )
    from .generate_async_measurement_ingestion_artifact_manifest import build_artifact_manifest, validate_artifact_manifest
    from .generate_async_measurement_ingestion_report import OUTPUT as ASYNC_MEASUREMENT_INGESTION_REPORT
    from .generate_async_measurement_ingestion_report import build_report, validate_report
    from .generate_async_measurement_truth_table_patch import OUTPUT as ASYNC_MEASUREMENT_TRUTH_TABLE_PATCH
    from .generate_async_measurement_truth_table_patch import build_patch_preview, validate_patch_preview
    from .generate_async_scheduler_core_contract import DEFAULT_CONTRACT as ASYNC_SCHEDULER_CORE_SOURCE_CONTRACT
    from .generate_async_scheduler_core_contract import build_contract as build_async_scheduler_core_contract
    from .generate_async_scheduler_core_contract import validate_generated_contract as validate_async_scheduler_core_contract
    from .generate_async_device_truth_table import generated_truth_tables
    from .generate_async_measured_defaults import generated_defaults
    from .generate_async_scheduler_activation_preflight import build_preflight
    from .generate_async_timing_evidence_capture import generated_capture_plans as generated_timing_capture_plans
    from .generate_contract_package import build_package, validate_package
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_OUTPUT = ROOT / "include" / "vksample" / "generated" / "RenderGraphContract.hpp"
DEFAULT_TIMING_SAMPLE_EXPORT_CONTRACT = ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json"
CLANG_FORMAT = Path("C:/Program Files/LLVM/bin/clang-format.exe")


def cpp_string(value: str) -> str:
    return json.dumps(value)


def cpp_string_array(name: str, values: list[str]) -> list[str]:
    if not values:
        return [f"inline constexpr const char* {name}[] = {{}};"]
    prefix = f"inline constexpr const char* {name}[] = {{"
    suffix = "};"
    items = [cpp_string(value) for value in values]
    single_line = f"{prefix}{', '.join(items)}{suffix}"
    if len(single_line) <= 100:
        return [single_line]

    lines: list[str] = []
    current = prefix
    indent = " " * len(prefix)
    for index, item in enumerate(items):
        separator = "" if current.endswith("{") else ", "
        candidate = f"{current}{separator}{item}"
        if len(candidate) > 100 and not current.endswith("{"):
            lines.append(current + ",")
            current = f"{indent}{item}"
        else:
            current = candidate
        if index == len(items) - 1:
            lines.append(current + suffix)
    return lines


def cpp_bool_array(name: str, values: list[bool]) -> list[str]:
    items = ["true" if value else "false" for value in values]
    return [f"inline constexpr bool {name}[] = {{{', '.join(items)}}};"]


def cpp_int_array(name: str, values: list[int]) -> list[str]:
    items = [str(value) for value in values]
    return [f"inline constexpr int {name}[] = {{{', '.join(items)}}};"]


def cpp_identifier(value: str) -> str:
    parts = [part for part in value.replace("_", "-").split("-") if part]
    identifier = "".join(part[:1].upper() + part[1:] for part in parts)
    if not identifier or not (identifier[0].isalpha() or identifier[0] == "_"):
        identifier = f"Id{identifier}"
    return identifier


def cpp_handle_enum(name: str, values: list[str]) -> list[str]:
    lines = [f"enum class {name} {{"]
    for index, value in enumerate(values):
        lines.append(f"    {cpp_identifier(value)} = {index},")
    lines.append(f"    Count = {len(values)},")
    lines.append("};")
    return lines


def cpp_handle_value(enum_name: str, value: str) -> str:
    return f"{enum_name}::{cpp_identifier(value)}"


def descriptor_stage_mask(stages: list[str]) -> str:
    terms = [f"kShaderStage{cpp_identifier(stage)}Bit" for stage in stages]
    return " | ".join(terms) if terms else "0"


def render_header(
    package: dict,
    async_defaults: dict,
    async_backend_adapters: dict,
    async_device_truth_table: dict,
    async_device_identity_capture: dict,
    async_timing_evidence_capture: dict,
    async_timing_sample_export_contract: dict,
    async_measurement_ingestion_contract: dict,
    async_measurement_ingestion_artifact_manifest: dict,
    async_readiness_summary: dict,
    async_scheduler_activation_preflight: dict,
    async_scheduler_core_contract: dict,
    async_backend_activation_matrix: dict,
    async_activation_transition_checklist: dict,
    async_activation_dependency_graph: dict,
) -> str:
    graph = package["graphs"][0]
    graph_section = graph["sections"]["graph"]
    queue_schedule = graph["sections"]["queueSchedule"]
    hashes = graph["hashes"]
    queue_ids = [queue["id"] for queue in graph_section["queues"]]
    resource_ids = [resource["id"] for resource in graph_section["resources"]]
    pass_ids = [render_pass["id"] for render_pass in graph_section["passes"]]
    frame_graph_mappings = graph_section.get("runtimeMappings", {}).get("frameGraphPasses", [])
    frame_graph_pass_ids = [mapping["frameGraphPass"] for mapping in frame_graph_mappings]
    frame_graph_render_graph_pass_ids = [mapping["renderGraphPass"] for mapping in frame_graph_mappings]
    pipeline_variant_mappings = graph_section.get("runtimeMappings", {}).get("pipelineVariants", [])
    pipeline_variant_ids = [mapping["pipelineVariant"] for mapping in pipeline_variant_mappings]
    shader_interface = graph_section.get("runtimeMappings", {}).get("sceneShaderInterface", {})
    shader_locations = shader_interface.get("locations", {})
    texture_descriptors = graph_section.get("runtimeMappings", {}).get("textureDescriptors", {})
    texture_descriptor_bindings = texture_descriptors.get("bindings", [])
    scene_pipeline = graph_section.get("runtimeMappings", {}).get("scenePipeline", {})
    schedule_entries = queue_schedule["entries"]
    schedule_pass_ids = [entry["pass"] for entry in schedule_entries]
    schedule_queue_ids = [entry["queue"] for entry in schedule_entries]
    schedule_fallback_queue_ids = [entry["effectiveFallbackQueue"] or "" for entry in schedule_entries]
    schedule_async_candidate_ids = [entry["pass"] for entry in schedule_entries if entry["asyncCandidate"]]
    candidate_defaults = async_defaults["candidateDefaults"]
    async_default_pass_ids = [entry["pass"] for entry in candidate_defaults]
    async_default_queue_ids = [entry["queue"] for entry in candidate_defaults]
    async_default_fallback_queue_ids = [entry["fallbackQueue"] for entry in candidate_defaults]
    async_default_modes = [entry["mode"] for entry in candidate_defaults]
    async_default_reasons = [entry["reason"] for entry in candidate_defaults]
    async_default_enabled_values = [entry["asyncEnabledByDefault"] for entry in candidate_defaults]
    backend_adapters = async_backend_adapters["backendAdapters"]
    backend_ids = [entry["backend"] for entry in backend_adapters]
    backend_adapter_ids = [entry["adapter"] for entry in backend_adapters]
    backend_adapter_capabilities = [entry["asyncCapability"] for entry in backend_adapters]
    backend_adapter_requested_queue_ids = [entry["requestedQueue"] for entry in backend_adapters]
    backend_adapter_execution_queue_ids = [entry["executionQueue"] for entry in backend_adapters]
    backend_adapter_fallback_queue_ids = [entry["fallbackQueue"] for entry in backend_adapters]
    backend_adapter_modes = [entry["mode"] for entry in backend_adapters]
    truth_table_policy = async_device_truth_table["truthTablePolicy"]
    truth_table_required_evidence = async_device_truth_table["requiredEvidence"]
    truth_table_backend_rows = async_device_truth_table["backendRows"]
    truth_table_backend_ids = [entry["backend"] for entry in truth_table_backend_rows]
    truth_table_async_capabilities = [entry["asyncCapability"] for entry in truth_table_backend_rows]
    truth_table_adapter_ids = [entry["adapter"] for entry in truth_table_backend_rows]
    truth_table_required = [entry["truthTableRequired"] for entry in truth_table_backend_rows]
    truth_table_measured_device_counts = [entry["measuredDeviceCount"] for entry in truth_table_backend_rows]
    truth_table_unknown_device_modes = [entry["unknownDeviceMode"] for entry in truth_table_backend_rows]
    truth_table_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in truth_table_backend_rows]
    truth_table_fallback_compatible = [entry["fallbackCompatible"] for entry in truth_table_backend_rows]
    identity_capture_policy = async_device_identity_capture["capturePolicy"]
    identity_capture_required_evidence = async_device_identity_capture["requiredTruthTableEvidence"]
    identity_capture_captured_evidence = async_device_identity_capture["capturedEvidence"]
    identity_capture_deferred_evidence = async_device_identity_capture["deferredEvidence"]
    identity_capture_backend_rows = async_device_identity_capture["backendRows"]
    identity_capture_backend_ids = [entry["backend"] for entry in identity_capture_backend_rows]
    identity_capture_modes = [entry["captureMode"] for entry in identity_capture_backend_rows]
    identity_capture_device_identity_sources = [entry["deviceIdentitySource"] for entry in identity_capture_backend_rows]
    identity_capture_driver_version_sources = [entry["driverVersionSource"] for entry in identity_capture_backend_rows]
    identity_capture_queue_topology_sources = [entry["queueFamilyTopologySource"] for entry in identity_capture_backend_rows]
    identity_capture_output_row_ready = [entry["outputRowReady"] for entry in identity_capture_backend_rows]
    identity_capture_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in identity_capture_backend_rows]
    timing_capture_policy = async_timing_evidence_capture["capturePolicy"]
    timing_capture_required_evidence = async_timing_evidence_capture["requiredTruthTableEvidence"]
    timing_capture_prerequisite_evidence = async_timing_evidence_capture["prerequisiteEvidence"]
    timing_capture_captured_evidence = async_timing_evidence_capture["capturedEvidence"]
    timing_capture_backend_rows = async_timing_evidence_capture["backendRows"]
    timing_capture_backend_ids = [entry["backend"] for entry in timing_capture_backend_rows]
    timing_capture_modes = [entry["captureMode"] for entry in timing_capture_backend_rows]
    timing_capture_gpu_timing_sources = [entry["gpuTimingSource"] for entry in timing_capture_backend_rows]
    timing_capture_cpu_timing_sources = [entry["cpuTimingSource"] for entry in timing_capture_backend_rows]
    timing_capture_regression_window_sources = [entry["regressionWindowSource"] for entry in timing_capture_backend_rows]
    timing_capture_measurement_output_ready = [entry["measurementOutputReady"] for entry in timing_capture_backend_rows]
    timing_capture_output_row_ready = [entry["outputRowReady"] for entry in timing_capture_backend_rows]
    timing_capture_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in timing_capture_backend_rows]
    timing_sample_export_policy = async_timing_sample_export_contract["exportPolicy"]
    timing_sample_export_outputs = async_timing_sample_export_contract["outputs"]
    timing_sample_export_manifest_contract = async_timing_sample_export_contract["manifestContract"]
    timing_sample_export_backend_rows = async_timing_sample_export_contract["backends"]
    timing_sample_export_backend_ids = [entry["id"] for entry in timing_sample_export_backend_rows]
    timing_sample_export_runtime_ready = [entry["runtimeExportReady"] for entry in timing_sample_export_backend_rows]
    timing_sample_export_sample_output_ready = [entry["sampleOutputReady"] for entry in timing_sample_export_backend_rows]
    timing_sample_export_manifest_output_ready = [entry["manifestOutputReady"] for entry in timing_sample_export_backend_rows]
    timing_sample_export_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in timing_sample_export_backend_rows]
    measurement_ingestion_policy = async_measurement_ingestion_contract["ingestionPolicy"]
    measurement_ingestion_inputs = async_measurement_ingestion_contract["inputs"]
    measurement_ingestion_outputs = async_measurement_ingestion_contract["outputs"]
    measurement_ingestion_required_gates = async_measurement_ingestion_contract["requiredValidationGates"]
    measurement_ingestion_backend_rows = async_measurement_ingestion_contract["backendRows"]
    measurement_ingestion_backend_ids = [entry["backend"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_manifest_sample_file_present = [
        entry["manifestSampleFilePresent"] for entry in measurement_ingestion_backend_rows
    ]
    measurement_ingestion_timing_sample_present = [entry["timingSamplePresent"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_truth_table_required = [entry["truthTableRequired"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_ready = [entry["ingestionReady"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_rows_accepted = [entry["measurementRowsAccepted"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_truth_table_patch_ready = [entry["truthTablePatchReady"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in measurement_ingestion_backend_rows]
    measurement_ingestion_artifacts = async_measurement_ingestion_artifact_manifest["artifacts"]
    measurement_ingestion_artifact_kinds = [entry["kind"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_paths = [entry["path"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_sha256s = [entry["sha256"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_schemas = [entry["schema"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_source_truth_tables = [entry["sourceTruthTable"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_source_truth_table_sha256s = [
        entry["sourceTruthTableSha256"] for entry in measurement_ingestion_artifacts
    ]
    measurement_ingestion_artifact_authorities = [entry["authority"] for entry in measurement_ingestion_artifacts]
    measurement_ingestion_artifact_write_decisions = [entry["writeDecision"] for entry in measurement_ingestion_artifacts]
    async_readiness_backend_rows = async_readiness_summary["backendRows"]
    async_readiness_backend_ids = [entry["backend"] for entry in async_readiness_backend_rows]
    async_readiness_scheduler_modes = [entry["schedulerMode"] for entry in async_readiness_backend_rows]
    async_readiness_execution_queues = [entry["executionQueue"] for entry in async_readiness_backend_rows]
    async_readiness_truth_table_measured_counts = [
        entry["truthTableMeasuredDeviceCount"] for entry in async_readiness_backend_rows
    ]
    async_readiness_identity_output_ready = [entry["identityOutputRowReady"] for entry in async_readiness_backend_rows]
    async_readiness_timing_measurement_output_ready = [
        entry["timingMeasurementOutputReady"] for entry in async_readiness_backend_rows
    ]
    async_readiness_timing_output_ready = [entry["timingOutputRowReady"] for entry in async_readiness_backend_rows]
    async_readiness_sample_output_ready = [entry["sampleOutputReady"] for entry in async_readiness_backend_rows]
    async_readiness_manifest_output_ready = [entry["manifestOutputReady"] for entry in async_readiness_backend_rows]
    async_readiness_ingestion_artifact_manifest_present = [
        entry["ingestionArtifactManifestPresent"] for entry in async_readiness_backend_rows
    ]
    async_readiness_ingestion_artifact_manifest_artifact_counts = [
        entry["ingestionArtifactManifestArtifactCount"] for entry in async_readiness_backend_rows
    ]
    async_readiness_ingestion_artifact_manifest_shares_source_truth_table = [
        entry["ingestionArtifactManifestSharesSourceTruthTable"] for entry in async_readiness_backend_rows
    ]
    async_readiness_ingestion_artifact_manifest_truth_table_mutation_allowed = [
        entry["ingestionArtifactManifestTruthTableMutationAllowed"] for entry in async_readiness_backend_rows
    ]
    async_readiness_ingestion_artifact_manifest_write_decisions = [
        entry["ingestionArtifactManifestWriteDecision"] for entry in async_readiness_backend_rows
    ]
    async_readiness_write_guard_allowed = [entry["writeGuardAllowed"] for entry in async_readiness_backend_rows]
    async_readiness_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in async_readiness_backend_rows]
    async_activation_rows = async_scheduler_activation_preflight["backendRows"]
    async_activation_backend_ids = [entry["backend"] for entry in async_activation_rows]
    async_activation_readiness_statuses = [entry["readinessStatus"] for entry in async_activation_rows]
    async_activation_scheduler_modes = [entry["schedulerMode"] for entry in async_activation_rows]
    async_activation_execution_queues = [entry["executionQueue"] for entry in async_activation_rows]
    async_activation_readiness_blocked = [entry["readinessBlocked"] for entry in async_activation_rows]
    async_activation_manifest_provenance_ready = [entry["manifestProvenanceReady"] for entry in async_activation_rows]
    async_activation_write_guard_allowed = [entry["writeGuardAllowed"] for entry in async_activation_rows]
    async_activation_async_default_allowed = [entry["asyncDefaultAllowed"] for entry in async_activation_rows]
    async_activation_allowed = [entry["asyncSchedulerActivationAllowed"] for entry in async_activation_rows]
    async_activation_decisions = [entry["decision"] for entry in async_activation_rows]
    async_activation_denial_reason_counts = [len(entry["denialReasons"]) for entry in async_activation_rows]
    async_scheduler_core_policy = async_scheduler_core_contract["schedulerPolicy"]
    async_scheduler_core_stage_rows = async_scheduler_core_contract["schedulerStages"]
    async_scheduler_core_stage_ids = [entry["id"] for entry in async_scheduler_core_stage_rows]
    async_scheduler_core_stage_owners = [entry["owner"] for entry in async_scheduler_core_stage_rows]
    async_scheduler_core_stage_required_artifacts = [entry["requiredArtifact"] for entry in async_scheduler_core_stage_rows]
    async_scheduler_core_stage_activation_blockers = [entry["activationBlocker"] for entry in async_scheduler_core_stage_rows]
    async_scheduler_core_stage_artifact_present = [entry["artifactPresent"] for entry in async_scheduler_core_stage_rows]
    async_scheduler_core_backend_rows = async_scheduler_core_contract["backendRows"]
    async_scheduler_core_backend_ids = [entry["backend"] for entry in async_scheduler_core_backend_rows]
    async_scheduler_core_backend_queue_models = [entry["queueModel"] for entry in async_scheduler_core_backend_rows]
    async_scheduler_core_backend_required_fallback_queues = [
        entry["requiredFallbackQueue"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_adapter_execution_queues = [
        entry["adapterExecutionQueue"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_preflight_execution_queues = [
        entry["preflightExecutionQueue"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_async_execution_queues = [
        entry["asyncExecutionQueue"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_readiness_statuses = [entry["readinessStatus"] for entry in async_scheduler_core_backend_rows]
    async_scheduler_core_backend_runtime_activation_allowed = [
        entry["runtimeActivationAllowed"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_async_default_allowed = [
        entry["asyncDefaultAllowed"] for entry in async_scheduler_core_backend_rows
    ]
    async_scheduler_core_backend_decisions = [entry["decision"] for entry in async_scheduler_core_backend_rows]
    async_scheduler_core_candidates = async_scheduler_core_contract["asyncCandidates"]
    async_scheduler_core_candidate_pass_ids = [entry["pass"] for entry in async_scheduler_core_candidates]
    async_scheduler_core_candidate_requested_queue_ids = [entry["requestedQueue"] for entry in async_scheduler_core_candidates]
    async_scheduler_core_candidate_fallback_queue_ids = [entry["fallbackQueue"] for entry in async_scheduler_core_candidates]
    async_scheduler_core_candidate_acceptance_gate_counts = [
        len(entry["acceptanceGates"]) for entry in async_scheduler_core_candidates
    ]
    async_scheduler_core_candidate_required_gates_covered = [
        all(entry["requiredGatesCovered"].values()) for entry in async_scheduler_core_candidates
    ]
    async_backend_activation_rows = async_backend_activation_matrix["backendRows"]
    async_backend_activation_backend_ids = [entry["backend"] for entry in async_backend_activation_rows]
    async_backend_activation_adapter_ids = [entry["adapter"] for entry in async_backend_activation_rows]
    async_backend_activation_pass_ids = [entry["pass"] for entry in async_backend_activation_rows]
    async_backend_activation_requested_queue_ids = [entry["requestedQueue"] for entry in async_backend_activation_rows]
    async_backend_activation_execution_queue_ids = [entry["executionQueue"] for entry in async_backend_activation_rows]
    async_backend_activation_fallback_queue_ids = [entry["fallbackQueue"] for entry in async_backend_activation_rows]
    async_backend_activation_adapter_modes = [entry["adapterMode"] for entry in async_backend_activation_rows]
    async_backend_activation_decisions = [entry["activationDecision"] for entry in async_backend_activation_rows]
    async_backend_activation_allowed = [entry["activationAllowed"] for entry in async_backend_activation_rows]
    async_backend_activation_effective_modes = [entry["effectiveSchedulerMode"] for entry in async_backend_activation_rows]
    async_backend_activation_effective_async_enabled = [entry["effectiveAsyncEnabled"] for entry in async_backend_activation_rows]
    async_backend_activation_fallback_compatible = [entry["fallbackCompatible"] for entry in async_backend_activation_rows]
    async_backend_activation_denial_reason_counts = [entry["denialReasonCount"] for entry in async_backend_activation_rows]
    async_activation_transition_sections = async_activation_transition_checklist["sections"]
    async_activation_transition_items = [
        {**item, "section": section["id"]}
        for section in async_activation_transition_sections
        for item in section["items"]
    ]
    async_activation_transition_section_ids = [section["id"] for section in async_activation_transition_sections]
    async_activation_transition_item_ids = [entry["id"] for entry in async_activation_transition_items]
    async_activation_transition_item_section_ids = [entry["section"] for entry in async_activation_transition_items]
    async_activation_transition_surfaces = [entry["surface"] for entry in async_activation_transition_items]
    async_activation_transition_fields = [entry["field"] for entry in async_activation_transition_items]
    async_activation_transition_owner_surfaces = [entry["ownerSurface"] for entry in async_activation_transition_items]
    async_activation_transition_current_states = [entry["currentState"] for entry in async_activation_transition_items]
    async_activation_transition_current_values = [entry["currentValue"] for entry in async_activation_transition_items]
    async_activation_transition_target_values = [entry["targetValue"] for entry in async_activation_transition_items]
    async_activation_transition_verifications = [entry["verification"] for entry in async_activation_transition_items]
    async_activation_dependency_nodes = async_activation_dependency_graph["nodes"]
    async_activation_dependency_edges = async_activation_dependency_graph["edges"]
    async_activation_dependency_node_ids = [entry["id"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_node_kinds = [entry["kind"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_node_surfaces = [entry["surface"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_node_owner_surfaces = [entry["ownerSurface"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_node_current_states = [entry["currentState"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_node_target_states = [entry["targetState"] for entry in async_activation_dependency_nodes]
    async_activation_dependency_edge_from_ids = [entry["from"] for entry in async_activation_dependency_edges]
    async_activation_dependency_edge_to_ids = [entry["to"] for entry in async_activation_dependency_edges]
    async_activation_dependency_edge_relations = [entry["relation"] for entry in async_activation_dependency_edges]
    async_activation_dependency_edge_required_for_opt_in = [entry["requiredForOptIn"] for entry in async_activation_dependency_edges]
    async_activation_dependency_edge_verifications = [entry["verification"] for entry in async_activation_dependency_edges]
    backend_adapter_plan_entries = [
        {
            "backend": backend["backend"],
            "pass": candidate["pass"],
            "requestedQueue": candidate["requestedQueue"],
            "executionQueue": candidate["executionQueue"],
            "fallbackQueue": candidate["fallbackQueue"],
            "asyncEnabled": candidate["asyncEnabled"],
            "sharedPlanCompatible": backend["sharedPlanCompatible"],
            "fallbackCompatible": backend["fallbackCompatible"],
        }
        for backend in backend_adapters
        for candidate in backend["candidatePlans"]
    ]
    frame_graph_mapping_lines = ["inline constexpr FrameGraphMapping kBootstrapFrameGraphMappings[] = {"]
    for mapping in frame_graph_mappings:
        frame_graph_mapping_lines.append(
            f"    {{{cpp_handle_value('FrameGraphPassHandle', mapping['frameGraphPass'])}, "
            f"{cpp_handle_value('PassHandle', mapping['renderGraphPass'])}}},"
        )
    frame_graph_mapping_lines.append("};")
    schedule_entry_lines = ["inline constexpr ScheduleEntry kBootstrapScheduleEntries[] = {"]
    for entry in schedule_entries:
        fallback = cpp_handle_value("QueueHandle", entry["effectiveFallbackQueue"]) if entry["effectiveFallbackQueue"] else "QueueHandle::Count"
        schedule_entry_lines.append(
            f"    {{{cpp_handle_value('PassHandle', entry['pass'])}, {cpp_handle_value('QueueHandle', entry['queue'])}, "
            f"{fallback}, {'true' if entry['effectiveFallbackQueue'] else 'false'}, {'true' if entry['asyncCandidate'] else 'false'}}},"
        )
    schedule_entry_lines.append("};")
    async_default_entry_lines = ["inline constexpr AsyncSchedulerDefaultEntry kBootstrapAsyncSchedulerDefaultEntries[] = {"]
    for entry in candidate_defaults:
        async_default_entry_lines.append(
            f"    {{{cpp_handle_value('PassHandle', entry['pass'])}, {cpp_handle_value('QueueHandle', entry['queue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['fallbackQueue'])}, {'true' if entry['asyncEnabledByDefault'] else 'false'}}},"
        )
    async_default_entry_lines.append("};")
    async_backend_adapter_entry_lines = [
        "inline constexpr AsyncBackendAdapterPlanEntry kBootstrapAsyncBackendAdapterPlanEntries[] = {"
    ]
    for entry in backend_adapter_plan_entries:
        async_backend_adapter_entry_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_handle_value('PassHandle', entry['pass'])}, "
            f"{cpp_handle_value('QueueHandle', entry['requestedQueue'])}, {cpp_handle_value('QueueHandle', entry['executionQueue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['fallbackQueue'])}, {'true' if entry['asyncEnabled'] else 'false'}, "
            f"{'true' if entry['sharedPlanCompatible'] else 'false'}, {'true' if entry['fallbackCompatible'] else 'false'}}},"
        )
    async_backend_adapter_entry_lines.append("};")
    async_backend_activation_matrix_row_lines = [
        "inline constexpr AsyncBackendActivationMatrixRow kBootstrapAsyncBackendActivationMatrixRows[] = {"
    ]
    for entry in async_backend_activation_rows:
        async_backend_activation_matrix_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['adapter'])}, "
            f"{cpp_handle_value('PassHandle', entry['pass'])}, {cpp_handle_value('QueueHandle', entry['requestedQueue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['executionQueue'])}, {cpp_handle_value('QueueHandle', entry['fallbackQueue'])}, "
            f"{cpp_string(entry['adapterMode'])}, {cpp_string(entry['activationDecision'])}, "
            f"{'true' if entry['activationAllowed'] else 'false'}, {cpp_string(entry['effectiveSchedulerMode'])}, "
            f"{'true' if entry['effectiveAsyncEnabled'] else 'false'}, {'true' if entry['fallbackCompatible'] else 'false'}, "
            f"{entry['denialReasonCount']}}},"
        )
    async_backend_activation_matrix_row_lines.append("};")
    async_device_truth_table_backend_row_lines = [
        "inline constexpr AsyncDeviceTruthTableBackendRow kBootstrapAsyncDeviceTruthTableBackendRows[] = {"
    ]
    for entry in truth_table_backend_rows:
        async_device_truth_table_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['asyncCapability'])}, "
            f"{cpp_string(entry['adapter'])}, {'true' if entry['truthTableRequired'] else 'false'}, "
            f"{entry['measuredDeviceCount']}, {cpp_string(entry['unknownDeviceMode'])}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}, {'true' if entry['fallbackCompatible'] else 'false'}}},"
        )
    async_device_truth_table_backend_row_lines.append("};")
    async_device_identity_capture_backend_row_lines = [
        "inline constexpr AsyncDeviceIdentityCaptureBackendRow kBootstrapAsyncDeviceIdentityCaptureBackendRows[] = {"
    ]
    for entry in identity_capture_backend_rows:
        async_device_identity_capture_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['captureMode'])}, "
            f"{cpp_string(entry['deviceIdentitySource'])}, {cpp_string(entry['driverVersionSource'])}, "
            f"{cpp_string(entry['queueFamilyTopologySource'])}, {'true' if entry['outputRowReady'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}}},"
        )
    async_device_identity_capture_backend_row_lines.append("};")
    async_timing_evidence_capture_backend_row_lines = [
        "inline constexpr AsyncTimingEvidenceCaptureBackendRow kBootstrapAsyncTimingEvidenceCaptureBackendRows[] = {"
    ]
    for entry in timing_capture_backend_rows:
        async_timing_evidence_capture_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['captureMode'])}, "
            f"{cpp_string(entry['gpuTimingSource'])}, {cpp_string(entry['cpuTimingSource'])}, "
            f"{cpp_string(entry['regressionWindowSource'])}, {'true' if entry['measurementOutputReady'] else 'false'}, "
            f"{'true' if entry['outputRowReady'] else 'false'}, {'true' if entry['asyncDefaultAllowed'] else 'false'}}},"
        )
    async_timing_evidence_capture_backend_row_lines.append("};")
    async_timing_sample_export_backend_row_lines = [
        "inline constexpr AsyncTimingSampleExportBackendRow kBootstrapAsyncTimingSampleExportBackendRows[] = {"
    ]
    for entry in timing_sample_export_backend_rows:
        async_timing_sample_export_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['id'])}, {'true' if entry['runtimeExportReady'] else 'false'}, "
            f"{'true' if entry['sampleOutputReady'] else 'false'}, {'true' if entry['manifestOutputReady'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}}},"
        )
    async_timing_sample_export_backend_row_lines.append("};")
    async_measurement_ingestion_backend_row_lines = [
        "inline constexpr AsyncMeasurementIngestionBackendRow kBootstrapAsyncMeasurementIngestionBackendRows[] = {"
    ]
    for entry in measurement_ingestion_backend_rows:
        async_measurement_ingestion_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, "
            f"{'true' if entry['manifestSampleFilePresent'] else 'false'}, "
            f"{'true' if entry['timingSamplePresent'] else 'false'}, "
            f"{'true' if entry['truthTableRequired'] else 'false'}, "
            f"{'true' if entry['ingestionReady'] else 'false'}, "
            f"{'true' if entry['measurementRowsAccepted'] else 'false'}, "
            f"{'true' if entry['truthTablePatchReady'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}}},"
        )
    async_measurement_ingestion_backend_row_lines.append("};")
    async_measurement_ingestion_artifact_row_lines = [
        "inline constexpr AsyncMeasurementIngestionArtifactManifestRow kBootstrapAsyncMeasurementIngestionArtifactManifestRows[] = {"
    ]
    for entry in measurement_ingestion_artifacts:
        async_measurement_ingestion_artifact_row_lines.append(
            f"    {{{cpp_string(entry['kind'])}, {cpp_string(entry['path'])}, {cpp_string(entry['sha256'])}, "
            f"{cpp_string(entry['schema'])}, {cpp_string(entry['sourceTruthTable'])}, "
            f"{cpp_string(entry['sourceTruthTableSha256'])}, {cpp_string(entry['authority'])}, "
            f"{cpp_string(entry['writeDecision'])}}},"
        )
    async_measurement_ingestion_artifact_row_lines.append("};")
    async_readiness_summary_backend_row_lines = [
        "inline constexpr AsyncReadinessSummaryBackendRow kBootstrapAsyncReadinessSummaryBackendRows[] = {"
    ]
    for entry in async_readiness_backend_rows:
        async_readiness_summary_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['schedulerMode'])}, "
            f"{cpp_handle_value('QueueHandle', entry['executionQueue'])}, {entry['truthTableMeasuredDeviceCount']}, "
            f"{'true' if entry['identityOutputRowReady'] else 'false'}, "
            f"{'true' if entry['timingMeasurementOutputReady'] else 'false'}, "
            f"{'true' if entry['timingOutputRowReady'] else 'false'}, {'true' if entry['sampleOutputReady'] else 'false'}, "
            f"{'true' if entry['manifestOutputReady'] else 'false'}, "
            f"{'true' if entry['ingestionArtifactManifestPresent'] else 'false'}, "
            f"{entry['ingestionArtifactManifestArtifactCount']}, "
            f"{'true' if entry['ingestionArtifactManifestSharesSourceTruthTable'] else 'false'}, "
            f"{'true' if entry['ingestionArtifactManifestTruthTableMutationAllowed'] else 'false'}, "
            f"{cpp_string(entry['ingestionArtifactManifestWriteDecision'])}, "
            f"{'true' if entry['writeGuardAllowed'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}}},"
        )
    async_readiness_summary_backend_row_lines.append("};")
    async_scheduler_activation_preflight_backend_row_lines = [
        "inline constexpr AsyncSchedulerActivationPreflightBackendRow kBootstrapAsyncSchedulerActivationPreflightBackendRows[] = {"
    ]
    for entry in async_activation_rows:
        async_scheduler_activation_preflight_backend_row_lines.append(
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['readinessStatus'])}, "
            f"{cpp_string(entry['schedulerMode'])}, {cpp_handle_value('QueueHandle', entry['executionQueue'])}, "
            f"{'true' if entry['readinessBlocked'] else 'false'}, "
            f"{'true' if entry['manifestProvenanceReady'] else 'false'}, "
            f"{'true' if entry['writeGuardAllowed'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}, "
            f"{'true' if entry['asyncSchedulerActivationAllowed'] else 'false'}, {cpp_string(entry['decision'])}, "
            f"{len(entry['denialReasons'])}}},"
        )
    async_scheduler_activation_preflight_backend_row_lines.append("};")
    descriptor_binding_constant_lines = [
        f"inline constexpr int kTextureDescriptor{cpp_identifier(binding['name'])}Binding = {binding['binding']};"
        for binding in texture_descriptor_bindings
    ]
    descriptor_metadata_constant_lines: list[str] = []
    for binding in texture_descriptor_bindings:
        name = cpp_identifier(binding["name"])
        descriptor_metadata_constant_lines.extend([
            f"inline constexpr TextureDescriptorTypeHandle kTextureDescriptor{name}Type = "
            f"{cpp_handle_value('TextureDescriptorTypeHandle', binding['descriptorType'])};",
            f"inline constexpr int kTextureDescriptor{name}DescriptorCount = {binding['descriptorCount']};",
            f"inline constexpr unsigned int kTextureDescriptor{name}Stages = {descriptor_stage_mask(binding['stages'])};",
        ])
    lines = [
        "#pragma once",
        "",
        "// Generated from data/render-graph. Do not hand-edit.",
        "",
        "#include <string_view>",
        "",
        "namespace vksample::generated::render_graph {",
        "",
        f"inline constexpr int kContractPackageVersion = {package['packageVersion']};",
        f"inline constexpr const char* kContractPackageHash = {cpp_string(package['packageHash'])};",
        f"inline constexpr const char* kContractPackagePath = {cpp_string('docs/render-graph/bootstrap-contract-package.json')};",
        f"inline constexpr const char* kBootstrapGraphId = {cpp_string(graph['id'])};",
        f"inline constexpr const char* kBootstrapGraphSource = {cpp_string(graph['source'])};",
        f"inline constexpr const char* kBootstrapGraphHash = {cpp_string(hashes['graph'])};",
        f"inline constexpr const char* kBootstrapStateTraceHash = {cpp_string(hashes['stateTrace'])};",
        f"inline constexpr const char* kBootstrapBackendBarriersHash = {cpp_string(hashes['backendBarriers'])};",
        f"inline constexpr const char* kBootstrapQueueScheduleHash = {cpp_string(hashes['queueSchedule'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasuredDefaultsPath = {cpp_string('docs/render-graph/bootstrap-async-measured-defaults.json')};",
        f"inline constexpr const char* kBootstrapAsyncBackendPlanAdaptersPath = {cpp_string('docs/render-graph/bootstrap-async-backend-plan-adapters.json')};",
        f"inline constexpr const char* kBootstrapAsyncDeviceTruthTablePath = {cpp_string('docs/render-graph/bootstrap-async-device-truth-table.json')};",
        f"inline constexpr const char* kBootstrapAsyncDeviceIdentityCapturePath = {cpp_string('docs/render-graph/bootstrap-async-device-identity-capture.json')};",
        f"inline constexpr const char* kBootstrapAsyncTimingEvidenceCapturePath = {cpp_string('docs/render-graph/bootstrap-async-timing-evidence-capture.json')};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportContractPath = {cpp_string('data/render-graph/async-timing-sample-export-contract.json')};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionContractPath = {cpp_string('docs/render-graph/bootstrap-async-measurement-ingestion-contract.json')};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestPath = {cpp_string(repo_relative(ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST))};",
        f"inline constexpr const char* kBootstrapAsyncReadinessSummaryPath = {cpp_string('docs/render-graph/bootstrap-async-readiness-summary.json')};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightPath = {cpp_string('docs/render-graph/bootstrap-async-scheduler-activation-preflight.json')};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerCoreContractPath = {cpp_string('docs/render-graph/bootstrap-async-scheduler-core-contract.json')};",
        f"inline constexpr const char* kBootstrapAsyncBackendActivationMatrixPath = {cpp_string('docs/render-graph/bootstrap-async-backend-activation-matrix.json')};",
        f"inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistPath = {cpp_string('docs/render-graph/bootstrap-async-activation-transition-checklist.json')};",
        f"inline constexpr const char* kBootstrapAsyncActivationDependencyGraphPath = {cpp_string('docs/render-graph/bootstrap-async-activation-dependency-graph.json')};",
        f"inline constexpr int kBootstrapQueueCount = {len(graph_section['queues'])};",
        f"inline constexpr int kBootstrapResourceCount = {len(graph_section['resources'])};",
        f"inline constexpr int kBootstrapPassCount = {len(graph_section['passes'])};",
        f"inline constexpr int kBootstrapFrameGraphMappingCount = {len(frame_graph_mappings)};",
        f"inline constexpr int kBootstrapPipelineVariantCount = {len(pipeline_variant_mappings)};",
        f"inline constexpr int kBootstrapScheduleEntryCount = {len(schedule_entries)};",
        f"inline constexpr int kBootstrapAsyncSchedulerDefaultEntryCount = {len(candidate_defaults)};",
        f"inline constexpr int kBootstrapAsyncBackendAdapterCount = {len(backend_adapters)};",
        f"inline constexpr int kBootstrapAsyncBackendAdapterPlanEntryCount = {len(backend_adapter_plan_entries)};",
        f"inline constexpr int kBootstrapAsyncDeviceTruthTableRequiredEvidenceCount = {len(truth_table_required_evidence)};",
        f"inline constexpr int kBootstrapAsyncDeviceTruthTableBackendRowCount = {len(truth_table_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncDeviceTruthTableMeasuredDeviceCount = {async_device_truth_table['measuredDeviceCount']};",
        f"inline constexpr int kBootstrapAsyncDeviceIdentityCaptureRequiredEvidenceCount = {len(identity_capture_required_evidence)};",
        f"inline constexpr int kBootstrapAsyncDeviceIdentityCaptureCapturedEvidenceCount = {len(identity_capture_captured_evidence)};",
        f"inline constexpr int kBootstrapAsyncDeviceIdentityCaptureDeferredEvidenceCount = {len(identity_capture_deferred_evidence)};",
        f"inline constexpr int kBootstrapAsyncDeviceIdentityCaptureBackendRowCount = {len(identity_capture_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncDeviceIdentityCaptureOutputRowReadyCount = {async_device_identity_capture['outputRowReadyCount']};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCaptureRequiredEvidenceCount = {len(timing_capture_required_evidence)};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidenceCount = {len(timing_capture_prerequisite_evidence)};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCaptureCapturedEvidenceCount = {len(timing_capture_captured_evidence)};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCaptureBackendRowCount = {len(timing_capture_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReadyCount = {async_timing_evidence_capture['measurementOutputReadyCount']};",
        f"inline constexpr int kBootstrapAsyncTimingEvidenceCaptureOutputRowReadyCount = {async_timing_evidence_capture['outputRowReadyCount']};",
        f"inline constexpr int kBootstrapAsyncTimingSampleExportBackendRowCount = {len(timing_sample_export_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncTimingSampleExportManifestRequiredFieldCount = {len(timing_sample_export_manifest_contract['requiredFields'])};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionValidationGateCount = {len(measurement_ingestion_required_gates)};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionBackendRowCount = {len(measurement_ingestion_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionReadyCount = {async_measurement_ingestion_contract['ingestionReadyCount']};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionRowsAcceptedCount = {async_measurement_ingestion_contract['measurementRowsAcceptedCount']};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionTruthTablePatchReadyCount = {async_measurement_ingestion_contract['truthTablePatchReadyCount']};",
        f"inline constexpr int kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount = {async_measurement_ingestion_artifact_manifest['artifactCount']};",
        f"inline constexpr int kBootstrapAsyncReadinessSummaryBackendRowCount = {len(async_readiness_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncSchedulerActivationPreflightBackendRowCount = {len(async_activation_rows)};",
        f"inline constexpr int kBootstrapAsyncSchedulerCoreStageCount = {len(async_scheduler_core_stage_rows)};",
        f"inline constexpr int kBootstrapAsyncSchedulerCoreBackendRowCount = {len(async_scheduler_core_backend_rows)};",
        f"inline constexpr int kBootstrapAsyncSchedulerCoreCandidateCount = {len(async_scheduler_core_candidates)};",
        f"inline constexpr int kBootstrapAsyncBackendActivationMatrixRowCount = {len(async_backend_activation_rows)};",
        f"inline constexpr int kBootstrapAsyncActivationTransitionChecklistSectionCount = {len(async_activation_transition_sections)};",
        f"inline constexpr int kBootstrapAsyncActivationTransitionChecklistItemCount = {len(async_activation_transition_items)};",
        f"inline constexpr int kBootstrapAsyncActivationDependencyGraphNodeCount = {len(async_activation_dependency_nodes)};",
        f"inline constexpr int kBootstrapAsyncActivationDependencyGraphEdgeCount = {len(async_activation_dependency_edges)};",
        f"inline constexpr bool kBootstrapAsyncSchedulerEnabledByDefault = {'true' if async_defaults['defaultDecision']['asyncEnabledByDefault'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerDefaultMode = {cpp_string(async_defaults['defaultDecision']['mode'])};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerDefaultReason = {cpp_string(async_defaults['defaultDecision']['reason'])};",
        f"inline constexpr bool kBootstrapAsyncSchedulerRequiresDeviceTruthTable = {'true' if async_defaults['evidenceRequired']['deviceTruthTable'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncSchedulerRequiresGpuTiming = {'true' if async_defaults['evidenceRequired']['gpuTiming'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncSchedulerRequiresCpuTiming = {'true' if async_defaults['evidenceRequired']['cpuTiming'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerRegressionWindow = {cpp_string(async_defaults['evidenceRequired']['regressionWindow'])};",
        f"inline constexpr bool kBootstrapAsyncBackendAdapterSharedPlanRequired = {'true' if async_backend_adapters['adapterPolicy']['sharedPlanRequired'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncBackendAdapterFallbackExecutionRequired = {'true' if async_backend_adapters['adapterPolicy']['fallbackExecutionRequired'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncBackendAdapterAsyncExecutionEnabled = {'true' if async_backend_adapters['adapterPolicy']['backendAsyncExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault = {'true' if truth_table_policy['measurementRequiredBeforeAsyncDefault'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceTruthTableAllowUnknownDevices = {'true' if truth_table_policy['allowUnknownDevices'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncDeviceTruthTableUnknownDeviceMode = {cpp_string(truth_table_policy['unknownDeviceMode'])};",
        f"inline constexpr bool kBootstrapAsyncDeviceTruthTableBackendAsyncExecutionEnabled = {'true' if truth_table_policy['backendAsyncExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowed = {'true' if async_device_truth_table['asyncDefaultAllowed'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureDryRunOnly = {'true' if identity_capture_policy['dryRunOnly'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureAllowUnknownDevices = {'true' if identity_capture_policy['allowUnknownDevices'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureUnknownDeviceMode = {cpp_string(identity_capture_policy['unknownDeviceMode'])};",
        f"inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureBackendAsyncExecutionEnabled = {'true' if identity_capture_policy['backendAsyncExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureWritesTruthTableRows = {'true' if identity_capture_policy['writesTruthTableRows'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowed = {'true' if async_device_identity_capture['asyncDefaultAllowed'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureDryRunOnly = {'true' if timing_capture_policy['dryRunOnly'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureAllowUnknownDevices = {'true' if timing_capture_policy['allowUnknownDevices'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureUnknownDeviceMode = {cpp_string(timing_capture_policy['unknownDeviceMode'])};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureBackendAsyncExecutionEnabled = {'true' if timing_capture_policy['backendAsyncExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureMeasurementExecutionEnabled = {'true' if timing_capture_policy['measurementExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureWritesTruthTableRows = {'true' if timing_capture_policy['writesTruthTableRows'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowed = {'true' if async_timing_evidence_capture['asyncDefaultAllowed'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportDryRunOnly = {'true' if timing_sample_export_policy['dryRunOnly'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled = {'true' if timing_sample_export_policy['runtimeWritesEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled = {'true' if timing_sample_export_policy['measurementExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportWritesTruthTableRows = {'true' if timing_sample_export_policy['writesTruthTableRows'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed = {'true' if timing_sample_export_policy['asyncDefaultAllowed'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportAllowUnknownDevices = {'true' if timing_sample_export_policy['allowUnknownDevices'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportUnknownDeviceMode = {cpp_string(timing_sample_export_policy['unknownDeviceMode'])};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportRoot = {cpp_string(timing_sample_export_outputs['root'])};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportSampleFilePattern = {cpp_string(timing_sample_export_outputs['sampleFilePattern'])};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportManifestFile = {cpp_string(timing_sample_export_outputs['manifestFile'])};",
        f"inline constexpr const char* kBootstrapAsyncTimingSampleExportSchema = {cpp_string(timing_sample_export_outputs['schema'])};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesRepoRelative = {'true' if timing_sample_export_manifest_contract['sampleFilesMustBeRepoRelative'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesMatchPattern = {'true' if timing_sample_export_manifest_contract['sampleFilesMustMatchPattern'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesValidateAgainstSchema = {'true' if timing_sample_export_manifest_contract['sampleFilesMustValidateAgainstSchema'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionDryRunOnly = {'true' if measurement_ingestion_policy['dryRunOnly'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled = {'true' if measurement_ingestion_policy['runtimeWritesEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled = {'true' if measurement_ingestion_policy['measurementExecutionEnabled'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionWritesTruthTableRows = {'true' if measurement_ingestion_policy['writesTruthTableRows'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed = {'true' if async_measurement_ingestion_contract['asyncDefaultAllowed'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionAllowUnknownDevices = {'true' if measurement_ingestion_policy['allowUnknownDevices'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionUnknownDeviceMode = {cpp_string(measurement_ingestion_policy['unknownDeviceMode'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionTimingSampleManifest = {cpp_string(measurement_ingestion_inputs['timingSampleManifest'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionTimingSampleSchema = {cpp_string(measurement_ingestion_inputs['timingSampleSchema'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionSourceTruthTable = {cpp_string(measurement_ingestion_inputs['sourceTruthTable'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionTruthTableSchema = {cpp_string(measurement_ingestion_inputs['truthTableSchema'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionStagedMeasurementRoot = {cpp_string(measurement_ingestion_outputs['stagedMeasurementRoot'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionCandidateTruthTablePatch = {cpp_string(measurement_ingestion_outputs['candidateTruthTablePatch'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionReport = {cpp_string(measurement_ingestion_outputs['ingestionReport'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestMode = {cpp_string(async_measurement_ingestion_artifact_manifest['mode'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestAuthority = {cpp_string(async_measurement_ingestion_artifact_manifest['authority'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestKind = {cpp_string(async_measurement_ingestion_artifact_manifest['artifactKind'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTable = {cpp_string(async_measurement_ingestion_artifact_manifest['sourceTruthTable'])};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTableSha256 = {cpp_string(async_measurement_ingestion_artifact_manifest['sourceTruthTableSha256'])};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable = {'true' if async_measurement_ingestion_artifact_manifest['allArtifactsShareSourceTruthTable'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed = {'true' if async_measurement_ingestion_artifact_manifest['truthTableMutationAllowed'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision = {cpp_string(async_measurement_ingestion_artifact_manifest['writeDecision'])};",
        f"inline constexpr const char* kBootstrapAsyncReadinessSummaryStatus = {cpp_string(async_readiness_summary['status'])};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightStatus = {cpp_string(async_scheduler_activation_preflight['status'])};",
        f"inline constexpr bool kBootstrapAsyncSchedulerActivationAllowed = {'true' if async_scheduler_activation_preflight['globalDecision']['asyncSchedulerActivationAllowed'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerActivationDecision = {cpp_string(async_scheduler_activation_preflight['globalDecision']['decision'])};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerActivationReason = {cpp_string(async_scheduler_activation_preflight['globalDecision']['reason'])};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerCoreStatus = {cpp_string(async_scheduler_core_contract['status'])};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerCoreSourceContract = {cpp_string(async_scheduler_core_contract['sourceContract'])};",
        f"inline constexpr bool kBootstrapAsyncSchedulerCoreSharedDefinitionRequired = {'true' if async_scheduler_core_policy['sharedDefinitionRequired'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerCoreRuntimeActivationDefault = {cpp_string(async_scheduler_core_policy['runtimeActivationDefault'])};",
        f"inline constexpr bool kBootstrapAsyncSchedulerCoreFallbackExecutionRequired = {'true' if async_scheduler_core_policy['fallbackExecutionRequired'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync = {'true' if async_scheduler_core_policy['measuredEvidenceRequiredBeforeAsync'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncSchedulerCoreUnknownDeviceMode = {cpp_string(async_scheduler_core_policy['unknownDeviceMode'])};",
        f"inline constexpr bool kBootstrapAsyncSchedulerCoreTruthTableRequired = {'true' if async_scheduler_core_policy['truthTableRequired'] else 'false'};",
        f"inline constexpr bool kBootstrapAsyncSchedulerCoreBackendAsyncExecutionEnabled = {'true' if async_scheduler_core_policy['backendAsyncExecutionEnabled'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncBackendActivationMatrixStatus = {cpp_string(async_backend_activation_matrix['status'])};",
        f"inline constexpr bool kBootstrapAsyncBackendActivationMatrixGlobalActivationAllowed = {'true' if async_backend_activation_matrix['globalActivationAllowed'] else 'false'};",
        f"inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistStatus = {cpp_string(async_activation_transition_checklist['status'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistTransition = {cpp_string(async_activation_transition_checklist['transition'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSourceActivationPreflight = {cpp_string(async_activation_transition_checklist['sourceActivationPreflight'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSourceBackendActivationMatrix = {cpp_string(async_activation_transition_checklist['sourceBackendActivationMatrix'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationDependencyGraphStatus = {cpp_string(async_activation_dependency_graph['status'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationDependencyGraphTransition = {cpp_string(async_activation_dependency_graph['transition'])};",
        f"inline constexpr const char* kBootstrapAsyncActivationDependencyGraphSourceChecklist = {cpp_string(async_activation_dependency_graph['sourceChecklist'])};",
        f"inline constexpr int kSceneShaderInterfaceVersion = {shader_interface['version']};",
        f"inline constexpr int kSceneShaderDescriptorSet = {shader_interface['descriptorSet']};",
        f"inline constexpr int kSceneShaderDescriptorBindingCount = {shader_interface['descriptorBindingCount']};",
        f"inline constexpr int kSceneShaderVertexBindingCount = {shader_interface['vertexBindingCount']};",
        f"inline constexpr int kSceneShaderVertexAttributeCount = {shader_interface['vertexAttributeCount']};",
        f"inline constexpr int kSceneShaderVertexPositionLocation = {shader_locations['position']};",
        f"inline constexpr int kSceneShaderVertexNormalLocation = {shader_locations['normal']};",
        f"inline constexpr int kSceneShaderVertexColorLocation = {shader_locations['color']};",
        f"inline constexpr int kSceneShaderVertexUvLocation = {shader_locations['uv']};",
        f"inline constexpr int kSceneShaderInstanceTransformLocation = {shader_locations['instanceTransform']};",
        f"inline constexpr int kSceneShaderInstanceMaterialLocation = {shader_locations['instanceMaterial']};",
        f"inline constexpr int kTextureDescriptorSetIndex = {texture_descriptors['set']};",
        f"inline constexpr int kTextureDescriptorBindingCount = {len(texture_descriptor_bindings)};",
        *descriptor_binding_constant_lines,
        f"inline constexpr bool kScenePipelineDepthTestEnabled = {'true' if scene_pipeline['depthTest'] else 'false'};",
        f"inline constexpr bool kScenePipelineDepthWriteEnabled = {'true' if scene_pipeline['depthWrite'] else 'false'};",
        *cpp_string_array("kBootstrapQueueIds", queue_ids),
        *cpp_string_array("kBootstrapResourceIds", resource_ids),
        *cpp_string_array("kBootstrapPassIds", pass_ids),
        *cpp_string_array("kBootstrapFrameGraphPassIds", frame_graph_pass_ids),
        *cpp_string_array("kBootstrapFrameGraphRenderGraphPassIds", frame_graph_render_graph_pass_ids),
        *cpp_string_array("kBootstrapPipelineVariantIds", pipeline_variant_ids),
        *cpp_string_array("kBootstrapSchedulePassIds", schedule_pass_ids),
        *cpp_string_array("kBootstrapScheduleQueueIds", schedule_queue_ids),
        *cpp_string_array("kBootstrapScheduleFallbackQueueIds", schedule_fallback_queue_ids),
        *cpp_string_array("kBootstrapScheduleAsyncCandidatePassIds", schedule_async_candidate_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerDefaultPassIds", async_default_pass_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerDefaultQueueIds", async_default_queue_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerDefaultFallbackQueueIds", async_default_fallback_queue_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerDefaultModes", async_default_modes),
        *cpp_string_array("kBootstrapAsyncSchedulerDefaultReasons", async_default_reasons),
        *cpp_string_array("kBootstrapAsyncBackendIds", backend_ids),
        *cpp_string_array("kBootstrapAsyncBackendAdapterIds", backend_adapter_ids),
        *cpp_string_array("kBootstrapAsyncBackendAdapterCapabilities", backend_adapter_capabilities),
        *cpp_string_array("kBootstrapAsyncBackendAdapterRequestedQueueIds", backend_adapter_requested_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendAdapterExecutionQueueIds", backend_adapter_execution_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendAdapterFallbackQueueIds", backend_adapter_fallback_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendAdapterModes", backend_adapter_modes),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixBackendIds", async_backend_activation_backend_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixAdapterIds", async_backend_activation_adapter_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixPassIds", async_backend_activation_pass_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixRequestedQueueIds", async_backend_activation_requested_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixExecutionQueueIds", async_backend_activation_execution_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixFallbackQueueIds", async_backend_activation_fallback_queue_ids),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixAdapterModes", async_backend_activation_adapter_modes),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixDecisions", async_backend_activation_decisions),
        *cpp_bool_array("kBootstrapAsyncBackendActivationMatrixAllowed", async_backend_activation_allowed),
        *cpp_string_array("kBootstrapAsyncBackendActivationMatrixEffectiveModes", async_backend_activation_effective_modes),
        *cpp_bool_array("kBootstrapAsyncBackendActivationMatrixEffectiveAsyncEnabled", async_backend_activation_effective_async_enabled),
        *cpp_bool_array("kBootstrapAsyncBackendActivationMatrixFallbackCompatible", async_backend_activation_fallback_compatible),
        *cpp_int_array("kBootstrapAsyncBackendActivationMatrixDenialReasonCounts", async_backend_activation_denial_reason_counts),
        *cpp_string_array("kBootstrapAsyncDeviceTruthTableRequiredEvidence", truth_table_required_evidence),
        *cpp_string_array("kBootstrapAsyncDeviceTruthTableBackendIds", truth_table_backend_ids),
        *cpp_string_array("kBootstrapAsyncDeviceTruthTableAsyncCapabilities", truth_table_async_capabilities),
        *cpp_string_array("kBootstrapAsyncDeviceTruthTableAdapterIds", truth_table_adapter_ids),
        *cpp_bool_array("kBootstrapAsyncDeviceTruthTableRequired", truth_table_required),
        *cpp_int_array("kBootstrapAsyncDeviceTruthTableMeasuredDeviceCounts", truth_table_measured_device_counts),
        *cpp_string_array("kBootstrapAsyncDeviceTruthTableUnknownDeviceModes", truth_table_unknown_device_modes),
        *cpp_bool_array("kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowedByBackend", truth_table_async_default_allowed),
        *cpp_bool_array("kBootstrapAsyncDeviceTruthTableFallbackCompatible", truth_table_fallback_compatible),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureRequiredEvidence", identity_capture_required_evidence),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureCapturedEvidence", identity_capture_captured_evidence),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureDeferredEvidence", identity_capture_deferred_evidence),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureBackendIds", identity_capture_backend_ids),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureModes", identity_capture_modes),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureDeviceIdentitySources", identity_capture_device_identity_sources),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureDriverVersionSources", identity_capture_driver_version_sources),
        *cpp_string_array("kBootstrapAsyncDeviceIdentityCaptureQueueTopologySources", identity_capture_queue_topology_sources),
        *cpp_bool_array("kBootstrapAsyncDeviceIdentityCaptureOutputRowReady", identity_capture_output_row_ready),
        *cpp_bool_array("kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend", identity_capture_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureRequiredEvidence", timing_capture_required_evidence),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidence", timing_capture_prerequisite_evidence),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureCapturedEvidence", timing_capture_captured_evidence),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureBackendIds", timing_capture_backend_ids),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureModes", timing_capture_modes),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureGpuTimingSources", timing_capture_gpu_timing_sources),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureCpuTimingSources", timing_capture_cpu_timing_sources),
        *cpp_string_array("kBootstrapAsyncTimingEvidenceCaptureRegressionWindowSources", timing_capture_regression_window_sources),
        *cpp_bool_array("kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReady", timing_capture_measurement_output_ready),
        *cpp_bool_array("kBootstrapAsyncTimingEvidenceCaptureOutputRowReady", timing_capture_output_row_ready),
        *cpp_bool_array("kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend", timing_capture_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncTimingSampleExportBackendIds", timing_sample_export_backend_ids),
        *cpp_string_array("kBootstrapAsyncTimingSampleExportManifestRequiredFields", timing_sample_export_manifest_contract["requiredFields"]),
        *cpp_bool_array("kBootstrapAsyncTimingSampleExportRuntimeReady", timing_sample_export_runtime_ready),
        *cpp_bool_array("kBootstrapAsyncTimingSampleExportSampleOutputReady", timing_sample_export_sample_output_ready),
        *cpp_bool_array("kBootstrapAsyncTimingSampleExportManifestOutputReady", timing_sample_export_manifest_output_ready),
        *cpp_bool_array("kBootstrapAsyncTimingSampleExportAsyncDefaultAllowedByBackend", timing_sample_export_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionRequiredValidationGates", measurement_ingestion_required_gates),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionBackendIds", measurement_ingestion_backend_ids),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionManifestSampleFilePresent",
                        measurement_ingestion_manifest_sample_file_present),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionTimingSamplePresent", measurement_ingestion_timing_sample_present),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionTruthTableRequired", measurement_ingestion_truth_table_required),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionReady", measurement_ingestion_ready),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionRowsAccepted", measurement_ingestion_rows_accepted),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionTruthTablePatchReady",
                        measurement_ingestion_truth_table_patch_ready),
        *cpp_bool_array("kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowedByBackend",
                        measurement_ingestion_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestKinds",
                          measurement_ingestion_artifact_kinds),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestPaths",
                          measurement_ingestion_artifact_paths),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestSha256s",
                          measurement_ingestion_artifact_sha256s),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestSchemas",
                          measurement_ingestion_artifact_schemas),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTables",
                          measurement_ingestion_artifact_source_truth_tables),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s",
                          measurement_ingestion_artifact_source_truth_table_sha256s),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestAuthorities",
                          measurement_ingestion_artifact_authorities),
        *cpp_string_array("kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecisions",
                          measurement_ingestion_artifact_write_decisions),
        *cpp_string_array("kBootstrapAsyncReadinessSummaryBackendIds", async_readiness_backend_ids),
        *cpp_string_array("kBootstrapAsyncReadinessSummarySchedulerModes", async_readiness_scheduler_modes),
        *cpp_string_array("kBootstrapAsyncReadinessSummaryExecutionQueueIds", async_readiness_execution_queues),
        *cpp_int_array("kBootstrapAsyncReadinessSummaryTruthTableMeasuredDeviceCounts",
                       async_readiness_truth_table_measured_counts),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryIdentityOutputRowReady", async_readiness_identity_output_ready),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryTimingMeasurementOutputReady",
                        async_readiness_timing_measurement_output_ready),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryTimingOutputRowReady", async_readiness_timing_output_ready),
        *cpp_bool_array("kBootstrapAsyncReadinessSummarySampleOutputReady", async_readiness_sample_output_ready),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryManifestOutputReady", async_readiness_manifest_output_ready),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestPresent",
                        async_readiness_ingestion_artifact_manifest_present),
        *cpp_int_array("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestArtifactCounts",
                       async_readiness_ingestion_artifact_manifest_artifact_counts),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable",
                        async_readiness_ingestion_artifact_manifest_shares_source_truth_table),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed",
                        async_readiness_ingestion_artifact_manifest_truth_table_mutation_allowed),
        *cpp_string_array("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestWriteDecisions",
                          async_readiness_ingestion_artifact_manifest_write_decisions),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryWriteGuardAllowed", async_readiness_write_guard_allowed),
        *cpp_bool_array("kBootstrapAsyncReadinessSummaryAsyncDefaultAllowed", async_readiness_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncSchedulerActivationPreflightBackendIds", async_activation_backend_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerActivationPreflightReadinessStatuses", async_activation_readiness_statuses),
        *cpp_string_array("kBootstrapAsyncSchedulerActivationPreflightSchedulerModes", async_activation_scheduler_modes),
        *cpp_string_array("kBootstrapAsyncSchedulerActivationPreflightExecutionQueueIds", async_activation_execution_queues),
        *cpp_bool_array("kBootstrapAsyncSchedulerActivationPreflightReadinessBlocked", async_activation_readiness_blocked),
        *cpp_bool_array("kBootstrapAsyncSchedulerActivationPreflightManifestProvenanceReady",
                        async_activation_manifest_provenance_ready),
        *cpp_bool_array("kBootstrapAsyncSchedulerActivationPreflightWriteGuardAllowed", async_activation_write_guard_allowed),
        *cpp_bool_array("kBootstrapAsyncSchedulerActivationPreflightAsyncDefaultAllowed", async_activation_async_default_allowed),
        *cpp_bool_array("kBootstrapAsyncSchedulerActivationAllowedByBackend", async_activation_allowed),
        *cpp_string_array("kBootstrapAsyncSchedulerActivationDecisions", async_activation_decisions),
        *cpp_int_array("kBootstrapAsyncSchedulerActivationDenialReasonCounts", async_activation_denial_reason_counts),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreRequiredBackends", async_scheduler_core_contract["requiredBackends"]),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreStageIds", async_scheduler_core_stage_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreStageOwners", async_scheduler_core_stage_owners),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreStageRequiredArtifacts", async_scheduler_core_stage_required_artifacts),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreStageActivationBlockers", async_scheduler_core_stage_activation_blockers),
        *cpp_bool_array("kBootstrapAsyncSchedulerCoreStageArtifactPresent", async_scheduler_core_stage_artifact_present),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendIds", async_scheduler_core_backend_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendQueueModels", async_scheduler_core_backend_queue_models),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendRequiredFallbackQueues",
                          async_scheduler_core_backend_required_fallback_queues),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendAdapterExecutionQueues",
                          async_scheduler_core_backend_adapter_execution_queues),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendPreflightExecutionQueues",
                          async_scheduler_core_backend_preflight_execution_queues),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendAsyncExecutionQueues",
                          async_scheduler_core_backend_async_execution_queues),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendReadinessStatuses",
                          async_scheduler_core_backend_readiness_statuses),
        *cpp_bool_array("kBootstrapAsyncSchedulerCoreBackendRuntimeActivationAllowed",
                        async_scheduler_core_backend_runtime_activation_allowed),
        *cpp_bool_array("kBootstrapAsyncSchedulerCoreBackendAsyncDefaultAllowed",
                        async_scheduler_core_backend_async_default_allowed),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreBackendDecisions", async_scheduler_core_backend_decisions),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreCandidatePassIds", async_scheduler_core_candidate_pass_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreCandidateRequestedQueueIds",
                          async_scheduler_core_candidate_requested_queue_ids),
        *cpp_string_array("kBootstrapAsyncSchedulerCoreCandidateFallbackQueueIds",
                          async_scheduler_core_candidate_fallback_queue_ids),
        *cpp_int_array("kBootstrapAsyncSchedulerCoreCandidateAcceptanceGateCounts",
                       async_scheduler_core_candidate_acceptance_gate_counts),
        *cpp_bool_array("kBootstrapAsyncSchedulerCoreCandidateRequiredGatesCovered",
                        async_scheduler_core_candidate_required_gates_covered),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistRequiredBackends",
                          async_activation_transition_checklist["requiredBackends"]),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistSectionIds", async_activation_transition_section_ids),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistItemIds", async_activation_transition_item_ids),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistItemSectionIds",
                          async_activation_transition_item_section_ids),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistSurfaces", async_activation_transition_surfaces),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistFields", async_activation_transition_fields),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistOwnerSurfaces",
                          async_activation_transition_owner_surfaces),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistCurrentStates",
                          async_activation_transition_current_states),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistCurrentValues",
                          async_activation_transition_current_values),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistTargetValues",
                          async_activation_transition_target_values),
        *cpp_string_array("kBootstrapAsyncActivationTransitionChecklistVerifications",
                          async_activation_transition_verifications),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphRequiredBackends",
                          async_activation_dependency_graph["requiredBackends"]),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeIds", async_activation_dependency_node_ids),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeKinds", async_activation_dependency_node_kinds),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeSurfaces", async_activation_dependency_node_surfaces),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeOwnerSurfaces",
                          async_activation_dependency_node_owner_surfaces),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeCurrentStates",
                          async_activation_dependency_node_current_states),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphNodeTargetStates",
                          async_activation_dependency_node_target_states),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphEdgeFromIds", async_activation_dependency_edge_from_ids),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphEdgeToIds", async_activation_dependency_edge_to_ids),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphEdgeRelations", async_activation_dependency_edge_relations),
        *cpp_bool_array("kBootstrapAsyncActivationDependencyGraphEdgeRequiredForOptIn",
                        async_activation_dependency_edge_required_for_opt_in),
        *cpp_string_array("kBootstrapAsyncActivationDependencyGraphEdgeVerifications",
                          async_activation_dependency_edge_verifications),
        "",
        *cpp_handle_enum("BackendHandle", backend_ids),
        *cpp_handle_enum("QueueHandle", queue_ids),
        *cpp_handle_enum("ResourceHandle", resource_ids),
        *cpp_handle_enum("PassHandle", pass_ids),
        *cpp_handle_enum("FrameGraphPassHandle", frame_graph_pass_ids),
        *cpp_handle_enum("PipelineVariantHandle", pipeline_variant_ids),
        *cpp_handle_enum("TextureDescriptorTypeHandle", ["sampled-image", "sampler", "uniform-buffer"]),
        "",
        "inline constexpr unsigned int kShaderStageVertexBit = 1u << 0u;",
        "inline constexpr unsigned int kShaderStageFragmentBit = 1u << 1u;",
        "",
        *descriptor_metadata_constant_lines,
        "",
        "struct FrameGraphMapping {",
        "    FrameGraphPassHandle frameGraphPass;",
        "    PassHandle renderGraphPass;",
        "};",
        "",
        "struct ScheduleEntry {",
        "    PassHandle pass;",
        "    QueueHandle queue;",
        "    QueueHandle fallbackQueue;",
        "    bool hasFallbackQueue;",
        "    bool asyncCandidate;",
        "};",
        "",
        "struct AsyncSchedulerDefaultEntry {",
        "    PassHandle pass;",
        "    QueueHandle queue;",
        "    QueueHandle fallbackQueue;",
        "    bool asyncEnabledByDefault;",
        "};",
        "",
        "struct AsyncBackendAdapterPlanEntry {",
        "    BackendHandle backend;",
        "    PassHandle pass;",
        "    QueueHandle requestedQueue;",
        "    QueueHandle executionQueue;",
        "    QueueHandle fallbackQueue;",
        "    bool asyncEnabled;",
        "    bool sharedPlanCompatible;",
        "    bool fallbackCompatible;",
        "};",
        "",
        "struct AsyncBackendActivationMatrixRow {",
        "    BackendHandle backend;",
        "    const char* adapter;",
        "    PassHandle pass;",
        "    QueueHandle requestedQueue;",
        "    QueueHandle executionQueue;",
        "    QueueHandle fallbackQueue;",
        "    const char* adapterMode;",
        "    const char* activationDecision;",
        "    bool activationAllowed;",
        "    const char* effectiveSchedulerMode;",
        "    bool effectiveAsyncEnabled;",
        "    bool fallbackCompatible;",
        "    int denialReasonCount;",
        "};",
        "",
        "struct AsyncDeviceTruthTableBackendRow {",
        "    BackendHandle backend;",
        "    const char* asyncCapability;",
        "    const char* adapter;",
        "    bool truthTableRequired;",
        "    int measuredDeviceCount;",
        "    const char* unknownDeviceMode;",
        "    bool asyncDefaultAllowed;",
        "    bool fallbackCompatible;",
        "};",
        "",
        "struct AsyncDeviceIdentityCaptureBackendRow {",
        "    BackendHandle backend;",
        "    const char* captureMode;",
        "    const char* deviceIdentitySource;",
        "    const char* driverVersionSource;",
        "    const char* queueFamilyTopologySource;",
        "    bool outputRowReady;",
        "    bool asyncDefaultAllowed;",
        "};",
        "",
        "struct AsyncTimingEvidenceCaptureBackendRow {",
        "    BackendHandle backend;",
        "    const char* captureMode;",
        "    const char* gpuTimingSource;",
        "    const char* cpuTimingSource;",
        "    const char* regressionWindowSource;",
        "    bool measurementOutputReady;",
        "    bool outputRowReady;",
        "    bool asyncDefaultAllowed;",
        "};",
        "",
        "struct AsyncTimingSampleExportBackendRow {",
        "    BackendHandle backend;",
        "    bool runtimeExportReady;",
        "    bool sampleOutputReady;",
        "    bool manifestOutputReady;",
        "    bool asyncDefaultAllowed;",
        "};",
        "",
        "struct AsyncTimingSampleExportWriteRequest {",
        "    BackendHandle backend;",
        "    bool manifestValidated;",
        "    bool samplePathMatchesManifest;",
        "    bool samplePayloadValidated;",
        "    bool explicitWriteApproval;",
        "};",
        "",
        "struct AsyncMeasurementIngestionBackendRow {",
        "    BackendHandle backend;",
        "    bool manifestSampleFilePresent;",
        "    bool timingSamplePresent;",
        "    bool truthTableRequired;",
        "    bool ingestionReady;",
        "    bool measurementRowsAccepted;",
        "    bool truthTablePatchReady;",
        "    bool asyncDefaultAllowed;",
        "};",
        "",
        "struct AsyncMeasurementIngestionWriteRequest {",
        "    BackendHandle backend;",
        "    bool manifestValidated;",
        "    bool samplesValidated;",
        "    bool truthTablePatchValidated;",
        "    bool explicitWriteApproval;",
        "};",
        "",
        "struct AsyncMeasurementIngestionArtifactManifestRow {",
        "    const char* kind;",
        "    const char* path;",
        "    const char* sha256;",
        "    const char* schema;",
        "    const char* sourceTruthTable;",
        "    const char* sourceTruthTableSha256;",
        "    const char* authority;",
        "    const char* writeDecision;",
        "};",
        "",
        "struct AsyncReadinessSummaryBackendRow {",
        "    BackendHandle backend;",
        "    const char* schedulerMode;",
        "    QueueHandle executionQueue;",
        "    int truthTableMeasuredDeviceCount;",
        "    bool identityOutputRowReady;",
        "    bool timingMeasurementOutputReady;",
        "    bool timingOutputRowReady;",
        "    bool sampleOutputReady;",
        "    bool manifestOutputReady;",
        "    bool ingestionArtifactManifestPresent;",
        "    int ingestionArtifactManifestArtifactCount;",
        "    bool ingestionArtifactManifestSharesSourceTruthTable;",
        "    bool ingestionArtifactManifestTruthTableMutationAllowed;",
        "    const char* ingestionArtifactManifestWriteDecision;",
        "    bool writeGuardAllowed;",
        "    bool asyncDefaultAllowed;",
        "};",
        "",
        "struct AsyncSchedulerActivationPreflightBackendRow {",
        "    BackendHandle backend;",
        "    const char* readinessStatus;",
        "    const char* schedulerMode;",
        "    QueueHandle executionQueue;",
        "    bool readinessBlocked;",
        "    bool manifestProvenanceReady;",
        "    bool writeGuardAllowed;",
        "    bool asyncDefaultAllowed;",
        "    bool asyncSchedulerActivationAllowed;",
        "    const char* decision;",
        "    int denialReasonCount;",
        "};",
        "",
        "struct AsyncSchedulerCoreBackendRow {",
        "    BackendHandle backend;",
        "    const char* queueModel;",
        "    QueueHandle requiredFallbackQueue;",
        "    QueueHandle adapterExecutionQueue;",
        "    QueueHandle preflightExecutionQueue;",
        "    QueueHandle asyncExecutionQueue;",
        "    const char* readinessStatus;",
        "    bool runtimeActivationAllowed;",
        "    bool asyncDefaultAllowed;",
        "    const char* decision;",
        "};",
        "",
        *frame_graph_mapping_lines,
        "",
        *schedule_entry_lines,
        "",
        *async_default_entry_lines,
        "",
        *async_backend_adapter_entry_lines,
        "",
        *async_backend_activation_matrix_row_lines,
        "",
        *async_device_truth_table_backend_row_lines,
        "",
        *async_device_identity_capture_backend_row_lines,
        "",
        *async_timing_evidence_capture_backend_row_lines,
        "",
        *async_timing_sample_export_backend_row_lines,
        "",
        *async_measurement_ingestion_backend_row_lines,
        "",
        *async_measurement_ingestion_artifact_row_lines,
        "",
        *async_readiness_summary_backend_row_lines,
        "",
        *async_scheduler_activation_preflight_backend_row_lines,
        "",
        "inline constexpr AsyncSchedulerCoreBackendRow kBootstrapAsyncSchedulerCoreBackendRows[] = {",
        *[
            f"    {{{cpp_handle_value('BackendHandle', entry['backend'])}, {cpp_string(entry['queueModel'])}, "
            f"{cpp_handle_value('QueueHandle', entry['requiredFallbackQueue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['adapterExecutionQueue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['preflightExecutionQueue'])}, "
            f"{cpp_handle_value('QueueHandle', entry['asyncExecutionQueue'])}, "
            f"{cpp_string(entry['readinessStatus'])}, {'true' if entry['runtimeActivationAllowed'] else 'false'}, "
            f"{'true' if entry['asyncDefaultAllowed'] else 'false'}, {cpp_string(entry['decision'])}}},"
            for entry in async_scheduler_core_backend_rows
        ],
        "};",
        "",
        "inline constexpr int backendIndex(BackendHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "inline constexpr int queueIndex(QueueHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "inline constexpr int resourceIndex(ResourceHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "inline constexpr int passIndex(PassHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "inline constexpr int frameGraphPassIndex(FrameGraphPassHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "inline constexpr int pipelineVariantIndex(PipelineVariantHandle handle) {",
        "    return static_cast<int>(handle);",
        "}",
        "",
        "inline constexpr std::string_view queueId(QueueHandle handle) {",
        "    const int index = queueIndex(handle);",
        "    if (index < 0 || index >= kBootstrapQueueCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapQueueIds[index];",
        "}",
        "inline constexpr std::string_view backendId(BackendHandle handle) {",
        "    const int index = backendIndex(handle);",
        "    if (index < 0 || index >= kBootstrapAsyncBackendAdapterCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapAsyncBackendIds[index];",
        "}",
        "inline constexpr std::string_view resourceId(ResourceHandle handle) {",
        "    const int index = resourceIndex(handle);",
        "    if (index < 0 || index >= kBootstrapResourceCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapResourceIds[index];",
        "}",
        "inline constexpr std::string_view passId(PassHandle handle) {",
        "    const int index = passIndex(handle);",
        "    if (index < 0 || index >= kBootstrapPassCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapPassIds[index];",
        "}",
        "inline constexpr std::string_view frameGraphPassId(FrameGraphPassHandle handle) {",
        "    const int index = frameGraphPassIndex(handle);",
        "    if (index < 0 || index >= kBootstrapFrameGraphMappingCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapFrameGraphPassIds[index];",
        "}",
        "inline constexpr std::string_view pipelineVariantId(PipelineVariantHandle handle) {",
        "    const int index = pipelineVariantIndex(handle);",
        "    if (index < 0 || index >= kBootstrapPipelineVariantCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapPipelineVariantIds[index];",
        "}",
        "inline constexpr FrameGraphMapping frameGraphMappingAt(int index) {",
        "    if (index < 0 || index >= kBootstrapFrameGraphMappingCount) {",
        "        return {FrameGraphPassHandle::Count, PassHandle::Count};",
        "    }",
        "    return kBootstrapFrameGraphMappings[index];",
        "}",
        "inline constexpr FrameGraphMapping frameGraphMappingForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {",
        "    for (int index = 0; index < kBootstrapFrameGraphMappingCount; ++index) {",
        "        if (kBootstrapFrameGraphMappings[index].frameGraphPass == frameGraphPass) {",
        "            return kBootstrapFrameGraphMappings[index];",
        "        }",
        "    }",
        "    return {FrameGraphPassHandle::Count, PassHandle::Count};",
        "}",
        "inline constexpr PassHandle renderGraphPassHandleForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {",
        "    return frameGraphMappingForFrameGraphPass(frameGraphPass).renderGraphPass;",
        "}",
        "inline constexpr std::string_view renderGraphPassIdForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {",
        "    return passId(renderGraphPassHandleForFrameGraphPass(frameGraphPass));",
        "}",
        "inline constexpr ScheduleEntry scheduleEntryAt(int index) {",
        "    if (index < 0 || index >= kBootstrapScheduleEntryCount) {",
        "        return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false};",
        "    }",
        "    return kBootstrapScheduleEntries[index];",
        "}",
        "inline constexpr ScheduleEntry scheduleEntryForPass(PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapScheduleEntryCount; ++index) {",
        "        if (kBootstrapScheduleEntries[index].pass == pass) {",
        "            return kBootstrapScheduleEntries[index];",
        "        }",
        "    }",
        "    return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false};",
        "}",
        "inline constexpr std::string_view queueIdForScheduledPass(PassHandle pass) {",
        "    return queueId(scheduleEntryForPass(pass).queue);",
        "}",
        "inline constexpr std::string_view fallbackQueueIdForScheduledPass(PassHandle pass) {",
        "    const ScheduleEntry entry = scheduleEntryForPass(pass);",
        "    return entry.hasFallbackQueue ? queueId(entry.fallbackQueue) : std::string_view{};",
        "}",
        "inline constexpr bool isAsyncCandidate(PassHandle pass) {",
        "    return scheduleEntryForPass(pass).asyncCandidate;",
        "}",
        "inline constexpr AsyncSchedulerDefaultEntry asyncSchedulerDefaultEntryAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncSchedulerDefaultEntryCount) {",
        "        return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false};",
        "    }",
        "    return kBootstrapAsyncSchedulerDefaultEntries[index];",
        "}",
        "inline constexpr AsyncSchedulerDefaultEntry asyncSchedulerDefaultEntryForPass(PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {",
        "        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {",
        "            return kBootstrapAsyncSchedulerDefaultEntries[index];",
        "        }",
        "    }",
        "    return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false};",
        "}",
        "inline constexpr bool asyncEnabledByDefault(PassHandle pass) {",
        "    return asyncSchedulerDefaultEntryForPass(pass).asyncEnabledByDefault;",
        "}",
        "inline constexpr std::string_view asyncDefaultFallbackQueueIdForPass(PassHandle pass) {",
        "    return queueId(asyncSchedulerDefaultEntryForPass(pass).fallbackQueue);",
        "}",
        "inline constexpr std::string_view asyncDefaultModeForPass(PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {",
        "        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {",
        "            return kBootstrapAsyncSchedulerDefaultModes[index];",
        "        }",
        "    }",
        "    return {};",
        "}",
        "inline constexpr std::string_view asyncDefaultReasonForPass(PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {",
        "        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {",
        "            return kBootstrapAsyncSchedulerDefaultReasons[index];",
        "        }",
        "    }",
        "    return {};",
        "}",
        "inline constexpr AsyncBackendAdapterPlanEntry asyncBackendAdapterPlanEntryAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncBackendAdapterPlanEntryCount) {",
        "        return {BackendHandle::Count, PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false, false};",
        "    }",
        "    return kBootstrapAsyncBackendAdapterPlanEntries[index];",
        "}",
        "inline constexpr AsyncBackendAdapterPlanEntry asyncBackendAdapterPlanEntryForBackendAndPass(BackendHandle backend, PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapAsyncBackendAdapterPlanEntryCount; ++index) {",
        "        const AsyncBackendAdapterPlanEntry entry = kBootstrapAsyncBackendAdapterPlanEntries[index];",
        "        if (entry.backend == backend && entry.pass == pass) {",
        "            return entry;",
        "        }",
        "    }",
        "    return {BackendHandle::Count, PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false, false};",
        "}",
        "inline constexpr std::string_view asyncBackendAdapterExecutionQueueIdForBackendAndPass(BackendHandle backend, PassHandle pass) {",
        "    return queueId(asyncBackendAdapterPlanEntryForBackendAndPass(backend, pass).executionQueue);",
        "}",
        "inline constexpr bool asyncBackendAdapterEnabledForBackendAndPass(BackendHandle backend, PassHandle pass) {",
        "    return asyncBackendAdapterPlanEntryForBackendAndPass(backend, pass).asyncEnabled;",
        "}",
        "inline constexpr AsyncBackendActivationMatrixRow asyncBackendActivationMatrixRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncBackendActivationMatrixRowCount) {",
        '        return {BackendHandle::Count, "", PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", "", false, "", false, false, 0};',
        "    }",
        "    return kBootstrapAsyncBackendActivationMatrixRows[index];",
        "}",
        "inline constexpr AsyncBackendActivationMatrixRow asyncBackendActivationMatrixRowForBackendAndPass(BackendHandle backend,",
        "                                                                                                   PassHandle pass) {",
        "    for (int index = 0; index < kBootstrapAsyncBackendActivationMatrixRowCount; ++index) {",
        "        const AsyncBackendActivationMatrixRow row = kBootstrapAsyncBackendActivationMatrixRows[index];",
        "        if (row.backend == backend && row.pass == pass) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", "", false, "", false, false, 0};',
        "}",
        "inline constexpr bool asyncBackendActivationEffectiveAsyncEnabledForBackendAndPass(BackendHandle backend,",
        "                                                                                   PassHandle pass) {",
        "    return asyncBackendActivationMatrixRowForBackendAndPass(backend, pass).effectiveAsyncEnabled;",
        "}",
        "inline constexpr AsyncDeviceTruthTableBackendRow asyncDeviceTruthTableBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncDeviceTruthTableBackendRowCount) {",
        '        return {BackendHandle::Count, "", "", false, 0, "", false, false};',
        "    }",
        "    return kBootstrapAsyncDeviceTruthTableBackendRows[index];",
        "}",
        "inline constexpr AsyncDeviceTruthTableBackendRow asyncDeviceTruthTableBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncDeviceTruthTableBackendRowCount; ++index) {",
        "        const AsyncDeviceTruthTableBackendRow row = kBootstrapAsyncDeviceTruthTableBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", "", false, 0, "", false, false};',
        "}",
        "inline constexpr std::string_view asyncDeviceTruthTableUnknownDeviceModeForBackend(BackendHandle backend) {",
        "    return asyncDeviceTruthTableBackendRowForBackend(backend).unknownDeviceMode;",
        "}",
        "inline constexpr bool asyncDeviceTruthTableAsyncDefaultAllowedForBackend(BackendHandle backend) {",
        "    return asyncDeviceTruthTableBackendRowForBackend(backend).asyncDefaultAllowed;",
        "}",
        "inline constexpr AsyncDeviceIdentityCaptureBackendRow asyncDeviceIdentityCaptureBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncDeviceIdentityCaptureBackendRowCount) {",
        '        return {BackendHandle::Count, "", "", "", "", false, false};',
        "    }",
        "    return kBootstrapAsyncDeviceIdentityCaptureBackendRows[index];",
        "}",
        "inline constexpr AsyncDeviceIdentityCaptureBackendRow asyncDeviceIdentityCaptureBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncDeviceIdentityCaptureBackendRowCount; ++index) {",
        "        const AsyncDeviceIdentityCaptureBackendRow row = kBootstrapAsyncDeviceIdentityCaptureBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", "", "", "", false, false};',
        "}",
        "inline constexpr std::string_view asyncDeviceIdentityCaptureModeForBackend(BackendHandle backend) {",
        "    return asyncDeviceIdentityCaptureBackendRowForBackend(backend).captureMode;",
        "}",
        "inline constexpr bool asyncDeviceIdentityCaptureOutputRowReadyForBackend(BackendHandle backend) {",
        "    return asyncDeviceIdentityCaptureBackendRowForBackend(backend).outputRowReady;",
        "}",
        "inline constexpr AsyncTimingEvidenceCaptureBackendRow asyncTimingEvidenceCaptureBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncTimingEvidenceCaptureBackendRowCount) {",
        '        return {BackendHandle::Count, "", "", "", "", false, false, false};',
        "    }",
        "    return kBootstrapAsyncTimingEvidenceCaptureBackendRows[index];",
        "}",
        "inline constexpr AsyncTimingEvidenceCaptureBackendRow asyncTimingEvidenceCaptureBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncTimingEvidenceCaptureBackendRowCount; ++index) {",
        "        const AsyncTimingEvidenceCaptureBackendRow row = kBootstrapAsyncTimingEvidenceCaptureBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", "", "", "", false, false, false};',
        "}",
        "inline constexpr std::string_view asyncTimingEvidenceCaptureModeForBackend(BackendHandle backend) {",
        "    return asyncTimingEvidenceCaptureBackendRowForBackend(backend).captureMode;",
        "}",
        "inline constexpr bool asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend(BackendHandle backend) {",
        "    return asyncTimingEvidenceCaptureBackendRowForBackend(backend).measurementOutputReady;",
        "}",
        "inline constexpr AsyncTimingSampleExportBackendRow asyncTimingSampleExportBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncTimingSampleExportBackendRowCount) {",
        "        return {BackendHandle::Count, false, false, false, false};",
        "    }",
        "    return kBootstrapAsyncTimingSampleExportBackendRows[index];",
        "}",
        "inline constexpr AsyncTimingSampleExportBackendRow asyncTimingSampleExportBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncTimingSampleExportBackendRowCount; ++index) {",
        "        const AsyncTimingSampleExportBackendRow row = kBootstrapAsyncTimingSampleExportBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        "    return {BackendHandle::Count, false, false, false, false};",
        "}",
        "inline constexpr bool asyncTimingSampleExportRuntimeReadyForBackend(BackendHandle backend) {",
        "    return asyncTimingSampleExportBackendRowForBackend(backend).runtimeExportReady;",
        "}",
        "inline constexpr bool asyncTimingSampleExportWriteAllowed(AsyncTimingSampleExportWriteRequest request) {",
        "    const AsyncTimingSampleExportBackendRow row = asyncTimingSampleExportBackendRowForBackend(request.backend);",
        "    return kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled && !kBootstrapAsyncTimingSampleExportDryRunOnly &&",
        "           !kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled && !kBootstrapAsyncTimingSampleExportWritesTruthTableRows &&",
        "           !kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed && kBootstrapAsyncTimingSampleExportManifestFilesRepoRelative &&",
        "           kBootstrapAsyncTimingSampleExportManifestFilesMatchPattern &&",
        "           kBootstrapAsyncTimingSampleExportManifestFilesValidateAgainstSchema && row.runtimeExportReady && row.sampleOutputReady &&",
        "           row.manifestOutputReady && !row.asyncDefaultAllowed && request.manifestValidated && request.samplePathMatchesManifest &&",
        "           request.samplePayloadValidated && request.explicitWriteApproval;",
        "}",
        "inline constexpr AsyncMeasurementIngestionBackendRow asyncMeasurementIngestionBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncMeasurementIngestionBackendRowCount) {",
        "        return {BackendHandle::Count, false, false, false, false, false, false, false};",
        "    }",
        "    return kBootstrapAsyncMeasurementIngestionBackendRows[index];",
        "}",
        "inline constexpr AsyncMeasurementIngestionBackendRow asyncMeasurementIngestionBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncMeasurementIngestionBackendRowCount; ++index) {",
        "        const AsyncMeasurementIngestionBackendRow row = kBootstrapAsyncMeasurementIngestionBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        "    return {BackendHandle::Count, false, false, false, false, false, false, false};",
        "}",
        "inline constexpr bool asyncMeasurementIngestionReadyForBackend(BackendHandle backend) {",
        "    return asyncMeasurementIngestionBackendRowForBackend(backend).ingestionReady;",
        "}",
        "inline constexpr bool asyncMeasurementIngestionWriteAllowed(AsyncMeasurementIngestionWriteRequest request) {",
        "    const AsyncMeasurementIngestionBackendRow row = asyncMeasurementIngestionBackendRowForBackend(request.backend);",
        "    return kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled && !kBootstrapAsyncMeasurementIngestionDryRunOnly &&",
        "           !kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled &&",
        "           kBootstrapAsyncMeasurementIngestionWritesTruthTableRows && !kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed &&",
        "           row.manifestSampleFilePresent && row.timingSamplePresent && row.truthTableRequired && row.ingestionReady &&",
        "           row.measurementRowsAccepted && row.truthTablePatchReady && !row.asyncDefaultAllowed && request.manifestValidated &&",
        "           request.samplesValidated && request.truthTablePatchValidated && request.explicitWriteApproval;",
        "}",
        "inline constexpr AsyncMeasurementIngestionArtifactManifestRow asyncMeasurementIngestionArtifactManifestRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount) {",
        '        return {"", "", "", "", "", "", "", ""};',
        "    }",
        "    return kBootstrapAsyncMeasurementIngestionArtifactManifestRows[index];",
        "}",
        "inline constexpr bool asyncMeasurementIngestionArtifactManifestWriteAllowed() {",
        '    return std::string_view{kBootstrapAsyncMeasurementIngestionArtifactManifestMode} != "dry-run" &&',
        "           kBootstrapAsyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed &&",
        '           std::string_view{kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision} != "denied";',
        "}",
        "inline constexpr AsyncReadinessSummaryBackendRow asyncReadinessSummaryBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncReadinessSummaryBackendRowCount) {",
        '        return {BackendHandle::Count, "", QueueHandle::Count, 0, false, false, false, false, false, false, 0, false, false, "", false, false};',
        "    }",
        "    return kBootstrapAsyncReadinessSummaryBackendRows[index];",
        "}",
        "inline constexpr AsyncReadinessSummaryBackendRow asyncReadinessSummaryBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncReadinessSummaryBackendRowCount; ++index) {",
        "        const AsyncReadinessSummaryBackendRow row = kBootstrapAsyncReadinessSummaryBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", QueueHandle::Count, 0, false, false, false, false, false, false, 0, false, false, "", false, false};',
        "}",
        "inline constexpr bool asyncReadinessSummaryBlockedForAsyncEnablement() {",
        '    return std::string_view{kBootstrapAsyncReadinessSummaryStatus} == "blocked_for_async_enablement";',
        "}",
        "inline constexpr AsyncSchedulerActivationPreflightBackendRow asyncSchedulerActivationPreflightBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncSchedulerActivationPreflightBackendRowCount) {",
        '        return {BackendHandle::Count, "", "", QueueHandle::Count, false, false, false, false, false, "", 0};',
        "    }",
        "    return kBootstrapAsyncSchedulerActivationPreflightBackendRows[index];",
        "}",
        "inline constexpr AsyncSchedulerActivationPreflightBackendRow asyncSchedulerActivationPreflightBackendRowForBackend(",
        "    BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncSchedulerActivationPreflightBackendRowCount; ++index) {",
        "        const AsyncSchedulerActivationPreflightBackendRow row = kBootstrapAsyncSchedulerActivationPreflightBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", "", QueueHandle::Count, false, false, false, false, false, "", 0};',
        "}",
        "inline constexpr bool asyncSchedulerActivationAllowedForBackend(BackendHandle backend) {",
        "    return asyncSchedulerActivationPreflightBackendRowForBackend(backend).asyncSchedulerActivationAllowed;",
        "}",
        "inline constexpr AsyncSchedulerCoreBackendRow asyncSchedulerCoreBackendRowAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncSchedulerCoreBackendRowCount) {",
        '        return {BackendHandle::Count, "", QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", false, false, ""};',
        "    }",
        "    return kBootstrapAsyncSchedulerCoreBackendRows[index];",
        "}",
        "inline constexpr AsyncSchedulerCoreBackendRow asyncSchedulerCoreBackendRowForBackend(BackendHandle backend) {",
        "    for (int index = 0; index < kBootstrapAsyncSchedulerCoreBackendRowCount; ++index) {",
        "        const AsyncSchedulerCoreBackendRow row = kBootstrapAsyncSchedulerCoreBackendRows[index];",
        "        if (row.backend == backend) {",
        "            return row;",
        "        }",
        "    }",
        '    return {BackendHandle::Count, "", QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", false, false, ""};',
        "}",
        "inline constexpr bool asyncSchedulerCoreBlockedForAsyncActivation() {",
        '    return std::string_view{kBootstrapAsyncSchedulerCoreStatus} == "blocked_for_async_activation" &&',
        '           std::string_view{kBootstrapAsyncSchedulerCoreRuntimeActivationDefault} == "denied";',
        "}",
        "inline constexpr std::string_view asyncActivationTransitionChecklistItemIdAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncActivationTransitionChecklistItemCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapAsyncActivationTransitionChecklistItemIds[index];",
        "}",
        "inline constexpr bool asyncActivationTransitionChecklistBlockedUntilMeasuredOptIn() {",
        '    return std::string_view{kBootstrapAsyncActivationTransitionChecklistStatus} == "blocked_until_measured_opt_in" &&',
        '           std::string_view{kBootstrapAsyncActivationTransitionChecklistTransition} == "denied-fallback-to-measured-opt-in";',
        "}",
        "inline constexpr std::string_view asyncActivationDependencyGraphNodeIdAt(int index) {",
        "    if (index < 0 || index >= kBootstrapAsyncActivationDependencyGraphNodeCount) {",
        "        return {};",
        "    }",
        "    return kBootstrapAsyncActivationDependencyGraphNodeIds[index];",
        "}",
        "inline constexpr bool asyncActivationDependencyGraphBlockedUntilMeasuredOptIn() {",
        '    return std::string_view{kBootstrapAsyncActivationDependencyGraphStatus} == "blocked_until_measured_opt_in" &&',
        '           std::string_view{kBootstrapAsyncActivationDependencyGraphTransition} == "denied-fallback-to-measured-opt-in";',
        "}",
        "",
        "inline constexpr std::string_view renderGraphPassForFrameGraphPass(std::string_view frameGraphPass) {",
        "    for (int index = 0; index < kBootstrapFrameGraphMappingCount; ++index) {",
        "        if (frameGraphPass == kBootstrapFrameGraphPassIds[index]) {",
        "            return kBootstrapFrameGraphRenderGraphPassIds[index];",
        "        }",
        "    }",
        "    return {};",
        "}",
        "",
        "} // namespace vksample::generated::render_graph",
        "",
    ]
    return "\n".join(lines)


def format_header(content: str) -> str:
    tool = CLANG_FORMAT if CLANG_FORMAT.exists() else "clang-format"
    try:
        proc = subprocess.run(
            [str(tool), "--assume-filename=RenderGraphContract.hpp"],
            input=content,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError:
        return content
    if proc.returncode != 0:
        return content
    return proc.stdout


def write_output(path: Path, content: str, check: bool) -> list[str]:
    if check:
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            return [repo_relative(path)]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    output_path = args.output if args.output.is_absolute() else ROOT / args.output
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
    graph_id = package["graphs"][0]["id"]
    async_defaults = generated_defaults(data)[graph_id]
    async_backend_adapters = generated_adapters(data)[graph_id]
    async_device_truth_table = generated_truth_tables(data)[graph_id]
    async_device_identity_capture = generated_capture_plans(data)[graph_id]
    async_timing_evidence_capture = generated_timing_capture_plans(data)[graph_id]
    async_timing_sample_export_contract = load_json(DEFAULT_TIMING_SAMPLE_EXPORT_CONTRACT)
    async_measurement_ingestion_contract = generated_ingestion_contracts(data)[graph_id]
    async_measurement_ingestion_report = build_report(
        async_measurement_ingestion_contract, ASYNC_MEASUREMENT_INGESTION_REPORT
    )
    report_errors = validate_report(
        async_measurement_ingestion_report, async_measurement_ingestion_contract, ASYNC_MEASUREMENT_INGESTION_REPORT
    )
    if report_errors:
        print(json.dumps({"status": "fail", "errors": report_errors}, indent=2))
        return 1
    async_measurement_truth_table_patch = build_patch_preview(
        async_measurement_ingestion_report, ASYNC_MEASUREMENT_TRUTH_TABLE_PATCH
    )
    patch_errors = validate_patch_preview(
        async_measurement_truth_table_patch, async_measurement_ingestion_report, ASYNC_MEASUREMENT_TRUTH_TABLE_PATCH
    )
    if patch_errors:
        print(json.dumps({"status": "fail", "errors": patch_errors}, indent=2))
        return 1
    async_measurement_ingestion_artifact_manifest = build_artifact_manifest(
        async_measurement_ingestion_report, async_measurement_truth_table_patch
    )
    artifact_manifest_errors = validate_artifact_manifest(
        async_measurement_ingestion_artifact_manifest,
        async_measurement_ingestion_report,
        async_measurement_truth_table_patch,
        ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST,
    )
    if artifact_manifest_errors:
        print(json.dumps({"status": "fail", "errors": artifact_manifest_errors}, indent=2))
        return 1
    async_readiness_summary = load_json(ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.json")
    async_scheduler_activation_preflight = build_preflight(async_readiness_summary)
    async_backend_activation_matrix = build_matrix(async_backend_adapters, async_scheduler_activation_preflight)
    async_activation_transition_checklist = build_checklist(async_scheduler_activation_preflight, async_backend_activation_matrix)
    async_activation_dependency_graph = build_dependency_graph(async_activation_transition_checklist)
    async_scheduler_core_source = load_json(ASYNC_SCHEDULER_CORE_SOURCE_CONTRACT)
    async_scheduler_core_contract = build_async_scheduler_core_contract(
        async_scheduler_core_source, data, ASYNC_SCHEDULER_CORE_SOURCE_CONTRACT
    )
    scheduler_core_errors = validate_async_scheduler_core_contract(async_scheduler_core_contract)
    if scheduler_core_errors:
        print(json.dumps({"status": "fail", "errors": scheduler_core_errors}, indent=2))
        return 1
    content = format_header(
        render_header(
            package,
            async_defaults,
            async_backend_adapters,
            async_device_truth_table,
            async_device_identity_capture,
            async_timing_evidence_capture,
            async_timing_sample_export_contract,
            async_measurement_ingestion_contract,
            async_measurement_ingestion_artifact_manifest,
            async_readiness_summary,
            async_scheduler_activation_preflight,
            async_scheduler_core_contract,
            async_backend_activation_matrix,
            async_activation_transition_checklist,
            async_activation_dependency_graph,
        )
    )
    stale = write_output(output_path, content, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "output": repo_relative(output_path),
        "packageHash": package["packageHash"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
