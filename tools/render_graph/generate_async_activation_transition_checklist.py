#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_backend_activation_matrix import OUTPUT as BACKEND_ACTIVATION_MATRIX
    from tools.render_graph.generate_async_backend_activation_matrix import build_matrix
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
    from tools.render_graph.generate_async_readiness_summary import build_summary
    from tools.render_graph.generate_async_scheduler_activation_preflight import OUTPUT as ACTIVATION_PREFLIGHT
    from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_activation_matrix import OUTPUT as BACKEND_ACTIVATION_MATRIX
    from .generate_async_backend_activation_matrix import build_matrix
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_readiness_summary import build_summary
    from .generate_async_scheduler_activation_preflight import OUTPUT as ACTIVATION_PREFLIGHT
    from .generate_async_scheduler_activation_preflight import build_preflight
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-activation-transition-checklist.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-activation-transition-checklist.md"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-activation-transition-checklist.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def item(
    item_id: str,
    surface: str,
    field: str,
    owner_surface: str,
    current_state: str,
    current_value: str,
    target_value: str,
    verification: str,
) -> dict[str, str]:
    return {
        "id": item_id,
        "surface": surface,
        "field": field,
        "ownerSurface": owner_surface,
        "currentState": current_state,
        "currentValue": current_value,
        "targetValue": target_value,
        "verification": verification,
    }


def section(section_id: str, title: str, items: list[dict[str, str]]) -> dict[str, Any]:
    return {"id": section_id, "title": title, "items": items}


