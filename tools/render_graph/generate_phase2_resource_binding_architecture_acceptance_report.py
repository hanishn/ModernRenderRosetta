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


OUTPUT = ROOT / "build" / "qa" / "phase2-resource-binding-architecture-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase2-resource-binding-architecture-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase2-resource-binding-architecture-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase2-resource-binding-architecture-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase2-resource-binding-architecture-presentation-policy.schema.json"
MILESTONE_ID = "phase-2-resource-binding-architecture"
REQUIRED_GATES = ["resource-lifetime-validate", "binding-schema-validate"]
ACCEPTED_DEPENDENCY = "phase-1-async-compute-core"
EXPECTED_BACKENDS = ["vulkan", "dx12", "webgpu"]
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json"
FOUNDATION_REPORT = ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json"
BUDGETS_REPORT = ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json"
CONTRACT_SURFACE_REPORT = ROOT / "docs" / "render-graph" / "resource-binding-contract-surface.json"
CONTRACT_HEADER = ROOT / "include" / "vksample" / "generated" / "ResourceBindingContract.hpp"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase2ResourceBindingArchitecturePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase2ResourceBindingArchitecturePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase2ResourceBindingArchitecturePresentationPolicy.cliSummary.fields keys must be unique")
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
                "runtimeBindingBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "overBudgetRows": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeBindingBehaviorChanged": False,
        "runtimeReadyBackends": 0,
        "overBudgetRows": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def backend_ids(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("backend")) for row in rows]


def inventory_gate(inventory: dict[str, Any]) -> tuple[bool, str]:
    policy = inventory.get("policy", {})
    counts = inventory.get("counts", {})
    rows = inventory.get("backendRows", [])
    ok = (
        counts.get("bindingClasses") == 4
        and counts.get("backends") == 3
        and counts.get("webgpuCompatibleBackends") == 3
        and counts.get("runtimeReadyBackends") == 0
        and backend_ids(rows) == EXPECTED_BACKENDS
        and policy.get("runtimeBindingBehaviorChanged") is False
        and policy.get("boundedFallbackRequired") is True
        and policy.get("unboundedBindlessAllowed") is False
        and policy.get("webgpuProductBaselineRequired") is True
        and all(row.get("requiresBoundedFallback") is True for row in rows)
        and all(row.get("webgpuCompatible") is True for row in rows)
        and all(row.get("runtimeImplementationReady") is False for row in rows)
    )
    evidence = (
        f"{counts.get('bindingClasses')} binding class(es), {counts.get('backends')} backend row(s), "
        f"runtimeReadyBackends={counts.get('runtimeReadyBackends')}"
    )
    return ok, evidence


def foundation_gate(foundation: dict[str, Any]) -> tuple[bool, str]:
    policy = foundation.get("policy", {})
    counts = foundation.get("counts", {})
    rows = foundation.get("bindingLayoutRows", [])
    ok = (
        counts.get("resourceLifetimes") == 4
        and counts.get("bindingSets") == 3
        and counts.get("bindingLayoutRows") == 5
        and counts.get("backendLimitClasses") == 4
        and counts.get("runtimeReadyBackends") == 0
        and policy.get("runtimeBindingBehaviorChanged") is False
        and policy.get("unboundedBindlessAllowed") is False
        and policy.get("webgpuCompatibleLayoutsRequired") is True
        and policy.get("boundedFallbackRequired") is True
        and all(row.get("webgpuCompatible") is True for row in rows)
        and all(row.get("unboundedBindless") is False for row in rows)
        and backend_ids(foundation.get("backendRows", [])) == EXPECTED_BACKENDS
    )
    evidence = (
        f"{counts.get('resourceLifetimes')} lifetime(s), {counts.get('bindingSets')} binding set(s), "
        f"{counts.get('bindingLayoutRows')} layout row(s)"
    )
    return ok, evidence


