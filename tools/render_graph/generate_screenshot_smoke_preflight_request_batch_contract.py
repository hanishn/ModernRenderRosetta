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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract-source.schema.json"
BATCH_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-batch.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.schema.json"
REQUEST_INSTANCE_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
BATCH_SCHEMA_REF = "../../../" + repo_relative(BATCH_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_BATCH_ROWS = ["default-smoke-batch"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightRequestBatchContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestBatchContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightRequestBatchContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightRequestBatchContractSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightRequestBatchContractSource.roadmap.acceptanceGates must match Phase 9 gates")
    policy = source.get("policy", {})
    for key in ("captureExecutionEnabled", "artifactWritesAllowed", "batchRuntimeBehaviorChanged", "researchOnlyFeaturesAllowed", "generatedRuntimeHeaderChangeAllowed"):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.policy.{key} must be false")
    for key in ("schemaBackedBatchManifestsRequired", "perRequestResultRowsRequired", "aggregateCountsRequired", "batchCliValidationRequired", "executionRequiresExplicitFutureGate", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.policy.{key} must be true")
    rows = source.get("batchRows", [])
    row_ids = [row.get("id") for row in rows]
    if row_ids != REQUIRED_BATCH_ROWS:
        errors.append("screenshotSmokePreflightRequestBatchContractSource.batchRows must match required batch row order")
    if len(row_ids) != len(set(row_ids)):
        errors.append("screenshotSmokePreflightRequestBatchContractSource.batchRows contains duplicate ids")
    for row in rows:
        row_id = row.get("id")
        expected_command = f"python tools/screenshot_smoke.py --preflight-validate --batch {row.get('path')}"
        if row.get("command") != expected_command:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row_id}.command must match batch dry-run command")
        if row.get("expectedValidationStatus") == "fail" and len(str(row.get("expectedError", "")).strip()) < 8:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row_id}.expectedError must be concrete")
        if row.get("expectedValidationStatus") == "pass" and row.get("expectedError"):
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row_id}.expectedError must be empty")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row_id}.commercialRelevance must be concrete")
        for key in ("researchOnly", "executableNow", "artifactWritesAllowed"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row_id}.{key} must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightRequestBatchContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not REQUEST_INSTANCE_CONTRACT.exists():
        errors.append(f"screenshotSmokePreflightRequestBatchContractSource missing request instance contract: {repo_relative(REQUEST_INSTANCE_CONTRACT)}")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokePreflightRequestBatchContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    if errors:
        return errors
    request_contract = load_json(REQUEST_INSTANCE_CONTRACT)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if request_contract.get("counts", {}).get("requestRows") != 2 or request_contract.get("counts", {}).get("executableRequestRows") != 0:
        errors.append("screenshotSmokePreflightRequestBatchContractSource request instance contract must remain blocked")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightRequestBatchContractSource requires blocked planned Phase 9 acceptance report")
    known_requests = {row["path"]: row for row in request_contract.get("requestRows", [])}
    for row in source.get("batchRows", []):
        path = ROOT / row.get("path", "")
        if not path.exists():
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row.get('id')}.path missing")
            continue
        batch = load_json(path)
        errors.extend(
            f"screenshotSmokePreflightRequestBatch.{row.get('id')}: {error}"
            for error in validate_schema_subset(batch, load_json(BATCH_SCHEMA_PATH), "screenshotSmokePreflightRequestBatch")
        )
        if batch.get("$schema") != BATCH_SCHEMA_REF:
            errors.append(f"screenshotSmokePreflightRequestBatch.{row.get('id')}.$schema must be {BATCH_SCHEMA_REF}")
        if batch.get("captureExecutionEnabled") is not False or batch.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row.get('id')} must not enable execution or writes")
        requests = batch.get("requests", [])
        if len(requests) != row.get("expectedPassRows", 0) + row.get("expectedFailRows", 0):
            errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row.get('id')}.request count must match expected pass/fail rows")
        for request_path in requests:
            if request_path not in known_requests:
                errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row.get('id')}.request {request_path} must reference request instance contract")
            if not (ROOT / request_path).exists():
                errors.append(f"screenshotSmokePreflightRequestBatchContractSource.batchRows.{row.get('id')}.request {request_path} missing")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    request_contract = load_json(REQUEST_INSTANCE_CONTRACT)
    rows = source["batchRows"]
    request_rows_referenced = 0
    for row in rows:
        batch = load_json(ROOT / row["path"])
        request_rows_referenced += len(batch["requests"])
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceRequestInstanceContract": repo_relative(REQUEST_INSTANCE_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "batchRows": rows,
        "counts": {
            "batchRows": len(rows),
            "requestRowsReferenced": request_rows_referenced,
            "positiveBatchRows": sum(1 for row in rows if row["expectedValidationStatus"] == "pass"),
            "negativeBatchRows": sum(1 for row in rows if row["expectedValidationStatus"] == "fail"),
            "expectedErrorRows": sum(1 for row in rows if row["expectedError"]),
            "runtimeBehaviorChanged": source["policy"]["batchRuntimeBehaviorChanged"],
            "executableBatchRows": sum(1 for row in rows if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in rows if row["artifactWritesAllowed"]),
            "requestRowsConsumed": request_contract.get("counts", {}).get("requestRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightRequestBatchContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestBatchContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {"batchRows": 1, "requestRowsReferenced": 2, "positiveBatchRows": 0, "negativeBatchRows": 1, "expectedErrorRows": 1, "requestRowsConsumed": 2}.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightRequestBatchContract.{key} must be {expected}")
    for key in ("executableBatchRows", "artifactWriteRowsEnabled"):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokePreflightRequestBatchContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightRequestBatchContract.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Request Batch Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-request-batch-contract.json`. Do not hand-edit.",
        "",
        f"- Batch rows: `{report['counts']['batchRows']}`",
        f"- Request rows referenced: `{report['counts']['requestRowsReferenced']}`",
        f"- Positive batch rows: `{report['counts']['positiveBatchRows']}`",
        f"- Negative batch rows: `{report['counts']['negativeBatchRows']}`",
        f"- Executable batch rows: `{report['counts']['executableBatchRows']}`",
        f"- Artifact write rows enabled: `{report['counts']['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{report['counts']['runtimeBehaviorChanged']}`",
        "",
        "| Row | Path | Validation Status | Expected Error | Command |",
        "|---|---|---|---|---|",
    ]
    for row in report["batchRows"]:
        lines.append(f"| `{row['id']}` | `{row['path']}` | `{row['expectedValidationStatus']}` | `{row['expectedError']}` | `{row['command']}` |")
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
        errors.extend(f"stale generated screenshot smoke preflight request batch contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "batchRows": report["counts"]["batchRows"],
        "requestRowsReferenced": report["counts"]["requestRowsReferenced"],
        "positiveBatchRows": report["counts"]["positiveBatchRows"],
        "negativeBatchRows": report["counts"]["negativeBatchRows"],
        "expectedErrorRows": report["counts"]["expectedErrorRows"],
        "executableBatchRows": report["counts"]["executableBatchRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
