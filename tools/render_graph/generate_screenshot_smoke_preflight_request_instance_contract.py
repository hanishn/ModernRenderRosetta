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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract-source.schema.json"
INSTANCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-instance.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.schema.json"
CLI_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json"
PHASE9_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
INSTANCE_SCHEMA_REF = "../../../" + repo_relative(INSTANCE_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
REQUIRED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
REQUIRED_ROWS = ["valid-vulkan-color-smoke-request", "invalid-backend-request"]
VAGUE_RELEVANCE = {"debug", "useful", "helpful", "nice", "tooling"}


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "screenshotSmokePreflightRequestInstanceContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != REQUIRED_DEPENDENCIES:
        errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.roadmap.requiredAcceptedDependencies must be {REQUIRED_DEPENDENCIES}")
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("screenshotSmokePreflightRequestInstanceContractSource.roadmap.acceptanceGates must match Phase 9 gates")
    policy = source.get("policy", {})
    for key in ("captureExecutionEnabled", "artifactWritesAllowed", "requestInstanceRuntimeBehaviorChanged", "researchOnlyFeaturesAllowed", "generatedRuntimeHeaderChangeAllowed"):
        if policy.get(key) is not False:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.policy.{key} must be false")
    for key in ("schemaBackedRequestInstancesRequired", "positiveAndNegativeRequestsRequired", "requestCliValidationRequired", "executionRequiresExplicitFutureGate", "broadHardwareOnly", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.policy.{key} must be true")
    rows = source.get("requestRows", [])
    row_ids = [row.get("id") for row in rows]
    if row_ids != REQUIRED_ROWS:
        errors.append("screenshotSmokePreflightRequestInstanceContractSource.requestRows must match required request row order")
    if len(row_ids) != len(set(row_ids)):
        errors.append("screenshotSmokePreflightRequestInstanceContractSource.requestRows contains duplicate ids")
    for row in rows:
        row_id = row.get("id")
        expected_command = f"python tools/screenshot_smoke.py --preflight-validate --request {row.get('path')}"
        if row.get("command") != expected_command:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row_id}.command must match request dry-run command")
        if row.get("expectedValidationStatus") == "fail" and len(str(row.get("expectedError", "")).strip()) < 8:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row_id}.expectedError must be concrete")
        if row.get("expectedValidationStatus") == "pass" and row.get("expectedError"):
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row_id}.expectedError must be empty")
        if len(str(row.get("commercialRelevance", "")).strip()) < 24 or str(row.get("commercialRelevance", "")).strip().lower() in VAGUE_RELEVANCE:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row_id}.commercialRelevance must be concrete")
        for key in ("researchOnly", "executableNow", "artifactWritesAllowed"):
            if row.get(key) is not False:
                errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row_id}.{key} must be false")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    if _status_for(task_export, MILESTONE_ID) != "planned":
        errors.append("screenshotSmokePreflightRequestInstanceContractSource.roadmap.phase must remain planned until acceptance report promotion")
    for dependency in REQUIRED_DEPENDENCIES:
        if _status_for(task_export, dependency) != "accepted":
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.roadmap.{dependency} must be accepted")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not CLI_CONTRACT.exists():
        errors.append(f"screenshotSmokePreflightRequestInstanceContractSource missing CLI contract: {repo_relative(CLI_CONTRACT)}")
    if not PHASE9_ACCEPTANCE_REPORT.exists():
        errors.append(f"screenshotSmokePreflightRequestInstanceContractSource missing Phase 9 report: {repo_relative(PHASE9_ACCEPTANCE_REPORT)}")
    if errors:
        return errors
    cli = load_json(CLI_CONTRACT)
    phase9 = load_json(PHASE9_ACCEPTANCE_REPORT)
    if cli.get("counts", {}).get("cliRows") != 4 or cli.get("counts", {}).get("executableCliRows") != 0:
        errors.append("screenshotSmokePreflightRequestInstanceContractSource CLI contract must remain blocked")
    if phase9.get("status") != "blocked" or phase9.get("milestone", {}).get("roadmapStatus") != "planned":
        errors.append("screenshotSmokePreflightRequestInstanceContractSource requires blocked planned Phase 9 acceptance report")
    for row in source.get("requestRows", []):
        path = ROOT / row.get("path", "")
        if not path.exists():
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row.get('id')}.path missing")
            continue
        request = load_json(path)
        errors.extend(
            f"screenshotSmokePreflightRequestInstance.{row.get('id')}: {error}"
            for error in validate_schema_subset(request, load_json(INSTANCE_SCHEMA_PATH), "screenshotSmokePreflightRequestInstance")
        )
        if request.get("$schema") != INSTANCE_SCHEMA_REF:
            errors.append(f"screenshotSmokePreflightRequestInstance.{row.get('id')}.$schema must be {INSTANCE_SCHEMA_REF}")
        if request.get("fixture") != row.get("fixture"):
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row.get('id')}.fixture must match request")
        if request.get("captureExecutionEnabled") is not False or request.get("artifactWritesAllowed") is not False:
            errors.append(f"screenshotSmokePreflightRequestInstanceContractSource.requestRows.{row.get('id')} must not enable execution or writes")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    cli = load_json(CLI_CONTRACT)
    rows = source["requestRows"]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceContract": repo_relative(source_path),
        "sourceCliContract": repo_relative(CLI_CONTRACT),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "requestRows": rows,
        "counts": {
            "requestRows": len(rows),
            "positiveRequestRows": sum(1 for row in rows if row["expectedValidationStatus"] == "pass"),
            "negativeRequestRows": sum(1 for row in rows if row["expectedValidationStatus"] == "fail"),
            "expectedErrorRows": sum(1 for row in rows if row["expectedError"]),
            "runtimeBehaviorChanged": source["policy"]["requestInstanceRuntimeBehaviorChanged"],
            "executableRequestRows": sum(1 for row in rows if row["executableNow"]),
            "artifactWriteRowsEnabled": sum(1 for row in rows if row["artifactWritesAllowed"]),
            "cliRowsConsumed": cli.get("counts", {}).get("cliRows", 0),
        },
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightRequestInstanceContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightRequestInstanceContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {"requestRows": 2, "positiveRequestRows": 1, "negativeRequestRows": 1, "expectedErrorRows": 1, "cliRowsConsumed": 4}.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightRequestInstanceContract.{key} must be {expected}")
    for key in ("executableRequestRows", "artifactWriteRowsEnabled"):
        if counts.get(key) != 0:
            errors.append(f"screenshotSmokePreflightRequestInstanceContract.{key} must remain 0")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightRequestInstanceContract.runtimeBehaviorChanged must remain false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Request Instance Contract",
        "",
        "Generated from `data/render-graph/screenshot-smoke-preflight-request-instance-contract.json`. Do not hand-edit.",
        "",
        f"- Request rows: `{report['counts']['requestRows']}`",
        f"- Positive request rows: `{report['counts']['positiveRequestRows']}`",
        f"- Negative request rows: `{report['counts']['negativeRequestRows']}`",
        f"- Executable request rows: `{report['counts']['executableRequestRows']}`",
        f"- Artifact write rows enabled: `{report['counts']['artifactWriteRowsEnabled']}`",
        f"- Runtime behavior changed: `{report['counts']['runtimeBehaviorChanged']}`",
        "",
        "| Row | Path | Validation Status | Expected Error | Command |",
        "|---|---|---|---|---|",
    ]
    for row in report["requestRows"]:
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
        errors.extend(f"stale generated screenshot smoke preflight request instance contract: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "requestRows": report["counts"]["requestRows"],
        "positiveRequestRows": report["counts"]["positiveRequestRows"],
        "negativeRequestRows": report["counts"]["negativeRequestRows"],
        "expectedErrorRows": report["counts"]["expectedErrorRows"],
        "executableRequestRows": report["counts"]["executableRequestRows"],
        "artifactWriteRowsEnabled": report["counts"]["artifactWriteRowsEnabled"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
