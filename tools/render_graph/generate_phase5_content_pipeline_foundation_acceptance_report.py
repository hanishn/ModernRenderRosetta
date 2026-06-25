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


OUTPUT = ROOT / "build" / "qa" / "phase5-content-pipeline-foundation-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase5-content-pipeline-foundation-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase5-content-pipeline-foundation-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase5-content-pipeline-foundation-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase5-content-pipeline-foundation-presentation-policy.schema.json"
MILESTONE_ID = "phase-5-content-pipeline-foundation"
ACCEPTED_DEPENDENCY = "phase-4-commercial-visual-baseline"
REQUIRED_GATES = ["asset-build-reproducible", "asset-report-schema"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "content-pipeline-foundation-inventory.json"
REPRODUCIBLE_MANIFEST_REPORT = ROOT / "docs" / "render-graph" / "reproducible-asset-build-manifest.json"
SCHEMA_FOUNDATION_REPORT = ROOT / "docs" / "render-graph" / "asset-build-report-schema-foundation.json"
INSTANCE_CONTRACT_REPORT = ROOT / "docs" / "render-graph" / "asset-build-report-instance-contract.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase5ContentPipelineFoundationPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase5ContentPipelineFoundationPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase5ContentPipelineFoundationPresentationPolicy.cliSummary.fields keys must be unique")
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
            errors = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            if dependency_status != "accepted":
                errors.append(f"{ACCEPTED_DEPENDENCY} dependency must be accepted")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "runtimeAssetLoadingBehaviorChanged": False,
                "runtimeReadySourceCategories": 0,
                "runtimeReadyDerivedCategories": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyToolInputs": 0,
                "runtimeReadyBuildRows": 0,
                "runtimeReadyHashRows": 0,
                "runtimeReadyReportRows": 0,
                "runtimeReadySampleReports": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeAssetLoadingBehaviorChanged": False,
        "runtimeReadySourceCategories": 0,
        "runtimeReadyDerivedCategories": 0,
        "runtimeReadyBackends": 0,
        "runtimeReadyToolInputs": 0,
        "runtimeReadyBuildRows": 0,
        "runtimeReadyHashRows": 0,
        "runtimeReadyReportRows": 0,
        "runtimeReadySampleReports": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def inventory_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendParityRows", [])
    ok = (
        counts.get("sourceAssetCategories") == 5
        and counts.get("derivedAssetCategories") == 5
        and counts.get("backendParityRows") == 3
        and counts.get("webgpuCompatibleSourceCategories") == counts.get("sourceAssetCategories")
        and counts.get("hashRequiredDerivedCategories") == counts.get("derivedAssetCategories")
        and counts.get("reportRequiredDerivedCategories") == counts.get("derivedAssetCategories")
        and counts.get("runtimeReadySourceCategories") == 0
        and counts.get("runtimeReadyDerivedCategories") == 0
        and counts.get("runtimeReadyBackends") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeAssetLoadingBehaviorChanged") is False
        and policy.get("dataDrivenAssetPipelineRequired") is True
        and policy.get("reproducibleAssetBuildRequired") is True
        and policy.get("assetReportSchemaRequired") is True
        and policy.get("artifactHashingRequired") is True
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
    )
    return ok, f"{counts.get('sourceAssetCategories')} source categor(ies), {counts.get('derivedAssetCategories')} derived categor(ies)"


def reproducible_manifest_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        counts.get("toolInputs") == 5
        and counts.get("buildRows") == 5
        and counts.get("artifactHashRows") == 5
        and counts.get("derivedCategoriesCovered") == counts.get("buildRows")
        and counts.get("hashCoveredDerivedCategories") == counts.get("artifactHashRows")
        and counts.get("runtimeReadyToolInputs") == 0
        and counts.get("runtimeReadyBuildRows") == 0
        and counts.get("runtimeReadyHashRows") == 0
        and policy.get("runtimeAssetLoadingBehaviorChanged") is False
        and policy.get("deterministicToolInputsRequired") is True
        and policy.get("sourceToDerivedCoverageRequired") is True
        and policy.get("artifactHashRowsRequired") is True
        and policy.get("assetReportSchemaRequired") is True
    )
    return ok, f"{counts.get('toolInputs')} tool input(s), {counts.get('buildRows')} build row(s), {counts.get('artifactHashRows')} hash row(s)"


