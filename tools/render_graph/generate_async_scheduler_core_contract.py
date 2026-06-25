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
    from tools.render_graph.generate_async_readiness_summary import build_summary
    from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_capability_policy import generated_policies
    from .generate_async_readiness_summary import build_summary
    from .generate_async_scheduler_activation_preflight import build_preflight
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_CONTRACT = ROOT / "data" / "render-graph" / "async-scheduler-core-contract.json"
OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.md"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-scheduler-core-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-scheduler-core-contract.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def rows_by_key(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    return {str(row[key]): row for row in rows}


def validate_source_contract(contract: dict[str, Any], graph_ids: set[str]) -> list[str]:
    errors = validate_schema_subset(contract, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncSchedulerCoreContractSource")
    if contract.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncSchedulerCoreContractSource.$schema must be {SOURCE_SCHEMA_REF}: {contract.get('$schema')}")
    if contract.get("graph") not in graph_ids:
        errors.append(f"asyncSchedulerCoreContractSource.graph references unknown graph: {contract.get('graph')}")
    backend_ids = [row.get("backend") for row in contract.get("backendResponsibilities", [])]
    required_backends = contract.get("requiredBackends", [])
    if sorted(required_backends) != REQUIRED_BACKENDS:
        errors.append(f"asyncSchedulerCoreContractSource.requiredBackends must cover dx12, vulkan, webgpu exactly: {required_backends}")
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(
            f"asyncSchedulerCoreContractSource.backendResponsibilities must cover dx12, vulkan, webgpu exactly: {backend_ids}"
        )
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncSchedulerCoreContractSource.backendResponsibilities contains duplicate backend ids")
    stage_ids = [stage.get("id") for stage in contract.get("schedulerStages", [])]
    if len(stage_ids) != len(set(stage_ids)):
        errors.append("asyncSchedulerCoreContractSource.schedulerStages contains duplicate stage ids")
    required_stages = {
        "declare-candidates",
        "resolve-backend-adapter",
        "apply-measured-defaults",
        "verify-device-truth-table",
        "run-activation-preflight",
    }
    missing_stages = sorted(required_stages - set(stage_ids))
    if missing_stages:
        errors.append(f"asyncSchedulerCoreContractSource.schedulerStages missing: {', '.join(missing_stages)}")
    policy = contract.get("schedulerPolicy", {})
    required_policy = {
        "sharedDefinitionRequired": True,
        "runtimeActivationDefault": "denied",
        "fallbackExecutionRequired": True,
        "measuredEvidenceRequiredBeforeAsync": True,
        "unknownDeviceMode": "fallback",
        "truthTableRequired": True,
        "backendAsyncExecutionEnabled": False,
    }
    for key, expected in required_policy.items():
        if policy.get(key) != expected:
            errors.append(f"asyncSchedulerCoreContractSource.schedulerPolicy.{key} must be {expected}")
    for row in contract.get("backendResponsibilities", []):
        backend = row.get("backend")
        if row.get("requiredFallbackQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreContractSource.{backend}.requiredFallbackQueue must be graphics")
        if row.get("asyncExecutionQueue") != "compute":
            errors.append(f"asyncSchedulerCoreContractSource.{backend}.asyncExecutionQueue must be compute")
        if row.get("runtimeActivationAllowed") is not False:
            errors.append(f"asyncSchedulerCoreContractSource.{backend}.runtimeActivationAllowed must be false")
    return errors


def build_contract(source: dict[str, Any], data: dict[str, Any], source_path: Path) -> dict[str, Any]:
    graph_id = source["graph"]
    policy = generated_policies(data)[graph_id]
    adapters = generated_adapters(data)[graph_id]
    readiness = build_summary(data)
    preflight = build_preflight(readiness)

    adapter_rows = rows_by_key(adapters["backendAdapters"], "backend")
    readiness_rows = rows_by_key(readiness["backendRows"], "backend")
    preflight_rows = rows_by_key(preflight["backendRows"], "backend")
    responsibility_rows = rows_by_key(source["backendResponsibilities"], "backend")

    backend_rows = []
    for backend in REQUIRED_BACKENDS:
        responsibility = responsibility_rows[backend]
        adapter = adapter_rows[backend]
        ready = readiness_rows[backend]
        preflight_row = preflight_rows[backend]
        backend_rows.append({
            "backend": backend,
            "queueModel": responsibility["queueModel"],
            "requiredFallbackQueue": responsibility["requiredFallbackQueue"],
            "adapterExecutionQueue": adapter["executionQueue"],
            "preflightExecutionQueue": preflight_row["executionQueue"],
            "asyncExecutionQueue": responsibility["asyncExecutionQueue"],
            "readinessStatus": preflight_row["readinessStatus"],
            "runtimeActivationAllowed": responsibility["runtimeActivationAllowed"],
            "asyncDefaultAllowed": ready["asyncDefaultAllowed"],
            "decision": preflight_row["decision"],
        })

    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": graph_id,
        "sourceContract": repo_relative(source_path),
        "sourceArtifacts": [
            "docs/render-graph/bootstrap-async-capability-policy.json",
            "docs/render-graph/bootstrap-async-backend-plan-adapters.json",
            "docs/render-graph/bootstrap-async-measured-defaults.json",
            "docs/render-graph/bootstrap-async-device-truth-table.json",
            "docs/render-graph/bootstrap-async-readiness-summary.json",
            "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
        ],
        "status": preflight["status"],
        "schedulerPolicy": source["schedulerPolicy"],
        "requiredBackends": REQUIRED_BACKENDS,
        "schedulerStages": [
            {
                **stage,
                "artifactPresent": (ROOT / stage["requiredArtifact"]).exists(),
            }
            for stage in source["schedulerStages"]
        ],
        "backendRows": backend_rows,
        "asyncCandidates": [
            {
                "pass": candidate["pass"],
                "requestedQueue": candidate["queue"],
                "fallbackQueue": candidate["fallbackQueue"],
                "acceptanceGates": candidate["acceptanceGates"],
                "requiredGatesCovered": candidate["requiredGatesCovered"],
            }
            for candidate in policy["asyncCandidates"]
        ],
    }


