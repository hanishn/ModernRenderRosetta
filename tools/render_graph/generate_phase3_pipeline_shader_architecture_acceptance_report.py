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
    from tools.render_graph.render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_commands_available, quality_gate_evidence_step_count, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_commands_available, quality_gate_evidence_step_count, repo_relative


OUTPUT = ROOT / "build" / "qa" / "phase3-pipeline-shader-architecture-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase3-pipeline-shader-architecture-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase3-pipeline-shader-architecture-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase3-pipeline-shader-architecture-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase3-pipeline-shader-architecture-presentation-policy.schema.json"
MILESTONE_ID = "phase-3-pipeline-shader-architecture"
ACCEPTED_DEPENDENCY = "phase-2-resource-binding-architecture"
REQUIRED_GATES = ["shader-contract-validate", "pipeline-cache-hash-validate"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "pipeline-shader-architecture-inventory.json"
SHADER_INTERFACE_REPORT = ROOT / "docs" / "render-graph" / "shader-interface-schema-foundation.json"
CACHE_HASH_REPORT = ROOT / "docs" / "render-graph" / "pipeline-cache-hash-foundation.json"
STATE_SCHEMA_REPORT = ROOT / "docs" / "render-graph" / "pipeline-state-schema-foundation.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"
CURRENT_STATUS_DOC = ROOT / "docs" / "roadmap" / "current-status.md"
TASK_BACKLOG_JSON = ROOT / "docs" / "roadmap" / "task-backlog.json"


def gate(status: bool, evidence: str, command: str) -> dict[str, str]:
    return {"status": "pass" if status else "fail", "evidence": evidence, "command": command}


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase3PipelineShaderArchitecturePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase3PipelineShaderArchitecturePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase3PipelineShaderArchitecturePresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    default_status = task_export.get("taskExport", {}).get("defaultStatus", "unknown")
    overrides = task_export.get("taskExport", {}).get("statusOverrides", {})
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") != MILESTONE_ID:
                continue
            roadmap_status = overrides.get(MILESTONE_ID, default_status)
            dependency_status = overrides.get(ACCEPTED_DEPENDENCY, default_status)
            gates = milestone.get("acceptanceGates", [])
            errors = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            if dependency_status != "accepted":
                errors.append(f"{ACCEPTED_DEPENDENCY} dependency must be accepted")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimePipelineBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "runtimeReadyVariantFamilies": 0,
                "runtimeReadyInterfaces": 0,
                "runtimeReadyVariantCaches": 0,
                "runtimeReadyBackendCaches": 0,
                "runtimeReadyVariantStates": 0,
                "runtimeReadyBackendStates": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimePipelineBehaviorChanged": False,
        "runtimeReadyBackends": 0,
        "runtimeReadyVariantFamilies": 0,
        "runtimeReadyInterfaces": 0,
        "runtimeReadyVariantCaches": 0,
        "runtimeReadyBackendCaches": 0,
        "runtimeReadyVariantStates": 0,
        "runtimeReadyBackendStates": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def inventory_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    rows = report.get("backendRows", [])
    ok = (
        counts.get("pipelineClasses") == 2
        and counts.get("variantFamilies") == 3
        and counts.get("backends") == 3
        and counts.get("runtimeReadyBackends") == 0
        and counts.get("runtimeReadyVariantFamilies") == 0
        and sorted(row.get("backend") for row in rows) == EXPECTED_BACKENDS
        and policy.get("runtimePipelineBehaviorChanged") is False
        and policy.get("shaderInterfaceReflectionRequired") is True
        and policy.get("pipelineCacheHashRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and all(row.get("webgpuCompatible") is True for row in rows)
        and all(row.get("runtimeImplementationReady") is False for row in rows)
    )
    return ok, f"{counts.get('pipelineClasses')} pipeline class(es), {counts.get('variantFamilies')} variant family row(s)"


def shader_interface_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        counts.get("shaderInterfaces") == 1
        and counts.get("descriptorBindings") == 4
        and counts.get("vertexInputs") == 9
        and counts.get("backendReflectionRows") == 3
        and counts.get("runtimeReadyInterfaces") == 0
        and counts.get("runtimeReadyReflectionBackends") == 0
        and counts.get("webgpuCompatibleDescriptorBindings") == counts.get("descriptorBindings")
        and counts.get("webgpuCompatibleVertexInputs") == counts.get("vertexInputs")
        and policy.get("runtimePipelineBehaviorChanged") is False
        and policy.get("generatedRuntimeHeaderChangeAllowed") is False
    )
    return ok, f"{counts.get('shaderInterfaces')} interface(s), {counts.get('descriptorBindings')} descriptor binding(s)"


def cache_hash_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        counts.get("hashInputs") == 7
        and counts.get("variantHashRows") == 3
        and counts.get("backendHashRows") == 3
        and counts.get("runtimeReadyVariantCaches") == 0
        and counts.get("runtimeReadyBackendCaches") == 0
        and counts.get("stableHashInputs") == counts.get("hashInputs")
        and counts.get("webgpuCompatibleHashInputs") == counts.get("hashInputs")
        and policy.get("runtimePipelineCacheBehaviorChanged") is False
        and policy.get("generatedRuntimeHeaderChangeAllowed") is False
    )
    return ok, f"{counts.get('hashInputs')} hash input(s), {counts.get('variantHashRows')} variant hash row(s)"


