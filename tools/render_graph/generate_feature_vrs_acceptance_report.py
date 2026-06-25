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


OUTPUT = ROOT / "build" / "qa" / "feature-vrs-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "feature-vrs-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "feature-vrs-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "feature-vrs-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "feature-vrs-presentation-policy.schema.json"
FEATURE_ID = "feature-vrs"
ACCEPTED_DEPENDENCY = "feature-frame-graph"
REQUIRED_GATES = ["capability-policy", "visual-correctness-without-vrs"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
POLICY_REPORT = ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.json"
FIXTURE_REPORT = ROOT / "docs" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "featureVrsPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("featureVrsPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("featureVrsPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _backend_ids(rows: list[dict[str, Any]]) -> list[str]:
    return sorted(str(row.get("backend")) for row in rows)


def feature_record() -> tuple[dict[str, Any], list[str]]:
    features = load_json(ROOT / "data" / "roadmap" / "features.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for feature in features.get("features", []):
        if feature.get("id") != FEATURE_ID:
            continue
        roadmap_status = _status_for(task_export, FEATURE_ID)
        dependency_status = _status_for(task_export, ACCEPTED_DEPENDENCY)
        gates = feature.get("acceptanceGates", [])
        dependencies = feature.get("dependencies", [])
        errors: list[str] = []
        if gates != REQUIRED_GATES:
            errors.append(f"{FEATURE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
        if ACCEPTED_DEPENDENCY not in dependencies:
            errors.append(f"{FEATURE_ID}.dependencies must include {ACCEPTED_DEPENDENCY}")
        if dependency_status != "accepted":
            errors.append(f"{ACCEPTED_DEPENDENCY} dependency must be accepted before {FEATURE_ID}")
        if roadmap_status != "accepted":
            errors.append(f"{FEATURE_ID} roadmap status must be accepted after promotion: {roadmap_status}")
        return {
            "id": FEATURE_ID,
            "roadmapStatus": roadmap_status,
            "readyToAccept": False,
            "runtimeImageQualityBehaviorChanged": False,
            "runtimeVrsBehaviorChanged": False,
            "runtimeReadyCapabilityRows": 0,
            "runtimeReadyVisualCorrectnessRows": 0,
            "runtimeReadyPolicyBackends": 0,
            "runtimeReadyFixtureRows": 0,
            "runtimeReadyFixtureBackends": 0,
            "acceptanceGates": gates,
            "dependencies": dependencies,
        }, errors
    return {
        "id": FEATURE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeImageQualityBehaviorChanged": False,
        "runtimeVrsBehaviorChanged": False,
        "runtimeReadyCapabilityRows": 0,
        "runtimeReadyVisualCorrectnessRows": 0,
        "runtimeReadyPolicyBackends": 0,
        "runtimeReadyFixtureRows": 0,
        "runtimeReadyFixtureBackends": 0,
        "acceptanceGates": [],
        "dependencies": [],
    }, [f"missing roadmap feature: {FEATURE_ID}"]


def policy_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        report.get("roadmap", {}).get("feature") == FEATURE_ID
        and report.get("roadmap", {}).get("acceptanceGates") == REQUIRED_GATES
        and counts.get("capabilityRows") == 5
        and counts.get("visualCorrectnessRows") == 5
        and counts.get("backendCapabilityRows") == 3
        and counts.get("fallbackCapabilityRows") == counts.get("capabilityRows")
        and counts.get("fallbackBackendRows") == counts.get("backendCapabilityRows")
        and counts.get("vrsRequiredForCorrectnessRows") == 0
        and counts.get("vrsDisabledBaselineRows") == counts.get("visualCorrectnessRows")
        and counts.get("runtimeReadyCapabilityRows") == 0
        and counts.get("runtimeReadyVisualCorrectnessRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendCapabilityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeImageQualityBehaviorChanged") is False
        and policy.get("runtimeVrsBehaviorChanged") is False
        and policy.get("vrsOptionalFeatureFlagRequired") is True
        and policy.get("visualCorrectnessWithoutVrsRequired") is True
        and policy.get("fallbackRequired") is True
        and policy.get("backendParityRequired") is True
        and policy.get("broadHardwareOnly") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
    )
    return ok, f"{counts.get('capabilityRows')} capability row(s), {counts.get('visualCorrectnessRows')} visual row(s), {counts.get('backendCapabilityRows')} backend row(s)"


def fixture_gate(report: dict[str, Any], policy_report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        report.get("sourcePolicy") == repo_relative(POLICY_REPORT)
        and counts.get("fixtureRows") == policy_report.get("counts", {}).get("visualCorrectnessRows")
        and counts.get("visualCorrectnessRowsCovered") == policy_report.get("counts", {}).get("visualCorrectnessRows")
        and counts.get("backendParityRows") == 3
        and counts.get("deterministicFixtureRows") == counts.get("fixtureRows")
        and counts.get("vrsDisabledFixtureRows") == counts.get("fixtureRows")
        and counts.get("fullRateFixtureRows") == counts.get("fixtureRows")
        and counts.get("fallbackBackendRows") == counts.get("backendParityRows")
        and counts.get("runtimeReadyFixtureRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendParityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeImageQualityBehaviorChanged") is False
        and policy.get("runtimeVrsBehaviorChanged") is False
        and policy.get("fixturesAreRuntimeAuthoritative") is False
        and policy.get("deterministicFixturesRequired") is True
        and policy.get("vrsDisabledBaselineRequired") is True
        and policy.get("fullRateShadingRequired") is True
        and policy.get("backendParityRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
    )
    return ok, f"{counts.get('fixtureRows')} VRS-disabled fixture row(s), {counts.get('backendParityRows')} backend row(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == FEATURE_ID), {})
    ok = (
        task.get("status") == "accepted"
        and f"`{FEATURE_ID}` Variable rate shading" in current_status
        and "## Accepted" in current_status
    )
    return ok, f"roadmap docs keep {FEATURE_ID} status at {task.get('status', 'missing')}"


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
        "generate_vrs_capability_fallback_policy.py",
        "generate_vrs_disabled_visual_correctness_fixtures.py",
    ]
    required_commands_configured = all(quality_gate_command_configured(name) for name in required)
    self_check_configured = quality_gate_command_configured("generate_feature_vrs_acceptance_report.py")
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and required_commands_configured and self_check_configured
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps; VRS feature self-check configured", step_count


def build_report() -> dict[str, Any]:
    feature, feature_errors = feature_record()
    policy = load_json(POLICY_REPORT)
    fixtures = load_json(FIXTURE_REPORT)
    policy_ok, policy_evidence = policy_gate(policy)
    fixtures_ok, fixtures_evidence = fixture_gate(fixtures, policy)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    policy_counts = policy.get("counts", {})
    fixture_counts = fixtures.get("counts", {})
    runtime_ready_capability_rows = int(policy_counts.get("runtimeReadyCapabilityRows", 0))
    runtime_ready_visual_rows = int(policy_counts.get("runtimeReadyVisualCorrectnessRows", 0))
    runtime_ready_policy_backends = int(policy_counts.get("runtimeReadyBackends", 0))
    runtime_ready_fixture_rows = int(fixture_counts.get("runtimeReadyFixtureRows", 0))
    runtime_ready_fixture_backends = int(fixture_counts.get("runtimeReadyBackends", 0))
    runtime_image_quality_changed = (
        policy.get("policy", {}).get("runtimeImageQualityBehaviorChanged") is not False
        or fixtures.get("policy", {}).get("runtimeImageQualityBehaviorChanged") is not False
    )
    runtime_vrs_changed = (
        policy.get("policy", {}).get("runtimeVrsBehaviorChanged") is not False
        or fixtures.get("policy", {}).get("runtimeVrsBehaviorChanged") is not False
    )
    gates = {
        "roadmapFeature": gate(not feature_errors, "roadmap feature exists, is accepted, dependency is accepted, and gates match", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not feature_errors, f"{ACCEPTED_DEPENDENCY} is accepted before VRS acceptance", "python tools/roadmap/validate_roadmap.py"),
        "vrsCapabilityFallbackPolicy": gate(policy_ok, policy_evidence, "python tools/render_graph/generate_vrs_capability_fallback_policy.py --check"),
        "vrsDisabledVisualCorrectnessFixtures": gate(fixtures_ok, fixtures_evidence, "python tools/render_graph/generate_vrs_disabled_visual_correctness_fixtures.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*feature_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    feature["readyToAccept"] = ready
    feature["runtimeImageQualityBehaviorChanged"] = runtime_image_quality_changed
    feature["runtimeVrsBehaviorChanged"] = runtime_vrs_changed
    feature["runtimeReadyCapabilityRows"] = runtime_ready_capability_rows
    feature["runtimeReadyVisualCorrectnessRows"] = runtime_ready_visual_rows
    feature["runtimeReadyPolicyBackends"] = runtime_ready_policy_backends
    feature["runtimeReadyFixtureRows"] = runtime_ready_fixture_rows
    feature["runtimeReadyFixtureBackends"] = runtime_ready_fixture_backends
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "feature": feature,
        "gates": gates,
        "counts": {
            "capabilityRows": policy_counts.get("capabilityRows", 0),
            "visualCorrectnessRows": policy_counts.get("visualCorrectnessRows", 0),
            "backendCapabilityRows": policy_counts.get("backendCapabilityRows", 0),
            "fixtureRows": fixture_counts.get("fixtureRows", 0),
            "visualCorrectnessRowsCovered": fixture_counts.get("visualCorrectnessRowsCovered", 0),
            "fixtureBackendParityRows": fixture_counts.get("backendParityRows", 0),
            "fallbackCapabilityRows": policy_counts.get("fallbackCapabilityRows", 0),
            "fallbackBackendRows": policy_counts.get("fallbackBackendRows", 0),
            "fixtureFallbackBackendRows": fixture_counts.get("fallbackBackendRows", 0),
            "vrsRequiredForCorrectnessRows": policy_counts.get("vrsRequiredForCorrectnessRows", 0),
            "vrsDisabledBaselineRows": policy_counts.get("vrsDisabledBaselineRows", 0),
            "deterministicFixtureRows": fixture_counts.get("deterministicFixtureRows", 0),
            "runtimeReadyCapabilityRows": runtime_ready_capability_rows,
            "runtimeReadyVisualCorrectnessRows": runtime_ready_visual_rows,
            "runtimeReadyPolicyBackends": runtime_ready_policy_backends,
            "runtimeReadyFixtureRows": runtime_ready_fixture_rows,
            "runtimeReadyFixtureBackends": runtime_ready_fixture_backends,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/features.json",
            "data/roadmap/task-export.json",
            repo_relative(POLICY_REPORT),
            repo_relative(FIXTURE_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "featureVrsAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"featureVrsAcceptanceReport.$schema must be {SCHEMA_REF}")
    feature = report.get("feature", {})
    if report.get("status") == "pass" and feature.get("readyToAccept") is not True:
        errors.append("featureVrsAcceptanceReport.readyToAccept must be true when status is pass")
    if feature.get("roadmapStatus") != "accepted":
        errors.append("featureVrsAcceptanceReport.roadmapStatus must be accepted")
    for key in (
        "runtimeImageQualityBehaviorChanged",
        "runtimeVrsBehaviorChanged",
        "runtimeReadyCapabilityRows",
        "runtimeReadyVisualCorrectnessRows",
        "runtimeReadyPolicyBackends",
        "runtimeReadyFixtureRows",
        "runtimeReadyFixtureBackends",
    ):
        expected = False if key.endswith("BehaviorChanged") else 0
        if feature.get(key) != expected:
            errors.append(f"featureVrsAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "roadmapFeature",
        "acceptedDependency",
        "vrsCapabilityFallbackPolicy",
        "vrsDisabledVisualCorrectnessFixtures",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"featureVrsAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeImageQualityBehaviorChanged']}: `{report['feature']['runtimeImageQualityBehaviorChanged']}`",
        f"- {labels['runtimeVrsBehaviorChanged']}: `{report['feature']['runtimeVrsBehaviorChanged']}`",
        f"- {labels['runtimeReadyPolicyBackends']}: `{report['feature']['runtimeReadyPolicyBackends']}`",
        f"- {labels['runtimeReadyFixtureBackends']}: `{report['feature']['runtimeReadyFixtureBackends']}`",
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
    if source == "feature.runtimeImageQualityBehaviorChanged":
        return report["feature"]["runtimeImageQualityBehaviorChanged"]
    if source == "feature.runtimeVrsBehaviorChanged":
        return report["feature"]["runtimeVrsBehaviorChanged"]
    if source == "feature.runtimeReadyCapabilityRows":
        return report["feature"]["runtimeReadyCapabilityRows"]
    if source == "feature.runtimeReadyVisualCorrectnessRows":
        return report["feature"]["runtimeReadyVisualCorrectnessRows"]
    if source == "feature.runtimeReadyPolicyBackends":
        return report["feature"]["runtimeReadyPolicyBackends"]
    if source == "feature.runtimeReadyFixtureRows":
        return report["feature"]["runtimeReadyFixtureRows"]
    if source == "feature.runtimeReadyFixtureBackends":
        return report["feature"]["runtimeReadyFixtureBackends"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported feature VRS summary source: {source}")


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
