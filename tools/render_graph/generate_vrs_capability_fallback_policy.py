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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "vrs-capability-fallback-policy.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vrs-capability-fallback-policy-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vrs-capability-fallback-policy.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
FEATURE_ID = "feature-vrs"
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["capability-policy", "runtime-unchanged", "visual-correctness-without-vrs"]
ROADMAP_GATES = ["capability-policy", "visual-correctness-without-vrs"]
REQUIRED_CAPABILITY_ROWS = [
    "device-capability-truth-row",
    "full-rate-correctness-baseline",
    "per-pass-vrs-eligibility",
    "shading-rate-selection-policy",
    "vrs-feature-flag",
]
REQUIRED_VISUAL_ROWS = [
    "alpha-tested-content-full-rate",
    "opaque-geometry-full-rate",
    "post-processing-baseline-parity",
    "ui-and-text-full-rate",
    "velocity-and-depth-sensitive-full-rate",
]


def status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "vrsCapabilityFallbackPolicySource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"vrsCapabilityFallbackPolicySource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("vrsCapabilityFallbackPolicySource.policy.runtimeImageQualityBehaviorChanged must be false")
    if policy.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("vrsCapabilityFallbackPolicySource.policy.runtimeVrsBehaviorChanged must be false")
    if policy.get("researchOnlyFeaturesAllowed") is not False:
        errors.append("vrsCapabilityFallbackPolicySource.policy.researchOnlyFeaturesAllowed must be false")
    for key in (
        "vrsOptionalFeatureFlagRequired",
        "visualCorrectnessWithoutVrsRequired",
        "fallbackRequired",
        "backendParityRequired",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"vrsCapabilityFallbackPolicySource.policy.{key} must be true")

    capability_ids = [row.get("id") for row in source.get("capabilityRows", [])]
    if sorted(capability_ids) != REQUIRED_CAPABILITY_ROWS:
        errors.append(f"vrsCapabilityFallbackPolicySource.capabilityRows must be {REQUIRED_CAPABILITY_ROWS}: {capability_ids}")
    errors.extend(_duplicate_errors("vrsCapabilityFallbackPolicySource.capabilityRows", capability_ids))
    for row in source.get("capabilityRows", []):
        row_id = row.get("id")
        if row.get("vrsRequiredForCorrectness") is not False:
            errors.append(f"vrsCapabilityFallbackPolicySource.capabilityRows.{row_id}.vrsRequiredForCorrectness must be false")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"vrsCapabilityFallbackPolicySource.capabilityRows.{row_id}.fallbackWhenUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vrsCapabilityFallbackPolicySource.capabilityRows.{row_id}.runtimeImplementationReady must be false")

    visual_ids = [row.get("id") for row in source.get("visualCorrectnessRows", [])]
    if sorted(visual_ids) != REQUIRED_VISUAL_ROWS:
        errors.append(f"vrsCapabilityFallbackPolicySource.visualCorrectnessRows must be {REQUIRED_VISUAL_ROWS}: {visual_ids}")
    errors.extend(_duplicate_errors("vrsCapabilityFallbackPolicySource.visualCorrectnessRows", visual_ids))
    for row in source.get("visualCorrectnessRows", []):
        row_id = row.get("id")
        if row.get("requiresVrsDisabledBaseline") is not True:
            errors.append(f"vrsCapabilityFallbackPolicySource.visualCorrectnessRows.{row_id}.requiresVrsDisabledBaseline must be true")
        if row.get("vrsRequiredForCorrectness") is not False:
            errors.append(f"vrsCapabilityFallbackPolicySource.visualCorrectnessRows.{row_id}.vrsRequiredForCorrectness must be false")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vrsCapabilityFallbackPolicySource.visualCorrectnessRows.{row_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendCapabilityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"vrsCapabilityFallbackPolicySource.backendCapabilityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("vrsCapabilityFallbackPolicySource.backendCapabilityRows contains duplicate backends")
    for row in source.get("backendCapabilityRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"vrsCapabilityFallbackPolicySource.backendCapabilityRows.{backend}.fallbackWhenUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vrsCapabilityFallbackPolicySource.backendCapabilityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"vrsCapabilityFallbackPolicySource.readinessGates missing {gate_id}")
    return errors


def validate_roadmap(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    features = load_json(ROOT / "data" / "roadmap" / "features.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    roadmap = source.get("roadmap", {})
    feature_ids = {feature.get("id") for feature in features.get("features", [])}
    if roadmap.get("feature") not in feature_ids:
        errors.append(f"vrsCapabilityFallbackPolicySource.roadmap.feature references unknown feature: {roadmap.get('feature')}")
    if roadmap.get("feature") != FEATURE_ID:
        errors.append(f"vrsCapabilityFallbackPolicySource.roadmap.feature must be {FEATURE_ID}")
    if roadmap.get("acceptanceGates") != ROADMAP_GATES:
        errors.append("vrsCapabilityFallbackPolicySource.roadmap.acceptanceGates must match feature-vrs gates")
    for dependency in roadmap.get("requiredAcceptedDependencies", []):
        if status_for(task_export, dependency) != "accepted":
            errors.append(f"vrsCapabilityFallbackPolicySource.roadmap.{dependency} must be accepted")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceInventory": repo_relative(source_path),
        "roadmap": source["roadmap"],
        "policy": source["policy"],
        "capabilityRows": source["capabilityRows"],
        "visualCorrectnessRows": source["visualCorrectnessRows"],
        "backendCapabilityRows": source["backendCapabilityRows"],
        "counts": {
            "capabilityRows": len(source["capabilityRows"]),
            "visualCorrectnessRows": len(source["visualCorrectnessRows"]),
            "backendCapabilityRows": len(source["backendCapabilityRows"]),
            "fallbackCapabilityRows": sum(1 for row in source["capabilityRows"] if row["fallbackWhenUnavailable"]),
            "fallbackBackendRows": sum(1 for row in source["backendCapabilityRows"] if row["fallbackWhenUnavailable"]),
            "vrsRequiredForCorrectnessRows": sum(
                1
                for row in [*source["capabilityRows"], *source["visualCorrectnessRows"]]
                if row["vrsRequiredForCorrectness"]
            ),
            "vrsDisabledBaselineRows": sum(1 for row in source["visualCorrectnessRows"] if row["requiresVrsDisabledBaseline"]),
            "runtimeReadyCapabilityRows": sum(1 for row in source["capabilityRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyVisualCorrectnessRows": sum(1 for row in source["visualCorrectnessRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendCapabilityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "vrsCapabilityFallbackPolicy")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"vrsCapabilityFallbackPolicy.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("vrsRequiredForCorrectnessRows") != 0:
        errors.append("vrsCapabilityFallbackPolicy.vrsRequiredForCorrectnessRows must remain 0")
    if counts.get("runtimeReadyCapabilityRows") != 0:
        errors.append("vrsCapabilityFallbackPolicy.runtimeReadyCapabilityRows must remain 0")
    if counts.get("runtimeReadyVisualCorrectnessRows") != 0:
        errors.append("vrsCapabilityFallbackPolicy.runtimeReadyVisualCorrectnessRows must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("vrsCapabilityFallbackPolicy.runtimeReadyBackends must remain 0")
    if counts.get("fallbackCapabilityRows") != counts.get("capabilityRows"):
        errors.append("vrsCapabilityFallbackPolicy capability rows must all have fallbacks")
    if counts.get("fallbackBackendRows") != counts.get("backendCapabilityRows"):
        errors.append("vrsCapabilityFallbackPolicy backend rows must all have fallbacks")
    if counts.get("vrsDisabledBaselineRows") != counts.get("visualCorrectnessRows"):
        errors.append("vrsCapabilityFallbackPolicy visual rows must all require VRS-disabled baselines")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# VRS Capability Fallback Policy",
        "",
        "Generated from `data/render-graph/vrs-capability-fallback-policy.json`. Do not hand-edit.",
        "",
        f"- Roadmap feature: `{report['roadmap']['feature']}`",
        f"- Runtime image-quality behavior changed: `{report['policy']['runtimeImageQualityBehaviorChanged']}`",
        f"- Runtime VRS behavior changed: `{report['policy']['runtimeVrsBehaviorChanged']}`",
        f"- VRS optional feature flag required: `{report['policy']['vrsOptionalFeatureFlagRequired']}`",
        f"- Visual correctness without VRS required: `{report['policy']['visualCorrectnessWithoutVrsRequired']}`",
        f"- Research-only features allowed: `{report['policy']['researchOnlyFeaturesAllowed']}`",
        "",
        "## Capability Rows",
        "",
        "| Capability | Purpose | VRS required for correctness | Fallback | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["capabilityRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['purpose']}` | `{row['vrsRequiredForCorrectness']}` | "
            f"`{row['fallbackWhenUnavailable']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Visual Correctness Rows", "", "| Row | Protected content | VRS-disabled baseline | VRS required | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["visualCorrectnessRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['protectedContent']}` | `{row['requiresVrsDisabledBaseline']}` | "
            f"`{row['vrsRequiredForCorrectness']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Capability Rows", "", "| Backend | Capability source | Product policy | Fallback | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendCapabilityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['capabilitySource']}` | `{row['productPolicy']}` | "
            f"`{row['fallbackWhenUnavailable']}` | `{row['runtimeImplementationReady']}` |"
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
    errors = [*validate_source(source), *validate_roadmap(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated VRS capability fallback policy artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "capabilityRows": report["counts"]["capabilityRows"],
        "visualCorrectnessRows": report["counts"]["visualCorrectnessRows"],
        "backendCapabilityRows": report["counts"]["backendCapabilityRows"],
        "fallbackCapabilityRows": report["counts"]["fallbackCapabilityRows"],
        "fallbackBackendRows": report["counts"]["fallbackBackendRows"],
        "vrsRequiredForCorrectnessRows": report["counts"]["vrsRequiredForCorrectnessRows"],
        "vrsDisabledBaselineRows": report["counts"]["vrsDisabledBaselineRows"],
        "runtimeReadyCapabilityRows": report["counts"]["runtimeReadyCapabilityRows"],
        "runtimeReadyVisualCorrectnessRows": report["counts"]["runtimeReadyVisualCorrectnessRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
