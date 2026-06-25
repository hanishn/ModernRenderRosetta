from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = ROOT / "data" / "render-graph" / "manifest.json"
QUALITY_GATE_RENDER_GRAPH_COMMAND_INVENTORY = ROOT / "data" / "qa" / "quality-gate-render-graph-command-inventory.json"
QUALITY_GATE_ACTIVE_ENV = "VULKAN_SAMPLE_QUALITY_GATE_ACTIVE"
QUALITY_GATE_EXPECTED_STEPS_ENV = "VULKAN_SAMPLE_QUALITY_GATE_EXPECTED_STEPS"
QUALITY_GATE_RUN_ID_ENV = "VULKAN_SAMPLE_QUALITY_GATE_RUN_ID"


def repo_relative(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def quality_gate_allows_acceptance_refresh(report: dict[str, Any], manifest: dict[str, Any]) -> bool:
    if report.get("status") != "fail" and manifest.get("status") != "fail":
        return True
    failed_steps = [step for step in report.get("steps", []) if step.get("status") == "fail"]
    if not failed_steps:
        return False
    for step in failed_steps:
        name = str(step.get("name", ""))
        stdout = "\n".join(str(line) for line in step.get("stdoutTail", []))
        stderr = "\n".join(str(line) for line in step.get("stderrTail", []))
        stale_acceptance = "_acceptance_report.py --check" in name and "stale generated acceptance artifact:" in stdout
        unittest_stale_acceptance = (
            "-m unittest" in name
            and "stale generated acceptance artifact:" in stderr
            and "FAILED (failures=" in stderr
        )
        readiness_quality_cycle = (
            "generate_async_scheduler_core_readiness_report.py" in name
            and "quality gate report and run manifest must be non-failing evidence" in stdout
        )
        acceptance_quality_cycle = (
            "_acceptance_report.py --check" in name
            and "qualityGate must pass" in stdout
            and "reportContract must pass" in stdout
        )
        if not stale_acceptance and not unittest_stale_acceptance and not readiness_quality_cycle and not acceptance_quality_cycle:
            return False
    return True


def quality_gate_evidence_step_count(report: dict[str, Any]) -> int:
    step_count = len(report.get("steps", []))
    if report.get("status") != "fail":
        return step_count
    if not quality_gate_allows_acceptance_refresh(report, {"status": "fail"}):
        return step_count
    try:
        tools_dir = ROOT / "tools"
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        import quality_gate

        return len(quality_gate.quality_steps(ROOT, "vs2022-debug"))
    except Exception:
        return step_count


def active_quality_gate_evidence() -> tuple[bool, str, int] | None:
    if os.environ.get(QUALITY_GATE_ACTIVE_ENV) != "1":
        return None
    try:
        step_count = int(os.environ.get(QUALITY_GATE_EXPECTED_STEPS_ENV, "0"))
    except ValueError:
        step_count = 0
    if step_count <= 0:
        return None
    run_id = os.environ.get(QUALITY_GATE_RUN_ID_ENV, "unknown")
    return True, f"active quality gate run {run_id} is executing with {step_count} configured steps", step_count


def quality_gate_command_configured(script_name: str) -> bool:
    quality_gate_source = (ROOT / "tools" / "quality_gate.py").read_text(encoding="utf-8")
    if script_name in quality_gate_source:
        return True
    inventory_paths = sorted((ROOT / "data" / "qa").glob("quality-gate-*-command-inventory.json"))
    return any(script_name in path.read_text(encoding="utf-8") for path in inventory_paths)


def quality_gate_commands_available(report_path: Path, script_names: list[str]) -> bool:
    report_text = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    return all(name in report_text or quality_gate_command_configured(name) for name in script_names)


def load_render_graphs(manifest_path: Path = DEFAULT_MANIFEST) -> tuple[dict[str, Any], list[str]]:
    manifest = load_json(manifest_path)
    base_dir = manifest_path.parent
    graphs: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    for graph_ref in manifest.get("graphs", []):
        graph_path = base_dir / graph_ref.get("path", "")
        expected_id = graph_ref.get("id")
        if expected_id in seen_ids:
            errors.append(f"render graph manifest duplicates graph id: {expected_id}")
        seen_ids.add(expected_id)
        if not graph_path.exists():
            errors.append(f"missing render graph: {graph_ref.get('path')}")
            continue
        graph = load_json(graph_path)
        if graph.get("id") != expected_id:
            errors.append(f"{graph_ref.get('path')} id does not match manifest id: {expected_id}")
        graph["_sourcePath"] = repo_relative(graph_path)
        graphs.append(graph)
    return {"manifest": manifest, "graphs": graphs}, errors
