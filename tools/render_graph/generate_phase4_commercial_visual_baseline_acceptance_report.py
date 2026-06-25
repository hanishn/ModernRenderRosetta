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


OUTPUT = ROOT / "build" / "qa" / "phase4-commercial-visual-baseline-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase4-commercial-visual-baseline-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase4-commercial-visual-baseline-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase4-commercial-visual-baseline-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase4-commercial-visual-baseline-presentation-policy.schema.json"
MILESTONE_ID = "phase-4-commercial-visual-baseline"
ACCEPTED_DEPENDENCY = "phase-3-pipeline-shader-architecture"
REQUIRED_GATES = ["visual-baseline-goldens", "webgpu-parity"]
EXPECTED_BACKENDS = ["dx12", "vulkan", "webgpu"]
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "commercial-visual-baseline-inventory.json"
GOLDEN_MANIFEST_REPORT = ROOT / "docs" / "render-graph" / "visual-golden-scenario-manifest.json"
PARITY_MATRIX_REPORT = ROOT / "docs" / "render-graph" / "visual-backend-parity-matrix.json"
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
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase4CommercialVisualBaselinePresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase4CommercialVisualBaselinePresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("phase4CommercialVisualBaselinePresentationPolicy.cliSummary.fields keys must be unique")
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
                "runtimeVisualBehaviorChanged": False,
                "runtimeReadyFeatureGroups": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyScenarios": 0,
                "runtimeReadyCategories": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "runtimeVisualBehaviorChanged": False,
        "runtimeReadyFeatureGroups": 0,
        "runtimeReadyBackends": 0,
        "runtimeReadyScenarios": 0,
        "runtimeReadyCategories": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def inventory_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendParityRows", [])
    ok = (
        counts.get("featureGroups") == 6
        and counts.get("visualCategories") == 5
        and counts.get("backendParityRows") == 3
        and counts.get("runtimeReadyFeatureGroups") == 0
        and counts.get("runtimeReadyBackends") == 0
        and counts.get("webgpuCompatibleFeatureGroups") == counts.get("featureGroups")
        and counts.get("broadHardwareFeatureGroups") == counts.get("featureGroups")
        and counts.get("goldenTestCategories") == counts.get("visualCategories")
        and counts.get("webgpuParityCategories") == counts.get("visualCategories")
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeVisualBehaviorChanged") is False
        and policy.get("webgpuProductBaselineRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("researchOnlyFeaturesAllowed") is False
    )
    return ok, f"{counts.get('featureGroups')} feature group(s), {counts.get('visualCategories')} visual categor(ies)"


def golden_manifest_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendCoverageRows", [])
    ok = (
        counts.get("goldenScenarios") == 5
        and counts.get("visualCategoriesCovered") == 5
        and counts.get("backendCoverageRows") == 3
        and counts.get("plannedScenarios") == counts.get("goldenScenarios")
        and counts.get("runtimeReadyScenarios") == 0
        and counts.get("runtimeReadyBackends") == 0
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeVisualBehaviorChanged") is False
        and policy.get("webgpuParityRequired") is True
        and policy.get("broadHardwareOnly") is True
        and report.get("tolerancePolicy", {}).get("webgpuCompatible") is True
        and report.get("tolerancePolicy", {}).get("runtimeImplementationReady") is False
    )
    return ok, f"{counts.get('goldenScenarios')} golden scenario(s), {counts.get('visualCategoriesCovered')} visual categor(ies)"


def parity_matrix_gate(report: dict[str, Any]) -> tuple[bool, str]:
    counts = report.get("counts", {})
    policy = report.get("policy", {})
    backends = report.get("backendRows", [])
    ok = (
        counts.get("backendRows") == 3
        and counts.get("categoryParityRows") == 5
        and counts.get("goldenScenariosCovered") == 5
        and counts.get("runtimeReadyBackends") == 0
        and counts.get("runtimeReadyCategories") == 0
        and counts.get("webgpuCategoryCoverageRows") == counts.get("categoryParityRows")
        and sorted(row.get("backend") for row in backends) == EXPECTED_BACKENDS
        and policy.get("runtimeVisualBehaviorChanged") is False
        and policy.get("webgpuParityRequired") is True
        and policy.get("commercialShippingFeaturesOnly") is True
        and policy.get("backendParityEvidenceRequired") is True
    )
    return ok, f"{counts.get('backendRows')} backend row(s), {counts.get('categoryParityRows')} category parity row(s)"


def roadmap_docs_gate() -> tuple[bool, str]:
    current_status = CURRENT_STATUS_DOC.read_text(encoding="utf-8") if CURRENT_STATUS_DOC.exists() else ""
    backlog = load_json(TASK_BACKLOG_JSON)
    task = next((row for row in backlog.get("tasks", []) if row.get("id") == MILESTONE_ID), {})
    ok = (
        task.get("status") == "accepted"
        and f"`{MILESTONE_ID}` Commercial visual baseline" in current_status
        and "## Accepted" in current_status
    )
    return ok, f"roadmap docs promote {MILESTONE_ID} status to {task.get('status', 'missing')}"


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
        "generate_commercial_visual_baseline_inventory.py",
        "generate_visual_golden_scenario_manifest.py",
        "generate_visual_backend_parity_matrix.py",
    ]
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and quality_gate_commands_available(QUALITY_GATE_REPORT, required)
    return ok, f"quality gate report and manifest are non-failing evidence with {step_count} steps", step_count


