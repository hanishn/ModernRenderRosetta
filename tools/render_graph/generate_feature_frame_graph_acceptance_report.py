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


OUTPUT = ROOT / "build" / "qa" / "feature-frame-graph-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "feature-frame-graph-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "feature-frame-graph-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "feature-frame-graph-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "feature-frame-graph-presentation-policy.schema.json"
FEATURE_ID = "feature-frame-graph"
REQUIRED_GATES = ["frame-graph-validate", "graph-docs-fresh"]
REQUIRED_MILESTONES = ["phase-1-frame-graph-foundation"]
FOUNDATION_REPORT = ROOT / "build" / "qa" / "phase1-frame-graph-foundation-acceptance-report.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"


def gate(status: bool, evidence: str, command: str) -> dict[str, str]:
    return {"status": "pass" if status else "fail", "evidence": evidence, "command": command}


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "featureFrameGraphPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("featureFrameGraphPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("featureFrameGraphPresentationPolicy.cliSummary.fields keys must be unique")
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
        return {
            "id": FEATURE_ID,
            "roadmapStatus": status_for(task_export, FEATURE_ID),
            "readyToAccept": False,
            "acceptanceGates": gates,
            "dependencies": dependencies,
        }, errors
    return {
        "id": FEATURE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "acceptanceGates": [],
        "dependencies": [],
    }, [f"missing roadmap feature: {FEATURE_ID}"]


def accepted_milestones_gate() -> tuple[bool, str, int]:
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    statuses = {milestone_id: status_for(task_export, milestone_id) for milestone_id in REQUIRED_MILESTONES}
    missing = [f"{milestone_id}={status}" for milestone_id, status in statuses.items() if status != "accepted"]
    if missing:
        return False, f"required frame graph milestone status mismatch: {', '.join(missing)}", 0
    return True, f"{len(statuses)} required frame graph milestone(s) are accepted", len(statuses)


def foundation_report_gate() -> tuple[bool, str]:
    if not FOUNDATION_REPORT.exists():
        return False, f"missing foundation acceptance report: {repo_relative(FOUNDATION_REPORT)}"
    report = load_json(FOUNDATION_REPORT)
    ok = (
        report.get("status") == "pass"
        and report.get("milestone", {}).get("id") == "phase-1-frame-graph-foundation"
        and report.get("milestone", {}).get("roadmapStatus") == "accepted"
        and report.get("milestone", {}).get("readyToAccept") is True
        and all(report.get("gates", {}).get(name, {}).get("status") == "pass" for name in (
            "frameGraphValidate",
            "graphDocsFresh",
            "dualPathParity",
            "scenarioEvidence",
            "runtimeContractEvidence",
        ))
    )
    evidence = (
        "foundation report is accepted/ready with frame graph validation, docs, parity, "
        "scenario, and runtime contract evidence"
    )
    return ok, evidence


def roadmap_docs_gate() -> tuple[bool, str]:
    task_backlog = ROOT / "docs" / "roadmap" / "task-backlog.json"
    current_status = ROOT / "docs" / "roadmap" / "current-status.md"
    if not task_backlog.exists() or not current_status.exists():
        return False, "generated roadmap backlog or current status document is missing"
    backlog = load_json(task_backlog)
    tasks = {task.get("id"): task for task in backlog.get("tasks", [])}
    task = tasks.get(FEATURE_ID)
    if not task:
        return False, "generated task backlog is missing feature-frame-graph"
    if task.get("status") != "accepted":
        return False, f"feature-frame-graph generated backlog status is {task.get('status')}"
    if FEATURE_ID not in current_status.read_text(encoding="utf-8"):
        return False, "current status document does not mention feature-frame-graph"
    return True, "generated roadmap backlog/current-status include accepted feature-frame-graph"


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
        and ("generate_phase1_frame_graph_acceptance_report.py" in text or quality_gate_command_configured("generate_phase1_frame_graph_acceptance_report.py"))
        and ("generate_roadmap_docs.py" in text or quality_gate_command_configured("generate_roadmap_docs.py"))
    )
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    feature, feature_errors = feature_record()
    milestones_ok, milestones_evidence, accepted_count = accepted_milestones_gate()
    foundation_ok, foundation_evidence = foundation_report_gate()
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    gates = {
        "roadmapFeature": gate(
            not feature_errors,
            "roadmap feature exists with expected frame graph acceptance gates",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "acceptedMilestones": gate(
            milestones_ok,
            milestones_evidence,
            "python tools/roadmap/generate_roadmap_tasks.py --check",
        ),
        "foundationAcceptance": gate(
            foundation_ok,
            foundation_evidence,
            "python tools/render_graph/generate_phase1_frame_graph_acceptance_report.py --check",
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
            "acceptedMilestones": accepted_count,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/features.json",
            "data/roadmap/task-export.json",
            "docs/roadmap/task-backlog.json",
            "docs/roadmap/current-status.md",
            repo_relative(FOUNDATION_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "featureFrameGraphAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"featureFrameGraphAcceptanceReport.$schema must be {SCHEMA_REF}")
    if report.get("status") == "pass" and report.get("feature", {}).get("readyToAccept") is not True:
        errors.append("featureFrameGraphAcceptanceReport.readyToAccept must be true when status is pass")
    for gate_name in ("roadmapFeature", "acceptedMilestones", "foundationAcceptance", "roadmapDocsFresh", "qualityGate", "reportContract"):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"featureFrameGraphAcceptanceReport.{gate_name} must pass")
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
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported feature frame graph summary source: {source}")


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