def build_checklist(preflight: dict[str, Any], matrix: dict[str, Any]) -> dict[str, Any]:
    global_decision = preflight["globalDecision"]
    matrix_rows = matrix["backendRows"]
    backends = ", ".join(sorted(row["backend"] for row in matrix_rows))
    sections = [
        section("activation-preflight", "Activation Preflight", [
            item(
                "activation-preflight-global-allowed",
                repo_relative(ACTIVATION_PREFLIGHT),
                "globalDecision.asyncSchedulerActivationAllowed",
                "generated-doc",
                "denied",
                str(global_decision["asyncSchedulerActivationAllowed"]).lower(),
                "true after measured readiness, write approval, and async defaults are proven",
                "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
            ),
            item(
                "activation-preflight-global-decision",
                repo_relative(ACTIVATION_PREFLIGHT),
                "globalDecision.decision",
                "generated-doc",
                "denied",
                global_decision["decision"],
                "allowed only after all backend activation rows opt in from measured evidence",
                "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
            ),
            item(
                "activation-preflight-backend-allowed",
                repo_relative(ACTIVATION_PREFLIGHT),
                "backendRows[].asyncSchedulerActivationAllowed",
                "generated-doc",
                "denied",
                f"false for {backends}",
                "true only for measured backend rows that satisfy every denial reason",
                "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
            ),
            item(
                "activation-preflight-denial-reasons",
                repo_relative(ACTIVATION_PREFLIGHT),
                "backendRows[].denialReasons",
                "generated-doc",
                "blocked",
                "non-empty denial reasons for every backend",
                "empty only when every readiness blocker is removed by measured data",
                "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
            ),
        ]),
        section("backend-activation-matrix", "Backend Activation Matrix", [
            item(
                "backend-matrix-global-allowed",
                repo_relative(BACKEND_ACTIVATION_MATRIX),
                "globalActivationAllowed",
                "generated-doc",
                "denied",
                str(matrix["globalActivationAllowed"]).lower(),
                "true only after activation preflight allows all opted-in backend rows",
                "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
            ),
            item(
                "backend-matrix-effective-mode",
                repo_relative(BACKEND_ACTIVATION_MATRIX),
                "backendRows[].effectiveSchedulerMode",
                "generated-doc",
                "fallback-only",
                "fallback for every backend row",
                "async only for measured opt-in backend rows",
                "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
            ),
            item(
                "backend-matrix-effective-async",
                repo_relative(BACKEND_ACTIVATION_MATRIX),
                "backendRows[].effectiveAsyncEnabled",
                "generated-doc",
                "denied",
                "false for every backend row",
                "true only for measured opt-in backend rows",
                "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
            ),
        ]),
        section("measurement-data", "Measurement Data", [
            item(
                "truth-table-measured-devices",
                "data/render-graph/async-device-truth-table.json",
                "measuredDevices",
                "data",
                "missing-measurement",
                "zero canonical measured device rows",
                "backend-specific rows with identity, driver, topology, GPU timing, CPU timing, and regression window evidence",
                "python tools/render_graph/generate_async_device_truth_table.py --check",
            ),
            item(
                "timing-sample-fixture",
                "tests/fixtures/render-graph/async-timing-samples.json",
                "samples[]",
                "data",
                "blocked",
                "dry-run samples only; no measurement output ready",
                "authoritative measured sample rows approved for truth-table ingestion",
                "python tools/render_graph/validate_async_timing_samples.py",
            ),
            item(
                "ingestion-write-guard",
                "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
                "writeDecision",
                "generated-doc",
                "denied",
                "denied",
                "accepted only with reviewed measured evidence and explicit truth-table mutation approval",
                "python tools/render_graph/generate_async_measurement_ingestion_contract.py --check",
            ),
        ]),
        section("runtime-surface", "Runtime Surface", [
            item(
                "runtime-header-preflight",
                "include/vksample/generated/RenderGraphContract.hpp",
                "kBootstrapAsyncSchedulerActivationAllowed",
                "runtime",
                "denied",
                "false",
                "true only after regenerated activation preflight allows measured opt-in",
                "python tools/render_graph/generate_runtime_contract_header.py --check",
            ),
            item(
                "runtime-header-effective-async",
                "include/vksample/generated/RenderGraphContract.hpp",
                "kBootstrapAsyncBackendActivationMatrixEffectiveAsyncEnabled",
                "runtime",
                "fallback-only",
                "false for every backend row",
                "true only for backend rows with measured opt-in",
                "python tools/render_graph/generate_runtime_contract_header.py --check",
            ),
            item(
                "runtime-scheduler-entry",
                "include/vksample/VulkanRendererUtils.hpp",
                "AsyncSchedulerPlanEntry.asyncEnabled",
                "runtime",
                "fallback-only",
                "computed false because activation preflight is denied",
                "computed true only when generated default and activation preflight both allow it",
                "python -m unittest tools.tests.test_render_graph_contract",
            ),
        ]),
        section("scenario-evidence", "Scenario Evidence", [
            item(
                "scenario-plan-activation",
                "tests/scenarios/headless_textured_cubes.json",
                "asyncSchedulerPlanActivationAllowed",
                "scenario",
                "denied",
                "false",
                "true only in measured opt-in scenario expectations",
                "python tools/run_scenarios.py --suite normal --validate-only",
            ),
            item(
                "scenario-backend-effective-async",
                "tests/scenarios/headless_textured_cubes.json",
                "asyncBackendActivationMatrixEffectiveAsyncEnabled",
                "scenario",
                "fallback-only",
                "false for every backend row",
                "true only for backend rows whose runtime logs prove measured opt-in",
                "python tools/run_scenarios.py --suite normal --validate-only",
            ),
            item(
                "scenario-validators",
                "tools/run_scenario.py",
                "validate_async_scheduler_activation_preflight_log_evidence and validate_async_backend_activation_matrix_log_evidence",
                "scenario",
                "blocked",
                "validators reject activation-allowed and effective-async claims",
                "validators accept opt-in only after generated contract fields change coherently",
                "python -m unittest tools.tests.test_run_scenario",
            ),
        ]),
        section("qa-report", "QA Report", [
            item(
                "activation-invariant",
                "build/qa/async-activation-invariant-report.json",
                "invariant",
                "qa-report",
                "denied",
                "activationAllowed=false, activationDecision=denied, effectiveSchedulerMode=fallback",
                "measured opt-in invariant with matching scenario/doc/runtime evidence",
                "python tools/render_graph/check_async_activation_invariants.py",
            ),
            item(
                "transition-checklist-quality-gate",
                repo_relative(OUTPUT),
                "sections[].items[]",
                "qa-report",
                "blocked",
                "all transition items are blocked, denied, missing-measurement, or fallback-only",
                "only checklist items backed by regenerated contracts may move toward measured opt-in",
                "python tools/render_graph/generate_async_activation_transition_checklist.py --check",
            ),
        ]),
    ]
    return {
        "$schema": SCHEMA_REF,
        "graph": preflight["graph"],
        "status": "blocked_until_measured_opt_in",
        "transition": "denied-fallback-to-measured-opt-in",
        "sourceActivationPreflight": repo_relative(ACTIVATION_PREFLIGHT),
        "sourceBackendActivationMatrix": repo_relative(BACKEND_ACTIVATION_MATRIX),
        "requiredBackends": REQUIRED_BACKENDS,
        "sections": sections,
    }


