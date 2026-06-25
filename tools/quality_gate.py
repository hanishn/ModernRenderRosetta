#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

import quality_gate_contract_steps
import tool_discovery

PHASE9_POLICY_DIGEST_COMMAND_ARGS = [
    "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py",
    "--check-policy-digest",
]
PHASE9_POLICY_DIGEST_COMMAND = " ".join(PHASE9_POLICY_DIGEST_COMMAND_ARGS)
CORE_COMMAND_INVENTORY_PATH = Path("data") / "qa" / "quality-gate-core-command-inventory.json"
RENDER_GRAPH_COMMAND_INVENTORY_PATH = Path("data") / "qa" / "quality-gate-render-graph-command-inventory.json"
SCREENSHOT_SMOKE_COMMAND_INVENTORY_PATH = Path("data") / "qa" / "quality-gate-screenshot-smoke-command-inventory.json"
INVENTORY_FAMILY_AUDIT_PATH = Path("build") / "qa" / "quality-gate-inventory-family-audit.json"
REPORT_POLICY_PATH = Path("data") / "qa" / "quality-gate-report-policy.json"
CONTRACT_GATE_STEP_REQUIREMENTS_PATH = quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH
load_contract_gate_step_requirements = quality_gate_contract_steps.load_contract_gate_step_requirements
validate_contract_gate_step_requirements = quality_gate_contract_steps.validate_contract_gate_step_requirements
SCHEMA_REF_INVENTORY_COMMAND_ARGS = quality_gate_contract_steps.contract_gate_command_args("schemaRefInventory")
SCHEMA_REF_INVENTORY_COMMAND = quality_gate_contract_steps.contract_gate_projected_command("schemaRefInventory")
CONTRACT_FIXTURE_SCHEMA_COMMAND_ARGS = quality_gate_contract_steps.contract_gate_command_args("contractFixtureSchema")
CONTRACT_FIXTURE_SCHEMA_COMMAND = quality_gate_contract_steps.contract_gate_projected_command("contractFixtureSchema")


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def tail_lines(text: str, count: int = 40) -> list[str]:
    return text.splitlines()[-count:]


def compact_command(command: list[str]) -> str:
    return " ".join(command)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def _unknown(reason: str) -> dict[str, str]:
    return {"value": "unknown", "reason": reason}


def load_command_inventory(path: Path, root: Path | None = None) -> list[dict[str, Any]]:
    base = root or repo_root()
    data = json.loads((base / path).read_text(encoding="utf-8"))
    commands = data.get("commands")
    if not isinstance(commands, list):
        raise ValueError(f"{path} commands must be a list")
    return sorted(commands, key=lambda command: command["order"])


def inventory_root_for(root: Path, path: Path) -> Path:
    if (root / path).is_file():
        return root
    return repo_root()


def load_render_graph_command_inventory(root: Path | None = None) -> list[dict[str, Any]]:
    return load_command_inventory(RENDER_GRAPH_COMMAND_INVENTORY_PATH, root)


def load_core_command_inventory(root: Path | None = None) -> list[dict[str, Any]]:
    return load_command_inventory(CORE_COMMAND_INVENTORY_PATH, root)


def load_screenshot_smoke_command_inventory(root: Path | None = None) -> list[dict[str, Any]]:
    return load_command_inventory(SCREENSHOT_SMOKE_COMMAND_INVENTORY_PATH, root)


