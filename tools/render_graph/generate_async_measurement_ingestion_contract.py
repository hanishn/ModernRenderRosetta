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
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_CONTRACT = ROOT / "data" / "render-graph" / "async-measurement-ingestion-contract.json"
TIMING_MANIFEST = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json"
TIMING_SAMPLES = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json"
TRUTH_TABLE = ROOT / "data" / "render-graph" / "async-device-truth-table.json"
OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-measurement-ingestion-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-measurement-ingestion-contract.md"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measurement-ingestion-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measurement-ingestion-contract.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = {
    "manifest-schema-valid",
    "sample-schema-valid",
    "backend-coverage-valid",
    "device-identity-valid",
    "driver-version-valid",
    "queue-family-topology-valid",
    "gpu-timing-valid",
    "cpu-timing-valid",
    "regression-window-valid",
    "async-default-denied",
    "truth-table-write-denied",
}


def _repo_relative_path(value: str) -> bool:
    path = Path(value)
    return not path.is_absolute() and ".." not in path.parts


def _by_key(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {str(row[key]): row for row in rows}


def validate_source_contract(
    contract: dict[str, Any],
    graph_ids: set[str],
    timing_manifest: dict[str, Any],
    timing_samples: dict[str, Any],
    truth_table: dict[str, Any],
) -> list[str]:
    errors = validate_schema_subset(contract, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncMeasurementIngestionContractSource")
    if contract.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncMeasurementIngestionContractSource.$schema must be {SOURCE_SCHEMA_REF}: {contract.get('$schema')}")
    if contract.get("graph") not in graph_ids:
        errors.append(f"asyncMeasurementIngestionContractSource.graph references unknown graph: {contract.get('graph')}")
    policy = contract.get("ingestionPolicy", {})
    expected_policy = {
        "dryRunOnly": True,
        "runtimeWritesEnabled": False,
        "measurementExecutionEnabled": False,
        "writesTruthTableRows": False,
        "asyncDefaultAllowed": False,
        "allowUnknownDevices": True,
        "unknownDeviceMode": "fallback",
    }
    for field, expected in expected_policy.items():
        if policy.get(field) != expected:
            errors.append(f"asyncMeasurementIngestionContractSource.ingestionPolicy.{field} must be {str(expected).lower()}")
    inputs = contract.get("inputs", {})
    expected_inputs = {
        "timingSampleManifest": "build/async-timing-samples/manifest.json",
        "timingSampleSchema": "schemas/render-graph/async-timing-samples.schema.json",
        "sourceTruthTable": "data/render-graph/async-device-truth-table.json",
        "truthTableSchema": "schemas/render-graph/async-device-truth-table-source.schema.json",
    }
    for field, expected in expected_inputs.items():
        if inputs.get(field) != expected:
            errors.append(f"asyncMeasurementIngestionContractSource.inputs.{field} must be {expected}")
    for field, value in contract.get("outputs", {}).items():
        if not isinstance(value, str) or not _repo_relative_path(value):
            errors.append(f"asyncMeasurementIngestionContractSource.outputs.{field} must be a repo-relative path")
    gates = set(contract.get("requiredValidationGates", []))
    missing_gates = sorted(REQUIRED_GATES - gates)
    if missing_gates:
        errors.append(f"asyncMeasurementIngestionContractSource.requiredValidationGates missing: {', '.join(missing_gates)}")
    backend_ids = [backend.get("id") for backend in contract.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncMeasurementIngestionContractSource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncMeasurementIngestionContractSource.backends contains duplicate backend ids")
    manifest_backends = [row.get("backend") for row in timing_manifest.get("sampleFiles", [])]
    sample_backends = [row.get("backend") for row in timing_samples.get("samples", [])]
    truth_backends = [row.get("id") for row in truth_table.get("backends", [])]
    if sorted(manifest_backends) != REQUIRED_BACKENDS:
        errors.append("asyncMeasurementIngestionContractSource timing manifest must cover dx12, vulkan, webgpu exactly")
    if sorted(sample_backends) != REQUIRED_BACKENDS:
        errors.append("asyncMeasurementIngestionContractSource timing samples must cover dx12, vulkan, webgpu exactly")
    if sorted(truth_backends) != REQUIRED_BACKENDS:
        errors.append("asyncMeasurementIngestionContractSource truth table must cover dx12, vulkan, webgpu exactly")
    for backend in contract.get("backends", []):
        backend_id = backend.get("id")
        for field in ("ingestionReady", "measurementRowsAccepted", "truthTablePatchReady", "asyncDefaultAllowed"):
            if backend.get(field) is not False:
                errors.append(f"asyncMeasurementIngestionContractSource.backends.{backend_id}.{field} must be false")
    if timing_manifest.get("runtimeWritesEnabled") is not False:
        errors.append("asyncMeasurementIngestionContractSource timing manifest runtimeWritesEnabled must be false")
    if truth_table.get("truthTablePolicy", {}).get("backendAsyncExecutionEnabled") is not False:
        errors.append("asyncMeasurementIngestionContractSource truth table backendAsyncExecutionEnabled must be false")
    return errors


def build_contract(
    contract: dict[str, Any],
    timing_manifest: dict[str, Any],
    timing_samples: dict[str, Any],
    truth_table: dict[str, Any],
    source_contract_path: Path,
) -> dict[str, Any]:
    manifest_by_backend = _by_key(timing_manifest["sampleFiles"], "backend")
    samples_by_backend = _by_key(timing_samples["samples"], "backend")
    truth_by_backend = _by_key(truth_table["backends"], "id")
    source_by_backend = _by_key(contract["backends"], "id")
    backend_rows = []
    for backend in REQUIRED_BACKENDS:
        source = source_by_backend[backend]
        backend_rows.append({
            "backend": backend,
            "manifestSampleFilePresent": backend in manifest_by_backend,
            "timingSamplePresent": backend in samples_by_backend,
            "truthTableRequired": truth_by_backend[backend]["truthTableRequired"],
            "ingestionReady": source["ingestionReady"],
            "measurementRowsAccepted": source["measurementRowsAccepted"],
            "truthTablePatchReady": source["truthTablePatchReady"],
            "asyncDefaultAllowed": source["asyncDefaultAllowed"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": contract["graph"],
        "sourceContract": repo_relative(source_contract_path),
        "sourceTimingSampleManifest": "tests/fixtures/render-graph/async-timing-sample-manifest.json",
        "sourceTruthTable": "data/render-graph/async-device-truth-table.json",
        "ingestionPolicy": contract["ingestionPolicy"],
        "inputs": contract["inputs"],
        "outputs": contract["outputs"],
        "requiredValidationGates": contract["requiredValidationGates"],
        "backendRows": backend_rows,
        "ingestionReadyCount": sum(1 for row in backend_rows if row["ingestionReady"]),
        "measurementRowsAcceptedCount": sum(1 for row in backend_rows if row["measurementRowsAccepted"]),
        "truthTablePatchReadyCount": sum(1 for row in backend_rows if row["truthTablePatchReady"]),
        "asyncDefaultAllowed": any(row["asyncDefaultAllowed"] for row in backend_rows) or contract["ingestionPolicy"]["asyncDefaultAllowed"],
    }


def validate_generated_contract(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncMeasurementIngestionContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncMeasurementIngestionContract.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    backend_ids = [row.get("backend") for row in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncMeasurementIngestionContract.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    policy = report.get("ingestionPolicy", {})
    for field in ("runtimeWritesEnabled", "measurementExecutionEnabled", "writesTruthTableRows", "asyncDefaultAllowed"):
        if policy.get(field) is not False:
            errors.append(f"asyncMeasurementIngestionContract.ingestionPolicy.{field} must be false")
    if policy.get("dryRunOnly") is not True:
        errors.append("asyncMeasurementIngestionContract.ingestionPolicy.dryRunOnly must be true")
    if report.get("ingestionReadyCount") != 0:
        errors.append("asyncMeasurementIngestionContract.ingestionReadyCount must be 0")
    if report.get("measurementRowsAcceptedCount") != 0:
        errors.append("asyncMeasurementIngestionContract.measurementRowsAcceptedCount must be 0")
    if report.get("truthTablePatchReadyCount") != 0:
        errors.append("asyncMeasurementIngestionContract.truthTablePatchReadyCount must be 0")
    if report.get("asyncDefaultAllowed") is not False:
        errors.append("asyncMeasurementIngestionContract.asyncDefaultAllowed must be false")
    for row in report.get("backendRows", []):
        backend = row.get("backend")
        for field in ("manifestSampleFilePresent", "timingSamplePresent", "truthTableRequired"):
            if row.get(field) is not True:
                errors.append(f"asyncMeasurementIngestionContract.{backend}.{field} must be true")
        for field in ("ingestionReady", "measurementRowsAccepted", "truthTablePatchReady", "asyncDefaultAllowed"):
            if row.get(field) is not False:
                errors.append(f"asyncMeasurementIngestionContract.{backend}.{field} must be false")
    return errors


def generated_ingestion_contracts(data: dict[str, Any], contract_path: Path = DEFAULT_CONTRACT) -> dict[str, dict[str, Any]]:
    contract = load_json(contract_path)
    timing_manifest = load_json(TIMING_MANIFEST)
    timing_samples = load_json(TIMING_SAMPLES)
    truth_table = load_json(TRUTH_TABLE)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    source_errors = validate_source_contract(contract, graph_ids, timing_manifest, timing_samples, truth_table)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    report = build_contract(contract, timing_manifest, timing_samples, truth_table, contract_path)
    report_errors = validate_generated_contract(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {contract["graph"]: report}


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Measurement Ingestion Contract",
        "",
        "Generated from `data/render-graph/async-measurement-ingestion-contract.json`. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source contract: `{report['sourceContract']}`",
        f"- Runtime writes enabled: `{report['ingestionPolicy']['runtimeWritesEnabled']}`",
        f"- Writes truth-table rows: `{report['ingestionPolicy']['writesTruthTableRows']}`",
        f"- Ingestion-ready rows: `{report['ingestionReadyCount']}`",
        f"- Accepted measurement rows: `{report['measurementRowsAcceptedCount']}`",
        f"- Truth-table patch-ready rows: `{report['truthTablePatchReadyCount']}`",
        f"- Async default allowed: `{report['asyncDefaultAllowed']}`",
        "",
        "## Future Paths",
        "",
        f"- Staged measurement root: `{report['outputs']['stagedMeasurementRoot']}`",
        f"- Candidate truth-table patch: `{report['outputs']['candidateTruthTablePatch']}`",
        f"- Ingestion report: `{report['outputs']['ingestionReport']}`",
        "",
        "## Validation Gates",
        "",
    ]
    for gate in report["requiredValidationGates"]:
        lines.append(f"- `{gate}`")
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Manifest sample | Timing sample | Truth table required | Ingestion ready | Rows accepted | Patch ready | Async default |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for row in report["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['manifestSampleFilePresent']}` | `{row['timingSamplePresent']}` | "
            f"`{row['truthTableRequired']}` | `{row['ingestionReady']}` | `{row['measurementRowsAccepted']}` | "
            f"`{row['truthTablePatchReady']}` | `{row['asyncDefaultAllowed']}` |"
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    contract_path = args.contract if args.contract.is_absolute() else ROOT / args.contract
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        report = generated_ingestion_contracts(data, contract_path)["bootstrap-render-graph"]
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    stale = write_outputs(report, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "contract": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(row["backend"] for row in report["backendRows"]),
        "ingestionReadyCount": report["ingestionReadyCount"],
        "measurementRowsAcceptedCount": report["measurementRowsAcceptedCount"],
        "truthTablePatchReadyCount": report["truthTablePatchReadyCount"],
        "runtimeWritesEnabled": report["ingestionPolicy"]["runtimeWritesEnabled"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
