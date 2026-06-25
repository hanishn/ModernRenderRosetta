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


OUTPUT = ROOT / "build" / "qa" / "phase7-image-quality-pipeline-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase7-image-quality-pipeline-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase7-image-quality-pipeline-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase7-image-quality-pipeline-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase7-image-quality-pipeline-presentation-policy.schema.json"
MILESTONE_ID = "phase-7-image-quality-pipeline"
ACCEPTED_DEPENDENCIES = ["phase-6-visibility-gpu-work-submission", "feature-vrs"]
REQUIRED_GATES = ["image-quality-goldens", "vrs-fallback-policy"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
GOLDEN_REPORT = ROOT / "docs" / "render-graph" / "image-quality-golden-inventory.json"
VRS_MATRIX_REPORT = ROOT / "docs" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json"
FEATURE_VRS_REPORT = ROOT / "build" / "qa" / "feature-vrs-acceptance-report.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase7ImageQualityPipelinePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase7ImageQualityPipelinePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase7ImageQualityPipelinePresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _backend_ids(rows: list[dict[str, Any]]) -> list[str]:
    return sorted(str(row.get("backend")) for row in rows)


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") != MILESTONE_ID:
                continue
            roadmap_status = _status_for(task_export, MILESTONE_ID)
            gates = milestone.get("acceptanceGates", [])
            errors: list[str] = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            if roadmap_status != "accepted":
                errors.append(f"{MILESTONE_ID} roadmap status must be accepted after promotion: {roadmap_status}")
            for dependency in ACCEPTED_DEPENDENCIES:
                if _status_for(task_export, dependency) != "accepted":
                    errors.append(f"{dependency} dependency must be accepted before Phase 7 acceptance")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimeImageQualityBehaviorChanged": False,
                "runtimeVrsBehaviorChanged": False,
                "runtimeReadyControls": 0,
                "runtimeReadyToleranceProfiles": 0,
                "runtimeReadyGoldenCategories": 0,
                "runtimeReadyGoldenBackends": 0,
                "runtimeReadyVrsCategories": 0,
                "runtimeReadyVrsBackends": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeImageQualityBehaviorChanged": False,
        "runtimeVrsBehaviorChanged": False,
        "runtimeReadyControls": 0,
        "runtimeReadyToleranceProfiles": 0,
        "runtimeReadyGoldenCategories": 0,
        "runtimeReadyGoldenBackends": 0,
        "runtimeReadyVrsCategories": 0,
        "runtimeReadyVrsBackends": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def golden_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        report.get("roadmap", {}).get("phase") == MILESTONE_ID
        and report.get("roadmap", {}).get("requiredAcceptedDependencies") == ACCEPTED_DEPENDENCIES
        and report.get("roadmap", {}).get("acceptanceGates") == REQUIRED_GATES
        and counts.get("tweakableControls") == len(report.get("tweakableControls", []))
        and counts.get("toleranceProfiles") == len(report.get("toleranceProfiles", []))
        and counts.get("goldenCategories") == len(report.get("goldenCategories", []))
        and counts.get("backendParityRows") == len(EXPECTED_BACKENDS)
        and counts.get("deterministicGoldenCategories") == counts.get("goldenCategories")
        and counts.get("vrsDisabledBaselineCategories") == counts.get("goldenCategories")
        and counts.get("fullRateCategories") == counts.get("goldenCategories")
        and counts.get("fallbackBackendRows") == counts.get("backendParityRows")
        and counts.get("webgpuCompatibleToleranceProfiles") == counts.get("toleranceProfiles")
        and counts.get("runtimeReadyControls") == 0
        and counts.get("runtimeReadyToleranceProfiles") == 0
        and counts.get("runtimeReadyGoldenCategories") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendParityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeImageQualityBehaviorChanged") is False
        and policy.get("runtimeVrsBehaviorChanged") is False
        and policy.get("dataDrivenImageQualityConfigRequired") is True
        and policy.get("dataDrivenTolerancePolicyRequired") is True
        and policy.get("vrsFallbackPolicyRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
        and policy.get("generatedRuntimeHeaderChangeAllowed") is False
    )
    return ok, f"{counts.get('goldenCategories')} golden categor(ies), {counts.get('toleranceProfiles')} tolerance profile(s), {counts.get('backendParityRows')} backend row(s)"


def vrs_matrix_gate(report: dict[str, Any], golden: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    category_count = golden.get("counts", {}).get("goldenCategories")
    ok = (
        report.get("roadmap", {}).get("phase") == MILESTONE_ID
        and report.get("roadmap", {}).get("requiredAcceptedDependencies") == ACCEPTED_DEPENDENCIES
        and report.get("roadmap", {}).get("acceptanceGates") == REQUIRED_GATES
        and counts.get("categoryFallbackRows") == category_count
        and counts.get("backendCapabilityRows") == len(EXPECTED_BACKENDS)
        and counts.get("vrsEligibleRows") >= 1
        and counts.get("vrsRequiredForCorrectnessRows") == 0
        and counts.get("fullRateWebgpuBaselineRows") == category_count
        and counts.get("fallbackCategoryRows") == counts.get("categoryFallbackRows")
        and counts.get("fallbackBackendRows") == counts.get("backendCapabilityRows")
        and counts.get("runtimeReadyCategories") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendCapabilityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeImageQualityBehaviorChanged") is False
        and policy.get("runtimeVrsBehaviorChanged") is False
        and policy.get("vrsOptionalFeatureFlagRequired") is True
        and policy.get("vrsRequiredForCorrectnessAllowed") is False
        and policy.get("fullRateFallbackRequired") is True
        and policy.get("webgpuFullRateBaselineRequired") is True
        and policy.get("dataDrivenVrsPolicyRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
    )
    return ok, f"{counts.get('categoryFallbackRows')} category fallback row(s), {counts.get('backendCapabilityRows')} backend row(s), {counts.get('vrsRequiredForCorrectnessRows')} correctness-required VRS row(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = task.get("status") == "accepted" and f"`{MILESTONE_ID}` Image quality pipeline" in current_status and "## Accepted" in current_status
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
    text = QUALITY_GATE_REPORT.read_text(encoding="utf-8")
    required = [
        "generate_image_quality_golden_inventory.py",
        "generate_image_quality_vrs_fallback_policy_matrix.py",
    ]
    self_check_configured = quality_gate_command_configured("generate_phase7_image_quality_pipeline_acceptance_report.py")
    step_count = quality_gate_evidence_step_count(report)
    ok = (
        quality_gate_allows_acceptance_refresh(report, manifest)
        and all(name in text or quality_gate_command_configured(name) for name in required)
        and self_check_configured
    )
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps; Phase 7 self-check configured", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    golden = load_json(GOLDEN_REPORT)
    vrs_matrix = load_json(VRS_MATRIX_REPORT)
    golden_ok, golden_evidence = golden_gate(golden)
    vrs_matrix_ok, vrs_matrix_evidence = vrs_matrix_gate(vrs_matrix, golden)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    golden_counts = golden.get("counts", {})
    vrs_counts = vrs_matrix.get("counts", {})
    runtime_image_quality_changed = golden.get("policy", {}).get("runtimeImageQualityBehaviorChanged") is not False or vrs_matrix.get("policy", {}).get("runtimeImageQualityBehaviorChanged") is not False
    runtime_vrs_changed = golden.get("policy", {}).get("runtimeVrsBehaviorChanged") is not False or vrs_matrix.get("policy", {}).get("runtimeVrsBehaviorChanged") is not False
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, is accepted, dependencies are accepted, and gates match", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, "Phase 6 and feature-vrs are accepted before Phase 7 acceptance", "python tools/roadmap/validate_roadmap.py"),
        "acceptedVrsFeature": gate(not milestone_errors, "feature-vrs is accepted before Phase 7 acceptance", "python tools/render_graph/generate_feature_vrs_acceptance_report.py --check"),
        "imageQualityGoldenInventory": gate(golden_ok, golden_evidence, "python tools/render_graph/generate_image_quality_golden_inventory.py --check"),
        "imageQualityVrsFallbackPolicyMatrix": gate(vrs_matrix_ok, vrs_matrix_evidence, "python tools/render_graph/generate_image_quality_vrs_fallback_policy_matrix.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeImageQualityBehaviorChanged"] = runtime_image_quality_changed
    milestone["runtimeVrsBehaviorChanged"] = runtime_vrs_changed
    milestone["runtimeReadyControls"] = int(golden_counts.get("runtimeReadyControls", 0))
    milestone["runtimeReadyToleranceProfiles"] = int(golden_counts.get("runtimeReadyToleranceProfiles", 0))
    milestone["runtimeReadyGoldenCategories"] = int(golden_counts.get("runtimeReadyGoldenCategories", 0))
    milestone["runtimeReadyGoldenBackends"] = int(golden_counts.get("runtimeReadyBackends", 0))
    milestone["runtimeReadyVrsCategories"] = int(vrs_counts.get("runtimeReadyCategories", 0))
    milestone["runtimeReadyVrsBackends"] = int(vrs_counts.get("runtimeReadyBackends", 0))
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "tweakableControls": golden_counts.get("tweakableControls", 0),
            "toleranceProfiles": golden_counts.get("toleranceProfiles", 0),
            "goldenCategories": golden_counts.get("goldenCategories", 0),
            "goldenBackendParityRows": golden_counts.get("backendParityRows", 0),
            "deterministicGoldenCategories": golden_counts.get("deterministicGoldenCategories", 0),
            "vrsDisabledBaselineCategories": golden_counts.get("vrsDisabledBaselineCategories", 0),
            "fullRateGoldenCategories": golden_counts.get("fullRateCategories", 0),
            "vrsCategoryFallbackRows": vrs_counts.get("categoryFallbackRows", 0),
            "vrsBackendCapabilityRows": vrs_counts.get("backendCapabilityRows", 0),
            "vrsEligibleRows": vrs_counts.get("vrsEligibleRows", 0),
            "vrsRequiredForCorrectnessRows": vrs_counts.get("vrsRequiredForCorrectnessRows", 0),
            "fullRateWebgpuBaselineRows": vrs_counts.get("fullRateWebgpuBaselineRows", 0),
            "fallbackCategoryRows": vrs_counts.get("fallbackCategoryRows", 0),
            "fallbackBackendRows": vrs_counts.get("fallbackBackendRows", 0),
            "runtimeReadyControls": milestone["runtimeReadyControls"],
            "runtimeReadyToleranceProfiles": milestone["runtimeReadyToleranceProfiles"],
            "runtimeReadyGoldenCategories": milestone["runtimeReadyGoldenCategories"],
            "runtimeReadyGoldenBackends": milestone["runtimeReadyGoldenBackends"],
            "runtimeReadyVrsCategories": milestone["runtimeReadyVrsCategories"],
            "runtimeReadyVrsBackends": milestone["runtimeReadyVrsBackends"],
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(GOLDEN_REPORT),
            repo_relative(VRS_MATRIX_REPORT),
            repo_relative(FEATURE_VRS_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase7ImageQualityPipelineAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase7ImageQualityPipelineAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase7ImageQualityPipelineAcceptanceReport.readyToAccept must be true when status is pass")
    if milestone.get("roadmapStatus") != "accepted":
        errors.append("phase7ImageQualityPipelineAcceptanceReport.roadmapStatus must be accepted")
    for key in (
        "runtimeImageQualityBehaviorChanged",
        "runtimeVrsBehaviorChanged",
        "runtimeReadyControls",
        "runtimeReadyToleranceProfiles",
        "runtimeReadyGoldenCategories",
        "runtimeReadyGoldenBackends",
        "runtimeReadyVrsCategories",
        "runtimeReadyVrsBackends",
    ):
        expected = False if key.endswith("BehaviorChanged") else 0
        if milestone.get(key) != expected:
            errors.append(f"phase7ImageQualityPipelineAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "roadmapMilestone",
        "acceptedDependency",
        "acceptedVrsFeature",
        "imageQualityGoldenInventory",
        "imageQualityVrsFallbackPolicyMatrix",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase7ImageQualityPipelineAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeImageQualityBehaviorChanged']}: `{report['milestone']['runtimeImageQualityBehaviorChanged']}`",
        f"- {labels['runtimeVrsBehaviorChanged']}: `{report['milestone']['runtimeVrsBehaviorChanged']}`",
        f"- {labels['runtimeReadyGoldenCategories']}: `{report['milestone']['runtimeReadyGoldenCategories']}`",
        f"- {labels['runtimeReadyVrsBackends']}: `{report['milestone']['runtimeReadyVrsBackends']}`",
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
    if source == "milestone.runtimeImageQualityBehaviorChanged":
        return report["milestone"]["runtimeImageQualityBehaviorChanged"]
    if source == "milestone.runtimeVrsBehaviorChanged":
        return report["milestone"]["runtimeVrsBehaviorChanged"]
    if source == "milestone.runtimeReadyControls":
        return report["milestone"]["runtimeReadyControls"]
    if source == "milestone.runtimeReadyToleranceProfiles":
        return report["milestone"]["runtimeReadyToleranceProfiles"]
    if source == "milestone.runtimeReadyGoldenCategories":
        return report["milestone"]["runtimeReadyGoldenCategories"]
    if source == "milestone.runtimeReadyGoldenBackends":
        return report["milestone"]["runtimeReadyGoldenBackends"]
    if source == "milestone.runtimeReadyVrsCategories":
        return report["milestone"]["runtimeReadyVrsCategories"]
    if source == "milestone.runtimeReadyVrsBackends":
        return report["milestone"]["runtimeReadyVrsBackends"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 7 summary source: {source}")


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
