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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vrs-disabled-visual-correctness-fixtures-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.schema.json"
POLICY_REPORT = ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.json"
OUTPUT = ROOT / "docs" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["runtime-unchanged", "visual-correctness-without-vrs"]


def _duplicate_errors(label: str, values: list[str]) -> list[str]:
    return [f"{label} contains duplicate ids"] if len(values) != len(set(values)) else []


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "vrsDisabledVisualCorrectnessFixturesSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.$schema must be {SOURCE_SCHEMA_REF}")
    if source.get("sourcePolicy") != "../../docs/render-graph/vrs-capability-fallback-policy.json":
        errors.append("vrsDisabledVisualCorrectnessFixturesSource.sourcePolicy must point to VRS capability fallback policy")
    policy = source.get("policy", {})
    if policy.get("runtimeImageQualityBehaviorChanged") is not False:
        errors.append("vrsDisabledVisualCorrectnessFixturesSource.policy.runtimeImageQualityBehaviorChanged must be false")
    if policy.get("runtimeVrsBehaviorChanged") is not False:
        errors.append("vrsDisabledVisualCorrectnessFixturesSource.policy.runtimeVrsBehaviorChanged must be false")
    if policy.get("fixturesAreRuntimeAuthoritative") is not False:
        errors.append("vrsDisabledVisualCorrectnessFixturesSource.policy.fixturesAreRuntimeAuthoritative must be false")
    for key in (
        "deterministicFixturesRequired",
        "vrsDisabledBaselineRequired",
        "fullRateShadingRequired",
        "backendParityRequired",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.policy.{key} must be true")

    fixture_ids = [row.get("id") for row in source.get("fixtureRows", [])]
    errors.extend(_duplicate_errors("vrsDisabledVisualCorrectnessFixturesSource.fixtureRows", fixture_ids))
    visual_refs = [row.get("visualCorrectnessRow") for row in source.get("fixtureRows", [])]
    errors.extend(_duplicate_errors("vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.visualCorrectnessRow", visual_refs))
    for row in source.get("fixtureRows", []):
        row_id = row.get("id")
        if row.get("vrsDisabled") is not True:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.{row_id}.vrsDisabled must be true")
        if row.get("fullRateShading") is not True:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.{row_id}.fullRateShading must be true")
        if row.get("deterministic") is not True:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.{row_id}.deterministic must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.{row_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("vrsDisabledVisualCorrectnessFixturesSource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if not row.get("fallbackWhenUnavailable"):
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.backendParityRows.{backend}.fallbackWhenUnavailable must be non-empty")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"vrsDisabledVisualCorrectnessFixturesSource.readinessGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any], policy_report: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    policy_visual_rows = sorted(row.get("id") for row in policy_report.get("visualCorrectnessRows", []))
    fixture_visual_rows = sorted(row.get("visualCorrectnessRow") for row in source.get("fixtureRows", []))
    if fixture_visual_rows != policy_visual_rows:
        errors.append(
            "vrsDisabledVisualCorrectnessFixturesSource.fixtureRows must cover VRS policy visual correctness rows exactly: "
            f"{fixture_visual_rows} != {policy_visual_rows}"
        )
    if policy_report.get("policy", {}).get("visualCorrectnessWithoutVrsRequired") is not True:
        errors.append("vrsCapabilityFallbackPolicy.visualCorrectnessWithoutVrsRequired must be true")
    if policy_report.get("counts", {}).get("vrsRequiredForCorrectnessRows") != 0:
        errors.append("vrsCapabilityFallbackPolicy.vrsRequiredForCorrectnessRows must remain 0")
    if policy_report.get("counts", {}).get("runtimeReadyVisualCorrectnessRows") != 0:
        errors.append("vrsCapabilityFallbackPolicy.runtimeReadyVisualCorrectnessRows must remain 0")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourcePolicy": repo_relative(POLICY_REPORT),
        "policy": source["policy"],
        "fixtureRows": source["fixtureRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "fixtureRows": len(source["fixtureRows"]),
            "visualCorrectnessRowsCovered": len({row["visualCorrectnessRow"] for row in source["fixtureRows"]}),
            "backendParityRows": len(source["backendParityRows"]),
            "deterministicFixtureRows": sum(1 for row in source["fixtureRows"] if row["deterministic"]),
            "vrsDisabledFixtureRows": sum(1 for row in source["fixtureRows"] if row["vrsDisabled"]),
            "fullRateFixtureRows": sum(1 for row in source["fixtureRows"] if row["fullRateShading"]),
            "fallbackBackendRows": sum(1 for row in source["backendParityRows"] if row["fallbackWhenUnavailable"]),
            "runtimeReadyFixtureRows": sum(1 for row in source["fixtureRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "vrsDisabledVisualCorrectnessFixtures")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"vrsDisabledVisualCorrectnessFixtures.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyFixtureRows") != 0:
        errors.append("vrsDisabledVisualCorrectnessFixtures.runtimeReadyFixtureRows must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("vrsDisabledVisualCorrectnessFixtures.runtimeReadyBackends must remain 0")
    if counts.get("deterministicFixtureRows") != counts.get("fixtureRows"):
        errors.append("vrsDisabledVisualCorrectnessFixtures fixture rows must all be deterministic")
    if counts.get("vrsDisabledFixtureRows") != counts.get("fixtureRows"):
        errors.append("vrsDisabledVisualCorrectnessFixtures fixture rows must all disable VRS")
    if counts.get("fullRateFixtureRows") != counts.get("fixtureRows"):
        errors.append("vrsDisabledVisualCorrectnessFixtures fixture rows must all use full-rate shading")
    if counts.get("fallbackBackendRows") != counts.get("backendParityRows"):
        errors.append("vrsDisabledVisualCorrectnessFixtures backend rows must all have fallback obligations")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# VRS Disabled Visual Correctness Fixtures",
        "",
        "Generated from `data/render-graph/vrs-disabled-visual-correctness-fixtures.json`. Do not hand-edit.",
        "",
        f"- Source policy: `{report['sourcePolicy']}`",
        f"- Runtime image-quality behavior changed: `{report['policy']['runtimeImageQualityBehaviorChanged']}`",
        f"- Runtime VRS behavior changed: `{report['policy']['runtimeVrsBehaviorChanged']}`",
        f"- Fixtures are runtime authoritative: `{report['policy']['fixturesAreRuntimeAuthoritative']}`",
        f"- VRS-disabled baseline required: `{report['policy']['vrsDisabledBaselineRequired']}`",
        "",
        "## Fixture Rows",
        "",
        "| Fixture | Policy row | Scenario | VRS disabled | Full rate | Deterministic | Runtime ready |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["fixtureRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['visualCorrectnessRow']}` | `{row['scenario']}` | "
            f"`{row['vrsDisabled']}` | `{row['fullRateShading']}` | `{row['deterministic']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Fallback | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredFixtureOutput']}` | "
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
    policy_report = load_json(POLICY_REPORT)
    errors = [*validate_source(source), *validate_dependencies(source, policy_report)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated VRS disabled visual correctness fixture artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "fixtureRows": report["counts"]["fixtureRows"],
        "visualCorrectnessRowsCovered": report["counts"]["visualCorrectnessRowsCovered"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "deterministicFixtureRows": report["counts"]["deterministicFixtureRows"],
        "vrsDisabledFixtureRows": report["counts"]["vrsDisabledFixtureRows"],
        "fullRateFixtureRows": report["counts"]["fullRateFixtureRows"],
        "fallbackBackendRows": report["counts"]["fallbackBackendRows"],
        "runtimeReadyFixtureRows": report["counts"]["runtimeReadyFixtureRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
