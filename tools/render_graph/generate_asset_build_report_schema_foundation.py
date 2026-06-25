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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "asset-build-report-schema-foundation-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "asset-build-report-schema-foundation.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "asset-build-report-schema-foundation.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "asset-build-report-schema-foundation.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "asset-build-report-schema-foundation-presentation-policy.schema.json"
REQUIRED_BACKENDS = {"vulkan", "dx12", "webgpu"}
REQUIRED_GATES = ["asset-report-schema", "asset-build-reproducible", "runtime-unchanged"]


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "assetBuildReportSchemaFoundationPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("assetBuildReportSchemaFoundationPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("assetBuildReportSchemaFoundationPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "assetBuildReportSchemaFoundationSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"assetBuildReportSchemaFoundationSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportSchemaFoundationSource.policy.runtimeAssetLoadingBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("assetBuildReportSchemaFoundationSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in ("assetReportSchemaRequired", "derivedCategoryReportCoverageRequired", "buildRowReportCoverageRequired", "backendReportParityRequired"):
        if policy.get(key) is not True:
            errors.append(f"assetBuildReportSchemaFoundationSource.policy.{key} must be true")

    field_ids = [row.get("id") for row in source.get("reportFields", [])]
    if len(field_ids) != len(set(field_ids)):
        errors.append("assetBuildReportSchemaFoundationSource.reportFields contains duplicate ids")
    required_field_ids = {row.get("id") for row in source.get("reportFields", []) if row.get("required") is True}
    for row in source.get("reportFields", []):
        field_id = row.get("id")
        if row.get("required") is not True:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportFields.{field_id}.required must be true")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportFields.{field_id}.runtimeImplementationReady must be false")

    row_derived = [row.get("derivedCategory") for row in source.get("reportRows", [])]
    if len(row_derived) != len(set(row_derived)):
        errors.append("assetBuildReportSchemaFoundationSource.reportRows contains duplicate derived categories")
    row_builds = [row.get("buildRow") for row in source.get("reportRows", [])]
    if len(row_builds) != len(set(row_builds)):
        errors.append("assetBuildReportSchemaFoundationSource.reportRows contains duplicate build rows")
    for row in source.get("reportRows", []):
        category = row.get("derivedCategory")
        required_fields = set(row.get("requiredFields", []))
        unknown_fields = sorted(required_fields - set(field_ids))
        if unknown_fields:
            errors.append(
                f"assetBuildReportSchemaFoundationSource.reportRows.{category} references unknown required fields: {', '.join(unknown_fields)}"
            )
        if required_fields != required_field_ids:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportRows.{category}.requiredFields must cover required report fields exactly")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportRows.{category}.runtimeImplementationReady must be false")

    backends = {row.get("backend") for row in source.get("backendReportRows", [])}
    if backends != REQUIRED_BACKENDS:
        errors.append("assetBuildReportSchemaFoundationSource.backendReportRows must cover dx12, vulkan, webgpu exactly")
    expected_rows = len(source.get("reportRows", []))
    for row in source.get("backendReportRows", []):
        backend = row.get("backend")
        if row.get("requiredReportRows") != expected_rows:
            errors.append(f"assetBuildReportSchemaFoundationSource.backendReportRows.{backend}.requiredReportRows must equal report row count")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"assetBuildReportSchemaFoundationSource.backendReportRows.{backend}.runtimeImplementationReady must be false")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"assetBuildReportSchemaFoundationSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    inventory_path = ROOT / source.get("sourceInventory", "")
    manifest_path = ROOT / source.get("reproducibleBuildManifest", "")
    if not inventory_path.exists():
        errors.append(f"assetBuildReportSchemaFoundationSource.sourceInventory missing: {repo_relative(inventory_path)}")
    if not manifest_path.exists():
        errors.append(f"assetBuildReportSchemaFoundationSource.reproducibleBuildManifest missing: {repo_relative(manifest_path)}")
    if errors:
        return errors

    inventory = load_json(inventory_path)
    manifest = load_json(manifest_path)
    if inventory.get("policy", {}).get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportSchemaFoundationSource.sourceInventory runtimeAssetLoadingBehaviorChanged must be false")
    if manifest.get("policy", {}).get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportSchemaFoundationSource.reproducibleBuildManifest runtimeAssetLoadingBehaviorChanged must be false")

    derived_categories = {row.get("id") for row in inventory.get("derivedAssetCategories", [])}
    build_rows = {row.get("id"): row for row in manifest.get("buildRows", [])}
    hash_reports = {row.get("derivedCategory"): row.get("reportPath") for row in manifest.get("artifactHashRows", [])}
    report_derived = {row.get("derivedCategory") for row in source.get("reportRows", [])}
    report_builds = {row.get("buildRow") for row in source.get("reportRows", [])}
    if report_derived != derived_categories:
        errors.append(f"assetBuildReportSchemaFoundationSource.reportRows must cover derived categories exactly: {sorted(derived_categories)}")
    if report_builds != set(build_rows):
        errors.append(f"assetBuildReportSchemaFoundationSource.reportRows must cover reproducible build rows exactly: {sorted(build_rows)}")
    for row in source.get("reportRows", []):
        category = row.get("derivedCategory")
        build_id = row.get("buildRow")
        build = build_rows.get(build_id)
        if not build:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportRows.{category}.buildRow references unknown reproducible build row")
            continue
        if build.get("derivedCategory") != category:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportRows.{category}.buildRow derived category mismatch")
        expected_report_path = hash_reports.get(category)
        if row.get("reportPath") != expected_report_path:
            errors.append(f"assetBuildReportSchemaFoundationSource.reportRows.{category}.reportPath must match artifact hash report path")
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "sourceInventory": source["sourceInventory"],
        "reproducibleBuildManifest": source["reproducibleBuildManifest"],
        "policy": source["policy"],
        "reportFields": source["reportFields"],
        "reportRows": source["reportRows"],
        "backendReportRows": source["backendReportRows"],
        "counts": {
            "reportFields": len(source["reportFields"]),
            "reportRows": len(source["reportRows"]),
            "backendReportRows": len(source["backendReportRows"]),
            "derivedCategoriesCovered": len({row["derivedCategory"] for row in source["reportRows"]}),
            "buildRowsCovered": len({row["buildRow"] for row in source["reportRows"]}),
            "runtimeReadyReportFields": sum(1 for row in source["reportFields"] if row["runtimeImplementationReady"]),
            "runtimeReadyReportRows": sum(1 for row in source["reportRows"] if row["runtimeImplementationReady"]),
            "runtimeReadyBackendReportRows": sum(1 for row in source["backendReportRows"] if row["runtimeImplementationReady"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "assetBuildReportSchemaFoundation")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"assetBuildReportSchemaFoundation.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadyReportFields") != 0:
        errors.append("assetBuildReportSchemaFoundation.runtimeReadyReportFields must remain 0")
    if counts.get("runtimeReadyReportRows") != 0:
        errors.append("assetBuildReportSchemaFoundation.runtimeReadyReportRows must remain 0")
    if counts.get("runtimeReadyBackendReportRows") != 0:
        errors.append("assetBuildReportSchemaFoundation.runtimeReadyBackendReportRows must remain 0")
    if counts.get("derivedCategoriesCovered") != counts.get("reportRows"):
        errors.append("assetBuildReportSchemaFoundation report rows must each cover one derived category")
    if counts.get("buildRowsCovered") != counts.get("reportRows"):
        errors.append("assetBuildReportSchemaFoundation report rows must each cover one build row")
    return errors


def table_header(columns: list[str]) -> list[str]:
    return [
        "| " + " | ".join(columns) + " |",
        "|" + "|".join("---" for _ in columns) + "|",
    ]


def render_markdown(report: dict[str, Any], policy: dict[str, Any] | None = None) -> str:
    markdown = (policy or load_presentation_policy())["markdown"]
    sections = markdown["sections"]
    labels = markdown["labels"]
    tables = markdown["tables"]
    lines = [
        f"# {markdown['title']}",
        "",
        markdown["intro"],
        "",
        f"- {labels['sourceInventory']}: `{report['sourceInventory']}`",
        f"- {labels['reproducibleBuildManifest']}: `{report['reproducibleBuildManifest']}`",
        f"- {labels['runtimeAssetLoadingBehaviorChanged']}: `{report['policy']['runtimeAssetLoadingBehaviorChanged']}`",
        "",
        f"## {sections['reportFields']}",
        "",
        *table_header(tables["reportFields"]),
    ]
    for row in report["reportFields"]:
        lines.append(f"| `{row['id']}` | `{row['fieldType']}` | `{row['required']}` | `{row['runtimeImplementationReady']}` |")
    lines.extend(["", f"## {sections['reportRows']}", "", *table_header(tables["reportRows"])])
    for row in report["reportRows"]:
        lines.append(
            f"| `{row['derivedCategory']}` | `{row['buildRow']}` | `{row['reportPath']}` | "
            f"`{', '.join(row['requiredFields'])}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", f"## {sections['backendReportRows']}", "", *table_header(tables["backendReportRows"])])
    for row in report["backendReportRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['reportConsumer']}` | `{row['requiredReportRows']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", f"## {sections['validationGates']}", "", *table_header(tables["validationGates"])])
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