def build_report() -> dict[str, Any]:
    milestone, milestone_errors = milestone_record()
    inventory = load_json(INVENTORY_REPORT)
    golden_manifest = load_json(GOLDEN_MANIFEST_REPORT)
    parity_matrix = load_json(PARITY_MATRIX_REPORT)
    inventory_ok, inventory_evidence = inventory_gate(inventory)
    golden_ok, golden_evidence = golden_manifest_gate(golden_manifest)
    parity_ok, parity_evidence = parity_matrix_gate(parity_matrix)
    roadmap_docs_ok, roadmap_docs_evidence = roadmap_docs_gate()
    quality_ok, quality_evidence, quality_steps = quality_gate()
    report_contract_ok = quality_ok
    runtime_ready_feature_groups = int(inventory.get("counts", {}).get("runtimeReadyFeatureGroups", 0))
    runtime_ready_backends = max(
        int(inventory.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(golden_manifest.get("counts", {}).get("runtimeReadyBackends", 0)),
        int(parity_matrix.get("counts", {}).get("runtimeReadyBackends", 0)),
    )
    runtime_ready_scenarios = int(golden_manifest.get("counts", {}).get("runtimeReadyScenarios", 0))
    runtime_ready_categories = int(parity_matrix.get("counts", {}).get("runtimeReadyCategories", 0))
    gates = {
        "roadmapMilestone": gate(not milestone_errors, "roadmap milestone exists, Phase 3 dependency is accepted, and acceptance gates match Phase 4", "python tools/roadmap/validate_roadmap.py"),
        "acceptedDependency": gate(not milestone_errors, f"{ACCEPTED_DEPENDENCY} is accepted before Phase 4 acceptance", "python tools/roadmap/validate_roadmap.py"),
        "commercialVisualInventory": gate(inventory_ok, inventory_evidence, "python tools/render_graph/generate_commercial_visual_baseline_inventory.py --check"),
        "visualGoldenManifest": gate(golden_ok, golden_evidence, "python tools/render_graph/generate_visual_golden_scenario_manifest.py --check"),
        "visualBackendParityMatrix": gate(parity_ok, parity_evidence, "python tools/render_graph/generate_visual_backend_parity_matrix.py --check"),
        "roadmapDocsFresh": gate(roadmap_docs_ok, roadmap_docs_evidence, "python tools/roadmap/generate_roadmap_docs.py --check"),
        "qualityGate": gate(quality_ok, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate(report_contract_ok, quality_evidence, "python tools/check_report_contract.py"),
    }
    errors = [*milestone_errors]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] != "pass")
    ready = not errors and all(row["status"] == "pass" for row in gates.values())
    milestone["readyToAccept"] = ready
    milestone["runtimeReadyFeatureGroups"] = runtime_ready_feature_groups
    milestone["runtimeReadyBackends"] = runtime_ready_backends
    milestone["runtimeReadyScenarios"] = runtime_ready_scenarios
    milestone["runtimeReadyCategories"] = runtime_ready_categories
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if ready else "fail",
        "milestone": milestone,
        "gates": gates,
        "counts": {
            "featureGroups": inventory.get("counts", {}).get("featureGroups", 0),
            "visualCategories": inventory.get("counts", {}).get("visualCategories", 0),
            "goldenScenarios": golden_manifest.get("counts", {}).get("goldenScenarios", 0),
            "backendCoverageRows": golden_manifest.get("counts", {}).get("backendCoverageRows", 0),
            "backendParityRows": parity_matrix.get("counts", {}).get("backendRows", 0),
            "categoryParityRows": parity_matrix.get("counts", {}).get("categoryParityRows", 0),
            "runtimeReadyFeatureGroups": runtime_ready_feature_groups,
            "runtimeReadyBackends": runtime_ready_backends,
            "runtimeReadyScenarios": runtime_ready_scenarios,
            "runtimeReadyCategories": runtime_ready_categories,
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            "data/roadmap/phases.json",
            "data/roadmap/task-export.json",
            repo_relative(INVENTORY_REPORT),
            repo_relative(GOLDEN_MANIFEST_REPORT),
            repo_relative(PARITY_MATRIX_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase4CommercialVisualBaselineAcceptanceReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase4CommercialVisualBaselineAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") == "pass" and milestone.get("readyToAccept") is not True:
        errors.append("phase4CommercialVisualBaselineAcceptanceReport.readyToAccept must be true when status is pass")
    for key in (
        "runtimeVisualBehaviorChanged",
        "runtimeReadyFeatureGroups",
        "runtimeReadyBackends",
        "runtimeReadyScenarios",
        "runtimeReadyCategories",
    ):
        expected = False if key == "runtimeVisualBehaviorChanged" else 0
        if milestone.get(key) != expected:
            errors.append(f"phase4CommercialVisualBaselineAcceptanceReport.{key} must remain {str(expected).lower()}")
    for gate_name in (
        "commercialVisualInventory",
        "visualGoldenManifest",
        "visualBackendParityMatrix",
        "roadmapDocsFresh",
        "qualityGate",
        "reportContract",
    ):
        if report.get("gates", {}).get(gate_name, {}).get("status") != "pass":
            errors.append(f"phase4CommercialVisualBaselineAcceptanceReport.{gate_name} must pass")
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
        f"- {labels['runtimeVisualBehaviorChanged']}: `{report['milestone']['runtimeVisualBehaviorChanged']}`",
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
    if source == "milestone.runtimeVisualBehaviorChanged":
        return report["milestone"]["runtimeVisualBehaviorChanged"]
    if source == "milestone.runtimeReadyFeatureGroups":
        return report["milestone"]["runtimeReadyFeatureGroups"]
    if source == "milestone.runtimeReadyBackends":
        return report["milestone"]["runtimeReadyBackends"]
    if source == "milestone.runtimeReadyScenarios":
        return report["milestone"]["runtimeReadyScenarios"]
    if source == "milestone.runtimeReadyCategories":
        return report["milestone"]["runtimeReadyCategories"]
    if source == "gates.sorted":
        return sorted(report["gates"])
    raise ValueError(f"unsupported Phase 4 summary source: {source}")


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
