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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "gpu-work-telemetry-manifest.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "gpu-work-telemetry-manifest-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "gpu-work-telemetry-manifest.schema.json"
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json"
OUTPUT = ROOT / "docs" / "render-graph" / "gpu-work-telemetry-manifest.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "gpu-work-telemetry-manifest.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["gpu-work-telemetry", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "gpuWorkTelemetryManifestSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"gpuWorkTelemetryManifestSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeTelemetryBehaviorChanged") is not False:
        errors.append("gpuWorkTelemetryManifestSource.policy.runtimeTelemetryBehaviorChanged must be false")
    if policy.get("telemetryRowsAreRuntimeAuthoritative") is not False:
        errors.append("gpuWorkTelemetryManifestSource.policy.telemetryRowsAreRuntimeAuthoritative must be false")
    for key in (
        "cpuTimingRequired",
        "gpuTimingRequiredWhenAvailable",
        "drawAndInstanceCountsRequired",
        "backendFallbackRequired",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"gpuWorkTelemetryManifestSource.policy.{key} must be true")

    metric_ids = [row.get("id") for row in source.get("telemetryMetricRows", [])]
    if len(metric_ids) != len(set(metric_ids)):
        errors.append("gpuWorkTelemetryManifestSource.telemetryMetricRows contains duplicate ids")
    inventory_refs = [row.get("inventoryTelemetryRow") for row in source.get("telemetryMetricRows", [])]
    if len(inventory_refs) != len(set(inventory_refs)):
        errors.append("gpuWorkTelemetryManifestSource.telemetryMetricRows contains duplicate inventory telemetry rows")
    for row in source.get("telemetryMetricRows", []):
        metric_id = row.get("id")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows.{metric_id}.fallbackWhenUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows.{metric_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendTelemetryRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"gpuWorkTelemetryManifestSource.backendTelemetryRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("gpuWorkTelemetryManifestSource.backendTelemetryRows contains duplicate backends")
    for row in source.get("backendTelemetryRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"gpuWorkTelemetryManifestSource.backendTelemetryRows.{backend}.fallbackWhenUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"gpuWorkTelemetryManifestSource.backendTelemetryRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"gpuWorkTelemetryManifestSource.readinessGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any], inventory: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if source.get("sourceInventory") != "../../" + repo_relative(INVENTORY_REPORT):
        errors.append(f"gpuWorkTelemetryManifestSource.sourceInventory must be ../../{repo_relative(INVENTORY_REPORT)}")
    inventory_rows = sorted(row.get("id") for row in inventory.get("telemetryRows", []))
    manifest_rows = sorted(row.get("inventoryTelemetryRow") for row in source.get("telemetryMetricRows", []))
    if manifest_rows != inventory_rows:
        errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows must cover inventory telemetry rows exactly: {manifest_rows}")
    inventory_metrics = {row.get("id"): row for row in inventory.get("telemetryRows", [])}
    for row in source.get("telemetryMetricRows", []):
        inventory_row = inventory_metrics.get(row.get("inventoryTelemetryRow"))
        if inventory_row is None:
            errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows.{row.get('id')} references unknown inventory telemetry row")
            continue
        if row.get("metric") != inventory_row.get("metric"):
            errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows.{row.get('id')}.metric must match inventory")
        if row.get("requiredScope") != inventory_row.get("requiredScope"):
            errors.append(f"gpuWorkTelemetryManifestSource.telemetryMetricRows.{row.get('id')}.requiredScope must match inventory")
    if inventory.get("policy", {}).get("runtimeSubmissionBehaviorChanged") is not False:
        errors.append("visibilityGpuWorkSubmissionInventory.policy.runtimeSubmissionBehaviorChanged must be false")
    if inventory.get("counts", {}).get("runtimeReadyTelemetryRows") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadyTelemetryRows must remain 0")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    covered_rows = {row["inventoryTelemetryRow"] for row in source["telemetryMetricRows"]}
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceInventory": repo_relative(INVENTORY_REPORT),
        "policy": source["policy"],
        "telemetryMetricRows": source["telemetryMetricRows"],
        "backendTelemetryRows": source["backendTelemetryRows"],
        "counts": {
            "telemetryMetricRows": len(source["telemetryMetricRows"]),
            "inventoryTelemetryRowsCovered": len(covered_rows),
            "backendTelemetryRows": len(source["backendTelemetryRows"]),
            "fallbackMetricRows": sum(1 for row in source["telemetryMetricRows"] if row["fallbackWhenUnavailable"]),
            "fallbackBackendRows": sum(1 for row in source["backendTelemetryRows"] if row["fallbackWhenUnavailable"]),
            "runtimeReadyMetricRows": sum(1 for row in source["telemetryMetricRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendTelemetryRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "gpuWorkTelemetryManifest")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"gpuWorkTelemetryManifest.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyMetricRows") != 0:
        errors.append("gpuWorkTelemetryManifest.runtimeReadyMetricRows must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("gpuWorkTelemetryManifest.runtimeReadyBackends must remain 0")
    if counts.get("fallbackMetricRows") != counts.get("telemetryMetricRows"):
        errors.append("gpuWorkTelemetryManifest telemetry metric rows must all declare fallbacks")
    if counts.get("fallbackBackendRows") != counts.get("backendTelemetryRows"):
        errors.append("gpuWorkTelemetryManifest backend telemetry rows must all declare fallbacks")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# GPU Work Telemetry Manifest",
        "",
        "Generated from `data/render-graph/gpu-work-telemetry-manifest.json`. Do not hand-edit.",
        "",
        f"- Runtime telemetry behavior changed: `{report['policy']['runtimeTelemetryBehaviorChanged']}`",
        f"- Telemetry rows are runtime authoritative: `{report['policy']['telemetryRowsAreRuntimeAuthoritative']}`",
        f"- Metric rows: `{report['counts']['telemetryMetricRows']}`",
        "",
        "## Telemetry Metric Rows",
        "",
        "| Row | Inventory row | Metric | Scope | Fallback | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["telemetryMetricRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['inventoryTelemetryRow']}` | `{row['metric']}` | `{row['requiredScope']}` | "
            f"`{row['fallbackWhenUnavailable']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Telemetry Rows", "", "| Backend | Timestamp source | Fallback | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendTelemetryRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['timestampSource']}` | `{row['fallbackWhenUnavailable']}` | "
            f"`{row['runtimeImplementationReady']}` |"
        )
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
    inventory = load_json(INVENTORY_REPORT)
    errors = [*validate_source(source), *validate_dependencies(source, inventory)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated GPU work telemetry artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "telemetryMetricRows": report["counts"]["telemetryMetricRows"],
        "inventoryTelemetryRowsCovered": report["counts"]["inventoryTelemetryRowsCovered"],
        "backendTelemetryRows": report["counts"]["backendTelemetryRows"],
        "fallbackMetricRows": report["counts"]["fallbackMetricRows"],
        "fallbackBackendRows": report["counts"]["fallbackBackendRows"],
        "runtimeReadyMetricRows": report["counts"]["runtimeReadyMetricRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
