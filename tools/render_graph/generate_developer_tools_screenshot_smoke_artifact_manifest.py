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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json"
SOURCE_SCHEMA_PATH = (
    ROOT / "schemas" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest-source.schema.json"
)
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.schema.json"
PHASE8_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json"
PLATFORM_INVENTORY = ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.json"
OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_FRESH_ARTIFACTS = ["docs/render-graph/developer-tools-platform-inventory.json"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_VIEWPORTS = ["desktop-1080p", "mobile-portrait", "wide-desktop"]
REQUIRED_CAPTURE_ARTIFACTS = [
    "backend",
    "capture-path",
    "hash",
    "metadata-path",
    "repro-command",
    "scenario-id",
    "viewport",
]
REQUIRED_METADATA = [
    "backend",
    "capturePath",
    "driverIdentity",
    "hash",
    "metadataPath",
    "reproCommand",
    "scenarioId",
    "timestamp",
    "viewport",
]
REQUIRED_FRESHNESS_ROWS = ["driver-identity", "source-data-hash", "tool-version-hash"]
REQUIRED_READINESS_GATES = ["runtime-unchanged", "tool-schema-validate", "tool-screenshot-smoke"]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(
        source,
        load_json(SOURCE_SCHEMA_PATH),
        "developerToolsScreenshotSmokeArtifactManifestSource",
    )
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    for key in (
        "screenshotRuntimeBehaviorChanged",
        "screenshotArtifactsRuntimeAuthoritative",
        "subjectiveQualityClaimsAllowed",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.policy.{key} must be false")
    for key in (
        "dataDrivenCaptureDefinitionsRequired",
        "metadataRequired",
        "reproCommandsRequired",
        "backendViewportMatrixRequired",
        "freshnessValidationRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.policy.{key} must be true")

    artifact_ids = [row.get("id") for row in source.get("captureArtifactRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows", artifact_ids))
    if sorted(artifact_ids) != REQUIRED_CAPTURE_ARTIFACTS:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows must cover "
            f"{REQUIRED_CAPTURE_ARTIFACTS}: {sorted(artifact_ids)}"
        )
    metadata_ids = [row.get("id") for row in source.get("metadataRows", [])]
    for row in source.get("captureArtifactRows", []):
        artifact_id = row.get("id")
        if row.get("schemaBacked") is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows.{artifact_id}.schemaBacked must be true")
        if row.get("humanReviewRequired") is not True:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows.{artifact_id}.humanReviewRequired must be true"
            )
        if row.get("runtimeAuthoritative") is not False:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows.{artifact_id}.runtimeAuthoritative must be false"
            )
        if row.get("requiredMetadataField") not in metadata_ids:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows.{artifact_id}.requiredMetadataField "
                "must reference metadataRows"
            )

    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeArtifactManifestSource.metadataRows", metadata_ids))
    if sorted(metadata_ids) != REQUIRED_METADATA:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.metadataRows must cover "
            f"{REQUIRED_METADATA}: {sorted(metadata_ids)}"
        )
    for row in source.get("metadataRows", []):
        metadata_id = row.get("id")
        if row.get("required") is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.{metadata_id}.required must be true")
        if row.get("freshnessCritical") is not True:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.{metadata_id}.freshnessCritical must be true"
            )
        if row.get("humanTweakable") is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.{metadata_id}.humanTweakable must be true")

    viewport_ids = [row.get("id") for row in source.get("viewportRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeArtifactManifestSource.viewportRows", viewport_ids))
    if sorted(viewport_ids) != REQUIRED_VIEWPORTS:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.viewportRows must cover "
            f"{REQUIRED_VIEWPORTS}: {sorted(viewport_ids)}"
        )
    for row in source.get("viewportRows", []):
        viewport_id = row.get("id")
        if row.get("humanTweakable") is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.viewportRows.{viewport_id}.humanTweakable must be true")

    backend_ids = [row.get("backend") for row in source.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.backendRows must cover "
            f"{REQUIRED_BACKENDS}: {sorted(backend_ids)}"
        )
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("developerToolsScreenshotSmokeArtifactManifestSource.backendRows contains duplicate backends")
    for row in source.get("backendRows", []):
        backend = row.get("backend")
        if "capture" not in str(row.get("captureContract", "")):
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.backendRows.{backend}.captureContract must require capture"
            )
        if row.get("runtimeImplementationReady") is not False:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.backendRows.{backend}.runtimeImplementationReady must be false"
            )

    scenario_ids = [row.get("id") for row in source.get("scenarioRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows", scenario_ids))
    for row in source.get("scenarioRows", []):
        scenario_id = row.get("id")
        if sorted(row.get("requiredBackends", [])) != REQUIRED_BACKENDS:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.{scenario_id}.requiredBackends "
                "must cover dx12, vulkan, webgpu exactly"
            )
        if sorted(row.get("requiredViewports", [])) != REQUIRED_VIEWPORTS:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.{scenario_id}.requiredViewports "
                "must cover required viewport rows exactly"
            )
        command_template = str(row.get("reproCommandTemplate", ""))
        if "{backend}" not in command_template or "{viewport}" not in command_template:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.{scenario_id}.reproCommandTemplate "
                "must include {backend} and {viewport}"
            )
        if row.get("subjectiveQualityClaim") is not False:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.{scenario_id}.subjectiveQualityClaim must be false"
            )
        if row.get("runtimeImplementationReady") is not False:
            errors.append(
                f"developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.{scenario_id}.runtimeImplementationReady must be false"
            )

    freshness_ids = [row.get("id") for row in source.get("freshnessRows", [])]
    errors.extend(_duplicate_errors("developerToolsScreenshotSmokeArtifactManifestSource.freshnessRows", freshness_ids))
    if sorted(freshness_ids) != REQUIRED_FRESHNESS_ROWS:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.freshnessRows must cover "
            f"{REQUIRED_FRESHNESS_ROWS}: {sorted(freshness_ids)}"
        )
    for row in source.get("freshnessRows", []):
        freshness_id = row.get("id")
        if row.get("required") is not True:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.freshnessRows.{freshness_id}.required must be true")
        if row.get("failureMode") != "fail":
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.freshnessRows.{freshness_id}.failureMode must be fail")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_READINESS_GATES:
        if gate_id not in gate_ids:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if roadmap.get("phase") not in milestone_ids:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.roadmap.phase references unknown milestone: "
            f"{roadmap.get('phase')}"
        )
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("developerToolsScreenshotSmokeArtifactManifestSource.roadmap.acceptanceGates must match Phase 9 gates")
    dependencies = roadmap.get("requiredAcceptedDependencies", [])
    if dependencies != REQUIRED_DEPENDENCIES:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.roadmap.requiredAcceptedDependencies must be "
            f"{REQUIRED_DEPENDENCIES}"
        )
    if roadmap.get("requiredFreshArtifacts") != REQUIRED_FRESH_ARTIFACTS:
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource.roadmap.requiredFreshArtifacts must be "
            f"{REQUIRED_FRESH_ARTIFACTS}"
        )
    if status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("developerToolsScreenshotSmokeArtifactManifestSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in dependencies:
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"developerToolsScreenshotSmokeArtifactManifestSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not PHASE8_ACCEPTANCE_REPORT.exists():
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource missing Phase 8 acceptance report: "
            f"{repo_relative(PHASE8_ACCEPTANCE_REPORT)}"
        )
    else:
        report = load_json(PHASE8_ACCEPTANCE_REPORT)
        milestone = report.get("milestone", {})
        if report.get("status") != "pass" or milestone.get("id") != "phase-8-vfx-sequencing":
            errors.append("developerToolsScreenshotSmokeArtifactManifestSource requires passing Phase 8 acceptance report")
        if milestone.get("roadmapStatus") != "accepted":
            errors.append("developerToolsScreenshotSmokeArtifactManifestSource requires accepted Phase 8 roadmap status")
        if milestone.get("runtimeVfxBehaviorChanged") is not False:
            errors.append("phase8VfxSequencingAcceptanceReport.runtimeVfxBehaviorChanged must remain false")
    if not PLATFORM_INVENTORY.exists():
        errors.append(
            "developerToolsScreenshotSmokeArtifactManifestSource missing fresh platform inventory: "
            f"{repo_relative(PLATFORM_INVENTORY)}"
        )
    else:
        inventory = load_json(PLATFORM_INVENTORY)
        if inventory.get("id") != "phase-9-developer-tools-platform-inventory":
            errors.append("developerToolsScreenshotSmokeArtifactManifestSource requires Phase 9 developer tools platform inventory")
        if inventory.get("roadmap", {}).get("phase") != source.get("roadmap", {}).get("phase"):
            errors.append("developerToolsScreenshotSmokeArtifactManifestSource platform inventory phase must match source phase")
        if inventory.get("counts", {}).get("screenshotSmokeWorkflows", 0) < 1:
            errors.append("developerToolsScreenshotSmokeArtifactManifestSource platform inventory must include screenshot smoke workflow")
        if inventory.get("counts", {}).get("runtimeReadyTools") != 0:
            errors.append("developerToolsPlatformInventory.runtimeReadyTools must remain 0")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "captureArtifactRows": source["captureArtifactRows"],
        "metadataRows": source["metadataRows"],
        "viewportRows": source["viewportRows"],
        "backendRows": source["backendRows"],
        "scenarioRows": source["scenarioRows"],
        "freshnessRows": source["freshnessRows"],
        "counts": {
            "captureArtifactRows": len(source["captureArtifactRows"]),
            "metadataRows": len(source["metadataRows"]),
            "viewportRows": len(source["viewportRows"]),
            "backendRows": len(source["backendRows"]),
            "scenarioRows": len(source["scenarioRows"]),
            "freshnessRows": len(source["freshnessRows"]),
            "schemaBackedArtifacts": sum(1 for row in source["captureArtifactRows"] if row["schemaBacked"]),
            "humanReviewArtifacts": sum(1 for row in source["captureArtifactRows"] if row["humanReviewRequired"]),
            "runtimeAuthoritativeArtifacts": sum(1 for row in source["captureArtifactRows"] if row["runtimeAuthoritative"]),
            "requiredMetadataRows": sum(1 for row in source["metadataRows"] if row["required"]),
            "freshnessCriticalMetadataRows": sum(1 for row in source["metadataRows"] if row["freshnessCritical"]),
            "humanTweakableMetadataRows": sum(1 for row in source["metadataRows"] if row["humanTweakable"]),
            "humanTweakableViewports": sum(1 for row in source["viewportRows"] if row["humanTweakable"]),
            "matrixCells": len(source["scenarioRows"]) * len(source["backendRows"]) * len(source["viewportRows"]),
            "scenarioReproCommands": sum(1 for row in source["scenarioRows"] if row["reproCommandTemplate"]),
            "subjectiveQualityClaims": sum(1 for row in source["scenarioRows"] if row["subjectiveQualityClaim"]),
            "runtimeReadyBackends": sum(1 for row in source["backendRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyScenarios": sum(1 for row in source["scenarioRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "developerToolsScreenshotSmokeArtifactManifest")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"developerToolsScreenshotSmokeArtifactManifest.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("schemaBackedArtifacts") != counts.get("captureArtifactRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest artifacts must all be schema backed")
    if counts.get("humanReviewArtifacts") != counts.get("captureArtifactRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest artifacts must all require human review")
    if counts.get("requiredMetadataRows") != counts.get("metadataRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest metadata rows must all be required")
    if counts.get("freshnessCriticalMetadataRows") != counts.get("metadataRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest metadata rows must all be freshness critical")
    if counts.get("humanTweakableMetadataRows") != counts.get("metadataRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest metadata rows must all be human tweakable")
    if counts.get("humanTweakableViewports") != counts.get("viewportRows"):
        errors.append("developerToolsScreenshotSmokeArtifactManifest viewports must all be human tweakable")
    for key in ("runtimeAuthoritativeArtifacts", "subjectiveQualityClaims", "runtimeReadyBackends", "runtimeReadyScenarios"):
        if counts.get(key) != 0:
            errors.append(f"developerToolsScreenshotSmokeArtifactManifest.{key} must remain 0")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Developer Tools Screenshot Smoke Artifact Manifest",
        "",
        "Generated from `data/render-graph/developer-tools-screenshot-smoke-artifact-manifest.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Screenshot runtime behavior changed: `{report['policy']['screenshotRuntimeBehaviorChanged']}`",
        f"- Data-driven capture definitions required: `{report['policy']['dataDrivenCaptureDefinitionsRequired']}`",
        f"- Metadata required: `{report['policy']['metadataRequired']}`",
        f"- Repro commands required: `{report['policy']['reproCommandsRequired']}`",
        f"- Backend viewport matrix required: `{report['policy']['backendViewportMatrixRequired']}`",
        f"- Subjective quality claims allowed: `{report['policy']['subjectiveQualityClaimsAllowed']}`",
        "",
        "## Capture Artifacts",
        "",
        "| Artifact | Path pattern | Metadata field | Schema backed | Runtime authoritative |",
        "|---|---|---|---|---|",
    ]
    for row in report["captureArtifactRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['pathPattern']}` | `{row['requiredMetadataField']}` | "
            f"`{row['schemaBacked']}` | `{row['runtimeAuthoritative']}` |"
        )
    lines.extend(["", "## Metadata", "", "| Field | Type | Required | Freshness critical |", "|---|---|---|---|"])
    for row in report["metadataRows"]:
        lines.append(f"| `{row['id']}` | `{row['type']}` | `{row['required']}` | `{row['freshnessCritical']}` |")
    lines.extend(["", "## Viewports", "", "| Viewport | Size | Role | Human tweakable |", "|---|---|---|---|"])
    for row in report["viewportRows"]:
        lines.append(f"| `{row['id']}` | `{row['width']}x{row['height']}` | `{row['role']}` | `{row['humanTweakable']}` |")
    lines.extend(["", "## Backends", "", "| Backend | Role | Output | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendRows"]:
        lines.append(f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredOutput']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Scenarios", "", "| Scenario | Category | Runtime ready | Repro template |", "|---|---|---|---|"])
    for row in report["scenarioRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['category']}` | `{row['runtimeImplementationReady']}` | "
            f"`{row['reproCommandTemplate']}` |"
        )
    lines.extend(["", "## Freshness", "", "| Check | Failure mode | Evidence |", "|---|---|---|"])
    for row in report["freshnessRows"]:
        lines.append(f"| `{row['id']}` | `{row['failureMode']}` | {row['evidence']} |")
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
        errors.extend(f"stale generated developer tools screenshot smoke artifact manifest: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "captureArtifactRows": report["counts"]["captureArtifactRows"],
        "metadataRows": report["counts"]["metadataRows"],
        "viewportRows": report["counts"]["viewportRows"],
        "backendRows": report["counts"]["backendRows"],
        "scenarioRows": report["counts"]["scenarioRows"],
        "freshnessRows": report["counts"]["freshnessRows"],
        "matrixCells": report["counts"]["matrixCells"],
        "subjectiveQualityClaims": report["counts"]["subjectiveQualityClaims"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
        "runtimeReadyScenarios": report["counts"]["runtimeReadyScenarios"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
