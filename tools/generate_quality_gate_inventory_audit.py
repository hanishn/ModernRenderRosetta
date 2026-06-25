#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import quality_gate
import quality_gate_contract_steps

AUDIT_PATH = Path("build") / "qa" / "quality-gate-inventory-family-audit.json"
AUDIT_SCHEMA_PATH = Path("schemas") / "qa" / "quality-gate-inventory-family-audit.schema.json"

INVENTORIES = [
    {
        "id": "core",
        "dataPath": quality_gate.CORE_COMMAND_INVENTORY_PATH,
        "schemaPath": Path("schemas") / "qa" / "quality-gate-core-command-inventory.schema.json",
        "collectionKey": "commands",
        "loader": quality_gate.load_core_command_inventory,
    },
    {
        "id": "renderGraph",
        "dataPath": quality_gate.RENDER_GRAPH_COMMAND_INVENTORY_PATH,
        "schemaPath": Path("schemas") / "qa" / "quality-gate-render-graph-command-inventory.schema.json",
        "collectionKey": "commands",
        "loader": quality_gate.load_render_graph_command_inventory,
    },
    {
        "id": "screenshotSmoke",
        "dataPath": quality_gate.SCREENSHOT_SMOKE_COMMAND_INVENTORY_PATH,
        "schemaPath": Path("schemas") / "qa" / "quality-gate-screenshot-smoke-command-inventory.schema.json",
        "collectionKey": "commands",
        "loader": quality_gate.load_screenshot_smoke_command_inventory,
    },
    {
        "id": "contractGate",
        "dataPath": quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH,
        "schemaPath": quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH,
        "collectionKey": "requirements",
        "loader": quality_gate_contract_steps.load_contract_gate_step_requirements,
    },
]

POLICY_SOURCES = [
    {
        "id": "qualityGateReportPolicy",
        "dataPath": quality_gate.REPORT_POLICY_PATH,
        "schemaPath": Path("schemas") / "qa" / "quality-gate-report-policy.schema.json",
        "loader": quality_gate.load_report_policy,
    },
]


def serialized_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2) + "\n"


def stage_counts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stages = sorted({row.get("stage", "default") for row in rows})
    result: list[dict[str, Any]] = []
    for stage in stages:
        stage_rows = [row for row in rows if row.get("stage", "default") == stage]
        required_rows = [row for row in stage_rows if row.get("requiredInQualityGate") is True]
        result.append(
            {
                "stage": str(stage),
                "rowCount": len(stage_rows),
                "requiredRowCount": len(required_rows),
                "projectedStepCount": len(required_rows),
            }
        )
    return result


def build_inventory_record(spec: dict[str, Any], root: Path) -> dict[str, Any]:
    rows = spec["loader"](root)
    required_rows = [row for row in rows if row.get("requiredInQualityGate") is True]
    return {
        "id": spec["id"],
        "dataPath": str(spec["dataPath"]).replace("\\", "/"),
        "schemaPath": str(spec["schemaPath"]).replace("\\", "/"),
        "collectionKey": spec["collectionKey"],
        "rowCount": len(rows),
        "requiredRowCount": len(required_rows),
        "projectedStepCount": len(required_rows),
        "stageCounts": stage_counts(rows),
    }


def build_policy_source_record(spec: dict[str, Any], root: Path) -> dict[str, Any]:
    policy = spec["loader"](root)
    markdown = policy.get("markdown", {})
    return {
        "id": spec["id"],
        "dataPath": str(spec["dataPath"]).replace("\\", "/"),
        "schemaPath": str(spec["schemaPath"]).replace("\\", "/"),
        "policyKeys": sorted(key for key in policy if key != "$schema"),
        "artifactPathCount": len(policy.get("artifactPaths", {})),
        "cliSummaryFieldCount": len(policy.get("cliSummary", {}).get("fields", [])),
        "markdownLabelCount": len(markdown.get("labels", {})),
        "markdownSectionCount": len(markdown.get("sections", {})),
        "contractEvidenceSectionCount": len(markdown.get("contractEvidenceSections", {})),
    }


