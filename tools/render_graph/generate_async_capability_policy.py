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
    from tools.render_graph.generate_queue_schedule import generated_schedules
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .generate_queue_schedule import generated_schedules
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_POLICY = ROOT / "data" / "render-graph" / "async-capability-policy.json"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-capability-policy-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-capability-policy.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)


def validate_source_policy(policy: dict[str, Any], graph_ids: set[str]) -> list[str]:
    errors = validate_schema_subset(policy, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncCapabilityPolicySource")
    if policy.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncCapabilityPolicySource.$schema must be {SOURCE_SCHEMA_REF}: {policy.get('$schema')}")
    if policy.get("graph") not in graph_ids:
        errors.append(f"asyncCapabilityPolicySource.graph references unknown graph: {policy.get('graph')}")
    backend_ids = [backend.get("id") for backend in policy.get("backends", [])]
    if sorted(backend_ids) != ["dx12", "vulkan", "webgpu"]:
        errors.append(f"asyncCapabilityPolicySource.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("asyncCapabilityPolicySource.backends contains duplicate backend ids")
    if policy.get("policy", {}).get("measurementRequiredBeforeAsyncDefault") is not True:
        errors.append("asyncCapabilityPolicySource.policy.measurementRequiredBeforeAsyncDefault must be true")
    if policy.get("policy", {}).get("truthTableRequired") is not True:
        errors.append("asyncCapabilityPolicySource.policy.truthTableRequired must be true")
    if policy.get("policy", {}).get("fallbackRequiredForEveryAsyncCandidate") is not True:
        errors.append("asyncCapabilityPolicySource.policy.fallbackRequiredForEveryAsyncCandidate must be true")
    return errors


def build_policy(policy: dict[str, Any], schedule: dict[str, Any], source_policy_path: Path) -> dict[str, Any]:
    required_gates = policy["requiredGates"]
    candidate_required_gates = policy["candidateRequiredGates"]
    async_candidates = []
    for entry in schedule["entries"]:
        if not entry["asyncCandidate"]:
            continue
        async_candidates.append({
            "pass": entry["pass"],
            "queue": entry["queue"],
            "queueKind": entry["queueKind"],
            "fallbackQueue": entry["effectiveFallbackQueue"],
            "acceptanceGates": entry["acceptanceGates"],
            "requiredGatesCovered": {
                gate: gate in entry["acceptanceGates"]
                for gate in candidate_required_gates
            },
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": policy["graph"],
        "sourcePolicy": repo_relative(source_policy_path),
        "sourceSchedule": "docs/render-graph/bootstrap-queue-schedule.json",
        "requiredGates": required_gates,
        "candidateRequiredGates": candidate_required_gates,
        "policy": policy["policy"],
        "backends": policy["backends"],
        "asyncCandidates": async_candidates,
    }


def validate_generated_policy(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncCapabilityPolicy")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncCapabilityPolicy.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    if not report.get("asyncCandidates"):
        errors.append(f"{report.get('graph')} async capability policy must include at least one async candidate")
    for candidate in report.get("asyncCandidates", []):
        if not candidate.get("fallbackQueue"):
            errors.append(f"{report.get('graph')} async candidate {candidate.get('pass')} must declare fallbackQueue")
        missing = [gate for gate, covered in candidate.get("requiredGatesCovered", {}).items() if not covered]
        if missing:
            errors.append(f"{report.get('graph')} async candidate {candidate.get('pass')} missing gates: {', '.join(missing)}")
    return errors


def generated_policies(data: dict[str, Any], policy_path: Path = DEFAULT_POLICY) -> dict[str, dict[str, Any]]:
    source_policy = load_json(policy_path)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    source_errors = validate_source_policy(source_policy, graph_ids)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    schedules = generated_schedules(data)
    graph_id = source_policy["graph"]
    report = build_policy(source_policy, schedules[graph_id], policy_path)
    report_errors = validate_generated_policy(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {graph_id: report}


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-async-capability-policy.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Capability Policy",
        "",
        "Generated from `data/render-graph/async-capability-policy.json` and the generated queue schedule. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source policy: `{report['sourcePolicy']}`",
        f"- Source schedule: `{report['sourceSchedule']}`",
        f"- Default mode: `{report['policy']['defaultMode']}`",
        f"- Truth table required: `{report['policy']['truthTableRequired']}`",
        f"- Measurement required before async default: `{report['policy']['measurementRequiredBeforeAsyncDefault']}`",
        "",
        "## Backend Policy",
        "",
        "| Backend | Queue model | Async capability | Fallback | Measured default | Notes |",
        "|---|---|---|---|---|---|",
    ]
    for backend in report["backends"]:
        lines.append(
            f"| `{backend['id']}` | `{backend['queueModel']}` | `{backend['asyncCapability']}` | "
            f"`{backend['fallbackMode']}` | `{backend['measuredDefault']}` | {backend['notes']} |"
        )
    lines.extend([
        "",
        "## Async Candidates",
        "",
        "| Pass | Queue | Fallback | Acceptance gates | Covered required gates |",
        "|---|---|---|---|---|",
    ])
    for candidate in report["asyncCandidates"]:
        gates = ", ".join(f"`{gate}`" for gate in candidate["acceptanceGates"])
        covered = ", ".join(
            f"`{gate}`={'yes' if covered else 'no'}"
            for gate, covered in candidate["requiredGatesCovered"].items()
        )
        lines.append(
            f"| `{candidate['pass']}` | `{candidate['queue']}` | `{candidate['fallbackQueue']}` | {gates} | {covered} |"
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
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    policy_path = args.policy if args.policy.is_absolute() else ROOT / args.policy
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        policies = generated_policies(data, policy_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    json_paths = artifact_paths(data)
    outputs: dict[Path, str] = {}
    for graph_id, report in policies.items():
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
        "policies": len(policies),
        "asyncCandidates": sum(len(policy["asyncCandidates"]) for policy in policies.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