def validate_generated_contract(contract: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(contract, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncSchedulerCoreContract")
    if contract.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncSchedulerCoreContract.$schema must be {OUTPUT_SCHEMA_REF}: {contract.get('$schema')}")
    if contract.get("status") != "blocked_for_async_activation":
        errors.append("asyncSchedulerCoreContract.status must be blocked_for_async_activation")
    if sorted(contract.get("requiredBackends", [])) != REQUIRED_BACKENDS:
        errors.append("asyncSchedulerCoreContract.requiredBackends must cover dx12, vulkan, webgpu exactly")
    backend_ids = [row.get("backend") for row in contract.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncSchedulerCoreContract.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if not contract.get("asyncCandidates"):
        errors.append("asyncSchedulerCoreContract.asyncCandidates must include at least one async candidate")
    for stage in contract.get("schedulerStages", []):
        if stage.get("artifactPresent") is not True:
            errors.append(f"asyncSchedulerCoreContract.schedulerStages.{stage.get('id')}.artifactPresent must be true")
    for row in contract.get("backendRows", []):
        backend = row.get("backend")
        if row.get("requiredFallbackQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreContract.{backend}.requiredFallbackQueue must be graphics")
        if row.get("adapterExecutionQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreContract.{backend}.adapterExecutionQueue must be graphics")
        if row.get("preflightExecutionQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreContract.{backend}.preflightExecutionQueue must be graphics")
        if row.get("asyncExecutionQueue") != "compute":
            errors.append(f"asyncSchedulerCoreContract.{backend}.asyncExecutionQueue must be compute")
        if row.get("readinessStatus") != "blocked_for_async_enablement":
            errors.append(f"asyncSchedulerCoreContract.{backend}.readinessStatus must be blocked_for_async_enablement")
        if row.get("runtimeActivationAllowed") is not False:
            errors.append(f"asyncSchedulerCoreContract.{backend}.runtimeActivationAllowed must be false")
        if row.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncSchedulerCoreContract.{backend}.asyncDefaultAllowed must be false")
        if row.get("decision") != "denied":
            errors.append(f"asyncSchedulerCoreContract.{backend}.decision must be denied")
    for candidate in contract.get("asyncCandidates", []):
        if candidate.get("fallbackQueue") != "graphics":
            errors.append(f"asyncSchedulerCoreContract.{candidate.get('pass')}.fallbackQueue must be graphics")
        missing = [gate for gate, covered in candidate.get("requiredGatesCovered", {}).items() if not covered]
        if missing:
            errors.append(
                f"asyncSchedulerCoreContract.{candidate.get('pass')}.requiredGatesCovered missing: {', '.join(missing)}"
            )
    return errors


def render_markdown(contract: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Scheduler Core Contract",
        "",
        "Generated from `data/render-graph/async-scheduler-core-contract.json` and async scheduler evidence. Do not hand-edit.",
        "",
        f"- Graph: `{contract['graph']}`",
        f"- Status: `{contract['status']}`",
        f"- Source contract: `{contract['sourceContract']}`",
        f"- Runtime activation default: `{contract['schedulerPolicy']['runtimeActivationDefault']}`",
        f"- Unknown device mode: `{contract['schedulerPolicy']['unknownDeviceMode']}`",
        f"- Backend async execution enabled: `{contract['schedulerPolicy']['backendAsyncExecutionEnabled']}`",
        "",
        "## Scheduler Stages",
        "",
        "| Stage | Owner | Required artifact | Artifact present | Activation blocker |",
        "|---|---|---|---|---|",
    ]
    for stage in contract["schedulerStages"]:
        lines.append(
            f"| `{stage['id']}` | `{stage['owner']}` | `{stage['requiredArtifact']}` | "
            f"{stage['artifactPresent']} | `{stage['activationBlocker']}` |"
        )
    lines.extend([
        "",
        "## Backend Rows",
        "",
        "| Backend | Queue model | Fallback queue | Adapter queue | Preflight queue | Async queue | Readiness | Runtime activation | Async default | Decision |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ])
    for row in contract["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['queueModel']}` | `{row['requiredFallbackQueue']}` | "
            f"`{row['adapterExecutionQueue']}` | `{row['preflightExecutionQueue']}` | `{row['asyncExecutionQueue']}` | "
            f"`{row['readinessStatus']}` | {row['runtimeActivationAllowed']} | {row['asyncDefaultAllowed']} | "
            f"`{row['decision']}` |"
        )
    lines.extend([
        "",
        "## Async Candidates",
        "",
        "| Pass | Requested queue | Fallback queue | Acceptance gates | Covered required gates |",
        "|---|---|---|---|---|",
    ])
    for candidate in contract["asyncCandidates"]:
        gates = ", ".join(f"`{gate}`" for gate in candidate["acceptanceGates"])
        covered = ", ".join(
            f"`{gate}`={'yes' if covered else 'no'}"
            for gate, covered in candidate["requiredGatesCovered"].items()
        )
        lines.append(
            f"| `{candidate['pass']}` | `{candidate['requestedQueue']}` | `{candidate['fallbackQueue']}` | "
            f"{gates} | {covered} |"
        )
    lines.extend(["", "## Sources", ""])
    for source in contract["sourceArtifacts"]:
        lines.append(f"- `{source}`")
    return "\n".join(lines) + "\n"


def write_outputs(contract: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(contract, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(contract)}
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
    source = load_json(contract_path)
    source_errors = validate_source_contract(source, {graph["id"] for graph in data["graphs"]})
    if source_errors:
        print(json.dumps({"status": "fail", "errors": source_errors}, indent=2))
        return 1
    try:
        contract = build_contract(source, data, contract_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    generated_errors = validate_generated_contract(contract)
    if generated_errors:
        print(json.dumps({"status": "fail", "errors": generated_errors}, indent=2))
        return 1
    stale = write_outputs(contract, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "contract": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "activation": "denied",
        "backends": sorted(row["backend"] for row in contract["backendRows"]),
        "asyncCandidates": len(contract["asyncCandidates"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
