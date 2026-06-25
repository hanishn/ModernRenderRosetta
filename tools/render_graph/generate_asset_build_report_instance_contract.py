#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import re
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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "asset-build-report-instance-contract.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "asset-build-report-instance-contract-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "asset-build-report-instance-contract.schema.json"
ASSET_REPORT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "asset-build-report.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "asset-build-report-instance-contract.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "asset-build-report-instance-contract.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
ASSET_REPORT_SCHEMA_REF = repo_relative(ASSET_REPORT_SCHEMA_PATH)
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "asset-build-report-instance-contract-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "asset-build-report-instance-contract-presentation-policy.schema.json"
REQUIRED_GATES = ["asset-report-schema", "asset-build-reproducible", "runtime-unchanged"]
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "assetBuildReportInstanceContractPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("assetBuildReportInstanceContractPresentationPolicy.$schema must match presentation policy schema")
    fields = data.get("cliSummary", {}).get("fields", [])
    keys = [field.get("key") for field in fields if isinstance(field, dict)]
    if len(keys) != len(set(keys)):
        errors.append("assetBuildReportInstanceContractPresentationPolicy.cliSummary.fields keys must be unique")
    return errors


def validate_asset_report_instance(
    report: dict[str, Any],
    required_fields: set[str],
    build_row: dict[str, Any],
    tool_inputs: set[str],
) -> list[str]:
    errors = validate_schema_subset(report, load_json(ASSET_REPORT_SCHEMA_PATH), "assetBuildReport")
    for field in sorted(required_fields):
        if field not in report:
            errors.append(f"missing required field {field}")
    for field in ("sourceHash", "artifactHash"):
        if field in report and not SHA256_RE.match(str(report[field])):
            errors.append(f"{field} must be lowercase sha256")
    if report.get("toolInput") not in tool_inputs:
        errors.append("toolInput references unknown tool input")
    elif report.get("toolInput") != build_row.get("toolInput"):
        errors.append("toolInput must match build row toolInput")
    if report.get("derivedPath") != build_row.get("outputPath"):
        errors.append("derivedPath must match build outputPath")
    warnings = report.get("warnings")
    if not isinstance(warnings, list) or any(not isinstance(item, str) for item in warnings):
        errors.append("warnings must be an array of strings")
    return errors


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "assetBuildReportInstanceContractSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"assetBuildReportInstanceContractSource.$schema must be {SOURCE_SCHEMA_REF}")
    if source.get("assetBuildReportSchema") != ASSET_REPORT_SCHEMA_REF:
        errors.append(f"assetBuildReportInstanceContractSource.assetBuildReportSchema must be {ASSET_REPORT_SCHEMA_REF}")

    policy = source.get("policy", {})
    if policy.get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportInstanceContractSource.policy.runtimeAssetLoadingBehaviorChanged must be false")
    if policy.get("generatedRuntimeHeaderChangeAllowed") is not False:
        errors.append("assetBuildReportInstanceContractSource.policy.generatedRuntimeHeaderChangeAllowed must be false")
    for key in (
        "allDerivedCategoriesRequireSampleReport",
        "allBuildRowsRequireSampleReport",
        "artifactHashMustBeSha256",
        "sourceHashMustBeSha256",
    ):
        if policy.get(key) is not True:
            errors.append(f"assetBuildReportInstanceContractSource.policy.{key} must be true")

    sample_categories = [row.get("derivedCategory") for row in source.get("sampleReports", [])]
    if len(sample_categories) != len(set(sample_categories)):
        errors.append("assetBuildReportInstanceContractSource.sampleReports contains duplicate derived categories")
    sample_builds = [row.get("buildRow") for row in source.get("sampleReports", [])]
    if len(sample_builds) != len(set(sample_builds)):
        errors.append("assetBuildReportInstanceContractSource.sampleReports contains duplicate build rows")
    for row in source.get("sampleReports", []):
        category = row.get("derivedCategory")
        if row.get("runtimeImplementationReady") is not False:
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category}.runtimeImplementationReady must be false")

    case_ids = [row.get("id") for row in source.get("invalidCases", [])]
    if len(case_ids) != len(set(case_ids)):
        errors.append("assetBuildReportInstanceContractSource.invalidCases contains duplicate ids")
    sample_set = set(sample_categories)
    for row in source.get("invalidCases", []):
        case_id = row.get("id")
        if row.get("sampleReport") not in sample_set:
            errors.append(f"assetBuildReportInstanceContractSource.invalidCases.{case_id}.sampleReport references unknown sample report")
        if row.get("operation") == "set-field" and "value" not in row:
            errors.append(f"assetBuildReportInstanceContractSource.invalidCases.{case_id}.value is required for set-field")

    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for gate_id in REQUIRED_GATES:
        if gate_id not in gate_ids:
            errors.append(f"assetBuildReportInstanceContractSource.validationGates missing {gate_id}")
    return errors


