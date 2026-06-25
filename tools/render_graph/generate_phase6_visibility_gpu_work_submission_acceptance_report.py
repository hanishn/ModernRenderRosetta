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


OUTPUT = ROOT / "build" / "qa" / "phase6-visibility-gpu-work-submission-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase6-visibility-gpu-work-submission-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase6-visibility-gpu-work-submission-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase6-visibility-gpu-work-submission-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase6-visibility-gpu-work-submission-presentation-policy.schema.json"
MILESTONE_ID = "phase-6-visibility-gpu-work-submission"
ACCEPTED_DEPENDENCY = "phase-5-content-pipeline-foundation"
REQUIRED_GATES = ["visibility-correctness", "gpu-work-telemetry"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json"
FIXTURE_REPORT = ROOT / "docs" / "render-graph" / "visibility-correctness-fixtures.json"
TELEMETRY_REPORT = ROOT / "docs" / "render-graph" / "gpu-work-telemetry-manifest.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase6VisibilityGpuWorkSubmissionPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase6VisibilityGpuWorkSubmissionPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase6VisibilityGpuWorkSubmissionPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") != MILESTONE_ID:
                continue
            roadmap_status = _status_for(task_export, MILESTONE_ID)
            dependency_status = _status_for(task_export, ACCEPTED_DEPENDENCY)
            gates = milestone.get("acceptanceGates", [])
            errors: list[str] = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            if roadmap_status != "accepted":
                errors.append(f"{MILESTONE_ID} roadmap status must be accepted")
            if dependency_status != "accepted":
                errors.append(f"{ACCEPTED_DEPENDENCY} dependency must be accepted")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimeVisibilityBehaviorChanged": False,
                "runtimeSubmissionBehaviorChanged": False,
                "runtimeTelemetryBehaviorChanged": False,
                "runtimeReadyVisibilityCategories": 0,
                "runtimeReadySubmissionWorkItems": 0,
                "runtimeReadyTelemetryRows": 0,
                "runtimeReadyInventoryBackends": 0,
                "runtimeReadyFixtureRows": 0,
                "runtimeReadyFixtureBackends": 0,
                "runtimeReadyTelemetryMetricRows": 0,
                "runtimeReadyTelemetryBackends": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeVisibilityBehaviorChanged": False,
        "runtimeSubmissionBehaviorChanged": False,
        "runtimeTelemetryBehaviorChanged": False,
        "runtimeReadyVisibilityCategories": 0,
        "runtimeReadySubmissionWorkItems": 0,
        "runtimeReadyTelemetryRows": 0,
        "runtimeReadyInventoryBackends": 0,
        "runtimeReadyFixtureRows": 0,
        "runtimeReadyFixtureBackends": 0,
        "runtimeReadyTelemetryMetricRows": 0,
        "runtimeReadyTelemetryBackends": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def inventory_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendParityRows", [])
    ok = (
        counts.get("visibilityCategories") == 5
        and counts.get("submissionWorkItems") == 5
        and counts.get("telemetryRows") == 5
        and counts.get("backendParityRows") == 3
        and counts.get("webgpuCompatibleVisibilityCategories") == counts.get("visibilityCategories")
        and counts.get("telemetryRequiredSubmissionWorkItems") == counts.get("submissionWorkItems")
        and counts.get("webgpuCompatibleTelemetryRows") == counts.get("telemetryRows")
        and counts.get("runtimeReadyVisibilityCategories") == 0
        and counts.get("runtimeReadySubmissionWorkItems") == 0
        and counts.get("runtimeReadyTelemetryRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeVisibilityBehaviorChanged") is False
        and policy.get("runtimeSubmissionBehaviorChanged") is False
        and policy.get("dataDrivenVisibilityRequired") is True
        and policy.get("gpuWorkTelemetryRequired") is True
        and policy.get("backendParityRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
    )
    return ok, f"{counts.get('visibilityCategories')} visibility categor(ies), {counts.get('submissionWorkItems')} submission item(s), {counts.get('telemetryRows')} telemetry row(s)"


def fixture_gate(report: dict[str, Any], inventory: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendParityRows", [])
    ok = (
        counts.get("fixtureRows") == inventory.get("counts", {}).get("visibilityCategories")
        and counts.get("visibilityCategoriesCovered") == inventory.get("counts", {}).get("visibilityCategories")
        and counts.get("backendParityRows") == 3
        and counts.get("deterministicFixtureRows") == counts.get("fixtureRows")
        and counts.get("runtimeReadyFixtureRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeVisibilityBehaviorChanged") is False
        and policy.get("fixturesAreRuntimeAuthoritative") is False
        and policy.get("deterministicFixturesRequired") is True
        and policy.get("backendParityRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
    )
    return ok, f"{counts.get('fixtureRows')} fixture row(s), {counts.get('visibilityCategoriesCovered')} visibility categor(ies) covered"


def telemetry_gate(report: dict[str, Any], inventory: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendTelemetryRows", [])
    ok = (
        counts.get("telemetryMetricRows") == inventory.get("counts", {}).get("telemetryRows")
        and counts.get("inventoryTelemetryRowsCovered") == inventory.get("counts", {}).get("telemetryRows")
        and counts.get("backendTelemetryRows") == 3
        and counts.get("fallbackMetricRows") == counts.get("telemetryMetricRows")
        and counts.get("fallbackBackendRows") == counts.get("backendTelemetryRows")
        and counts.get("runtimeReadyMetricRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeTelemetryBehaviorChanged") is False
        and policy.get("telemetryRowsAreRuntimeAuthoritative") is False
        and policy.get("cpuTimingRequired") is True
        and policy.get("gpuTimingRequiredWhenAvailable") is True
        and policy.get("drawAndInstanceCountsRequired") is True
        and policy.get("backendFallbackRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
    )
    return ok, f"{counts.get('telemetryMetricRows')} metric row(s), {counts.get('backendTelemetryRows')} backend row(s), {counts.get('fallbackMetricRows')} metric fallback(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = task.get("status") == "accepted" and f"`{MILESTONE_ID}` Visibility and GPU work submission" in current_status and "## Accepted" in current_status
    return ok, f"roadmap docs keep {MILESTONE_ID} status at {task.get('status', 'missing')}"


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
        "generate_visibility_gpu_work_submission_inventory.py",
        "generate_visibility_correctness_fixtures.py",
        "generate_gpu_work_telemetry_manifest.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and quality_gate_commands_available(QUALITY_GATE_REPORT, required)
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    inventory = load_json(INVENTORY_REPORT)
    fixtures = load_json(FIXTURE_REPORT)
    telemetry = load_json(TELEMETRY_REPORT)
    inventory_ok, inventory_evidence = inventory_gate(inventory)
    fixtures_ok, fixtures_evidence = fixture_gate(fixtures, inventory)
    telemetry_ok, telemetry_evidence = telemetry_gate(telemetry, inventory)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    inventory_counts = inventory.get("counts", {})
    fixture_counts = fixtures.get("counts", {})
    telemetry_counts = telemetry.get("counts", {})
    runtime_ready_visibility_categories = int(inventory_counts.get("runtimeReadyVisibilityCategories", 0))
    runtime_ready_submission_work_items = int(inventory_counts.get("runtimeReadySubmissionWorkItems", 0))
    runtime_ready_telemetry_rows = int(inventory_counts.get("runtimeReadyTelemetryRows", 0))
    runtime_ready_inventory_backends = int(inventory_counts.get("runtimeReadyBackends", 0))
    runtime_ready_fixture_rows = int(fixture_counts.get("runtimeReadyFixtureRows", 0))
    runtime_ready_fixture_backends = int(fixture_counts.get("runtimeReadyBackends", 0))
    runtime_ready_telemetry_metric_rows = int(telemetry_counts.get("runtimeReadyMetricRows", 0))
    runtime_ready_telemetry_backends = int(telemetry_counts.get("runtimeReadyBackends", 0))
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, is accepted, Phase 5 dependency is accepted, and acceptance gates match Phase 6", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, f"{ACCEPTED_DEPENDENCY} is accepted before Phase 6 acceptance", "python tools/roadmap/validate_roadmap.py"),
        "visibilityGpuWorkSubmissionInventory": gate(inventory_ok, inventory_evidence, "python tools/render_graph/generate_visibility_gpu_work_submission_inventory.py --check"),
        "visibilityCorrectnessFixtures": gate(fixtures_ok, fixtures_evidence, "python tools/render_graph/generate_visibility_correctness_fixtures.py --check"),
        "gpuWorkTelemetryManifest": gate(telemetry_ok, telemetry_evidence, "python tools/render_graph/generate_gpu_work_telemetry_manifest.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeReadyVisibilityCategories"] = runtime_ready_visibility_categories
    milestone["runtimeReadySubmissionWorkItems"] = runtime_ready_submission_work_items
    milestone["runtimeReadyTelemetryRows"] = runtime_ready_telemetry_rows
    milestone["runtimeReadyInventoryBackends"] = runtime_ready_inventory_backends
    milestone["runtimeReadyFixtureRows"] = runtime_ready_fixture_rows
    milestone["runtimeReadyFixtureBackends"] = runtime_ready_fixture_backends
    milestone["runtimeReadyTelemetryMetricRows"] = runtime_ready_telemetry_metric_rows
    milestone["runtimeReadyTelemetryBackends"] = runtime_ready_telemetry_backends
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "visibilityCategories": inventory_counts.get("visibilityCategories", 0),
            "submissionWorkItems": inventory_counts.get("submissionWorkItems", 0),
            "inventoryTelemetryRows": inventory_counts.get("telemetryRows", 0),
            "inventoryBackendParityRows": inventory_counts.get("backendParityRows", 0),
            "fixtureRows": fixture_counts.get("fixtureRows", 0),
            "fixtureBackends": fixture_counts.get("backendParityRows", 0),
            "telemetryMetricRows": telemetry_counts.get("telemetryMetricRows", 0),
            "telemetryBackends": telemetry_counts.get("backendTelemetryRows", 0),
            "fallbackMetricRows": telemetry_counts.get("fallbackMetricRows", 0),
            "fallbackBackendRows": telemetry_counts.get("fallbackBackendRows", 0),
            "runtimeReadyVisibilityCategories": runtime_ready_visibility_categories,
            "runtimeReadySubmissionWorkItems": runtime_ready_submission_work_items,
            "runtimeReadyTelemetryRows": runtime_ready_telemetry_rows,
            "runtimeReadyInventoryBackends": runtime_ready_inventory_backends,
            "runtimeReadyFixtureRows": runtime_ready_fixture_rows,
            "runtimeReadyFixtureBackends": runtime_ready_fixture_backends,
            "runtimeReadyTelemetryMetricRows": runtime_ready_telemetry_metric_rows,
            "runtimeReadyTelemetryBackends": runtime_ready_telemetry_backends,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(INVENTORY_REPORT),
            repo_relative(FIXTURE_REPORT),
            repo_relative(TELEMETRY_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase6VisibilityGpuWorkSubmissionAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase6VisibilityGpuWorkSubmissionAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase6VisibilityGpuWorkSubmissionAcceptanceReport.readyToAccept must be true when status is pass")
    for key in (
        "runtimeVisibilityBehaviorChanged",
        "runtimeSubmissionBehaviorChanged",
        "runtimeTelemetryBehaviorChanged",
        "runtimeReadyVisibilityCategories",
        "runtimeReadySubmissionWorkItems",
        "runtimeReadyTelemetryRows",
        "runtimeReadyInventoryBackends",
        "runtimeReadyFixtureRows",
        "runtimeReadyFixtureBackends",
        "runtimeReadyTelemetryMetricRows",
        "runtimeReadyTelemetryBackends",
    ):
        expected = False if key.endswith("BehaviorChanged") else 0
        if milestone.get(key) != expected:
            errors.append(f"phase6VisibilityGpuWorkSubmissionAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "visibilityGpuWorkSubmissionInventory",
        "visibilityCorrectnessFixtures",
        "gpuWorkTelemetryManifest",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase6VisibilityGpuWorkSubmissionAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeVisibilityBehaviorChanged']}: `{report['milestone']['runtimeVisibilityBehaviorChanged']}`",
        f"- {labels['runtimeSubmissionBehaviorChanged']}: `{report['milestone']['runtimeSubmissionBehaviorChanged']}`",
        f"- {labels['runtimeTelemetryBehaviorChanged']}: `{report['milestone']['runtimeTelemetryBehaviorChanged']}`",
        f"- {labels['runtimeReadyTelemetryBackends']}: `{report['milestone']['runtimeReadyTelemetryBackends']}`",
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
    if source == "milestone.runtimeVisibilityBehaviorChanged":
        return report["milestone"]["runtimeVisibilityBehaviorChanged"]
    if source == "milestone.runtimeSubmissionBehaviorChanged":
        return report["milestone"]["runtimeSubmissionBehaviorChanged"]
    if source == "milestone.runtimeTelemetryBehaviorChanged":
        return report["milestone"]["runtimeTelemetryBehaviorChanged"]
    if source == "milestone.runtimeReadyVisibilityCategories":
        return report["milestone"]["runtimeReadyVisibilityCategories"]
    if source == "milestone.runtimeReadySubmissionWorkItems":
        return report["milestone"]["runtimeReadySubmissionWorkItems"]
    if source == "milestone.runtimeReadyTelemetryRows":
        return report["milestone"]["runtimeReadyTelemetryRows"]
    if source == "milestone.runtimeReadyInventoryBackends":
        return report["milestone"]["runtimeReadyInventoryBackends"]
    if source == "milestone.runtimeReadyFixtureRows":
        return report["milestone"]["runtimeReadyFixtureRows"]
    if source == "milestone.runtimeReadyFixtureBackends":
        return report["milestone"]["runtimeReadyFixtureBackends"]
    if source == "milestone.runtimeReadyTelemetryMetricRows":
        return report["milestone"]["runtimeReadyTelemetryMetricRows"]
    if source == "milestone.runtimeReadyTelemetryBackends":
        return report["milestone"]["runtimeReadyTelemetryBackends"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 6 summary source: {source}")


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
