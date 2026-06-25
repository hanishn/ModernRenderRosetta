#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .render_graph_common import ROOT, load_json, repo_relative


DEFAULT_PARITY_INVENTORY = ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json"
DEFAULT_SUITE = ROOT / "tests" / "scenarios" / "suites" / "normal.json"
DEFAULT_JSON_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-scenario-evidence.json"
DEFAULT_MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-scenario-evidence.md"
EVIDENCE_SCHEMA_PATH = Path("schemas") / "render-graph" / "frame-graph-scenario-evidence.schema.json"
EVIDENCE_SCHEMA_REF = repo_relative(ROOT / EVIDENCE_SCHEMA_PATH)


def load_suite_scenarios(suite_path: Path) -> list[dict[str, Any]]:
    suite = load_json(suite_path)
    base = ROOT
    scenarios: list[dict[str, Any]] = []
    for scenario_ref in suite.get("scenarios", []):
        scenario_path = Path(scenario_ref)
        resolved = scenario_path if scenario_path.is_absolute() else base / scenario_path
        scenario = load_json(resolved)
        scenario["_sourcePath"] = repo_relative(resolved)
        scenarios.append(scenario)
    return scenarios


def mapping_key(mapping: dict[str, Any]) -> tuple[str, str]:
    return mapping["frameGraphPass"], mapping["renderGraphPass"]


def event_has_frame_graph_evidence(event: dict[str, Any], frame_graph_pass: str, render_graph_pass: str) -> bool:
    frame_graph = event.get("context", {}).get("frameGraph")
    return (
        isinstance(frame_graph, dict)
        and frame_graph.get("pass") == frame_graph_pass
        and frame_graph.get("renderGraphPass") == render_graph_pass
        and frame_graph.get("renderGraphMapped") is True
    )


def event_has_pipeline_evidence(event: dict[str, Any], frame_graph_pass: str, render_graph_pass: str) -> bool:
    pipeline = event.get("context", {}).get("pipeline")
    return (
        isinstance(pipeline, dict)
        and pipeline.get("frameGraphPass") == frame_graph_pass
        and pipeline.get("renderGraphPass") == render_graph_pass
        and pipeline.get("renderGraphMapped") is True
    )


def artifact_has_contract_evidence(artifact: dict[str, Any], frame_graph_pass: str, render_graph_pass: str) -> bool:
    contracts = artifact.get("jsonContains", {}).get("contracts")
    return (
        isinstance(contracts, dict)
        and contracts.get("frameGraphPass") == frame_graph_pass
        and contracts.get("renderGraphPass") == render_graph_pass
        and contracts.get("renderGraphMapped") is True
    )


def collect_evidence(scenarios: list[dict[str, Any]], frame_graph_pass: str, render_graph_pass: str) -> dict[str, list[str]]:
    evidence = {
        "frameGraphEvents": [],
        "pipelineEvents": [],
        "artifactContracts": [],
    }
    for scenario in scenarios:
        source = scenario["_sourcePath"]
        expectations = scenario.get("expectations", {})
        for event in expectations.get("events", []):
            if event_has_frame_graph_evidence(event, frame_graph_pass, render_graph_pass):
                evidence["frameGraphEvents"].append(source)
            if event_has_pipeline_evidence(event, frame_graph_pass, render_graph_pass):
                evidence["pipelineEvents"].append(source)
        for artifact in expectations.get("artifacts", []):
            if artifact_has_contract_evidence(artifact, frame_graph_pass, render_graph_pass):
                evidence["artifactContracts"].append(source)
    return {key: sorted(set(values)) for key, values in evidence.items()}


