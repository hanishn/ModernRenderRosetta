#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_capability_policy import generated_policies
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_capability_policy import generated_policies
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


DEFAULT_DEFAULTS = ROOT / "data" / "render-graph" / "async-measured-defaults.json"
SOURCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measured-defaults-source.schema.json"
OUTPUT_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measured-defaults.schema.json"
SOURCE_SCHEMA_REF = "../../" + repo_relative(ROOT / SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(ROOT / OUTPUT_SCHEMA_PATH)


def validate_source_defaults(defaults: dict[str, Any], graph_ids: set[str]) -> list[str]:
    errors = validate_schema_subset(defaults, load_json(ROOT / SOURCE_SCHEMA_PATH), "asyncMeasuredDefaultsSource")
    if defaults.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"asyncMeasuredDefaultsSource.$schema must be {SOURCE_SCHEMA_REF}: {defaults.get('$schema')}")
    if defaults.get("graph") not in graph_ids:
        errors.append(f"asyncMeasuredDefaultsSource.graph references unknown graph: {defaults.get('graph')}")
    evidence = defaults.get("evidenceRequired", {})
    for key in ("deviceTruthTable", "gpuTiming", "cpuTiming"):
        if evidence.get(key) is not True:
            errors.append(f"asyncMeasuredDefaultsSource.evidenceRequired.{key} must be true")
    decision = defaults.get("defaultDecision", {})
    if decision.get("asyncEnabledByDefault") is not False:
        errors.append("asyncMeasuredDefaultsSource.defaultDecision.asyncEnabledByDefault must be false")
    for override in defaults.get("candidateOverrides", []):
        if override.get("asyncEnabledByDefault") is not False:
            errors.append(
                f"asyncMeasuredDefaultsSource.candidateOverrides.{override.get('pass')}.asyncEnabledByDefault must be false"
            )
    return errors


def build_defaults(defaults: dict[str, Any], capability_policy: dict[str, Any], source_defaults_path: Path) -> dict[str, Any]:
    overrides = {override["pass"]: override for override in defaults["candidateOverrides"]}
    backend_defaults = [
        {
            "backend": backend["id"],
            "asyncCapability": backend["asyncCapability"],
            "measuredDefault": backend["measuredDefault"],
            "mode": defaults["defaultDecision"]["mode"],
            "asyncEnabledByDefault": defaults["defaultDecision"]["asyncEnabledByDefault"],
            "reason": defaults["defaultDecision"]["reason"],
        }
        for backend in capability_policy["backends"]
    ]
    candidate_defaults = []
    for candidate in capability_policy["asyncCandidates"]:
        override = overrides.get(candidate["pass"], defaults["defaultDecision"])
        candidate_defaults.append({
            "pass": candidate["pass"],
            "queue": candidate["queue"],
            "fallbackQueue": candidate["fallbackQueue"],
            "mode": override["mode"],
            "asyncEnabledByDefault": override["asyncEnabledByDefault"],
            "reason": override["reason"],
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "graph": defaults["graph"],
        "sourceDefaults": repo_relative(source_defaults_path),
        "sourceCapabilityPolicy": "docs/render-graph/bootstrap-async-capability-policy.json",
        "evidenceRequired": defaults["evidenceRequired"],
        "defaultDecision": defaults["defaultDecision"],
        "backendDefaults": backend_defaults,
        "candidateDefaults": candidate_defaults,
    }


def validate_generated_defaults(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / OUTPUT_SCHEMA_PATH), "asyncMeasuredDefaults")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"asyncMeasuredDefaults.$schema must be {OUTPUT_SCHEMA_REF}: {report.get('$schema')}")
    for backend in report.get("backendDefaults", []):
        if backend.get("asyncEnabledByDefault") is not False:
            errors.append(f"asyncMeasuredDefaults.backendDefaults.{backend.get('backend')} must default to fallback")
    for candidate in report.get("candidateDefaults", []):
        if candidate.get("asyncEnabledByDefault") is not False:
            errors.append(f"asyncMeasuredDefaults.candidateDefaults.{candidate.get('pass')} must default to fallback")
    return errors


def generated_defaults(data: dict[str, Any], defaults_path: Path = DEFAULT_DEFAULTS) -> dict[str, dict[str, Any]]:
    source_defaults = load_json(defaults_path)
    graph_ids = {graph["id"] for graph in data["graphs"]}
    source_errors = validate_source_defaults(source_defaults, graph_ids)
    if source_errors:
        raise ValueError("\n".join(source_errors))
    capability_policy = generated_policies(data)[source_defaults["graph"]]
    report = build_defaults(source_defaults, capability_policy, defaults_path)
    report_errors = validate_generated_defaults(report)
    if report_errors:
        raise ValueError("\n".join(report_errors))
    return {source_defaults["graph"]: report}


def artifact_paths(data: dict[str, Any]) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for artifact in data["manifest"].get("generatedArtifacts", []):
        if artifact["path"].endswith("bootstrap-async-measured-defaults.json"):
            paths["bootstrap-render-graph"] = (DEFAULT_MANIFEST.parent / artifact["path"]).resolve()
    return paths


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Measured Defaults",
        "",
        "Generated from `data/render-graph/async-measured-defaults.json` and the generated async capability policy. Do not hand-edit.",
        "",
        f"- Graph: `{report['graph']}`",
        f"- Source defaults: `{report['sourceDefaults']}`",
        f"- Source capability policy: `{report['sourceCapabilityPolicy']}`",
        f"- Default mode: `{report['defaultDecision']['mode']}`",
        f"- Async enabled by default: `{report['defaultDecision']['asyncEnabledByDefault']}`",
        f"- Regression window: `{report['evidenceRequired']['regressionWindow']}`",
        "",
        "## Evidence Required",
        "",
        "| Evidence | Required |",
        "|---|---|",
        f"| Device truth table | `{report['evidenceRequired']['deviceTruthTable']}` |",
        f"| GPU timing | `{report['evidenceRequired']['gpuTiming']}` |",
        f"| CPU timing | `{report['evidenceRequired']['cpuTiming']}` |",
        "",
        "## Backend Defaults",
        "",
        "| Backend | Async capability | Measured default | Mode | Async default |",
        "|---|---|---|---|---|",
    ]
    for backend in report["backendDefaults"]:
        lines.append(
            f"| `{backend['backend']}` | `{backend['asyncCapability']}` | `{backend['measuredDefault']}` | "
            f"`{backend['mode']}` | `{backend['asyncEnabledByDefault']}` |"
        )
    lines.extend([
        "",
        "## Candidate Defaults",
        "",
        "| Pass | Queue | Fallback | Mode | Async default | Reason |",
        "|---|---|---|---|---|---|",
    ])
    for candidate in report["candidateDefaults"]:
        lines.append(
            f"| `{candidate['pass']}` | `{candidate['queue']}` | `{candidate['fallbackQueue']}` | "
            f"`{candidate['mode']}` | `{candidate['asyncEnabledByDefault']}` | {candidate['reason']} |"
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
    parser.add_argument("--defaults", type=Path, default=DEFAULT_DEFAULTS)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    defaults_path = args.defaults if args.defaults.is_absolute() else ROOT / args.defaults
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        defaults = generated_defaults(data, defaults_path)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    json_paths = artifact_paths(data)
    outputs: dict[Path, str] = {}
    for graph_id, report in defaults.items():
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
        "defaults": len(defaults),
        "candidateDefaults": sum(len(report["candidateDefaults"]) for report in defaults.values()),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