def load_report_policy(root: Path | None = None) -> dict[str, Any]:
    base = root or repo_root()
    data = json.loads((base / REPORT_POLICY_PATH).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{REPORT_POLICY_PATH} must contain an object")
    return data


def validate_report_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_report_policy()
    errors: list[str] = []
    artifact_paths = data.get("artifactPaths")
    cli_summary = data.get("cliSummary")
    markdown = data.get("markdown")
    if not isinstance(artifact_paths, dict):
        errors.append("quality gate report policy artifactPaths must be an object")
    else:
        for key in ("jsonReport", "markdownReport", "runManifest", "inventoryAudit"):
            value = artifact_paths.get(key)
            if not isinstance(value, str) or not value:
                errors.append(f"quality gate report policy artifactPaths.{key} must be a non-empty string")
    if not isinstance(cli_summary, dict):
        errors.append("quality gate report policy cliSummary must be an object")
    else:
        fields = cli_summary.get("fields")
        if not isinstance(fields, list) or not fields:
            errors.append("quality gate report policy cliSummary.fields must be a non-empty array")
        else:
            seen_keys: set[str] = set()
            allowed_sources = {
                "status",
                "artifacts.markdownReport",
                "artifacts.jsonReport",
                "artifacts.runManifest",
                "steps.count",
            }
            for index, field in enumerate(fields):
                if not isinstance(field, dict):
                    errors.append(f"quality gate report policy cliSummary.fields[{index}] must be an object")
                    continue
                key = field.get("key")
                source = field.get("source")
                if not isinstance(key, str) or not key:
                    errors.append(f"quality gate report policy cliSummary.fields[{index}].key must be a non-empty string")
                elif key in seen_keys:
                    errors.append(f"quality gate report policy cliSummary field key must be unique: {key}")
                else:
                    seen_keys.add(key)
                if source not in allowed_sources:
                    errors.append(f"quality gate report policy cliSummary.fields[{index}].source is invalid: {source}")
    if not isinstance(markdown, dict):
        errors.append("quality gate report policy markdown must be an object")
    else:
        sections = markdown.get("sections")
        labels = markdown.get("labels")
        evidence_sections = markdown.get("contractEvidenceSections")
        if not isinstance(markdown.get("title"), str) or not markdown.get("title"):
            errors.append("quality gate report policy markdown.title must be a non-empty string")
        if not isinstance(sections, dict):
            errors.append("quality gate report policy markdown.sections must be an object")
        else:
            for key in ("artifactValidation", "contractEvidence", "steps", "runManifestContract"):
                if not isinstance(sections.get(key), str) or not sections.get(key):
                    errors.append(f"quality gate report policy markdown.sections.{key} must be a non-empty string")
        required_labels = (
            "status",
            "preset",
            "startedUtc",
            "finishedUtc",
            "durationSeconds",
            "reproCommand",
            "runManifestContract",
            "contractError",
            "inventoryFamilyAudit",
            "command",
            "commandPresent",
            "checked",
            "rows",
            "rowsDigest",
            "digestProvenance",
            "refCount",
            "documentation",
            "schemas",
            "errors",
            "fixture",
            "schema",
            "returnCode",
            "note",
            "locks",
            "parsedToolReport",
            "stdoutTail",
            "stderrTail",
            "toolReportStatus",
            "counts",
            "tool",
            "compileCommands",
            "toolDiscovery",
            "cmakeDiscovery",
            "ninjaDiscovery",
            "cxxCompilerDiscovery",
            "linkerDiscovery",
            "resourceCompilerDiscovery",
            "manifestToolDiscovery",
            "reasons",
            "setup",
            "libraryDirs",
        )
        if not isinstance(labels, dict):
            errors.append("quality gate report policy markdown.labels must be an object")
        else:
            for key in required_labels:
                if not isinstance(labels.get(key), str) or not labels.get(key):
                    errors.append(f"quality gate report policy markdown.labels.{key} must be a non-empty string")
        if not isinstance(evidence_sections, dict):
            errors.append("quality gate report policy markdown.contractEvidenceSections must be an object")
        else:
            for key in ("phase9PolicyDigest", "schemaRefInventory", "contractFixtureSchema"):
                if not isinstance(evidence_sections.get(key), str) or not evidence_sections.get(key):
                    errors.append(f"quality gate report policy markdown.contractEvidenceSections.{key} must be a non-empty string")
    return errors


def resolve_report_policy_path(template: str, *, root: Path, out_dir: Path) -> str:
    replacements = {
        "{root}": str(root),
        "{out_dir}": str(out_dir),
    }
    result = template
    for token, value in replacements.items():
        result = result.replace(token, value)
    return str(Path(result))


def report_artifact_paths(root: Path, out_dir: Path, policy: dict[str, Any] | None = None) -> dict[str, str]:
    data = policy or load_report_policy(root)
    artifact_paths = data["artifactPaths"]
    return {
        key: resolve_report_policy_path(value, root=root, out_dir=out_dir)
        for key, value in artifact_paths.items()
    }


def _summary_source_value(report: dict[str, Any], source: str) -> Any:
    if source == "status":
        return report["status"]
    if source == "steps.count":
        return len(report["steps"])
    if source.startswith("artifacts."):
        artifact_key = source.split(".", 1)[1]
        return report["artifacts"][artifact_key]
    raise ValueError(f"unsupported quality gate summary source: {source}")


def quality_gate_summary_payload(report: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    data = policy or load_report_policy()
    return {
        field["key"]: _summary_source_value(report, field["source"])
        for field in data["cliSummary"]["fields"]
    }


def validate_command_inventory(
    rows: list[dict[str, Any]],
    label: str,
    allowed_non_required_ids: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    allowed_non_required_ids = allowed_non_required_ids or set()
    seen_ids: set[str] = set()
    seen_orders: set[int] = set()
    for row in sorted(rows, key=lambda item: item["order"]):
        command_id = row.get("id")
        order = row.get("order")
        command = row.get("command")
        projected = row.get("projectedCommand")
        if command_id in seen_ids:
            errors.append(f"{label} command inventory id must be unique: {command_id}")
        if isinstance(command_id, str):
            seen_ids.add(command_id)
        if order in seen_orders:
            errors.append(f"{label} command inventory order must be unique: {order}")
        if isinstance(order, int):
            seen_orders.add(order)
        if isinstance(command, list) and all(isinstance(arg, str) for arg in command):
            expected_projected = " ".join(command)
            if projected != expected_projected:
                errors.append(f"{label} command inventory {command_id}.projectedCommand must match command: {projected} != {expected_projected}")
        else:
            errors.append(f"{label} command inventory {command_id}.command must be a string array")
        if row.get("requiredInQualityGate") is not True and command_id not in allowed_non_required_ids:
            errors.append(f"{label} command inventory {command_id}.requiredInQualityGate must be true")
    return errors


def validate_render_graph_command_inventory(commands: list[dict[str, Any]] | None = None) -> list[str]:
    rows = commands or load_render_graph_command_inventory()
    staged_core_execution_ids = {
        "phase1FrameGraphAcceptanceReport",
        "featureFrameGraphAcceptanceReport",
    }
    errors = validate_command_inventory(rows, "render graph", staged_core_execution_ids)
    core_ids = {row.get("id") for row in load_core_command_inventory()}
    for command_id in sorted(staged_core_execution_ids):
        if command_id not in core_ids:
            errors.append(f"render graph command inventory {command_id} requires core staged execution")
    return errors


def validate_core_command_inventory(commands: list[dict[str, Any]] | None = None) -> list[str]:
    rows = commands or load_core_command_inventory()
    errors = validate_command_inventory(rows, "core")
    for row in rows:
        command_id = row.get("id")
        stage = row.get("stage")
        if stage not in {"preRenderGraph", "preContract", "postContract"}:
            errors.append(f"core command inventory {command_id}.stage is invalid: {stage}")
        expected = row.get("expectedReturncodes")
        if expected is not None and (
            not isinstance(expected, list)
            or not expected
            or any(not isinstance(code, int) or isinstance(code, bool) or code < 0 for code in expected)
        ):
            errors.append(f"core command inventory {command_id}.expectedReturncodes must be a non-empty integer array")
        if expected is not None and not row.get("note"):
            errors.append(f"core command inventory {command_id}.note is required when expectedReturncodes is present")
    return errors


def validate_screenshot_smoke_command_inventory(commands: list[dict[str, Any]] | None = None) -> list[str]:
    return validate_command_inventory(commands or load_screenshot_smoke_command_inventory(), "screenshot smoke")


def resolve_quality_gate_command(command: list[str], *, python: str, preset: str) -> list[str]:
    replacements = {
        "{python}": python,
        "{preset}": preset,
    }
    return [replacements.get(arg, arg) for arg in command]


def _tool_environment(name: str) -> dict[str, Any]:
    discovery = tool_discovery.discover_tool(name)
    path = discovery.get("path")
    return {
        "requested": name,
        "path": path or _unknown(f"{name} was not discovered from this shell"),
        "source": discovery.get("source") or "not-found",
    }


def collect_environment() -> dict[str, Any]:
    return {
        "os": f"{platform.system()} {platform.release()} {platform.version()}",
        "cpu": platform.processor() or _unknown("platform.processor() returned no value"),
        "gpu": _unknown("GPU discovery is not implemented in the quality gate yet"),
        "driver": _unknown("GPU driver discovery is not implemented in the quality gate yet"),
        "vulkanSdk": {"path": os_value} if (os_value := shutil.which("glslangValidator")) else _unknown("Vulkan SDK tool discovery did not find glslangValidator"),
        "compiler": _tool_environment("cl"),
        "linker": _tool_environment("link"),
        "cmake": _tool_environment("cmake"),
        "ninja": _tool_environment("ninja"),
        "python": {"path": sys.executable, "version": platform.python_version()},
        "shell": _unknown("Quality gate is launched by Python subprocesses; parent shell is not captured"),
        "rc": _tool_environment("rc"),
        "mt": _tool_environment("mt"),
    }


def linked_findings(root: Path) -> list[str]:
    finding_dir = root / "docs" / "qa" / "findings"
    ids: list[str] = []
    for path in sorted(finding_dir.glob("*.md")) if finding_dir.exists() else []:
        text = path.read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            if line.startswith("id: "):
                ids.append(line.split(":", 1)[1].strip().strip('"'))
                break
    return ids


def run_process(
    command: list[str],
    cwd: Path,
    expected_returncodes: set[int] | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    expected = expected_returncodes or {0}
    started = dt.datetime.now(dt.UTC)
    proc_env = os.environ.copy()
    if env:
        proc_env.update(env)
    proc = subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=proc_env)
    finished = dt.datetime.now(dt.UTC)
    stdout_json = None
    try:
        stdout_json = json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        stdout_json = None
    return {
        "name": compact_command(command),
        "command": command,
        "startedUtc": started.isoformat(),
        "finishedUtc": finished.isoformat(),
        "durationSeconds": round((finished - started).total_seconds(), 3),
        "returncode": proc.returncode,
        "expectedReturncodes": sorted(expected),
        "status": "pass" if proc.returncode in expected else "fail",
        "stdoutJson": stdout_json,
        "stdoutTail": tail_lines(proc.stdout),
        "stderrTail": tail_lines(proc.stderr),
    }


def stale_generated_artifact_failure(result: dict[str, Any]) -> bool:
    stdout_json = result.get("stdoutJson")
    if not isinstance(stdout_json, dict):
        return False
    errors = stdout_json.get("errors")
    if not isinstance(errors, list) or not errors:
        return False
    return all(isinstance(error, str) and error.startswith("stale generated ") for error in errors)


def refresh_command_for_check(command: list[str]) -> list[str] | None:
    if "--check" not in command:
        return None
    return [arg for arg in command if arg != "--check"]


def _tool_summary_lines(data: dict[str, Any], labels: dict[str, str] | None = None) -> list[str]:
    label_map = labels or load_report_policy()["markdown"]["labels"]
    lines: list[str] = []
    status = data.get("status")
    if status:
        lines.append(f"- {label_map['toolReportStatus']}: `{status}`")
    counts = data.get("counts")
    if isinstance(counts, dict):
        count_parts = [f"{key}={value}" for key, value in counts.items() if isinstance(value, (int, float, str)) and not isinstance(value, bool)]
        if count_parts:
            lines.append(f"- {label_map['counts']}: `{', '.join(count_parts)}`")
    for key, label in (
        ("tool", label_map["tool"]),
        ("preset", label_map["preset"]),
        ("compileCommands", label_map["compileCommands"]),
    ):
        value = data.get(key)
        if value:
            lines.append(f"- {label}: `{value}`")
    for key, label in (
        ("toolDiscovery", label_map["toolDiscovery"]),
        ("cmakeDiscovery", label_map["cmakeDiscovery"]),
        ("ninjaDiscovery", label_map["ninjaDiscovery"]),
        ("cxxCompilerDiscovery", label_map["cxxCompilerDiscovery"]),
        ("linkerDiscovery", label_map["linkerDiscovery"]),
        ("rcDiscovery", label_map["resourceCompilerDiscovery"]),
        ("mtDiscovery", label_map["manifestToolDiscovery"]),
    ):
        discovery = data.get(key)
        if isinstance(discovery, dict):
            lines.append(
                f"- {label}: requested=`{discovery.get('requested')}` path=`{discovery.get('path')}` source=`{discovery.get('source')}`"
            )
    reasons = data.get("reasons")
    if reasons:
        lines.append(f"- {label_map['reasons']}: `{json.dumps(reasons)}`")
    setup = data.get("setup")
    if setup:
        lines.append(f"- {label_map['setup']}: `{json.dumps(setup)}`")
    library_discovery = data.get("libraryDiscovery")
    if isinstance(library_discovery, dict):
        lines.append(f"- {label_map['libraryDirs']}: `{json.dumps(library_discovery.get('libDirs', []))}`")
    return lines


def check_no_batch_locks(root: Path) -> dict[str, Any]:
    locks = sorted(str(path) for path in (root / "build").rglob(".scenario-batch.lock"))
    return {
        "name": "no leftover scenario batch locks",
        "status": "pass" if not locks else "fail",
        "locks": locks,
    }


def manifest_command_record(step: dict[str, Any]) -> dict[str, Any]:
    record = {
        "name": step.get("name"),
        "command": step.get("command"),
        "status": step.get("status"),
        "returncode": step.get("returncode"),
        "startedUtc": step.get("startedUtc"),
        "finishedUtc": step.get("finishedUtc"),
    }
    if step.get("stdoutJson") is not None:
        record["stdoutJson"] = step["stdoutJson"]
    return record


def command_has_args(command: Any, required_args: list[str]) -> bool:
    if not isinstance(command, list):
        return False
    cursor = 0
    for item in command:
        if cursor < len(required_args) and item == required_args[cursor]:
            cursor += 1
    return cursor == len(required_args)


def validate_manifest_counts(command: dict[str, Any], label: str) -> list[str]:
    stdout_json = command.get("stdoutJson")
    if not isinstance(stdout_json, dict):
        return [f"{label} is missing structured stdoutJson evidence"]
    if stdout_json.get("status") != "pass":
        return [f"{label} stdoutJson.status is not pass: {stdout_json.get('status')}"]
    counts = stdout_json.get("counts")
    if not isinstance(counts, dict):
        return [f"{label} stdoutJson.counts must be an object"]
    total = counts.get("total")
    passed = counts.get("passed")
    failed = counts.get("failed")
    errors: list[str] = []
    if not isinstance(total, int) or isinstance(total, bool) or total <= 0:
        errors.append(f"{label} stdoutJson.counts.total must be positive")
    if passed != total:
        errors.append(f"{label} stdoutJson.counts.passed must equal total")
    if failed != 0:
        errors.append(f"{label} stdoutJson.counts.failed must be 0")
    return errors


def validate_policy_digest_evidence(command: dict[str, Any], label: str) -> list[str]:
    stdout_json = command.get("stdoutJson")
    if not isinstance(stdout_json, dict):
        return [f"{label} is missing structured stdoutJson evidence"]
    errors: list[str] = []
    if stdout_json.get("status") != "pass":
        errors.append(f"{label} stdoutJson.status is not pass: {stdout_json.get('status')}")
    if stdout_json.get("checked") != "policyDigest":
        errors.append(f"{label} stdoutJson.checked must be policyDigest")
    rows = stdout_json.get("rows")
    if not isinstance(rows, int) or isinstance(rows, bool) or rows <= 0:
        errors.append(f"{label} stdoutJson.rows must be positive")
    digest = stdout_json.get("rowsDigest")
    if not isinstance(digest, str) or len(digest) != 64:
        errors.append(f"{label} stdoutJson.rowsDigest must be a sha256 hex string")
    provenance = stdout_json.get("rowsDigestProvenance")
    if not isinstance(provenance, dict):
        errors.append(f"{label} stdoutJson.rowsDigestProvenance must be an object")
        return errors
    if provenance.get("algorithm") != "sha256":
        errors.append(f"{label} stdoutJson.rowsDigestProvenance.algorithm must be sha256")
    if provenance.get("digestSource") != "validatorGatePolicy.rows":
        errors.append(f"{label} stdoutJson.rowsDigestProvenance.digestSource must be validatorGatePolicy.rows")
    if provenance.get("rowCount") != rows:
        errors.append(f"{label} stdoutJson.rowsDigestProvenance.rowCount must equal stdoutJson.rows")
    canonicalization = provenance.get("canonicalization")
    if not isinstance(canonicalization, str) or not canonicalization:
        errors.append(f"{label} stdoutJson.rowsDigestProvenance.canonicalization must be present")
    return errors


def phase9_policy_digest_contract_evidence(commands: list[dict[str, Any]]) -> dict[str, Any]:
    matches = [command for command in commands if command_has_args(command.get("command"), PHASE9_POLICY_DIGEST_COMMAND_ARGS)]
    if not matches:
        return {
            "command": PHASE9_POLICY_DIGEST_COMMAND,
            "commandPresent": False,
            "status": "missing",
            "checked": "unknown",
            "rows": 0,
            "rowsDigest": "",
            "rowsDigestProvenance": {
                "algorithm": "unknown",
                "canonicalization": "unknown",
                "digestSource": "unknown",
                "rowCount": 0,
            },
        }
    command = matches[0]
    stdout_json = command.get("stdoutJson") if isinstance(command.get("stdoutJson"), dict) else {}
    provenance = stdout_json.get("rowsDigestProvenance") if isinstance(stdout_json.get("rowsDigestProvenance"), dict) else {}
    row_count = provenance.get("rowCount")
    return {
        "command": PHASE9_POLICY_DIGEST_COMMAND,
        "commandPresent": True,
        "status": command.get("status", "unknown"),
        "checked": stdout_json.get("checked", "unknown"),
        "rows": stdout_json.get("rows", 0),
        "rowsDigest": stdout_json.get("rowsDigest", ""),
        "rowsDigestProvenance": {
            "algorithm": provenance.get("algorithm", "unknown"),
            "canonicalization": provenance.get("canonicalization", "unknown"),
            "digestSource": provenance.get("digestSource", "unknown"),
            "rowCount": row_count if isinstance(row_count, int) and not isinstance(row_count, bool) else 0,
        },
    }


def schema_ref_inventory_contract_evidence(commands: list[dict[str, Any]]) -> dict[str, Any]:
    matches = [command for command in commands if command_has_args(command.get("command"), SCHEMA_REF_INVENTORY_COMMAND_ARGS)]
    if not matches:
        return {
            "command": SCHEMA_REF_INVENTORY_COMMAND,
            "commandPresent": False,
            "status": "missing",
            "checked": "unknown",
            "schemas": [],
            "refCount": 0,
            "documentation": "",
            "errors": [],
        }
    command = matches[0]
    stdout_json = command.get("stdoutJson") if isinstance(command.get("stdoutJson"), dict) else {}
    schemas = stdout_json.get("schemas")
    errors = stdout_json.get("errors")
    return {
        "command": SCHEMA_REF_INVENTORY_COMMAND,
        "commandPresent": True,
        "status": command.get("status", "unknown"),
        "checked": stdout_json.get("checked", "unknown"),
        "schemas": schemas if isinstance(schemas, list) and all(isinstance(item, str) for item in schemas) else [],
        "refCount": stdout_json.get("refCount", 0),
        "documentation": stdout_json.get("documentation", ""),
        "errors": errors if isinstance(errors, list) and all(isinstance(item, str) for item in errors) else [],
    }


def contract_fixture_schema_contract_evidence(commands: list[dict[str, Any]]) -> dict[str, Any]:
    matches = [command for command in commands if command_has_args(command.get("command"), CONTRACT_FIXTURE_SCHEMA_COMMAND_ARGS)]
    if not matches:
        return {
            "command": CONTRACT_FIXTURE_SCHEMA_COMMAND,
            "commandPresent": False,
            "status": "missing",
            "checked": "unknown",
            "fixture": "",
            "schema": "",
            "errors": [],
        }
    command = matches[0]
    stdout_json = command.get("stdoutJson") if isinstance(command.get("stdoutJson"), dict) else {}
    errors = stdout_json.get("errors")
    return {
        "command": CONTRACT_FIXTURE_SCHEMA_COMMAND,
        "commandPresent": True,
        "status": command.get("status", "unknown"),
        "checked": stdout_json.get("checked", "unknown"),
        "fixture": stdout_json.get("fixture", ""),
        "schema": stdout_json.get("schema", ""),
        "errors": errors if isinstance(errors, list) and all(isinstance(item, str) for item in errors) else [],
    }


def validate_contract_fixture_schema_evidence(command: dict[str, Any], label: str) -> list[str]:
    stdout_json = command.get("stdoutJson")
    if not isinstance(stdout_json, dict):
        return [f"{label} is missing structured stdoutJson evidence"]
    errors: list[str] = []
    if stdout_json.get("status") != "pass":
        errors.append(f"{label} stdoutJson.status is not pass: {stdout_json.get('status')}")
    if stdout_json.get("checked") != "qualityGateContractEvidenceFixture":
        errors.append(f"{label} stdoutJson.checked must be qualityGateContractEvidenceFixture")
    fixture = stdout_json.get("fixture")
    if not isinstance(fixture, str) or not fixture:
        errors.append(f"{label} stdoutJson.fixture must be present")
    schema = stdout_json.get("schema")
    if not isinstance(schema, str) or not schema:
        errors.append(f"{label} stdoutJson.schema must be present")
    fixture_errors = stdout_json.get("errors")
    if fixture_errors != []:
        errors.append(f"{label} stdoutJson.errors must be empty: {fixture_errors}")
    return errors


def validate_schema_ref_inventory_evidence(command: dict[str, Any], label: str) -> list[str]:
    stdout_json = command.get("stdoutJson")
    if not isinstance(stdout_json, dict):
        return [f"{label} is missing structured stdoutJson evidence"]
    errors: list[str] = []
    if stdout_json.get("status") != "pass":
        errors.append(f"{label} stdoutJson.status is not pass: {stdout_json.get('status')}")
    if stdout_json.get("checked") != "schemaRefs":
        errors.append(f"{label} stdoutJson.checked must be schemaRefs")
    schemas = stdout_json.get("schemas")
    if not isinstance(schemas, list) or not schemas or not all(isinstance(item, str) and item for item in schemas):
        errors.append(f"{label} stdoutJson.schemas must be a non-empty string array")
    ref_count = stdout_json.get("refCount")
    if not isinstance(ref_count, int) or isinstance(ref_count, bool) or ref_count <= 0:
        errors.append(f"{label} stdoutJson.refCount must be positive")
    documentation = stdout_json.get("documentation")
    if not isinstance(documentation, str) or not documentation:
        errors.append(f"{label} stdoutJson.documentation must be present")
    ref_errors = stdout_json.get("errors")
    if ref_errors != []:
        errors.append(f"{label} stdoutJson.errors must be empty: {ref_errors}")
    return errors


def validate_contract_evidence_summary(manifest: dict[str, Any], policy_command: dict[str, Any]) -> list[str]:
    evidence = manifest.get("contractEvidence")
    if not isinstance(evidence, dict):
        return ["quality gate manifest contractEvidence must be an object"]
    phase9 = evidence.get("phase9PolicyDigest")
    if not isinstance(phase9, dict):
        return ["quality gate manifest contractEvidence.phase9PolicyDigest must be an object"]
    expected = phase9_policy_digest_contract_evidence([policy_command])
    errors: list[str] = []
    for key in ("command", "commandPresent", "status", "checked", "rows", "rowsDigest"):
        if phase9.get(key) != expected.get(key):
            errors.append(f"quality gate manifest phase9PolicyDigest.{key} must be {expected.get(key)}: {phase9.get(key)}")
    expected_provenance = expected.get("rowsDigestProvenance")
    actual_provenance = phase9.get("rowsDigestProvenance")
    if actual_provenance != expected_provenance:
        errors.append(f"quality gate manifest phase9PolicyDigest.rowsDigestProvenance must be {expected_provenance}: {actual_provenance}")
    return errors


def validate_schema_ref_contract_evidence_summary(manifest: dict[str, Any], schema_ref_command: dict[str, Any]) -> list[str]:
    evidence = manifest.get("contractEvidence")
    if not isinstance(evidence, dict):
        return ["quality gate manifest contractEvidence must be an object"]
    schema_refs = evidence.get("schemaRefInventory")
    if not isinstance(schema_refs, dict):
        return ["quality gate manifest contractEvidence.schemaRefInventory must be an object"]
    expected = schema_ref_inventory_contract_evidence([schema_ref_command])
    errors: list[str] = []
    for key in ("command", "commandPresent", "status", "checked", "schemas", "refCount", "documentation", "errors"):
        if schema_refs.get(key) != expected.get(key):
            errors.append(f"quality gate manifest schemaRefInventory.{key} must be {expected.get(key)}: {schema_refs.get(key)}")
    return errors


def validate_contract_fixture_schema_summary(manifest: dict[str, Any], fixture_command: dict[str, Any]) -> list[str]:
    evidence = manifest.get("contractEvidence")
    if not isinstance(evidence, dict):
        return ["quality gate manifest contractEvidence must be an object"]
    fixture_schema = evidence.get("contractFixtureSchema")
    if not isinstance(fixture_schema, dict):
        return ["quality gate manifest contractEvidence.contractFixtureSchema must be an object"]
    expected = contract_fixture_schema_contract_evidence([fixture_command])
    errors: list[str] = []
    for key in ("command", "commandPresent", "status", "checked", "fixture", "schema", "errors"):
        if fixture_schema.get(key) != expected.get(key):
            errors.append(f"quality gate manifest contractFixtureSchema.{key} must be {expected.get(key)}: {fixture_schema.get(key)}")
    return errors


def validate_run_manifest_contract(manifest: dict[str, Any]) -> list[str]:
    if manifest.get("status") == "planned":
        return []
    commands = manifest.get("commands")
    if not isinstance(commands, list):
        return ["quality gate manifest commands must be a list"]
    required = [
        ("scenario suite validation", ["tools/run_scenarios.py", "--validate-suites"]),
        ("normal scenario validation", ["tools/run_scenarios.py", "--suite", "normal", "--validate-only"]),
    ]
    errors: list[str] = []
    for label, args in required:
        matches = [command for command in commands if command_has_args(command.get("command"), args)]
        if not matches:
            errors.append(f"missing {label} command evidence")
            continue
        errors.extend(validate_manifest_counts(matches[0], label))
    policy_matches = [command for command in commands if command_has_args(command.get("command"), PHASE9_POLICY_DIGEST_COMMAND_ARGS)]
    if not policy_matches:
        errors.append("missing Phase 9 policy digest command evidence")
    else:
        errors.extend(validate_policy_digest_evidence(policy_matches[0], "Phase 9 policy digest"))
        errors.extend(validate_contract_evidence_summary(manifest, policy_matches[0]))
    schema_ref_matches = [command for command in commands if command_has_args(command.get("command"), SCHEMA_REF_INVENTORY_COMMAND_ARGS)]
    if not schema_ref_matches:
        errors.append("missing schema-ref inventory command evidence")
    else:
        errors.extend(validate_schema_ref_inventory_evidence(schema_ref_matches[0], "schema-ref inventory"))
        errors.extend(validate_schema_ref_contract_evidence_summary(manifest, schema_ref_matches[0]))
    fixture_matches = [command for command in commands if command_has_args(command.get("command"), CONTRACT_FIXTURE_SCHEMA_COMMAND_ARGS)]
    if not fixture_matches:
        errors.append("missing contract fixture schema command evidence")
    else:
        errors.extend(validate_contract_fixture_schema_evidence(fixture_matches[0], "contract fixture schema"))
        errors.extend(validate_contract_fixture_schema_summary(manifest, fixture_matches[0]))
    return errors


def contract_evidence_from_report(report: dict[str, Any]) -> dict[str, Any]:
    manifest = report.get("runManifest")
    if isinstance(manifest, dict):
        evidence = manifest.get("contractEvidence")
        if isinstance(evidence, dict):
            return evidence
    evidence = report.get("contractEvidence")
    if isinstance(evidence, dict):
        return evidence
    steps = report.get("steps")
    command_records = [manifest_command_record(step) for step in steps] if isinstance(steps, list) else []
    return {
        "phase9PolicyDigest": phase9_policy_digest_contract_evidence(command_records),
        "schemaRefInventory": schema_ref_inventory_contract_evidence(command_records),
    }


def artifact_validation_record(root: Path, report: dict[str, Any], manifest_errors: list[str] | None = None) -> dict[str, Any]:
    errors = manifest_errors or []
    status = "pass" if report.get("status") == "pass" and not errors else "fail"
    if report.get("status") == "planned":
        status = "planned"
    return {
        "status": status,
        "command": [
            "python",
            "tools/check_report_contract.py",
            "--quality-gate-report",
            repo_relative(root, Path(report["artifacts"]["jsonReport"])),
            "--quality-gate-manifest",
            repo_relative(root, Path(report["artifacts"]["runManifest"])),
        ],
        "runManifestContract": {
            "status": "pass" if not errors else "fail",
            "errors": errors,
        },
    }


def generate_inventory_family_audit(root: Path, preset: str) -> list[str]:
    proc = subprocess.run(
        [
            sys.executable,
            "tools/generate_quality_gate_inventory_audit.py",
            "--preset",
            preset,
        ],
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode == 0:
        return []
    return [
        "quality gate inventory-family audit generation failed",
        *tail_lines(proc.stdout, 12),
        *tail_lines(proc.stderr, 12),
    ]


def contract_gate_quality_steps(root: Path, python: str) -> list[dict[str, Any]]:
    requirements_root = root
    if not (requirements_root / CONTRACT_GATE_STEP_REQUIREMENTS_PATH).is_file():
        requirements_root = repo_root()
    return [
        {"kind": "command", "command": [python, *requirement["command"]]}
        for requirement in load_contract_gate_step_requirements(requirements_root)
        if requirement.get("requiredInQualityGate") is True
    ]


def command_inventory_quality_steps(
    rows: list[dict[str, Any]],
    *,
    python: str,
    preset: str | None = None,
    stage: str | None = None,
    resolve_tokens: bool = False,
) -> list[dict[str, Any]]:
    steps: list[dict[str, Any]] = []
    for row in rows:
        if row.get("requiredInQualityGate") is not True:
            continue
        if stage is not None and row.get("stage") != stage:
            continue
        command = row["command"]
        projected_command = resolve_quality_gate_command(command, python=python, preset=preset or "") if resolve_tokens else [python, *command]
        step: dict[str, Any] = {
            "kind": "command",
            "command": projected_command,
        }
        if "expectedReturncodes" in row:
            step["expectedReturncodes"] = set(row["expectedReturncodes"])
        if "note" in row:
            step["note"] = row["note"]
        steps.append(step)
    return steps


def core_inventory_quality_steps(root: Path, python: str, preset: str, stage: str) -> list[dict[str, Any]]:
    inventory_root = inventory_root_for(root, CORE_COMMAND_INVENTORY_PATH)
    return command_inventory_quality_steps(
        load_core_command_inventory(inventory_root),
        python=python,
        preset=preset,
        stage=stage,
        resolve_tokens=True,
    )


def render_graph_inventory_quality_steps(root: Path, python: str) -> list[dict[str, Any]]:
    inventory_root = inventory_root_for(root, RENDER_GRAPH_COMMAND_INVENTORY_PATH)
    return command_inventory_quality_steps(load_render_graph_command_inventory(inventory_root), python=python)


def screenshot_smoke_inventory_quality_steps(root: Path, python: str) -> list[dict[str, Any]]:
    inventory_root = inventory_root_for(root, SCREENSHOT_SMOKE_COMMAND_INVENTORY_PATH)
    return command_inventory_quality_steps(load_screenshot_smoke_command_inventory(inventory_root), python=python)


def quality_steps(root: Path, preset: str) -> list[dict[str, Any]]:
    python = sys.executable
    return [
        *core_inventory_quality_steps(root, python, preset, "preRenderGraph"),
        *render_graph_inventory_quality_steps(root, python),
        *screenshot_smoke_inventory_quality_steps(root, python),
        *core_inventory_quality_steps(root, python, preset, "preContract"),
        *contract_gate_quality_steps(root, python),
        *core_inventory_quality_steps(root, python, preset, "postContract"),
        {"kind": "check", "name": "batch-locks", "runner": lambda: check_no_batch_locks(root)},
    ]


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    markdown_policy = load_report_policy()["markdown"]
    sections = markdown_policy["sections"]
    labels = markdown_policy["labels"]
    evidence_sections = markdown_policy["contractEvidenceSections"]
    lines = [
        f"# {markdown_policy['title']}",
        "",
        f"- {labels['status']}: `{report['status']}`",
        f"- {labels['preset']}: `{report['preset']}`",
        f"- {labels['startedUtc']}: `{report['startedUtc']}`",
        f"- {labels['finishedUtc']}: `{report['finishedUtc']}`",
        f"- {labels['durationSeconds']}: `{report['durationSeconds']}`",
        "",
        f"## {sections['artifactValidation']}",
        "",
    ]
    artifact_validation = report.get("artifactValidation")
    if isinstance(artifact_validation, dict):
        lines.append(f"- {labels['status']}: `{artifact_validation.get('status')}`")
        command = artifact_validation.get("command")
        if isinstance(command, list):
            lines.append(f"- {labels['reproCommand']}: `{' '.join(command)}`")
        manifest_contract = artifact_validation.get("runManifestContract")
        if isinstance(manifest_contract, dict):
            lines.append(f"- {labels['runManifestContract']}: `{manifest_contract.get('status')}`")
            for error in manifest_contract.get("errors", []):
                lines.append(f"- {labels['contractError']}: `{error}`")
        inventory_audit = report.get("artifacts", {}).get("inventoryAudit")
        if inventory_audit:
            lines.append(f"- {labels['inventoryFamilyAudit']}: `{inventory_audit}`")
        lines.append("")
    contract_evidence = contract_evidence_from_report(report)
    phase9_policy_digest = contract_evidence.get("phase9PolicyDigest")
    if isinstance(phase9_policy_digest, dict):
        provenance = phase9_policy_digest.get("rowsDigestProvenance")
        provenance = provenance if isinstance(provenance, dict) else {}
        lines.extend([
            f"## {sections['contractEvidence']}",
            "",
            f"### `{evidence_sections['phase9PolicyDigest']}`",
            "",
            f"- {labels['command']}: `{phase9_policy_digest.get('command')}`",
            f"- {labels['commandPresent']}: `{phase9_policy_digest.get('commandPresent')}`",
            f"- {labels['status']}: `{phase9_policy_digest.get('status')}`",
            f"- {labels['checked']}: `{phase9_policy_digest.get('checked')}`",
            f"- {labels['rows']}: `{phase9_policy_digest.get('rows')}`",
            f"- {labels['rowsDigest']}: `{phase9_policy_digest.get('rowsDigest')}`",
            f"- {labels['digestProvenance']}: `algorithm={provenance.get('algorithm')} source={provenance.get('digestSource')} rowCount={provenance.get('rowCount')}`",
            "",
        ])
    schema_ref_inventory = contract_evidence.get("schemaRefInventory")
    if isinstance(schema_ref_inventory, dict):
        lines.extend([
            f"### `{evidence_sections['schemaRefInventory']}`",
            "",
            f"- {labels['command']}: `{schema_ref_inventory.get('command')}`",
            f"- {labels['commandPresent']}: `{schema_ref_inventory.get('commandPresent')}`",
            f"- {labels['status']}: `{schema_ref_inventory.get('status')}`",
            f"- {labels['checked']}: `{schema_ref_inventory.get('checked')}`",
            f"- {labels['refCount']}: `{schema_ref_inventory.get('refCount')}`",
            f"- {labels['documentation']}: `{schema_ref_inventory.get('documentation')}`",
            f"- {labels['schemas']}: `{json.dumps(schema_ref_inventory.get('schemas', []))}`",
            f"- {labels['errors']}: `{json.dumps(schema_ref_inventory.get('errors', []))}`",
            "",
        ])
    contract_fixture_schema = contract_evidence.get("contractFixtureSchema")
    if isinstance(contract_fixture_schema, dict):
        lines.extend([
            f"### `{evidence_sections['contractFixtureSchema']}`",
            "",
            f"- {labels['command']}: `{contract_fixture_schema.get('command')}`",
            f"- {labels['commandPresent']}: `{contract_fixture_schema.get('commandPresent')}`",
            f"- {labels['status']}: `{contract_fixture_schema.get('status')}`",
            f"- {labels['checked']}: `{contract_fixture_schema.get('checked')}`",
            f"- {labels['fixture']}: `{contract_fixture_schema.get('fixture')}`",
            f"- {labels['schema']}: `{contract_fixture_schema.get('schema')}`",
            f"- {labels['errors']}: `{json.dumps(contract_fixture_schema.get('errors', []))}`",
            "",
        ])
    lines.extend([
        f"## {sections['steps']}",
        "",
    ])
    if report.get("runManifestContractErrors"):
        lines.extend([f"## {sections['runManifestContract']}", ""])
        for error in report["runManifestContractErrors"]:
            lines.append(f"- `{error}`")
        lines.append("")
    for index, step in enumerate(report["steps"], start=1):
        lines.append(f"### {index}. {step['name']}")
        lines.append("")
        lines.append(f"- {labels['status']}: `{step['status']}`")
        if "returncode" in step:
            lines.append(f"- {labels['returnCode']}: `{step['returncode']}` expected=`{step.get('expectedReturncodes')}`")
        if step.get("note"):
            lines.append(f"- {labels['note']}: {step['note']}")
        if step.get("errors"):
            lines.append(f"- {labels['errors']}: `{json.dumps(step['errors'])}`")
        if step.get("locks"):
            lines.append(f"- {labels['locks']}: `{json.dumps(step['locks'])}`")
        stdout_json = step.get("stdoutJson")
        if isinstance(stdout_json, dict):
                summary_lines = _tool_summary_lines(stdout_json, labels)
                if summary_lines:
                    lines.extend(["", labels["parsedToolReport"], ""])
                lines.extend(summary_lines)
        stdout_tail = step.get("stdoutTail") or []
        stderr_tail = step.get("stderrTail") or []
        if stdout_tail:
            lines.extend(["", labels["stdoutTail"], ""])
            lines.extend(f"- `{line}`" for line in stdout_tail[-12:])
        if stderr_tail:
            lines.extend(["", labels["stderrTail"], ""])
            lines.extend(f"- `{line}`" for line in stderr_tail[-12:])
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_run_manifest(path: Path, report: dict[str, Any], root: Path) -> dict[str, Any]:
    artifact_paths = [
        Path(report["artifacts"]["jsonReport"]),
        Path(report["artifacts"]["markdownReport"]),
    ]
    inventory_audit = report["artifacts"].get("inventoryAudit")
    if inventory_audit:
        artifact_paths.append(Path(inventory_audit))
    artifacts: list[dict[str, Any]] = []
    hashes: dict[str, str] = {}
    for artifact in artifact_paths:
        artifact_key = repo_relative(root, artifact)
        artifact_record = {"path": artifact_key}
        if artifact.exists():
            digest = _sha256(artifact)
            artifact_record["sha256"] = digest
            hashes[artifact_key] = digest
        artifacts.append(artifact_record)
    manifest = {
        "$schema": "schemas/qa/quality-gate-run-manifest.schema.json",
        "runId": report["runId"],
        "sessionId": report["runId"],
        "correlationId": report["runId"],
        "startedUtc": report["startedUtc"],
        "finishedUtc": report["finishedUtc"],
        "status": report["status"],
        "preset": report["preset"],
        "environment": report["environment"],
        "commands": [manifest_command_record(step) for step in report["steps"]],
        "artifacts": artifacts,
        "hashes": hashes,
        "contractEvidence": {
            "phase9PolicyDigest": phase9_policy_digest_contract_evidence([manifest_command_record(step) for step in report["steps"]]),
            "schemaRefInventory": schema_ref_inventory_contract_evidence([manifest_command_record(step) for step in report["steps"]]),
            "contractFixtureSchema": contract_fixture_schema_contract_evidence([manifest_command_record(step) for step in report["steps"]]),
        },
        "linkedFindings": linked_findings(root),
        "summary": {
            "steps": len(report["steps"]),
            "failedSteps": [step.get("name") for step in report["steps"] if step.get("status") == "fail"],
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def run_quality_gate(root: Path, preset: str, out_dir: Path, dry_run: bool = False) -> dict[str, Any]:
    started = dt.datetime.now(dt.UTC)
    run_id = f"qg-{started.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    out_dir.mkdir(parents=True, exist_ok=True)
    steps: list[dict[str, Any]] = []
    report_policy = load_report_policy(root)
    artifacts = report_artifact_paths(root, out_dir, report_policy)

    configured_steps = quality_steps(root, preset)
    active_gate_env = {
        "VULKAN_SAMPLE_QUALITY_GATE_ACTIVE": "1",
        "VULKAN_SAMPLE_QUALITY_GATE_EXPECTED_STEPS": str(len(configured_steps)),
        "VULKAN_SAMPLE_QUALITY_GATE_RUN_ID": run_id,
    }

    for step in configured_steps:
        if dry_run:
            steps.append({
                "name": step.get("name") or compact_command(step["command"]),
                "kind": step["kind"],
                "command": step.get("command"),
                "status": "planned",
                "note": step.get("note", ""),
            })
            continue
        if step["kind"] == "check":
            result = step["runner"]()
        else:
            result = run_process(step["command"], root, step.get("expectedReturncodes"), env=active_gate_env)
            refresh_command = refresh_command_for_check(step["command"]) if stale_generated_artifact_failure(result) else None
            if refresh_command:
                refresh_result = run_process(refresh_command, root, step.get("expectedReturncodes"), env=active_gate_env)
                result["staleArtifactRefresh"] = refresh_result
                if refresh_result["status"] == "pass":
                    result = run_process(step["command"], root, step.get("expectedReturncodes"), env=active_gate_env)
                    result["staleArtifactRefresh"] = refresh_result
            if step.get("note"):
                result["note"] = step["note"]
        steps.append(result)
        if result["status"] != "pass":
            break

    finished = dt.datetime.now(dt.UTC)
    report = {
        "$schema": "schemas/qa/quality-gate-report.schema.json",
        "runId": run_id,
        "status": "planned" if dry_run else ("pass" if all(step["status"] == "pass" for step in steps) else "fail"),
        "preset": preset,
        "startedUtc": started.isoformat(),
        "finishedUtc": finished.isoformat(),
        "durationSeconds": round((finished - started).total_seconds(), 3),
        "environment": collect_environment(),
        "steps": steps,
        "artifacts": artifacts,
    }
    inventory_audit_errors = generate_inventory_family_audit(root, preset)
    if inventory_audit_errors:
        report["status"] = "fail"
        report["inventoryAuditErrors"] = inventory_audit_errors
    report["contractEvidence"] = contract_evidence_from_report(report)
    report["artifactValidation"] = artifact_validation_record(root, report, inventory_audit_errors)
    json_path = Path(artifacts["jsonReport"])
    markdown_path = Path(artifacts["markdownReport"])
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown_report(markdown_path, report)
    try:
        manifest = write_run_manifest(Path(artifacts["runManifest"]), report, root)
        report["contractEvidence"] = manifest["contractEvidence"]
        manifest_errors = validate_run_manifest_contract(manifest)
        report["artifactValidation"] = artifact_validation_record(root, report, manifest_errors)
        if manifest_errors:
            report["status"] = "fail"
            report["runManifestContractErrors"] = manifest_errors
            report["artifactValidation"] = artifact_validation_record(root, report, manifest_errors)
            json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            write_markdown_report(markdown_path, report)
            manifest = write_run_manifest(Path(artifacts["runManifest"]), report, root)
            report["contractEvidence"] = manifest["contractEvidence"]
        else:
            json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
            write_markdown_report(markdown_path, report)
            manifest = write_run_manifest(Path(artifacts["runManifest"]), report, root)
            report["contractEvidence"] = manifest["contractEvidence"]
        report["runManifest"] = manifest
    except Exception as exc:
        report["status"] = "fail"
        report["runManifestError"] = str(exc)
        report["artifactValidation"] = artifact_validation_record(root, report, [str(exc)])
        json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        write_markdown_report(markdown_path, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", default="vs2022-debug")
    parser.add_argument("--out-dir", type=Path, default=Path("build") / "quality-gate")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = repo_root()
    out_dir = args.out_dir if args.out_dir.is_absolute() else root / args.out_dir
    report = run_quality_gate(root, args.preset, out_dir, dry_run=args.dry_run)
    print(json.dumps(quality_gate_summary_payload(report), indent=2))
    return 0 if report["status"] in {"pass", "planned"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
