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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "visual-golden-scenario-manifest.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visual-golden-scenario-manifest-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visual-golden-scenario-manifest.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "visual-golden-scenario-manifest.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "visual-golden-scenario-manifest.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["visual-baseline-goldens", "webgpu-parity", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "visualGoldenScenarioManifestSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"visualGoldenScenarioManifestSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVisualBehaviorChanged") is not False:
        errors.append("visualGoldenScenarioManifestSource.policy.runtimeVisualBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("visualGoldenScenarioManifestSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("dataDrivenGoldenScenariosRequired", "webgpuParityRequired", "broadHardwareOnly"):
        if policy.get(key) is not True:
            errors.append(f"visualGoldenScenarioManifestSource.policy.{key} must be true")
    tolerance = source.get("tolerancePolicy", {})
    if tolerance.get("webgpuCompatible") is not True:
        errors.append("visualGoldenScenarioManifestSource.tolerancePolicy.webgpuCompatible must be true")
    if tolerance.get("runtimeImplementationReady") is not False:
        errors.append("visualGoldenScenarioManifestSource.tolerancePolicy.runtimeImplementationReady must be false")

    scenario_ids = [row.get("id") for row in source.get("goldenScenarios", [])]
    if len(scenario_ids) != len(set(scenario_ids)):
        errors.append("visualGoldenScenarioManifestSource.goldenScenarios contains duplicate ids")
    for row in source.get("goldenScenarios", []):
        scenario_id = row.get("id")
        if sorted(row.get("requiredBackends", [])) != REQUIRED_BACKENDS:
            errors.append(f"visualGoldenScenarioManifestSource.goldenScenarios.{scenario_id}.requiredBackends must cover dx12, vulkan, webgpu exactly")
        if row.get("planned") is not True:
            errors.append(f"visualGoldenScenarioManifestSource.goldenScenarios.{scenario_id}.planned must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visualGoldenScenarioManifestSource.goldenScenarios.{scenario_id}.runtimeImplementationReady must be false")

    backend_ids = [row.get("backend") for row in source.get("backendCoverageRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"visualGoldenScenarioManifestSource.backendCoverageRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("visualGoldenScenarioManifestSource.backendCoverageRows contains duplicate backends")
    for row in source.get("backendCoverageRows", []):
        backend = row.get("backend")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visualGoldenScenarioManifestSource.backendCoverageRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"visualGoldenScenarioManifestSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    inventory_path = ROOT / source.get("sourceInventory", "")
    if not inventory_path.exists():
        return [f"visualGoldenScenarioManifestSource.sourceInventory missing: {repo_relative(inventory_path)}"]
    inventory = load_json(inventory_path)
    errors: list[str] = []
    if inventory.get("policy", {}).get("runtimeVisualBehaviorChanged") is not False:
        errors.append("visualGoldenScenarioManifestSource.sourceInventory runtimeVisualBehaviorChanged must be false")
    required_categories = {row.get("id") for row in inventory.get("visualCategories", []) if row.get("goldenTestRequired")}
    scenario_categories = {row.get("visualCategory") for row in source.get("goldenScenarios", [])}
    missing_categories = sorted(required_categories - scenario_categories)
    if missing_categories:
        errors.append(f"visualGoldenScenarioManifestSource.goldenScenarios missing visual categories: {', '.join(missing_categories)}")
    backend_count = len(source.get("goldenScenarios", []))
    for row in source.get("backendCoverageRows", []):
        if row.get("requiredScenarioCount") != backend_count:
            errors.append(f"visualGoldenScenarioManifestSource.backendCoverageRows.{row.get('backend')}.requiredScenarioCount must be {backend_count}")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "policy": source["policy"],
        "tolerancePolicy": source["tolerancePolicy"],
        "goldenScenarios": source["goldenScenarios"],
        "backendCoverageRows": source["backendCoverageRows"],
        "counts": {
            "goldenScenarios": len(source["goldenScenarios"]),
            "visualCategoriesCovered": len({row["visualCategory"] for row in source["goldenScenarios"]}),
            "backendCoverageRows": len(source["backendCoverageRows"]),
            "plannedScenarios": sum(1 for row in source["goldenScenarios"] if row["planned"]),
            "runtimeReadyScenarios": sum(1 for row in source["goldenScenarios"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackends": sum(1 for row in source["backendCoverageRows"] if row["runtimeImplementationReady"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "visualGoldenScenarioManifest")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"visualGoldenScenarioManifest.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyScenarios") != 0:
        errors.append("visualGoldenScenarioManifest.runtimeReadyScenarios must remain 0")
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("visualGoldenScenarioManifest.runtimeReadyBackends must remain 0")
    if counts.get("plannedScenarios") != counts.get("goldenScenarios"):
        errors.append("visualGoldenScenarioManifest scenarios must all be planned")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Visual Golden Scenario Manifest",
        "",
        "Generated from `data/render-graph/visual-golden-scenario-manifest.json`. Do not hand-edit.",
        "",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Runtime visual behavior changed: `{report['policy']['runtimeVisualBehaviorChanged']}`",
        f"- Tolerance metric: `{report['tolerancePolicy']['metric']}`",
        "",
        "## Golden Scenarios",
        "",
        "| Scenario | Category | Scene | Output | Backends | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in report["goldenScenarios"]:
        lines.append(
            f"| `{row['id']}` | `{row['visualCategory']}` | `{row['scene']}` | `{row['expectedOutput']}` | "
            f"`{', '.join(row['requiredBackends'])}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Backend Coverage", "", "| Backend | Role | Required scenarios | Runtime ready |", "|---|---|---|---|"])
    for row in report["backendCoverageRows"]:
        lines.append(f"| `{row['backend']}` | `{row['coverageRole']}` | `{row['requiredScenarioCount']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Validation Gates", "", "| Gate | Status | Evidence |", "|---|---|---|"])
    for gate in report["validationGates"]:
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
    errors = [*validate_source(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated visual golden scenario artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "goldenScenarios": report["counts"]["goldenScenarios"],
        "visualCategoriesCovered": report["counts"]["visualCategoriesCovered"],
        "backendCoverageRows": report["counts"]["backendCoverageRows"],
        "runtimeReadyScenarios": report["counts"]["runtimeReadyScenarios"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
