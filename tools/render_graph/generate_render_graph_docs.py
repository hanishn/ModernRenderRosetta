#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_backend_activation_matrix import (
        build_matrix,
        render_markdown as render_async_backend_activation_matrix_markdown,
    )
    from tools.render_graph.generate_async_activation_transition_checklist import (
        build_checklist,
        render_markdown as render_async_activation_transition_checklist_markdown,
    )
    from tools.render_graph.generate_async_activation_dependency_graph import (
        build_dependency_graph,
        render_markdown as render_async_activation_dependency_graph_markdown,
    )
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters, render_markdown as render_async_backend_adapters_markdown
    from tools.render_graph.generate_async_capability_policy import generated_policies, render_markdown as render_async_policy_markdown
    from tools.render_graph.generate_async_device_identity_capture import (
        generated_capture_plans,
        render_markdown as render_async_device_identity_capture_markdown,
    )
    from tools.render_graph.generate_async_device_truth_table import generated_truth_tables, render_markdown as render_async_truth_table_markdown
    from tools.render_graph.generate_async_timing_evidence_capture import (
        generated_capture_plans as generated_timing_capture_plans,
        render_markdown as render_async_timing_evidence_capture_markdown,
    )
    from tools.render_graph.generate_async_measurement_ingestion_contract import (
        generated_ingestion_contracts,
        render_markdown as render_async_measurement_ingestion_markdown,
    )
    from tools.render_graph.generate_async_readiness_summary import build_summary, render_markdown as render_async_readiness_summary_markdown
    from tools.render_graph.generate_async_scheduler_core_contract import (
        DEFAULT_CONTRACT as ASYNC_SCHEDULER_CORE_CONTRACT,
    )
    from tools.render_graph.generate_async_scheduler_core_contract import build_contract as build_async_scheduler_core_contract
    from tools.render_graph.generate_async_scheduler_core_contract import (
        render_markdown as render_async_scheduler_core_contract_markdown,
    )
    from tools.render_graph.generate_async_scheduler_activation_preflight import (
        build_preflight,
        render_markdown as render_async_scheduler_activation_preflight_markdown,
    )
    from tools.render_graph.generate_async_measured_defaults import generated_defaults, render_markdown as render_async_defaults_markdown
    from tools.render_graph.generate_backend_barriers import generated_plans
    from tools.render_graph.generate_contract_package import build_package
    from tools.render_graph.generate_frame_graph_parity import build_parity_inventory
    from tools.render_graph.generate_queue_schedule import generated_schedules
    from tools.render_graph.generate_state_trace import build_trace
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from tools.render_graph.validate_frame_graph_scenario_evidence import DEFAULT_PARITY_INVENTORY, DEFAULT_SUITE, build_report, render_markdown
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_activation_matrix import (
        build_matrix,
        render_markdown as render_async_backend_activation_matrix_markdown,
    )
    from .generate_async_activation_transition_checklist import (
        build_checklist,
        render_markdown as render_async_activation_transition_checklist_markdown,
    )
    from .generate_async_activation_dependency_graph import (
        build_dependency_graph,
        render_markdown as render_async_activation_dependency_graph_markdown,
    )
    from .generate_async_backend_plan_adapters import generated_adapters, render_markdown as render_async_backend_adapters_markdown
    from .generate_async_capability_policy import generated_policies, render_markdown as render_async_policy_markdown
    from .generate_async_device_identity_capture import (
        generated_capture_plans,
        render_markdown as render_async_device_identity_capture_markdown,
    )
    from .generate_async_device_truth_table import generated_truth_tables, render_markdown as render_async_truth_table_markdown
    from .generate_async_timing_evidence_capture import (
        generated_capture_plans as generated_timing_capture_plans,
        render_markdown as render_async_timing_evidence_capture_markdown,
    )
    from .generate_async_measurement_ingestion_contract import (
        generated_ingestion_contracts,
        render_markdown as render_async_measurement_ingestion_markdown,
    )
    from .generate_async_readiness_summary import build_summary, render_markdown as render_async_readiness_summary_markdown
    from .generate_async_scheduler_core_contract import (
        DEFAULT_CONTRACT as ASYNC_SCHEDULER_CORE_CONTRACT,
    )
    from .generate_async_scheduler_core_contract import build_contract as build_async_scheduler_core_contract
    from .generate_async_scheduler_core_contract import (
        render_markdown as render_async_scheduler_core_contract_markdown,
    )
    from .generate_async_scheduler_activation_preflight import (
        build_preflight,
        render_markdown as render_async_scheduler_activation_preflight_markdown,
    )
    from .generate_async_measured_defaults import generated_defaults, render_markdown as render_async_defaults_markdown
    from .generate_backend_barriers import generated_plans
    from .generate_contract_package import build_package
    from .generate_frame_graph_parity import build_parity_inventory
    from .generate_queue_schedule import generated_schedules
    from .generate_state_trace import build_trace
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_render_graphs, repo_relative
    from .validate_frame_graph_scenario_evidence import DEFAULT_PARITY_INVENTORY, DEFAULT_SUITE, build_report, render_markdown
    from .validate_render_graph import validate


