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
    from tools.render_graph.generate_render_graph_docs import generated_outputs
    from tools.render_graph.render_graph_common import (
        active_quality_gate_evidence,
        DEFAULT_MANIFEST,
        ROOT,
        load_json,
        load_render_graphs,
        quality_gate_allows_acceptance_refresh,
        repo_relative,
    )
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .generate_render_graph_docs import generated_outputs
    from .render_graph_common import (
        active_quality_gate_evidence,
        DEFAULT_MANIFEST,
        ROOT,
        load_json,
        load_render_graphs,
        quality_gate_allows_acceptance_refresh,
        repo_relative,
    )
    from .validate_render_graph import validate


OUTPUT = ROOT / "build" / "qa" / "phase1-frame-graph-foundation-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase1-frame-graph-foundation-acceptance-report.md"
SCHEMA_PATH = Path("schemas") / "qa" / "phase1-frame-graph-foundation-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase1-frame-graph-foundation-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase1-frame-graph-foundation-presentation-policy.schema.json"
MILESTONE_ID = "phase-1-frame-graph-foundation"
REQUIRED_GATES = ["frame-graph-validate", "graph-docs-fresh", "dual-path-parity"]
PARITY = ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json"
SCENARIO_EVIDENCE = ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-scenario-evidence.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"
SCENARIO_RUN_ROOT = ROOT / "build" / "scenario-runs"


def gate(status: bool, evidence: str, command: str) -> dict[str, str]:
    return {"status": "pass" if status else "fail", "evidence": evidence, "command": command}


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase1FrameGraphFoundationPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase1FrameGraphFoundationPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase1FrameGraphFoundationPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") == MILESTONE_ID:
                roadmap_status = task_export.get("taskExport", {}).get("statusOverrides", {}).get(
                    MILESTONE_ID,
                    task_export.get("taskExport", {}).get("defaultStatus", "unknown"),
                )
                gates = milestone.get("acceptanceGates", [])
                errors = []
                if gates != REQUIRED_GATES:
                    errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
                return {
                    "id": MILESTONE_ID,
                    "roadmapStatus": roadmap_status,
                    "readyToAccept": False,
                    "acceptanceGates": gates,
                }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def docs_are_fresh(data: dict[str, Any]) -> tuple[bool, str]:
    stale: list[str] = []
    for path, content in generated_outputs(data).items():
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            stale.append(repo_relative(path))
    if stale:
        return False, f"stale generated docs: {', '.join(stale)}"
    return True, "generated render-graph docs match generator output"


def parity_gate() -> tuple[bool, str, int]:
    parity = load_json(PARITY)
    mappings = parity.get("mappings", [])
    missing = [
        f"{mapping.get('frameGraphPass')}->{mapping.get('renderGraphPass')}"
        for mapping in mappings
        if not all(mapping.get("gateCoverage", {}).get(gate) is True for gate in REQUIRED_GATES if gate != "graph-docs-fresh")
    ]
    if missing:
        return False, f"missing parity coverage: {', '.join(missing)}", len(mappings)
    return True, f"{len(mappings)} frame graph mapping(s) cover required parity gates", len(mappings)


def scenario_evidence_gate() -> tuple[bool, str, int]:
    evidence = load_json(SCENARIO_EVIDENCE)
    if evidence.get("status") != "pass":
        return False, f"scenario evidence status is {evidence.get('status')}", 0
    scenario_count = evidence.get("scenarioEvidence", {}).get("scenarioCount", 0)
    mappings = evidence.get("scenarioEvidence", {}).get("mappings", [])
    missing = []
    for mapping in mappings:
        sources = mapping.get("evidence", {})
        if not sources.get("frameGraphEvents") or not sources.get("pipelineEvents") or not sources.get("artifactContracts"):
            missing.append(f"{mapping.get('frameGraphPass')}->{mapping.get('renderGraphPass')}")
    if missing:
        return False, f"missing scenario evidence: {', '.join(missing)}", scenario_count
    return True, f"{scenario_count} scenario definition(s) provide frame graph, pipeline, and artifact evidence", scenario_count


