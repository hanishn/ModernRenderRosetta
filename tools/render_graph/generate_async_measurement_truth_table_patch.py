#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
    from tools.render_graph.generate_async_measurement_ingestion_report import build_report, sha256_file, validate_report
    from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
    from .generate_async_measurement_ingestion_report import build_report, sha256_file, validate_report
    from .generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "build" / "async-measurement-ingestion" / "truth-table-patch.json"
PATCH_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measurement-truth-table-patch.schema.json"
PATCH_SCHEMA_REF = repo_relative(ROOT / PATCH_SCHEMA_PATH)


def build_patch_preview(report: dict[str, Any], output_path: Path) -> dict[str, Any]:
    return {
        "$schema": PATCH_SCHEMA_REF,
        "graph": report["graph"],
        "mode": "dry-run",
        "authority": "non-authoritative-preview",
        "artifactKind": "candidate-truth-table-patch-preview",
        "generatedBy": "tools/render_graph/generate_async_measurement_truth_table_patch.py",
        "sourceTruthTable": report["sourceTruthTable"],
        "sourceTruthTableSha256": report["sourceTruthTableSha256"],
        "sourceIngestionReport": report["ingestionReport"],
        "candidateTruthTablePatch": repo_relative(output_path),
        "targetTruthTable": report["sourceTruthTable"],
        "targetTruthTableMutationAllowed": False,
        "patchReady": False,
        "patchRows": [],
        "patchRowCount": 0,
        "acceptedMeasurementRowCount": report["measurementRowsAcceptedCount"],
        "writeDecision": "denied",
    }


def validate_patch_preview(patch: dict[str, Any], report: dict[str, Any], output_path: Path) -> list[str]:
    errors = validate_schema_subset(patch, load_json(ROOT / PATCH_SCHEMA_PATH), "asyncMeasurementTruthTablePatch")
    if patch.get("$schema") != PATCH_SCHEMA_REF:
        errors.append(f"asyncMeasurementTruthTablePatch.$schema must be {PATCH_SCHEMA_REF}: {patch.get('$schema')}")
    if patch.get("mode") != "dry-run":
        errors.append("asyncMeasurementTruthTablePatch.mode must be dry-run")
    if patch.get("authority") != "non-authoritative-preview":
        errors.append("asyncMeasurementTruthTablePatch.authority must be non-authoritative-preview")
    if patch.get("artifactKind") != "candidate-truth-table-patch-preview":
        errors.append("asyncMeasurementTruthTablePatch.artifactKind must be candidate-truth-table-patch-preview")
    expected_output = repo_relative(output_path)
    if patch.get("candidateTruthTablePatch") != expected_output:
        errors.append(f"asyncMeasurementTruthTablePatch.candidateTruthTablePatch must be {expected_output}")
    if patch.get("candidateTruthTablePatch") == patch.get("targetTruthTable"):
        errors.append("asyncMeasurementTruthTablePatch.candidateTruthTablePatch must not equal targetTruthTable")
    if patch.get("candidateTruthTablePatch") == "data/render-graph/async-device-truth-table.json":
        errors.append("asyncMeasurementTruthTablePatch.candidateTruthTablePatch must not be the source truth table")
    if patch.get("targetTruthTable") != report["sourceTruthTable"]:
        errors.append("asyncMeasurementTruthTablePatch.targetTruthTable must match report sourceTruthTable")
    if patch.get("sourceTruthTable") != report["sourceTruthTable"]:
        errors.append("asyncMeasurementTruthTablePatch.sourceTruthTable must match ingestion report")
    if patch.get("sourceTruthTableSha256") != report["sourceTruthTableSha256"]:
        errors.append("asyncMeasurementTruthTablePatch.sourceTruthTableSha256 must match ingestion report")
    if patch.get("sourceTruthTableSha256") != sha256_file(ROOT / report["sourceTruthTable"]):
        errors.append("asyncMeasurementTruthTablePatch.sourceTruthTableSha256 must match source truth table")
    if patch.get("sourceIngestionReport") != report["ingestionReport"]:
        errors.append("asyncMeasurementTruthTablePatch.sourceIngestionReport must match ingestion report")
    for field in ("targetTruthTableMutationAllowed", "patchReady"):
        if patch.get(field) is not False:
            errors.append(f"asyncMeasurementTruthTablePatch.{field} must be false")
    if patch.get("patchRows") != []:
        errors.append("asyncMeasurementTruthTablePatch.patchRows must be empty")
    if patch.get("patchRowCount") != 0:
        errors.append("asyncMeasurementTruthTablePatch.patchRowCount must be 0")
    if patch.get("acceptedMeasurementRowCount") != 0:
        errors.append("asyncMeasurementTruthTablePatch.acceptedMeasurementRowCount must be 0")
    if patch.get("writeDecision") != "denied":
        errors.append("asyncMeasurementTruthTablePatch.writeDecision must be denied")
    if report.get("candidateTruthTablePatchWritten") is not False:
        errors.append("asyncMeasurementTruthTablePatch source report must not have written a candidate patch")
    if report.get("truthTableMutationAllowed") is not False:
        errors.append("asyncMeasurementTruthTablePatch source report must deny truth-table mutation")
    return errors


def write_output(path: Path, content: str, check: bool) -> list[str]:
    if check:
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            return [repo_relative(path)]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    output_path = args.output if args.output.is_absolute() else ROOT / args.output
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        contract = generated_ingestion_contracts(data)["bootstrap-render-graph"]
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    report = build_report(contract, INGESTION_REPORT)
    report_errors = validate_report(report, contract, INGESTION_REPORT)
    if report_errors:
        print(json.dumps({"status": "fail", "errors": report_errors}, indent=2))
        return 1
    patch = build_patch_preview(report, output_path)
    patch_errors = validate_patch_preview(patch, report, output_path)
    if patch_errors:
        print(json.dumps({"status": "fail", "errors": patch_errors}, indent=2))
        return 1
    content = json.dumps(patch, indent=2) + "\n"
    stale = write_output(output_path, content, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "patch": repo_relative(output_path),
        "authority": patch["authority"],
        "patchReady": patch["patchReady"],
        "patchRowCount": patch["patchRowCount"],
        "acceptedMeasurementRowCount": patch["acceptedMeasurementRowCount"],
        "writeDecision": patch["writeDecision"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