def build_audit(root: Path, preset: str) -> dict[str, Any]:
    inventories = [build_inventory_record(spec, root) for spec in INVENTORIES]
    policy_sources = [build_policy_source_record(spec, root) for spec in POLICY_SOURCES]
    steps = quality_gate.quality_steps(root, preset)
    command_steps = [step for step in steps if step.get("kind") == "command"]
    check_steps = [step for step in steps if step.get("kind") == "check"]
    projected_step_count = sum(inventory["projectedStepCount"] for inventory in inventories)
    return {
        "$schema": str(AUDIT_SCHEMA_PATH).replace("\\", "/"),
        "generatedBy": "tools/generate_quality_gate_inventory_audit.py",
        "inventories": inventories,
        "policySources": policy_sources,
        "totals": {
            "inventoryCount": len(inventories),
            "policySourceCount": len(policy_sources),
            "rowCount": sum(inventory["rowCount"] for inventory in inventories),
            "requiredRowCount": sum(inventory["requiredRowCount"] for inventory in inventories),
            "projectedStepCount": projected_step_count,
        },
        "qualityGateProjection": {
            "preset": preset,
            "totalSteps": len(steps),
            "commandSteps": len(command_steps),
            "checkSteps": len(check_steps),
            "inventoryProjectedCommandSteps": projected_step_count,
            "nonInventoryCheckSteps": [str(step.get("name", "unknown")) for step in check_steps],
        },
    }


def validate_audit(audit: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    inventories = audit.get("inventories")
    policy_sources = audit.get("policySources")
    totals = audit.get("totals")
    projection = audit.get("qualityGateProjection")
    if not isinstance(inventories, list):
        return ["inventories must be a list"]
    if not isinstance(policy_sources, list):
        return ["policySources must be a list"]
    if not isinstance(totals, dict):
        return ["totals must be an object"]
    if not isinstance(projection, dict):
        return ["qualityGateProjection must be an object"]
    projected = sum(inventory.get("projectedStepCount", 0) for inventory in inventories if isinstance(inventory, dict))
    if totals.get("projectedStepCount") != projected:
        errors.append(f"totals.projectedStepCount must equal inventory projected sum: {totals.get('projectedStepCount')} != {projected}")
    if totals.get("policySourceCount") != len(policy_sources):
        errors.append(f"totals.policySourceCount must equal policy source count: {totals.get('policySourceCount')} != {len(policy_sources)}")
    if projection.get("commandSteps") != projected:
        errors.append(f"qualityGateProjection.commandSteps must equal inventoryProjectedCommandSteps: {projection.get('commandSteps')} != {projected}")
    if projection.get("inventoryProjectedCommandSteps") != projected:
        errors.append(
            "qualityGateProjection.inventoryProjectedCommandSteps must equal inventory projected sum: "
            f"{projection.get('inventoryProjectedCommandSteps')} != {projected}"
        )
    if projection.get("totalSteps") != projection.get("commandSteps", 0) + projection.get("checkSteps", 0):
        errors.append("qualityGateProjection.totalSteps must equal commandSteps + checkSteps")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", default="vs2022-debug")
    parser.add_argument("--out", type=Path, default=AUDIT_PATH)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    out_path = args.out if args.out.is_absolute() else ROOT / args.out
    audit = build_audit(ROOT, args.preset)
    errors = validate_audit(audit)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    content = serialized_json(audit)
    if args.check:
        if not out_path.is_file():
            print(json.dumps({"status": "fail", "reason": f"{out_path} is missing"}, indent=2))
            return 1
        existing = out_path.read_text(encoding="utf-8")
        if existing != content:
            print(json.dumps({"status": "fail", "reason": f"{out_path} is stale"}, indent=2))
            return 1
        print(json.dumps({"status": "pass", "checked": str(out_path), "inventories": len(audit["inventories"])}, indent=2))
        return 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")
    print(json.dumps({"status": "pass", "wrote": str(out_path), "inventories": len(audit["inventories"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
