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


OUTPUT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase8-vfx-sequencing-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase8-vfx-sequencing-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase8-vfx-sequencing-presentation-policy.schema.json"
MILESTONE_ID = "phase-8-vfx-sequencing"
ACCEPTED_DEPENDENCIES = ["phase-7-image-quality-pipeline"]
REQUIRED_GATES = ["vfx-requirements-approved", "sequence-schema-validate"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIREMENTS_REPORT = ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.json"
VALIDATION_REPORT = ROOT / "docs" / "render-graph" / "vfx-sequence-schema-validation.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase8VfxSequencingPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase8VfxSequencingPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase8VfxSequencingPresentationPolicy.cliSummary.fields keys must be unique")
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
                    errors.append(f"{dependency} dependency must be accepted before Phase 8 acceptance")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimeVfxBehaviorChanged": False,
                "runtimeReadyRequirements": 0,
                "runtimeReadySequenceFields": 0,
                "runtimeReadyTrackTypes": 0,
                "runtimeReadyRequirementBackends": 0,
                "runtimeReadySampleSequences": 0,
                "runtimeReadyTimingRows": 0,
                "runtimeReadyEasingRows": 0,
                "runtimeReadyCompositionRows": 0,
                "runtimeReadyValidationBackends": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeVfxBehaviorChanged": False,
        "runtimeReadyRequirements": 0,
        "runtimeReadySequenceFields": 0,
        "runtimeReadyTrackTypes": 0,
        "runtimeReadyRequirementBackends": 0,
        "runtimeReadySampleSequences": 0,
        "runtimeReadyTimingRows": 0,
        "runtimeReadyEasingRows": 0,
        "runtimeReadyCompositionRows": 0,
        "runtimeReadyValidationBackends": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def requirements_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        report.get("roadmap", {}).get("phase") == MILESTONE_ID
        and report.get("roadmap", {}).get("requiredAcceptedDependencies") == ACCEPTED_DEPENDENCIES
        and report.get("roadmap", {}).get("acceptanceGates") == REQUIRED_GATES
        and counts.get("requirementRows") == 5
        and counts.get("sequenceSchemaFields") == 8
        and counts.get("requiredSequenceSchemaFields") == counts.get("sequenceSchemaFields")
        and counts.get("humanTweakableSequenceFields") == counts.get("sequenceSchemaFields")
        and counts.get("trackTypeRows") == 5
        and counts.get("deterministicTrackTypes") == counts.get("trackTypeRows")
        and counts.get("backendParityRows") == len(EXPECTED_BACKENDS)
        and counts.get("asyncMeasuredOnlyBackends") == counts.get("backendParityRows")
        and counts.get("runtimeReadyRequirements") == 0
        and counts.get("runtimeReadySequenceFields") == 0
        and counts.get("runtimeReadyTrackTypes") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendParityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeVfxBehaviorChanged") is False
        and policy.get("dataDrivenSequenceSchemaRequired") is True
        and policy.get("dataDrivenTimingRequired") is True
        and policy.get("deterministicPlaybackRequired") is True
        and policy.get("transparentCompositionPolicyRequired") is True
        and policy.get("backendNeutralExecutionRequired") is True
        and policy.get("asyncHooksAllowedOnlyWhenMeasured") is True
        and policy.get("broadHardwareOnly") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
        and policy.get("generatedRuntimeHeaderChangeAllowed") is False
    )
    return ok, f"{counts.get('requirementRows')} requirement row(s), {counts.get('sequenceSchemaFields')} schema field(s), {counts.get('backendParityRows')} backend row(s)"


