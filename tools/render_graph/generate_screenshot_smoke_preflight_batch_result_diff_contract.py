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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.schema.json"
ARTIFACT_MANIFEST = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_DIFF_ROWS = ["default-smoke-batch-result-self-diff"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def semantic_diff_count(baseline: dict[str, Any], candidate: dict[str, Any], semantic_keys: list[str]) -> int:
    return sum(1 for key in semantic_keys if baseline.get(key) != candidate.get(key))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightBatchResultDiffContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.roadmap.acceptanceGates must match Phase 9 gates")
    policy = source.get("policy", {})
    for key in ("captureExecutionEnabled", "rendererArtifactWritesAllowed", "diffRuntimeBehaviorChanged", "researchOnlyFeaturesAllowed", "generatedRuntimeHeaderChangeAllowed"):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.policy.{key} must be false")
    for key in ("schemaBackedDiffRequired", "semanticDriftDetectionRequired", "acceptedDifferencesRequireFutureGate", "executionRequiresExplicitFutureGate", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.policy.{key} must be true")
    semantic_policy = source.get("semanticPolicy", {})
    semantic_key_rows = semantic_policy.get("semanticKeys", [])
    semantic_keys = [row.get("key") if isinstance(row, dict) else None for row in semantic_key_rows]
    if len(semantic_keys) != len(set(semantic_keys)):
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys contains duplicate keys")
    for row in semantic_key_rows:
        if not isinstance(row, dict):
            continue
        key = row.get("key")
        if len(str(row.get("rationale", "")).strip()) < 24:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys.{key}.rationale must be concrete")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys.{key}.commercialRelevance must be concrete")
    coverage_rows = semantic_policy.get("requiredNegativeFixtureCoverage", [])
    coverage_keys = [row.get("semanticKey") for row in coverage_rows]
    coverage_fixture_rows = [row.get("negativeFixtureRow") for row in coverage_rows]
    if len(coverage_keys) != len(set(coverage_keys)):
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage contains duplicate semantic keys")
    if len(coverage_fixture_rows) != len(set(coverage_fixture_rows)):
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage contains duplicate negative fixture rows")
    for key in coverage_keys:
        if key not in semantic_keys:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage.{key} must reference a semantic key")
    required_coverage_keys = [
        row.get("key") for row in semantic_key_rows if isinstance(row, dict) and row.get("negativeFixtureCoverageRequired") is True
    ]
    if coverage_keys != required_coverage_keys:
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage must match required semantic key order")
    rows = source.get("diffRows", [])
    row_ids = [row.get("id") for row in rows]
    if row_ids != REQUIRED_DIFF_ROWS:
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.diffRows must match required diff row order")
    if len(row_ids) != len(set(row_ids)):
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.diffRows contains duplicate ids")
    for row in rows:
        row_id = row.get("id")
        if row.get("diffCommand") != "python tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py --check":
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.diffCommand must match generator check command")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.commercialRelevance must be concrete")
        for key in ("expectedSemanticDifferences", "acceptedDifferences", "blockedDifferences"):
            if row.get(key) != 0:
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.{key} must be 0")
        for key in ("captureExecutionEnabled", "rendererArtifactWrite", "researchOnly"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.{key} must be false")
    negative_rows = source.get("negativeFixtureRows", [])
    negative_row_ids = [row.get("id") for row in negative_rows]
    if negative_row_ids != coverage_fixture_rows:
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows must match semantic policy coverage order")
    if len(negative_row_ids) != len(set(negative_row_ids)):
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows contains duplicate ids")
    for row in negative_rows:
        row_id = row.get("id")
        if row.get("diffCommand") != "python tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py --check":
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.diffCommand must match generator check command")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.commercialRelevance must be concrete")
        if row.get("expectedSemanticDifferences", 0) < 1:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedSemanticDifferences must be at least 1")
        if row.get("expectedRejectionReason") != "semantic-drift-not-accepted":
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedRejectionReason must be semantic-drift-not-accepted")
        for key in ("captureExecutionEnabled", "rendererArtifactWrite", "researchOnly"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.{key} must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not ARTIFACT_MANIFEST.exists():
        errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource missing artifact manifest: {repo_relative(ARTIFACT_MANIFEST)}")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    if errors:
        return errors
    manifest = load_json(ARTIFACT_MANIFEST)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if manifest.get("counts", {}).get("resultArtifactRows") != 1 or manifest.get("counts", {}).get("captureArtifactRows") != 0:
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource artifact manifest must remain dry-run-only")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightBatchResultDiffContractSource requires blocked planned Phase 9 acceptance report")
    known_artifacts = {row["path"] for row in manifest.get("artifactRows", [])}
    semantic_keys = [row.get("key") for row in source.get("semanticPolicy", {}).get("semanticKeys", []) if isinstance(row, dict)]
    for row in source.get("diffRows", []):
        row_id = row.get("id")
        path_errors = False
        for field in ("baseline", "candidate"):
            path_text = row.get(field, "")
            if path_text not in known_artifacts:
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.{field} must reference artifact manifest")
                path_errors = True
            if not (ROOT / path_text).exists():
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.{field} missing")
                path_errors = True
        if path_errors:
            continue
        baseline = load_json(ROOT / row["baseline"])
        candidate = load_json(ROOT / row["candidate"])
        semantic_differences = semantic_diff_count(baseline, candidate, semantic_keys)
        if semantic_differences != row.get("expectedSemanticDifferences"):
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id}.expectedSemanticDifferences must match computed diff")
        if baseline.get("captureExecutionEnabled") is not False or candidate.get("captureExecutionEnabled") is not False:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id} must not enable capture execution")
        if baseline.get("artifactWritesAllowed") is not False or candidate.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.diffRows.{row_id} must not enable artifact writes")
    for row in source.get("negativeFixtureRows", []):
        row_id = row.get("id")
        baseline_path = row.get("baseline", "")
        candidate_path = row.get("candidate", "")
        path_errors = False
        if baseline_path not in known_artifacts:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.baseline must reference artifact manifest")
            path_errors = True
        for field, path_text in (("baseline", baseline_path), ("candidate", candidate_path)):
            if not (ROOT / path_text).exists():
                errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.{field} missing")
                path_errors = True
        if path_errors:
            continue
        baseline = load_json(ROOT / baseline_path)
        candidate = load_json(ROOT / candidate_path)
        semantic_differences = semantic_diff_count(baseline, candidate, semantic_keys)
        if semantic_differences != row.get("expectedSemanticDifferences"):
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedSemanticDifferences must match computed diff")
        if semantic_differences < 1:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id} must contain semantic drift")
        if baseline.get("captureExecutionEnabled") is not False or candidate.get("captureExecutionEnabled") is not False:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id} must not enable capture execution")
        if baseline.get("artifactWritesAllowed") is not False or candidate.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id} must not enable artifact writes")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    manifest = load_json(ARTIFACT_MANIFEST)
    rows = source["diffRows"]
    negative_fixture_rows = source["negativeFixtureRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceArtifactManifest": repo_relative(ARTIFACT_MANIFEST),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "semanticPolicy": source["semanticPolicy"],
        "diffRows": rows,
        "negativeFixtureRows": negative_fixture_rows,
        "counts": {
            "diffRows": len(rows),
            "semanticDifferenceRows": sum(row["expectedSemanticDifferences"] for row in rows),
            "acceptedDifferenceRows": sum(row["acceptedDifferences"] for row in rows),
            "blockedDifferenceRows": sum(row["blockedDifferences"] for row in rows),
            "captureExecutionRows": sum(1 for row in rows if row["captureExecutionEnabled"]),
            "rendererArtifactWriteRows": sum(1 for row in rows if row["rendererArtifactWrite"]),
            "runtimeBehaviorChanged": source["policy"]["diffRuntimeBehaviorChanged"],
            "artifactRowsConsumed": manifest.get("counts", {}).get("resultArtifactRows", 0),
            "negativeFixtureRows": len(negative_fixture_rows),
            "negativeFixtureSemanticDifferenceRows": sum(row["expectedSemanticDifferences"] for row in negative_fixture_rows),
            "rejectedNegativeFixtureRows": sum(1 for row in negative_fixture_rows if row["expectedRejectionReason"] == "semantic-drift-not-accepted"),
            "semanticKeyRows": len(source["semanticPolicy"]["semanticKeys"]),
            "negativeFixtureCoverageRows": len(source["semanticPolicy"]["requiredNegativeFixtureCoverage"]),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightBatchResultDiffContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightBatchResultDiffContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {
        "diffRows": 1,
        "semanticDifferenceRows": 0,
        "acceptedDifferenceRows": 0,
        "blockedDifferenceRows": 0,
        "captureExecutionRows": 0,
        "rendererArtifactWriteRows": 0,
        "artifactRowsConsumed": 1,
        "negativeFixtureRows": 4,
        "negativeFixtureSemanticDifferenceRows": 4,
        "rejectedNegativeFixtureRows": 4,
        "semanticKeyRows": 6,
        "negativeFixtureCoverageRows": 4,
    }.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightBatchResultDiffContract.{key} must be {expected}")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightBatchResultDiffContract.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Batch Result Diff Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json`. Do not hand-edit.",
        "",
        f"- Diff rows: `{report['counts']['diffRows']}`",
        f"- Semantic difference rows: `{report['counts']['semanticDifferenceRows']}`",
        f"- Accepted difference rows: `{report['counts']['acceptedDifferenceRows']}`",
        f"- Capture execution rows: `{report['counts']['captureExecutionRows']}`",
        f"- Renderer artifact write rows: `{report['counts']['rendererArtifactWriteRows']}`",
        f"- Runtime behavior changed: `{report['counts']['runtimeBehaviorChanged']}`",
        f"- Negative fixture rows: `{report['counts']['negativeFixtureRows']}`",
        f"- Negative fixture semantic difference rows: `{report['counts']['negativeFixtureSemanticDifferenceRows']}`",
        f"- Rejected negative fixture rows: `{report['counts']['rejectedNegativeFixtureRows']}`",
        f"- Semantic key rows: `{report['counts']['semanticKeyRows']}`",
        f"- Negative fixture coverage rows: `{report['counts']['negativeFixtureCoverageRows']}`",
        "",
        "## Semantic Policy",
        "",
        "| Semantic Key | Required Negative Fixture |",
        "|---|---|",
    ]
    coverage_by_key = {row["semanticKey"]: row["negativeFixtureRow"] for row in report["semanticPolicy"]["requiredNegativeFixtureCoverage"]}
    for row in report["semanticPolicy"]["semanticKeys"]:
        key = row["key"]
        lines.append(f"| `{key}` | `{coverage_by_key.get(key, '')}` |")
    lines.extend([
        "",
        "| Row | Baseline | Candidate | Semantic Differences | Command |",
        "|---|---|---|---|---|",
    ])
    for row in report["diffRows"]:
        lines.append(f"| `{row['id']}` | `{row['baseline']}` | `{row['candidate']}` | `{row['expectedSemanticDifferences']}` | `{row['diffCommand']}` |")
    lines.extend(["", "## Negative Fixtures", "", "| Row | Baseline | Candidate | Semantic Differences | Rejection Reason |", "|---|---|---|---|---|"])
    for row in report["negativeFixtureRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['baseline']}` | `{row['candidate']}` | `{row['expectedSemanticDifferences']}` | `{row['expectedRejectionReason']}` |"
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
        errors.extend(f"stale generated screenshot smoke preflight batch result diff contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "diffRows": report["counts"]["diffRows"],
        "semanticDifferenceRows": report["counts"]["semanticDifferenceRows"],
        "acceptedDifferenceRows": report["counts"]["acceptedDifferenceRows"],
        "captureExecutionRows": report["counts"]["captureExecutionRows"],
        "rendererArtifactWriteRows": report["counts"]["rendererArtifactWriteRows"],
        "artifactRowsConsumed": report["counts"]["artifactRowsConsumed"],
        "negativeFixtureRows": report["counts"]["negativeFixtureRows"],
        "negativeFixtureSemanticDifferenceRows": report["counts"]["negativeFixtureSemanticDifferenceRows"],
        "rejectedNegativeFixtureRows": report["counts"]["rejectedNegativeFixtureRows"],
        "semanticKeyRows": report["counts"]["semanticKeyRows"],
        "negativeFixtureCoverageRows": report["counts"]["negativeFixtureCoverageRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
