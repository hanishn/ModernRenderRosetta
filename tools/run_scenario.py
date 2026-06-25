#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any


SEVERITY_RANK = {
    "Trace": 0,
    "Debug": 1,
    "Info": 2,
    "Warn": 3,
    "Error": 4,
    "Fatal": 5,
}

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_TUNING = json.loads((ROOT / "data" / "runtime-tuning.json").read_text(encoding="utf-8"))
RENDER_GRAPH_BOOTSTRAP = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
ASYNC_MEASURED_DEFAULTS = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-measured-defaults.json").read_text(encoding="utf-8")
)
ASYNC_DEVICE_IDENTITY_CAPTURE = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8")
)
ASYNC_TIMING_EVIDENCE_CAPTURE = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8")
)
ASYNC_TIMING_SAMPLE_EXPORT_CONTRACT = json.loads(
    (ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8")
)
ASYNC_MEASUREMENT_INGESTION_CONTRACT = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-measurement-ingestion-contract.json").read_text(encoding="utf-8")
)
ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST_PATH = (
    ROOT / "build" / "async-measurement-ingestion" / "artifact-manifest.json"
)
ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST = (
    json.loads(ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST_PATH.read_text(encoding="utf-8"))
    if ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST_PATH.exists()
    else None
)
ASYNC_READINESS_SUMMARY = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.json").read_text(encoding="utf-8")
)
ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.json").read_text(encoding="utf-8")
)
ASYNC_SCHEDULER_CORE_CONTRACT = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.json").read_text(encoding="utf-8")
)
ASYNC_BACKEND_ACTIVATION_MATRIX = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.json").read_text(encoding="utf-8")
)
ASYNC_ACTIVATION_TRANSITION_CHECKLIST = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-activation-transition-checklist.json").read_text(encoding="utf-8")
)
ASYNC_ACTIVATION_DEPENDENCY_GRAPH = json.loads(
    (ROOT / "docs" / "render-graph" / "bootstrap-async-activation-dependency-graph.json").read_text(encoding="utf-8")
)

ALLOWED_TOP_LEVEL_KEYS = {"name", "feature", "description", "preset", "render", "inputs", "expectations", "log", "report", "appArgs"}
SCENARIO_RENDER_OPTIONS = RUNTIME_TUNING["scenarioRenderOptions"]
SCENARIO_RENDER_OPTION_BY_KEY = {option["key"]: option for option in SCENARIO_RENDER_OPTIONS}
ALLOWED_RENDER_KEYS = set(SCENARIO_RENDER_OPTION_BY_KEY)
RENDER_KEYS_BY_TYPE = {
    option_type: {option["key"] for option in SCENARIO_RENDER_OPTIONS if option["type"] == option_type}
    for option_type in {option["type"] for option in SCENARIO_RENDER_OPTIONS}
}
SCENARIO_RENDER_FORWARDING = [
    (option["key"], option["verifierOption"], option["type"])
    for option in SCENARIO_RENDER_OPTIONS
    if "verifierOption" in option and option["key"] not in {"scene", "frames", "width", "height"}
]
ALLOWED_SCENES = set(RUNTIME_TUNING["scenes"])
ALLOWED_RENDER_MODES = {"headless-gpu", "gpu"}
ALLOWED_SHADER_MODES = set(RUNTIME_TUNING["renderModes"])
ALLOWED_VIEWS = {preset["name"] for preset in RUNTIME_TUNING["viewPresets"]}
ALLOWED_STATS_HUD_PROFILES = {profile["name"] for profile in RUNTIME_TUNING["statsHud"]["profiles"]}
ALLOWED_SCRIPTED_KEYS = {
    alias
    for binding in RUNTIME_TUNING["inputBindings"]
    for alias in [binding["key"], *binding.get("aliases", [])]
}
RENDER_GRAPH_FRAME_GRAPH_MAPPINGS = RENDER_GRAPH_BOOTSTRAP.get("runtimeMappings", {}).get("frameGraphPasses", [])
REQUIRED_RENDER_GRAPH_CONTRACTS = [{
    "frameGraphPass": mapping["frameGraphPass"],
    "renderGraphPass": mapping["renderGraphPass"],
    "renderGraphMapped": True,
} for mapping in RENDER_GRAPH_FRAME_GRAPH_MAPPINGS]
REQUIRED_ASYNC_SCHEDULER_CONTRACT = {
    **ASYNC_MEASURED_DEFAULTS["candidateDefaults"][0],
    "requiresDeviceTruthTable": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["deviceTruthTable"],
    "requiresGpuTiming": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["gpuTiming"],
    "requiresCpuTiming": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["cpuTiming"],
    "regressionWindow": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["regressionWindow"],
}
REQUIRED_ASYNC_IDENTITY_CAPTURE_BACKENDS = [row["backend"] for row in ASYNC_DEVICE_IDENTITY_CAPTURE["backendRows"]]
REQUIRED_ASYNC_IDENTITY_CAPTURE_CAPTURED_EVIDENCE = ASYNC_DEVICE_IDENTITY_CAPTURE["capturedEvidence"]
REQUIRED_ASYNC_IDENTITY_CAPTURE_DEFERRED_EVIDENCE = ASYNC_DEVICE_IDENTITY_CAPTURE["deferredEvidence"]
REQUIRED_ASYNC_TIMING_CAPTURE_BACKENDS = [row["backend"] for row in ASYNC_TIMING_EVIDENCE_CAPTURE["backendRows"]]
REQUIRED_ASYNC_TIMING_CAPTURE_PREREQUISITE_EVIDENCE = ASYNC_TIMING_EVIDENCE_CAPTURE["prerequisiteEvidence"]
REQUIRED_ASYNC_TIMING_CAPTURE_CAPTURED_EVIDENCE = ASYNC_TIMING_EVIDENCE_CAPTURE["capturedEvidence"]
REQUIRED_ASYNC_TIMING_SAMPLE_EXPORT_BACKENDS = [row["id"] for row in ASYNC_TIMING_SAMPLE_EXPORT_CONTRACT["backends"]]
REQUIRED_ASYNC_TIMING_SAMPLE_EXPORT_MANIFEST_FIELDS = ASYNC_TIMING_SAMPLE_EXPORT_CONTRACT["manifestContract"]["requiredFields"]
REQUIRED_ASYNC_MEASUREMENT_INGESTION_BACKENDS = [row["backend"] for row in ASYNC_MEASUREMENT_INGESTION_CONTRACT["backendRows"]]
REQUIRED_ASYNC_MEASUREMENT_INGESTION_GATES = ASYNC_MEASUREMENT_INGESTION_CONTRACT["requiredValidationGates"]
REQUIRED_ASYNC_READINESS_SUMMARY_BACKENDS = [row["backend"] for row in ASYNC_READINESS_SUMMARY["backendRows"]]
REQUIRED_ASYNC_SCHEDULER_ACTIVATION_BACKENDS = [
    row["backend"] for row in ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT["backendRows"]
]
REQUIRED_ASYNC_SCHEDULER_CORE_BACKENDS = [row["backend"] for row in ASYNC_SCHEDULER_CORE_CONTRACT["backendRows"]]
REQUIRED_ASYNC_ACTIVATION_TRANSITION_SECTION_IDS = [
    section["id"] for section in ASYNC_ACTIVATION_TRANSITION_CHECKLIST["sections"]
]
REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS = [
    {**item, "section": section["id"]}
    for section in ASYNC_ACTIVATION_TRANSITION_CHECKLIST["sections"]
    for item in section["items"]
]
REQUIRED_ASYNC_ACTIVATION_DEPENDENCY_ITEM_NODES = [
    f"checklist:{item['id']}" for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS
]
ALLOWED_LOG_KEYS = {"include", "exclude", "minSeverity"}
ALLOWED_EXPECTATION_KEYS = {"events", "negative", "artifacts"}
ALLOWED_EVENT_KEYS = {"category", "severity", "messageContains", "context", "fields"}
ALLOWED_NEGATIVE_KEYS = {"noSeverityAtOrAbove", "messageNotContains", "noCategoryOutside", "noCategoryMatching", "noValidationMessages"}
ALLOWED_REPORT_KEYS = {"lastEvents", "hints"}
ALLOWED_LOG_CONTEXT_KEYS = {
    "logFilter", "resource", "frame", "statsHud", "vulkan", "validation", "device", "memory", "input", "render", "camera", "light", "material", "animation", "screenshot", "lifecycle", "pipeline", "frameGraph", "renderGraphContract", "textureUpload", "bufferUpload", "descriptor", "oneTimeCommand", "shaderInterface", "frameResource", "swapchain", "swapchainCapabilities",
}
KNOWN_LOG_CATEGORIES = {
    "app.lifecycle",
    "renderer.device.adapter",
    "renderer.frame.metrics",
    "renderer.render_graph.contract",
    "renderer.stats.hud",
    "renderer.material.state",
    "renderer.resource.label",
    "renderer.resource.leak",
    "renderer.resource.lifecycle",
    "renderer.resource.memory",
    "renderer.validation.message",
    "renderer.validation.status",
}

SCENARIO_SCHEMA_DOC_PATH = Path("docs") / "scenario-schema.md"

SCENARIO_SCHEMA_SECTIONS = (
    ("Top-level keys", ALLOWED_TOP_LEVEL_KEYS),
    ("Render keys", ALLOWED_RENDER_KEYS),
    ("Render modes", ALLOWED_RENDER_MODES),
    ("Scenes", ALLOWED_SCENES),
    ("Shader render modes", ALLOWED_SHADER_MODES),
    ("Views", ALLOWED_VIEWS),
    ("Scripted input keys", ALLOWED_SCRIPTED_KEYS),
    ("Log keys", ALLOWED_LOG_KEYS),
    ("Expectation keys", ALLOWED_EXPECTATION_KEYS),
    ("Event expectation keys", ALLOWED_EVENT_KEYS),
    ("Negative expectation keys", ALLOWED_NEGATIVE_KEYS),
    ("Report keys", ALLOWED_REPORT_KEYS),
    ("Known log categories", KNOWN_LOG_CATEGORIES),
    ("Known log context blocks", ALLOWED_LOG_CONTEXT_KEYS),
)

SCENARIO_SCHEMA_NOTES = {
    "Top-level keys": "`render` is required. All other top-level keys are optional.",
    "Render keys": "`baseline` and artifact paths must be non-empty relative paths that stay inside the scenario output tree.",
    "Log keys": "`include` and `exclude` accept a string or list of strings. `minSeverity` accepts lowercase severity names.",
    "Negative expectation keys": "`noCategoryOutside` accepts a string or list. `noCategoryMatching` accepts a list and supports the same category glob style used by runtime filters, such as `renderer.validation.message` or `renderer.resource.*`.",
    "Known log categories": "Every JSONL event must use one of these categories. New categories should be added deliberately with tests and docs.",
    "Known log context blocks": "The log contract validator rejects unknown context blocks before expectation checks are treated as trustworthy.",
}

SCENARIO_SCHEMA_EXAMPLE = {
    "name": "visible textured cubes smoke",
    "feature": "Visible renderer smoke",
    "render": {
        "mode": "gpu",
        "scene": "textured-cubes",
        "frames": 12,
        "width": 960,
        "height": 640,
        "requireScreenshot": True,
        "renderMode": "lit",
        "view": "isometric",
        "baselineMaxChangedByteRatio": 0.01,
        "baselineMaxMeanByteDelta": 0.5,
    },
    "inputs": [{"frame": 4, "key": "P"}],
    "log": {"include": ["app.*", "renderer.*"], "minSeverity": "debug"},
    "expectations": {
        "events": [{
            "category": "renderer.device.adapter",
            "severity": "Info",
            "context": {"device": {"graphics": True, "present": True}},
        }],
        "negative": {
            "noSeverityAtOrAbove": ["Error", "Fatal"],
            "noCategoryMatching": ["renderer.validation.message"],
        },
        "artifacts": [{"path": "screenshot.ppm", "minBytes": 128}],
    },
    "report": {"lastEvents": 20, "hints": ["Read app.log before trusting return codes."]},
}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def markdown_code_list(values: set[str]) -> str:
    return ", ".join(f"`{value}`" for value in sorted(values))


def scenario_schema_reference() -> str:
    lines = [
        "# Scenario Schema Reference",
        "",
        "Generated from `tools/run_scenario.py`. Update this file with `python tools/write_scenario_schema.py` after changing scenario validation constants.",
        "",
        "The scenario runner treats structured logs as the diagnostic source of truth. Return codes can fail to tell the whole story; JSONL contract evidence is what the scenarios validate.",
        "",
    ]
    for title, values in SCENARIO_SCHEMA_SECTIONS:
        lines.extend([f"## {title}", ""])
        note = SCENARIO_SCHEMA_NOTES.get(title)
        if note:
            lines.extend([note, ""])
        lines.extend(["Allowed values:", "", markdown_code_list(values), ""])
    lines.extend([
        "## Field Type Rules",
        "",
        "- `render.frames`, `render.width`, and `render.height` must be positive integers.",
        "- `render.holdSeconds` must be a non-negative integer.",
        "- `render.requireScreenshot`, `render.requireFrameDiff`, and `render.skipLogMarkerChecks` must be booleans.",
        "- `render.lightDir`, `render.lightAmbient`, `render.lightDiffuse`, `render.materialTint`, `render.materialTextureMix`, `render.materialEmissive`, `render.cameraDistance`, `render.cameraFov`, `render.cameraYaw`, `render.cameraPitch`, `render.animationTime`, and `render.animationSpeed` must be strings or numbers.",
        "- `render.baselineMaxChangedByteRatio` and `render.baselineMaxMeanByteDelta` must be numbers.",
        "- `inputs[].frame` must be a positive integer and each input must include exactly one of `key` or `resize`.",
        "- `inputs[].resize` must use `WIDTHxHEIGHT` with positive integers.",
        "- `expectations.events[].severity` must be one of the canonical severities.",
        "- `expectations.events[].context.frameGraph` and `.pipeline` must include render graph mapping fields when they assert a data-defined frame graph pass.",
        "- `expectations.artifacts[].path` and `render.baseline` must stay inside the scenario output directory.",
        "- `expectations.artifacts[].jsonContains.contracts` must include the render graph mapping fields from `data/render-graph/bootstrap-graph.json` and async scheduler fallback fields from `docs/render-graph/bootstrap-async-measured-defaults.json` when it asserts screenshot contract metadata.",
        "",
        "## Minimal Example",
        "",
        "```json",
        json.dumps(SCENARIO_SCHEMA_EXAMPLE, indent=2),
        "```",
        "",
    ])
    return "\n".join(lines)


def scenario_slug(path: Path, scenario: dict[str, Any]) -> str:
    return str(scenario.get("name") or path.stem).replace(" ", "-").lower()


def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def is_non_negative_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def is_resize_spec(value: Any) -> bool:
    if not isinstance(value, str) or "x" not in value:
        return False
    width, height = value.split("x", 1)
    return width.isdigit() and height.isdigit() and int(width) > 0 and int(height) > 0


