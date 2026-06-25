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
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, load_json, repo_relative


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "developer-tools-platform-inventory.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "developer-tools-platform-inventory-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "developer-tools-platform-inventory.schema.json"
PHASE8_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_TOOL_CATEGORIES = ["artifact", "orchestration", "repro", "schema", "screenshot"]
REQUIRED_WORKFLOW_CATEGORIES = ["agent-audit", "backend-parity", "local-dev", "visual-inspection"]
REQUIRED_READINESS_GATES = ["runtime-unchanged", "tool-schema-validate", "tool-screenshot-smoke"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "developerToolsPlatformInventorySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"developerToolsPlatformInventorySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("toolRuntimeBehaviorChanged") is not False:
        errors.append("developerToolsPlatformInventorySource.policy.toolRuntimeBehaviorChanged must be false")
    if policy.get("toolsRuntimeAuthoritative") is not False:
        errors.append("developerToolsPlatformInventorySource.policy.toolsRuntimeAuthoritative must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("developerToolsPlatformInventorySource.policy.researchOnlyFeaturesAllowed must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("developerToolsPlatformInventorySource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "dataDrivenToolDefinitionsRequired",
        "schemaBackedWorkflowsRequired",
        "reproCommandsRequired",
        "artifactManifestRequired",
        "screenshotSmokeRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"developerToolsPlatformInventorySource.policy.{key} must be true")

    tool_ids = [row.get("id") for row in source.get("toolRows", [])]
    errors.extend(_duplicate_errors("developerToolsPlatformInventorySource.toolRows", tool_ids))
    tool_categories = sorted(row.get("category") for row in source.get("toolRows", []))
    if tool_categories != REQUIRED_TOOL_CATEGORIES:
        errors.append(
            f"developerToolsPlatformInventorySource.toolRows categories must be {REQUIRED_TOOL_CATEGORIES}: {tool_categories}"
        )
    screenshot_tools = 0
    for row in source.get("toolRows", []):
        tool_id = row.get("id")
        if row.get("acceptanceGate") not in REQUIRED_GATES:
            errors.append(f"developerToolsPlatformInventorySource.toolRows.{tool_id}.acceptanceGate must match Phase 9 gates")
        if row.get("humanTweakable") is not True:
            errors.append(f"developerToolsPlatformInventorySource.toolRows.{tool_id}.humanTweakable must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"developerToolsPlatformInventorySource.toolRows.{tool_id}.runtimeImplementationReady must be false")
        if row.get("acceptanceGate") == "tool-screenshot-smoke":
            screenshot_tools += 1
    if screenshot_tools < 1:
        errors.append("developerToolsPlatformInventorySource.toolRows must include at least one tool-screenshot-smoke row")

    workflow_ids = [row.get("id") for row in source.get("workflowRows", [])]
    errors.extend(_duplicate_errors("developerToolsPlatformInventorySource.workflowRows", workflow_ids))
    workflow_categories = sorted(row.get("category") for row in source.get("workflowRows", []))
    if workflow_categories != REQUIRED_WORKFLOW_CATEGORIES:
        errors.append(
            f"developerToolsPlatformInventorySource.workflowRows categories must be {REQUIRED_WORKFLOW_CATEGORIES}: {workflow_categories}"
        )
    screenshot_workflows = 0
    for row in source.get("workflowRows", []):
        workflow_id = row.get("id")
        if row.get("reproCommandRequired") is not True:
            errors.append(f"developerToolsPlatformInventorySource.workflowRows.{workflow_id}.reproCommandRequired must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"developerToolsPlatformInventorySource.workflowRows.{workflow_id}.runtimeImplementationReady must be false")
        if row.get("screenshotSmokeRequired") is True:
            screenshot_workflows += 1
    if screenshot_workflows < 1:
        errors.append("developerToolsPlatformInventorySource.workflowRows must include at least one screenshot smoke workflow")

    artifact_ids = [row.get("id") for row in source.get("artifactRows", [])]
    errors.extend(_duplicate_errors("developerToolsPlatformInventorySource.artifactRows", artifact_ids))
    for row in source.get("artifactRows", []):
        artifact_id = row.get("id")
        if row.get("schemaBacked") is not True:
            errors.append(f"developerToolsPlatformInventorySource.artifactRows.{artifact_id}.schemaBacked must be true")
        if row.get("humanReviewRequired") is not True:
            errors.append(f"developerToolsPlatformInventorySource.artifactRows.{artifact_id}.humanReviewRequired must be true")
        if row.get("runtimeAuthoritative") is not False:
            errors.append(f"developerToolsPlatformInventorySource.artifactRows.{artifact_id}.runtimeAuthoritative must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"developerToolsPlatformInventorySource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("developerToolsPlatformInventorySource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if "capture" not in str(row.get("screenshotPolicy", "")):
            errors.append(f"developerToolsPlatformInventorySource.backendParityRows.{backend}.screenshotPolicy must require capture")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"developerToolsPlatformInventorySource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"developerToolsPlatformInventorySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"developerToolsPlatformInventorySource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"developerToolsPlatformInventorySource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("developerToolsPlatformInventorySource.roadmap.acceptanceGates must match Phase 9 gates")
    dependencies = roadmap.get("requiredAcceptedDependencies", [])
    if dependencies != REQUIRED_DEPENDENCIES:
        errors.append(f"developerToolsPlatformInventorySource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("developerToolsPlatformInventorySource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in dependencies:
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"developerToolsPlatformInventorySource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    if not PHASE8_ACCEPTANCE_REPORT.exists():
        return [f"developerToolsPlatformInventorySource missing Phase 8 acceptance report: {repo_relative(PHASE8_ACCEPTANCE_REPORT)}"]
    report = load_json(PHASE8_ACCEPTANCE_REPORT)
    milestone = report.get("milestone", {})
    errors: list[str] = []
    if report.get("status") != "pass" or milestone.get("id") != "phase-8-vfx-sequencing" or milestone.get("roadmapStatus") != "accepted":
        errors.append("developerToolsPlatformInventorySource requires accepted passing Phase 8 acceptance report")
    if milestone.get("runtimeVfxBehaviorChanged") is not False:
        errors.append("phase8VfxSequencingAcceptanceReport.runtimeVfxBehaviorChanged must remain false")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "toolRows": source["toolRows"],
        "workflowRows": source["workflowRows"],
        "artifactRows": source["artifactRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "toolRows": len(source["toolRows"]),
            "workflowRows": len(source["workflowRows"]),
            "artifactRows": len(source["artifactRows"]),
            "backendParityRows": len(source["backendParityRows"]),
            "humanTweakableTools": sum(1 for row in source["toolRows"] if row["humanTweakable"]),
            "reproCommandWorkflows": sum(1 for row in source["workflowRows"] if row["reproCommandRequired"]),
            "screenshotSmokeWorkflows": sum(1 for row in source["workflowRows"] if row["screenshotSmokeRequired"]),
            "schemaBackedArtifacts": sum(1 for row in source["artifactRows"] if row["schemaBacked"]),
            "humanReviewArtifacts": sum(1 for row in source["artifactRows"] if row["humanReviewRequired"]),
            "runtimeAuthoritativeArtifacts": sum(1 for row in source["artifactRows"] if row["runtimeAuthoritative"]),
            "runtimeReadyTools": sum(1 for row in source["toolRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyWorkflows": sum(1 for row in source["workflowRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "developerToolsPlatformInventory")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"developerToolsPlatformInventory.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("humanTweakableTools") != counts.get("toolRows"):
        errors.append("developerToolsPlatformInventory tools must all be human tweakable")
    if counts.get("reproCommandWorkflows") != counts.get("workflowRows"):
        errors.append("developerToolsPlatformInventory workflows must all require repro commands")
    if counts.get("schemaBackedArtifacts") != counts.get("artifactRows"):
        errors.append("developerToolsPlatformInventory artifacts must all be schema backed")
    if counts.get("humanReviewArtifacts") != counts.get("artifactRows"):
        errors.append("developerToolsPlatformInventory artifacts must all require human review")
    for key in ("runtimeAuthoritativeArtifacts", "runtimeReadyTools", "runtimeReadyWorkflows", "runtimeReadyBackends"):
        if counts.get(key) != 0:
            errors.append(f"developerToolsPlatformInventory.{key} must remain 0")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Developer Tools Platform Inventory",
        "",
        "Generated from `data/render-graph/developer-tools-platform-inventory.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Tool runtime behavior changed: `{report['policy']['toolRuntimeBehaviorChanged']}`",
        f"- Data-driven tool definitions required: `{report['policy']['dataDrivenToolDefinitionsRequired']}`",
        f"- Schema-backed workflows required: `{report['policy']['schemaBackedWorkflowsRequired']}`",
        f"- Repro commands required: `{report['policy']['reproCommandsRequired']}`",
        f"- Screenshot smoke required: `{report['policy']['screenshotSmokeRequired']}`",
        "",
        "## Tools",
        "",
        "| Tool | Category | Gate | Human tweakable | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["toolRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['acceptanceGate']}` | "
            f"`{row['humanTweakable']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Workflows", "", "| Workflow | Category | Repro required | Screenshot smoke | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["workflowRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['reproCommandRequired']}` | "
            f"`{row['screenshotSmokeRequired']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Artifacts", "", "| Artifact | Path | Schema backed | Human review | Runtime authoritative |", "|---|---|---|---|---|"])
    for row in report["artifactRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['path']}` | `{row['schemaBacked']}` | "
            f"`{row['humanReviewRequired']}` | `{row['runtimeAuthoritative']}` |"
        )
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Screenshot policy | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | "
            f"`{row['screenshotPolicy']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Readiness Gates", "", "| Gate | Status | Evidence |", "|---|---|---|"])
    for gate in report["readinessGates"]:
        lines.append(f"| `{gate['id']}` | `{gate['status']}` | {gate['evidence']} |")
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated developer tools platform inventory artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "toolRows": report["counts"]["toolRows"],
        "workflowRows": report["counts"]["workflowRows"],
        "artifactRows": report["counts"]["artifactRows"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "screenshotSmokeWorkflows": report["counts"]["screenshotSmokeWorkflows"],
        "runtimeReadyTools": report["counts"]["runtimeReadyTools"],
        "runtimeReadyWorkflows": report["counts"]["runtimeReadyWorkflows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
