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


DEFAULT_SOURCE = ROOT / "data" / "render-graph" / "resource-binding-layout-budgets.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-layout-budgets-source.schema.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-layout-budgets.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.md"
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def validate_source_budgets(source: dict[str, Any], foundation: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "resourceBindingLayoutBudgetsSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"resourceBindingLayoutBudgetsSource.$schema must be {SOURCE_SCHEMA_REF}")
    policy = source.get("policy", {})
    if policy.get("runtimeBindingBehaviorChanged") is not False:
        errors.append("resourceBindingLayoutBudgetsSource.policy.runtimeBindingBehaviorChanged must be false")
    if policy.get("runtimeImplementationReady") is not False:
        errors.append("resourceBindingLayoutBudgetsSource.policy.runtimeImplementationReady must be false")
    if policy.get("webgpuBaselineRequired") is not True:
        errors.append("resourceBindingLayoutBudgetsSource.policy.webgpuBaselineRequired must be true")
    if policy.get("rejectOverBudgetLayouts") is not True:
        errors.append("resourceBindingLayoutBudgetsSource.policy.rejectOverBudgetLayouts must be true")
    backend_ids = [backend.get("backend") for backend in source.get("backendBudgets", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingLayoutBudgetsSource.backendBudgets must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if len(backend_ids) != len(set(backend_ids)):
        errors.append("resourceBindingLayoutBudgetsSource.backendBudgets contains duplicate backends")
    limit_ids = {limit.get("id") for limit in foundation.get("backendLimitClasses", [])}
    for backend in source.get("backendBudgets", []):
        backend_id = backend.get("backend")
        if backend.get("runtimeReady") is not False:
            errors.append(f"resourceBindingLayoutBudgetsSource.backendBudgets.{backend_id}.runtimeReady must be false")
        budget_limit_ids = set(backend.get("limitClasses", {}).keys())
        if budget_limit_ids != limit_ids:
            errors.append(
                f"resourceBindingLayoutBudgetsSource.backendBudgets.{backend_id}.limitClasses must match foundation limit classes"
            )
    layouts = {row.get("layout"): row for row in foundation.get("bindingLayoutRows", [])}
    budget_layout_ids = [row.get("layout") for row in source.get("layoutBudgets", [])]
    if set(budget_layout_ids) != set(layouts.keys()):
        errors.append("resourceBindingLayoutBudgetsSource.layoutBudgets must cover every foundation binding layout exactly")
    if len(budget_layout_ids) != len(set(budget_layout_ids)):
        errors.append("resourceBindingLayoutBudgetsSource.layoutBudgets contains duplicate layouts")
    webgpu = next((backend for backend in source.get("backendBudgets", []) if backend.get("backend") == "webgpu"), {})
    webgpu_limits = webgpu.get("limitClasses", {})
    for budget in source.get("layoutBudgets", []):
        layout_id = budget.get("layout")
        layout = layouts.get(layout_id)
        if not layout:
            errors.append(f"resourceBindingLayoutBudgetsSource.layoutBudgets.{layout_id} references unknown layout")
            continue
        limit_class = layout.get("maxBindingsClass")
        declared_count = budget.get("declaredCount", 0)
        webgpu_limit = webgpu_limits.get(limit_class, 0)
        if declared_count > webgpu_limit:
            errors.append(
                f"resourceBindingLayoutBudgetsSource.layoutBudgets.{layout_id}.declaredCount exceeds WebGPU baseline "
                f"{limit_class}: {declared_count}>{webgpu_limit}"
            )
    gate_ids = [gate.get("id") for gate in source.get("validationGates", [])]
    for required_gate in ("binding-budget-validate", "webgpu-baseline-budget", "runtime-unchanged"):
        if required_gate not in gate_ids:
            errors.append(f"resourceBindingLayoutBudgetsSource.validationGates missing {required_gate}")
    return errors


def build_budgets(source: dict[str, Any], foundation: dict[str, Any], source_path: Path) -> dict[str, Any]:
    backend_budgets = [{
        "backend": backend["backend"],
        "runtimeReady": backend["runtimeReady"],
        "limitClasses": backend["limitClasses"],
    } for backend in source["backendBudgets"]]
    webgpu_limits = next(backend["limitClasses"] for backend in source["backendBudgets"] if backend["backend"] == "webgpu")
    layouts = {row["layout"]: row for row in foundation["bindingLayoutRows"]}
    layout_rows = []
    for budget in source["layoutBudgets"]:
        layout = layouts[budget["layout"]]
        limit_class = layout["maxBindingsClass"]
        webgpu_limit = webgpu_limits[limit_class]
        declared_count = budget["declaredCount"]
        layout_rows.append({
            "layout": budget["layout"],
            "set": layout["set"],
            "bindingClass": layout["bindingClass"],
            "arrayPolicy": layout["arrayPolicy"],
            "maxBindingsClass": limit_class,
            "declaredCount": declared_count,
            "webgpuBaselineLimit": webgpu_limit,
            "withinWebgpuBaseline": declared_count <= webgpu_limit,
            "runtimeReady": False,
        })
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": source["id"],
        "sourceBudgets": repo_relative(source_path),
        "sourceFoundation": source["sourceFoundation"],
        "policy": source["policy"],
        "backendBudgets": backend_budgets,
        "layoutBudgetRows": layout_rows,
        "counts": {
            "backends": len(backend_budgets),
            "limitClasses": len(webgpu_limits),
            "layoutBudgetRows": len(layout_rows),
            "overBudgetRows": sum(1 for row in layout_rows if not row["withinWebgpuBaseline"]),
            "runtimeReadyBackends": sum(1 for backend in backend_budgets if backend["runtimeReady"]),
        },
        "validationGates": source["validationGates"],
    }


def validate_generated_budgets(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "resourceBindingLayoutBudgets")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"resourceBindingLayoutBudgets.$schema must be {OUTPUT_SCHEMA_REF}")
    backend_ids = [backend.get("backend") for backend in report.get("backendBudgets", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingLayoutBudgets.backendBudgets must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if report.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("resourceBindingLayoutBudgets.runtimeReadyBackends must remain 0")
    if report.get("counts", {}).get("overBudgetRows") != 0:
        errors.append("resourceBindingLayoutBudgets.overBudgetRows must remain 0")
    for row in report.get("layoutBudgetRows", []):
        if row.get("withinWebgpuBaseline") is not True:
            errors.append(f"resourceBindingLayoutBudgets.layouts.{row.get('layout')} must fit WebGPU baseline")
        if row.get("runtimeReady") is not False:
            errors.append(f"resourceBindingLayoutBudgets.layouts.{row.get('layout')}.runtimeReady must be false")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Resource Binding Layout Budgets",
        "",
        "Generated from `data/render-graph/resource-binding-layout-budgets.json`. Do not hand-edit.",
        "",
        f"- Source foundation: `{report['sourceFoundation']}`",
        f"- Runtime binding behavior changed: `{report['policy']['runtimeBindingBehaviorChanged']}`",
        f"- Runtime implementation ready: `{report['policy']['runtimeImplementationReady']}`",
        f"- WebGPU baseline required: `{report['policy']['webgpuBaselineRequired']}`",
        f"- Over-budget rows: `{report['counts']['overBudgetRows']}`",
        "",
        "## Layout Budgets",
        "",
        "| Layout | Set | Class | Limit class | Declared | WebGPU baseline | Fits |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["layoutBudgetRows"]:
        lines.append(
            f"| `{row['layout']}` | `{row['set']}` | `{row['bindingClass']}` | `{row['maxBindingsClass']}` | "
            f"`{row['declaredCount']}` | `{row['webgpuBaselineLimit']}` | `{row['withinWebgpuBaseline']}` |"
        )
    lines.extend(["", "## Backend Budgets", "", "| Backend | Runtime ready | Limit classes |", "|---|---|---|"])
    for backend in report["backendBudgets"]:
        limits = ", ".join(f"{name}={value}" for name, value in backend["limitClasses"].items())
        lines.append(f"| `{backend['backend']}` | `{backend['runtimeReady']}` | `{limits}` |")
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
    foundation = load_json(ROOT / source.get("sourceFoundation", ""))
    errors = validate_source_budgets(source, foundation)
    report = build_budgets(source, foundation, source_path) if not errors else {}
    if report:
        errors.extend(validate_generated_budgets(report))
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated resource binding budget artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(backend["backend"] for backend in report["backendBudgets"]),
        "layoutBudgetRows": report["counts"]["layoutBudgetRows"],
        "overBudgetRows": report["counts"]["overBudgetRows"],
        "runtimeReadyBackends": report["counts"]["runtimeReadyBackends"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