def runtime_contract_gate() -> tuple[bool, str, int]:
    reports = sorted(SCENARIO_RUN_ROOT.glob("*/scenario-report.json")) if SCENARIO_RUN_ROOT.exists() else []
    passing_reports = 0
    for report_path in reports:
        report = load_json(report_path)
        if report.get("status") != "pass":
            continue
        count = report.get("logContract", {}).get("contextCounts", {}).get("renderGraphContract", 0)
        text = report_path.read_text(encoding="utf-8")
        if count and '"selfCheckPassed": true' in text and '"asyncActivationDependencyGraphPath"' in text:
            passing_reports += 1
    if passing_reports == 0:
        return False, "no passing scenario report contains renderGraphContract self-check and dependency graph evidence", 0
    return True, f"{passing_reports} passing scenario report(s) contain runtime renderGraphContract self-check evidence", passing_reports


def quality_gate() -> tuple[bool, str]:
    active_gate = active_quality_gate_evidence()
    if active_gate:
        return active_gate[0], active_gate[1]
    if not QUALITY_GATE_REPORT.exists() or not QUALITY_GATE_MANIFEST.exists():
        active_gate = active_quality_gate_evidence()
        if active_gate:
            return active_gate[0], active_gate[1]
        return False, "quality gate report or run manifest is missing"
    report = load_json(QUALITY_GATE_REPORT)
    manifest = load_json(QUALITY_GATE_MANIFEST)
    artifact_status = report.get("artifactValidation", {}).get("status")
    manifest_status = manifest.get("status")
    if "tools/render_graph/validate_render_graph.py" not in QUALITY_GATE_REPORT.read_text(encoding="utf-8"):
        return False, "quality gate report does not include render graph validation command evidence"
    if not quality_gate_allows_acceptance_refresh(report, manifest) or (
        artifact_status == "fail" and not quality_gate_allows_acceptance_refresh(report, manifest)
    ):
        return False, (
            f"quality gate status={report.get('status')} artifactValidation={artifact_status} "
            f"manifest={manifest_status}"
        )
    return True, "quality gate report and run manifest are non-failing evidence"


def build_report() -> dict[str, Any]:
    data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
    graph_errors = [*load_errors, *validate(data)]
    milestone, milestone_errors = milestone_record()
    docs_fresh, docs_evidence = docs_are_fresh(data) if not graph_errors else (False, "render graph data failed validation")
    parity_ok, parity_evidence, parity_count = parity_gate()
    scenario_ok, scenario_evidence, scenario_count = scenario_evidence_gate()
    runtime_ok, runtime_evidence, runtime_count = runtime_contract_gate()
    quality_ok, quality_evidence = quality_gate()
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists with expected acceptance gates", "python tools/roadmap/validate_roadmap.py"),
        "frameGraphValidate": gate(not graph_errors, "render graph validation returned no errors", "python tools/render_graph/validate_render_graph.py"),
        "graphDocsFresh": gate(docs_fresh, docs_evidence, "python tools/render_graph/generate_render_graph_docs.py --check"),
        "dualPathParity": gate(parity_ok, parity_evidence, "python tools/render_graph/generate_frame_graph_parity.py --check"),
        "scenarioEvidence": gate(scenario_ok, scenario_evidence, "python tools/render_graph/validate_frame_graph_scenario_evidence.py --check"),
        "runtimeContractEvidence": gate(runtime_ok, runtime_evidence, "python tools/run_scenarios.py --suite normal --no-build"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(quality_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors, *graph_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "parityMappings": parity_count,
            "scenarioCount": scenario_count,
            "runtimeContractScenarioReports": runtime_count,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            "docs/render-graph/bootstrap-frame-graph-parity.json",
            "docs/render-graph/bootstrap-frame-graph-scenario-evidence.json",
            "build/quality-gate/quality-gate-report.json",
            "build/qa/quality-gate-run-manifest.json",
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / SCHEMA_PATH), "phase1FrameGraphFoundationAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase1FrameGraphFoundationAcceptanceReport.$schema must be {SCHEMA_REF}")
    if report.get("status") == "pass" and report.get("milestone", {}).get("readyToAccept") is not True:
        errors.append("phase1FrameGraphFoundationAcceptanceReport.readyToAccept must be true when status is pass")
    for gate_name in ("frameGraphValidate", "graphDocsFresh", "dualPathParity", "scenarioEvidence", "runtimeContractEvidence"):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase1FrameGraphFoundationAcceptanceReport.{gate_name} must pass")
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
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 1 frame graph summary source: {source}")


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