def budgets_gate(budgets: dict[str, Any]) -> tuple[bool, str]:
    policy = budgets.get("policy", {})
    counts = budgets.get("counts", {})
    rows = budgets.get("layoutBudgetRows", [])
    ok = (
        counts.get("backends") == 3
        and counts.get("limitClasses") == 4
        and counts.get("layoutBudgetRows") == 5
        and counts.get("overBudgetRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and backend_ids(budgets.get("backendBudgets", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeBindingBehaviorChanged") is False
        and policy.get("webgpuBaselineRequired") is True
        and policy.get("rejectOverBudgetLayouts") is True
        and all(row.get("withinWebgpuBaseline") is True for row in rows)
        and all(row.get("runtimeReady") is False for row in rows)
        and all(row.get("runtimeReady") is False for row in budgets.get("backendBudgets", []))
    )
    evidence = (
        f"{counts.get('layoutBudgetRows')} layout budget row(s), "
        f"overBudgetRows={counts.get('overBudgetRows')}, runtimeReadyBackends={counts.get('runtimeReadyBackends')}"
    )
    return ok, evidence


def contract_surface_gate(surface: dict[str, Any]) -> tuple[bool, str]:
    counts = surface.get("counts", {})
    policy = surface.get("policy", {})
    header_text = CONTRACT_HEADER.read_text(encoding="utf-8") if CONTRACT_HEADER.exists() else ""
    expected_symbols = [
        "BindingSetHandle",
        "BindingLayoutHandle",
        "LimitClassHandle",
        "BackendHandle",
        "kBindingLayoutBudgetRows",
        "allBindingLayoutsFitWebgpuBaseline",
        "anyBackendRuntimeReady",
    ]
    ok = (
        surface.get("header") == repo_relative(CONTRACT_HEADER)
        and counts.get("bindingSets") == 3
        and counts.get("layoutRows") == 5
        and counts.get("limitClasses") == 4
        and counts.get("backends") == 3
        and counts.get("runtimeReadyBackends") == 0
        and counts.get("overBudgetRows") == 0
        and backend_ids(surface.get("backendRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeBindingBehaviorChanged") is False
        and policy.get("runtimeImplementationReady") is False
        and policy.get("webgpuBaselineRequired") is True
        and all(row.get("withinWebgpuBaseline") is True for row in surface.get("layoutRows", []))
        and all(row.get("runtimeReady") is False for row in surface.get("layoutRows", []))
        and all(symbol in header_text for symbol in expected_symbols)
    )
    evidence = (
        f"header={surface.get('header')}, {counts.get('layoutRows')} generated layout row(s), "
        f"runtimeReadyBackends={counts.get('runtimeReadyBackends')}"
    )
    return ok, evidence


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task_rows = backlog.get("tasks", [])
    task = next((row for row in task_rows if row.get("id") == MILESTONE_ID), {})
    ok = (
        task.get("status") == "accepted"
        and f"`{MILESTONE_ID}` Resource and binding architecture" in current_status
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
        "generate_resource_binding_architecture_inventory.py",
        "generate_resource_binding_schema_foundation.py",
        "generate_resource_binding_layout_budgets.py",
        "generate_resource_binding_contract_surface.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and quality_gate_commands_available(QUALITY_GATE_REPORT, required)
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    inventory = load_json(INVENTORY_REPORT)
    foundation = load_json(FOUNDATION_REPORT)
    budgets = load_json(BUDGETS_REPORT)
    surface = load_json(CONTRACT_SURFACE_REPORT)
    inventory_ok, inventory_evidence = inventory_gate(inventory)
    foundation_ok, foundation_evidence = foundation_gate(foundation)
    budgets_ok, budgets_evidence = budgets_gate(budgets)
    surface_ok, surface_evidence = contract_surface_gate(surface)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok

    runtime_ready_backends = max(
        int(inventory.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(foundation.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(budgets.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(surface.get("counts", {}).get("runtimeReadyBackends", 0)),
    )
    over_budget_rows = max(
        int(budgets.get("counts", {}).get("overBudgetRows", 0)),
        int(surface.get("counts", {}).get("overBudgetRows", 0)),
    )

    gates = {
        "roadmapMilestone": gate(
            not milestone_errors,
            "roadmap milestone exists, dependency is accepted, and acceptance gates match resource binding architecture",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "acceptedDependency": gate(
            not milestone_errors,
            f"{ACCEPTED_DEPENDENCY} is accepted before Phase 2 acceptance",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "resourceBindingInventory": gate(
            inventory_ok,
            inventory_evidence,
            "python tools/render_graph/generate_resource_binding_architecture_inventory.py --check",
        ),
        "schemaFoundation": gate(
            foundation_ok,
            foundation_evidence,
            "python tools/render_graph/generate_resource_binding_schema_foundation.py --check",
        ),
        "layoutBudgets": gate(
            budgets_ok,
            budgets_evidence,
            "python tools/render_graph/generate_resource_binding_layout_budgets.py --check",
        ),
        "contractSurface": gate(
            surface_ok,
            surface_evidence,
            "python tools/render_graph/generate_resource_binding_contract_surface.py --check",
        ),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeReadyBackends"] = runtime_ready_backends
    milestone["overBudgetRows"] = over_budget_rows
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "bindingClasses": inventory.get("counts", {}).get("bindingClasses", 0),
            "resourceLifetimes": foundation.get("counts", {}).get("resourceLifetimes", 0),
            "bindingSets": surface.get("counts", {}).get("bindingSets", 0),
            "bindingLayoutRows": foundation.get("counts", {}).get("bindingLayoutRows", 0),
            "backendLimitClasses": foundation.get("counts", {}).get("backendLimitClasses", 0),
            "layoutBudgetRows": budgets.get("counts", {}).get("layoutBudgetRows", 0),
            "backends": surface.get("counts", {}).get("backends", 0),
            "runtimeReadyBackends": runtime_ready_backends,
            "overBudgetRows": over_budget_rows,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(INVENTORY_REPORT),
            repo_relative(FOUNDATION_REPORT),
            repo_relative(BUDGETS_REPORT),
            repo_relative(CONTRACT_SURFACE_REPORT),
            repo_relative(CONTRACT_HEADER),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase2ResourceBindingArchitectureAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase2ResourceBindingArchitectureAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase2ResourceBindingArchitectureAcceptanceReport.readyToAccept must be true when status is pass")
    if milestone.get("runtimeBindingBehaviorChanged") is not False:
        errors.append("phase2ResourceBindingArchitectureAcceptanceReport.runtimeBindingBehaviorChanged must remain false")
    if milestone.get("runtimeReadyBackends") != 0:
        errors.append("phase2ResourceBindingArchitectureAcceptanceReport.runtimeReadyBackends must remain 0")
    if milestone.get("overBudgetRows") != 0:
        errors.append("phase2ResourceBindingArchitectureAcceptanceReport.overBudgetRows must remain 0")
    for gate_name in (
        "resourceBindingInventory",
        "schemaFoundation",
        "layoutBudgets",
        "contractSurface",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase2ResourceBindingArchitectureAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeBindingBehaviorChanged']}: `{report['milestone']['runtimeBindingBehaviorChanged']}`",
        f"- {labels['runtimeReadyBackends']}: `{report['milestone']['runtimeReadyBackends']}`",
        f"- {labels['overBudgetRows']}: `{report['milestone']['overBudgetRows']}`",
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
    if source == "milestone.runtimeBindingBehaviorChanged":
        return report["milestone"]["runtimeBindingBehaviorChanged"]
    if source == "milestone.runtimeReadyBackends":
        return report["milestone"]["runtimeReadyBackends"]
    if source == "milestone.overBudgetRows":
        return report["milestone"]["overBudgetRows"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 2 resource binding architecture summary source: {source}")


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