def validate_scenario_evidence(parity_inventory: dict[str, Any], scenarios: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    mappings = []
    for mapping in parity_inventory.get("mappings", []):
        frame_graph_pass, render_graph_pass = mapping_key(mapping)
        evidence = collect_evidence(scenarios, frame_graph_pass, render_graph_pass)
        missing = sorted(key for key, values in evidence.items() if not values)
        if missing:
            errors.append(
                f"{frame_graph_pass} -> {render_graph_pass} missing scenario evidence: {', '.join(missing)}"
            )
        mappings.append({
            "frameGraphPass": frame_graph_pass,
            "renderGraphPass": render_graph_pass,
            "evidence": evidence,
        })
    return {
        "graph": parity_inventory.get("graph"),
        "parityInventory": parity_inventory.get("source"),
        "scenarioCount": len(scenarios),
        "mappings": mappings,
    }, errors


def validate_schema_subset(value: Any, schema: dict[str, Any], label: str) -> list[str]:
    errors: list[str] = []
    expected_type = schema.get("type")
    if expected_type == "object" and not isinstance(value, dict):
        return [f"{label} must be an object"]
    if expected_type == "array" and not isinstance(value, list):
        return [f"{label} must be an array"]
    if expected_type == "string" and not isinstance(value, str):
        return [f"{label} must be a string"]
    if expected_type == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        return [f"{label} must be an integer"]
    enum = schema.get("enum")
    if isinstance(enum, list) and value not in enum:
        errors.append(f"{label} must be one of {enum}")
    if expected_type == "object":
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{label} missing required property {key}")
        if schema.get("additionalProperties") is False:
            for key in sorted(set(value) - set(properties)):
                errors.append(f"{label} has unexpected property {key}")
        for key, child_schema in properties.items():
            if key in value and isinstance(child_schema, dict):
                errors.extend(validate_schema_subset(value[key], child_schema, f"{label}.{key}"))
    if expected_type == "array":
        min_items = schema.get("minItems")
        if isinstance(min_items, int) and len(value) < min_items:
            errors.append(f"{label} must contain at least {min_items} item(s)")
        items_schema = schema.get("items")
        if isinstance(items_schema, dict):
            for index, item in enumerate(value):
                errors.extend(validate_schema_subset(item, items_schema, f"{label}[{index}]"))
    if expected_type == "string":
        min_length = schema.get("minLength")
        if isinstance(min_length, int) and len(value) < min_length:
            errors.append(f"{label} must contain at least {min_length} character(s)")
    if expected_type == "integer":
        minimum = schema.get("minimum")
        if isinstance(minimum, int) and value < minimum:
            errors.append(f"{label} must be at least {minimum}")
    ref = schema.get("$ref")
    if ref == "#/$defs/evidenceSources":
        errors.extend(validate_schema_subset(value, load_json(ROOT / EVIDENCE_SCHEMA_PATH)["$defs"]["evidenceSources"], label))
    return errors


def build_report(parity_path: Path, suite_path: Path) -> dict[str, Any]:
    parity_inventory = load_json(parity_path)
    scenarios = load_suite_scenarios(suite_path)
    evidence, errors = validate_scenario_evidence(parity_inventory, scenarios)
    return {
        "$schema": EVIDENCE_SCHEMA_REF,
        "status": "pass" if not errors else "fail",
        "suite": repo_relative(suite_path),
        "parityInventory": repo_relative(parity_path),
        "scenarioEvidence": evidence,
        "errors": errors,
    }


def validate_report_schema(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(ROOT / EVIDENCE_SCHEMA_PATH), "frameGraphScenarioEvidence")
    if report.get("$schema") != EVIDENCE_SCHEMA_REF:
        errors.append(f"frameGraphScenarioEvidence.$schema must be {EVIDENCE_SCHEMA_REF}: {report.get('$schema')}")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Frame Graph Scenario Evidence",
        "",
        "Generated from `docs/render-graph/bootstrap-frame-graph-parity.json` and `tests/scenarios/suites/normal.json`. Do not hand-edit.",
        "",
        f"- Status: `{report['status']}`",
        f"- Suite: `{report['suite']}`",
        f"- Parity inventory: `{report['parityInventory']}`",
        f"- Scenario count: {report['scenarioEvidence']['scenarioCount']}",
        "",
        "## Evidence",
        "",
        "| Frame graph pass | Render graph pass | Frame graph event sources | Pipeline event sources | Artifact contract sources |",
        "|---|---|---|---|---|",
    ]
    for mapping in report["scenarioEvidence"]["mappings"]:
        evidence = mapping["evidence"]
        lines.append(
            f"| `{mapping['frameGraphPass']}` | `{mapping['renderGraphPass']}` | "
            f"{len(evidence['frameGraphEvents'])} | {len(evidence['pipelineEvents'])} | {len(evidence['artifactContracts'])} |"
        )
    lines.extend(["", "## Sources", ""])
    for mapping in report["scenarioEvidence"]["mappings"]:
        evidence = mapping["evidence"]
        lines.extend([
            f"### `{mapping['frameGraphPass']}` -> `{mapping['renderGraphPass']}`",
            "",
            f"- Frame graph events: {', '.join(f'`{source}`' for source in evidence['frameGraphEvents'])}",
            f"- Pipeline events: {', '.join(f'`{source}`' for source in evidence['pipelineEvents'])}",
            f"- Artifact contracts: {', '.join(f'`{source}`' for source in evidence['artifactContracts'])}",
            "",
        ])
    if report["errors"]:
        lines.extend(["## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
        lines.append("")
    return "\n".join(lines)


def write_outputs(report: dict[str, Any], json_output: Path, markdown_output: Path, check: bool) -> list[str]:
    outputs = {
        json_output: json.dumps(report, indent=2) + "\n",
        markdown_output: render_markdown(report),
    }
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
    parser.add_argument("--parity-inventory", type=Path, default=DEFAULT_PARITY_INVENTORY)
    parser.add_argument("--suite", type=Path, default=DEFAULT_SUITE)
    parser.add_argument("--json-output", type=Path, default=DEFAULT_JSON_OUTPUT)
    parser.add_argument("--markdown-output", type=Path, default=DEFAULT_MARKDOWN_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    parity_path = args.parity_inventory if args.parity_inventory.is_absolute() else ROOT / args.parity_inventory
    suite_path = args.suite if args.suite.is_absolute() else ROOT / args.suite
    json_output = args.json_output if args.json_output.is_absolute() else ROOT / args.json_output
    markdown_output = args.markdown_output if args.markdown_output.is_absolute() else ROOT / args.markdown_output
    report = build_report(parity_path, suite_path)
    schema_errors = validate_report_schema(report)
    errors = [*report["errors"], *schema_errors]
    stale = write_outputs(report, json_output, markdown_output, args.check) if not errors else []
    if stale:
        errors.extend(f"stale generated evidence artifact: {path}" for path in stale)
    status = "pass" if not errors else "fail"
    print(json.dumps({
        **report,
        "status": status,
        "checked": args.check,
        "outputs": [repo_relative(json_output), repo_relative(markdown_output)],
        "errors": errors,
    }, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