def state_schema_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        counts.get("stateFamilies") == 7
        and counts.get("stateRows") == 7
        and counts.get("variantStateRows") == 3
        and counts.get("backendStateRows") == 3
        and counts.get("runtimeReadyStateFamilies") == 0
        and counts.get("runtimeReadyVariantStates") == 0
        and counts.get("runtimeReadyBackendStates") == 0
        and counts.get("stableStateRows") == counts.get("stateRows")
        and counts.get("webgpuCompatibleStateRows") == counts.get("stateRows")
        and policy.get("runtimePipelineBehaviorChanged") is False
        and policy.get("generatedRuntimeHeaderChangeAllowed") is False
    )
    return ok, f"{counts.get('stateFamilies')} state family row(s), {counts.get('stateRows')} state row(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = (
        task.get("status") == "accepted"
        and f"`{MILESTONE_ID}` Pipeline and shader architecture" in current_status
        and "## Accepted" in current_status
    )
    return ok, f"roadmap docs promote {MILESTONE_ID} status to {task.get('status', 'missing')}"


def quality_gate() -> tuple[bool, str, int]:
    active_gate = active_quality_gate_evidence()
    if active_gate:
        return active_gate
    if not QUALITY_GATE_REPORT.exists() or not QUALITY_GATE_MANIFEST.exists():
        active_gate = active_quality_gate_evidence()
        if active_gate:
            return active_gate
        return False, "quality gate report or run manifest is missing", 0
    report = load_json(QUALITY_GATE_REPORT)
    manifest = load_json(QUALITY_GATE_MANIFEST)
    required = [
        "generate_pipeline_shader_architecture_inventory.py",
        "generate_shader_interface_schema_foundation.py",
        "generate_pipeline_cache_hash_foundation.py",
        "generate_pipeline_state_schema_foundation.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and quality_gate_commands_available(QUALITY_GATE_REPORT, required)
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    inventory = load_json(INVENTORY_REPORT)
    shader_interface = load_json(SHADER_INTERFACE_REPORT)
    cache_hash = load_json(CACHE_HASH_REPORT)
    state_schema = load_json(STATE_SCHEMA_REPORT)
    inventory_ok, inventory_evidence = inventory_gate(inventory)
    shader_ok, shader_evidence = shader_interface_gate(shader_interface)
    cache_ok, cache_evidence = cache_hash_gate(cache_hash)
    state_ok, state_evidence = state_schema_gate(state_schema)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    runtime_ready_backends = max(
        int(inventory.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(state_schema.get("counts", {}).get("runtimeReadyBackendStates", 0)),
    )
    runtime_ready_variant_families = int(inventory.get("counts", {}).get("runtimeReadyVariantFamilies", 0))
    runtime_ready_interfaces = int(shader_interface.get("counts", {}).get("runtimeReadyInterfaces", 0))
    runtime_ready_variant_caches = int(cache_hash.get("counts", {}).get("runtimeReadyVariantCaches", 0))
    runtime_ready_backend_caches = int(cache_hash.get("counts", {}).get("runtimeReadyBackendCaches", 0))
    runtime_ready_variant_states = int(state_schema.get("counts", {}).get("runtimeReadyVariantStates", 0))
    runtime_ready_backend_states = int(state_schema.get("counts", {}).get("runtimeReadyBackendStates", 0))
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, dependency is accepted, and acceptance gates match Phase 3", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, f"{ACCEPTED_DEPENDENCY} is accepted before Phase 3 acceptance", "python tools/roadmap/validate_roadmap.py"),
        "pipelineShaderInventory": gate(inventory_ok, inventory_evidence, "python tools/render_graph/generate_pipeline_shader_architecture_inventory.py --check"),
        "shaderInterfaceFoundation": gate(shader_ok, shader_evidence, "python tools/render_graph/generate_shader_interface_schema_foundation.py --check"),
        "pipelineCacheHashFoundation": gate(cache_ok, cache_evidence, "python tools/render_graph/generate_pipeline_cache_hash_foundation.py --check"),
        "pipelineStateSchemaFoundation": gate(state_ok, state_evidence, "python tools/render_graph/generate_pipeline_state_schema_foundation.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeReadyBackends"] = runtime_ready_backends
    milestone["runtimeReadyVariantFamilies"] = runtime_ready_variant_families
    milestone["runtimeReadyInterfaces"] = runtime_ready_interfaces
    milestone["runtimeReadyVariantCaches"] = runtime_ready_variant_caches
    milestone["runtimeReadyBackendCaches"] = runtime_ready_backend_caches
    milestone["runtimeReadyVariantStates"] = runtime_ready_variant_states
    milestone["runtimeReadyBackendStates"] = runtime_ready_backend_states
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "pipelineClasses": inventory.get("counts", {}).get("pipelineClasses", 0),
            "variantFamilies": inventory.get("counts", {}).get("variantFamilies", 0),
            "shaderInterfaces": shader_interface.get("counts", {}).get("shaderInterfaces", 0),
            "descriptorBindings": shader_interface.get("counts", {}).get("descriptorBindings", 0),
            "vertexInputs": shader_interface.get("counts", {}).get("vertexInputs", 0),
            "hashInputs": cache_hash.get("counts", {}).get("hashInputs", 0),
            "stateFamilies": state_schema.get("counts", {}).get("stateFamilies", 0),
            "stateRows": state_schema.get("counts", {}).get("stateRows", 0),
            "backends": inventory.get("counts", {}).get("backends", 0),
            "runtimeReadyBackends": runtime_ready_backends,
            "runtimeReadyVariantFamilies": runtime_ready_variant_families,
            "runtimeReadyInterfaces": runtime_ready_interfaces,
            "runtimeReadyVariantCaches": runtime_ready_variant_caches,
            "runtimeReadyBackendCaches": runtime_ready_backend_caches,
            "runtimeReadyVariantStates": runtime_ready_variant_states,
            "runtimeReadyBackendStates": runtime_ready_backend_states,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(INVENTORY_REPORT),
            repo_relative(SHADER_INTERFACE_REPORT),
            repo_relative(CACHE_HASH_REPORT),
            repo_relative(STATE_SCHEMA_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase3PipelineShaderArchitectureAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase3PipelineShaderArchitectureAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase3PipelineShaderArchitectureAcceptanceReport.readyToAccept must be true when status is pass")
    for key in (
        "runtimePipelineBehaviorChanged",
        "runtimeReadyBackends",
        "runtimeReadyVariantFamilies",
        "runtimeReadyInterfaces",
        "runtimeReadyVariantCaches",
        "runtimeReadyBackendCaches",
        "runtimeReadyVariantStates",
        "runtimeReadyBackendStates",
    ):
        expected = False if key == "runtimePipelineBehaviorChanged" else 0
        if milestone.get(key) != expected:
            errors.append(f"phase3PipelineShaderArchitectureAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "pipelineShaderInventory",
        "shaderInterfaceFoundation",
        "pipelineCacheHashFoundation",
        "pipelineStateSchemaFoundation",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase3PipelineShaderArchitectureAcceptanceReport.{gate_name} must pass")
    return errors


def table_header(columns: list[str]) -> list[str]:
    return [
        "| " + " | ".join(columns) + " |",
        "|" + "|".join("---" for _ in columns) + "|",
    ]


def render_markdown(report: dict[str, Any], policy: dict[str, Any] | None = None) -> str:
    markdown = (policy or load_presentation_policy())["markdown"]
    sections = markdown["sections"]
    labels = markdown["labels"]
    tables = markdown["tables"]
    lines = [
        f"# {markdown['title']}",
        "",
        markdown["intro"],
        "",
        f"- {labels['status']}: `{report['status']}`",
        f"- {labels['milestone']}: `{report['milestone']['id']}`",
        f"- {labels['roadmapStatus']}: `{report['milestone']['roadmapStatus']}`",
        f"- {labels['readyToAccept']}: `{report['milestone']['readyToAccept']}`",
        f"- {labels['runtimePipelineBehaviorChanged']}: `{report['milestone']['runtimePipelineBehaviorChanged']}`",
        f"- {labels['runtimeReadyBackends']}: `{report['milestone']['runtimeReadyBackends']}`",
        "",
        f"## {sections['gates']}",
        "",
        *table_header(tables["gates"]),
    ]
    for name, row in report["gates"].items():
        lines.append(f"| `{name}` | `{row['status']}` | {row['evidence']} | `{row['command']}` |")
    lines.extend(["", f"## {sections['counts']}", ""])
    for key, value in report["counts"].items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", f"## {sections['artifacts']}", ""])
    lines.extend(f"- `{artifact}`" for artifact in report["artifacts"])
    if report["errors"]:
        lines.extend(["", f"## {sections['errors']}", ""])
        lines.extend(f"- `{error}`" for error in report["errors"])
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


def summary_source_value(report: dict[str, Any], source: str, check: bool) -> Any:
    if source == "status.pass":
        return "pass"
    if source == "args.check":
        return check
    if source == "artifact.report":
        return repo_relative(OUTPUT)
    if source == "artifact.markdown":
        return repo_relative(MARKDOWN_OUTPUT)
    if source == "milestone.readyToAccept":
        return report["milestone"]["readyToAccept"]
    if source == "milestone.runtimePipelineBehaviorChanged":
        return report["milestone"]["runtimePipelineBehaviorChanged"]
    if source == "milestone.runtimeReadyBackends":
        return report["milestone"]["runtimeReadyBackends"]
    if source == "milestone.runtimeReadyVariantFamilies":
        return report["milestone"]["runtimeReadyVariantFamilies"]
    if source == "milestone.runtimeReadyInterfaces":
        return report["milestone"]["runtimeReadyInterfaces"]
    if source == "milestone.runtimeReadyVariantCaches":
        return report["milestone"]["runtimeReadyVariantCaches"]
    if source == "milestone.runtimeReadyBackendCaches":
        return report["milestone"]["runtimeReadyBackendCaches"]
    if source == "milestone.runtimeReadyVariantStates":
        return report["milestone"]["runtimeReadyVariantStates"]
    if source == "milestone.runtimeReadyBackendStates":
        return report["milestone"]["runtimeReadyBackendStates"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 3 summary source: {source}")


def summary_payload(report: dict[str, Any], check: bool, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {
        field["key"]: summary_source_value(report, field["source"], check)
        for field in fields
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    presentation_policy = load_presentation_policy()
    presentation_errors = validate_presentation_policy(presentation_policy)
    if presentation_errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": presentation_errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    report = build_report()
    errors = validate_report(report)
    stale = write_outputs(report, args.check) if not errors else []
    if stale:
        errors.extend(f"stale generated acceptance artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