def validate_string_list(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        errors.append(f"{path} must be a list of non-empty strings")


def validate_artifact_path(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value:
        errors.append(f"{path} must be a non-empty relative path")
        return
    relative_path = Path(value)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        errors.append(f"{path} must stay inside the scenario output directory")


def render_graph_contract_subset_errors(json_contains: dict[str, Any], path: str) -> list[str]:
    contracts = json_contains.get("contracts")
    if contracts is None:
        return []
    if not isinstance(contracts, dict):
        return [f"{path}.contracts must be an object"]
    errors: list[str] = []
    for required in REQUIRED_RENDER_GRAPH_CONTRACTS:
        for field, expected in required.items():
            if contracts.get(field) != expected:
                errors.append(f"{path}.contracts.{field} must be {json.dumps(expected)}")
    async_scheduler = contracts.get("asyncScheduler")
    if not isinstance(async_scheduler, dict):
        errors.append(f"{path}.contracts.asyncScheduler must be an object")
    else:
        for field, expected in REQUIRED_ASYNC_SCHEDULER_CONTRACT.items():
            if async_scheduler.get(field) != expected:
                errors.append(f"{path}.contracts.asyncScheduler.{field} must be {json.dumps(expected)}")
    return errors


def render_graph_context_subset_errors(context: dict[str, Any], path: str) -> list[str]:
    errors: list[str] = []
    pipeline = context.get("pipeline")
    if isinstance(pipeline, dict):
        for required in REQUIRED_RENDER_GRAPH_CONTRACTS:
            if pipeline.get("frameGraphPass") == required["frameGraphPass"]:
                for field in ("renderGraphPass", "renderGraphMapped"):
                    if pipeline.get(field) != required[field]:
                        errors.append(f"{path}.pipeline.{field} must be {json.dumps(required[field])}")
    frame_graph = context.get("frameGraph")
    if isinstance(frame_graph, dict):
        for required in REQUIRED_RENDER_GRAPH_CONTRACTS:
            if frame_graph.get("pass") == required["frameGraphPass"]:
                for field in ("renderGraphPass", "renderGraphMapped"):
                    if frame_graph.get(field) != required[field]:
                        errors.append(f"{path}.frameGraph.{field} must be {json.dumps(required[field])}")
    return errors


def validate_scenario(scenario: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(scenario, dict):
        return ["scenario root must be a JSON object"]

    unknown_top = sorted(set(scenario) - ALLOWED_TOP_LEVEL_KEYS)
    if unknown_top:
        errors.append(f"unknown top-level keys: {unknown_top}")
    if "render" not in scenario:
        errors.append("missing required top-level key: render")
    if "name" in scenario and not isinstance(scenario["name"], str):
        errors.append("name must be a string")
    if "feature" in scenario and not isinstance(scenario["feature"], str):
        errors.append("feature must be a string")
    if "description" in scenario and not isinstance(scenario["description"], str):
        errors.append("description must be a string")
    if "preset" in scenario and not isinstance(scenario["preset"], str):
        errors.append("preset must be a string")
    if "appArgs" in scenario:
        validate_string_list(scenario["appArgs"], "appArgs", errors)

    render = scenario.get("render", {})
    if isinstance(render, dict):
        unknown_render = sorted(set(render) - ALLOWED_RENDER_KEYS)
        if unknown_render:
            errors.append(f"render has unknown keys: {unknown_render}")
        mode = render.get("mode", "headless-gpu")
        if mode not in ALLOWED_RENDER_MODES:
            errors.append(f"render.mode must be one of {sorted(ALLOWED_RENDER_MODES)}")
        scene = render.get("scene", "triangle")
        if scene not in ALLOWED_SCENES:
            errors.append(f"render.scene must be one of {sorted(ALLOWED_SCENES)}")
        for key in RENDER_KEYS_BY_TYPE.get("positive-int", set()):
            if key in render and not is_positive_int(render[key]):
                errors.append(f"render.{key} must be a positive integer")
        for key in RENDER_KEYS_BY_TYPE.get("non-negative-int", set()):
            if key in render and not is_non_negative_int(render[key]):
                errors.append(f"render.{key} must be a non-negative integer")
        for key in RENDER_KEYS_BY_TYPE.get("boolean", set()):
            if key in render and not isinstance(render[key], bool):
                errors.append(f"render.{key} must be a boolean")
        for key in RENDER_KEYS_BY_TYPE.get("shader-mode", set()):
            if key in render and render[key] not in ALLOWED_SHADER_MODES:
                errors.append(f"render.{key} must be one of {sorted(ALLOWED_SHADER_MODES)}")
        for key in RENDER_KEYS_BY_TYPE.get("view", set()):
            if key in render and render[key] not in ALLOWED_VIEWS:
                errors.append(f"render.{key} must be one of {sorted(ALLOWED_VIEWS)}")
        for key in RENDER_KEYS_BY_TYPE.get("stats-hud-profile", set()):
            if key in render and render[key] not in ALLOWED_STATS_HUD_PROFILES:
                errors.append(f"render.{key} must be one of {sorted(ALLOWED_STATS_HUD_PROFILES)}")
        for key in RENDER_KEYS_BY_TYPE.get("string-or-number", set()):
            if key in render and not isinstance(render[key], (str, int, float)):
                errors.append(f"render.{key} must be a string or number")
        for key in RENDER_KEYS_BY_TYPE.get("artifact-path", set()):
            if key in render:
                validate_artifact_path(render[key], f"render.{key}", errors)
        for key in RENDER_KEYS_BY_TYPE.get("number", set()):
            if key in render and not isinstance(render[key], (int, float)):
                errors.append(f"render.{key} must be a number")
    else:
        errors.append("render must be an object")

    inputs = scenario.get("inputs", [])
    if not isinstance(inputs, list):
        errors.append("inputs must be a list")
    else:
        for index, input_event in enumerate(inputs, start=1):
            if not isinstance(input_event, dict):
                errors.append(f"inputs[{index}] must be an object")
                continue
            unknown_input = sorted(set(input_event) - {"frame", "key", "resize"})
            if unknown_input:
                errors.append(f"inputs[{index}] has unknown keys: {unknown_input}")
            if not is_positive_int(input_event.get("frame")):
                errors.append(f"inputs[{index}].frame must be a positive integer")
            has_key = "key" in input_event
            has_resize = "resize" in input_event
            if has_key == has_resize:
                errors.append(f"inputs[{index}] must include exactly one of key or resize")
            if has_key and input_event.get("key") not in ALLOWED_SCRIPTED_KEYS:
                errors.append(f"inputs[{index}].key must be one of {sorted(ALLOWED_SCRIPTED_KEYS)}")
            if has_resize and not is_resize_spec(input_event.get("resize")):
                errors.append(f"inputs[{index}].resize must use WIDTHxHEIGHT with positive integers")

    log = scenario.get("log", {})
    if not isinstance(log, dict):
        errors.append("log must be an object")
    else:
        unknown_log = sorted(set(log) - ALLOWED_LOG_KEYS)
        if unknown_log:
            errors.append(f"log has unknown keys: {unknown_log}")
        for key in ("include", "exclude"):
            if key in log and not (isinstance(log[key], str) or (isinstance(log[key], list) and all(isinstance(item, str) and item for item in log[key]))):
                errors.append(f"log.{key} must be a string or list of non-empty strings")
        if "minSeverity" in log and log["minSeverity"] not in {severity.lower() for severity in SEVERITY_RANK}:
            errors.append("log.minSeverity must be one of trace, debug, info, warn, error, fatal")

    expectations = scenario.get("expectations", {})
    if not isinstance(expectations, dict):
        errors.append("expectations must be an object")
    else:
        unknown_expectations = sorted(set(expectations) - ALLOWED_EXPECTATION_KEYS)
        if unknown_expectations:
            errors.append(f"expectations has unknown keys: {unknown_expectations}")
        for index, event in enumerate(expectations.get("events", []), start=1):
            if not isinstance(event, dict):
                errors.append(f"expectations.events[{index}] must be an object")
                continue
            unknown_event = sorted(set(event) - ALLOWED_EVENT_KEYS)
            if unknown_event:
                errors.append(f"expectations.events[{index}] has unknown keys: {unknown_event}")
            if "severity" in event and event["severity"] not in SEVERITY_RANK:
                errors.append(f"expectations.events[{index}].severity must be one of {sorted(SEVERITY_RANK)}")
            if "context" in event:
                if not isinstance(event["context"], dict):
                    errors.append(f"expectations.events[{index}].context must be an object")
                else:
                    errors.extend(render_graph_context_subset_errors(event["context"], f"expectations.events[{index}].context"))
        negative = expectations.get("negative", {})
        if negative and not isinstance(negative, dict):
            errors.append("expectations.negative must be an object")
        elif isinstance(negative, dict):
            unknown_negative = sorted(set(negative) - ALLOWED_NEGATIVE_KEYS)
            if unknown_negative:
                errors.append(f"expectations.negative has unknown keys: {unknown_negative}")
            if "noSeverityAtOrAbove" in negative:
                severities = negative["noSeverityAtOrAbove"]
                if not isinstance(severities, list) or not all(severity in SEVERITY_RANK for severity in severities):
                    errors.append("expectations.negative.noSeverityAtOrAbove must be a list of known severities")
            if "messageNotContains" in negative:
                validate_string_list(negative["messageNotContains"], "expectations.negative.messageNotContains", errors)
            if "noCategoryOutside" in negative:
                value = negative["noCategoryOutside"]
                if not (isinstance(value, str) or (isinstance(value, list) and all(isinstance(item, str) and item for item in value))):
                    errors.append("expectations.negative.noCategoryOutside must be a string or list of non-empty strings")
            if "noCategoryMatching" in negative:
                validate_string_list(negative["noCategoryMatching"], "expectations.negative.noCategoryMatching", errors)
            if "noValidationMessages" in negative and not isinstance(negative["noValidationMessages"], bool):
                errors.append("expectations.negative.noValidationMessages must be a boolean")
        for index, artifact in enumerate(expectations.get("artifacts", []), start=1):
            if not isinstance(artifact, dict):
                errors.append(f"expectations.artifacts[{index}] must be an object")
                continue
            unknown_artifact = sorted(set(artifact) - {"path", "minBytes", "jsonContains"})
            if unknown_artifact:
                errors.append(f"expectations.artifacts[{index}] has unknown keys: {unknown_artifact}")
            validate_artifact_path(artifact.get("path"), f"expectations.artifacts[{index}].path", errors)
            if "minBytes" in artifact and not is_positive_int(artifact["minBytes"]):
                errors.append(f"expectations.artifacts[{index}].minBytes must be a positive integer")
            if "jsonContains" in artifact:
                if not isinstance(artifact["jsonContains"], dict):
                    errors.append(f"expectations.artifacts[{index}].jsonContains must be an object")
                else:
                    errors.extend(render_graph_contract_subset_errors(
                        artifact["jsonContains"],
                        f"expectations.artifacts[{index}].jsonContains",
                    ))

    report = scenario.get("report", {})
    if not isinstance(report, dict):
        errors.append("report must be an object")
    else:
        unknown_report = sorted(set(report) - ALLOWED_REPORT_KEYS)
        if unknown_report:
            errors.append(f"report has unknown keys: {unknown_report}")
        if "lastEvents" in report and not is_positive_int(report["lastEvents"]):
            errors.append("report.lastEvents must be a positive integer")
        if "hints" in report:
            validate_string_list(report["hints"], "report.hints", errors)

    return errors


def load_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    events: list[dict[str, Any]] = []
    errors: list[str] = []
    if not path.exists():
        return events, [f"log file does not exist: {path}"]
    for line_number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"log line {line_number} is not valid JSONL: {exc}")
            continue
        if not isinstance(event, dict):
            errors.append(f"log line {line_number} is not a JSON object")
            continue
        events.append(event)
    return events, errors


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def require_type(value: dict[str, Any], field: str, expected: type | tuple[type, ...], path: str, errors: list[str]) -> None:
    if field not in value:
        errors.append(f"{path} missing field: {field}")
        return
    actual = value[field]
    if expected is float:
        if not is_number(actual):
            errors.append(f"{path}.{field} must be a number")
    elif expected is int:
        if not isinstance(actual, int) or isinstance(actual, bool):
            errors.append(f"{path}.{field} must be int")
    elif not isinstance(actual, expected):
        errors.append(f"{path}.{field} must be {expected.__name__ if isinstance(expected, type) else 'one of expected types'}")


def validate_log_context(context: Any, path: str, errors: list[str]) -> None:
    if not isinstance(context, dict):
        errors.append(f"{path} must be an object")
        return
    unknown = sorted(set(context) - ALLOWED_LOG_CONTEXT_KEYS)
    if unknown:
        errors.append(f"{path} has unknown context keys: {unknown}")

    log_filter = context.get("logFilter")
    if log_filter is not None:
        if not isinstance(log_filter, dict):
            errors.append(f"{path}.logFilter must be an object")
        else:
            for field in ("include", "exclude"):
                values = log_filter.get(field)
                if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
                    errors.append(f"{path}.logFilter.{field} must be a string list")
            require_type(log_filter, "minSeverity", str, f"{path}.logFilter", errors)

    resource = context.get("resource")
    if resource is not None:
        if not isinstance(resource, dict):
            errors.append(f"{path}.resource must be an object")
        else:
            require_type(resource, "id", int, f"{path}.resource", errors)
            require_type(resource, "name", str, f"{path}.resource", errors)
            require_type(resource, "type", str, f"{path}.resource", errors)
            if "event" in resource:
                require_type(resource, "event", str, f"{path}.resource", errors)
            if "liveResourcesAfter" in resource:
                require_type(resource, "liveResourcesAfter", int, f"{path}.resource", errors)

    frame = context.get("frame")
    if frame is not None:
        if not isinstance(frame, dict):
            errors.append(f"{path}.frame must be an object")
        else:
            require_type(frame, "index", int, f"{path}.frame", errors)
            if "frameSlot" in frame:
                require_type(frame, "frameSlot", int, f"{path}.frame", errors)
            if "swapchainImageIndex" in frame:
                require_type(frame, "swapchainImageIndex", int, f"{path}.frame", errors)
            if "cpuFrameMs" in frame:
                require_type(frame, "cpuFrameMs", (int, float), f"{path}.frame", errors)
            if "gpuFrameMs" in frame:
                require_type(frame, "gpuFrameMs", (int, float), f"{path}.frame", errors)
            if "animationSeconds" in frame:
                require_type(frame, "animationSeconds", (int, float), f"{path}.frame", errors)
            if "readback" in frame:
                require_type(frame, "readback", bool, f"{path}.frame", errors)
            if "gpuTimestampValid" in frame:
                require_type(frame, "gpuTimestampValid", bool, f"{path}.frame", errors)

    stats_hud = context.get("statsHud")
    if stats_hud is not None:
        if not isinstance(stats_hud, dict):
            errors.append(f"{path}.statsHud must be an object")
        else:
            require_type(stats_hud, "visible", bool, f"{path}.statsHud", errors)
            if "profile" in stats_hud:
                require_type(stats_hud, "profile", str, f"{path}.statsHud", errors)
            require_type(stats_hud, "text", str, f"{path}.statsHud", errors)
            require_type(stats_hud, "frame", int, f"{path}.statsHud", errors)
            require_type(stats_hud, "triangles", int, f"{path}.statsHud", errors)
            require_type(stats_hud, "fps", (int, float), f"{path}.statsHud", errors)
            require_type(stats_hud, "cpuFrameMs", (int, float), f"{path}.statsHud", errors)
            require_type(stats_hud, "gpuFrameMs", (int, float), f"{path}.statsHud", errors)
            require_type(stats_hud, "gpuTimestampValid", bool, f"{path}.statsHud", errors)

    vulkan = context.get("vulkan")
    if vulkan is not None:
        if not isinstance(vulkan, dict):
            errors.append(f"{path}.vulkan must be an object")
        else:
            require_type(vulkan, "handleType", str, f"{path}.vulkan", errors)

    validation = context.get("validation")
    if validation is not None:
        if not isinstance(validation, dict):
            errors.append(f"{path}.validation must be an object")
        else:
            for field in ("requested", "enabled", "debugUtilsAvailable", "debugMessengerCreated"):
                require_type(validation, field, bool, f"{path}.validation", errors)
            if "layerName" in validation:
                require_type(validation, "layerName", str, f"{path}.validation", errors)
            if "messageSeverity" in validation:
                require_type(validation, "messageSeverity", str, f"{path}.validation", errors)
            if "messageType" in validation:
                require_type(validation, "messageType", str, f"{path}.validation", errors)
            if "messageId" in validation:
                require_type(validation, "messageId", str, f"{path}.validation", errors)

    device = context.get("device")
    if device is not None:
        if not isinstance(device, dict):
            errors.append(f"{path}.device must be an object")
        else:
            for field in ("event", "name", "type"):
                require_type(device, field, str, f"{path}.device", errors)
            for field in ("vendorId", "deviceId", "apiVersion", "driverVersion", "queueFamily", "queueCount", "timestampValidBits"):
                require_type(device, field, int, f"{path}.device", errors)
            require_type(device, "timestampPeriodNanoseconds", (int, float), f"{path}.device", errors)
            for field in ("graphics", "present", "timestampSupported", "geometryShader", "samplerAnisotropy", "fillModeNonSolid"):
                require_type(device, field, bool, f"{path}.device", errors)

    memory = context.get("memory")
    if memory is not None:
        if not isinstance(memory, dict):
            errors.append(f"{path}.memory must be an object")
        else:
            require_type(memory, "event", str, f"{path}.memory", errors)
            for field in ("allocationCount", "blockCount", "allocationBytes", "blockBytes", "heapCount", "heapUsageBytes", "heapBudgetBytes"):
                require_type(memory, field, int, f"{path}.memory", errors)
            require_type(memory, "budgetAvailable", bool, f"{path}.memory", errors)
            heaps = memory.get("heaps")
            if not isinstance(heaps, list):
                errors.append(f"{path}.memory.heaps must be a list")
            else:
                for index, heap in enumerate(heaps, start=1):
                    if not isinstance(heap, dict):
                        errors.append(f"{path}.memory.heaps[{index}] must be an object")
                        continue
                    for field in ("index", "allocationCount", "blockCount", "allocationBytes", "blockBytes", "usageBytes", "budgetBytes"):
                        require_type(heap, field, int, f"{path}.memory.heaps[{index}]", errors)

    input_context = context.get("input")
    if input_context is not None:
        if not isinstance(input_context, dict):
            errors.append(f"{path}.input must be an object")
        else:
            require_type(input_context, "frame", int, f"{path}.input", errors)
            require_type(input_context, "key", str, f"{path}.input", errors)

    render = context.get("render")
    if render is not None:
        if not isinstance(render, dict):
            errors.append(f"{path}.render must be an object")
        else:
            require_type(render, "reason", str, f"{path}.render", errors)
            require_type(render, "mode", str, f"{path}.render", errors)
            require_type(render, "viewPreset", str, f"{path}.render", errors)

    camera = context.get("camera")
    if camera is not None:
        if not isinstance(camera, dict):
            errors.append(f"{path}.camera must be an object")
        else:
            require_type(camera, "viewPreset", str, f"{path}.camera", errors)
            for field in ("distance", "fovDegrees", "yaw", "pitch"):
                require_type(camera, field, float, f"{path}.camera", errors)
            require_type(camera, "paused", bool, f"{path}.camera", errors)

    light = context.get("light")
    if light is not None:
        if not isinstance(light, dict):
            errors.append(f"{path}.light must be an object")
        else:
            require_type(light, "reason", str, f"{path}.light", errors)
            direction = light.get("direction")
            if not isinstance(direction, list) or len(direction) != 3 or not all(is_number(item) for item in direction):
                errors.append(f"{path}.light.direction must be a three-number list")
            for field in ("ambient", "diffuse"):
                require_type(light, field, float, f"{path}.light", errors)

    material = context.get("material")
    if material is not None:
        if not isinstance(material, dict):
            errors.append(f"{path}.material must be an object")
        else:
            require_type(material, "reason", str, f"{path}.material", errors)
            tint = material.get("tint")
            if not isinstance(tint, list) or len(tint) != 3 or not all(is_number(item) for item in tint):
                errors.append(f"{path}.material.tint must be a three-number list")
            for field in ("textureMix", "emissive"):
                if field not in material or not is_number(material[field]):
                    errors.append(f"{path}.material.{field} must be a number")
            if "textureSetIndex" in material:
                require_type(material, "textureSetIndex", int, f"{path}.material", errors)
            texture_atlas_tile = material.get("textureAtlasTile")
            if texture_atlas_tile is not None:
                if not isinstance(texture_atlas_tile, list) or len(texture_atlas_tile) != 2 or not all(isinstance(item, int) and not isinstance(item, bool) for item in texture_atlas_tile):
                    errors.append(f"{path}.material.textureAtlasTile must be a two-integer list")
            texture_atlas_grid = material.get("textureAtlasGrid")
            if texture_atlas_grid is not None:
                if not isinstance(texture_atlas_grid, list) or len(texture_atlas_grid) != 2 or not all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in texture_atlas_grid):
                    errors.append(f"{path}.material.textureAtlasGrid must be a two-positive-integer list")

    animation = context.get("animation")
    if animation is not None:
        if not isinstance(animation, dict):
            errors.append(f"{path}.animation must be an object")
        else:
            require_type(animation, "state", str, f"{path}.animation", errors)
            require_type(animation, "paused", bool, f"{path}.animation", errors)
            require_type(animation, "stepRequested", bool, f"{path}.animation", errors)

    screenshot = context.get("screenshot")
    if screenshot is not None:
        if not isinstance(screenshot, dict):
            errors.append(f"{path}.screenshot must be an object")
        else:
            require_type(screenshot, "event", str, f"{path}.screenshot", errors)
            require_type(screenshot, "captureKind", str, f"{path}.screenshot", errors)
            require_type(screenshot, "sequence", int, f"{path}.screenshot", errors)
            require_type(screenshot, "path", str, f"{path}.screenshot", errors)
            require_type(screenshot, "metadataPath", str, f"{path}.screenshot", errors)
            require_type(screenshot, "renderMode", str, f"{path}.screenshot", errors)
            require_type(screenshot, "viewPreset", str, f"{path}.screenshot", errors)
            require_type(screenshot, "width", int, f"{path}.screenshot", errors)
            require_type(screenshot, "height", int, f"{path}.screenshot", errors)
            require_type(screenshot, "format", str, f"{path}.screenshot", errors)
            require_type(screenshot, "readbackBytes", int, f"{path}.screenshot", errors)
            require_type(screenshot, "readback", bool, f"{path}.screenshot", errors)
            require_type(screenshot, "metadata", bool, f"{path}.screenshot", errors)
            require_type(screenshot, "waitForFence", bool, f"{path}.screenshot", errors)

    lifecycle = context.get("lifecycle")
    if lifecycle is not None:
        if not isinstance(lifecycle, dict):
            errors.append(f"{path}.lifecycle must be an object")
        else:
            require_type(lifecycle, "state", str, f"{path}.lifecycle", errors)
            require_type(lifecycle, "liveResources", int, f"{path}.lifecycle", errors)

    pipeline = context.get("pipeline")
    if pipeline is not None:
        if not isinstance(pipeline, dict):
            errors.append(f"{path}.pipeline must be an object")
        else:
            for field in ("event", "variant", "frameGraphPass", "renderGraphPass"):
                require_type(pipeline, field, str, f"{path}.pipeline", errors)
            require_type(pipeline, "renderGraphMapped", bool, f"{path}.pipeline", errors)
            for field in (
                "descriptorBindings", "vertexBindings", "vertexAttributes", "colorAttachments",
                "shaderInterfaceVersion", "hits", "misses", "creates",
            ):
                require_type(pipeline, field, int, f"{path}.pipeline", errors)
            for field in ("depthTest", "depthWrite"):
                require_type(pipeline, field, bool, f"{path}.pipeline", errors)

    frame_graph = context.get("frameGraph")
    if frame_graph is not None:
        if not isinstance(frame_graph, dict):
            errors.append(f"{path}.frameGraph must be an object")
        else:
            for field in ("pass", "renderGraphPass", "colorInitialLayout", "colorFinalLayout", "depthFinalLayout"):
                require_type(frame_graph, field, str, f"{path}.frameGraph", errors)
            require_type(frame_graph, "renderGraphMapped", bool, f"{path}.frameGraph", errors)
            require_type(frame_graph, "colorAttachments", int, f"{path}.frameGraph", errors)
            for field in ("hasDepth", "writesDepth"):
                require_type(frame_graph, field, bool, f"{path}.frameGraph", errors)

    render_graph_contract = context.get("renderGraphContract")
    if render_graph_contract is not None:
        if not isinstance(render_graph_contract, dict):
            errors.append(f"{path}.renderGraphContract must be an object")
        else:
            require_type(render_graph_contract, "packageVersion", int, f"{path}.renderGraphContract", errors)
            for field in (
                "packageHash", "packagePath", "graphId", "graphSource", "graphHash",
                "stateTraceHash", "backendBarriersHash", "queueScheduleHash",
            ):
                require_type(render_graph_contract, field, str, f"{path}.renderGraphContract", errors)
            for field in ("queueCount", "resourceCount", "passCount", "scheduleEntryCount"):
                require_type(render_graph_contract, field, int, f"{path}.renderGraphContract", errors)
            for field in (
                "queueIds", "resourceIds", "passIds", "schedulePassIds", "scheduleQueueIds",
                "scheduleFallbackQueueIds", "scheduleAsyncCandidatePassIds", "asyncSchedulerPlanPassIds",
                "asyncSchedulerPlanRequestedQueueIds", "asyncSchedulerPlanExecutionQueueIds", "asyncSchedulerPlanModes",
                "asyncSchedulerPlanFallbackReasons", "asyncSchedulerPlanActivationDecisions",
                "asyncSchedulerPlanActivationReasons",
                "asyncBackendActivationMatrixBackendIds", "asyncBackendActivationMatrixAdapterIds",
                "asyncBackendActivationMatrixPassIds", "asyncBackendActivationMatrixRequestedQueueIds",
                "asyncBackendActivationMatrixExecutionQueueIds", "asyncBackendActivationMatrixFallbackQueueIds",
                "asyncBackendActivationMatrixAdapterModes", "asyncBackendActivationMatrixDecisions",
                "asyncBackendActivationMatrixEffectiveModes",
                "asyncActivationTransitionChecklistRequiredBackends", "asyncActivationTransitionChecklistSectionIds",
                "asyncActivationTransitionChecklistItemIds", "asyncActivationTransitionChecklistItemSectionIds",
                "asyncActivationTransitionChecklistSurfaces", "asyncActivationTransitionChecklistFields",
                "asyncActivationTransitionChecklistOwnerSurfaces", "asyncActivationTransitionChecklistCurrentStates",
                "asyncActivationTransitionChecklistCurrentValues", "asyncActivationTransitionChecklistTargetValues",
                "asyncActivationTransitionChecklistVerifications",
                "asyncActivationDependencyGraphRequiredBackends", "asyncActivationDependencyGraphNodeIds",
                "asyncActivationDependencyGraphNodeKinds", "asyncActivationDependencyGraphNodeSurfaces",
                "asyncActivationDependencyGraphNodeOwnerSurfaces", "asyncActivationDependencyGraphNodeCurrentStates",
                "asyncActivationDependencyGraphNodeTargetStates", "asyncActivationDependencyGraphEdgeFromIds",
                "asyncActivationDependencyGraphEdgeToIds", "asyncActivationDependencyGraphEdgeRelations",
                "asyncActivationDependencyGraphEdgeVerifications",
            ):
                values = render_graph_contract.get(field)
                if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
                    errors.append(f"{path}.renderGraphContract.{field} must be a string list")
            for field in (
                "asyncSchedulerPlanActivationAllowed", "asyncBackendActivationMatrixAllowed",
                "asyncBackendActivationMatrixEffectiveAsyncEnabled", "asyncBackendActivationMatrixFallbackCompatible",
                "asyncActivationDependencyGraphEdgeRequiredForOptIn",
            ):
                values = render_graph_contract.get(field)
                if not isinstance(values, list) or not all(isinstance(item, bool) for item in values):
                    errors.append(f"{path}.renderGraphContract.{field} must be a bool list")
            values = render_graph_contract.get("asyncBackendActivationMatrixDenialReasonCounts")
            if not isinstance(values, list) or not all(isinstance(item, int) and not isinstance(item, bool) for item in values):
                errors.append(f"{path}.renderGraphContract.asyncBackendActivationMatrixDenialReasonCounts must be an int list")
            for field in ("asyncSchedulerPlanAnyAsyncEnabled", "asyncSchedulerPlanSingleQueueFallback"):
                require_type(render_graph_contract, field, bool, f"{path}.renderGraphContract", errors)
            require_type(render_graph_contract, "selfCheckPassed", bool, f"{path}.renderGraphContract", errors)
            require_type(render_graph_contract, "selfCheckStatus", str, f"{path}.renderGraphContract", errors)
            for field in (
                "asyncActivationTransitionChecklistPath", "asyncActivationTransitionChecklistStatus",
                "asyncActivationTransitionChecklistTransition",
                "asyncActivationTransitionChecklistSourceActivationPreflight",
                "asyncActivationTransitionChecklistSourceBackendActivationMatrix",
                "asyncActivationDependencyGraphPath", "asyncActivationDependencyGraphStatus",
                "asyncActivationDependencyGraphTransition", "asyncActivationDependencyGraphSourceChecklist",
            ):
                require_type(render_graph_contract, field, str, f"{path}.renderGraphContract", errors)

    texture_upload = context.get("textureUpload")
    if texture_upload is not None:
        if not isinstance(texture_upload, dict):
            errors.append(f"{path}.textureUpload must be an object")
        else:
            for field in ("event", "format", "initialLayout", "transferLayout", "shaderLayout"):
                require_type(texture_upload, field, str, f"{path}.textureUpload", errors)
            extent = texture_upload.get("extent")
            if not isinstance(extent, list) or len(extent) != 2 or not all(isinstance(item, int) and not isinstance(item, bool) and item > 0 for item in extent):
                errors.append(f"{path}.textureUpload.extent must be a two-positive-integer list")
            for field in ("bytes", "bytesPerTexel"):
                require_type(texture_upload, field, int, f"{path}.textureUpload", errors)
            require_type(texture_upload, "waitForUploadFence", bool, f"{path}.textureUpload", errors)
            if "oldLayout" in texture_upload:
                require_type(texture_upload, "oldLayout", str, f"{path}.textureUpload", errors)
            if "newLayout" in texture_upload:
                require_type(texture_upload, "newLayout", str, f"{path}.textureUpload", errors)

    buffer_upload = context.get("bufferUpload")
    if buffer_upload is not None:
        if not isinstance(buffer_upload, dict):
            errors.append(f"{path}.bufferUpload must be an object")
        else:
            for field in ("event", "name", "usage"):
                require_type(buffer_upload, field, str, f"{path}.bufferUpload", errors)
            require_type(buffer_upload, "bytes", int, f"{path}.bufferUpload", errors)
            for field in ("initialData", "hostVisible", "hostCoherent", "staged", "waitForFence"):
                require_type(buffer_upload, field, bool, f"{path}.bufferUpload", errors)

    descriptor = context.get("descriptor")
    if descriptor is not None:
        if not isinstance(descriptor, dict):
            errors.append(f"{path}.descriptor must be an object")
        else:
            require_type(descriptor, "event", str, f"{path}.descriptor", errors)
            for field in (
                "set", "bindingCount", "sceneTextureBinding", "sceneSamplerBinding",
                "cameraUniformBinding", "lightingUniformBinding", "poolSizeCount",
                "maxSets", "writeCount",
            ):
                require_type(descriptor, field, int, f"{path}.descriptor", errors)

    one_time_command = context.get("oneTimeCommand")
    if one_time_command is not None:
        if not isinstance(one_time_command, dict):
            errors.append(f"{path}.oneTimeCommand must be an object")
        else:
            for field in ("event", "name"):
                require_type(one_time_command, field, str, f"{path}.oneTimeCommand", errors)
            for field in ("queueFamilyKnown", "waitForFence", "submitted", "waited"):
                require_type(one_time_command, field, bool, f"{path}.oneTimeCommand", errors)
            if "queueFamily" in one_time_command:
                require_type(one_time_command, "queueFamily", int, f"{path}.oneTimeCommand", errors)

    shader_interface = context.get("shaderInterface")
    if shader_interface is not None:
        if not isinstance(shader_interface, dict):
            errors.append(f"{path}.shaderInterface must be an object")
        else:
            for field in (
                "version", "descriptorSet", "descriptorBindings", "vertexBindings", "vertexAttributes",
                "positionLocation", "normalLocation", "colorLocation", "uvLocation",
                "instanceTransformLocation", "instanceMaterialLocation",
            ):
                require_type(shader_interface, field, int, f"{path}.shaderInterface", errors)

    frame_resource = context.get("frameResource")
    if frame_resource is not None:
        if not isinstance(frame_resource, dict):
            errors.append(f"{path}.frameResource must be an object")
        else:
            require_type(frame_resource, "event", str, f"{path}.frameResource", errors)
            for field in (
                "slots", "cameraBuffers", "lightingBuffers", "instanceBuffers", "descriptorSets",
                "commandBuffers", "imageAvailableSemaphores", "renderFinishedSemaphores",
                "inFlightFences", "timestampQueryPools",
            ):
                require_type(frame_resource, field, int, f"{path}.frameResource", errors)
            for field in ("frameSlotKnown", "timestampSupported", "readback"):
                require_type(frame_resource, field, bool, f"{path}.frameResource", errors)
            if "frameSlot" in frame_resource:
                require_type(frame_resource, "frameSlot", int, f"{path}.frameResource", errors)

    swapchain = context.get("swapchain")
    if swapchain is not None:
        if not isinstance(swapchain, dict):
            errors.append(f"{path}.swapchain must be an object")
        else:
            for field in ("event", "reason", "format", "presentMode"):
                require_type(swapchain, field, str, f"{path}.swapchain", errors)
            for field in ("width", "height", "imageCount"):
                require_type(swapchain, field, int, f"{path}.swapchain", errors)
            for field in ("readbackSupported", "minimized", "outOfDate", "suboptimal", "recreate"):
                require_type(swapchain, field, bool, f"{path}.swapchain", errors)

    swapchain_capabilities = context.get("swapchainCapabilities")
    if swapchain_capabilities is not None:
        if not isinstance(swapchain_capabilities, dict):
            errors.append(f"{path}.swapchainCapabilities must be an object")
        else:
            for field in ("event", "selectedFormat", "selectedPresentMode", "extentSource", "imageCountReason"):
                require_type(swapchain_capabilities, field, str, f"{path}.swapchainCapabilities", errors)
            for field in ("minImageCount", "maxImageCount", "selectedImageCount"):
                require_type(swapchain_capabilities, field, int, f"{path}.swapchainCapabilities", errors)
            for field in ("currentExtent", "minExtent", "maxExtent"):
                value = swapchain_capabilities.get(field)
                if not isinstance(value, list) or len(value) != 2 or not all(isinstance(item, int) and not isinstance(item, bool) for item in value):
                    errors.append(f"{path}.swapchainCapabilities.{field} must be a two-integer list")
            require_type(swapchain_capabilities, "transferSrcSupported", bool, f"{path}.swapchainCapabilities", errors)
            for field in ("formats", "presentModes"):
                value = swapchain_capabilities.get(field)
                if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                    errors.append(f"{path}.swapchainCapabilities.{field} must be a string list")


def indexed_value(values: Any, index: int) -> Any:
    if not isinstance(values, list) or index < 0 or index >= len(values):
        return None
    return values[index]


def validate_async_device_identity_capture_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    capture_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncDeviceIdentityCapturePath") == "docs/render-graph/bootstrap-async-device-identity-capture.json"
    ]
    if not capture_contracts:
        return errors
    selected_devices = [
        event.get("context", {}).get("device")
        for event in events
        if isinstance(event.get("context"), dict)
        and isinstance(event.get("context", {}).get("device"), dict)
        and event.get("context", {}).get("device", {}).get("event") == "selected"
    ]
    if not selected_devices:
        errors.append("async device identity capture requires a renderer.device.adapter selected device log event")
    else:
        vulkan_device = selected_devices[0]
        for field in ("name", "vendorId", "deviceId", "driverVersion", "queueFamily", "queueCount", "graphics"):
            if field not in vulkan_device:
                errors.append(f"async device identity capture missing Vulkan device log field: {field}")
    for index, contract in enumerate(capture_contracts, start=1):
        path = f"renderGraphContract async identity capture #{index}"
        if contract.get("asyncDeviceIdentityCaptureDryRunOnly") is not True:
            errors.append(f"{path}.asyncDeviceIdentityCaptureDryRunOnly must be true")
        if contract.get("asyncDeviceIdentityCaptureWritesTruthTableRows") is not False:
            errors.append(f"{path}.asyncDeviceIdentityCaptureWritesTruthTableRows must be false")
        if contract.get("asyncDeviceIdentityCaptureOutputRowReadyCount") != 0:
            errors.append(f"{path}.asyncDeviceIdentityCaptureOutputRowReadyCount must be 0")
        if contract.get("asyncDeviceIdentityCaptureAsyncDefaultAllowed") is not False:
            errors.append(f"{path}.asyncDeviceIdentityCaptureAsyncDefaultAllowed must be false")
        if set(contract.get("asyncDeviceIdentityCaptureCapturedEvidence", [])) != set(REQUIRED_ASYNC_IDENTITY_CAPTURE_CAPTURED_EVIDENCE):
            errors.append(f"{path}.asyncDeviceIdentityCaptureCapturedEvidence must match generated capture plan")
        if set(contract.get("asyncDeviceIdentityCaptureDeferredEvidence", [])) != set(REQUIRED_ASYNC_IDENTITY_CAPTURE_DEFERRED_EVIDENCE):
            errors.append(f"{path}.asyncDeviceIdentityCaptureDeferredEvidence must match generated capture plan")
        backend_ids = contract.get("asyncDeviceIdentityCaptureBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_IDENTITY_CAPTURE_BACKENDS):
            errors.append(f"{path}.asyncDeviceIdentityCaptureBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        if "vulkan" in backend_ids:
            vulkan_index = backend_ids.index("vulkan")
            if indexed_value(contract.get("asyncDeviceIdentityCaptureModes"), vulkan_index) != "dry-run":
                errors.append(f"{path}.vulkan capture mode must be dry-run")
            if indexed_value(contract.get("asyncDeviceIdentityCaptureOutputRowReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan output row ready must be false")
            if indexed_value(contract.get("asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan async default allowed must be false")
            if indexed_value(contract.get("asyncDeviceIdentityCaptureDeviceIdentitySources"), vulkan_index) != "VkPhysicalDeviceProperties":
                errors.append(f"{path}.vulkan device identity source must be VkPhysicalDeviceProperties")
            if indexed_value(contract.get("asyncDeviceIdentityCaptureQueueTopologySources"), vulkan_index) != "vkGetPhysicalDeviceQueueFamilyProperties":
                errors.append(f"{path}.vulkan queue topology source must be vkGetPhysicalDeviceQueueFamilyProperties")
    return errors


def validate_async_timing_evidence_capture_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    capture_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncTimingEvidenceCapturePath") == "docs/render-graph/bootstrap-async-timing-evidence-capture.json"
    ]
    if not capture_contracts:
        return errors
    for index, contract in enumerate(capture_contracts, start=1):
        path = f"renderGraphContract async timing evidence capture #{index}"
        if contract.get("asyncTimingEvidenceCaptureDryRunOnly") is not True:
            errors.append(f"{path}.asyncTimingEvidenceCaptureDryRunOnly must be true")
        if contract.get("asyncTimingEvidenceCaptureMeasurementExecutionEnabled") is not False:
            errors.append(f"{path}.asyncTimingEvidenceCaptureMeasurementExecutionEnabled must be false")
        if contract.get("asyncTimingEvidenceCaptureWritesTruthTableRows") is not False:
            errors.append(f"{path}.asyncTimingEvidenceCaptureWritesTruthTableRows must be false")
        if contract.get("asyncTimingEvidenceCaptureMeasurementOutputReadyCount") != 0:
            errors.append(f"{path}.asyncTimingEvidenceCaptureMeasurementOutputReadyCount must be 0")
        if contract.get("asyncTimingEvidenceCaptureOutputRowReadyCount") != 0:
            errors.append(f"{path}.asyncTimingEvidenceCaptureOutputRowReadyCount must be 0")
        if contract.get("asyncTimingEvidenceCaptureAsyncDefaultAllowed") is not False:
            errors.append(f"{path}.asyncTimingEvidenceCaptureAsyncDefaultAllowed must be false")
        if set(contract.get("asyncTimingEvidenceCapturePrerequisiteEvidence", [])) != set(
            REQUIRED_ASYNC_TIMING_CAPTURE_PREREQUISITE_EVIDENCE
        ):
            errors.append(f"{path}.asyncTimingEvidenceCapturePrerequisiteEvidence must match generated capture plan")
        if set(contract.get("asyncTimingEvidenceCaptureCapturedEvidence", [])) != set(REQUIRED_ASYNC_TIMING_CAPTURE_CAPTURED_EVIDENCE):
            errors.append(f"{path}.asyncTimingEvidenceCaptureCapturedEvidence must match generated capture plan")
        backend_ids = contract.get("asyncTimingEvidenceCaptureBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_TIMING_CAPTURE_BACKENDS):
            errors.append(f"{path}.asyncTimingEvidenceCaptureBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        if "vulkan" in backend_ids:
            vulkan_index = backend_ids.index("vulkan")
            if indexed_value(contract.get("asyncTimingEvidenceCaptureModes"), vulkan_index) != "dry-run":
                errors.append(f"{path}.vulkan capture mode must be dry-run")
            if indexed_value(contract.get("asyncTimingEvidenceCaptureMeasurementOutputReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan measurement output ready must be false")
            if indexed_value(contract.get("asyncTimingEvidenceCaptureOutputRowReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan output row ready must be false")
            if indexed_value(contract.get("asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan async default allowed must be false")
            if indexed_value(contract.get("asyncTimingEvidenceCaptureGpuTimingSources"), vulkan_index) != "VkQueryPool timestamp queries":
                errors.append(f"{path}.vulkan GPU timing source must be VkQueryPool timestamp queries")
    return errors


def validate_async_timing_sample_export_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    export_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncTimingSampleExportContractPath") == "data/render-graph/async-timing-sample-export-contract.json"
    ]
    if not export_contracts:
        return errors
    outputs = ASYNC_TIMING_SAMPLE_EXPORT_CONTRACT["outputs"]
    for index, contract in enumerate(export_contracts, start=1):
        path = f"renderGraphContract async timing sample export #{index}"
        if contract.get("asyncTimingSampleExportDryRunOnly") is not True:
            errors.append(f"{path}.asyncTimingSampleExportDryRunOnly must be true")
        if contract.get("asyncTimingSampleExportRuntimeWritesEnabled") is not False:
            errors.append(f"{path}.asyncTimingSampleExportRuntimeWritesEnabled must be false")
        if contract.get("asyncTimingSampleExportMeasurementExecutionEnabled") is not False:
            errors.append(f"{path}.asyncTimingSampleExportMeasurementExecutionEnabled must be false")
        if contract.get("asyncTimingSampleExportWritesTruthTableRows") is not False:
            errors.append(f"{path}.asyncTimingSampleExportWritesTruthTableRows must be false")
        if contract.get("asyncTimingSampleExportAsyncDefaultAllowed") is not False:
            errors.append(f"{path}.asyncTimingSampleExportAsyncDefaultAllowed must be false")
        if contract.get("asyncTimingSampleExportRoot") != outputs["root"]:
            errors.append(f"{path}.asyncTimingSampleExportRoot must match generated export contract")
        if contract.get("asyncTimingSampleExportSampleFilePattern") != outputs["sampleFilePattern"]:
            errors.append(f"{path}.asyncTimingSampleExportSampleFilePattern must match generated export contract")
        if contract.get("asyncTimingSampleExportManifestFile") != outputs["manifestFile"]:
            errors.append(f"{path}.asyncTimingSampleExportManifestFile must match generated export contract")
        if set(contract.get("asyncTimingSampleExportManifestRequiredFields", [])) != set(REQUIRED_ASYNC_TIMING_SAMPLE_EXPORT_MANIFEST_FIELDS):
            errors.append(f"{path}.asyncTimingSampleExportManifestRequiredFields must match generated export contract")
        backend_ids = contract.get("asyncTimingSampleExportBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_TIMING_SAMPLE_EXPORT_BACKENDS):
            errors.append(f"{path}.asyncTimingSampleExportBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        guard_backend_ids = contract.get("asyncTimingSampleExportWriteGuardBackendIds", [])
        if guard_backend_ids != backend_ids:
            errors.append(f"{path}.asyncTimingSampleExportWriteGuardBackendIds must match export backend ids")
        if "vulkan" in backend_ids:
            vulkan_index = backend_ids.index("vulkan")
            if indexed_value(contract.get("asyncTimingSampleExportRuntimeReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan runtime export ready must be false")
            if indexed_value(contract.get("asyncTimingSampleExportSampleOutputReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan sample output ready must be false")
            if indexed_value(contract.get("asyncTimingSampleExportManifestOutputReady"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan manifest output ready must be false")
            if indexed_value(contract.get("asyncTimingSampleExportAsyncDefaultAllowedByBackend"), vulkan_index) is not False:
                errors.append(f"{path}.vulkan async default allowed must be false")
        for backend in REQUIRED_ASYNC_TIMING_SAMPLE_EXPORT_BACKENDS:
            if backend not in backend_ids:
                continue
            backend_index = backend_ids.index(backend)
            if indexed_value(contract.get("asyncTimingSampleExportWriteGuardManifestValidated"), backend_index) is not True:
                errors.append(f"{path}.{backend} write guard manifest validated must be true")
            if indexed_value(contract.get("asyncTimingSampleExportWriteGuardPathMatchesManifest"), backend_index) is not True:
                errors.append(f"{path}.{backend} write guard path matches manifest must be true")
            if indexed_value(contract.get("asyncTimingSampleExportWriteGuardSamplePayloadValidated"), backend_index) is not True:
                errors.append(f"{path}.{backend} write guard sample payload validated must be true")
            if indexed_value(contract.get("asyncTimingSampleExportWriteGuardExplicitApproval"), backend_index) is not True:
                errors.append(f"{path}.{backend} write guard explicit approval must be true")
            if indexed_value(contract.get("asyncTimingSampleExportWriteGuardAllowed"), backend_index) is not False:
                errors.append(f"{path}.{backend} write guard allowed must be false")
    return errors


def validate_async_readiness_summary_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    readiness_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncReadinessSummaryPath") == "docs/render-graph/bootstrap-async-readiness-summary.json"
    ]
    if not readiness_contracts:
        return errors
    expected_by_backend = {row["backend"]: row for row in ASYNC_READINESS_SUMMARY["backendRows"]}
    for index, contract in enumerate(readiness_contracts, start=1):
        path = f"renderGraphContract async readiness summary #{index}"
        if contract.get("asyncReadinessSummaryStatus") != ASYNC_READINESS_SUMMARY["status"]:
            errors.append(f"{path}.asyncReadinessSummaryStatus must match generated summary")
        if contract.get("asyncReadinessSummaryStatus") != "blocked_for_async_enablement":
            errors.append(f"{path}.asyncReadinessSummaryStatus must be blocked_for_async_enablement")
        backend_ids = contract.get("asyncReadinessSummaryBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_READINESS_SUMMARY_BACKENDS):
            errors.append(f"{path}.asyncReadinessSummaryBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        for backend in REQUIRED_ASYNC_READINESS_SUMMARY_BACKENDS:
            backend_index = backend_ids.index(backend)
            expected = expected_by_backend[backend]
            if indexed_value(contract.get("asyncReadinessSummarySchedulerModes"), backend_index) != expected["schedulerMode"]:
                errors.append(f"{path}.{backend} scheduler mode must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryExecutionQueueIds"), backend_index) != expected["executionQueue"]:
                errors.append(f"{path}.{backend} execution queue must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryTruthTableMeasuredDeviceCounts"), backend_index) != expected[
                "truthTableMeasuredDeviceCount"
            ]:
                errors.append(f"{path}.{backend} measured device count must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryIdentityOutputRowReady"), backend_index) != expected[
                "identityOutputRowReady"
            ]:
                errors.append(f"{path}.{backend} identity output row ready must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryTimingMeasurementOutputReady"), backend_index) != expected[
                "timingMeasurementOutputReady"
            ]:
                errors.append(f"{path}.{backend} timing measurement output ready must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryTimingOutputRowReady"), backend_index) != expected[
                "timingOutputRowReady"
            ]:
                errors.append(f"{path}.{backend} timing output row ready must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummarySampleOutputReady"), backend_index) != expected["sampleOutputReady"]:
                errors.append(f"{path}.{backend} sample output ready must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryManifestOutputReady"), backend_index) != expected[
                "manifestOutputReady"
            ]:
                errors.append(f"{path}.{backend} manifest output ready must match generated summary")
            for field, expected_field in (
                ("asyncReadinessSummaryIngestionArtifactManifestPresent", "ingestionArtifactManifestPresent"),
                (
                    "asyncReadinessSummaryIngestionArtifactManifestArtifactCounts",
                    "ingestionArtifactManifestArtifactCount",
                ),
                (
                    "asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable",
                    "ingestionArtifactManifestSharesSourceTruthTable",
                ),
                (
                    "asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed",
                    "ingestionArtifactManifestTruthTableMutationAllowed",
                ),
                ("asyncReadinessSummaryIngestionArtifactManifestWriteDecisions", "ingestionArtifactManifestWriteDecision"),
            ):
                if indexed_value(contract.get(field), backend_index) != expected[expected_field]:
                    errors.append(f"{path}.{backend} {field} must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryWriteGuardAllowed"), backend_index) != expected["writeGuardAllowed"]:
                errors.append(f"{path}.{backend} write guard allowed must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummaryAsyncDefaultAllowed"), backend_index) != expected[
                "asyncDefaultAllowed"
            ]:
                errors.append(f"{path}.{backend} async default allowed must match generated summary")
            if indexed_value(contract.get("asyncReadinessSummarySchedulerModes"), backend_index) != "fallback":
                errors.append(f"{path}.{backend} scheduler mode must be fallback")
            if indexed_value(contract.get("asyncReadinessSummaryExecutionQueueIds"), backend_index) != "graphics":
                errors.append(f"{path}.{backend} execution queue must be graphics")
            if indexed_value(contract.get("asyncReadinessSummaryTruthTableMeasuredDeviceCounts"), backend_index) != 0:
                errors.append(f"{path}.{backend} measured device count must be 0")
            if indexed_value(contract.get("asyncReadinessSummaryIngestionArtifactManifestPresent"), backend_index) is not True:
                errors.append(f"{path}.{backend} ingestion artifact manifest present must be true")
            if indexed_value(contract.get("asyncReadinessSummaryIngestionArtifactManifestArtifactCounts"), backend_index) != 2:
                errors.append(f"{path}.{backend} ingestion artifact manifest artifact count must be 2")
            if indexed_value(
                contract.get("asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable"), backend_index
            ) is not True:
                errors.append(f"{path}.{backend} ingestion artifact manifest source truth table sharing must be true")
            if indexed_value(contract.get("asyncReadinessSummaryIngestionArtifactManifestWriteDecisions"), backend_index) != "denied":
                errors.append(f"{path}.{backend} ingestion artifact manifest write decision must be denied")
            for field, label in (
                ("asyncReadinessSummaryIdentityOutputRowReady", "identity output row ready"),
                ("asyncReadinessSummaryTimingMeasurementOutputReady", "timing measurement output ready"),
                ("asyncReadinessSummaryTimingOutputRowReady", "timing output row ready"),
                ("asyncReadinessSummarySampleOutputReady", "sample output ready"),
                ("asyncReadinessSummaryManifestOutputReady", "manifest output ready"),
                (
                    "asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed",
                    "ingestion artifact manifest truth-table mutation allowed",
                ),
                ("asyncReadinessSummaryWriteGuardAllowed", "write guard allowed"),
                ("asyncReadinessSummaryAsyncDefaultAllowed", "async default allowed"),
            ):
                if indexed_value(contract.get(field), backend_index) is not False:
                    errors.append(f"{path}.{backend} {label} must be false")
    return errors


def validate_async_scheduler_activation_preflight_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    preflight_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncSchedulerActivationPreflightPath")
        == "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json"
    ]
    if not preflight_contracts:
        return errors
    expected_by_backend = {row["backend"]: row for row in ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT["backendRows"]}
    global_decision = ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT["globalDecision"]
    for index, contract in enumerate(preflight_contracts, start=1):
        path = f"renderGraphContract async scheduler activation preflight #{index}"
        if contract.get("asyncSchedulerActivationPreflightStatus") != ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT["status"]:
            errors.append(f"{path}.asyncSchedulerActivationPreflightStatus must match generated preflight")
        if contract.get("asyncSchedulerActivationAllowed") != global_decision["asyncSchedulerActivationAllowed"]:
            errors.append(f"{path}.asyncSchedulerActivationAllowed must match generated preflight")
        if contract.get("asyncSchedulerActivationAllowed") is not False:
            errors.append(f"{path}.asyncSchedulerActivationAllowed must be false")
        if contract.get("asyncSchedulerActivationDecision") != global_decision["decision"]:
            errors.append(f"{path}.asyncSchedulerActivationDecision must match generated preflight")
        if contract.get("asyncSchedulerActivationDecision") != "denied":
            errors.append(f"{path}.asyncSchedulerActivationDecision must be denied")
        plan_pass_ids = contract.get("asyncSchedulerPlanPassIds", [])
        if plan_pass_ids:
            if contract.get("asyncSchedulerPlanActivationAllowed") != [global_decision["asyncSchedulerActivationAllowed"]] * len(
                plan_pass_ids
            ):
                errors.append(f"{path}.asyncSchedulerPlanActivationAllowed must match generated preflight decision")
            if contract.get("asyncSchedulerPlanActivationDecisions") != [global_decision["decision"]] * len(plan_pass_ids):
                errors.append(f"{path}.asyncSchedulerPlanActivationDecisions must match generated preflight decision")
            if contract.get("asyncSchedulerPlanActivationReasons") != [global_decision["reason"]] * len(plan_pass_ids):
                errors.append(f"{path}.asyncSchedulerPlanActivationReasons must match generated preflight reason")
            if any(contract.get("asyncSchedulerPlanActivationAllowed", [])):
                errors.append(f"{path}.asyncSchedulerPlanActivationAllowed must deny every plan entry")
        backend_ids = contract.get("asyncSchedulerActivationBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_SCHEDULER_ACTIVATION_BACKENDS):
            errors.append(f"{path}.asyncSchedulerActivationBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        for backend in REQUIRED_ASYNC_SCHEDULER_ACTIVATION_BACKENDS:
            backend_index = backend_ids.index(backend)
            expected = expected_by_backend[backend]
            for field, expected_field in (
                ("asyncSchedulerActivationReadinessStatuses", "readinessStatus"),
                ("asyncSchedulerActivationSchedulerModes", "schedulerMode"),
                ("asyncSchedulerActivationExecutionQueueIds", "executionQueue"),
                ("asyncSchedulerActivationReadinessBlocked", "readinessBlocked"),
                ("asyncSchedulerActivationManifestProvenanceReady", "manifestProvenanceReady"),
                ("asyncSchedulerActivationWriteGuardAllowed", "writeGuardAllowed"),
                ("asyncSchedulerActivationAsyncDefaultAllowed", "asyncDefaultAllowed"),
                ("asyncSchedulerActivationAllowedByBackend", "asyncSchedulerActivationAllowed"),
                ("asyncSchedulerActivationDecisions", "decision"),
            ):
                if indexed_value(contract.get(field), backend_index) != expected[expected_field]:
                    errors.append(f"{path}.{backend} {field} must match generated preflight")
            if indexed_value(contract.get("asyncSchedulerActivationDenialReasonCounts"), backend_index) != len(
                expected["denialReasons"]
            ):
                errors.append(f"{path}.{backend} denial reason count must match generated preflight")
            if indexed_value(contract.get("asyncSchedulerActivationReadinessBlocked"), backend_index) is not True:
                errors.append(f"{path}.{backend} readiness blocked must be true")
            if indexed_value(contract.get("asyncSchedulerActivationManifestProvenanceReady"), backend_index) is not True:
                errors.append(f"{path}.{backend} manifest provenance ready must be true")
            for field, label in (
                ("asyncSchedulerActivationWriteGuardAllowed", "write guard allowed"),
                ("asyncSchedulerActivationAsyncDefaultAllowed", "async default allowed"),
                ("asyncSchedulerActivationAllowedByBackend", "activation allowed"),
            ):
                if indexed_value(contract.get(field), backend_index) is not False:
                    errors.append(f"{path}.{backend} {label} must be false")
            if indexed_value(contract.get("asyncSchedulerActivationDecisions"), backend_index) != "denied":
                errors.append(f"{path}.{backend} activation decision must be denied")
    return errors


def validate_async_scheduler_core_contract_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    scheduler_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncSchedulerCoreContractPath") == "docs/render-graph/bootstrap-async-scheduler-core-contract.json"
    ]
    if not scheduler_contracts:
        return errors
    expected = ASYNC_SCHEDULER_CORE_CONTRACT
    policy = expected["schedulerPolicy"]
    backend_rows = expected["backendRows"]
    stage_rows = expected["schedulerStages"]
    candidate_rows = expected["asyncCandidates"]
    expected_by_backend = {row["backend"]: row for row in backend_rows}
    for index, contract in enumerate(scheduler_contracts, start=1):
        path = f"renderGraphContract async scheduler core #{index}"
        for field, value in (
            ("asyncSchedulerCoreStatus", expected["status"]),
            ("asyncSchedulerCoreSourceContract", expected["sourceContract"]),
            ("asyncSchedulerCoreRuntimeActivationDefault", policy["runtimeActivationDefault"]),
            ("asyncSchedulerCoreUnknownDeviceMode", policy["unknownDeviceMode"]),
        ):
            if contract.get(field) != value:
                errors.append(f"{path}.{field} must match generated scheduler core contract")
        for field, value in (
            ("asyncSchedulerCoreSharedDefinitionRequired", policy["sharedDefinitionRequired"]),
            ("asyncSchedulerCoreFallbackExecutionRequired", policy["fallbackExecutionRequired"]),
            ("asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync", policy["measuredEvidenceRequiredBeforeAsync"]),
            ("asyncSchedulerCoreTruthTableRequired", policy["truthTableRequired"]),
            ("asyncSchedulerCoreBackendAsyncExecutionEnabled", policy["backendAsyncExecutionEnabled"]),
        ):
            if contract.get(field) != value:
                errors.append(f"{path}.{field} must match generated scheduler core policy")
        if contract.get("asyncSchedulerCoreStatus") != "blocked_for_async_activation":
            errors.append(f"{path}.asyncSchedulerCoreStatus must be blocked_for_async_activation")
        if contract.get("asyncSchedulerCoreRuntimeActivationDefault") != "denied":
            errors.append(f"{path}.asyncSchedulerCoreRuntimeActivationDefault must be denied")
        if contract.get("asyncSchedulerCoreBackendAsyncExecutionEnabled") is not False:
            errors.append(f"{path}.asyncSchedulerCoreBackendAsyncExecutionEnabled must be false")
        if contract.get("asyncSchedulerCoreRequiredBackends") != expected["requiredBackends"]:
            errors.append(f"{path}.asyncSchedulerCoreRequiredBackends must match generated scheduler core contract")
        for field, values in (
            ("asyncSchedulerCoreStageIds", [stage["id"] for stage in stage_rows]),
            ("asyncSchedulerCoreStageOwners", [stage["owner"] for stage in stage_rows]),
            ("asyncSchedulerCoreStageRequiredArtifacts", [stage["requiredArtifact"] for stage in stage_rows]),
            ("asyncSchedulerCoreStageActivationBlockers", [stage["activationBlocker"] for stage in stage_rows]),
            ("asyncSchedulerCoreStageArtifactPresent", [stage["artifactPresent"] for stage in stage_rows]),
            ("asyncSchedulerCoreCandidatePassIds", [candidate["pass"] for candidate in candidate_rows]),
            ("asyncSchedulerCoreCandidateRequestedQueueIds", [candidate["requestedQueue"] for candidate in candidate_rows]),
            ("asyncSchedulerCoreCandidateFallbackQueueIds", [candidate["fallbackQueue"] for candidate in candidate_rows]),
            ("asyncSchedulerCoreCandidateAcceptanceGateCounts", [len(candidate["acceptanceGates"]) for candidate in candidate_rows]),
            (
                "asyncSchedulerCoreCandidateRequiredGatesCovered",
                [all(candidate["requiredGatesCovered"].values()) for candidate in candidate_rows],
            ),
        ):
            if contract.get(field) != values:
                errors.append(f"{path}.{field} must match generated scheduler core contract")
        backend_ids = contract.get("asyncSchedulerCoreBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_SCHEDULER_CORE_BACKENDS):
            errors.append(f"{path}.asyncSchedulerCoreBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        for backend in REQUIRED_ASYNC_SCHEDULER_CORE_BACKENDS:
            backend_index = backend_ids.index(backend)
            expected_row = expected_by_backend[backend]
            for field, expected_field in (
                ("asyncSchedulerCoreBackendQueueModels", "queueModel"),
                ("asyncSchedulerCoreBackendRequiredFallbackQueues", "requiredFallbackQueue"),
                ("asyncSchedulerCoreBackendAdapterExecutionQueues", "adapterExecutionQueue"),
                ("asyncSchedulerCoreBackendPreflightExecutionQueues", "preflightExecutionQueue"),
                ("asyncSchedulerCoreBackendAsyncExecutionQueues", "asyncExecutionQueue"),
                ("asyncSchedulerCoreBackendReadinessStatuses", "readinessStatus"),
                ("asyncSchedulerCoreBackendRuntimeActivationAllowed", "runtimeActivationAllowed"),
                ("asyncSchedulerCoreBackendAsyncDefaultAllowed", "asyncDefaultAllowed"),
                ("asyncSchedulerCoreBackendDecisions", "decision"),
            ):
                if indexed_value(contract.get(field), backend_index) != expected_row[expected_field]:
                    errors.append(f"{path}.{backend} {field} must match generated scheduler core contract")
            if indexed_value(contract.get("asyncSchedulerCoreBackendRequiredFallbackQueues"), backend_index) != "graphics":
                errors.append(f"{path}.{backend} required fallback queue must be graphics")
            if indexed_value(contract.get("asyncSchedulerCoreBackendAdapterExecutionQueues"), backend_index) != "graphics":
                errors.append(f"{path}.{backend} adapter execution queue must be graphics")
            if indexed_value(contract.get("asyncSchedulerCoreBackendPreflightExecutionQueues"), backend_index) != "graphics":
                errors.append(f"{path}.{backend} preflight execution queue must be graphics")
            if indexed_value(contract.get("asyncSchedulerCoreBackendAsyncExecutionQueues"), backend_index) != "compute":
                errors.append(f"{path}.{backend} async execution queue must be compute")
            if indexed_value(contract.get("asyncSchedulerCoreBackendRuntimeActivationAllowed"), backend_index) is not False:
                errors.append(f"{path}.{backend} runtime activation allowed must be false")
            if indexed_value(contract.get("asyncSchedulerCoreBackendAsyncDefaultAllowed"), backend_index) is not False:
                errors.append(f"{path}.{backend} async default allowed must be false")
            if indexed_value(contract.get("asyncSchedulerCoreBackendDecisions"), backend_index) != "denied":
                errors.append(f"{path}.{backend} decision must be denied")
    return errors


def validate_async_backend_activation_matrix_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    matrix_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncBackendActivationMatrixPath") == "docs/render-graph/bootstrap-async-backend-activation-matrix.json"
    ]
    if not matrix_contracts:
        return errors
    expected_rows = ASYNC_BACKEND_ACTIVATION_MATRIX["backendRows"]
    expected_keys = [(row["backend"], row["pass"]) for row in expected_rows]
    for index, contract in enumerate(matrix_contracts, start=1):
        path = f"renderGraphContract async backend activation matrix #{index}"
        if contract.get("asyncBackendActivationMatrixStatus") != ASYNC_BACKEND_ACTIVATION_MATRIX["status"]:
            errors.append(f"{path}.asyncBackendActivationMatrixStatus must match generated matrix")
        if contract.get("asyncBackendActivationMatrixGlobalActivationAllowed") != ASYNC_BACKEND_ACTIVATION_MATRIX["globalActivationAllowed"]:
            errors.append(f"{path}.asyncBackendActivationMatrixGlobalActivationAllowed must match generated matrix")
        if contract.get("asyncBackendActivationMatrixGlobalActivationAllowed") is not False:
            errors.append(f"{path}.asyncBackendActivationMatrixGlobalActivationAllowed must be false")
        backend_ids = contract.get("asyncBackendActivationMatrixBackendIds", [])
        pass_ids = contract.get("asyncBackendActivationMatrixPassIds", [])
        if list(zip(backend_ids, pass_ids)) != expected_keys:
            errors.append(f"{path}.backend/pass rows must match generated matrix")
            continue
        for row_index, expected in enumerate(expected_rows):
            row_path = f"{path}.{expected['backend']}.{expected['pass']}"
            for field, expected_field in (
                ("asyncBackendActivationMatrixAdapterIds", "adapter"),
                ("asyncBackendActivationMatrixRequestedQueueIds", "requestedQueue"),
                ("asyncBackendActivationMatrixExecutionQueueIds", "executionQueue"),
                ("asyncBackendActivationMatrixFallbackQueueIds", "fallbackQueue"),
                ("asyncBackendActivationMatrixAdapterModes", "adapterMode"),
                ("asyncBackendActivationMatrixDecisions", "activationDecision"),
                ("asyncBackendActivationMatrixAllowed", "activationAllowed"),
                ("asyncBackendActivationMatrixEffectiveModes", "effectiveSchedulerMode"),
                ("asyncBackendActivationMatrixEffectiveAsyncEnabled", "effectiveAsyncEnabled"),
                ("asyncBackendActivationMatrixFallbackCompatible", "fallbackCompatible"),
                ("asyncBackendActivationMatrixDenialReasonCounts", "denialReasonCount"),
            ):
                if indexed_value(contract.get(field), row_index) != expected[expected_field]:
                    errors.append(f"{row_path}.{field} must match generated matrix")
            if indexed_value(contract.get("asyncBackendActivationMatrixAllowed"), row_index) is not False:
                errors.append(f"{row_path}.activation allowed must be false")
            if indexed_value(contract.get("asyncBackendActivationMatrixEffectiveModes"), row_index) != "fallback":
                errors.append(f"{row_path}.effective scheduler mode must be fallback")
            if indexed_value(contract.get("asyncBackendActivationMatrixEffectiveAsyncEnabled"), row_index) is not False:
                errors.append(f"{row_path}.effective async enabled must be false")
    return errors


def validate_async_activation_transition_checklist_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    checklist_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncActivationTransitionChecklistPath")
        == "docs/render-graph/bootstrap-async-activation-transition-checklist.json"
    ]
    if not checklist_contracts:
        return errors
    expected = ASYNC_ACTIVATION_TRANSITION_CHECKLIST
    expected_item_ids = [item["id"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_sections = [item["section"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_surfaces = [item["surface"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_fields = [item["field"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_owner_surfaces = [item["ownerSurface"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_current_states = [item["currentState"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_current_values = [item["currentValue"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_target_values = [item["targetValue"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    expected_verifications = [item["verification"] for item in REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS]
    for index, contract in enumerate(checklist_contracts, start=1):
        path = f"renderGraphContract async activation transition checklist #{index}"
        for field, value in (
            ("asyncActivationTransitionChecklistStatus", expected["status"]),
            ("asyncActivationTransitionChecklistTransition", expected["transition"]),
            ("asyncActivationTransitionChecklistSourceActivationPreflight", expected["sourceActivationPreflight"]),
            ("asyncActivationTransitionChecklistSourceBackendActivationMatrix", expected["sourceBackendActivationMatrix"]),
        ):
            if contract.get(field) != value:
                errors.append(f"{path}.{field} must match generated transition checklist")
        if contract.get("asyncActivationTransitionChecklistStatus") != "blocked_until_measured_opt_in":
            errors.append(f"{path}.asyncActivationTransitionChecklistStatus must be blocked_until_measured_opt_in")
        if contract.get("asyncActivationTransitionChecklistTransition") != "denied-fallback-to-measured-opt-in":
            errors.append(
                f"{path}.asyncActivationTransitionChecklistTransition must be denied-fallback-to-measured-opt-in"
            )
        if contract.get("asyncActivationTransitionChecklistRequiredBackends") != expected["requiredBackends"]:
            errors.append(f"{path}.asyncActivationTransitionChecklistRequiredBackends must match generated checklist")
        if contract.get("asyncActivationTransitionChecklistSectionIds") != REQUIRED_ASYNC_ACTIVATION_TRANSITION_SECTION_IDS:
            errors.append(f"{path}.asyncActivationTransitionChecklistSectionIds must match generated checklist")
        for field, values in (
            ("asyncActivationTransitionChecklistItemIds", expected_item_ids),
            ("asyncActivationTransitionChecklistItemSectionIds", expected_sections),
            ("asyncActivationTransitionChecklistSurfaces", expected_surfaces),
            ("asyncActivationTransitionChecklistFields", expected_fields),
            ("asyncActivationTransitionChecklistOwnerSurfaces", expected_owner_surfaces),
            ("asyncActivationTransitionChecklistCurrentStates", expected_current_states),
            ("asyncActivationTransitionChecklistCurrentValues", expected_current_values),
            ("asyncActivationTransitionChecklistTargetValues", expected_target_values),
            ("asyncActivationTransitionChecklistVerifications", expected_verifications),
        ):
            if contract.get(field) != values:
                errors.append(f"{path}.{field} must match generated transition checklist")
        if "runtime-header-effective-async" not in contract.get("asyncActivationTransitionChecklistItemIds", []):
            errors.append(f"{path}.asyncActivationTransitionChecklistItemIds must include runtime-header-effective-async")
        if "scenario-validators" not in contract.get("asyncActivationTransitionChecklistItemIds", []):
            errors.append(f"{path}.asyncActivationTransitionChecklistItemIds must include scenario-validators")
        if "fallback-only" not in contract.get("asyncActivationTransitionChecklistCurrentStates", []):
            errors.append(f"{path}.asyncActivationTransitionChecklistCurrentStates must include fallback-only")
        if "denied" not in contract.get("asyncActivationTransitionChecklistCurrentStates", []):
            errors.append(f"{path}.asyncActivationTransitionChecklistCurrentStates must include denied")
    return errors


def validate_async_activation_dependency_graph_contract(graph: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    dependency_graph = graph or ASYNC_ACTIVATION_DEPENDENCY_GRAPH
    path = "async activation dependency graph"
    if dependency_graph.get("status") != "blocked_until_measured_opt_in":
        errors.append(f"{path}.status must be blocked_until_measured_opt_in")
    if dependency_graph.get("transition") != "denied-fallback-to-measured-opt-in":
        errors.append(f"{path}.transition must be denied-fallback-to-measured-opt-in")
    if dependency_graph.get("sourceChecklist") != "docs/render-graph/bootstrap-async-activation-transition-checklist.json":
        errors.append(f"{path}.sourceChecklist must match generated transition checklist")
    if dependency_graph.get("requiredBackends") != ASYNC_ACTIVATION_TRANSITION_CHECKLIST["requiredBackends"]:
        errors.append(f"{path}.requiredBackends must match generated transition checklist")

    nodes = dependency_graph.get("nodes", [])
    edges = dependency_graph.get("edges", [])
    node_ids = [node.get("id") for node in nodes if isinstance(node, dict)]
    node_id_set = set(node_ids)
    if len(node_ids) != len(node_id_set):
        errors.append(f"{path}.nodes must have unique ids")
    missing_item_nodes = sorted(set(REQUIRED_ASYNC_ACTIVATION_DEPENDENCY_ITEM_NODES) - node_id_set)
    if missing_item_nodes:
        errors.append(f"{path}.nodes missing checklist item nodes: {', '.join(missing_item_nodes)}")
    for node in nodes:
        if not isinstance(node, dict):
            errors.append(f"{path}.nodes entries must be objects")
            continue
        if node.get("currentState") not in {"blocked", "missing-measurement", "denied", "fallback-only"}:
            errors.append(f"{path}.{node.get('id')}.currentState must remain blocked, denied, missing-measurement, or fallback-only")
    incoming_by_item = {item_node: 0 for item_node in REQUIRED_ASYNC_ACTIVATION_DEPENDENCY_ITEM_NODES}
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append(f"{path}.edges entries must be objects")
            continue
        source = edge.get("from")
        target = edge.get("to")
        if source not in node_id_set:
            errors.append(f"{path}.edge source is unknown: {source}")
        if target not in node_id_set:
            errors.append(f"{path}.edge target is unknown: {target}")
        if edge.get("requiredForOptIn") is not True:
            errors.append(f"{path}.edge {source}->{target} must be required for opt-in")
        if target in incoming_by_item:
            incoming_by_item[target] += 1
        if "python " not in str(edge.get("verification", "")):
            errors.append(f"{path}.edge {source}->{target} must include a Python verification command")
    for item_node, incoming_count in incoming_by_item.items():
        if incoming_count == 0:
            errors.append(f"{path}.{item_node} must have at least one predecessor edge")
    return errors


def validate_async_activation_dependency_graph_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    dependency_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncActivationDependencyGraphPath")
        == "docs/render-graph/bootstrap-async-activation-dependency-graph.json"
    ]
    if not dependency_contracts:
        return errors
    expected = ASYNC_ACTIVATION_DEPENDENCY_GRAPH
    nodes = expected["nodes"]
    edges = expected["edges"]
    for index, contract in enumerate(dependency_contracts, start=1):
        path = f"renderGraphContract async activation dependency graph #{index}"
        for field, value in (
            ("asyncActivationDependencyGraphStatus", expected["status"]),
            ("asyncActivationDependencyGraphTransition", expected["transition"]),
            ("asyncActivationDependencyGraphSourceChecklist", expected["sourceChecklist"]),
        ):
            if contract.get(field) != value:
                errors.append(f"{path}.{field} must match generated dependency graph")
        if contract.get("asyncActivationDependencyGraphStatus") != "blocked_until_measured_opt_in":
            errors.append(f"{path}.asyncActivationDependencyGraphStatus must be blocked_until_measured_opt_in")
        if contract.get("asyncActivationDependencyGraphTransition") != "denied-fallback-to-measured-opt-in":
            errors.append(f"{path}.asyncActivationDependencyGraphTransition must be denied-fallback-to-measured-opt-in")
        if contract.get("asyncActivationDependencyGraphRequiredBackends") != expected["requiredBackends"]:
            errors.append(f"{path}.asyncActivationDependencyGraphRequiredBackends must match generated dependency graph")
        for field, values in (
            ("asyncActivationDependencyGraphNodeIds", [node["id"] for node in nodes]),
            ("asyncActivationDependencyGraphNodeKinds", [node["kind"] for node in nodes]),
            ("asyncActivationDependencyGraphNodeSurfaces", [node["surface"] for node in nodes]),
            ("asyncActivationDependencyGraphNodeOwnerSurfaces", [node["ownerSurface"] for node in nodes]),
            ("asyncActivationDependencyGraphNodeCurrentStates", [node["currentState"] for node in nodes]),
            ("asyncActivationDependencyGraphNodeTargetStates", [node["targetState"] for node in nodes]),
            ("asyncActivationDependencyGraphEdgeFromIds", [edge["from"] for edge in edges]),
            ("asyncActivationDependencyGraphEdgeToIds", [edge["to"] for edge in edges]),
            ("asyncActivationDependencyGraphEdgeRelations", [edge["relation"] for edge in edges]),
            ("asyncActivationDependencyGraphEdgeRequiredForOptIn", [edge["requiredForOptIn"] for edge in edges]),
            ("asyncActivationDependencyGraphEdgeVerifications", [edge["verification"] for edge in edges]),
        ):
            if contract.get(field) != values:
                errors.append(f"{path}.{field} must match generated dependency graph")
        if "checklist:runtime-header-effective-async" not in contract.get("asyncActivationDependencyGraphNodeIds", []):
            errors.append(f"{path}.asyncActivationDependencyGraphNodeIds must include checklist:runtime-header-effective-async")
        if "scenario-validator" not in contract.get("asyncActivationDependencyGraphNodeIds", []):
            errors.append(f"{path}.asyncActivationDependencyGraphNodeIds must include scenario-validator")
        if "fallback-only" not in contract.get("asyncActivationDependencyGraphNodeCurrentStates", []):
            errors.append(f"{path}.asyncActivationDependencyGraphNodeCurrentStates must include fallback-only")
        if any(value is not True for value in contract.get("asyncActivationDependencyGraphEdgeRequiredForOptIn", [])):
            errors.append(f"{path}.asyncActivationDependencyGraphEdgeRequiredForOptIn must all be true")
    return errors


def validate_async_measurement_ingestion_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    ingestion_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncMeasurementIngestionContractPath")
        == "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json"
    ]
    if not ingestion_contracts:
        return errors
    policy = ASYNC_MEASUREMENT_INGESTION_CONTRACT["ingestionPolicy"]
    inputs = ASYNC_MEASUREMENT_INGESTION_CONTRACT["inputs"]
    outputs = ASYNC_MEASUREMENT_INGESTION_CONTRACT["outputs"]
    expected_by_backend = {row["backend"]: row for row in ASYNC_MEASUREMENT_INGESTION_CONTRACT["backendRows"]}
    for index, contract in enumerate(ingestion_contracts, start=1):
        path = f"renderGraphContract async measurement ingestion #{index}"
        if contract.get("asyncMeasurementIngestionDryRunOnly") is not True:
            errors.append(f"{path}.asyncMeasurementIngestionDryRunOnly must be true")
        if contract.get("asyncMeasurementIngestionRuntimeWritesEnabled") is not False:
            errors.append(f"{path}.asyncMeasurementIngestionRuntimeWritesEnabled must be false")
        if contract.get("asyncMeasurementIngestionMeasurementExecutionEnabled") is not False:
            errors.append(f"{path}.asyncMeasurementIngestionMeasurementExecutionEnabled must be false")
        if contract.get("asyncMeasurementIngestionWritesTruthTableRows") is not False:
            errors.append(f"{path}.asyncMeasurementIngestionWritesTruthTableRows must be false")
        if contract.get("asyncMeasurementIngestionAsyncDefaultAllowed") is not False:
            errors.append(f"{path}.asyncMeasurementIngestionAsyncDefaultAllowed must be false")
        if contract.get("asyncMeasurementIngestionAllowUnknownDevices") != policy["allowUnknownDevices"]:
            errors.append(f"{path}.asyncMeasurementIngestionAllowUnknownDevices must match generated ingestion contract")
        if contract.get("asyncMeasurementIngestionUnknownDeviceMode") != policy["unknownDeviceMode"]:
            errors.append(f"{path}.asyncMeasurementIngestionUnknownDeviceMode must match generated ingestion contract")
        for field, expected in (
            ("asyncMeasurementIngestionTimingSampleManifest", inputs["timingSampleManifest"]),
            ("asyncMeasurementIngestionTimingSampleSchema", inputs["timingSampleSchema"]),
            ("asyncMeasurementIngestionSourceTruthTable", inputs["sourceTruthTable"]),
            ("asyncMeasurementIngestionTruthTableSchema", inputs["truthTableSchema"]),
            ("asyncMeasurementIngestionStagedMeasurementRoot", outputs["stagedMeasurementRoot"]),
            ("asyncMeasurementIngestionCandidateTruthTablePatch", outputs["candidateTruthTablePatch"]),
            ("asyncMeasurementIngestionReport", outputs["ingestionReport"]),
        ):
            if contract.get(field) != expected:
                errors.append(f"{path}.{field} must match generated ingestion contract")
        if contract.get("asyncMeasurementIngestionReadyCount") != 0:
            errors.append(f"{path}.asyncMeasurementIngestionReadyCount must be 0")
        if contract.get("asyncMeasurementIngestionRowsAcceptedCount") != 0:
            errors.append(f"{path}.asyncMeasurementIngestionRowsAcceptedCount must be 0")
        if contract.get("asyncMeasurementIngestionTruthTablePatchReadyCount") != 0:
            errors.append(f"{path}.asyncMeasurementIngestionTruthTablePatchReadyCount must be 0")
        if set(contract.get("asyncMeasurementIngestionRequiredValidationGates", [])) != set(
            REQUIRED_ASYNC_MEASUREMENT_INGESTION_GATES
        ):
            errors.append(f"{path}.asyncMeasurementIngestionRequiredValidationGates must match generated ingestion contract")
        backend_ids = contract.get("asyncMeasurementIngestionBackendIds", [])
        if sorted(backend_ids) != sorted(REQUIRED_ASYNC_MEASUREMENT_INGESTION_BACKENDS):
            errors.append(f"{path}.asyncMeasurementIngestionBackendIds must cover dx12, vulkan, webgpu exactly")
            continue
        guard_backend_ids = contract.get("asyncMeasurementIngestionWriteGuardBackendIds", [])
        if guard_backend_ids != backend_ids:
            errors.append(f"{path}.asyncMeasurementIngestionWriteGuardBackendIds must match ingestion backend ids")
        for backend in REQUIRED_ASYNC_MEASUREMENT_INGESTION_BACKENDS:
            backend_index = backend_ids.index(backend)
            expected = expected_by_backend[backend]
            for field, expected_field in (
                ("asyncMeasurementIngestionManifestSampleFilePresent", "manifestSampleFilePresent"),
                ("asyncMeasurementIngestionTimingSamplePresent", "timingSamplePresent"),
                ("asyncMeasurementIngestionTruthTableRequired", "truthTableRequired"),
                ("asyncMeasurementIngestionReady", "ingestionReady"),
                ("asyncMeasurementIngestionRowsAccepted", "measurementRowsAccepted"),
                ("asyncMeasurementIngestionTruthTablePatchReady", "truthTablePatchReady"),
                ("asyncMeasurementIngestionAsyncDefaultAllowedByBackend", "asyncDefaultAllowed"),
            ):
                if indexed_value(contract.get(field), backend_index) != expected[expected_field]:
                    errors.append(f"{path}.{backend} {field} must match generated ingestion contract")
            for field, label in (
                ("asyncMeasurementIngestionManifestSampleFilePresent", "manifest sample file present"),
                ("asyncMeasurementIngestionTimingSamplePresent", "timing sample present"),
                ("asyncMeasurementIngestionTruthTableRequired", "truth table required"),
                ("asyncMeasurementIngestionWriteGuardManifestValidated", "write guard manifest validated"),
                ("asyncMeasurementIngestionWriteGuardSamplesValidated", "write guard samples validated"),
                ("asyncMeasurementIngestionWriteGuardTruthTablePatchValidated", "write guard truth-table patch validated"),
                ("asyncMeasurementIngestionWriteGuardExplicitApproval", "write guard explicit approval"),
            ):
                if indexed_value(contract.get(field), backend_index) is not True:
                    errors.append(f"{path}.{backend} {label} must be true")
            for field, label in (
                ("asyncMeasurementIngestionReady", "ingestion ready"),
                ("asyncMeasurementIngestionRowsAccepted", "measurement rows accepted"),
                ("asyncMeasurementIngestionTruthTablePatchReady", "truth-table patch ready"),
                ("asyncMeasurementIngestionAsyncDefaultAllowedByBackend", "async default allowed"),
                ("asyncMeasurementIngestionWriteGuardAllowed", "write guard allowed"),
            ):
                if indexed_value(contract.get(field), backend_index) is not False:
                    errors.append(f"{path}.{backend} {label} must be false")
    return errors


def validate_async_measurement_ingestion_artifact_manifest_log_evidence(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    render_graph_contracts = [
        event.get("context", {}).get("renderGraphContract")
        for event in events
        if isinstance(event.get("context"), dict) and isinstance(event.get("context", {}).get("renderGraphContract"), dict)
    ]
    manifest_contracts = [
        contract
        for contract in render_graph_contracts
        if contract.get("asyncMeasurementIngestionArtifactManifestPath")
        == "build/async-measurement-ingestion/artifact-manifest.json"
    ]
    if not manifest_contracts:
        return errors
    manifest = ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST
    if manifest is None:
        return [
            "renderGraphContract async measurement ingestion artifact manifest requires "
            "build/async-measurement-ingestion/artifact-manifest.json"
        ]
    expected_by_kind = {artifact["kind"]: artifact for artifact in manifest["artifacts"]}
    for index, contract in enumerate(manifest_contracts, start=1):
        path = f"renderGraphContract async measurement ingestion artifact manifest #{index}"
        for field, expected in (
            ("asyncMeasurementIngestionArtifactManifestMode", "dry-run"),
            ("asyncMeasurementIngestionArtifactManifestAuthority", "non-authoritative-manifest"),
            ("asyncMeasurementIngestionArtifactManifestKind", "async-measurement-ingestion-artifact-manifest"),
            ("asyncMeasurementIngestionArtifactManifestSourceTruthTable", manifest["sourceTruthTable"]),
            ("asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256", manifest["sourceTruthTableSha256"]),
            ("asyncMeasurementIngestionArtifactManifestWriteDecision", "denied"),
        ):
            if contract.get(field) != expected:
                errors.append(f"{path}.{field} must match generated artifact manifest")
        if contract.get("asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable") is not True:
            errors.append(f"{path}.asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable must be true")
        if contract.get("asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed") is not False:
            errors.append(f"{path}.asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed must be false")
        if contract.get("asyncMeasurementIngestionArtifactManifestArtifactCount") != manifest["artifactCount"]:
            errors.append(f"{path}.asyncMeasurementIngestionArtifactManifestArtifactCount must match generated artifact manifest")
        kinds = contract.get("asyncMeasurementIngestionArtifactManifestKinds", [])
        if sorted(kinds) != sorted(expected_by_kind):
            errors.append(f"{path}.asyncMeasurementIngestionArtifactManifestKinds must match generated artifact manifest")
            continue
        for kind in expected_by_kind:
            kind_index = kinds.index(kind)
            expected = expected_by_kind[kind]
            for field, expected_field in (
                ("asyncMeasurementIngestionArtifactManifestPaths", "path"),
                ("asyncMeasurementIngestionArtifactManifestSha256s", "sha256"),
                ("asyncMeasurementIngestionArtifactManifestSchemas", "schema"),
                ("asyncMeasurementIngestionArtifactManifestSourceTruthTables", "sourceTruthTable"),
                ("asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s", "sourceTruthTableSha256"),
                ("asyncMeasurementIngestionArtifactManifestAuthorities", "authority"),
                ("asyncMeasurementIngestionArtifactManifestWriteDecisions", "writeDecision"),
            ):
                if indexed_value(contract.get(field), kind_index) != expected[expected_field]:
                    errors.append(f"{path}.{kind} {field} must match generated artifact manifest")
            if indexed_value(contract.get("asyncMeasurementIngestionArtifactManifestWriteDecisions"), kind_index) != "denied":
                errors.append(f"{path}.{kind} write decision must be denied")
    return errors


def validate_log_contract(events: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    context_counts = {key: 0 for key in sorted(ALLOWED_LOG_CONTEXT_KEYS)}
    for index, event in enumerate(events, start=1):
        path = f"log event #{index}"
        require_type(event, "time", dict, path, errors)
        if isinstance(event.get("time"), dict):
            require_type(event["time"], "utc", str, f"{path}.time", errors)
            require_type(event["time"], "elapsedMs", int, f"{path}.time", errors)
        require_type(event, "thread", dict, path, errors)
        if isinstance(event.get("thread"), dict):
            require_type(event["thread"], "id", str, f"{path}.thread", errors)
        require_type(event, "severity", str, path, errors)
        if isinstance(event.get("severity"), str) and event["severity"] not in SEVERITY_RANK:
            errors.append(f"{path}.severity is unknown: {event['severity']}")
        require_type(event, "category", str, path, errors)
        if isinstance(event.get("category"), str) and event["category"] not in KNOWN_LOG_CATEGORIES:
            errors.append(f"{path}.category is unknown: {event['category']}")
        require_type(event, "message", str, path, errors)
        context = event.get("context")
        if context is not None:
            validate_log_context(context, f"{path}.context", errors)
            if isinstance(context, dict):
                for key in context:
                    if key in context_counts:
                        context_counts[key] += 1
    errors.extend(validate_async_device_identity_capture_log_evidence(events))
    errors.extend(validate_async_timing_evidence_capture_log_evidence(events))
    errors.extend(validate_async_timing_sample_export_log_evidence(events))
    errors.extend(validate_async_measurement_ingestion_log_evidence(events))
    errors.extend(validate_async_measurement_ingestion_artifact_manifest_log_evidence(events))
    errors.extend(validate_async_readiness_summary_log_evidence(events))
    errors.extend(validate_async_scheduler_activation_preflight_log_evidence(events))
    errors.extend(validate_async_scheduler_core_contract_log_evidence(events))
    errors.extend(validate_async_backend_activation_matrix_log_evidence(events))
    errors.extend(validate_async_activation_transition_checklist_log_evidence(events))
    errors.extend(validate_async_activation_dependency_graph_contract())
    errors.extend(validate_async_activation_dependency_graph_log_evidence(events))
    return {
        "status": "pass" if not errors else "fail",
        "eventCount": len(events),
        "contextCounts": context_counts,
        "errors": errors,
    }


def nested_get(value: dict[str, Any], path: str) -> Any:
    current: Any = value
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def nested_matches(actual: Any, expected: Any) -> bool:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        return all(nested_matches(actual.get(key), expected_value) for key, expected_value in expected.items())
    return actual == expected


def category_matches(category: str, pattern: str) -> bool:
    if pattern.endswith(".*"):
        return category.startswith(pattern[:-1])
    return category == pattern


def event_matches(event: dict[str, Any], expectation: dict[str, Any]) -> bool:
    if "category" in expectation and event.get("category") != expectation["category"]:
        return False
    if "severity" in expectation and event.get("severity") != expectation["severity"]:
        return False
    if "messageContains" in expectation and expectation["messageContains"] not in str(event.get("message", "")):
        return False
    if "context" in expectation and not nested_matches(event.get("context", {}), expectation["context"]):
        return False
    for field_path, expected in expectation.get("fields", {}).items():
        if nested_get(event, field_path) != expected:
            return False
    return True


def event_sample(event: dict[str, Any]) -> dict[str, Any]:
    return {
        "severity": event.get("severity"),
        "category": event.get("category"),
        "message": event.get("message"),
        "context": event.get("context", {}),
    }


def build_evidence_index(events: list[dict[str, Any]], sample_limit: int = 3) -> dict[str, Any]:
    index: dict[str, Any] = {}
    for event_number, event in enumerate(events, start=1):
        context = event.get("context")
        if not isinstance(context, dict):
            continue
        for key in sorted(context):
            if key not in ALLOWED_LOG_CONTEXT_KEYS:
                continue
            entry = index.setdefault(key, {"count": 0, "samples": []})
            entry["count"] += 1
            if len(entry["samples"]) >= sample_limit:
                continue
            entry["samples"].append({
                "eventNumber": event_number,
                "severity": event.get("severity"),
                "category": event.get("category"),
                "message": event.get("message"),
                "context": context.get(key),
            })
    return {key: value for key, value in sorted(index.items()) if value["count"] > 0}


def evaluate_expectations(events: list[dict[str, Any]], expectations: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    relevant: list[dict[str, Any]] = []

    for index, expectation in enumerate(expectations.get("events", []), start=1):
        matches = [event for event in events if event_matches(event, expectation)]
        passed = bool(matches)
        if not passed:
            errors.append(f"missing expected event #{index}: {expectation}")
        else:
            relevant.append(matches[0])
        results.append({
            "type": "expectedEvent",
            "index": index,
            "passed": passed,
            "expectation": expectation,
            "matchCount": len(matches),
            "matchedEvent": event_sample(matches[0]) if matches else None,
        })

    negative = expectations.get("negative", {})
    for severity in negative.get("noSeverityAtOrAbove", []):
        min_rank = SEVERITY_RANK[severity]
        matches = [event for event in events if SEVERITY_RANK.get(str(event.get("severity")), -1) >= min_rank]
        passed = not matches
        if not passed:
            errors.append(f"found events with severity >= {severity}")
            relevant.extend(matches[:5])
        results.append({
            "type": "negativeSeverity",
            "severityAtOrAbove": severity,
            "passed": passed,
            "matchCount": len(matches),
        })

    for message in negative.get("messageNotContains", []):
        lowered = message.lower()
        matches = [event for event in events if lowered in str(event.get("message", "")).lower()]
        passed = not matches
        if not passed:
            errors.append(f"found forbidden message text: {message}")
            relevant.extend(matches[:5])
        results.append({
            "type": "negativeMessage",
            "messageNotContains": message,
            "passed": passed,
            "matchCount": len(matches),
        })

    if "noCategoryOutside" in negative:
        allowed = negative["noCategoryOutside"]
        if isinstance(allowed, str):
            allowed = [allowed]
        matches = [
            event for event in events
            if not any(category_matches(str(event.get("category", "")), pattern) for pattern in allowed)
        ]
        passed = not matches
        if not passed:
            errors.append(f"found events outside allowed categories: {allowed}")
            relevant.extend(matches[:5])
        results.append({
            "type": "negativeCategoryOutside",
            "allowed": allowed,
            "passed": passed,
            "matchCount": len(matches),
        })

    for pattern in negative.get("noCategoryMatching", []):
        matches = [
            event for event in events
            if category_matches(str(event.get("category", "")), pattern)
        ]
        passed = not matches
        if not passed:
            errors.append(f"found forbidden category pattern: {pattern}")
            relevant.extend(matches[:5])
        results.append({
            "type": "negativeCategoryMatching",
            "forbidden": pattern,
            "passed": passed,
            "matchCount": len(matches),
        })

    if negative.get("noValidationMessages", False):
        matches = [
            event for event in events
            if event.get("category") == "renderer.validation.message"
        ]
        passed = not matches
        if not passed:
            errors.append("found Vulkan validation callback messages")
            relevant.extend(matches[:5])
        results.append({
            "type": "negativeValidationMessages",
            "passed": passed,
            "matchCount": len(matches),
        })

    return results, errors, relevant


def evaluate_artifacts(out_dir: Path, expectations: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    for index, expectation in enumerate(expectations.get("artifacts", []), start=1):
        relative_path = Path(str(expectation["path"]))
        if relative_path.is_absolute() or ".." in relative_path.parts:
            errors.append(f"artifact expectation #{index} must use a relative path inside the scenario output directory")
            results.append({
                "type": "artifact",
                "index": index,
                "path": str(relative_path),
                "passed": False,
            })
            continue
        artifact_path = out_dir / relative_path
        exists = artifact_path.exists()
        min_bytes = int(expectation.get("minBytes", 1))
        size = artifact_path.stat().st_size if exists else 0
        passed = exists and size >= min_bytes
        json_contains = expectation.get("jsonContains")
        json_match = None
        if passed and json_contains is not None:
            try:
                artifact_json = json.loads(artifact_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                json_match = False
                errors.append(f"artifact #{index} is not valid JSON for jsonContains: {relative_path}: {exc}")
            else:
                json_match = nested_matches(artifact_json, json_contains)
                if not json_match:
                    errors.append(f"artifact #{index} JSON does not contain expected subset: {relative_path}")
            passed = passed and bool(json_match)
        if not passed:
            errors.append(f"missing or too-small artifact #{index}: {relative_path}")
        results.append({
            "type": "artifact",
            "index": index,
            "path": str(artifact_path),
            "passed": passed,
            "exists": exists,
            "size": size,
            "minBytes": min_bytes,
            "jsonContains": json_contains,
            "jsonMatch": json_match,
        })
    return results, errors


def verifier_artifact_summary(verifier_report: dict[str, Any]) -> dict[str, Any]:
    metadata = verifier_report.get("metadata")
    metadata_summary: dict[str, Any] | None = None
    if isinstance(metadata, dict):
        metadata_summary = {
            "captureKind": metadata.get("captureKind"),
            "image": metadata.get("image"),
            "scene": metadata.get("scene"),
            "evidenceSchemaVersion": metadata.get("evidenceSchemaVersion"),
            "width": metadata.get("width"),
            "height": metadata.get("height"),
            "renderMode": metadata.get("renderMode"),
            "viewPreset": metadata.get("viewPreset"),
            "animationTime": metadata.get("animationTime"),
            "animationSpeed": metadata.get("animationSpeed"),
            "clearColor": metadata.get("clearColor"),
            "camera": metadata.get("camera"),
            "light": metadata.get("light"),
            "contracts": metadata.get("contracts"),
        }
    return {
        "log": verifier_report.get("log"),
        "screenshot": verifier_report.get("screenshot"),
        "screenshotPng": verifier_report.get("screenshotPng"),
        "imageStats": verifier_report.get("imageStats"),
        "metadata": metadata_summary,
        "baselineStats": verifier_report.get("baselineStats"),
        "frameDiffStats": verifier_report.get("frameDiffStats"),
    }


def compact_json(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def verifier_command(scenario: dict[str, Any], exe: Path, out_dir: Path) -> list[str]:
    render = scenario["render"]
    command = [
        sys.executable,
        str(repo_root() / "tools" / "verify_render.py"),
        "--exe", str(exe),
        "--out", str(out_dir),
        "--scene", str(render.get("scene", "triangle")),
        "--frames", str(render.get("frames", 3)),
        "--width", str(render.get("width", 640)),
        "--height", str(render.get("height", 480)),
    ]
    mode = render.get("mode", "headless-gpu")
    if mode == "headless-gpu":
        command.append("--headless-gpu")
    elif mode == "gpu":
        command.append("--gpu")
        command.append("--app-arg=--isolate-input")
    else:
        raise ValueError(f"unsupported render mode: {mode}")
    for scenario_key, verifier_key, option_type in SCENARIO_RENDER_FORWARDING:
        if scenario_key in render:
            if option_type == "boolean":
                if render[scenario_key]:
                    command.append(verifier_key)
            elif option_type == "artifact-path":
                command.extend([verifier_key, str(repo_root() / str(render[scenario_key]))])
            else:
                command.extend([verifier_key, str(render[scenario_key])])

    log = scenario.get("log", {})
    for option_name, flag in [
        ("include", "--log-include"),
        ("exclude", "--log-exclude"),
        ("minSeverity", "--log-min-severity"),
    ]:
        if option_name in log:
            value = log[option_name]
            if isinstance(value, list):
                value = ",".join(value)
            command.extend([f"--app-arg={flag}", f"--app-arg={value}"])
    for arg in scenario.get("appArgs", []):
        command.append(f"--app-arg={arg}")
    for input_event in scenario.get("inputs", []):
        frame = int(input_event["frame"])
        if frame <= 0:
            raise ValueError(f"scripted input frame must be positive: {input_event}")
        if "key" in input_event:
            key = str(input_event["key"])
            command.extend([f"--app-arg=--scripted-input", f"--app-arg={frame}:{key}"])
        elif "resize" in input_event:
            resize = str(input_event["resize"])
            command.extend([f"--app-arg=--scripted-resize", f"--app-arg={frame}:{resize}"])
    return command


def command_hash(command: list[str]) -> str:
    encoded = json.dumps(command, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def scenario_provenance(root: Path, scenario_path: Path, preset: str, exe: Path, out_dir: Path, command: list[str], verifier_report: dict[str, Any]) -> dict[str, Any]:
    return {
        "runner": "tools/run_scenario.py",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "repoRoot": str(root),
        "scenarioPath": str(scenario_path),
        "preset": preset,
        "executable": str(exe),
        "executableExists": exe.exists(),
        "outDir": str(out_dir),
        "shaderDir": verifier_report.get("shaderDir"),
        "commandHash": command_hash(command),
    }


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    verifier = report.get("verifier", {})
    artifact_summary = report.get("verifierArtifacts", {})
    lines = [
        f"# Scenario Report: {report['scenario'].get('name', path.parent.name)}",
        "",
        f"**Status:** {report['status']}",
        "",
        "## Feature",
        "",
        str(report["scenario"].get("feature", report["scenario"].get("description", ""))),
        "",
        "## Artifacts",
        "",
        f"- Output directory: `{report['artifacts']['outDir']}`",
        f"- Verifier report: `{report['artifacts']['verifierReport']}`",
        f"- Log: `{report['artifacts']['log']}`",
        f"- Scenario JSON report: `{report['artifacts']['jsonReport']}`",
        "",
        "## Command",
        "",
        f"- Verifier return: `{verifier.get('returncode')}`",
        f"- Verifier command: `{' '.join(str(part) for part in verifier.get('command', []))}`",
        "",
        "## Render Evidence",
        "",
        f"- Screenshot: `{artifact_summary.get('screenshot')}`",
        f"- Screenshot PNG: `{artifact_summary.get('screenshotPng')}`",
        f"- Image stats: `{compact_json(artifact_summary.get('imageStats'))}`",
        f"- Baseline stats: `{compact_json(artifact_summary.get('baselineStats'))}`",
        f"- Frame diff stats: `{compact_json(artifact_summary.get('frameDiffStats'))}`",
    ]
    provenance = report.get("provenance")
    if provenance:
        insert_at = lines.index("## Render Evidence")
        lines[insert_at:insert_at] = [
            "## Provenance",
            "",
            f"- Preset: `{provenance.get('preset')}`",
            f"- Executable: `{provenance.get('executable')}` exists=`{provenance.get('executableExists')}`",
            f"- Shader dir: `{provenance.get('shaderDir')}`",
            f"- Command hash: `{provenance.get('commandHash')}`",
            f"- Runner: `{provenance.get('runner')}` Python=`{provenance.get('python')}`",
            "",
        ]
    metadata = artifact_summary.get("metadata")
    if metadata:
        lines.extend([
            f"- Metadata: `{metadata.get('captureKind')}` scene=`{metadata.get('scene')}` mode=`{metadata.get('renderMode')}` view=`{metadata.get('viewPreset')}` size=`{metadata.get('width')}x{metadata.get('height')}`",
            f"- Animation: time=`{metadata.get('animationTime')}` speed=`{metadata.get('animationSpeed')}`",
            f"- Clear color: `{compact_json(metadata.get('clearColor'))}`",
            f"- Camera: `{compact_json(metadata.get('camera'))}`",
            f"- Light: `{compact_json(metadata.get('light'))}`",
        ])
        contracts = metadata.get("contracts")
        if contracts:
            lines.append(f"- Contracts: `{compact_json(contracts)}`")
    else:
        lines.append("- Metadata: `None`")
    lines.extend([
        "",
        "## Errors",
        "",
    ])
    if report["errors"]:
        lines.extend(f"- {error}" for error in report["errors"])
    else:
        lines.append("- None")
    lines.extend(["", "## Expectation Checks", ""])
    for result in report["expectations"]:
        status = "pass" if result["passed"] else "fail"
        if result.get("type") == "expectedEvent":
            lines.append(f"- `{status}` expected event #{result.get('index')} matches={result.get('matchCount')}")
        else:
            label = result.get("type", "expectation")
            detail = result.get("severityAtOrAbove") or result.get("messageNotContains") or result.get("allowed") or ""
            lines.append(f"- `{status}` {label} `{detail}` matches={result.get('matchCount')}")
        matched = result.get("matchedEvent")
        if matched:
            lines.append(f"  - Event: `{matched.get('severity')}` `{matched.get('category')}` {matched.get('message')}")
            context = matched.get("context")
            if context:
                lines.append(f"  - Context: `{compact_json(context)}`")
    if not report["expectations"]:
        lines.append("- None")
    lines.extend(["", "## Artifact Checks", ""])
    for artifact in report["artifactExpectations"]:
        status = "pass" if artifact["passed"] else "fail"
        lines.append(f"- `{status}` `{artifact['path']}` size={artifact.get('size', 0)}")
    if not report["artifactExpectations"]:
        lines.append("- None")
    log_contract = report.get("logContract", {})
    lines.extend(["", "## Log Contract", ""])
    if log_contract:
        lines.append(f"- Status: `{log_contract.get('status')}`")
        lines.append(f"- Events: `{log_contract.get('eventCount')}`")
        lines.append(f"- Context counts: `{compact_json(log_contract.get('contextCounts'))}`")
        for error in log_contract.get("errors", [])[:10]:
            lines.append(f"- Error: `{error}`")
    else:
        lines.append("- None")
    evidence_index = report.get("evidenceIndex", {})
    lines.extend(["", "## Evidence Index", ""])
    if evidence_index:
        for key, entry in evidence_index.items():
            lines.append(f"- `{key}` count=`{entry.get('count')}`")
            for sample in entry.get("samples", []):
                lines.append(
                    f"  - #{sample.get('eventNumber')} `{sample.get('severity')}` "
                    f"`{sample.get('category')}` {sample.get('message')}"
                )
                lines.append(f"    - Context: `{compact_json(sample.get('context'))}`")
    else:
        lines.append("- None")
    lines.extend(["", "## Relevant Events", ""])
    for event in report["relevantEvents"]:
        lines.append(f"- `{event.get('severity')}` `{event.get('category')}` {event.get('message')}")
        if event.get("context"):
            lines.append(f"  - Context: `{compact_json(event.get('context'))}`")
    if not report["relevantEvents"]:
        lines.append("- None")
    lines.extend(["", f"## Last {len(report['lastEvents'])} Events", ""])
    for event in report["lastEvents"]:
        lines.append(f"- `{event.get('severity')}` `{event.get('category')}` {event.get('message')}")
    stdout_tail = verifier.get("stdoutTail", [])
    stderr_tail = verifier.get("stderrTail", [])
    if report["errors"] or stderr_tail:
        lines.extend(["", "## Verifier Output", ""])
        if stdout_tail:
            lines.extend(["### Stdout Tail", ""])
            lines.extend(f"- `{line}`" for line in stdout_tail[-20:])
        if stderr_tail:
            lines.extend(["", "### Stderr Tail", ""])
            lines.extend(f"- `{line}`" for line in stderr_tail[-20:])
    if report.get("build"):
        lines.extend(["", "## Build", ""])
        for build in report["build"]:
            lines.append(f"- `{' '.join(build.get('command', []))}` return=`{build.get('returncode')}`")
            for line in build.get("stderrTail", [])[-10:]:
                lines.append(f"  - stderr: `{line}`")
    for hint in report["scenario"].get("report", {}).get("hints", []):
        if "## Hints" not in lines:
            lines.extend(["", "## Hints", ""])
        lines.append(f"- {hint}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--preset", default="vs2022-debug")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--out-root", type=Path, default=None)
    args = parser.parse_args()

    root = repo_root()
    scenario_path = args.scenario if args.scenario.is_absolute() else root / args.scenario
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    slug = scenario_slug(scenario_path, scenario)
    preset = str(scenario.get("preset", args.preset) if args.preset == "vs2022-debug" else args.preset)
    out_root = args.out_root or root / "build" / "scenario-runs"
    out_dir = out_root / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    build_results: list[dict[str, Any]] = []
    errors: list[str] = validate_scenario(scenario)
    if errors:
        verifier_report_path = out_dir / "results.json"
        last_count = int(scenario.get("report", {}).get("lastEvents", 20)) if isinstance(scenario, dict) and isinstance(scenario.get("report", {}), dict) and is_positive_int(scenario.get("report", {}).get("lastEvents", 20)) else 20
        report = {
            "scenario": scenario if isinstance(scenario, dict) else {},
            "status": "fail",
            "errors": errors,
            "build": build_results,
            "verifier": {
                "command": [],
                "returncode": None,
                "stdoutTail": [],
                "stderrTail": [],
                "report": {},
            },
            "expectations": [],
            "artifactExpectations": [],
            "logContract": {},
            "evidenceIndex": {},
            "verifierArtifacts": verifier_artifact_summary({}),
            "relevantEvents": [],
            "lastEvents": [],
            "artifacts": {
                "outDir": str(out_dir),
                "verifierReport": str(verifier_report_path),
                "log": str(out_dir / "app.log"),
                "markdownReport": str(out_dir / "scenario-report.md"),
                "jsonReport": str(out_dir / "scenario-report.json"),
            },
        }
        (out_dir / "scenario-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        write_markdown_report(out_dir / "scenario-report.md", report)
        print(json.dumps({
            "scenario": scenario.get("name", slug) if isinstance(scenario, dict) else slug,
            "status": "fail",
            "errors": errors,
            "report": str(out_dir / "scenario-report.md"),
            "jsonReport": str(out_dir / "scenario-report.json"),
        }, indent=2))
        return 1

    if not args.no_build:
        for command in (["cmake", "--preset", preset], ["cmake", "--build", "--preset", preset]):
            proc = run_command(command, root)
            build_results.append({
                "command": command,
                "returncode": proc.returncode,
                "stdoutTail": proc.stdout.splitlines()[-40:],
                "stderrTail": proc.stderr.splitlines()[-40:],
            })
            if proc.returncode != 0:
                errors.append(f"build command failed: {' '.join(command)}")
                break

    exe = root / "build" / preset / "bin" / "Debug" / "vulkan_sample.exe"
    command = verifier_command(scenario, exe, out_dir)
    verifier_proc = run_command(command, root)
    verifier_report_path = out_dir / "results.json"
    verifier_report = {}
    if verifier_report_path.exists():
        verifier_report = json.loads(verifier_report_path.read_text(encoding="utf-8"))
    else:
        errors.append("verifier did not write results.json")
    errors.extend(verifier_report.get("errors", []))

    log_path = Path(verifier_report.get("log", out_dir / "app.log"))
    if not log_path.is_absolute():
        log_path = root / log_path
    events, log_errors = load_jsonl(log_path)
    errors.extend(log_errors)
    log_contract = validate_log_contract(events) if events else {}
    errors.extend(log_contract.get("errors", []))
    expectation_results, expectation_errors, relevant_events = evaluate_expectations(events, scenario.get("expectations", {}))
    errors.extend(expectation_errors)
    artifact_results, artifact_errors = evaluate_artifacts(out_dir, scenario.get("expectations", {}))
    errors.extend(artifact_errors)

    last_count = int(scenario.get("report", {}).get("lastEvents", 20))
    report = {
        "scenario": scenario,
        "status": "pass" if not errors else "fail",
        "errors": errors,
        "build": build_results,
        "provenance": scenario_provenance(root, scenario_path, preset, exe, out_dir, command, verifier_report),
        "verifier": {
            "command": command,
            "returncode": verifier_proc.returncode,
            "stdoutTail": verifier_proc.stdout.splitlines()[-80:],
            "stderrTail": verifier_proc.stderr.splitlines()[-80:],
            "report": verifier_report,
        },
        "expectations": expectation_results,
        "artifactExpectations": artifact_results,
        "logContract": log_contract,
        "evidenceIndex": build_evidence_index(events),
        "verifierArtifacts": verifier_artifact_summary(verifier_report),
        "relevantEvents": relevant_events,
        "lastEvents": events[-last_count:],
        "artifacts": {
            "outDir": str(out_dir),
            "verifierReport": str(verifier_report_path),
            "log": str(log_path),
            "markdownReport": str(out_dir / "scenario-report.md"),
            "jsonReport": str(out_dir / "scenario-report.json"),
        },
    }
    (out_dir / "scenario-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown_report(out_dir / "scenario-report.md", report)
    print(json.dumps({
        "scenario": scenario.get("name", slug),
        "status": report["status"],
        "errors": errors,
        "report": str(out_dir / "scenario-report.md"),
        "jsonReport": str(out_dir / "scenario-report.json"),
    }, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
