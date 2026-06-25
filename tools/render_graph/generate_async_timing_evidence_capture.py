#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_device_identity_capture import generated_capture_plans as generated_identity_capture_plans
    from tools.render_graph.generate_async_device_truth_table import generated_truth_tables
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_device_identity_capture import generated_capture_plans as generated_identity_capture_plans
    from .generate_async_device_truth_table import generated_truth_tables
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_CAPTURE_PLAN = ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-timing-evidence-capture-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-timing-evidence-capture.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
PREREQUISITE_EVIDENCE = {"device-identity", "driver-version", "queue-family-topology"}
CAPTURED_EVIDENCE = {"gpu-timing", "cpu-timing", "regression-window"}


def validate_source_capture_plan(
    capture_plan: dict[str, Any],
    graph_ids: set[str],
    truth_table: dict[str, Any],
    identity_capture: dict[str, Any],
) -> list[str]:
    errors = validate_schema_subset(capture_plan, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncTimingEvidenceCaptureSource")
    if capture_plan.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncTimingEvidenceCaptureSource.$schema must be {SOURCE_SCHEMA_REF}: {capture_plan.get('$schema')}")
    if capture_plan.get("graph") not in graph_ids:
        errors.append(f"asyncTimingEvidenceCaptureSource.graph references unknown graph: {capture_plan.get('graph')}")
    if capture_plan.get("graph") != truth_table.get("graph"):
        errors.append(
            "asyncTimingEvidenceCaptureSource.graph must match async device truth table graph: "
            f"{capture_plan.get('graph')} != {truth_table.get('graph')}"
        )
    if capture_plan.get("graph") != identity_capture.get("graph"):
        errors.append(
            "asyncTimingEvidenceCaptureSource.graph must match async device identity capture graph: "
            f"{capture_plan.get('graph')} != {identity_capture.get('graph')}"
        )
    policy = capture_plan.get("capturePolicy", {})
    if policy.get("dryRunOnly") is not True:
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.dryRunOnly must be true")
    if policy.get("allowUnknownDevices") is not True:
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.allowUnknownDevices must be true")
    if policy.get("unknownDeviceMode") != "fallback":
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.unknownDeviceMode must be fallback")
    if policy.get("backendAsyncExecutionEnabled") is not False:
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.backendAsyncExecutionEnabled must be false")
    if policy.get("measurementExecutionEnabled") is not False:
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.measurementExecutionEnabled must be false")
    if policy.get("writesTruthTableRows") is not False:
        errors.append("asyncTimingEvidenceCaptureSource.capturePolicy.writesTruthTableRows must be false")
    required_evidence = set(capture_plan.get("requiredTruthTableEvidence", []))
    truth_table_evidence = set(truth_table.get("requiredEvidence", []))
    if required_evidence != truth_table_evidence:
        errors.append("asyncTimingEvidenceCaptureSource.requiredTruthTableEvidence must match async device truth table requiredEvidence")
    prerequisite_evidence = set(capture_plan.get("prerequisiteEvidence", []))
    if prerequisite_evidence != PREREQUISITE_EVIDENCE:
        errors.append("asyncTimingEvidenceCaptureSource.prerequisiteEvidence must be device-identity, driver-version, queue-family-topology")
    identity_capture_evidence = set(identity_capture.get("capturedEvidence", []))
    if prerequisite_evidence != identity_capture_evidence:
        errors.append("asyncTimingEvidenceCaptureSource.prerequisiteEvidence must match async device identity capture capturedEvidence")
    captured_evidence = set(capture_plan.get("capturedEvidence", []))
    if captured_evidence != CAPTURED_EVIDENCE:
        errors.append("asyncTimingEvidenceCaptureSource.capturedEvidence must be gpu-timing, cpu-timing, regression-window")
    if prerequisite_evidence & captured_evidence:
        errors.append("asyncTimingEvidenceCaptureSource prerequisite and captured evidence must not overlap")
    if prerequisite_evidence | captured_evidence != required_evidence:
        errors.append("asyncTimingEvidenceCaptureSource prerequisite plus captured evidence must cover required truth-table evidence")
    backend_ids = [backend.get("id") for backend in capture_plan.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncTimingEvidenceCaptureSource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncTimingEvidenceCaptureSource.backends contains duplicate backend ids")
    identity_backends = {row.get("backend") for row in identity_capture.get("backendRows", [])}
    if set(backend_ids) != identity_backends:
        errors.append("asyncTimingEvidenceCaptureSource.backends must match async device identity capture backendRows")
    for backend in capture_plan.get("backends", []):
        backend_id = backend.get("id")
        if backend.get("captureMode") != "dry-run":
            errors.append(f"asyncTimingEvidenceCaptureSource.backends.{backend_id}.captureMode must be dry-run")
        if backend.get("measurementOutputReady") is not False:
            errors.append(f"asyncTimingEvidenceCaptureSource.backends.{backend_id}.measurementOutputReady must be false")
        if backend.get("outputRowReady") is not False:
            errors.append(f"asyncTimingEvidenceCaptureSource.backends.{backend_id}.outputRowReady must be false")
        if backend.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncTimingEvidenceCaptureSource.backends.{backend_id}.asyncDefaultAllowed must be false")
    return errors


def build_capture_plan(
    capture_plan: dict[str, Any],
    truth_table: dict[str, Any],
    identity_capture: dict[str, Any],
    source_capture_plan_path: Path,
) -> dict[str, Any]:
    backend_rows = [
        {
            "backend": backend["id"],
            "captureMode": backend["captureMode"],
            "gpuTimingSource": backend["gpuTimingSource"],
            "cpuTimingSource": backend["cpuTimingSource"],
            "regressionWindowSource": backend["regressionWindowSource"],
            "measurementOutputReady": backend["measurementOutputReady"],
            "outputRowReady": backend["outputRowReady"],
            "asyncDefaultAllowed": backend["asyncDefaultAllowed"],
        }
        for backend in capture_plan["backends"]
    ]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": capture_plan["graph"],
        "sourceCapturePlan": repo_relative(source_capture_plan_path),
        "sourceTruthTable": truth_table["sourceTruthTable"],
        "sourceIdentityCapture": identity_capture["sourceCapturePlan"],
        "capturePolicy": capture_plan["capturePolicy"],
        "requiredTruthTableEvidence": capture_plan["requiredTruthTableEvidence"],
        "prerequisiteEvidence": capture_plan["prerequisiteEvidence"],
        "capturedEvidence": capture_plan["capturedEvidence"],
        "backendRows": backend_rows,
        "captureRowCount": len(backend_rows),
        "measurementOutputReadyCount": sum(1 for row in backend_rows if row["measurementOutputReady"]),
        "outputRowReadyCount": sum(1 for row in backend_rows if row["outputRowReady"]),
        "asyncDefaultAllowed": any(row["asyncDefaultAllowed"] for row in backend_rows),
    }


def validate_generated_capture_plan(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncTimingEvidenceCapture")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncTimingEvidenceCapture.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    backend_ids = [backend.get("backend") for backend in report.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncTimingEvidenceCapture.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if report.get("measurementOutputReadyCount") != 0:
        errors.append("asyncTimingEvidenceCapture.measurementOutputReadyCount must be 0 for dry-run capture")
    if report.get("outputRowReadyCount") != 0:
        errors.append("asyncTimingEvidenceCapture.outputRowReadyCount must be 0 for dry-run capture")
    if report.get("asyncDefaultAllowed") is not False:
        errors.append("asyncTimingEvidenceCapture.asyncDefaultAllowed must be false")
    for backend in report.get("backendRows", []):
        if backend.get("captureMode") != "dry-run":
            errors.append(f"asyncTimingEvidenceCapture.{backend.get('backend')}.captureMode must be dry-run")
        if backend.get("measurementOutputReady") is not False:
            errors.append(f"asyncTimingEvidenceCapture.{backend.get('backend')}.measurementOutputReady must be false")
        if backend.get("outputRowReady") is not False:
            errors.append(f"asyncTimingEvidenceCapture.{backend.get('backend')}.outputRowReady must be false")
        if backend.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncTimingEvidenceCapture.{backend.get('backend')}.asyncDefaultAllowed must be false")
    return errors


def generated_capture_plans(data: dict[str, Any], capture_plan_path: Path = DEFAULT_CAPTURE_PLAN) -> dict[str, dict[str, Any]]:
    source_capture_plan = load_json(capture_plan_path)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    graph_id = source_capture_plan.get("graph", "")
    truth_table = generated_truth_tables(data).get(graph_id, {})
    identity_capture = generated_identity_capture_plans(data).get(graph_id, {})
    source_errors = validate_source_capture_plan(source_capture_plan, graph_ids, truth_table, identity_capture)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    report = build_capture_plan(source_capture_plan, truth_table, identity_capture, capture_plan_path)
    report_errors = validate_generated_capture_plan(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {graph_id: report}


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-async-timing-evidence-capture.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Timing Evidence Capture",
        "",
        "Generated from `data/render-graph/async-timing-evidence-capture.json`. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source capture plan: `{report['sourceCapturePlan']}`",
        f"- Source truth table: `{report['sourceTruthTable']}`",
        f"- Source identity capture: `{report['sourceIdentityCapture']}`",
        f"- Dry run only: `{report['capturePolicy']['dryRunOnly']}`",
        f"- Measurement execution enabled: `{report['capturePolicy']['measurementExecutionEnabled']}`",
        f"- Writes truth-table rows: `{report['capturePolicy']['writesTruthTableRows']}`",
        f"- Measurement output ready count: `{report['measurementOutputReadyCount']}`",
        f"- Output row ready count: `{report['outputRowReadyCount']}`",
        f"- Async default allowed: `{report['asyncDefaultAllowed']}`",
        "",
        "## Evidence",
        "",
        "| Kind | Evidence |",
        "|---|---|",
    ]
    for evidence in report["prerequisiteEvidence"]:
        lines.append(f"| Prerequisite | `{evidence}` |")
    for evidence in report["capturedEvidence"]:
        lines.append(f"| Planned timing | `{evidence}` |")
    lines.extend([
        "",
        "## Backend Capture Rows",
        "",
        "| Backend | Mode | GPU timing source | CPU timing source | Regression source | Measurement ready | Row ready | Async default |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for backend in report["backendRows"]:
        lines.append(
            f"| `{backend['backend']}` | `{backend['captureMode']}` | `{backend['gpuTimingSource']}` | "
            f"`{backend['cpuTimingSource']}` | `{backend['regressionWindowSource']}` | "
            f"`{backend['measurementOutputReady']}` | `{backend['outputRowReady']}` | `{backend['asyncDefaultAllowed']}` |"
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
    parser.add_argument("--capture-plan", type=Path, default=DEFAULT_CAPTURE_PLAN)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    capture_plan_path = args.capture_plan if args.capture_plan.is_absolute() else ROOT / args.capture_plan
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        capture_plans = generated_capture_plans(data, capture_plan_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    json_paths = artifact_paths(data)
    outputs: dict[Path, str] = {}
    for graph_id, report in capture_plans.items():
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
        "capturePlans": len(capture_plans),
        "captureRows": sum(report["captureRowCount"] for report in capture_plans.values()),
        "measurementOutputReadyCount": sum(report["measurementOutputReadyCount"] for report in capture_plans.values()),
        "outputRowReadyCount": sum(report["outputRowReadyCount"] for report in capture_plans.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
