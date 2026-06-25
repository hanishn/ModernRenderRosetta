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
    from tools.render_graph.generate_async_device_identity_capture import generated_capture_plans as generated_identity_capture_plans
    from tools.render_graph.generate_async_device_truth_table import generated_truth_tables
    from tools.render_graph.generate_async_measured_defaults import generated_defaults
    from tools.render_graph.generate_async_measurement_ingestion_artifact_manifest import build_artifact_manifest
    from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from tools.render_graph.generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
    from tools.render_graph.generate_async_measurement_ingestion_report import build_report, validate_report
    from tools.render_graph.generate_async_measurement_truth_table_patch import OUTPUT as TRUTH_TABLE_PATCH
    from tools.render_graph.generate_async_measurement_truth_table_patch import build_patch_preview, validate_patch_preview
    from tools.render_graph.generate_async_timing_evidence_capture import generated_capture_plans as generated_timing_capture_plans
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_device_identity_capture import generated_capture_plans as generated_identity_capture_plans
    from .generate_async_device_truth_table import generated_truth_tables
    from .generate_async_measured_defaults import generated_defaults
    from .generate_async_measurement_ingestion_artifact_manifest import build_artifact_manifest
    from .generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from .generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
    from .generate_async_measurement_ingestion_report import build_report, validate_report
    from .generate_async_measurement_truth_table_patch import OUTPUT as TRUTH_TABLE_PATCH
    from .generate_async_measurement_truth_table_patch import build_patch_preview, validate_patch_preview
    from .generate_async_timing_evidence_capture import generated_capture_plans as generated_timing_capture_plans
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.md"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-readiness-summary.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
EXPORT_CONTRACT = ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json"
TIMING_SAMPLES = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json"
TIMING_MANIFEST = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json"


def gate(reason: str) -> dict[str, str]:
    return {"status": "pass", "reason": reason}


