#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def cpp_identifier(value: str) -> str:
    return "".join(part.capitalize() for part in value.replace("_", "-").split("-") if part)


def _render_bindings(bindings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [binding for binding in bindings if binding.get("category") == "render"]


def _camera_view_bindings(bindings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        binding for binding in bindings
        if binding.get("category") == "camera" and str(binding.get("action", "")).startswith("view-")
    ]


def _camera_action_bindings(bindings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        binding for binding in bindings
        if binding.get("category") == "camera" and not str(binding.get("action", "")).startswith("view-")
    ]


def _category_bindings(category: str) -> Callable[[list[dict[str, Any]]], list[dict[str, Any]]]:
    return lambda bindings: [binding for binding in bindings if binding.get("category") == category]


CONTRACTS: list[dict[str, Any]] = [
    {
        "id": "render-mode",
        "category": "render",
        "bindingSelector": _render_bindings,
        "headerSymbols": [
            "struct RenderModeInputBindingConfig",
            "kRenderModeInputBindings",
            "kRenderModeInputBindingCount",
            "renderModeIndexForKey",
        ],
        "runtimeSymbols": [
            "applyGeneratedInputDispatch(WindowState& state, HWND hwnd, WPARAM key, const char* logReason)",
            "renderModeForInputKey(WPARAM key, RenderMode& outMode)",
            "runtime_config::renderModeIndexForKey(static_cast<int32>(key), renderModeIndex)",
        ],
        "valueField": "renderMode",
    },
    {
        "id": "camera-view",
        "category": "camera",
        "bindingSelector": _camera_view_bindings,
        "headerSymbols": [
            "struct ViewPresetInputBindingConfig",
            "kViewPresetInputBindings",
            "kViewPresetInputBindingCount",
            "viewPresetIndexForKey",
        ],
        "runtimeSymbols": [
            "applyCameraPresetForInputKey(WindowState& state, WPARAM key)",
            "runtime_config::viewPresetIndexForKey(static_cast<int32>(key), viewPresetIndex)",
        ],
        "valueField": "viewPreset",
    },
    {
        "id": "camera-action",
        "category": "camera",
        "bindingSelector": _camera_action_bindings,
        "headerSymbols": [
            "enum class CameraInputActionHandle",
            "struct CameraInputBindingConfig",
            "kCameraInputBindings",
            "kCameraInputBindingCount",
            "cameraInputActionForKey",
        ],
        "runtimeSymbols": [
            "applyCameraInputAction(WindowState& state, WPARAM key)",
            "runtime_config::cameraInputActionForKey(static_cast<int32>(key), action)",
        ],
        "actionHandle": "CameraInputActionHandle",
    },
    {
        "id": "animation-action",
        "category": "animation",
        "bindingSelector": _category_bindings("animation"),
        "headerSymbols": [
            "enum class AnimationInputActionHandle",
            "struct AnimationInputBindingConfig",
            "kAnimationInputBindings",
            "kAnimationInputBindingCount",
            "animationInputActionForKey",
        ],
        "runtimeSymbols": [
            "applyAnimationInputAction(WindowState& state, WPARAM key)",
            "runtime_config::animationInputActionForKey(static_cast<int32>(key), action)",
        ],
        "actionHandle": "AnimationInputActionHandle",
    },
    {
        "id": "light-action",
        "category": "light",
        "bindingSelector": _category_bindings("light"),
        "headerSymbols": [
            "enum class LightInputActionHandle",
            "struct LightInputBindingConfig",
            "kLightInputBindings",
            "kLightInputBindingCount",
            "lightInputActionForKey",
        ],
        "runtimeSymbols": [
            "applyLightInputAction(WindowState& state, WPARAM key)",
            "runtime_config::lightInputActionForKey(static_cast<int32>(key), action)",
        ],
        "actionHandle": "LightInputActionHandle",
    },
    {
        "id": "capture-action",
        "category": "capture",
        "bindingSelector": _category_bindings("capture"),
        "headerSymbols": [
            "enum class CaptureInputActionHandle",
            "struct CaptureInputBindingConfig",
            "kCaptureInputBindings",
            "kCaptureInputBindingCount",
            "captureInputActionForKey",
        ],
        "runtimeSymbols": [
            "applyCaptureInputAction(WindowState& state, WPARAM key)",
            "runtime_config::captureInputActionForKey(static_cast<int32>(key), action)",
        ],
        "actionHandle": "CaptureInputActionHandle",
    },
    {
        "id": "window-action",
        "category": "window",
        "bindingSelector": _category_bindings("window"),
        "headerSymbols": [
            "enum class WindowInputActionHandle",
            "struct WindowInputBindingConfig",
            "kWindowInputBindings",
            "kWindowInputBindingCount",
            "windowInputActionForKey",
        ],
        "runtimeSymbols": [
            "applyWindowInputAction(WindowState& state, HWND hwnd, WPARAM key)",
            "runtime_config::windowInputActionForKey(static_cast<int32>(key), action)",
        ],
        "actionHandle": "WindowInputActionHandle",
    },
]


def _missing_symbols(text: str, symbols: list[str]) -> list[str]:
    return [symbol for symbol in symbols if symbol not in text]


def _repo_relative(root: Path, path: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def _covered_categories(bindings: list[dict[str, Any]]) -> set[str]:
    categories: set[str] = set()
    for contract in CONTRACTS:
        if contract["bindingSelector"](bindings):
            categories.add(contract["category"])
    return categories


def build_report(root: Path, runtime_tuning: Path, runtime_config: Path, gpu_triangle: Path) -> dict[str, Any]:
    data = json.loads(runtime_tuning.read_text(encoding="utf-8"))
    header_text = runtime_config.read_text(encoding="utf-8")
    source_text = gpu_triangle.read_text(encoding="utf-8")
    bindings = data.get("inputBindings", [])
    errors: list[str] = []
    contracts: list[dict[str, Any]] = []

    if not isinstance(bindings, list) or not bindings:
        errors.append("inputBindings must be a non-empty array")
        bindings = []

    data_categories = {binding.get("category") for binding in bindings if isinstance(binding, dict)}
    unknown_categories = sorted(category for category in data_categories - _covered_categories(bindings) if isinstance(category, str))
    for category in unknown_categories:
        errors.append(f"input binding category has no dispatch contract: {category}")

    cross_category_header_symbols = [
        "enum class InputDispatchRoute",
        "struct InputDispatchBindingConfig",
        "kInputDispatchBindings",
        "kInputDispatchBindingCount",
        "inputDispatchRouteForKey",
    ]
    for symbol in _missing_symbols(header_text, cross_category_header_symbols):
        errors.append(f"cross-category dispatch missing generated header symbol: {symbol}")
    for symbol in [
        "applyGeneratedInputDispatch(WindowState& state, HWND hwnd, WPARAM key, const char* logReason)",
        "runtime_config::inputDispatchRouteForKey(static_cast<int32>(key), route)",
    ]:
        if symbol not in source_text:
            errors.append(f"cross-category dispatch missing runtime consumer symbol: {symbol}")

    for contract in CONTRACTS:
        selected = contract["bindingSelector"](bindings)
        contract_errors: list[str] = []
        if not selected:
            contract_errors.append(f"{contract['id']} has no input bindings")

        missing_header = _missing_symbols(header_text, contract["headerSymbols"])
        missing_runtime = _missing_symbols(source_text, contract["runtimeSymbols"])
        for symbol in missing_header:
            contract_errors.append(f"{contract['id']} missing generated header symbol: {symbol}")
        for symbol in missing_runtime:
            contract_errors.append(f"{contract['id']} missing runtime consumer symbol: {symbol}")

        value_field = contract.get("valueField")
        if value_field:
            for binding in selected:
                value = binding.get(value_field)
                if isinstance(value, str) and value not in header_text:
                    contract_errors.append(f"{contract['id']} missing generated value for {value_field}: {value}")

        action_handle = contract.get("actionHandle")
        if action_handle:
            for binding in selected:
                action = binding.get("action")
                if isinstance(action, str):
                    symbol = f"{action_handle}::{cpp_identifier(action)}"
                    if symbol not in header_text or symbol not in source_text:
                        contract_errors.append(f"{contract['id']} missing generated/runtime action handle: {symbol}")

        contracts.append({
            "id": contract["id"],
            "category": contract["category"],
            "bindingCount": len(selected),
            "actions": sorted({binding.get("action") for binding in selected if isinstance(binding.get("action"), str)}),
            "status": "pass" if not contract_errors else "fail",
            "errors": contract_errors,
        })
        errors.extend(contract_errors)

    return {
        "status": "pass" if not errors else "fail",
        "counts": {
            "contracts": len(contracts),
            "bindings": len(bindings),
            "failedContracts": sum(1 for contract in contracts if contract["status"] == "fail"),
            "unknownCategories": len(unknown_categories),
        },
        "inputs": {
            "runtimeTuning": _repo_relative(root, runtime_tuning),
            "runtimeConfig": _repo_relative(root, runtime_config),
            "runtimeSource": _repo_relative(root, gpu_triangle),
        },
        "contracts": contracts,
        "errors": errors,
    }


def main() -> int:
    root = repo_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-tuning", type=Path, default=root / "data" / "runtime-tuning.json")
    parser.add_argument("--runtime-config", type=Path, default=root / "build" / "generated" / "include" / "vksample" / "RuntimeConfig.hpp")
    parser.add_argument("--gpu-triangle", type=Path, default=root / "src" / "GpuTriangle.cpp")
    parser.add_argument("--output", type=Path, default=root / "build" / "qa" / "input-dispatch-contract.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    report = build_report(root, args.runtime_tuning, args.runtime_config, args.gpu_triangle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "report": str(args.output.relative_to(root)) if args.output.is_relative_to(root) else str(args.output),
        "errors": report["errors"],
    }))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
