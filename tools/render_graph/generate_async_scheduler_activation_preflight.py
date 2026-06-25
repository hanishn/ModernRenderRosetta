#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_readiness_summary import OUTPUT as READINESS_SUMMARY
    from tools.render_graph.generate_async_readiness_summary import build_summary
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_readiness_summary import OUTPUT as READINESS_SUMMARY
    from .generate_async_readiness_summary import build_summary
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.md"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-scheduler-activation-preflight.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def denial_reasons(row: dict[str, Any], readiness_status: str) -> list[str]:
    reasons: list[str] = []
    if readiness_status == "blocked_for_async_enablement":
        reasons.append("readiness-summary-blocked")
    if row["schedulerMode"] != "async":
        reasons.append("scheduler-mode-not-async")
    if row["executionQueue"] != "compute":
        reasons.append("execution-queue-not-compute")
    if row["truthTableMeasuredDeviceCount"] == 0:
        reasons.append("no-measured-device-rows")
    if not row["ingestionArtifactManifestPresent"]:
        reasons.append("ingestion-artifact-manifest-missing")
    if row["ingestionArtifactManifestArtifactCount"] != 2:
        reasons.append("ingestion-artifact-manifest-count-invalid")
    if not row["ingestionArtifactManifestSharesSourceTruthTable"]:
        reasons.append("ingestion-artifact-manifest-source-hash-not-shared")
    if row["ingestionArtifactManifestTruthTableMutationAllowed"]:
        reasons.append("ingestion-artifact-manifest-allows-truth-table-mutation")
    if row["ingestionArtifactManifestWriteDecision"] != "denied":
        reasons.append("ingestion-artifact-manifest-write-not-denied")
    if not row["writeGuardAllowed"]:
        reasons.append("write-guard-denied")
    if not row["asyncDefaultAllowed"]:
        reasons.append("async-default-not-allowed")
    return reasons


def build_preflight(readiness: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for row in readiness["backendRows"]:
        reasons = denial_reasons(row, readiness["status"])
        manifest_ready = (
            row["ingestionArtifactManifestPresent"]
            and row["ingestionArtifactManifestArtifactCount"] == 2
            and row["ingestionArtifactManifestSharesSourceTruthTable"]
            and not row["ingestionArtifactManifestTruthTableMutationAllowed"]
            and row["ingestionArtifactManifestWriteDecision"] == "denied"
        )
        rows.append({
            "backend": row["backend"],
            "readinessStatus": readiness["status"],
            "schedulerMode": row["schedulerMode"],
            "executionQueue": row["executionQueue"],
            "readinessBlocked": readiness["status"] == "blocked_for_async_enablement",
            "manifestProvenanceReady": manifest_ready,
            "writeGuardAllowed": row["writeGuardAllowed"],
            "asyncDefaultAllowed": row["asyncDefaultAllowed"],
            "asyncSchedulerActivationAllowed": False,
            "decision": "denied",
            "denialReasons": reasons,
        })
    return {
        "$schema": SCHEMA_REF,
        "graph": readiness["graph"],
        "status": "blocked_for_async_activation",
        "sourceReadinessSummary": repo_relative(READINESS_SUMMARY),
        "requiredBackends": REQUIRED_BACKENDS,
        "globalDecision": {
            "asyncSchedulerActivationAllowed": False,
            "decision": "denied",
            "reason": "Async scheduler activation requires unblocked readiness, measured backend evidence, compute execution, write approval, and async defaults.",
        },
        "backendRows": rows,
    }


def validate_preflight(preflight: dict[str, Any], readiness: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(preflight, load_json(ROOT / SCHEMA_PATH), "asyncSchedulerActivationPreflight")
    if preflight.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncSchedulerActivationPreflight.$schema must be {SCHEMA_REF}: {preflight.get('$schema')}")
    if preflight.get("status") != "blocked_for_async_activation":
        errors.append("asyncSchedulerActivationPreflight.status must be blocked_for_async_activation")
    if preflight.get("sourceReadinessSummary") != repo_relative(READINESS_SUMMARY):
        errors.append("asyncSchedulerActivationPreflight.sourceReadinessSummary must match generated readiness summary")
    if sorted(preflight.get("requiredBackends", [])) != REQUIRED_BACKENDS:
        errors.append("asyncSchedulerActivationPreflight.requiredBackends must cover dx12, vulkan, webgpu exactly")
    decision = preflight.get("globalDecision", {})
    if decision.get("asyncSchedulerActivationAllowed") is not False:
        errors.append("asyncSchedulerActivationPreflight.globalDecision.asyncSchedulerActivationAllowed must be false")
    if decision.get("decision") != "denied":
        errors.append("asyncSchedulerActivationPreflight.globalDecision.decision must be denied")
    readiness_rows = {row["backend"]: row for row in readiness["backendRows"]}
    backend_ids = [row.get("backend") for row in preflight.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncSchedulerActivationPreflight.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    for row in preflight.get("backendRows", []):
        backend = row.get("backend")
        readiness_row = readiness_rows.get(backend)
        if not readiness_row:
            continue
        expected_reasons = denial_reasons(readiness_row, readiness["status"])
        if row.get("readinessStatus") != readiness["status"]:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.readinessStatus must match readiness summary")
        if row.get("schedulerMode") != readiness_row["schedulerMode"]:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.schedulerMode must match readiness summary")
        if row.get("executionQueue") != readiness_row["executionQueue"]:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.executionQueue must match readiness summary")
        if row.get("readinessBlocked") is not True:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.readinessBlocked must be true")
        if row.get("manifestProvenanceReady") is not True:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.manifestProvenanceReady must be true")
        if row.get("writeGuardAllowed") is not False:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.writeGuardAllowed must be false")
        if row.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.asyncDefaultAllowed must be false")
        if row.get("asyncSchedulerActivationAllowed") is not False:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.asyncSchedulerActivationAllowed must be false")
        if row.get("decision") != "denied":
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.decision must be denied")
        if row.get("denialReasons") != expected_reasons:
            errors.append(f"asyncSchedulerActivationPreflight.{backend}.denialReasons must match generated readiness blockers")
    return errors


def render_markdown(preflight: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Scheduler Activation Preflight",
        "",
        "Generated from async readiness summary. Do not hand-edit.",
        "",
        f"- Graph: `{preflight['graph']}`",
        f"- Status: `{preflight['status']}`",
        f"- Global decision: `{preflight['globalDecision']['decision']}`",
        f"- Async scheduler activation allowed: `{preflight['globalDecision']['asyncSchedulerActivationAllowed']}`",
        "",
        "## Backend Rows",
        "",
        "| Backend | Readiness | Mode | Queue | Manifest provenance | Write guard | Async default | Activation | Decision | Denial reasons |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in preflight["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['readinessStatus']}` | `{row['schedulerMode']}` | `{row['executionQueue']}` | "
            f"{row['manifestProvenanceReady']} | {row['writeGuardAllowed']} | {row['asyncDefaultAllowed']} | "
            f"{row['asyncSchedulerActivationAllowed']} | `{row['decision']}` | {', '.join(f'`{reason}`' for reason in row['denialReasons'])} |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(preflight: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(preflight, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(preflight)}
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
    try:
        readiness = build_summary(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    preflight = build_preflight(readiness)
    preflight_errors = validate_preflight(preflight, readiness)
    if preflight_errors:
        print(json.dumps({"status": "fail", "errors": preflight_errors}, indent=2))
        return 1
    stale = write_outputs(preflight, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "preflight": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "activation": preflight["globalDecision"]["decision"],
        "backends": sorted(row["backend"] for row in preflight["backendRows"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