def validate_checklist(checklist: dict[str, Any], preflight: dict[str, Any], matrix: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(checklist, load_json(ROOT / SCHEMA_PATH), "asyncActivationTransitionChecklist")
    if checklist.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncActivationTransitionChecklist.$schema must be {SCHEMA_REF}: {checklist.get('$schema')}")
    if checklist.get("status") != "blocked_until_measured_opt_in":
        errors.append("asyncActivationTransitionChecklist.status must be blocked_until_measured_opt_in")
    if checklist.get("transition") != "denied-fallback-to-measured-opt-in":
        errors.append("asyncActivationTransitionChecklist.transition must be denied-fallback-to-measured-opt-in")
    if checklist.get("sourceActivationPreflight") != repo_relative(ACTIVATION_PREFLIGHT):
        errors.append("asyncActivationTransitionChecklist.sourceActivationPreflight must match generated activation preflight")
    if checklist.get("sourceBackendActivationMatrix") != repo_relative(BACKEND_ACTIVATION_MATRIX):
        errors.append("asyncActivationTransitionChecklist.sourceBackendActivationMatrix must match generated backend activation matrix")
    if sorted(checklist.get("requiredBackends", [])) != REQUIRED_BACKENDS:
        errors.append("asyncActivationTransitionChecklist.requiredBackends must cover dx12, vulkan, webgpu exactly")
    if preflight.get("globalDecision", {}).get("decision") != "denied":
        errors.append("asyncActivationTransitionChecklist requires activation preflight to remain denied")
    if matrix.get("globalActivationAllowed") is not False:
        errors.append("asyncActivationTransitionChecklist requires backend activation matrix to remain globally denied")
    item_ids = [
        checklist_item.get("id")
        for section_row in checklist.get("sections", [])
        for checklist_item in section_row.get("items", [])
    ]
    required_items = {
        "activation-preflight-global-allowed",
        "activation-preflight-global-decision",
        "activation-preflight-backend-allowed",
        "activation-preflight-denial-reasons",
        "backend-matrix-global-allowed",
        "backend-matrix-effective-mode",
        "backend-matrix-effective-async",
        "truth-table-measured-devices",
        "timing-sample-fixture",
        "ingestion-write-guard",
        "runtime-header-preflight",
        "runtime-header-effective-async",
        "runtime-scheduler-entry",
        "scenario-plan-activation",
        "scenario-backend-effective-async",
        "scenario-validators",
        "activation-invariant",
        "transition-checklist-quality-gate",
    }
    missing = sorted(required_items - set(item_ids))
    if missing:
        errors.append(f"asyncActivationTransitionChecklist missing required items: {', '.join(missing)}")
    if len(item_ids) != len(set(item_ids)):
        errors.append("asyncActivationTransitionChecklist item ids must be unique")
    for section_row in checklist.get("sections", []):
        for checklist_item in section_row.get("items", []):
            if checklist_item.get("currentState") not in {"blocked", "missing-measurement", "denied", "fallback-only"}:
                errors.append(f"asyncActivationTransitionChecklist.{checklist_item.get('id')}.currentState is not blocked")
            if "python " not in checklist_item.get("verification", ""):
                errors.append(f"asyncActivationTransitionChecklist.{checklist_item.get('id')}.verification must name a Python repro command")
    return errors


def render_markdown(checklist: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Activation Transition Checklist",
        "",
        "Generated from async activation preflight and backend activation matrix. Do not hand-edit.",
        "",
        f"- Graph: `{checklist['graph']}`",
        f"- Status: `{checklist['status']}`",
        f"- Transition: `{checklist['transition']}`",
        f"- Source activation preflight: `{checklist['sourceActivationPreflight']}`",
        f"- Source backend activation matrix: `{checklist['sourceBackendActivationMatrix']}`",
        "",
    ]
    for section_row in checklist["sections"]:
        lines.extend([
            f"## {section_row['title']}",
            "",
            "| Item | Surface | Field | Owner | Current | Target | Verification |",
            "|---|---|---|---|---|---|---|",
        ])
        for checklist_item in section_row["items"]:
            lines.append(
                f"| `{checklist_item['id']}` | `{checklist_item['surface']}` | `{checklist_item['field']}` | "
                f"`{checklist_item['ownerSurface']}` | {checklist_item['currentValue']} | "
                f"{checklist_item['targetValue']} | `{checklist_item['verification']}` |"
            )
        lines.append("")
    return "\n".join(lines)


def write_outputs(checklist: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(checklist, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(checklist)}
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
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        preflight = build_preflight(build_summary(data))
        matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    checklist = build_checklist(preflight, matrix)
    checklist_errors = validate_checklist(checklist, preflight, matrix)
    if checklist_errors:
        print(json.dumps({"status": "fail", "errors": checklist_errors}, indent=2))
        return 1
    stale = write_outputs(checklist, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "checklist": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "sections": [section_row["id"] for section_row in checklist["sections"]],
        "items": sum(len(section_row["items"]) for section_row in checklist["sections"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
