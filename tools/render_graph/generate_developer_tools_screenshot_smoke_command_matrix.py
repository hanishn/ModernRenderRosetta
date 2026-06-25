#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from itertools import product
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, load_json, repo_relative


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.schema.json"
ARTIFACT_MANIFEST = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json"
PLATFORM_INVENTORY = ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.json"
PHASE8_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_FRESH_ARTIFACTS = [
    "docs/render-graph/developer-tools-platform-inventory.json",
    "docs/render-graph/developer-tools-screenshot-smoke-artifact-manifest.json",
]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_READINESS_GATES = ["runtime-unchanged", "tool-schema-validate", "tool-screenshot-smoke"]
SEVERITY_VALUES = ["blocker", "critical", "major", "minor", "info"]
PRIORITY_VALUES = ["critical", "high", "medium", "low", "none"]
REQUIRED_AUDIT_PATHS = ["hashPath", "logPath", "metadataPath", "reproCommandPath"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def _format_template(template: str, scenario: str, backend: str, viewport: str, mode: str) -> str:
    return template.format(scenario=scenario, backend=backend, viewport=viewport, mode=mode)


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "developerToolsScreenshotSmokeCommandMatrixSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    for key in (
        "commandMatrixRuntimeBehaviorChanged",
        "commandMatrixRuntimeAuthoritative",
        "executableRowsAllowed",
        "subjectiveQualityClaimsAllowed",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.policy.{key} must be false")
    for key in (
        "dataDrivenCommandDefinitionsRequired",
        "allModesRequiredAcrossAllCells",
        "dryRunOnly",
        "failHardOnInvalidMatrix",
        "modeSpecificArtifactsRequired",
        "commonAuditPathsRequired",
        "severityPriorityRequired",
        "commercialRelevanceRequired",
        "rowOverridesAllowedWithReason",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.policy.{key} must be true")

    audit_templates = source.get("commonAuditPathTemplates", {})
    for key in REQUIRED_AUDIT_PATHS:
        template = str(audit_templates.get(key, ""))
        if not template:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.commonAuditPathTemplates.{key} must be non-empty")
        for token in ("{backend}", "{viewport}", "{scenario}", "{mode}"):
            if token not in template:
                errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.commonAuditPathTemplates.{key} must include {token}")

    command_template = str(source.get("commandTemplate", ""))
    for token in ("{backend}", "{viewport}", "{scenario}", "{mode}"):
        if token not in command_template:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.commandTemplate must include {token}")
    if not source.get("blockedReason"):
        errors.append("developerToolsScreenshotSmokeCommandMatrixSource.blockedReason must be non-empty")
    if not source.get("requiredRunnerCapabilities"):
        errors.append("developerToolsScreenshotSmokeCommandMatrixSource.requiredRunnerCapabilities must be non-empty")

    mode_ids = [row.get("id") for row in source.get("captureModeRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows", mode_ids))
    if len(mode_ids) != 24:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows must contain 24 modes: {len(mode_ids)}")
    for row in source.get("captureModeRows", []):
        mode_id = row.get("id")
        if row.get("severity") not in SEVERITY_VALUES:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.severity is invalid")
        if row.get("priority") not in PRIORITY_VALUES:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.priority is invalid")
        for key in ("priorityReason", "failureImpact", "commercialRelevance", "shippingUseCase"):
            value = str(row.get(key, "")).strip()
            if len(value) < 24 or value.lower() in VAGUE_RELEVANCE:
                errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.{key} must be concrete")
        if row.get("broadHardwareRelevance") is not True:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.broadHardwareRelevance must be true")
        if row.get("researchOnly") is not False:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.researchOnly must be false")
        if row.get("backendPortabilityRequired") is not True:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.backendPortabilityRequired must be true")
        if not row.get("outputs"):
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.{mode_id}.outputs must be non-empty")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.roadmap.phase references unknown milestone: {roadmap.get('phase')}")
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("developerToolsScreenshotSmokeCommandMatrixSource.roadmap.acceptanceGates must match Phase 9 gates")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(
            "developerToolsScreenshotSmokeCommandMatrixSource.roadmap.requiredAcceptedDependencies must be "
            f"{REQUIRED_DEPENDENCIES}"
        )
    if roadmap.get("requiredFreshArtifacts") != REQUIRED_FRESH_ARTIFACTS:
        errors.append(
            "developerToolsScreenshotSmokeCommandMatrixSource.roadmap.requiredFreshArtifacts must be "
            f"{REQUIRED_FRESH_ARTIFACTS}"
        )
    if status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("developerToolsScreenshotSmokeCommandMatrixSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not PHASE8_ACCEPTANCE_REPORT.exists():
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource missing Phase 8 report: {repo_relative(PHASE8_ACCEPTANCE_REPORT)}")
    else:
        report = load_json(PHASE8_ACCEPTANCE_REPORT)
        milestone = report.get("milestone", {})
        if report.get("status") != "pass" or milestone.get("roadmapStatus") != "accepted":
            errors.append("developerToolsScreenshotSmokeCommandMatrixSource requires accepted passing Phase 8 acceptance report")
    if not PLATFORM_INVENTORY.exists():
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource missing platform inventory: {repo_relative(PLATFORM_INVENTORY)}")
    else:
        inventory = load_json(PLATFORM_INVENTORY)
        if inventory.get("counts", {}).get("screenshotSmokeWorkflows", 0) < 1:
            errors.append("developerToolsScreenshotSmokeCommandMatrixSource platform inventory must include screenshot smoke workflow")
    if not ARTIFACT_MANIFEST.exists():
        errors.append(f"developerToolsScreenshotSmokeCommandMatrixSource missing artifact manifest: {repo_relative(ARTIFACT_MANIFEST)}")
    else:
        manifest = load_json(ARTIFACT_MANIFEST)
        if manifest.get("roadmap", {}).get("phase") != source.get("roadmap", {}).get("phase"):
            errors.append("developerToolsScreenshotSmokeCommandMatrixSource artifact manifest phase must match source phase")
        if manifest.get("counts", {}).get("matrixCells") != 27:
            errors.append("developerToolsScreenshotSmokeCommandMatrixSource artifact manifest must define 27 base matrix cells")
    return errors


def build_command_rows(source: dict[str, Any], artifact_manifest: dict[str, Any]) -> list[dict[str, Any]]:
    scenarios = [row["id"] for row in artifact_manifest["scenarioRows"]]
    backends = [row["backend"] for row in artifact_manifest["backendRows"]]
    viewports = [row["id"] for row in artifact_manifest["viewportRows"]]
    rows: list[dict[str, Any]] = []
    for scenario, backend, viewport, mode in product(scenarios, backends, viewports, source["captureModeRows"]):
        mode_id = mode["id"]
        format_args = {"scenario": scenario, "backend": backend, "viewport": viewport, "mode": mode_id}
        audit_paths = {
            key: template.format(**format_args)
            for key, template in source["commonAuditPathTemplates"].items()
        }
        output_paths = [
            f"build/screenshot-smoke/{backend}/{viewport}/{scenario}/{mode_id}/{output}"
            for output in mode["outputs"]
        ]
        rows.append({
            "id": f"{scenario}::{backend}::{viewport}::{mode_id}",
            "scenario": scenario,
            "backend": backend,
            "viewport": viewport,
            "mode": mode_id,
            "command": source["commandTemplate"].format(**format_args),
            "executableNow": False,
            "blockedReason": source["blockedReason"],
            "requiredRunnerCapabilities": source["requiredRunnerCapabilities"],
            "auditPaths": audit_paths,
            "outputPaths": output_paths,
            "severity": mode["severity"],
            "priority": mode["priority"],
            "override": None,
        })
    return rows


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    artifact_manifest = load_json(ARTIFACT_MANIFEST)
    command_rows = build_command_rows(source, artifact_manifest)
    scenarios = {row["id"] for row in artifact_manifest["scenarioRows"]}
    backends = {row["backend"] for row in artifact_manifest["backendRows"]}
    viewports = {row["id"] for row in artifact_manifest["viewportRows"]}
    expected_rows = len(source["captureModeRows"]) * len(scenarios) * len(backends) * len(viewports)
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceMatrix": repo_relative(source_path),
        "sourceArtifactManifest": repo_relative(ARTIFACT_MANIFEST),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "commonAuditPathTemplates": source["commonAuditPathTemplates"],
        "requiredRunnerCapabilities": source["requiredRunnerCapabilities"],
        "captureModeRows": source["captureModeRows"],
        "commandRows": command_rows,
        "counts": {
            "captureModes": len(source["captureModeRows"]),
            "scenarios": len(scenarios),
            "backends": len(backends),
            "viewports": len(viewports),
            "commandRows": len(command_rows),
            "expectedCommandRows": expected_rows,
            "executableRows": sum(1 for row in command_rows if row["executableNow"]),
            "blockedRows": sum(1 for row in command_rows if row["blockedReason"]),
            "commonAuditPathRows": sum(1 for row in command_rows if sorted(row["auditPaths"]) == REQUIRED_AUDIT_PATHS),
            "modeSpecificOutputRows": sum(1 for row in command_rows if row["outputPaths"]),
            "subjectiveQualityClaims": 0,
            "researchOnlyModes": sum(1 for row in source["captureModeRows"] if row["researchOnly"]),
            "commercialRelevanceRows": sum(1 for row in source["captureModeRows"] if row["commercialRelevance"]),
            "severityPriorityRows": sum(1 for row in source["captureModeRows"] if row["severity"] and row["priority"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "developerToolsScreenshotSmokeCommandMatrix")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrix.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("commandRows") != counts.get("expectedCommandRows"):
        errors.append("developerToolsScreenshotSmokeCommandMatrix commandRows must match expected Cartesian product")
    if counts.get("commandRows") != 648:
        errors.append(f"developerToolsScreenshotSmokeCommandMatrix must contain 648 command rows: {counts.get('commandRows')}")
    if counts.get("executableRows") != 0:
        errors.append("developerToolsScreenshotSmokeCommandMatrix.executableRows must remain 0")
    for key in ("blockedRows", "commonAuditPathRows", "modeSpecificOutputRows"):
        if counts.get(key) != counts.get("commandRows"):
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.{key} must match commandRows")
    for key in ("subjectiveQualityClaims", "researchOnlyModes"):
        if counts.get(key) != 0:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.{key} must remain 0")
    if counts.get("commercialRelevanceRows") != counts.get("captureModes"):
        errors.append("developerToolsScreenshotSmokeCommandMatrix modes must all include commercial relevance")
    if counts.get("severityPriorityRows") != counts.get("captureModes"):
        errors.append("developerToolsScreenshotSmokeCommandMatrix modes must all include severity and priority")
    row_ids = [row.get("id") for row in report.get("commandRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeCommandMatrix.commandRows", row_ids))
    for row in report.get("commandRows", []):
        row_id = row.get("id")
        if row.get("executableNow") is not False:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.commandRows.{row_id}.executableNow must be false")
        if not row.get("blockedReason"):
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.commandRows.{row_id}.blockedReason must be non-empty")
        if sorted(row.get("auditPaths", {})) != REQUIRED_AUDIT_PATHS:
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.commandRows.{row_id}.auditPaths must include common audit paths")
        if not row.get("outputPaths"):
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.commandRows.{row_id}.outputPaths must be non-empty")
        if not row.get("command"):
            errors.append(f"developerToolsScreenshotSmokeCommandMatrix.commandRows.{row_id}.command must be non-empty")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Developer Tools Screenshot Smoke Command Matrix",
        "",
        "Generated from `data/render-graph/developer-tools-screenshot-smoke-command-matrix.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Capture modes: `{counts['captureModes']}`",
        f"- Command rows: `{counts['commandRows']}`",
        f"- Executable rows: `{counts['executableRows']}`",
        f"- Blocked rows: `{counts['blockedRows']}`",
        f"- Runtime behavior changed: `{report['policy']['commandMatrixRuntimeBehaviorChanged']}`",
        "",
        "## Capture Modes",
        "",
        "| Mode | Category | Severity | Priority | Outputs |",
        "|---|---|---|---|---|",
    ]
    for mode in report["captureModeRows"]:
        lines.append(
            f"| `{mode['id']}` | `{mode['category']}` | `{mode['severity']}` | "
            f"`{mode['priority']}` | `{', '.join(mode['outputs'])}` |"
        )
    lines.extend(["", "## Backend Summary", "", "| Backend | Rows |", "|---|---|"])
    for backend in sorted({row["backend"] for row in report["commandRows"]}):
        lines.append(f"| `{backend}` | `{sum(1 for row in report['commandRows'] if row['backend'] == backend)}` |")
    lines.extend(["", "## Mode Summary", "", "| Mode | Rows | Executable |", "|---|---|---|"])
    for mode in report["captureModeRows"]:
        rows = [row for row in report["commandRows"] if row["mode"] == mode["id"]]
        executable = sum(1 for row in rows if row["executableNow"])
        lines.append(f"| `{mode['id']}` | `{len(rows)}` | `{executable}` |")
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


def load_valid_report(source_path: Path = DEFAULT_SOURCE) -> tuple[dict[str, Any], list[str]]:
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    return report, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    report, errors = load_valid_report(source_path)
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated developer tools screenshot smoke command matrix: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "captureModes": report["counts"]["captureModes"],
        "commandRows": report["counts"]["commandRows"],
        "expectedCommandRows": report["counts"]["expectedCommandRows"],
        "executableRows": report["counts"]["executableRows"],
        "blockedRows": report["counts"]["blockedRows"],
        "subjectiveQualityClaims": report["counts"]["subjectiveQualityClaims"],
        "researchOnlyModes": report["counts"]["researchOnlyModes"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
