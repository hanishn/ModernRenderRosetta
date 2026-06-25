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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "visual-backend-parity-matrix.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visual-backend-parity-matrix-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "visual-backend-parity-matrix.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "visual-backend-parity-matrix.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "visual-backend-parity-matrix.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_GATES = ["visual-baseline-goldens", "webgpu-parity", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "visualBackendParityMatrixSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"visualBackendParityMatrixSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeVisualBehaviorChanged") is not False:
        errors.append("visualBackendParityMatrixSource.policy.runtimeVisualBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("visualBackendParityMatrixSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("webgpuParityRequired", "broadHardwareOnly", "commercialShippingFeaturesOnly", "backendParityEvidenceRequired"):
        if policy.get(key) is not True:
            errors.append(f"visualBackendParityMatrixSource.policy.{key} must be true")

    backend_ids = [row.get("backend") for row in source.get("backendRows", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"visualBackendParityMatrixSource.backendRows must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("visualBackendParityMatrixSource.backendRows contains duplicate backends")
    for row in source.get("backendRows", []):
        backend = row.get("backend")
        if sorted(row.get("requiredBackends", [])) != []:
            errors.append(f"visualBackendParityMatrixSource.backendRows.{backend}.requiredBackends is not allowed; use categoryParityRows")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visualBackendParityMatrixSource.backendRows.{backend}.runtimeImplementationReady must be false")

    category_ids = [row.get("visualCategory") for row in source.get("categoryParityRows", [])]
    if len(category_ids) != len(set(category_ids)):
        errors.append("visualBackendParityMatrixSource.categoryParityRows contains duplicate visual categories")
    for row in source.get("categoryParityRows", []):
        category = row.get("visualCategory")
        if sorted(row.get("requiredBackends", [])) != REQUIRED_BACKENDS:
            errors.append(f"visualBackendParityMatrixSource.categoryParityRows.{category}.requiredBackends must cover dx12, vulkan, webgpu exactly")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"visualBackendParityMatrixSource.categoryParityRows.{category}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"visualBackendParityMatrixSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    inventory_path = ROOT / source.get("sourceInventory", "")
    manifest_path = ROOT / source.get("goldenScenarioManifest", "")
    errors: list[str] = []
    if not inventory_path.exists():
        errors.append(f"visualBackendParityMatrixSource.sourceInventory missing: {repo_relative(inventory_path)}")
    if not manifest_path.exists():
        errors.append(f"visualBackendParityMatrixSource.goldenScenarioManifest missing: {repo_relative(manifest_path)}")
    if errors:
        return errors

    inventory = load_json(inventory_path)
    manifest = load_json(manifest_path)
    if inventory.get("policy", {}).get("runtimeVisualBehaviorChanged") is not False:
        errors.append("visualBackendParityMatrixSource.sourceInventory runtimeVisualBehaviorChanged must be false")
    if manifest.get("policy", {}).get("runtimeVisualBehaviorChanged") is not False:
        errors.append("visualBackendParityMatrixSource.goldenScenarioManifest runtimeVisualBehaviorChanged must be false")

    required_categories = sorted(row.get("id") for row in inventory.get("visualCategories", []) if row.get("webgpuParityRequired"))
    category_rows = sorted(row.get("visualCategory") for row in source.get("categoryParityRows", []))
    if category_rows != required_categories:
        errors.append(f"visualBackendParityMatrixSource.categoryParityRows must cover visual categories exactly: {required_categories}")

    required_scenarios = sorted(row.get("id") for row in manifest.get("goldenScenarios", []) if row.get("planned"))
    for row in source.get("backendRows", []):
        backend = row.get("backend")
        if sorted(row.get("requiredCategories", [])) != required_categories:
            errors.append(f"visualBackendParityMatrixSource.backendRows.{backend}.requiredCategories must cover visual categories exactly")
        if sorted(row.get("requiredGoldenScenarios", [])) != required_scenarios:
            errors.append(f"visualBackendParityMatrixSource.backendRows.{backend}.requiredGoldenScenarios must cover planned golden scenarios exactly")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceMatrix": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "goldenScenarioManifest": source["goldenScenarioManifest"],
        "policy": source["policy"],
        "backendRows": source["backendRows"],
        "categoryParityRows": source["categoryParityRows"],
        "counts": {
            "backendRows": len(source["backendRows"]),
            "categoryParityRows": len(source["categoryParityRows"]),
            "goldenScenariosCovered": len({scenario for row in source["backendRows"] for scenario in row["requiredGoldenScenarios"]}),
            "runtimeReadyBackends": sum(1 for row in source["backendRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyCategories": sum(1 for row in source["categoryParityRows"] if row["runtimeImplementationReady"]),
            "webgpuCategoryCoverageRows": sum(1 for row in source["categoryParityRows"] if "webgpu" in row["requiredBackends"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "visualBackendParityMatrix")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"visualBackendParityMatrix.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyBackends") != 0:
        errors.append("visualBackendParityMatrix.runtimeReadyBackends must remain 0")
    if counts.get("runtimeReadyCategories") != 0:
        errors.append("visualBackendParityMatrix.runtimeReadyCategories must remain 0")
    if counts.get("webgpuCategoryCoverageRows") != counts.get("categoryParityRows"):
        errors.append("visualBackendParityMatrix category parity rows must all include WebGPU coverage")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Visual Backend Parity Matrix",
        "",
        "Generated from `data/render-graph/visual-backend-parity-matrix.json`. Do not hand-edit.",
        "",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Golden scenario manifest: `{report['goldenScenarioManifest']}`",
        f"- Runtime visual behavior changed: `{report['policy']['runtimeVisualBehaviorChanged']}`",
        f"- Backend parity evidence required: `{report['policy']['backendParityEvidenceRequired']}`",
        "",
        "## Backend Rows",
        "",
        "| Backend | Role | Categories | Golden scenarios | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['parityRole']}` | `{', '.join(row['requiredCategories'])}` | "
            f"`{', '.join(row['requiredGoldenScenarios'])}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Category Parity Rows", "", "| Category | Required backends | Runtime ready |", "|---|---|---|"])
    for row in report["categoryParityRows"]:
        lines.append(f"| `{row['visualCategory']}` | `{', '.join(row['requiredBackends'])}` | `{row['runtimeImplementationReady']}` |")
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
        errors.extend(f"stale generated visual backend parity artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backendRows": report["counts"]["backendRows"],
        "categoryParityRows": report["counts"]["categoryParityRows"],
        "goldenScenariosCovered": report["counts"]["goldenScenariosCovered"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
        "runtimeReadyCategories": report["counts"]["runtimeReadyCategories"],
        "webgpuCategoryCoverageRows": report["counts"]["webgpuCategoryCoverageRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
