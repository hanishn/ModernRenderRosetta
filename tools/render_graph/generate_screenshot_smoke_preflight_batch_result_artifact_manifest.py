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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest-source.schema.json"
RESULT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.schema.json"
BATCH_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
RESULT_SCHEMA_REF = "../../../" + repo_relative(RESULT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_ARTIFACT_ROWS = ["default-smoke-batch-result"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightBatchResultArtifactManifestSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource.roadmap.acceptanceGates must match Phase 9 gates")
    policy = source.get("policy", {})
    for key in ("captureExecutionEnabled", "rendererArtifactWritesAllowed", "resultArtifactManifestRuntimeBehaviorChanged", "researchOnlyFeaturesAllowed", "generatedRuntimeHeaderChangeAllowed"):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.policy.{key} must be false")
    for key in ("schemaBackedResultArtifactsRequired", "persistedDryRunEvidenceRequired", "diffableJsonRequired", "executionRequiresExplicitFutureGate", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.policy.{key} must be true")
    rows = source.get("artifactRows", [])
    row_ids = [row.get("id") for row in rows]
    if row_ids != REQUIRED_ARTIFACT_ROWS:
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows must match required artifact row order")
    if len(row_ids) != len(set(row_ids)):
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows contains duplicate ids")
    for row in rows:
        row_id = row.get("id")
        expected_command = f"python tools/screenshot_smoke.py --preflight-validate --batch {row.get('batch')}"
        if row.get("producerCommand") != expected_command:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row_id}.producerCommand must match batch dry-run command")
        if row.get("expectedValidationStatus") == "fail" and len(str(row.get("expectedError", "")).strip()) < 8:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row_id}.expectedError must be concrete")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row_id}.commercialRelevance must be concrete")
        for key in ("persistedDryRunEvidence",):
            if row.get(key) is not True:
                errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row_id}.{key} must be true")
        for key in ("captureArtifact", "rendererArtifactWrite", "researchOnly"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row_id}.{key} must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not BATCH_CONTRACT.exists():
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource missing batch contract: {repo_relative(BATCH_CONTRACT)}")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    if errors:
        return errors
    batch_contract = load_json(BATCH_CONTRACT)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if batch_contract.get("counts", {}).get("batchRows") != 1 or batch_contract.get("counts", {}).get("executableBatchRows") != 0:
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource batch contract must remain blocked")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightBatchResultArtifactManifestSource requires blocked planned Phase 9 acceptance report")
    known_batches = {row["path"]: row for row in batch_contract.get("batchRows", [])}
    for row in source.get("artifactRows", []):
        path = ROOT / row.get("path", "")
        if not path.exists():
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')}.path missing")
            continue
        result = load_json(path)
        errors.extend(
            f"screenshotSmokePreflightBatchResultArtifact.{row.get('id')}: {error}"
            for error in validate_schema_subset(result, load_json(RESULT_SCHEMA_PATH), "screenshotSmokePreflightBatchResultArtifact")
        )
        if result.get("$schema") != RESULT_SCHEMA_REF:
            errors.append(f"screenshotSmokePreflightBatchResultArtifact.{row.get('id')}.$schema must be {RESULT_SCHEMA_REF}")
        if result.get("batch") != row.get("batch") or result.get("batch") not in known_batches:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')}.batch must reference batch contract")
        if result.get("validationStatus") != row.get("expectedValidationStatus"):
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')}.validationStatus must match result")
        if result.get("expectedError") != row.get("expectedError"):
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')}.expectedError must match result")
        counts = result.get("counts", {})
        if counts.get("passed") != row.get("expectedPassRows") or counts.get("failed") != row.get("expectedFailRows"):
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')}.counts must match expected pass/fail rows")
        if result.get("captureExecutionEnabled") is not False or result.get("artifactWritesAllowed") is not False or result.get("rendererCaptureArtifact") is not False:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.{row.get('id')} must not enable execution, writes, or capture artifacts")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    batch_contract = load_json(BATCH_CONTRACT)
    rows = source["artifactRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceBatchContract": repo_relative(BATCH_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "artifactRows": rows,
        "counts": {
            "resultArtifactRows": len(rows),
            "persistedDryRunRows": sum(1 for row in rows if row["persistedDryRunEvidence"]),
            "captureArtifactRows": sum(1 for row in rows if row["captureArtifact"]),
            "rendererArtifactWriteRows": sum(1 for row in rows if row["rendererArtifactWrite"]),
            "runtimeBehaviorChanged": source["policy"]["resultArtifactManifestRuntimeBehaviorChanged"],
            "batchRowsConsumed": batch_contract.get("counts", {}).get("batchRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightBatchResultArtifactManifest")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightBatchResultArtifactManifest.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {"resultArtifactRows": 1, "persistedDryRunRows": 1, "captureArtifactRows": 0, "rendererArtifactWriteRows": 0, "batchRowsConsumed": 1}.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightBatchResultArtifactManifest.{key} must be {expected}")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightBatchResultArtifactManifest.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Batch Result Artifact Manifest",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-batch-result-artifact-manifest.json`. Do not hand-edit.",
        "",
        f"- Result artifact rows: `{report['counts']['resultArtifactRows']}`",
        f"- Persisted dry-run rows: `{report['counts']['persistedDryRunRows']}`",
        f"- Capture artifact rows: `{report['counts']['captureArtifactRows']}`",
        f"- Renderer artifact write rows: `{report['counts']['rendererArtifactWriteRows']}`",
        f"- Runtime behavior changed: `{report['counts']['runtimeBehaviorChanged']}`",
        "",
        "| Row | Path | Batch | Validation Status | Producer Command |",
        "|---|---|---|---|---|",
    ]
    for row in report["artifactRows"]:
        lines.append(f"| `{row['id']}` | `{row['path']}` | `{row['batch']}` | `{row['expectedValidationStatus']}` | `{row['producerCommand']}` |")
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
        errors.extend(f"stale generated screenshot smoke preflight batch result artifact manifest: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "resultArtifactRows": report["counts"]["resultArtifactRows"],
        "persistedDryRunRows": report["counts"]["persistedDryRunRows"],
        "captureArtifactRows": report["counts"]["captureArtifactRows"],
        "rendererArtifactWriteRows": report["counts"]["rendererArtifactWriteRows"],
        "batchRowsConsumed": report["counts"]["batchRowsConsumed"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
