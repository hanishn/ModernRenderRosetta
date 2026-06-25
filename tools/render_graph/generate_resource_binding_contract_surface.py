#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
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


DEFAULT_BUDGETS = ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json"
SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "resource-binding-contract-surface.schema.json"
OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-contract-surface.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "resource-binding-contract-surface.md"
HEADER_OUTPUT = ROOT / "include" / "vksample" / "generated" / "ResourceBindingContract.hpp"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
HEADER_REF = repo_relative(HEADER_OUTPUT)
CLANG_FORMAT = Path("C:/Program Files/LLVM/bin/clang-format.exe")
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def cpp_identifier(value: str) -> str:
    parts = [part for part in value.replace("_", "-").split("-") if part]
    identifier = "".join(part[:1].upper() + part[1:] for part in parts)
    if not identifier or not (identifier[0].isalpha() or identifier[0] == "_"):
        identifier = f"Id{identifier}"
    return identifier


def cpp_string(value: str) -> str:
    return json.dumps(value)


def cpp_handle_value(enum_name: str, value: str) -> str:
    return f"{enum_name}::{cpp_identifier(value)}"


def validate_budgets(budgets: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if budgets.get("counts", {}).get("overBudgetRows") != 0:
        errors.append("resourceBindingContractSurface.sourceBudgets.overBudgetRows must be 0")
    if budgets.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("resourceBindingContractSurface.sourceBudgets.runtimeReadyBackends must be 0")
    backend_ids = [backend.get("backend") for backend in budgets.get("backendBudgets", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"resourceBindingContractSurface.backendBudgets must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    for backend in budgets.get("backendBudgets", []):
        if backend.get("runtimeReady") is not False:
            errors.append(f"resourceBindingContractSurface.backendBudgets.{backend.get('backend')}.runtimeReady must be false")
    for row in budgets.get("layoutBudgetRows", []):
        layout = row.get("layout")
        if row.get("withinWebgpuBaseline") is not True:
            errors.append(f"resourceBindingContractSurface.layoutRows.{layout}.withinWebgpuBaseline must be true")
        if row.get("runtimeReady") is not False:
            errors.append(f"resourceBindingContractSurface.layoutRows.{layout}.runtimeReady must be false")
    return errors


def build_surface(budgets: dict[str, Any], budgets_path: Path) -> dict[str, Any]:
    layout_rows = budgets["layoutBudgetRows"]
    binding_sets = sorted({row["set"] for row in layout_rows})
    limit_classes = sorted({row["maxBindingsClass"] for row in layout_rows})
    backend_rows = [{
        "backend": backend["backend"],
        "runtimeReady": backend["runtimeReady"],
        "limitClasses": backend["limitClasses"],
    } for backend in budgets["backendBudgets"]]
    return {
        "$schema": SCHEMA_REF,
        "id": "phase-2-resource-binding-contract-surface",
        "sourceBudgets": repo_relative(budgets_path),
        "header": HEADER_REF,
        "bindingSets": binding_sets,
        "layoutRows": layout_rows,
        "limitClasses": limit_classes,
        "backendRows": backend_rows,
        "counts": {
            "bindingSets": len(binding_sets),
            "layoutRows": len(layout_rows),
            "limitClasses": len(limit_classes),
            "backends": len(backend_rows),
            "runtimeReadyBackends": budgets["counts"]["runtimeReadyBackends"],
            "overBudgetRows": budgets["counts"]["overBudgetRows"],
        },
        "policy": budgets["policy"],
    }


def validate_surface(surface: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(surface, load_json(SCHEMA_PATH), "resourceBindingContractSurface")
    if surface.get("$schema") != SCHEMA_REF:
        errors.append(f"resourceBindingContractSurface.$schema must be {SCHEMA_REF}")
    if surface.get("counts", {}).get("overBudgetRows") != 0:
        errors.append("resourceBindingContractSurface.overBudgetRows must be 0")
    if surface.get("counts", {}).get("runtimeReadyBackends") != 0:
        errors.append("resourceBindingContractSurface.runtimeReadyBackends must be 0")
    for row in surface.get("layoutRows", []):
        if row.get("withinWebgpuBaseline") is not True:
            errors.append(f"resourceBindingContractSurface.layouts.{row.get('layout')} must fit WebGPU baseline")
        if row.get("runtimeReady") is not False:
            errors.append(f"resourceBindingContractSurface.layouts.{row.get('layout')}.runtimeReady must be false")
    return errors


def render_header(surface: dict[str, Any]) -> str:
    binding_sets = surface["bindingSets"]
    layout_rows = surface["layoutRows"]
    limit_classes = surface["limitClasses"]
    backend_rows = surface["backendRows"]
    lines = [
        "// Generated by tools/render_graph/generate_resource_binding_contract_surface.py. Do not hand-edit.",
        "#pragma once",
        "",
        "#include <string_view>",
        "",
        "namespace vksample::generated::resource_binding {",
        "",
        f"inline constexpr bool kRuntimeBindingBehaviorChanged = {'true' if surface['policy']['runtimeBindingBehaviorChanged'] else 'false'};",
        f"inline constexpr bool kRuntimeImplementationReady = {'true' if surface['policy']['runtimeImplementationReady'] else 'false'};",
        f"inline constexpr bool kWebgpuBaselineRequired = {'true' if surface['policy']['webgpuBaselineRequired'] else 'false'};",
        f"inline constexpr int kBindingSetCount = {len(binding_sets)};",
        f"inline constexpr int kBindingLayoutRowCount = {len(layout_rows)};",
        f"inline constexpr int kLimitClassCount = {len(limit_classes)};",
        f"inline constexpr int kBackendBudgetRowCount = {len(backend_rows)};",
        "",
        "enum class BindingSetHandle {",
    ]
    for index, value in enumerate(binding_sets):
        lines.append(f"    {cpp_identifier(value)} = {index},")
    lines.extend([
        f"    Count = {len(binding_sets)},",
        "};",
        "enum class BindingLayoutHandle {",
    ])
    for index, row in enumerate(layout_rows):
        lines.append(f"    {cpp_identifier(row['layout'])} = {index},")
    lines.extend([
        f"    Count = {len(layout_rows)},",
        "};",
        "enum class LimitClassHandle {",
    ])
    for index, value in enumerate(limit_classes):
        lines.append(f"    {cpp_identifier(value)} = {index},")
    lines.extend([
        f"    Count = {len(limit_classes)},",
        "};",
        "enum class BackendHandle {",
    ])
    for index, row in enumerate(backend_rows):
        lines.append(f"    {cpp_identifier(row['backend'])} = {index},")
    lines.extend([
        f"    Count = {len(backend_rows)},",
        "};",
        "",
        "struct BindingLayoutBudgetRow {",
        "    BindingLayoutHandle layout;",
        "    BindingSetHandle set;",
        "    LimitClassHandle limitClass;",
        "    int declaredCount;",
        "    int webgpuBaselineLimit;",
        "    bool withinWebgpuBaseline;",
        "    bool runtimeReady;",
        "};",
        "struct BackendBudgetRow {",
        "    BackendHandle backend;",
        "    bool runtimeReady;",
        "};",
        "",
    ])
    set_ids = ", ".join(cpp_string(value) for value in binding_sets)
    layout_ids = ", ".join(cpp_string(row["layout"]) for row in layout_rows)
    limit_ids = ", ".join(cpp_string(value) for value in limit_classes)
    backend_ids = ", ".join(cpp_string(row["backend"]) for row in backend_rows)
    lines.extend([
        f"inline constexpr const char* kBindingSetIds[] = {{{set_ids}}};",
        f"inline constexpr const char* kBindingLayoutIds[] = {{{layout_ids}}};",
        f"inline constexpr const char* kLimitClassIds[] = {{{limit_ids}}};",
        f"inline constexpr const char* kBackendIds[] = {{{backend_ids}}};",
        "inline constexpr BindingLayoutBudgetRow kBindingLayoutBudgetRows[] = {",
    ])
    for row in layout_rows:
        lines.append(
            f"    {{{cpp_handle_value('BindingLayoutHandle', row['layout'])}, "
            f"{cpp_handle_value('BindingSetHandle', row['set'])}, "
            f"{cpp_handle_value('LimitClassHandle', row['maxBindingsClass'])}, "
            f"{row['declaredCount']}, {row['webgpuBaselineLimit']}, "
            f"{'true' if row['withinWebgpuBaseline'] else 'false'}, false}},"
        )
    lines.extend([
        "};",
        "inline constexpr BackendBudgetRow kBackendBudgetRows[] = {",
    ])
    for row in backend_rows:
        lines.append(f"    {{{cpp_handle_value('BackendHandle', row['backend'])}, false}},")
    lines.extend([
        "};",
        "inline constexpr BindingLayoutBudgetRow bindingLayoutBudgetRowAt(int index) {",
        "    if (index < 0 || index >= kBindingLayoutRowCount) {",
        "        return {BindingLayoutHandle::Count, BindingSetHandle::Count, LimitClassHandle::Count, 0, 0, false, false};",
        "    }",
        "    return kBindingLayoutBudgetRows[index];",
        "}",
        "inline constexpr bool allBindingLayoutsFitWebgpuBaseline() {",
        "    for (int index = 0; index < kBindingLayoutRowCount; ++index) {",
        "        if (!kBindingLayoutBudgetRows[index].withinWebgpuBaseline || kBindingLayoutBudgetRows[index].runtimeReady) {",
        "            return false;",
        "        }",
        "    }",
        "    return true;",
        "}",
        "inline constexpr bool anyBackendRuntimeReady() {",
        "    for (int index = 0; index < kBackendBudgetRowCount; ++index) {",
        "        if (kBackendBudgetRows[index].runtimeReady) {",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
        "} // namespace vksample::generated::resource_binding",
        "",
    ])
    return "\n".join(lines)


def format_header(content: str) -> str:
    tool = CLANG_FORMAT if CLANG_FORMAT.exists() else "clang-format"
    try:
        proc = subprocess.run(
            [str(tool), "--assume-filename=ResourceBindingContract.hpp"],
            input=content,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except FileNotFoundError:
        return content
    return proc.stdout if proc.returncode == 0 else content


def render_markdown(surface: dict[str, Any]) -> str:
    lines = [
        "# Resource Binding Contract Surface",
        "",
        "Generated from `docs/render-graph/resource-binding-layout-budgets.json`. Do not hand-edit.",
        "",
        f"- Header: `{surface['header']}`",
        f"- Runtime implementation ready: `{surface['policy']['runtimeImplementationReady']}`",
        f"- Over-budget rows: `{surface['counts']['overBudgetRows']}`",
        f"- Runtime-ready backends: `{surface['counts']['runtimeReadyBackends']}`",
        "",
        "## Layout Rows",
        "",
        "| Layout | Set | Limit | Declared | WebGPU baseline | Runtime ready |",
        "|---|---|---|---|---|---|",
    ]
    for row in surface["layoutRows"]:
        lines.append(
            f"| `{row['layout']}` | `{row['set']}` | `{row['maxBindingsClass']}` | `{row['declaredCount']}` | "
            f"`{row['webgpuBaselineLimit']}` | `{row['runtimeReady']}` |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(surface: dict[str, Any], check: bool) -> list[str]:
    outputs = {
        OUTPUT: json.dumps(surface, indent=2) + "\n",
        MARKDOWN_OUTPUT: render_markdown(surface),
        HEADER_OUTPUT: format_header(render_header(surface)),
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
    parser.add_argument("--budgets", type=Path, default=DEFAULT_BUDGETS)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    budgets_path = args.budgets if args.budgets.is_absolute() else ROOT / args.budgets
    budgets = load_json(budgets_path)
    errors = validate_budgets(budgets)
    surface = build_surface(budgets, budgets_path) if not errors else {}
    if surface:
        errors.extend(validate_surface(surface))
    stale = write_outputs(surface, args.check) if surface and not errors else []
    if stale:
        errors.extend(f"stale generated resource binding contract surface artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "report": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "header": repo_relative(HEADER_OUTPUT),
        "layoutRows": surface["counts"]["layoutRows"],
        "backends": sorted(row["backend"] for row in surface["backendRows"]),
        "runtimeReadyBackends": surface["counts"]["runtimeReadyBackends"],
        "overBudgetRows": surface["counts"]["overBudgetRows"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