def summary_source_value(report: dict[str, Any], source: str, check: bool) -> Any:
    if source == "status.pass":
        return "pass"
    if source == "args.check":
        return check
    if source == "artifact.report":
        return repo_relative(OUTPUT)
    if source == "artifact.markdown":
        return repo_relative(MARKDOWN_OUTPUT)
    if source == "counts.reportFields":
        return report["counts"]["reportFields"]
    if source == "counts.reportRows":
        return report["counts"]["reportRows"]
    if source == "counts.backendReportRows":
        return report["counts"]["backendReportRows"]
    if source == "counts.derivedCategoriesCovered":
        return report["counts"]["derivedCategoriesCovered"]
    if source == "counts.buildRowsCovered":
        return report["counts"]["buildRowsCovered"]
    if source == "counts.runtimeReadyReportRows":
        return report["counts"]["runtimeReadyReportRows"]
    raise ValueError(f"unsupported asset build report schema foundation summary source: {source}")


def summary_payload(report: dict[str, Any], check: bool, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {
        field["key"]: summary_source_value(report, field["source"], check)
        for field in fields
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    presentation_policy = load_presentation_policy()
    presentation_errors = validate_presentation_policy(presentation_policy)
    if presentation_errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": presentation_errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    source_path = args.source if args.source.is_absolute() else ROOT / args.source
    source = load_json(source_path)
    errors = [*validate_source(source), *validate_dependencies(source)]
    report = build_report(source, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated asset build report schema artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
