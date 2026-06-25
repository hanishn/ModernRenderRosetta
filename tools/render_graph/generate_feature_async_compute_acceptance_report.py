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


OUTPUT = ROOT / "build" / "qa" / "feature-async-compute-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "feature-async-compute-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "feature-async-compute-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "feature-async-compute-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "feature-async-compute-presentation-policy.schema.json"
FEATURE_ID = "feature-async-compute"
REQUIRED_GATES = ["async-scheduler-validate", "measured-default-policy"]
REQUIRED_DEPENDENCIES = ["feature-frame-graph"]
REQUIRED_MILESTONES = ["phase-1-async-compute-core"]
ASYNC_CORE_REPORT = ROOT / "build" / "qa" / "phase1-async-compute-core-acceptance-report.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "featureAsyncComputePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("featureAsyncComputePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("featureAsyncComputePresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def feature_record() -> tuple[dict[str, Any], list[str]]:
    features = load_json(ROOT / "data" / "roadmap" / "features.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for feature in features.get("features", []):
        if feature.get("id") != FEATURE_ID:
            continue
        gates = feature.get("acceptanceGates", [])
        dependencies = feature.get("dependencies", [])
        errors = []
        if gates != REQUIRED_GATES:
            errors.append(f"{FEATURE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
        if dependencies != REQUIRED_DEPENDENCIES:
            errors.append(f"{FEATURE_ID}.dependencies must be {REQUIRED_DEPENDENCIES}: {dependencies}")
        return {
            "id": FEATURE_ID,
            "roadmapStatus": status_for(task_export, FEATURE_ID),
            "readyToAccept": False,
            "runtimeAsyncEnabled": False,
            "acceptanceGates": gates,
            "dependencies": dependencies,
        }, errors
    return {
        "id": FEATURE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeAsyncEnabled": False,
        "acceptanceGates": [],
        "dependencies": [],
    }, [f"missing roadmap feature: {FEATURE_ID}"]


def accepted_dependencies_gate() -> tuple[bool, str, int]:
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    statuses = {dependency: status_for(task_export, dependency) for dependency in REQUIRED_DEPENDENCIES}
    missing = [f"{dependency}={status}" for dependency, status in statuses.items() if status != "accepted"]
    if missing:
        return False, f"required async compute feature dependency status mismatch: {', '.join(missing)}", 0
    return True, f"{len(statuses)} required async compute feature dependency is accepted", len(statuses)


def accepted_milestones_gate() -> tuple[bool, str, int]:
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    statuses = {milestone_id: status_for(task_export, milestone_id) for milestone_id in REQUIRED_MILESTONES}
    missing = [f"{milestone_id}={status}" for milestone_id, status in statuses.items() if status != "accepted"]
    if missing:
        return False, f"required async compute milestone status mismatch: {', '.join(missing)}", 0
    return True, f"{len(statuses)} required async compute milestone is accepted", len(statuses)


def async_core_acceptance_gate() -> tuple[bool, str, dict[str, Any]]:
    if not ASYNC_CORE_REPORT.exists():
        return False, f"missing async compute core acceptance report: {repo_relative(ASYNC_CORE_REPORT)}", {}
    report = load_json(ASYNC_CORE_REPORT)
    ok = (
        report.get("status") == "pass"
        and report.get("milestone", {}).get("id") == "phase-1-async-compute-core"
        and report.get("milestone", {}).get("roadmapStatus") == "accepted"
        and report.get("milestone", {}).get("readyToAccept") is True
        and report.get("milestone", {}).get("runtimeAsyncEnabled") is False
        and all(report.get("gates", {}).get(name, {}).get("status") == "pass" for name in (
            "asyncSchedulerValidate",
            "singleQueueFallback",
            "measuredDefaultPolicy",
        ))
    )
    evidence = (
        "async compute core report is accepted/ready with scheduler validation, "
        "single-queue fallback, measured-default policy, and runtime async disabled"
    )
    return ok, evidence, report


def scheduler_readiness_gate() -> tuple[bool, str, dict[str, Any]]:
    if not SCHEDULER_CORE_READINESS_REPORT.exists():
        return False, f"missing scheduler readiness report: {repo_relative(SCHEDULER_CORE_READINESS_REPORT)}", {}
    report = load_json(SCHEDULER_CORE_READINESS_REPORT)
    ok = (
        report.get("status") == "pass"
        and report.get("readiness", {}).get("readyForContractReview") is True
        and report.get("readiness", {}).get("readyForRuntimeAsync") is False
        and report.get("readiness", {}).get("activationDecision") == "denied"
        and all(report.get("checks", {}).values())
    )
    evidence = (
        f"{report.get('counts', {}).get('backendRows')} backend row(s), "
        f"{report.get('counts', {}).get('candidateRows')} async candidate row(s), "
        f"readyForRuntimeAsync={report.get('readiness', {}).get('readyForRuntimeAsync')}"
    )
    return ok, evidence, report


def measured_default_gate(readiness: dict[str, Any], invariant: dict[str, Any]) -> tuple[bool, str]:
    backend_rows = readiness.get("backendRows", [])
    invariant_rows = invariant.get("backendRows", [])
    ok = (
        readiness.get("readiness", {}).get("readyForRuntimeAsync") is False
        and readiness.get("readiness", {}).get("fallbackRequired") is True
        and readiness.get("checks", {}).get("runtimeAsyncNotReady") is True
        and invariant.get("invariant", {}).get("effectiveAsyncEnabled") is False
        and invariant.get("invariant", {}).get("effectiveSchedulerMode") == "fallback"
        and all(row.get("asyncDefaultAllowed") is False for row in backend_rows)
        and all(row.get("runtimeActivationAllowed") is False for row in backend_rows)
        and all(row.get("effectiveAsyncEnabled") is False for row in invariant_rows)
    )
    return ok, "measured-default policy keeps runtime async denied with graphics fallback evidence"


def roadmap_docs_gate() -> tuple[bool, str]:
    task_backlog = ROOT / "docs" / "roadmap" / "task-backlog.json"
    current_status = ROOT / "docs" / "roadmap" / "current-status.md"
    if not task_backlog.exists() or not current_status.exists():
        return False, "generated roadmap backlog or current status document is missing"
    backlog = load_json(task_backlog)
    tasks = {task.get("id"): task for task in backlog.get("tasks", [])}
    task = tasks.get(FEATURE_ID)
    if not task:
        return False, "generated task backlog is missing feature-async-compute"
    if task.get("status") != "accepted":
        return False, f"feature-async-compute generated backlog status is {task.get('status')}"
    if FEATURE_ID not in current_status.read_text(encoding="utf-8"):
        return False, "current status document does not mention feature-async-compute"
    return True, "generated roadmap backlog/current-status include accepted feature-async-compute"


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
    required = [
        "generate_phase1_async_compute_core_acceptance_report.py",
        "generate_async_scheduler_core_readiness_report.py",
        "check_async_activation_invariants.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = (
        quality_gate_allows_acceptance_refresh(report, manifest)
        and all(name in text or quality_gate_command_configured(name) for name in required)
    )
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    feature, feature_errors = feature_record()
    dependencies_ok, dependencies_evidence, accepted_dependencies = accepted_dependencies_gate()
    milestones_ok, milestones_evidence, accepted_milestones = accepted_milestones_gate()
    async_core_ok, async_core_evidence, _async_core_report = async_core_acceptance_gate()
    scheduler_ok, scheduler_evidence, scheduler_report = scheduler_readiness_gate()
    invariant_report = load_json(ASYNC_ACTIVATION_INVARIANT_REPORT) if ASYNC_ACTIVATION_INVARIANT_REPORT.exists() else {}
    measured_ok, measured_evidence = measured_default_gate(scheduler_report, invariant_report)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()

    gates = {
        "roadmapFeature": gate(
            not feature_errors,
            "roadmap feature exists with expected async compute acceptance gates and dependency",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "acceptedDependencies": gate(
            dependencies_ok,
            dependencies_evidence,
            "python tools/roadmap/generate_roadmap_tasks.py --check",
        ),
        "acceptedMilestones": gate(
            milestones_ok,
            milestones_evidence,
            "python tools/roadmap/generate_roadmap_tasks.py --check",
        ),
        "asyncComputeCoreAcceptance": gate(
            async_core_ok,
            async_core_evidence,
            "python tools/render_graph/generate_phase1_async_compute_core_acceptance_report.py --check",
        ),
        "asyncSchedulerValidate": gate(
            scheduler_ok,
            scheduler_evidence,
            "python tools/render_graph/generate_async_scheduler_core_readiness_report.py --check",
        ),
        "measuredDefaultPolicy": gate(
            measured_ok,
            measured_evidence,
            "python tools/render_graph/check_async_activation_invariants.py",
        ),
        "roadmapDocsFresh": gate(
            roadmap_docs_ok,
            roadmap_docs_evidence,
            "python tools/roadmap/generate_roadmap_docs.py --check",
        ),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(quality_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*feature_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    feature["readyToAccept"] = ready
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "feature": feature,
        "gates": gates,
        "counts": {
            "acceptedDependencies": accepted_dependencies,
            "acceptedMilestones": accepted_milestones,
            "backendRows": scheduler_report.get("counts", {}).get("backendRows", 0),
            "candidateRows": scheduler_report.get("counts", {}).get("candidateRows", 0),
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/features.json",
            "data/roadmap/task-export.json",
            "docs/roadmap/task-backlog.json",
            "docs/roadmap/current-status.md",
            repo_relative(ASYNC_CORE_REPORT),
            repo_relative(SCHEDULER_CORE_READINESS_REPORT),
            repo_relative(ASYNC_ACTIVATION_INVARIANT_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "featureAsyncComputeAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"featureAsyncComputeAcceptanceReport.$schema must be {SCHEMA_REF}")
    if report.get("status") == "pass" and report.get("feature", {}).get("readyToAccept") is not True:
        errors.append("featureAsyncComputeAcceptanceReport.readyToAccept must be true when status is pass")
    if report.get("feature", {}).get("runtimeAsyncEnabled") is not False:
        errors.append("featureAsyncComputeAcceptanceReport.runtimeAsyncEnabled must remain false")
    for gate_name in (
        "roadmapFeature",
        "acceptedDependencies",
        "acceptedMilestones",
        "asyncComputeCoreAcceptance",
        "asyncSchedulerValidate",
        "measuredDefaultPolicy",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"featureAsyncComputeAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['feature']}: `{report['feature']['id']}`",
        f"- {labels['roadmapStatus']}: `{report['feature']['roadmapStatus']}`",
        f"- {labels['readyToAccept']}: `{report['feature']['readyToAccept']}`",
        f"- {labels['runtimeAsyncEnabled']}: `{report['feature']['runtimeAsyncEnabled']}`",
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
    if source == "feature.readyToAccept":
        return report["feature"]["readyToAccept"]
    if source == "feature.runtimeAsyncEnabled":
        return report["feature"]["runtimeAsyncEnabled"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported feature async compute summary source: {source}")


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
