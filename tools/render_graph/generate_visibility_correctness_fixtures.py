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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "visibility-correctness-fixtures.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visibility-correctness-fixtures-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visibility-correctness-fixtures.schema.json"
INVENTORY_REPORT = ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json"
OUTPUT = ROOT / "docs" / "render-graph" / "visibility-correctness-fixtures.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "visibility-correctness-fixtures.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["visibility-correctness", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "visibilityCorrectnessFixturesSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"visibilityCorrectnessFixturesSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVisibilityBehaviorChanged") is not False:
        errors.append("visibilityCorrectnessFixturesSource.policy.runtimeVisibilityBehaviorChanged must be false")
    if policy.get("fixturesAreRuntimeAuthoritative") is not False:
        errors.append("visibilityCorrectnessFixturesSource.policy.fixturesAreRuntimeAuthoritative must be false")
    for key in ("deterministicFixturesRequired", "backendParityRequired", "webgpuProductBaselineRequired", "commercialShippingFeaturesOnly"):
        if policy.get(key) is not True:
            errors.append(f"visibilityCorrectnessFixturesSource.policy.{key} must be true")

    fixture_ids = [row.get("id") for row in source.get("fixtureRows", [])]
    if len(fixture_ids) != len(set(fixture_ids)):
        errors.append("visibilityCorrectnessFixturesSource.fixtureRows contains duplicate ids")
    for row in source.get("fixtureRows", []):
        fixture_id = row.get("id")
        if row.get("deterministic") is not True:
            errors.append(f"visibilityCorrectnessFixturesSource.fixtureRows.{fixture_id}.deterministic must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visibilityCorrectnessFixturesSource.fixtureRows.{fixture_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendParityRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"visibilityCorrectnessFixturesSource.backendParityRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("visibilityCorrectnessFixturesSource.backendParityRows contains duplicate backends")
    for row in source.get("backendParityRows", []):
        backend = row.get("backend")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visibilityCorrectnessFixturesSource.backendParityRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("readinessGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"visibilityCorrectnessFixturesSource.readinessGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any], inventory: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if source.get("sourceInventory") != "../../" + repo_relative(INVENTORY_REPORT):
        errors.append(f"visibilityCorrectnessFixturesSource.sourceInventory must be ../../{repo_relative(INVENTORY_REPORT)}")
    inventory_categories = sorted(row.get("id") for row in inventory.get("visibilityCategories", []))
    fixture_categories = sorted({row.get("visibilityCategory") for row in source.get("fixtureRows", [])})
    if fixture_categories != inventory_categories:
        errors.append(f"visibilityCorrectnessFixturesSource.fixtureRows must cover visibility categories exactly: {fixture_categories}")
    for row in source.get("fixtureRows", []):
        category = row.get("visibilityCategory")
        if category not in inventory_categories:
            errors.append(f"visibilityCorrectnessFixturesSource.fixtureRows.{row.get('id')} references unknown visibility category: {category}")
    if inventory.get("policy", {}).get("runtimeVisibilityBehaviorChanged") is not False:
        errors.append("visibilityGpuWorkSubmissionInventory.policy.runtimeVisibilityBehaviorChanged must be false")
    if inventory.get("counts", {}).get("runtimeReadyVisibilityCategories") != 0:
        errors.append("visibilityGpuWorkSubmissionInventory.runtimeReadyVisibilityCategories must remain 0")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    categories = {row["visibilityCategory"] for row in source["fixtureRows"]}
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceInventory": repo_relative(INVENTORY_REPORT),
        "policy": source["policy"],
        "fixtureRows": source["fixtureRows"],
        "backendParityRows": source["backendParityRows"],
        "counts": {
            "fixtureRows": len(source["fixtureRows"]),
            "visibilityCategoriesCovered": len(categories),
            "backendParityRows": len(source["backendParityRows"]),
            "deterministicFixtureRows": sum(1 for row in source["fixtureRows"] if row["deterministic"]),
            "expectedVisibleTotal": sum(row["expectedVisibleCount"] for row in source["fixtureRows"]),
            "expectedCulledTotal": sum(row["expectedCulledCount"] for row in source["fixtureRows"]),
            "runtimeReadyFixtureRows": sum(1 for row in source["fixtureRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendParityRows"] if row["runtimeImplementationReady"]),
        },
        "readinessGates": source["readinessGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "visibilityCorrectnessFixtures")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"visibilityCorrectnessFixtures.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyFixtureRows") != 0:
        errors.append("visibilityCorrectnessFixtures.runtimeReadyFixtureRows must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("visibilityCorrectnessFixtures.runtimeReadyBackends must remain 0")
    if counts.get("deterministicFixtureRows") != counts.get("fixtureRows"):
        errors.append("visibilityCorrectnessFixtures fixture rows must all be deterministic")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Visibility Correctness Fixtures",
        "",
        "Generated from `data/render-graph/visibility-correctness-fixtures.json`. Do not hand-edit.",
        "",
        f"- Runtime visibility behavior changed: `{report['policy']['runtimeVisibilityBehaviorChanged']}`",
        f"- Fixtures are runtime authoritative: `{report['policy']['fixturesAreRuntimeAuthoritative']}`",
        f"- Fixture rows: `{report['counts']['fixtureRows']}`",
        "",
        "## Fixture Rows",
        "",
        "| Fixture | Category | Scenario | Visible | Culled | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["fixtureRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['visibilityCategory']}` | `{row['scenario']}` | "
            f"`{row['expectedVisibleCount']}` | `{row['expectedCulledCount']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Parity Rows", "", "| Backend | Role | Output | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendParityRows"]:
        lines.append(f"| `{row['backend']}` | `{row['parityRole']}` | `{row['requiredFixtureOutput']}` | `{row['runtimeImplementationReady']}` |")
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
        errors.extend(f"stale generated visibility correctness fixture artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "fixtureRows": report["counts"]["fixtureRows"],
        "visibilityCategoriesCovered": report["counts"]["visibilityCategoriesCovered"],
        "backendParityRows": report["counts"]["backendParityRows"],
        "deterministicFixtureRows": report["counts"]["deterministicFixtureRows"],
        "runtimeReadyFixtureRows": report["counts"]["runtimeReadyFixtureRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