def schema_foundation_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendReportRows", [])
    ok = (
        counts.get("reportFields") == 8
        and counts.get("reportRows") == 5
        and counts.get("backendReportRows") == 3
        and counts.get("derivedCategoriesCovered") == counts.get("reportRows")
        and counts.get("buildRowsCovered") == counts.get("reportRows")
        and counts.get("runtimeReadyReportFields") == 0
        and counts.get("runtimeReadyReportRows") == 0
        and counts.get("runtimeReadyBackendReportRows") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeAssetLoadingBehaviorChanged") is False
        and policy.get("assetReportSchemaRequired") is True
        and policy.get("derivedCategoryReportCoverageRequired") is True
        and policy.get("buildRowReportCoverageRequired") is True
        and policy.get("backendReportParityRequired") is True
    )
    return ok, f"{counts.get('reportFields')} field(s), {counts.get('reportRows')} report row(s), {counts.get('backendReportRows')} backend report row(s)"


def instance_contract_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    ok = (
        counts.get("sampleReports") == 5
        and counts.get("invalidCases") == 5
        and counts.get("requiredFieldsCovered") == 8
        and counts.get("derivedCategoriesCovered") == counts.get("sampleReports")
        and counts.get("buildRowsCovered") == counts.get("sampleReports")
        and counts.get("runtimeReadySampleReports") == 0
        and counts.get("passingInvalidCases") == counts.get("invalidCases")
        and policy.get("runtimeAssetLoadingBehaviorChanged") is False
        and policy.get("allDerivedCategoriesRequireSampleReport") is True
        and policy.get("allBuildRowsRequireSampleReport") is True
        and policy.get("artifactHashMustBeSha256") is True
        and policy.get("sourceHashMustBeSha256") is True
    )
    return ok, f"{counts.get('sampleReports')} sample report(s), {counts.get('invalidCases')} invalid case(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = (
        task.get("status") == "accepted"
        and f"`{MILESTONE_ID}` Content pipeline foundation" in current_status
        and "## Accepted" in current_status
    )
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
        "generate_content_pipeline_foundation_inventory.py",
        "generate_reproducible_asset_build_manifest.py",
        "generate_asset_build_report_schema_foundation.py",
        "generate_asset_build_report_instance_contract.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and quality_gate_commands_available(QUALITY_GATE_REPORT, required)
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    inventory = load_json(INVENTORY_REPORT)
    reproducible_manifest = load_json(REPRODUCIBLE_MANIFEST_REPORT)
    schema_foundation = load_json(SCHEMA_FOUNDATION_REPORT)
    instance_contract = load_json(INSTANCE_CONTRACT_REPORT)
    inventory_ok, inventory_evidence = inventory_gate(inventory)
    reproducible_ok, reproducible_evidence = reproducible_manifest_gate(reproducible_manifest)
    schema_foundation_ok, schema_foundation_evidence = schema_foundation_gate(schema_foundation)
    instance_contract_ok, instance_contract_evidence = instance_contract_gate(instance_contract)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    inventory_counts = inventory.get("counts", {})
    reproducible_counts = reproducible_manifest.get("counts", {})
    schema_counts = schema_foundation.get("counts", {})
    instance_counts = instance_contract.get("counts", {})
    runtime_ready_source_categories = int(inventory_counts.get("runtimeReadySourceCategories", 0))
    runtime_ready_derived_categories = int(inventory_counts.get("runtimeReadyDerivedCategories", 0))
    runtime_ready_backends = int(inventory_counts.get("runtimeReadyBackends", 0))
    runtime_ready_tool_inputs = int(reproducible_counts.get("runtimeReadyToolInputs", 0))
    runtime_ready_build_rows = int(reproducible_counts.get("runtimeReadyBuildRows", 0))
    runtime_ready_hash_rows = int(reproducible_counts.get("runtimeReadyHashRows", 0))
    runtime_ready_report_rows = int(schema_counts.get("runtimeReadyReportRows", 0))
    runtime_ready_sample_reports = int(instance_counts.get("runtimeReadySampleReports", 0))
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, Phase 4 dependency is accepted, and acceptance gates match Phase 5", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, f"{ACCEPTED_DEPENDENCY} is accepted before Phase 5 acceptance", "python tools/roadmap/validate_roadmap.py"),
        "contentPipelineInventory": gate(inventory_ok, inventory_evidence, "python tools/render_graph/generate_content_pipeline_foundation_inventory.py --check"),
        "reproducibleAssetBuildManifest": gate(reproducible_ok, reproducible_evidence, "python tools/render_graph/generate_reproducible_asset_build_manifest.py --check"),
        "assetBuildReportSchemaFoundation": gate(schema_foundation_ok, schema_foundation_evidence, "python tools/render_graph/generate_asset_build_report_schema_foundation.py --check"),
        "assetBuildReportInstanceContract": gate(instance_contract_ok, instance_contract_evidence, "python tools/render_graph/generate_asset_build_report_instance_contract.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeReadySourceCategories"] = runtime_ready_source_categories
    milestone["runtimeReadyDerivedCategories"] = runtime_ready_derived_categories
    milestone["runtimeReadyBackends"] = runtime_ready_backends
    milestone["runtimeReadyToolInputs"] = runtime_ready_tool_inputs
    milestone["runtimeReadyBuildRows"] = runtime_ready_build_rows
    milestone["runtimeReadyHashRows"] = runtime_ready_hash_rows
    milestone["runtimeReadyReportRows"] = runtime_ready_report_rows
    milestone["runtimeReadySampleReports"] = runtime_ready_sample_reports
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "sourceAssetCategories": inventory_counts.get("sourceAssetCategories", 0),
            "derivedAssetCategories": inventory_counts.get("derivedAssetCategories", 0),
            "backendParityRows": inventory_counts.get("backendParityRows", 0),
            "toolInputs": reproducible_counts.get("toolInputs", 0),
            "buildRows": reproducible_counts.get("buildRows", 0),
            "artifactHashRows": reproducible_counts.get("artifactHashRows", 0),
            "reportFields": schema_counts.get("reportFields", 0),
            "reportRows": schema_counts.get("reportRows", 0),
            "backendReportRows": schema_counts.get("backendReportRows", 0),
            "sampleReports": instance_counts.get("sampleReports", 0),
            "invalidCases": instance_counts.get("invalidCases", 0),
            "runtimeReadySourceCategories": runtime_ready_source_categories,
            "runtimeReadyDerivedCategories": runtime_ready_derived_categories,
            "runtimeReadyBackends": runtime_ready_backends,
            "runtimeReadyToolInputs": runtime_ready_tool_inputs,
            "runtimeReadyBuildRows": runtime_ready_build_rows,
            "runtimeReadyHashRows": runtime_ready_hash_rows,
            "runtimeReadyReportRows": runtime_ready_report_rows,
            "runtimeReadySampleReports": runtime_ready_sample_reports,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(INVENTORY_REPORT),
            repo_relative(REPRODUCIBLE_MANIFEST_REPORT),
            repo_relative(SCHEMA_FOUNDATION_REPORT),
            repo_relative(INSTANCE_CONTRACT_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase5ContentPipelineFoundationAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase5ContentPipelineFoundationAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase5ContentPipelineFoundationAcceptanceReport.readyToAccept must be true when status is pass")
    for key in (
        "runtimeAssetLoadingBehaviorChanged",
        "runtimeReadySourceCategories",
        "runtimeReadyDerivedCategories",
        "runtimeReadyBackends",
        "runtimeReadyToolInputs",
        "runtimeReadyBuildRows",
        "runtimeReadyHashRows",
        "runtimeReadyReportRows",
        "runtimeReadySampleReports",
    ):
        expected = False if key == "runtimeAssetLoadingBehaviorChanged" else 0
        if milestone.get(key) != expected:
            errors.append(f"phase5ContentPipelineFoundationAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "contentPipelineInventory",
        "reproducibleAssetBuildManifest",
        "assetBuildReportSchemaFoundation",
        "assetBuildReportInstanceContract",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase5ContentPipelineFoundationAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeAssetLoadingBehaviorChanged']}: `{report['milestone']['runtimeAssetLoadingBehaviorChanged']}`",
        f"- {labels['runtimeReadyBackends']}: `{report['milestone']['runtimeReadyBackends']}`",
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
    if source == "milestone.runtimeAssetLoadingBehaviorChanged":
        return report["milestone"]["runtimeAssetLoadingBehaviorChanged"]
    if source == "milestone.runtimeReadySourceCategories":
        return report["milestone"]["runtimeReadySourceCategories"]
    if source == "milestone.runtimeReadyDerivedCategories":
        return report["milestone"]["runtimeReadyDerivedCategories"]
    if source == "milestone.runtimeReadyBackends":
        return report["milestone"]["runtimeReadyBackends"]
    if source == "milestone.runtimeReadyToolInputs":
        return report["milestone"]["runtimeReadyToolInputs"]
    if source == "milestone.runtimeReadyBuildRows":
        return report["milestone"]["runtimeReadyBuildRows"]
    if source == "milestone.runtimeReadyHashRows":
        return report["milestone"]["runtimeReadyHashRows"]
    if source == "milestone.runtimeReadyReportRows":
        return report["milestone"]["runtimeReadyReportRows"]
    if source == "milestone.runtimeReadySampleReports":
        return report["milestone"]["runtimeReadySampleReports"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 5 summary source: {source}")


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
