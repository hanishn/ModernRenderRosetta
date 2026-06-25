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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "reproducible-asset-build-manifest.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "reproducible-asset-build-manifest-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "reproducible-asset-build-manifest.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "reproducible-asset-build-manifest.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "reproducible-asset-build-manifest.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_GATES = ["asset-build-reproducible", "asset-report-schema", "runtime-unchanged"]


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "reproducibleAssetBuildManifestSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"reproducibleAssetBuildManifestSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("reproducibleAssetBuildManifestSource.policy.runtimeAssetLoadingBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("reproducibleAssetBuildManifestSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("deterministicToolInputsRequired", "sourceToDerivedCoverageRequired", "artifactHashRowsRequired", "assetReportSchemaRequired"):
        if policy.get(key) is not True:
            errors.append(f"reproducibleAssetBuildManifestSource.policy.{key} must be true")

    tool_ids = [row.get("id") for row in source.get("toolInputs", [])]
    if len(tool_ids) != len(set(tool_ids)):
        errors.append("reproducibleAssetBuildManifestSource.toolInputs contains duplicate ids")
    tool_set = set(tool_ids)
    for row in source.get("toolInputs", []):
        tool_id = row.get("id")
        if row.get("deterministic") is not True:
            errors.append(f"reproducibleAssetBuildManifestSource.toolInputs.{tool_id}.deterministic must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"reproducibleAssetBuildManifestSource.toolInputs.{tool_id}.runtimeImplementationReady must be false")

    build_ids = [row.get("id") for row in source.get("buildRows", [])]
    if len(build_ids) != len(set(build_ids)):
        errors.append("reproducibleAssetBuildManifestSource.buildRows contains duplicate ids")
    for row in source.get("buildRows", []):
        build_id = row.get("id")
        if row.get("toolInput") not in tool_set:
            errors.append(f"reproducibleAssetBuildManifestSource.buildRows.{build_id}.toolInput references unknown tool input")
        if row.get("reproducible") is not True:
            errors.append(f"reproducibleAssetBuildManifestSource.buildRows.{build_id}.reproducible must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"reproducibleAssetBuildManifestSource.buildRows.{build_id}.runtimeImplementationReady must be false")

    hash_categories = [row.get("derivedCategory") for row in source.get("artifactHashRows", [])]
    if len(hash_categories) != len(set(hash_categories)):
        errors.append("reproducibleAssetBuildManifestSource.artifactHashRows contains duplicate derived categories")
    for row in source.get("artifactHashRows", []):
        category = row.get("derivedCategory")
        if row.get("hashAlgorithm") != "sha256":
            errors.append(f"reproducibleAssetBuildManifestSource.artifactHashRows.{category}.hashAlgorithm must be sha256")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"reproducibleAssetBuildManifestSource.artifactHashRows.{category}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"reproducibleAssetBuildManifestSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    inventory_path = ROOT / source.get("sourceInventory", "")
    if not inventory_path.exists():
        return [f"reproducibleAssetBuildManifestSource.sourceInventory missing: {repo_relative(inventory_path)}"]
    inventory = load_json(inventory_path)
    errors: list[str] = []
    if inventory.get("policy", {}).get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("reproducibleAssetBuildManifestSource.sourceInventory runtimeAssetLoadingBehaviorChanged must be false")
    source_categories = {row.get("id") for row in inventory.get("sourceAssetCategories", [])}
    derived_categories = {row.get("id") for row in inventory.get("derivedAssetCategories", [])}
    build_derived = {row.get("derivedCategory") for row in source.get("buildRows", [])}
    hash_derived = {row.get("derivedCategory") for row in source.get("artifactHashRows", [])}
    if build_derived != derived_categories:
        errors.append(f"reproducibleAssetBuildManifestSource.buildRows must cover derived categories exactly: {sorted(derived_categories)}")
    if hash_derived != derived_categories:
        errors.append(f"reproducibleAssetBuildManifestSource.artifactHashRows must cover derived categories exactly: {sorted(derived_categories)}")
    for row in source.get("buildRows", []):
        build_id = row.get("id")
        if row.get("sourceCategory") not in source_categories:
            errors.append(f"reproducibleAssetBuildManifestSource.buildRows.{build_id}.sourceCategory references unknown source category")
        if row.get("derivedCategory") not in derived_categories:
            errors.append(f"reproducibleAssetBuildManifestSource.buildRows.{build_id}.derivedCategory references unknown derived category")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "policy": source["policy"],
        "toolInputs": source["toolInputs"],
        "buildRows": source["buildRows"],
        "artifactHashRows": source["artifactHashRows"],
        "counts": {
            "toolInputs": len(source["toolInputs"]),
            "buildRows": len(source["buildRows"]),
            "artifactHashRows": len(source["artifactHashRows"]),
            "derivedCategoriesCovered": len({row["derivedCategory"] for row in source["buildRows"]}),
            "hashCoveredDerivedCategories": len({row["derivedCategory"] for row in source["artifactHashRows"]}),
            "runtimeReadyToolInputs": sum(1 for row in source["toolInputs"] if row["runtimeImplementationReady"]),
            "runtimeReadyBuildRows": sum(1 for row in source["buildRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyHashRows": sum(1 for row in source["artifactHashRows"] if row["runtimeImplementationReady"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "reproducibleAssetBuildManifest")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"reproducibleAssetBuildManifest.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyToolInputs") != 0:
        errors.append("reproducibleAssetBuildManifest.runtimeReadyToolInputs must remain 0")
    if counts.get("runtimeReadyBuildRows") != 0:
        errors.append("reproducibleAssetBuildManifest.runtimeReadyBuildRows must remain 0")
    if counts.get("runtimeReadyHashRows") != 0:
        errors.append("reproducibleAssetBuildManifest.runtimeReadyHashRows must remain 0")
    if counts.get("derivedCategoriesCovered") != counts.get("buildRows"):
        errors.append("reproducibleAssetBuildManifest build rows must each cover one derived category")
    if counts.get("hashCoveredDerivedCategories") != counts.get("artifactHashRows"):
        errors.append("reproducibleAssetBuildManifest hash rows must each cover one derived category")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Reproducible Asset Build Manifest",
        "",
        "Generated from `data/render-graph/reproducible-asset-build-manifest.json`. Do not hand-edit.",
        "",
        f"- Source inventory: `{report['sourceInventory']}`",
        f"- Runtime asset loading behavior changed: `{report['policy']['runtimeAssetLoadingBehaviorChanged']}`",
        f"- Deterministic tool inputs required: `{report['policy']['deterministicToolInputsRequired']}`",
        "",
        "## Tool Inputs",
        "",
        "| Tool input | Tool | Version policy | Deterministic | Runtime ready |",
        "|---|---|---|---|---|",
    ]
    for row in report["toolInputs"]:
        lines.append(f"| `{row['id']}` | `{row['tool']}` | `{row['versionPolicy']}` | `{row['deterministic']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", "## Build Rows", "", "| Build | Source | Derived | Tool input | Output | Runtime ready |", "|---|---|---|---|---|---|"])
    for row in report["buildRows"]:
        lines.append(
            f"| `{row['id']}` | `{row['sourceCategory']}` | `{row['derivedCategory']}` | `{row['toolInput']}` | "
            f"`{row['outputPath']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", "## Artifact Hash Rows", "", "| Derived | Algorithm | Hash input | Report | Runtime ready |", "|---|---|---|---|---|"])
    for row in report["artifactHashRows"]:
        lines.append(
            f"| `{row['derivedCategory']}` | `{row['hashAlgorithm']}` | `{row['hashInput']}` | `{row['reportPath']}` | "
            f"`{row['runtimeImplementationReady']}` |"
        )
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
        errors.extend(f"stale generated reproducible asset build artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "toolInputs": report["counts"]["toolInputs"],
        "buildRows": report["counts"]["buildRows"],
        "artifactHashRows": report["counts"]["artifactHashRows"],
        "derivedCategoriesCovered": report["counts"]["derivedCategoriesCovered"],
        "hashCoveredDerivedCategories": report["counts"]["hashCoveredDerivedCategories"],
        "runtimeReadyBuildRows": report["counts"]["runtimeReadyBuildRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
