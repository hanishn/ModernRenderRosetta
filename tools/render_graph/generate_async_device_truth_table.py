#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
    from tools.render_graph.generate_async_capability_policy import generated_policies
    from tools.render_graph.generate_async_measured_defaults import generated_defaults
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_capability_policy import generated_policies
    from .generate_async_measured_defaults import generated_defaults
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_TRUTH_TABLE = ROOT / "data" / "render-graph" / "async-device-truth-table.json"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-device-truth-table-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-device-truth-table.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_EVIDENCE = {
    "device-identity",
    "driver-version",
    "queue-family-topology",
    "gpu-timing",
    "cpu-timing",
    "regression-window",
}


def validate_source_truth_table(truth_table: dict[str, Any], graph_ids: set[str]) -> list[str]:
    errors = validate_schema_subset(truth_table, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncDeviceTruthTableSource")
    if truth_table.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncDeviceTruthTableSource.$schema must be {SOURCE_SCHEMA_REF}: {truth_table.get('$schema')}")
    if truth_table.get("graph") not in graph_ids:
        errors.append(f"asyncDeviceTruthTableSource.graph references unknown graph: {truth_table.get('graph')}")
    policy = truth_table.get("truthTablePolicy", {})
    if policy.get("measurementRequiredBeforeAsyncDefault") is not True:
        errors.append("asyncDeviceTruthTableSource.truthTablePolicy.measurementRequiredBeforeAsyncDefault must be true")
    if policy.get("allowUnknownDevices") is not True:
        errors.append("asyncDeviceTruthTableSource.truthTablePolicy.allowUnknownDevices must be true")
    if policy.get("unknownDeviceMode") != "fallback":
        errors.append("asyncDeviceTruthTableSource.truthTablePolicy.unknownDeviceMode must be fallback")
    if policy.get("backendAsyncExecutionEnabled") is not False:
        errors.append("asyncDeviceTruthTableSource.truthTablePolicy.backendAsyncExecutionEnabled must be false")
    backend_ids = [backend.get("id") for backend in truth_table.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncDeviceTruthTableSource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncDeviceTruthTableSource.backends contains duplicate backend ids")
    evidence = set(truth_table.get("requiredEvidence", []))
    missing_evidence = sorted(REQUIRED_EVIDENCE - evidence)
    if missing_evidence:
        errors.append(f"asyncDeviceTruthTableSource.requiredEvidence missing: {', '.join(missing_evidence)}")
    for backend in truth_table.get("backends", []):
        if backend.get("truthTableRequired") is not True:
            errors.append(f"asyncDeviceTruthTableSource.backends.{backend.get('id')}.truthTableRequired must be true")
        measured_device_keys: set[tuple[str, str, str]] = set()
        for device in backend.get("measuredDevices", []):
            identity = device.get("deviceIdentity", {})
            measured_device_key = (
                str(identity.get("vendorId", "")),
                str(identity.get("deviceId", "")),
                str(device.get("driverVersion", "")),
            )
            if measured_device_key in measured_device_keys:
                errors.append(
                    "asyncDeviceTruthTableSource.backends."
                    f"{backend.get('id')}.{identity.get('vendorId')}:{identity.get('deviceId')}:"
                    f"{device.get('driverVersion')} duplicates a measured device row"
                )
            measured_device_keys.add(measured_device_key)
            if device.get("asyncDefaultAllowed") is not False:
                errors.append(
                    "asyncDeviceTruthTableSource.backends."
                    f"{backend.get('id')}.{identity.get('vendorId')}:{identity.get('deviceId')}."
                    "asyncDefaultAllowed must be false"
                )
    return errors


def build_truth_table(
    truth_table: dict[str, Any],
    capability_policy: dict[str, Any],
    measured_defaults: dict[str, Any],
    backend_adapters: dict[str, Any],
    source_truth_table_path: Path,
) -> dict[str, Any]:
    capability_by_backend = {backend["id"]: backend for backend in capability_policy["backends"]}
    adapter_by_backend = {adapter["backend"]: adapter for adapter in backend_adapters["backendAdapters"]}
    source_by_backend = {backend["id"]: backend for backend in truth_table["backends"]}
    backend_rows = []
    for backend_id in ("vulkan", "dx12", "webgpu"):
        source_backend = source_by_backend[backend_id]
        adapter = adapter_by_backend[backend_id]
        measured_devices = source_backend["measuredDevices"]
        backend_rows.append({
            "backend": backend_id,
            "asyncCapability": capability_by_backend[backend_id]["asyncCapability"],
            "adapter": adapter["adapter"],
            "truthTableRequired": source_backend["truthTableRequired"],
            "measuredDeviceCount": len(measured_devices),
            "unknownDeviceMode": truth_table["truthTablePolicy"]["unknownDeviceMode"],
            "asyncDefaultAllowed": False,
            "fallbackCompatible": adapter["fallbackCompatible"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": truth_table["graph"],
        "sourceTruthTable": repo_relative(source_truth_table_path),
        "sourceCapabilityPolicy": "docs/render-graph/bootstrap-async-capability-policy.json",
        "sourceMeasuredDefaults": "docs/render-graph/bootstrap-async-measured-defaults.json",
        "sourceBackendAdapters": "docs/render-graph/bootstrap-async-backend-plan-adapters.json",
        "truthTablePolicy": truth_table["truthTablePolicy"],
        "requiredEvidence": truth_table["requiredEvidence"],
        "backendRows": backend_rows,
        "measuredDeviceCount": sum(row["measuredDeviceCount"] for row in backend_rows),
        "asyncDefaultAllowed": measured_defaults["defaultDecision"]["asyncEnabledByDefault"] is True
        and all(row["asyncDefaultAllowed"] for row in backend_rows),
    }


def validate_generated_truth_table(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncDeviceTruthTable")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncDeviceTruthTable.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    backend_ids = [backend.get("backend") for backend in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncDeviceTruthTable.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if report.get("asyncDefaultAllowed") is not False:
        errors.append("asyncDeviceTruthTable.asyncDefaultAllowed must be false until measured evidence exists")
    for backend in report.get("backendRows", []):
        if backend.get("truthTableRequired") is not True:
            errors.append(f"asyncDeviceTruthTable.{backend.get('backend')}.truthTableRequired must be true")
        if backend.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncDeviceTruthTable.{backend.get('backend')}.asyncDefaultAllowed must be false")
        if backend.get("unknownDeviceMode") != "fallback":
            errors.append(f"asyncDeviceTruthTable.{backend.get('backend')}.unknownDeviceMode must be fallback")
        if backend.get("fallbackCompatible") is not True:
            errors.append(f"asyncDeviceTruthTable.{backend.get('backend')}.fallbackCompatible must be true")
    return errors


def generated_truth_tables(data: dict[str, Any], truth_table_path: Path = DEFAULT_TRUTH_TABLE) -> dict[str, dict[str, Any]]:
    source_truth_table = load_json(truth_table_path)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    source_errors = validate_source_truth_table(source_truth_table, graph_ids)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    graph_id = source_truth_table["graph"]
    report = build_truth_table(
        source_truth_table,
        generated_policies(data)[graph_id],
        generated_defaults(data)[graph_id],
        generated_adapters(data)[graph_id],
        truth_table_path,
    )
    report_errors = validate_generated_truth_table(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {graph_id: report}


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-async-device-truth-table.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Device Truth Table",
        "",
        "Generated from `data/render-graph/async-device-truth-table.json` and async backend policy artifacts. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source truth table: `{report['sourceTruthTable']}`",
        f"- Measured device count: `{report['measuredDeviceCount']}`",
        f"- Async default allowed: `{report['asyncDefaultAllowed']}`",
        f"- Unknown device mode: `{report['truthTablePolicy']['unknownDeviceMode']}`",
        "",
        "## Required Evidence",
        "",
        "| Evidence |",
        "|---|",
    ]
    for evidence in report["requiredEvidence"]:
        lines.append(f"| `{evidence}` |")
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Async capability | Adapter | Truth table | Measured devices | Unknown device mode | Async default | Fallback compatible |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for backend in report["backendRows"]:
        lines.append(
            f"| `{backend['backend']}` | `{backend['asyncCapability']}` | `{backend['adapter']}` | "
            f"`{backend['truthTableRequired']}` | `{backend['measuredDeviceCount']}` | "
            f"`{backend['unknownDeviceMode']}` | `{backend['asyncDefaultAllowed']}` | `{backend['fallbackCompatible']}` |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(outputs: dict[Path, str], check: bool) -> list[str]:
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
    parser.add_argument("--truth-table", type=Path, default=DEFAULT_TRUTH_TABLE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    truth_table_path = args.truth_table if args.truth_table.is_absolute() else ROOT / args.truth_table
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        truth_tables = generated_truth_tables(data, truth_table_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    json_paths = artifact_paths(data)
    outputs: dict[Path, str] = {}
    for graph_id, report in truth_tables.items():
        if graph_id in json_paths:
            json_path = json_paths[graph_id]
            outputs[json_path] = json.dumps(report, indent=2) + "\n"
            outputs[json_path.with_suffix(".md")] = render_markdown(report)
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "truthTables": len(truth_tables),
        "backendRows": sum(len(report["backendRows"]) for report in truth_tables.values()),
        "measuredDeviceCount": sum(report["measuredDeviceCount"] for report in truth_tables.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