def validate_dependencies(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    foundation_path = ROOT / source.get("schemaFoundation", "")
    manifest_path = ROOT / source.get("reproducibleBuildManifest", "")
    for label, path in (("schemaFoundation", foundation_path), ("reproducibleBuildManifest", manifest_path)):
        if not path.exists():
            errors.append(f"assetBuildReportInstanceContractSource.{label} missing: {repo_relative(path)}")
    if errors:
        return errors

    foundation = load_json(foundation_path)
    manifest = load_json(manifest_path)
    if foundation.get("policy", {}).get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportInstanceContractSource.schemaFoundation runtimeAssetLoadingBehaviorChanged must be false")
    if manifest.get("policy", {}).get("runtimeAssetLoadingBehaviorChanged") is not False:
        errors.append("assetBuildReportInstanceContractSource.reproducibleBuildManifest runtimeAssetLoadingBehaviorChanged must be false")

    required_fields = {row.get("id") for row in foundation.get("reportFields", []) if row.get("required") is True}
    report_rows = {row.get("derivedCategory"): row for row in foundation.get("reportRows", [])}
    build_rows = {row.get("id"): row for row in manifest.get("buildRows", [])}
    tool_inputs = {row.get("id") for row in manifest.get("toolInputs", [])}
    sample_reports = source.get("sampleReports", [])
    sample_categories = {row.get("derivedCategory") for row in sample_reports}
    sample_builds = {row.get("buildRow") for row in sample_reports}
    if sample_categories != set(report_rows):
        errors.append(f"assetBuildReportInstanceContractSource.sampleReports must cover derived categories exactly: {sorted(report_rows)}")
    if sample_builds != set(build_rows):
        errors.append(f"assetBuildReportInstanceContractSource.sampleReports must cover build rows exactly: {sorted(build_rows)}")

    for row in sample_reports:
        category = row.get("derivedCategory")
        build_id = row.get("buildRow")
        report_row = report_rows.get(category)
        build_row = build_rows.get(build_id)
        if not report_row:
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category} references unknown report row")
            continue
        if not build_row:
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category} references unknown build row")
            continue
        if report_row.get("buildRow") != build_id:
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category}.buildRow must match schema foundation")
        if report_row.get("reportPath") != row.get("reportPath"):
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category}.reportPath must match schema foundation")
        if build_row.get("derivedCategory") != category:
            errors.append(f"assetBuildReportInstanceContractSource.sampleReports.{category}.buildRow derived category mismatch")
        errors.extend(
            f"assetBuildReportInstanceContractSource.sampleReports.{category}.{error}"
            for error in validate_asset_report_instance(row.get("report", {}), required_fields, build_row, tool_inputs)
        )

    errors.extend(validate_invalid_cases(source, required_fields, build_rows, tool_inputs))
    return errors


def validate_invalid_cases(
    source: dict[str, Any],
    required_fields: set[str],
    build_rows: dict[str, dict[str, Any]],
    tool_inputs: set[str],
) -> list[str]:
    errors: list[str] = []
    samples = {row.get("derivedCategory"): row for row in source.get("sampleReports", [])}
    for case in source.get("invalidCases", []):
        case_id = case.get("id")
        sample = samples.get(case.get("sampleReport"))
        if not sample:
            continue
        mutated = copy.deepcopy(sample.get("report", {}))
        field = case.get("field")
        if case.get("operation") == "remove-field":
            mutated.pop(field, None)
        elif case.get("operation") == "set-field":
            mutated[field] = case.get("value")
        build_row = build_rows.get(sample.get("buildRow"), {})
        case_errors = validate_asset_report_instance(mutated, required_fields, build_row, tool_inputs)
        expected = case.get("expectedError")
        if expected not in case_errors:
            errors.append(
                f"assetBuildReportInstanceContractSource.invalidCases.{case_id} expected '{expected}' in errors: {case_errors}"
            )
    return errors