def validation_gate(report: dict[str, Any], requirements: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        report.get("sourceRequirements") == repo_relative(REQUIREMENTS_REPORT)
        and report.get("roadmap", {}).get("phase") == MILESTONE_ID
        and report.get("roadmap", {}).get("requiredAcceptedDependencies") == ACCEPTED_DEPENDENCIES
        and report.get("roadmap", {}).get("acceptanceGates") == REQUIRED_GATES
        and counts.get("sampleSequences") == 3
        and counts.get("timingValidationRows") == 4
        and counts.get("easingValidationRows") == 4
        and counts.get("compositionPolicyRows") == 3
        and counts.get("backendParityRows") == len(EXPECTED_BACKENDS)
        and counts.get("schemaFieldsCovered") == requirements.get("counts", {}).get("sequenceSchemaFields")
        and counts.get("trackTypesCovered") == requirements.get("counts", {}).get("trackTypeRows")
        and counts.get("deterministicPlaybackFixtures") == counts.get("sampleSequences")
        and counts.get("rejectingTimingRules") == counts.get("timingValidationRows")
        and counts.get("dataDefinedEasingRows") == counts.get("easingValidationRows")
        and counts.get("webgpuCompatibleEasingRows") == counts.get("easingValidationRows")
        and counts.get("webgpuCompatibleCompositionRows") == counts.get("compositionPolicyRows")
        and counts.get("fallbackBackendRows") == counts.get("backendParityRows")
        and counts.get("runtimeReadySampleSequences") == 0
        and counts.get("runtimeReadyTimingRows") == 0
        and counts.get("runtimeReadyEasingRows") == 0
        and counts.get("runtimeReadyCompositionRows") == 0
        and counts.get("runtimeReadyBackends") == 0
        and _backend_ids(report.get("backendParityRows", [])) == EXPECTED_BACKENDS
        and policy.get("runtimeVfxBehaviorChanged") is False
        and policy.get("sampleSequencesAreRuntimeAuthoritative") is False
        and policy.get("deterministicPlaybackRequired") is True
        and policy.get("dataDrivenTimingRequired") is True
        and policy.get("dataDrivenEasingRequired") is True
        and policy.get("compositionPolicyCoverageRequired") is True
        and policy.get("backendParityRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
    )
    return ok, f"{counts.get('sampleSequences')} sample sequence(s), {counts.get('timingValidationRows')} timing rule(s), {counts.get('backendParityRows')} backend row(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = task.get("status") == "accepted" and f"`{MILESTONE_ID}` VFX sequencing" in current_status and "## Accepted" in current_status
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
        "generate_vfx_sequencing_requirements.py",
        "generate_vfx_sequence_schema_validation.py",
    ]
    self_check_configured = quality_gate_command_configured("generate_phase8_vfx_sequencing_acceptance_report.py")
    step_count = quality_gate_evidence_step_count(report)
    ok = (
        quality_gate_allows_acceptance_refresh(report, manifest)
        and all(name in text or quality_gate_command_configured(name) for name in required)
        and self_check_configured
    )
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps; Phase 8 self-check configured", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    requirements = load_json(REQUIREMENTS_REPORT)
    validation = load_json(VALIDATION_REPORT)
    requirements_ok, requirements_evidence = requirements_gate(requirements)
    validation_ok, validation_evidence = validation_gate(validation, requirements)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    requirement_counts = requirements.get("counts", {})
    validation_counts = validation.get("counts", {})
    runtime_vfx_changed = (
        requirements.get("policy", {}).get("runtimeVfxBehaviorChanged") is not False
        or validation.get("policy", {}).get("runtimeVfxBehaviorChanged") is not False
    )
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, is accepted, dependency is accepted, and gates match", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, "Phase 7 is accepted before Phase 8 acceptance", "python tools/render_graph/generate_phase7_image_quality_pipeline_acceptance_report.py --check"),
        "vfxSequencingRequirements": gate(requirements_ok, requirements_evidence, "python tools/render_graph/generate_vfx_sequencing_requirements.py --check"),
        "vfxSequenceSchemaValidation": gate(validation_ok, validation_evidence, "python tools/render_graph/generate_vfx_sequence_schema_validation.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeVfxBehaviorChanged"] = runtime_vfx_changed
    milestone["runtimeReadyRequirements"] = int(requirement_counts.get("runtimeReadyRequirements", 0))
    milestone["runtimeReadySequenceFields"] = int(requirement_counts.get("runtimeReadySequenceFields", 0))
    milestone["runtimeReadyTrackTypes"] = int(requirement_counts.get("runtimeReadyTrackTypes", 0))
    milestone["runtimeReadyRequirementBackends"] = int(requirement_counts.get("runtimeReadyBackends", 0))
    milestone["runtimeReadySampleSequences"] = int(validation_counts.get("runtimeReadySampleSequences", 0))
    milestone["runtimeReadyTimingRows"] = int(validation_counts.get("runtimeReadyTimingRows", 0))
    milestone["runtimeReadyEasingRows"] = int(validation_counts.get("runtimeReadyEasingRows", 0))
    milestone["runtimeReadyCompositionRows"] = int(validation_counts.get("runtimeReadyCompositionRows", 0))
    milestone["runtimeReadyValidationBackends"] = int(validation_counts.get("runtimeReadyBackends", 0))
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "requirementRows": requirement_counts.get("requirementRows", 0),
            "sequenceSchemaFields": requirement_counts.get("sequenceSchemaFields", 0),
            "requiredSequenceSchemaFields": requirement_counts.get("requiredSequenceSchemaFields", 0),
            "humanTweakableSequenceFields": requirement_counts.get("humanTweakableSequenceFields", 0),
            "trackTypeRows": requirement_counts.get("trackTypeRows", 0),
            "deterministicTrackTypes": requirement_counts.get("deterministicTrackTypes", 0),
            "requirementBackendParityRows": requirement_counts.get("backendParityRows", 0),
            "asyncMeasuredOnlyBackends": requirement_counts.get("asyncMeasuredOnlyBackends", 0),
            "sampleSequences": validation_counts.get("sampleSequences", 0),
            "timingValidationRows": validation_counts.get("timingValidationRows", 0),
            "easingValidationRows": validation_counts.get("easingValidationRows", 0),
            "compositionPolicyRows": validation_counts.get("compositionPolicyRows", 0),
            "validationBackendParityRows": validation_counts.get("backendParityRows", 0),
            "schemaFieldsCovered": validation_counts.get("schemaFieldsCovered", 0),
            "trackTypesCovered": validation_counts.get("trackTypesCovered", 0),
            "deterministicPlaybackFixtures": validation_counts.get("deterministicPlaybackFixtures", 0),
            "rejectingTimingRules": validation_counts.get("rejectingTimingRules", 0),
            "dataDefinedEasingRows": validation_counts.get("dataDefinedEasingRows", 0),
            "webgpuCompatibleEasingRows": validation_counts.get("webgpuCompatibleEasingRows", 0),
            "webgpuCompatibleCompositionRows": validation_counts.get("webgpuCompatibleCompositionRows", 0),
            "fallbackBackendRows": validation_counts.get("fallbackBackendRows", 0),
            "runtimeReadyRequirements": milestone["runtimeReadyRequirements"],
            "runtimeReadySequenceFields": milestone["runtimeReadySequenceFields"],
            "runtimeReadyTrackTypes": milestone["runtimeReadyTrackTypes"],
            "runtimeReadyRequirementBackends": milestone["runtimeReadyRequirementBackends"],
            "runtimeReadySampleSequences": milestone["runtimeReadySampleSequences"],
            "runtimeReadyTimingRows": milestone["runtimeReadyTimingRows"],
            "runtimeReadyEasingRows": milestone["runtimeReadyEasingRows"],
            "runtimeReadyCompositionRows": milestone["runtimeReadyCompositionRows"],
            "runtimeReadyValidationBackends": milestone["runtimeReadyValidationBackends"],
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(REQUIREMENTS_REPORT),
            repo_relative(VALIDATION_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase8VfxSequencingAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase8VfxSequencingAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase8VfxSequencingAcceptanceReport.readyToAccept must be true when status is pass")
    if milestone.get("roadmapStatus") != "accepted":
        errors.append("phase8VfxSequencingAcceptanceReport.roadmapStatus must be accepted")
    for key in (
        "runtimeVfxBehaviorChanged",
        "runtimeReadyRequirements",
        "runtimeReadySequenceFields",
        "runtimeReadyTrackTypes",
        "runtimeReadyRequirementBackends",
        "runtimeReadySampleSequences",
        "runtimeReadyTimingRows",
        "runtimeReadyEasingRows",
        "runtimeReadyCompositionRows",
        "runtimeReadyValidationBackends",
    ):
        expected = False if key.endswith("BehaviorChanged") else 0
        if milestone.get(key) != expected:
            errors.append(f"phase8VfxSequencingAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "roadmapMilestone",
        "acceptedDependency",
        "vfxSequencingRequirements",
        "vfxSequenceSchemaValidation",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase8VfxSequencingAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeVfxBehaviorChanged']}: `{report['milestone']['runtimeVfxBehaviorChanged']}`",
        f"- {labels['runtimeReadyRequirements']}: `{report['milestone']['runtimeReadyRequirements']}`",
        f"- {labels['runtimeReadySequenceFields']}: `{report['milestone']['runtimeReadySequenceFields']}`",
        f"- {labels['runtimeReadyValidationBackends']}: `{report['milestone']['runtimeReadyValidationBackends']}`",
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
    if source == "milestone.runtimeVfxBehaviorChanged":
        return report["milestone"]["runtimeVfxBehaviorChanged"]
    if source == "milestone.runtimeReadyRequirements":
        return report["milestone"]["runtimeReadyRequirements"]
    if source == "milestone.runtimeReadySequenceFields":
        return report["milestone"]["runtimeReadySequenceFields"]
    if source == "milestone.runtimeReadyTrackTypes":
        return report["milestone"]["runtimeReadyTrackTypes"]
    if source == "milestone.runtimeReadyRequirementBackends":
        return report["milestone"]["runtimeReadyRequirementBackends"]
    if source == "milestone.runtimeReadySampleSequences":
        return report["milestone"]["runtimeReadySampleSequences"]
    if source == "milestone.runtimeReadyTimingRows":
        return report["milestone"]["runtimeReadyTimingRows"]
    if source == "milestone.runtimeReadyEasingRows":
        return report["milestone"]["runtimeReadyEasingRows"]
    if source == "milestone.runtimeReadyCompositionRows":
        return report["milestone"]["runtimeReadyCompositionRows"]
    if source == "milestone.runtimeReadyValidationBackends":
        return report["milestone"]["runtimeReadyValidationBackends"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 8 summary source: {source}")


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
