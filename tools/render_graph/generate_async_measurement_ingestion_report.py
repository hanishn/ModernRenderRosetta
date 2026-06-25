#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_measurement_ingestion_contract import (
        OUTPUT as GENERATED_CONTRACT,
        generated_ingestion_contracts,
    )
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_measurement_ingestion_contract import OUTPUT as GENERATED_CONTRACT
    from .generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "build" / "async-measurement-ingestion" / "ingestion-report.json"
REPORT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measurement-ingestion-report.schema.json"
REPORT_SCHEMA_REF = repo_relative(ROOT / REPORT_SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "async-measurement-ingestion-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "async-measurement-ingestion-presentation-policy.schema.json"


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "asyncMeasurementIngestionPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("asyncMeasurementIngestionPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("asyncMeasurementIngestionPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(contract: dict[str, Any], output_path: Path) -> dict[str, Any]:
    policy = contract["ingestionPolicy"]
    outputs = contract["outputs"]
    backend_rows = [
        {
            "backend": row["backend"],
            "manifestSampleFilePresent": row["manifestSampleFilePresent"],
            "timingSamplePresent": row["timingSamplePresent"],
            "truthTableRequired": row["truthTableRequired"],
            "ingestionReady": row["ingestionReady"],
            "measurementRowsAccepted": row["measurementRowsAccepted"],
            "truthTablePatchReady": row["truthTablePatchReady"],
            "asyncDefaultAllowed": row["asyncDefaultAllowed"],
            "writeDecision": "denied",
        }
        for row in contract["backendRows"]
    ]
    return {
        "$schema": REPORT_SCHEMA_REF,
        "graph": contract["graph"],
        "mode": "dry-run",
        "authority": "non-authoritative-report",
        "generatedBy": "tools/render_graph/generate_async_measurement_ingestion_report.py",
        "sourceContract": contract["sourceContract"],
        "sourceGeneratedContract": repo_relative(GENERATED_CONTRACT),
        "sourceTruthTable": contract["sourceTruthTable"],
        "sourceTruthTableSha256": sha256_file(ROOT / contract["sourceTruthTable"]),
        "ingestionReport": repo_relative(output_path),
        "candidateTruthTablePatch": outputs["candidateTruthTablePatch"],
        "truthTableMutationAllowed": False,
        "truthTableWriteAttempted": False,
        "candidateTruthTablePatchWritten": False,
        "candidateTruthTablePatchReady": False,
        "runtimeWritesEnabled": policy["runtimeWritesEnabled"],
        "measurementExecutionEnabled": policy["measurementExecutionEnabled"],
        "writesTruthTableRows": policy["writesTruthTableRows"],
        "asyncDefaultAllowed": contract["asyncDefaultAllowed"],
        "requiredValidationGates": contract["requiredValidationGates"],
        "backendRows": backend_rows,
        "ingestionReadyCount": contract["ingestionReadyCount"],
        "measurementRowsAcceptedCount": contract["measurementRowsAcceptedCount"],
        "truthTablePatchReadyCount": contract["truthTablePatchReadyCount"],
    }


def validate_report(report: dict[str, Any], contract: dict[str, Any], output_path: Path) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / REPORT_SCHEMA_PATH), "asyncMeasurementIngestionReport")
    if report.get("$schema") != REPORT_SCHEMA_REF:
        errors.append(f"asyncMeasurementIngestionReport.$schema must be {REPORT_SCHEMA_REF}: {report.get('$schema')}")
    if report.get("mode") != "dry-run":
        errors.append("asyncMeasurementIngestionReport.mode must be dry-run")
    if report.get("authority") != "non-authoritative-report":
        errors.append("asyncMeasurementIngestionReport.authority must be non-authoritative-report")
    expected_report_path = repo_relative(output_path)
    if report.get("ingestionReport") != expected_report_path:
        errors.append(f"asyncMeasurementIngestionReport.ingestionReport must be {expected_report_path}")
    if report.get("candidateTruthTablePatch") != contract["outputs"]["candidateTruthTablePatch"]:
        errors.append("asyncMeasurementIngestionReport.candidateTruthTablePatch must match generated ingestion contract")
    if report.get("sourceGeneratedContract") != repo_relative(GENERATED_CONTRACT):
        errors.append("asyncMeasurementIngestionReport.sourceGeneratedContract must match generated ingestion contract path")
    if report.get("sourceTruthTable") != contract["sourceTruthTable"]:
        errors.append("asyncMeasurementIngestionReport.sourceTruthTable must match generated ingestion contract")
    if report.get("sourceTruthTableSha256") != sha256_file(ROOT / contract["sourceTruthTable"]):
        errors.append("asyncMeasurementIngestionReport.sourceTruthTableSha256 must match source truth table")
    for field in (
        "truthTableMutationAllowed",
        "truthTableWriteAttempted",
        "candidateTruthTablePatchWritten",
        "candidateTruthTablePatchReady",
        "runtimeWritesEnabled",
        "measurementExecutionEnabled",
        "writesTruthTableRows",
        "asyncDefaultAllowed",
    ):
        if report.get(field) is not False:
            errors.append(f"asyncMeasurementIngestionReport.{field} must be false")
    for field in ("ingestionReadyCount", "measurementRowsAcceptedCount", "truthTablePatchReadyCount"):
        if report.get(field) != 0:
            errors.append(f"asyncMeasurementIngestionReport.{field} must be 0")
    if report.get("requiredValidationGates") != contract["requiredValidationGates"]:
        errors.append("asyncMeasurementIngestionReport.requiredValidationGates must match generated ingestion contract")
    backend_ids = [row.get("backend") for row in report.get("backendRows", [])]
    expected_backend_ids = [row["backend"] for row in contract["backendRows"]]
    if backend_ids != expected_backend_ids:
        errors.append(f"asyncMeasurementIngestionReport.backendRows must match generated ingestion contract order: {expected_backend_ids}")
    contract_rows = {row["backend"]: row for row in contract["backendRows"]}
    for row in report.get("backendRows", []):
        backend = row.get("backend")
        expected = contract_rows.get(backend)
        if expected is None:
            continue
        for field in (
            "manifestSampleFilePresent",
            "timingSamplePresent",
            "truthTableRequired",
            "ingestionReady",
            "measurementRowsAccepted",
            "truthTablePatchReady",
            "asyncDefaultAllowed",
        ):
            if row.get(field) != expected[field]:
                errors.append(f"asyncMeasurementIngestionReport.{backend}.{field} must match generated ingestion contract")
        if row.get("writeDecision") != "denied":
            errors.append(f"asyncMeasurementIngestionReport.{backend}.writeDecision must be denied")
    return errors


