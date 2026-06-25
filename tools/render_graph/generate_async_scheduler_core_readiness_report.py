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
    from tools.render_graph.render_graph_common import ROOT, active_quality_gate_evidence, load_json, quality_gate_allows_acceptance_refresh, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, active_quality_gate_evidence, load_json, quality_gate_allows_acceptance_refresh, repo_relative


SCHEMA_PATH = ROOT / "schemas" / "qa" / "async-scheduler-core-readiness-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "async-scheduler-core-readiness-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "async-scheduler-core-readiness-presentation-policy.schema.json"
SCHEDULER_CORE_CONTRACT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.json"
RUNTIME_HEADER = ROOT / "include" / "vksample" / "generated" / "RenderGraphContract.hpp"
SCENARIO = ROOT / "tests" / "scenarios" / "headless_textured_cubes.json"
ACTIVATION_PREFLIGHT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.json"
BACKEND_ACTIVATION_MATRIX = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.json"
ACTIVATION_DEPENDENCY_GRAPH = ROOT / "docs" / "render-graph" / "bootstrap-async-activation-dependency-graph.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"
OUTPUT = ROOT / "build" / "qa" / "async-scheduler-core-readiness-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "async-scheduler-core-readiness-report.md"
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "asyncSchedulerCoreReadinessPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("asyncSchedulerCoreReadinessPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("asyncSchedulerCoreReadinessPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def indexed(values: Any, index: int) -> Any:
    return values[index] if isinstance(values, list) and index < len(values) else None


def render_graph_contracts_from_scenario(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    contracts: list[dict[str, Any]] = []
    for event in scenario.get("expectations", {}).get("events", []):
        contract = event.get("context", {}).get("renderGraphContract")
        if isinstance(contract, dict):
            contracts.append(contract)
    return contracts


def scenario_backend_evidence(contracts: list[dict[str, Any]], row: dict[str, Any]) -> bool:
    for contract in contracts:
        backend_ids = contract.get("asyncSchedulerCoreBackendIds")
        if not isinstance(backend_ids, list) or row["backend"] not in backend_ids:
            continue
        index = backend_ids.index(row["backend"])
        return (
            indexed(contract.get("asyncSchedulerCoreBackendRequiredFallbackQueues"), index) == row["requiredFallbackQueue"]
            and indexed(contract.get("asyncSchedulerCoreBackendAdapterExecutionQueues"), index) == row["adapterExecutionQueue"]
            and indexed(contract.get("asyncSchedulerCoreBackendPreflightExecutionQueues"), index) == row["preflightExecutionQueue"]
            and indexed(contract.get("asyncSchedulerCoreBackendAsyncExecutionQueues"), index) == row["asyncExecutionQueue"]
            and indexed(contract.get("asyncSchedulerCoreBackendRuntimeActivationAllowed"), index)
            == row["runtimeActivationAllowed"]
            and indexed(contract.get("asyncSchedulerCoreBackendAsyncDefaultAllowed"), index) == row["asyncDefaultAllowed"]
            and indexed(contract.get("asyncSchedulerCoreBackendDecisions"), index) == row["decision"]
        )
    return False


def scenario_candidate_evidence(contracts: list[dict[str, Any]], candidate: dict[str, Any]) -> bool:
    for contract in contracts:
        pass_ids = contract.get("asyncSchedulerCoreCandidatePassIds")
        if not isinstance(pass_ids, list) or candidate["pass"] not in pass_ids:
            continue
        index = pass_ids.index(candidate["pass"])
        return (
            indexed(contract.get("asyncSchedulerCoreCandidateRequestedQueueIds"), index) == candidate["requestedQueue"]
            and indexed(contract.get("asyncSchedulerCoreCandidateFallbackQueueIds"), index) == candidate["fallbackQueue"]
            and indexed(contract.get("asyncSchedulerCoreCandidateRequiredGatesCovered"), index) is True
        )
    return False


def build_report() -> dict[str, Any]:
    scheduler_core = load_json(SCHEDULER_CORE_CONTRACT)
    preflight = load_json(ACTIVATION_PREFLIGHT)
    matrix = load_json(BACKEND_ACTIVATION_MATRIX)
    dependency_graph = load_json(ACTIVATION_DEPENDENCY_GRAPH)
    scenario = load_json(SCENARIO)
    runtime_header = RUNTIME_HEADER.read_text(encoding="utf-8")
    quality_report = load_json(QUALITY_GATE_REPORT) if QUALITY_GATE_REPORT.exists() else {}
    quality_manifest = load_json(QUALITY_GATE_MANIFEST) if QUALITY_GATE_MANIFEST.exists() else {}
    contracts = render_graph_contracts_from_scenario(scenario)
    errors: list[str] = []

    scheduler_policy = scheduler_core.get("schedulerPolicy", {})
    scheduler_core_denied = (
        scheduler_core.get("status") == "blocked_for_async_activation"
        and scheduler_policy.get("runtimeActivationDefault") == "denied"
        and scheduler_policy.get("fallbackExecutionRequired") is True
        and scheduler_policy.get("measuredEvidenceRequiredBeforeAsync") is True
        and scheduler_policy.get("truthTableRequired") is True
        and scheduler_policy.get("backendAsyncExecutionEnabled") is False
        and sorted(scheduler_core.get("requiredBackends", [])) == REQUIRED_BACKENDS
    )
    if not scheduler_core_denied:
        errors.append("scheduler core contract must remain blocked/denied/fallback/measured-evidence gated")

    runtime_header_exposes = all(
        token in runtime_header
        for token in (
            "kBootstrapAsyncSchedulerCoreContractPath",
            "AsyncSchedulerCoreBackendRow",
            "asyncSchedulerCoreBackendRowForBackend",
            "asyncSchedulerCoreBlockedForAsyncActivation",
        )
    )
    if not runtime_header_exposes:
        errors.append("runtime header must expose async scheduler core constants, rows, and helpers")

    preflight_denied = (
        preflight.get("globalDecision", {}).get("asyncSchedulerActivationAllowed") is False
        and preflight.get("globalDecision", {}).get("decision") == "denied"
        and all(row.get("asyncSchedulerActivationAllowed") is False for row in preflight.get("backendRows", []))
    )
    if not preflight_denied:
        errors.append("activation preflight must deny global and per-backend activation")

    matrix_denied = (
        matrix.get("globalActivationAllowed") is False
        and all(row.get("activationAllowed") is False for row in matrix.get("backendRows", []))
        and all(row.get("effectiveSchedulerMode") == "fallback" for row in matrix.get("backendRows", []))
        and all(row.get("effectiveAsyncEnabled") is False for row in matrix.get("backendRows", []))
    )
    if not matrix_denied:
        errors.append("backend activation matrix must keep effective async disabled")

    dependency_blocked = (
        dependency_graph.get("status") == "blocked_until_measured_opt_in"
        and dependency_graph.get("transition") == "denied-fallback-to-measured-opt-in"
        and all(edge.get("requiredForOptIn") is True for edge in dependency_graph.get("edges", []))
    )
    if not dependency_blocked:
        errors.append("activation dependency graph must remain blocked until measured opt-in")

    backend_rows: list[dict[str, Any]] = []
    for row in scheduler_core.get("backendRows", []):
        evidence_present = scenario_backend_evidence(contracts, row)
        report_row = {
            "backend": row["backend"],
            "requiredFallbackQueue": row["requiredFallbackQueue"],
            "adapterExecutionQueue": row["adapterExecutionQueue"],
            "preflightExecutionQueue": row["preflightExecutionQueue"],
            "asyncExecutionQueue": row["asyncExecutionQueue"],
            "runtimeActivationAllowed": row["runtimeActivationAllowed"],
            "asyncDefaultAllowed": row["asyncDefaultAllowed"],
            "decision": row["decision"],
            "scenarioEvidencePresent": evidence_present,
        }
        backend_rows.append(report_row)
        if not evidence_present:
            errors.append(f"{row['backend']} scheduler core scenario evidence must match generated contract")

    candidate_rows: list[dict[str, Any]] = []
    for candidate in scheduler_core.get("asyncCandidates", []):
        evidence_present = scenario_candidate_evidence(contracts, candidate)
        report_row = {
            "pass": candidate["pass"],
            "requestedQueue": candidate["requestedQueue"],
            "fallbackQueue": candidate["fallbackQueue"],
            "requiredGatesCovered": all(candidate["requiredGatesCovered"].values()),
            "scenarioEvidencePresent": evidence_present,
        }
        candidate_rows.append(report_row)
        if not evidence_present:
            errors.append(f"{candidate['pass']} scheduler core candidate scenario evidence must match generated contract")

    quality_non_failing = active_quality_gate_evidence() is not None or quality_gate_allows_acceptance_refresh(quality_report, quality_manifest)
    if not quality_non_failing:
        errors.append("quality gate report and run manifest must be non-failing evidence")

    scenario_evidence_present = bool(contracts) and all(row["scenarioEvidencePresent"] for row in backend_rows + candidate_rows)
    runtime_async_not_ready = (
        scheduler_core_denied
        and preflight_denied
        and matrix_denied
        and all(row["runtimeActivationAllowed"] is False for row in backend_rows)
        and all(row["asyncDefaultAllowed"] is False for row in backend_rows)
    )
    ready_for_contract_review = not errors and scenario_evidence_present and runtime_header_exposes and quality_non_failing

    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready_for_contract_review else "fail",
        "readiness": {
            "readyForContractReview": ready_for_contract_review,
            "readyForRuntimeAsync": False,
            "activationDecision": "denied",
            "fallbackRequired": True,
        },
        "sources": {
            "schedulerCoreContract": repo_relative(SCHEDULER_CORE_CONTRACT),
            "runtimeHeader": repo_relative(RUNTIME_HEADER),
            "scenario": repo_relative(SCENARIO),
            "activationPreflight": repo_relative(ACTIVATION_PREFLIGHT),
            "backendActivationMatrix": repo_relative(BACKEND_ACTIVATION_MATRIX),
            "activationDependencyGraph": repo_relative(ACTIVATION_DEPENDENCY_GRAPH),
            "qualityGateReport": repo_relative(QUALITY_GATE_REPORT),
            "qualityGateManifest": repo_relative(QUALITY_GATE_MANIFEST),
        },
        "checks": {
            "schedulerCoreGeneratedDenied": scheduler_core_denied,
            "runtimeHeaderExposesSchedulerCore": runtime_header_exposes,
            "scenarioLogEvidencePresent": scenario_evidence_present,
            "activationPreflightDenied": preflight_denied,
            "backendActivationMatrixDenied": matrix_denied,
            "dependencyGraphBlocked": dependency_blocked,
            "qualityGateNonFailing": quality_non_failing,
            "runtimeAsyncNotReady": runtime_async_not_ready,
        },
        "counts": {
            "backendRows": len(backend_rows),
            "candidateRows": len(candidate_rows),
            "schedulerStages": len(scheduler_core.get("schedulerStages", [])),
            "scenarioContractRows": len(contracts),
        },
        "backendRows": backend_rows,
        "candidateRows": candidate_rows,
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "asyncSchedulerCoreReadinessReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncSchedulerCoreReadinessReport.$schema must be {SCHEMA_REF}: {report.get('$schema')}")
    if report.get("status") != "pass":
        errors.append(f"asyncSchedulerCoreReadinessReport.status must be pass: {report.get('status')}")
    if report.get("readiness", {}).get("readyForContractReview") is not True:
        errors.append("asyncSchedulerCoreReadinessReport.readyForContractReview must be true")
    if report.get("readiness", {}).get("readyForRuntimeAsync") is not False:
        errors.append("asyncSchedulerCoreReadinessReport.readyForRuntimeAsync must be false")
    for name, value in report.get("checks", {}).items():
        if value is not True:
            errors.append(f"asyncSchedulerCoreReadinessReport.checks.{name} must be true")
    for row in report.get("backendRows", []):
        backend = row.get("backend")
        if row.get("runtimeActivationAllowed") is not False:
            errors.append(f"asyncSchedulerCoreReadinessReport.{backend}.runtimeActivationAllowed must be false")
        if row.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncSchedulerCoreReadinessReport.{backend}.asyncDefaultAllowed must be false")
        if row.get("decision") != "denied":
            errors.append(f"asyncSchedulerCoreReadinessReport.{backend}.decision must be denied")
        if row.get("scenarioEvidencePresent") is not True:
            errors.append(f"asyncSchedulerCoreReadinessReport.{backend}.scenarioEvidencePresent must be true")
    for row in report.get("candidateRows", []):
        candidate = row.get("pass")
        if row.get("fallbackQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreReadinessReport.{candidate}.fallbackQueue must be graphics")
        if row.get("requiredGatesCovered") is not True:
            errors.append(f"asyncSchedulerCoreReadinessReport.{candidate}.requiredGatesCovered must be true")
        if row.get("scenarioEvidencePresent") is not True:
            errors.append(f"asyncSchedulerCoreReadinessReport.{candidate}.scenarioEvidencePresent must be true")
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
        f"- {labels['readyForContractReview']}: `{report['readiness']['readyForContractReview']}`",
        f"- {labels['readyForRuntimeAsync']}: `{report['readiness']['readyForRuntimeAsync']}`",
        f"- {labels['activationDecision']}: `{report['readiness']['activationDecision']}`",
        "",
        f"## {sections['checks']}",
        "",
    ]
    for name, value in report["checks"].items():
        lines.append(f"- `{name}`: `{value}`")
    lines.extend([
        "",
        f"## {sections['backendRows']}",
        "",
        *table_header(tables["backendRows"]),
    ])
    for row in report["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['requiredFallbackQueue']}` | `{row['adapterExecutionQueue']}` | "
            f"`{row['preflightExecutionQueue']}` | `{row['asyncExecutionQueue']}` | "
            f"`{row['runtimeActivationAllowed']}` | `{row['asyncDefaultAllowed']}` | `{row['decision']}` | "
            f"`{row['scenarioEvidencePresent']}` |"
        )
    lines.extend([
        "",
        f"## {sections['candidateRows']}",
        "",
        *table_header(tables["candidateRows"]),
    ])
    for row in report["candidateRows"]:
        lines.append(
            f"| `{row['pass']}` | `{row['requestedQueue']}` | `{row['fallbackQueue']}` | "
            f"`{row['requiredGatesCovered']}` | `{row['scenarioEvidencePresent']}` |"
        )
    if report["errors"]:
        lines.extend(["", f"## {sections['errors']}", ""])
        lines.extend(f"- {error}" for error in report["errors"])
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
    if source == "readiness.readyForContractReview":
        return report["readiness"]["readyForContractReview"]
    if source == "readiness.readyForRuntimeAsync":
        return report["readiness"]["readyForRuntimeAsync"]
    if source == "backendRows.sorted":
        return sorted(row["backend"] for row in report["backendRows"])
    raise ValueError(f"unsupported async scheduler core readiness summary source: {source}")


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
    if errors:
        print(json.dumps({"status": "fail", "errors": errors + report.get("errors", [])}, indent=2))
        return 1
    stale = write_outputs(report, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