def code_list(values: list[str]) -> str:
    return ", ".join(f"`{value}`" for value in values) if values else "none"


def render_contract(data: dict[str, Any]) -> str:
    lines = [
        "# Render Graph Contract",
        "",
        "Generated from `data/render-graph`. Do not hand-edit.",
        "",
        "## Contract Rules",
        "",
        "- Graphs declare queues, resources, passes, dependencies, and backend mappings in data.",
        "- Every pass writes at least one resource and declares acceptance gates.",
        "- Pass dependencies must be acyclic and must reference exported passes.",
        "- Resource accesses must reference declared resources and known usage modes.",
        "- Compute queues must declare a fallback when broad WebGPU or hardware support may collapse execution to graphics.",
        "- Vulkan, DX12, and WebGPU mappings are required for every graph.",
        "",
        "## Graphs",
        "",
        "| Graph | Passes | Resources | Queues | Source |",
        "|---|---|---|---|---|",
    ]
    for graph in data["graphs"]:
        lines.append(
            f"| `{graph['id']}` {graph['name']} | {len(graph['passes'])} | {len(graph['resources'])} | "
            f"{len(graph['queues'])} | `{graph['_sourcePath']}` |"
        )
    return "\n".join(lines) + "\n"


def render_graph_doc(graph: dict[str, Any]) -> str:
    lines = [
        f"# {graph['name']}",
        "",
        "Generated from `data/render-graph`. Do not hand-edit.",
        "",
        graph["purpose"],
        "",
        "## Queues",
        "",
        "| Queue | Kind | Fallback |",
        "|---|---|---|",
    ]
    for queue in graph["queues"]:
        fallback = f"`{queue['fallback']}`" if queue["fallback"] else "none"
        lines.append(f"| `{queue['id']}` | `{queue['kind']}` | {fallback} |")
    lines.extend([
        "",
        "## Resources",
        "",
        "| Resource | Kind | Format | Lifetime |",
        "|---|---|---|---|",
    ])
    for resource in graph["resources"]:
        lines.append(f"| `{resource['id']}` | `{resource['kind']}` | `{resource['format']}` | `{resource['lifetime']}` |")
    lines.extend([
        "",
        "## Passes",
        "",
        "| Pass | Queue | Reads | Writes | Dependencies | Gates |",
        "|---|---|---|---|---|---|",
    ])
    for render_pass in graph["passes"]:
        reads = code_list([f"{access['resource']}:{access['usage']}" for access in render_pass["reads"]])
        writes = code_list([f"{access['resource']}:{access['usage']}" for access in render_pass["writes"]])
        dependencies = code_list(render_pass["dependencies"])
        gates = code_list(render_pass["acceptanceGates"])
        lines.append(
            f"| `{render_pass['id']}` {render_pass['name']} | `{render_pass['queue']}` | {reads} | "
            f"{writes} | {dependencies} | {gates} |"
        )
    lines.extend([
        "",
        "## Backend Mapping",
        "",
        "| Backend | Status | Notes |",
        "|---|---|---|",
    ])
    for backend in ("vulkan", "dx12", "webgpu"):
        mapping = graph["backendMappings"][backend]
        lines.append(f"| `{backend}` | `{mapping['status']}` | {mapping['notes']} |")
    return "\n".join(lines) + "\n"