def by_key(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {str(row[key]): row for row in rows}


def build_summary(data: dict[str, Any]) -> dict[str, Any]:
    graph = data["graphs"][0]
    graph_id = graph["id"]
    defaults = generated_defaults(data)[graph_id]
    adapters = generated_adapters(data)[graph_id]
    truth_table = generated_truth_tables(data)[graph_id]
    identity_capture = generated_identity_capture_plans(data)[graph_id]
    timing_capture = generated_timing_capture_plans(data)[graph_id]
    ingestion_contract = generated_ingestion_contracts(data)[graph_id]
    ingestion_report = build_report(ingestion_contract, INGESTION_REPORT)
    report_errors = validate_report(ingestion_report, ingestion_contract, INGESTION_REPORT)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    truth_table_patch = build_patch_preview(ingestion_report, TRUTH_TABLE_PATCH)
    patch_errors = validate_patch_preview(truth_table_patch, ingestion_report, TRUTH_TABLE_PATCH)
    if patch_errors:
        raise ValueError("\n".join(patch_errors))
    ingestion_artifact_manifest = build_artifact_manifest(ingestion_report, truth_table_patch)
    export_contract = load_json(EXPORT_CONTRACT)
    timing_samples = load_json(TIMING_SAMPLES)
    timing_manifest = load_json(TIMING_MANIFEST)

    adapter_rows = by_key(adapters["backendAdapters"], "backend")
    truth_rows = by_key(truth_table["backendRows"], "backend")
    identity_rows = by_key(identity_capture["backendRows"], "backend")
    timing_rows = by_key(timing_capture["backendRows"], "backend")
    export_rows = by_key(export_contract["backends"], "id")
    manifest_rows = by_key(timing_manifest["sampleFiles"], "backend")
    sample_rows = by_key(timing_samples["samples"], "backend")

    backend_rows = []
    for backend in REQUIRED_BACKENDS:
        adapter = adapter_rows[backend]
        truth = truth_rows[backend]
        identity = identity_rows[backend]
        timing = timing_rows[backend]
        export = export_rows[backend]
        manifest = manifest_rows[backend]
        sample = sample_rows[backend]
        write_guard_allowed = (
            export_contract["exportPolicy"]["runtimeWritesEnabled"]
            and not export_contract["exportPolicy"]["dryRunOnly"]
            and export["runtimeExportReady"]
            and export["sampleOutputReady"]
            and export["manifestOutputReady"]
            and manifest["sampleOutputReady"]
            and sample["outputRowReady"]
        )
        backend_rows.append({
            "backend": backend,
            "schedulerMode": adapter["mode"],
            "executionQueue": adapter["executionQueue"],
            "truthTableMeasuredDeviceCount": truth["measuredDeviceCount"],
            "identityOutputRowReady": identity["outputRowReady"],
            "timingMeasurementOutputReady": timing["measurementOutputReady"],
            "timingOutputRowReady": timing["outputRowReady"],
            "sampleOutputReady": sample["outputRowReady"] or manifest["sampleOutputReady"] or export["sampleOutputReady"],
            "manifestOutputReady": export["manifestOutputReady"] or timing_manifest["manifestPolicy"]["manifestOutputReady"],
            "ingestionArtifactManifestPresent": True,
            "ingestionArtifactManifestArtifactCount": ingestion_artifact_manifest["artifactCount"],
            "ingestionArtifactManifestSharesSourceTruthTable": ingestion_artifact_manifest["allArtifactsShareSourceTruthTable"],
            "ingestionArtifactManifestTruthTableMutationAllowed": ingestion_artifact_manifest["truthTableMutationAllowed"],
            "ingestionArtifactManifestWriteDecision": ingestion_artifact_manifest["writeDecision"],
            "writeGuardAllowed": bool(write_guard_allowed),
            "asyncDefaultAllowed": (
                defaults["defaultDecision"]["asyncEnabledByDefault"]
                or truth["asyncDefaultAllowed"]
                or identity["asyncDefaultAllowed"]
                or timing["asyncDefaultAllowed"]
                or sample["asyncDefaultAllowed"]
                or manifest["asyncDefaultAllowed"]
                or export["asyncDefaultAllowed"]
            ),
        })

    return {
        "$schema": SCHEMA_REF,
        "graph": graph_id,
        "status": "blocked_for_async_enablement",
        "sourceArtifacts": [
            "docs/render-graph/bootstrap-async-measured-defaults.json",
            "docs/render-graph/bootstrap-async-backend-plan-adapters.json",
            "docs/render-graph/bootstrap-async-device-truth-table.json",
            "docs/render-graph/bootstrap-async-device-identity-capture.json",
            "docs/render-graph/bootstrap-async-timing-evidence-capture.json",
            "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
            "build/async-measurement-ingestion/artifact-manifest.json",
            "tests/fixtures/render-graph/async-timing-samples.json",
            "data/render-graph/async-timing-sample-export-contract.json",
            "tests/fixtures/render-graph/async-timing-sample-manifest.json",
        ],
        "requiredBackends": REQUIRED_BACKENDS,
        "gates": {
            "schedulerFallback": gate("Async scheduler default remains fallback and backend adapters execute on graphics."),
            "truthTableEvidence": gate("No measured device rows exist, so async defaults are blocked."),
            "identityCapture": gate("Device identity capture remains dry-run with no output rows."),
            "timingCapture": gate("Timing capture remains dry-run with no measurement or output rows."),
            "timingSamples": gate("Timing sample fixture rows exist for all backends but are not output-ready."),
            "exportContract": gate("Runtime writes, measurement execution, truth-table writes, and async defaults are disabled."),
            "manifestFixture": gate("Manifest fixture is dry-run and not output-ready."),
            "measurementIngestion": gate("Measurement ingestion is dry-run with no accepted rows or truth-table patch output."),
            "ingestionArtifactManifest": gate(
                "Ingestion artifact manifest shares one source truth-table hash and denies truth-table mutation."
            ),
            "writeGuard": gate("Generated write guard denies all backend write requests."),
        },
        "backendRows": backend_rows,
    }


def validate_summary(summary: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(summary, load_json(ROOT / SCHEMA_PATH), "asyncReadinessSummary")
    if summary.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncReadinessSummary.$schema must be {SCHEMA_REF}: {summary.get('$schema')}")
    if sorted(summary.get("requiredBackends", [])) != REQUIRED_BACKENDS:
        errors.append("asyncReadinessSummary.requiredBackends must cover dx12, vulkan, webgpu exactly")
    backend_ids = [row.get("backend") for row in summary.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncReadinessSummary.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    for row in summary.get("backendRows", []):
        backend = row.get("backend")
        if row.get("schedulerMode") != "fallback":
            errors.append(f"asyncReadinessSummary.{backend}.schedulerMode must be fallback")
        if row.get("executionQueue") != "graphics":
            errors.append(f"asyncReadinessSummary.{backend}.executionQueue must be graphics")
        if row.get("truthTableMeasuredDeviceCount") != 0:
            errors.append(f"asyncReadinessSummary.{backend}.truthTableMeasuredDeviceCount must be 0")
        for field in (
            "identityOutputRowReady",
            "timingMeasurementOutputReady",
            "timingOutputRowReady",
            "sampleOutputReady",
            "manifestOutputReady",
            "ingestionArtifactManifestPresent",
            "ingestionArtifactManifestSharesSourceTruthTable",
            "ingestionArtifactManifestTruthTableMutationAllowed",
            "writeGuardAllowed",
            "asyncDefaultAllowed",
        ):
            expected = field in {"ingestionArtifactManifestPresent", "ingestionArtifactManifestSharesSourceTruthTable"}
            if row.get(field) is not expected:
                errors.append(f"asyncReadinessSummary.{backend}.{field} must be {str(expected).lower()}")
        if row.get("ingestionArtifactManifestArtifactCount") != 2:
            errors.append(f"asyncReadinessSummary.{backend}.ingestionArtifactManifestArtifactCount must be 2")
        if row.get("ingestionArtifactManifestWriteDecision") != "denied":
            errors.append(f"asyncReadinessSummary.{backend}.ingestionArtifactManifestWriteDecision must be denied")
        for field in (
            "writeGuardAllowed",
            "asyncDefaultAllowed",
        ):
            if row.get(field) is not False:
                errors.append(f"asyncReadinessSummary.{backend}.{field} must be false")
    return errors


def render_markdown(summary: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Readiness Summary",
        "",
        "Generated from async render-graph contracts and fixtures. Do not hand-edit.",
        "",
        f"- Graph: `{summary['graph']}`",
        f"- Status: `{summary['status']}`",
        "",
        "## Gates",
        "",
        "| Gate | Status | Reason |",
        "|---|---|---|",
    ]
    for name, gate_row in summary["gates"].items():
        lines.append(f"| `{name}` | `{gate_row['status']}` | {gate_row['reason']} |")
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Mode | Queue | Measured devices | Identity row | Timing measurement | Timing row | Sample output | Manifest output | Ingestion manifest | Manifest artifacts | Manifest mutation | Write guard | Async default |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ])
    for row in summary["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['schedulerMode']}` | `{row['executionQueue']}` | "
            f"{row['truthTableMeasuredDeviceCount']} | {row['identityOutputRowReady']} | "
            f"{row['timingMeasurementOutputReady']} | {row['timingOutputRowReady']} | {row['sampleOutputReady']} | "
            f"{row['manifestOutputReady']} | {row['ingestionArtifactManifestPresent']} | "
            f"{row['ingestionArtifactManifestArtifactCount']} | {row['ingestionArtifactManifestTruthTableMutationAllowed']} | "
            f"{row['writeGuardAllowed']} | {row['asyncDefaultAllowed']} |"
        )
    lines.extend(["", "## Sources", ""])
    for source in summary["sourceArtifacts"]:
        lines.append(f"- `{source}`")
    return "\n".join(lines) + "\n"


def write_outputs(summary: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(summary, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(summary)}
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
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    summary = build_summary(data)
    summary_errors = validate_summary(summary)
    if summary_errors:
        print(json.dumps({"status": "fail", "errors": summary_errors}, indent=2))
        return 1
    stale = write_outputs(summary, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "summary": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "readiness": summary["status"],
        "backends": sorted(row["backend"] for row in summary["backendRows"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