def write_output(path: Path, content: str, check: bool) -> list[str]:
    if check:
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            return [repo_relative(path)]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return []


def summary_source_value(report: dict[str, Any], output_path: Path, source: str, check: bool) -> Any:
    if source == "status.pass":
        return "pass"
    if source == "args.check":
        return check
    if source == "artifact.report":
        return repo_relative(output_path)
    if source == "report.mode":
        return report["mode"]
    if source == "report.authority":
        return report["authority"]
    if source == "report.truthTableMutationAllowed":
        return report["truthTableMutationAllowed"]
    if source == "report.candidateTruthTablePatchWritten":
        return report["candidateTruthTablePatchWritten"]
    if source == "backendRows.ordered":
        return [row["backend"] for row in report["backendRows"]]
    raise ValueError(f"unsupported async measurement ingestion summary source: {source}")


def summary_payload(report: dict[str, Any], output_path: Path, check: bool, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {
        field["key"]: summary_source_value(report, output_path, field["source"], check)
        for field in fields
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    presentation_policy = load_presentation_policy()
    presentation_errors = validate_presentation_policy(presentation_policy)
    if presentation_errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": presentation_errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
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
    report = build_report(contract, output_path)
    report_errors = validate_report(report, contract, output_path)
    if report_errors:
        print(json.dumps({"status": "fail", "errors": report_errors}, indent=2))
        return 1
    content = json.dumps(report, indent=2) + "\n"
    stale = write_output(output_path, content, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, output_path, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
