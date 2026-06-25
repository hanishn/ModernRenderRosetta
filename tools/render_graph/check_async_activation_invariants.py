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


SCHEMA_PATH = ROOT / "schemas" / "qa" / "async-activation-invariant-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
ACTIVATION_PREFLIGHT = ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.json"
BACKEND_ACTIVATION_MATRIX = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.json"
BACKEND_ACTIVATION_MATRIX_DOC = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.md"
SCENARIO = ROOT / "tests" / "scenarios" / "headless_textured_cubes.json"
OUTPUT = ROOT / "build" / "qa" / "async-activation-invariant-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "async-activation-invariant-report.md"
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def render_graph_contracts_from_scenario(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    contracts: list[dict[str, Any]] = []
    for event in scenario.get("expectations", {}).get("events", []):
        contract = event.get("context", {}).get("renderGraphContract")
        if isinstance(contract, dict):
            contracts.append(contract)
    return contracts


def has_scenario_matrix_evidence(contracts: list[dict[str, Any]], row: dict[str, Any]) -> bool:
    for contract in contracts:
        backends = contract.get("asyncBackendActivationMatrixBackendIds")
        passes = contract.get("asyncBackendActivationMatrixPassIds")
        if not isinstance(backends, list) or not isinstance(passes, list):
            continue
        for index, backend in enumerate(backends):
            if backend != row["backend"] or index >= len(passes) or passes[index] != row["pass"]:
                continue
            return (
                indexed(contract.get("asyncBackendActivationMatrixEffectiveAsyncEnabled"), index) is False
                and indexed(contract.get("asyncBackendActivationMatrixEffectiveModes"), index) == "fallback"
            )
    return False


def indexed(values: Any, index: int) -> Any:
    return values[index] if isinstance(values, list) and index < len(values) else None


def build_report() -> dict[str, Any]:
    preflight = load_json(ACTIVATION_PREFLIGHT)
    matrix = load_json(BACKEND_ACTIVATION_MATRIX)
    scenario = load_json(SCENARIO)
    matrix_doc = BACKEND_ACTIVATION_MATRIX_DOC.read_text(encoding="utf-8")
    contracts = render_graph_contracts_from_scenario(scenario)
    errors: list[str] = []

    preflight_denied = (
        preflight.get("globalDecision", {}).get("asyncSchedulerActivationAllowed") is False
        and preflight.get("globalDecision", {}).get("decision") == "denied"
        and all(row.get("asyncSchedulerActivationAllowed") is False for row in preflight.get("backendRows", []))
    )
    if not preflight_denied:
        errors.append("activation preflight must deny global and per-backend activation")

    matrix_rows = matrix.get("backendRows", [])
    matrix_denied = (
        matrix.get("globalActivationAllowed") is False
        and sorted(row.get("backend") for row in matrix_rows) == REQUIRED_BACKENDS
        and all(row.get("activationAllowed") is False for row in matrix_rows)
        and all(row.get("activationDecision") == "denied" for row in matrix_rows)
        and all(row.get("effectiveSchedulerMode") == "fallback" for row in matrix_rows)
        and all(row.get("effectiveAsyncEnabled") is False for row in matrix_rows)
    )
    if not matrix_denied:
        errors.append("backend activation matrix must deny all backend effective async activation")

    report_rows: list[dict[str, Any]] = []
    for row in matrix_rows:
        scenario_evidence = has_scenario_matrix_evidence(contracts, row)
        doc_evidence = f"`{row['backend']}`" in matrix_doc and f"`{row['adapter']}`" in matrix_doc
        report_rows.append({
            "backend": row["backend"],
            "pass": row["pass"],
            "activationDecision": row["activationDecision"],
            "activationAllowed": row["activationAllowed"],
            "effectiveSchedulerMode": row["effectiveSchedulerMode"],
            "effectiveAsyncEnabled": row["effectiveAsyncEnabled"],
            "scenarioEvidencePresent": scenario_evidence,
            "docEvidencePresent": doc_evidence,
        })
        if not scenario_evidence:
            errors.append(f"{row['backend']}.{row['pass']} scenario evidence must prove fallback/no effective async")
        if not doc_evidence:
            errors.append(f"{row['backend']}.{row['pass']} matrix doc evidence must mention backend and adapter")

    checks = {
        "activationPreflightDenied": preflight_denied,
        "backendMatrixDenied": matrix_denied,
        "scenarioEvidencePresent": all(row["scenarioEvidencePresent"] for row in report_rows),
        "matrixDocMentionsRows": all(row["docEvidencePresent"] for row in report_rows),
    }
    return {
        "$schema": SCHEMA_REF,
        "status": "pass" if not errors else "fail",
        "invariant": {
            "activationAllowed": False,
            "activationDecision": "denied",
            "effectiveSchedulerMode": "fallback",
            "effectiveAsyncEnabled": False,
        },
        "sources": {
            "activationPreflight": repo_relative(ACTIVATION_PREFLIGHT),
            "backendActivationMatrix": repo_relative(BACKEND_ACTIVATION_MATRIX),
            "scenario": repo_relative(SCENARIO),
            "matrixDoc": repo_relative(BACKEND_ACTIVATION_MATRIX_DOC),
        },
        "checks": checks,
        "backendRows": report_rows,
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "asyncActivationInvariantReport")
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncActivationInvariantReport.$schema must be {SCHEMA_REF}: {report.get('$schema')}")
    if report.get("status") != "pass":
        errors.append(f"asyncActivationInvariantReport.status must be pass: {report.get('status')}")
    for name, value in report.get("checks", {}).items():
        if value is not True:
            errors.append(f"asyncActivationInvariantReport.checks.{name} must be true")
    for row in report.get("backendRows", []):
        backend = row.get("backend")
        if row.get("activationAllowed") is not False:
            errors.append(f"asyncActivationInvariantReport.{backend}.activationAllowed must be false")
        if row.get("effectiveAsyncEnabled") is not False:
            errors.append(f"asyncActivationInvariantReport.{backend}.effectiveAsyncEnabled must be false")
        if row.get("scenarioEvidencePresent") is not True:
            errors.append(f"asyncActivationInvariantReport.{backend}.scenarioEvidencePresent must be true")
        if row.get("docEvidencePresent") is not True:
            errors.append(f"asyncActivationInvariantReport.{backend}.docEvidencePresent must be true")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Async Activation Invariant Report",
        "",
        "Generated by `tools/render_graph/check_async_activation_invariants.py`. Do not hand-edit.",
        "",
        f"- Status: `{report['status']}`",
        f"- Activation decision: `{report['invariant']['activationDecision']}`",
        f"- Effective scheduler mode: `{report['invariant']['effectiveSchedulerMode']}`",
        f"- Effective async enabled: `{report['invariant']['effectiveAsyncEnabled']}`",
        "",
        "## Backend Rows",
        "",
        "| Backend | Pass | Decision | Mode | Effective async | Scenario evidence | Doc evidence |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['pass']}` | `{row['activationDecision']}` | "
            f"`{row['effectiveSchedulerMode']}` | `{row['effectiveAsyncEnabled']}` | "
            f"`{row['scenarioEvidencePresent']}` | `{row['docEvidencePresent']}` |"
        )
    if report["errors"]:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {error}" for error in report["errors"])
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
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = build_report()
    errors = validate_report(report)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors + report.get("errors", [])}, indent=2))
        return 1
    stale = write_outputs(report, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(row["backend"] for row in report["backendRows"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