def render_state_trace_doc(graph: dict[str, Any]) -> str:
    trace = build_trace(graph)
    lines = [
        "# Bootstrap Resource State Trace",
        "",
        "Generated from `data/render-graph` and `docs/render-graph/bootstrap-state-trace.json`. Do not hand-edit.",
        "",
        f"- Graph: `{trace['graph']}`",
        f"- Initial state: `{trace['initialState']}`",
        f"- Event count: {len(trace['events'])}",
        "",
        "## Events",
        "",
        "| Seq | Pass | Queue | Resource | Access | Before | After | Transition | Fallback |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for event in trace["events"]:
        fallback = f"`{event['fallbackQueue']}`" if event["fallbackQueue"] else "none"
        transition = "yes" if event["transitionRequired"] else "no"
        lines.append(
            f"| {event['sequence']} | `{event['pass']}` | `{event['queue']}` | `{event['resource']}` | "
            f"`{event['access']}` | `{event['before']}` | `{event['after']}` | {transition} | {fallback} |"
        )
    lines.extend([
        "",
        "## Final States",
        "",
        "| Resource | State |",
        "|---|---|",
    ])
    for resource, state in trace["finalStates"].items():
        lines.append(f"| `{resource}` | `{state}` |")
    return "\n".join(lines) + "\n"


def render_backend_barrier_doc(data: dict[str, Any]) -> str:
    plan = generated_plans(data)["bootstrap-render-graph"]
    lines = [
        "# Bootstrap Backend Barrier Plan",
        "",
        "Generated from `data/render-graph` and the generated state trace. Do not hand-edit.",
        "",
        f"- Graph: `{plan['graph']}`",
        f"- Source trace: `{plan['sourceTrace']}`",
        "",
    ]
    for backend in ("vulkan", "dx12", "webgpu"):
        backend_plan = plan["backends"][backend]
        lines.extend([
            f"## {backend}",
            "",
            f"- Barrier model: {backend_plan['barrierModel']}",
            f"- Queue sync: {backend_plan['queueSync']}",
            "",
            "| Seq | Pass | Resource | Before | After | Backend Before | Backend After | Fallback |",
            "|---|---|---|---|---|---|---|---|",
        ])
        for barrier in backend_plan["barriers"]:
            fallback = f"`{barrier['fallbackQueue']}`" if barrier["fallbackQueue"] else "none"
            lines.append(
                f"| {barrier['sequence']} | `{barrier['pass']}` | `{barrier['resource']}` | "
                f"`{barrier['before']}` | `{barrier['after']}` | `{barrier['backendBefore']}` | "
                f"`{barrier['backendAfter']}` | {fallback} |"
            )
        lines.append("")
    return "\n".join(lines)


def render_queue_schedule_doc(data: dict[str, Any]) -> str:
    schedule = generated_schedules(data)["bootstrap-render-graph"]
    lines = [
        "# Bootstrap Queue Schedule",
        "",
        "Generated from `data/render-graph`. Do not hand-edit.",
        "",
        f"- Graph: `{schedule['graph']}`",
        f"- Source: `{schedule['source']}`",
        f"- Async requires explicit queue: `{schedule['policy']['asyncRequiresExplicitQueue']}`",
        f"- Fallback required for compute: `{schedule['policy']['fallbackRequiredForCompute']}`",
        f"- WebGPU may collapse to fallback: `{schedule['policy']['webgpuMayCollapseToFallback']}`",
        "",
        "## Entries",
        "",
        "| Slot | Pass | Queue | Kind | Dependencies | Async | Fallback | Gates |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for entry in schedule["entries"]:
        dependencies = code_list(entry["dependencies"])
        gates = code_list(entry["acceptanceGates"])
        fallback = f"`{entry['effectiveFallbackQueue']}`" if entry["effectiveFallbackQueue"] else "none"
        async_candidate = "yes" if entry["asyncCandidate"] else "no"
        lines.append(
            f"| {entry['slot']} | `{entry['pass']}` | `{entry['queue']}` | `{entry['queueKind']}` | "
            f"{dependencies} | {async_candidate} | {fallback} | {gates} |"
        )
    return "\n".join(lines) + "\n"


def render_async_capability_policy_doc(data: dict[str, Any]) -> str:
    return render_async_policy_markdown(generated_policies(data)["bootstrap-render-graph"])


def render_async_measured_defaults_doc(data: dict[str, Any]) -> str:
    return render_async_defaults_markdown(generated_defaults(data)["bootstrap-render-graph"])


def render_async_backend_plan_adapters_doc(data: dict[str, Any]) -> str:
    return render_async_backend_adapters_markdown(generated_adapters(data)["bootstrap-render-graph"])


def render_async_device_truth_table_doc(data: dict[str, Any]) -> str:
    return render_async_truth_table_markdown(generated_truth_tables(data)["bootstrap-render-graph"])


def render_async_device_identity_capture_doc(data: dict[str, Any]) -> str:
    return render_async_device_identity_capture_markdown(generated_capture_plans(data)["bootstrap-render-graph"])


def render_async_timing_evidence_capture_doc(data: dict[str, Any]) -> str:
    return render_async_timing_evidence_capture_markdown(generated_timing_capture_plans(data)["bootstrap-render-graph"])


def render_contract_package_doc(data: dict[str, Any]) -> str:
    package = build_package(data)
    lines = [
        "# Bootstrap Contract Package",
        "",
        "Generated from `data/render-graph` and generated render graph artifacts. Do not hand-edit.",
        "",
        f"- Package version: `{package['packageVersion']}`",
        f"- Package hash: `{package['packageHash']}`",
        f"- Source manifest: `{package['sourceManifest']}`",
        "",
        "## Graph Packages",
        "",
        "| Graph | Source | Graph Hash | State Trace Hash | Backend Barrier Hash | Queue Schedule Hash |",
        "|---|---|---|---|---|---|",
    ]
    for graph in package["graphs"]:
        hashes = graph["hashes"]
        lines.append(
            f"| `{graph['id']}` | `{graph['source']}` | `{hashes['graph']}` | `{hashes['stateTrace']}` | "
            f"`{hashes['backendBarriers']}` | `{hashes['queueSchedule']}` |"
        )
    return "\n".join(lines) + "\n"


def render_frame_graph_parity_doc(data: dict[str, Any]) -> str:
    graph = data["graphs"][0]
    inventory = build_parity_inventory(graph)
    lines = [
        "# Bootstrap Frame Graph Parity Inventory",
        "",
        "Generated from `data/render-graph`. Do not hand-edit.",
        "",
        f"- Graph: `{inventory['graph']}`",
        f"- Mapping count: {len(inventory['mappings'])}",
        "",
        "## Runtime Mappings",
        "",
        "| Frame graph pass | Render graph pass | Required gates | Gate coverage | Render graph gates |",
        "|---|---|---|---|---|",
    ]
    for mapping in inventory["mappings"]:
        coverage = ", ".join(f"`{gate}`={'yes' if covered else 'no'}" for gate, covered in mapping["gateCoverage"].items())
        lines.append(
            f"| `{mapping['frameGraphPass']}` | `{mapping['renderGraphPass']}` | {code_list(mapping['requiredGates'])} | "
            f"{coverage} | {code_list(mapping['renderGraphPassGates'])} |"
        )
    lines.extend([
        "",
        "## Phase 1 Gate Inventory",
        "",
        "- `frame-graph-validate`: mapped runtime frame graph passes must be declared in graph data.",
        "- `graph-docs-fresh`: this parity inventory is generated and checked by the quality gate.",
        "- `dual-path-parity`: mapped render graph passes must explicitly carry the parity gate.",
        "",
    ])
    return "\n".join(lines)


def render_frame_graph_scenario_evidence_doc(data: dict[str, Any]) -> str:
    return render_markdown(build_report(DEFAULT_PARITY_INVENTORY, DEFAULT_SUITE))


def render_async_readiness_summary_doc(data: dict[str, Any]) -> str:
    return render_async_readiness_summary_markdown(build_summary(data))


def render_async_scheduler_core_contract_doc(data: dict[str, Any]) -> str:
    source = json.loads(ASYNC_SCHEDULER_CORE_CONTRACT.read_text(encoding="utf-8"))
    return render_async_scheduler_core_contract_markdown(
        build_async_scheduler_core_contract(source, data, ASYNC_SCHEDULER_CORE_CONTRACT)
    )


def render_async_scheduler_activation_preflight_doc(data: dict[str, Any]) -> str:
    return render_async_scheduler_activation_preflight_markdown(build_preflight(build_summary(data)))


def render_async_backend_activation_matrix_doc(data: dict[str, Any]) -> str:
    return render_async_backend_activation_matrix_markdown(
        build_matrix(generated_adapters(data)["bootstrap-render-graph"], build_preflight(build_summary(data)))
    )


def render_async_activation_transition_checklist_doc(data: dict[str, Any]) -> str:
    preflight = build_preflight(build_summary(data))
    matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
    return render_async_activation_transition_checklist_markdown(build_checklist(preflight, matrix))


def render_async_activation_dependency_graph_doc(data: dict[str, Any]) -> str:
    preflight = build_preflight(build_summary(data))
    matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
    checklist = build_checklist(preflight, matrix)
    return render_async_activation_dependency_graph_markdown(build_dependency_graph(checklist))


def render_async_measurement_ingestion_doc(data: dict[str, Any]) -> str:
    return render_async_measurement_ingestion_markdown(generated_ingestion_contracts(data)["bootstrap-render-graph"])


RENDERERS = {
    "render-graph-contract.md": lambda data: render_contract(data),
    "bootstrap-graph.md": lambda data: render_graph_doc(data["graphs"][0]),
    "bootstrap-state-trace.md": lambda data: render_state_trace_doc(data["graphs"][0]),
    "bootstrap-backend-barriers.md": lambda data: render_backend_barrier_doc(data),
    "bootstrap-queue-schedule.md": lambda data: render_queue_schedule_doc(data),
    "bootstrap-async-capability-policy.md": lambda data: render_async_capability_policy_doc(data),
    "bootstrap-async-measured-defaults.md": lambda data: render_async_measured_defaults_doc(data),
    "bootstrap-async-backend-plan-adapters.md": lambda data: render_async_backend_plan_adapters_doc(data),
    "bootstrap-async-device-truth-table.md": lambda data: render_async_device_truth_table_doc(data),
    "bootstrap-async-device-identity-capture.md": lambda data: render_async_device_identity_capture_doc(data),
    "bootstrap-async-timing-evidence-capture.md": lambda data: render_async_timing_evidence_capture_doc(data),
    "bootstrap-async-measurement-ingestion-contract.md": lambda data: render_async_measurement_ingestion_doc(data),
    "bootstrap-async-readiness-summary.md": lambda data: render_async_readiness_summary_doc(data),
    "bootstrap-async-scheduler-core-contract.md": lambda data: render_async_scheduler_core_contract_doc(data),
    "bootstrap-async-scheduler-activation-preflight.md": lambda data: render_async_scheduler_activation_preflight_doc(data),
    "bootstrap-async-backend-activation-matrix.md": lambda data: render_async_backend_activation_matrix_doc(data),
    "bootstrap-async-activation-transition-checklist.md": lambda data: render_async_activation_transition_checklist_doc(data),
    "bootstrap-async-activation-dependency-graph.md": lambda data: render_async_activation_dependency_graph_doc(data),
    "bootstrap-contract-package.md": lambda data: render_contract_package_doc(data),
    "bootstrap-frame-graph-parity.md": lambda data: render_frame_graph_parity_doc(data),
    "bootstrap-frame-graph-scenario-evidence.md": lambda data: render_frame_graph_scenario_evidence_doc(data),
}


def output_dir(data: dict[str, Any]) -> Path:
    return (DEFAULT_MANIFEST.parent / data["manifest"]["docOutputDir"]).resolve()


def missing_renderers(data: dict[str, Any]) -> list[str]:
    return [doc["path"] for doc in data["manifest"]["generatedDocs"] if doc["path"] not in RENDERERS]


def generated_outputs(data: dict[str, Any]) -> dict[Path, str]:
    base = output_dir(data)
    return {
        base / doc["path"]: RENDERERS[doc["path"]](data)
        for doc in data["manifest"]["generatedDocs"]
        if doc["path"] in RENDERERS
    }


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
    missing = missing_renderers(data)
    if missing:
        errors.extend(f"generated render graph doc has no renderer: {path}" for path in missing)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    outputs = generated_outputs(data)
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
