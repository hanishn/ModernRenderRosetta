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
    from tools.render_graph.render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_command_configured, quality_gate_evidence_step_count, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_command_configured, quality_gate_evidence_step_count, repo_relative


OUTPUT = ROOT / "build" / "qa" / "phase1-async-compute-core-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase1-async-compute-core-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase1-async-compute-core-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase1-async-compute-core-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase1-async-compute-core-presentation-policy.schema.json"
MILESTONE_ID = "phase-1-async-compute-core"
REQUIRED_GATES = ["async-scheduler-validate", "single-queue-fallback", "measured-default-policy"]
SCHEDULER_CORE_READINESS_REPORT = ROOT / "build" / "qa" / "async-scheduler-core-readiness-report.json"
ASYNC_ACTIVATION_INVARIANT_REPORT = ROOT / "build" / "qa" / "async-activation-invariant-report.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"


def gate(status: bool, evidence: str, command: str) -> dict[str, str]:
    return {"status": "pass" if status else "fail", "evidence": evidence, "command": command}


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase1AsyncComputeCorePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase1AsyncComputeCorePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase1AsyncComputeCorePresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") != MILESTONE_ID:
                continue
            roadmap_status = task_export.get("taskExport", {}).get("statusOverrides", {}).get(
                MILESTONE_ID,
                task_export.get("taskExport", {}).get("defaultStatus", "unknown"),
            )
            gates = milestone.get("acceptanceGates", [])
            errors = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            dependency_status = task_export.get("taskExport", {}).get("statusOverrides", {}).get(
                "phase-1-frame-graph-foundation",
                task_export.get("taskExport", {}).get("defaultStatus", "unknown"),
            )
            if dependency_status != "accepted":
                errors.append("phase-1-frame-graph-foundation dependency must be accepted")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimeAsyncEnabled": False,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeAsyncEnabled": False,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def scheduler_readiness_gate() -> tuple[bool, str, dict[str, Any]]:
    report = load_json(SCHEDULER_CORE_READINESS_REPORT)
    ok = (
        report.get("status") == "pass"
        and report.get("readiness", {}).get("readyForContractReview") is True
        and report.get("readiness", {}).get("readyForRuntimeAsync") is False
        and all(report.get("checks", {}).values())
    )
    evidence = (
        f"{report.get('counts', {}).get('backendRows')} backend row(s), "
        f"{report.get('counts', {}).get('candidateRows')} async candidate row(s), "
        f"readyForRuntimeAsync={report.get('readiness', {}).get('readyForRuntimeAsync')}"
    )
    return ok, evidence, report


def fallback_gate(readiness: dict[str, Any], invariant: dict[str, Any]) -> tuple[bool, str]:
    backend_rows = readiness.get("backendRows", [])
    invariant_rows = invariant.get("backendRows", [])
    ok = (
        readiness.get("readiness", {}).get("fallbackRequired") is True
        and all(row.get("requiredFallbackQueue") == "graphics" for row in backend_rows)
        and all(row.get("runtimeActivationAllowed") is False for row in backend_rows)
        and all(row.get("effectiveSchedulerMode") == "fallback" for row in invariant_rows)
        and all(row.get("effectiveAsyncEnabled") is False for row in invariant_rows)
    )
    return ok, f"{len(backend_rows)} scheduler rows require graphics fallback; runtime async remains disabled"


def measured_default_gate(readiness: dict[str, Any]) -> tuple[bool, str]:
    ok = (
        readiness.get("readiness", {}).get("readyForRuntimeAsync") is False
        and readiness.get("checks", {}).get("runtimeAsyncNotReady") is True
        and all(row.get("asyncDefaultAllowed") is False for row in readiness.get("backendRows", []))
    )
    return ok, "measured-default policy denies async defaults until measured backend evidence exists"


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
    text = QUALITY_GATE_REPORT.read_text(encoding="utf-8")
    step_count = quality_gate_evidence_step_count(report)
    ok = (
        quality_gate_allows_acceptance_refresh(report, manifest)
        and ("generate_async_scheduler_core_readiness_report.py" in text or quality_gate_command_configured("generate_async_scheduler_core_readiness_report.py"))
        and ("check_async_activation_invariants.py" in text or quality_gate_command_configured("check_async_activation_invariants.py"))
    )
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    scheduler_ok, scheduler_evidence, scheduler_report = scheduler_readiness_gate()
    invariant_report = load_json(ASYNC_ACTIVATION_INVARIANT_REPORT)
    fallback_ok, fallback_evidence = fallback_gate(scheduler_report, invariant_report)
    measured_ok, measured_evidence = measured_default_gate(scheduler_report)
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok

    gates = {
        "roadmapMilestone": gate(
            not milestone_errors,
            "roadmap milestone exists, dependency is accepted, and acceptance gates match async compute core",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "asyncSchedulerValidate": gate(
            scheduler_ok,
            scheduler_evidence,
            "python tools/render_graph/generate_async_scheduler_core_readiness_report.py --check",
        ),
        "singleQueueFallback": gate(
            fallback_ok,
            fallback_evidence,
            "python tools/render_graph/check_async_activation_invariants.py",
        ),
        "measuredDefaultPolicy": gate(
            measured_ok,
            measured_evidence,
            "python tools/render_graph/generate_async_scheduler_core_readiness_report.py --check",
        ),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "backendRows": scheduler_report.get("counts", {}).get("backendRows", 0),
            "candidateRows": scheduler_report.get("counts", {}).get("candidateRows", 0),
            "schedulerStages": scheduler_report.get("counts", {}).get("schedulerStages", 0),
            "scenarioContractRows": scheduler_report.get("counts", {}).get("scenarioContractRows", 0),
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(SCHEDULER_CORE_READINESS_REPORT),
            repo_relative(ASYNC_ACTIVATION_INVARIANT_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase1AsyncComputeCoreAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase1AsyncComputeCoreAcceptanceReport.$schema must be {SCHEMA_REF}")
    if report.get("status") == "pass" and report.get("milestone", {}).get("readyToAccept") is not True:
        errors.append("phase1AsyncComputeCoreAcceptanceReport.readyToAccept must be true when status is pass")
    if report.get("milestone", {}).get("runtimeAsyncEnabled") is not False:
        errors.append("phase1AsyncComputeCoreAcceptanceReport.runtimeAsyncEnabled must remain false")
    for gate_name in ("asyncSchedulerValidate", "singleQueueFallback", "measuredDefaultPolicy", "qualityGate", "reportContract"):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase1AsyncComputeCoreAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeAsyncEnabled']}: `{report['milestone']['runtimeAsyncEnabled']}`",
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
    if source == "milestone.runtimeAsyncEnabled":
        return report["milestone"]["runtimeAsyncEnabled"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 1 async summary source: {source}")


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
