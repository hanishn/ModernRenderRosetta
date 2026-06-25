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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.schema.json"
COMMAND_MATRIX = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
RUNNER_CAPABILITY_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.json"
PREFLIGHT_REQUEST_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_FIXTURES = [
    "valid-vulkan-color-smoke",
    "valid-webgpu-metadata-dry-run",
    "valid-dx12-timing-preflight",
    "valid-unknown-device-with-reason",
    "invalid-backend",
    "invalid-mode",
    "invalid-viewport",
    "invalid-scenario",
    "unknown-device-without-reason",
    "invalid-output-root",
    "missing-expected-artifacts",
    "invalid-timeout-policy",
]
ALLOWED_BACKENDS = {"vulkan", "dx12", "webgpu"}
ALLOWED_VIEWPORTS = {"desktop-720p", "desktop-1080p", "browser-720p"}
ALLOWED_SCENARIOS = {"triangle-baseline", "stats-overlay", "material-smoke"}
ALLOWED_MODES = {"color-screenshot", "metadata-only", "timing-metadata"}
ALLOWED_TIMEOUTS = {"default", "browser-default"}
ALLOWED_UNKNOWN_FIELDS = {"deviceIdentity", "driverIdentity", "runtimeVersion"}
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightRequestFixtureMatrixSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(
            "screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.requiredAcceptedDependencies must be "
            f"{REQUIRED_DEPENDENCIES}"
        )
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.acceptanceGates must match Phase 9 gates")

    policy = source.get("policy", {})
    for key in (
        "captureExecutionEnabled",
        "artifactWritesAllowed",
        "fixtureRuntimeBehaviorChanged",
        "fixtureRuntimeAuthoritative",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.policy.{key} must be false")
    for key in (
        "schemaBackedFixturesRequired",
        "positiveAndNegativeFixturesRequired",
        "negativeFixturesMustNameExpectedError",
        "unknownValuesRequireReason",
        "executionRequiresExplicitFutureGate",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.policy.{key} must be true")

    rows = source.get("fixtureRows", [])
    ids = [row.get("id") for row in rows]
    errors.extend(_duplicate_errors("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows", ids))
    if ids != REQUIRED_FIXTURES:
        errors.append("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows must match required fixture order")
    kinds = {row.get("kind") for row in rows}
    if kinds != {"positive", "negative"}:
        errors.append("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows must include positive and negative fixtures")

    for row in rows:
        row_id = row.get("id")
        kind = row.get("kind")
        expected_error = str(row.get("expectedError", "")).strip()
        unknown_fields = row.get("unknownFields", [])
        unknown_reason = str(row.get("unknownReason", "")).strip()
        if kind == "positive" and expected_error:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.expectedError must be empty")
        if kind == "negative" and len(expected_error) < 8:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.expectedError must be concrete")
        if row.get("executableNow") is not False:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.executableNow must be false")
        if row.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.artifactWritesAllowed must be false")
        if row.get("researchOnly") is not False:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.researchOnly must be false")
        if row.get("broadHardwareRelevance") is not True:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.broadHardwareRelevance must be true")
        if row.get("backendPortabilityRequired") is not True:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.backendPortabilityRequired must be true")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.commercialRelevance must be concrete")
        if str(row.get("validationCommand", "")).strip() != "python tools/render_graph/generate_screenshot_smoke_preflight_request_fixture_matrix.py --check":
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.validationCommand must use the fixture matrix check")
        if any(field not in ALLOWED_UNKNOWN_FIELDS for field in unknown_fields):
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.unknownFields contains unsupported field")
        if unknown_fields and len(unknown_reason) < 24 and kind == "positive":
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.unknownReason must be concrete")
        if kind == "positive":
            if row.get("backend") not in ALLOWED_BACKENDS:
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.backend must be command-matrix backed")
            if row.get("viewport") not in ALLOWED_VIEWPORTS:
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.viewport must be artifact-manifest backed")
            if row.get("scenario") not in ALLOWED_SCENARIOS:
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.scenario must be artifact-manifest backed")
            if row.get("mode") not in ALLOWED_MODES:
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.mode must be command-matrix backed")
            if not row.get("expectedArtifacts"):
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.expectedArtifacts must be non-empty")
            if not str(row.get("outputRoot", "")).startswith("build/screenshot-smoke/"):
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.outputRoot must stay under build/screenshot-smoke")
            if row.get("captureTimeout") not in ALLOWED_TIMEOUTS:
                errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.{row_id}.captureTimeout must be data-defined")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    milestone_ids = {milestone.get("id") for phase in phases.get("phases", []) for milestone in phase.get("milestones", [])}
    if source.get("roadmap", {}).get("phase") not in milestone_ids:
        errors.append(
            "screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.phase references unknown milestone: "
            f"{source.get('roadmap', {}).get('phase')}"
        )
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies() -> list[str]:
    errors: list[str] = []
    for label, path in (
        ("command matrix", COMMAND_MATRIX),
        ("runner capability contract", RUNNER_CAPABILITY_CONTRACT),
        ("preflight request contract", PREFLIGHT_REQUEST_CONTRACT),
        ("Phase 9 report", PHASE9_ACCEPTANCE_REPORT),
    ):
        if not path.exists():
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrixSource missing {label}: {repo_relative(path)}")
    if not errors:
        matrix = load_json(COMMAND_MATRIX)
        runner = load_json(RUNNER_CAPABILITY_CONTRACT)
        preflight = load_json(PREFLIGHT_REQUEST_CONTRACT)
        phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
        if matrix.get("counts", {}).get("commandRows") != 648 or matrix.get("counts", {}).get("executableRows") != 0:
            errors.append("screenshotSmokePreflightRequestFixtureMatrixSource command matrix must have 648 rows and 0 executable rows")
        if runner.get("counts", {}).get("capabilityRows") != 12 or runner.get("counts", {}).get("implementedExecutionCapabilities") != 0:
            errors.append("screenshotSmokePreflightRequestFixtureMatrixSource runner capability contract must remain blocked")
        if preflight.get("counts", {}).get("requestFieldRows") != 16 or preflight.get("counts", {}).get("executablePreflightRows") != 0:
            errors.append("screenshotSmokePreflightRequestFixtureMatrixSource preflight request contract must remain blocked")
        if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
            errors.append("screenshotSmokePreflightRequestFixtureMatrixSource requires blocked planned Phase 9 acceptance report")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    matrix = load_json(COMMAND_MATRIX)
    runner = load_json(RUNNER_CAPABILITY_CONTRACT)
    preflight = load_json(PREFLIGHT_REQUEST_CONTRACT)
    rows = source["fixtureRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceCommandMatrix": repo_relative(COMMAND_MATRIX),
        "sourceRunnerCapabilityContract": repo_relative(RUNNER_CAPABILITY_CONTRACT),
        "sourcePreflightRequestContract": repo_relative(PREFLIGHT_REQUEST_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "fixtureRows": rows,
        "counts": {
            "fixtureRows": len(rows),
            "positiveFixtureRows": sum(1 for row in rows if row["kind"] == "positive"),
            "negativeFixtureRows": sum(1 for row in rows if row["kind"] == "negative"),
            "expectedErrorRows": sum(1 for row in rows if row["expectedError"]),
            "unknownWithReasonRows": sum(1 for row in rows if row["unknownFields"] and row["unknownReason"]),
            "runtimeBehaviorChanged": source["policy"]["fixtureRuntimeBehaviorChanged"],
            "executableFixtureRows": sum(1 for row in rows if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in rows if row["artifactWritesAllowed"]),
            "researchOnlyFixtures": sum(1 for row in rows if row["researchOnly"]),
            "commercialRelevanceRows": sum(1 for row in rows if row["commercialRelevance"]),
            "commandMatrixRows": matrix.get("counts", {}).get("commandRows", 0),
            "commandMatrixExecutableRows": matrix.get("counts", {}).get("executableRows", 0),
            "runnerCapabilityRows": runner.get("counts", {}).get("capabilityRows", 0),
            "runnerImplementedExecutionCapabilities": runner.get("counts", {}).get("implementedExecutionCapabilities", 0),
            "preflightRequestFieldRows": preflight.get("counts", {}).get("requestFieldRows", 0),
            "preflightAllowUnknownRows": preflight.get("counts", {}).get("allowUnknownRows", 0),
            "preflightExecutableRows": preflight.get("counts", {}).get("executablePreflightRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightRequestFixtureMatrix")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestFixtureMatrix.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    expected_counts = {
        "fixtureRows": 12,
        "positiveFixtureRows": 4,
        "negativeFixtureRows": 8,
        "expectedErrorRows": 8,
        "commandMatrixRows": 648,
        "runnerCapabilityRows": 12,
        "preflightRequestFieldRows": 16,
        "preflightAllowUnknownRows": 3,
    }
    for key, expected in expected_counts.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrix.{key} must be {expected}")
    for key in (
        "executableFixtureRows",
        "artifactWriteRowsEnabled",
        "researchOnlyFixtures",
        "commandMatrixExecutableRows",
        "runnerImplementedExecutionCapabilities",
        "preflightExecutableRows",
    ):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokePreflightRequestFixtureMatrix.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightRequestFixtureMatrix.runtimeBehaviorChanged must remain false")
    if counts.get("commercialRelevanceRows") != counts.get("fixtureRows"):
        errors.append("screenshotSmokePreflightRequestFixtureMatrix.fixtures must all include commercial relevance")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# Screenshot Smoke Preflight Request Fixture Matrix",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-request-fixture-matrix.json`. Do not hand-edit.",
        "",
        f"- Roadmap phase: `{report['roadmap']['phase']}`",
        f"- Fixture rows: `{counts['fixtureRows']}`",
        f"- Positive fixture rows: `{counts['positiveFixtureRows']}`",
        f"- Negative fixture rows: `{counts['negativeFixtureRows']}`",
        f"- Executable fixture rows: `{counts['executableFixtureRows']}`",
        f"- Artifact write rows enabled: `{counts['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{counts['runtimeBehaviorChanged']}`",
        "",
        "## Fixtures",
        "",
        "| Fixture | Kind | Backend | Viewport | Scenario | Mode | Expected Error | Executable |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in report["fixtureRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['kind']}` | `{row['backend']}` | `{row['viewport']}` | "
            f"`{row['scenario']}` | `{row['mode']}` | `{row['expectedError']}` | `{row['executableNow']}` |"
        )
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
    errors = [*validate_source(source), *validate_roadmap(source), *validate_dependencies()]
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
        errors.extend(f"stale generated screenshot smoke preflight request fixture matrix: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "fixtureRows": report["counts"]["fixtureRows"],
        "positiveFixtureRows": report["counts"]["positiveFixtureRows"],
        "negativeFixtureRows": report["counts"]["negativeFixtureRows"],
        "expectedErrorRows": report["counts"]["expectedErrorRows"],
        "executableFixtureRows": report["counts"]["executableFixtureRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
        "commandMatrixRows": report["counts"]["commandMatrixRows"],
        "preflightRequestFieldRows": report["counts"]["preflightRequestFieldRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