def build_report(source: dict[str, Any], source_path: Path) -> dict[str, Any]:
    foundation = load_json(ROOT / source["schemaFoundation"])
    required_fields = {row["id"] for row in foundation["reportFields"] if row["required"]}
    invalid_results = [
        {"id": row["id"], "expectedError": row["expectedError"], "status": "pass"}
        for row in source["invalidCases"]
    ]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceManifest": repo_relative(source_path),
        "schemaFoundation": source["schemaFoundation"],
        "reproducibleBuildManifest": source["reproducibleBuildManifest"],
        "assetBuildReportSchema": source["assetBuildReportSchema"],
        "policy": source["policy"],
        "sampleReports": source["sampleReports"],
        "invalidCases": invalid_results,
        "counts": {
            "sampleReports": len(source["sampleReports"]),
            "invalidCases": len(source["invalidCases"]),
            "requiredFieldsCovered": len(required_fields),
            "derivedCategoriesCovered": len({row["derivedCategory"] for row in source["sampleReports"]}),
            "buildRowsCovered": len({row["buildRow"] for row in source["sampleReports"]}),
            "runtimeReadySampleReports": sum(1 for row in source["sampleReports"] if row["runtimeImplementationReady"]),
            "passingInvalidCases": len(invalid_results),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "assetBuildReportInstanceContract")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"assetBuildReportInstanceContract.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    if counts.get("runtimeReadySampleReports") != 0:
        errors.append("assetBuildReportInstanceContract.runtimeReadySampleReports must remain 0")
    if counts.get("derivedCategoriesCovered") != counts.get("sampleReports"):
        errors.append("assetBuildReportInstanceContract sample reports must each cover one derived category")
    if counts.get("buildRowsCovered") != counts.get("sampleReports"):
        errors.append("assetBuildReportInstanceContract sample reports must each cover one build row")
    if counts.get("passingInvalidCases") != counts.get("invalidCases"):
        errors.append("assetBuildReportInstanceContract every invalid case must pass by failing validation as expected")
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
        f"- {labels['schemaFoundation']}: `{report['schemaFoundation']}`",
        f"- {labels['reproducibleBuildManifest']}: `{report['reproducibleBuildManifest']}`",
        f"- {labels['assetBuildReportSchema']}: `{report['assetBuildReportSchema']}`",
        f"- {labels['runtimeAssetLoadingBehaviorChanged']}: `{report['policy']['runtimeAssetLoadingBehaviorChanged']}`",
        "",
        f"## {sections['sampleReports']}",
        "",
        *table_header(tables["sampleReports"]),
    ]
    for row in report["sampleReports"]:
        instance = row["report"]
        lines.append(
            f"| `{row['derivedCategory']}` | `{row['buildRow']}` | `{row['reportPath']}` | "
            f"`{instance['toolInput']}` | `{instance['derivedPath']}` | `{row['runtimeImplementationReady']}` |"
        )
    lines.extend(["", f"## {sections['invalidCases']}", "", *table_header(tables["invalidCases"])])
    for row in report["invalidCases"]:
        lines.append(f"| `{row['id']}` | {row['expectedError']} | `{row['status']}` |")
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
    if source == "counts.sampleReports":
        return report["counts"]["sampleReports"]
    if source == "counts.invalidCases":
        return report["counts"]["invalidCases"]
    if source == "counts.requiredFieldsCovered":
        return report["counts"]["requiredFieldsCovered"]
    if source == "counts.derivedCategoriesCovered":
        return report["counts"]["derivedCategoriesCovered"]
    if source == "counts.buildRowsCovered":
        return report["counts"]["buildRowsCovered"]
    if source == "counts.runtimeReadySampleReports":
        return report["counts"]["runtimeReadySampleReports"]
    raise ValueError(f"unsupported asset build report instance contract summary source: {source}")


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
        errors.extend(f"stale generated asset build report instance artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
