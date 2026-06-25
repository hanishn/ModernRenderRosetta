#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
import math


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "runtime-tuning.json"
HEADER_PATH = ROOT / "build" / "generated" / "include" / "vksample" / "RuntimeConfig.hpp"
HLSL_PATH = ROOT / "build" / "generated" / "shaders" / "RuntimeMaterialConfig.hlsl"


def require_keys(path: str, data: dict[str, Any], keys: list[str]) -> list[str]:
    return [f"{path} missing required key: {key}" for key in keys if key not in data]


def require_number(path: str, value: Any) -> list[str]:
    return [] if isinstance(value, (int, float)) and not isinstance(value, bool) else [f"{path} must be a number"]


def require_int(path: str, value: Any, minimum: int) -> list[str]:
    if not isinstance(value, int) or isinstance(value, bool):
        return [f"{path} must be an integer"]
    return [] if value >= minimum else [f"{path} must be >= {minimum}"]


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_range(name: str, minimum: Any, maximum: Any) -> list[str]:
    if not is_number(minimum) or not is_number(maximum):
        return []
    return [] if minimum <= maximum else [f"{name} minimum must be <= maximum"]


def check_in_range(name: str, value: Any, minimum: Any, maximum: Any) -> list[str]:
    if not is_number(value) or not is_number(minimum) or not is_number(maximum):
        return []
    return [] if minimum <= value <= maximum else [f"{name} must be within {minimum}..{maximum}"]


def check_vec_range(name: str, values: Any, minimum: Any, maximum: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    errors: list[str] = []
    for index, value in enumerate(values):
        errors.extend(check_in_range(f"{name}[{index}]", value, minimum, maximum))
    return errors


def require_vec3(path: str, value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) != 3:
        return [f"{path} must be a 3-number array"]
    errors: list[str] = []
    for index, item in enumerate(value):
        errors.extend(require_number(f"{path}[{index}]", item))
    return errors


def require_rgb8(path: str, value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) != 3:
        return [f"{path} must be a 3-integer RGB array"]
    errors: list[str] = []
    for index, item in enumerate(value):
        errors.extend(require_int(f"{path}[{index}]", item, 0))
        if isinstance(item, int) and not isinstance(item, bool) and item > 255:
            errors.append(f"{path}[{index}] must be <= 255")
    return errors


def require_vec2(path: str, value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) != 2:
        return [f"{path} must be a 2-number array"]
    errors: list[str] = []
    for index, item in enumerate(value):
        errors.extend(require_number(f"{path}[{index}]", item))
    return errors


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    errors.extend(require_keys("$", data, [
        "scenes", "renderModes", "viewPresets", "appDefaults", "gpuDefaults", "lightingDefaults",
        "materialDefaults", "materialPresets", "textureAtlas", "sceneGeometry", "inputBindings", "commandLineUsage", "commandLineOptions",
        "scenarioRenderOptions", "statsHud", "logCategories", "resourceLabels", "diagnosticMessages", "fileFormatContracts", "clearColor", "camera",
        "animation", "limits",
    ]))
    for key in ("scenes", "renderModes"):
        values = data.get(key)
        if not isinstance(values, list) or not values or not all(isinstance(item, str) and item for item in values):
            errors.append(f"{key} must be a non-empty string array")
        elif len(set(values)) != len(values):
            errors.append(f"{key} must not contain duplicates")
    presets = data.get("viewPresets")
    if not isinstance(presets, list) or not presets:
        errors.append("viewPresets must be a non-empty array")
    else:
        names: list[str] = []
        for index, preset in enumerate(presets):
            if not isinstance(preset, dict):
                errors.append(f"viewPresets[{index}] must be an object")
                continue
            errors.extend(require_keys(f"viewPresets[{index}]", preset, ["name", "yaw", "pitch"]))
            if not isinstance(preset.get("name"), str) or not preset.get("name"):
                errors.append(f"viewPresets[{index}].name must be a non-empty string")
            else:
                names.append(preset["name"])
            errors.extend(require_number(f"viewPresets[{index}].yaw", preset.get("yaw")))
            errors.extend(require_number(f"viewPresets[{index}].pitch", preset.get("pitch")))
        if len(set(names)) != len(names):
            errors.append("viewPresets must not contain duplicate names")
        if "custom" not in names:
            errors.append("viewPresets must include custom")
    app = data.get("appDefaults", {})
    if isinstance(app, dict):
        errors.extend(require_keys("appDefaults", app, ["scene", "viewPreset", "frames", "width", "height", "holdSeconds"]))
        if app.get("scene") not in data.get("scenes", []):
            errors.append("appDefaults.scene must be listed in scenes")
        if app.get("viewPreset") not in names:
            errors.append("appDefaults.viewPreset must be listed in viewPresets")
        if app.get("viewPreset") == "custom":
            errors.append("appDefaults.viewPreset must not be custom")
        errors.extend(require_int("appDefaults.frames", app.get("frames"), 1))
        errors.extend(require_int("appDefaults.width", app.get("width"), 1))
        errors.extend(require_int("appDefaults.height", app.get("height"), 1))
        errors.extend(require_int("appDefaults.holdSeconds", app.get("holdSeconds"), 0))
    else:
        errors.append("appDefaults must be an object")
    gpu = data.get("gpuDefaults", {})
    if isinstance(gpu, dict):
        errors.extend(require_keys("gpuDefaults", gpu, ["frames", "width", "height"]))
        errors.extend(require_int("gpuDefaults.frames", gpu.get("frames"), 1))
        errors.extend(require_int("gpuDefaults.width", gpu.get("width"), 1))
        errors.extend(require_int("gpuDefaults.height", gpu.get("height"), 1))
    else:
        errors.append("gpuDefaults must be an object")
    lighting = data.get("lightingDefaults", {})
    if isinstance(lighting, dict):
        errors.extend(require_vec3("lightingDefaults.direction", lighting.get("direction")))
        errors.extend(require_number("lightingDefaults.ambient", lighting.get("ambient")))
        errors.extend(require_number("lightingDefaults.diffuse", lighting.get("diffuse")))
    else:
        errors.append("lightingDefaults must be an object")
    material = data.get("materialDefaults", {})
    if isinstance(material, dict):
        errors.extend(require_vec3("materialDefaults.tint", material.get("tint")))
        errors.extend(require_number("materialDefaults.textureMix", material.get("textureMix")))
        errors.extend(require_number("materialDefaults.emissive", material.get("emissive")))
    else:
        errors.append("materialDefaults must be an object")
    material_presets = data.get("materialPresets")
    if not isinstance(material_presets, list) or not material_presets:
        errors.append("materialPresets must be a non-empty array")
    else:
        names: list[str] = []
        texture_set_indexes: list[int] = []
        for index, preset in enumerate(material_presets):
            if not isinstance(preset, dict):
                errors.append(f"materialPresets[{index}] must be an object")
                continue
            errors.extend(require_keys(f"materialPresets[{index}]", preset, ["name", "tint", "textureMix", "emissive", "textureSetIndex"]))
            if not isinstance(preset.get("name"), str) or not preset.get("name"):
                errors.append(f"materialPresets[{index}].name must be a non-empty string")
            else:
                names.append(preset["name"])
            errors.extend(require_vec3(f"materialPresets[{index}].tint", preset.get("tint")))
            errors.extend(require_number(f"materialPresets[{index}].textureMix", preset.get("textureMix")))
            errors.extend(require_number(f"materialPresets[{index}].emissive", preset.get("emissive")))
            texture_set_index = preset.get("textureSetIndex")
            errors.extend(require_int(f"materialPresets[{index}].textureSetIndex", texture_set_index, 0))
            if isinstance(texture_set_index, int) and not isinstance(texture_set_index, bool):
                texture_set_indexes.append(texture_set_index)
        if len(set(names)) != len(names):
            errors.append("materialPresets must not contain duplicate names")
        if len(set(texture_set_indexes)) != len(texture_set_indexes):
            errors.append("materialPresets must not contain duplicate textureSetIndex values")
    texture_atlas = data.get("textureAtlas")
    if isinstance(texture_atlas, dict):
        errors.extend(require_keys("textureAtlas", texture_atlas, ["columns", "rows", "tileSize"]))
        errors.extend(require_int("textureAtlas.columns", texture_atlas.get("columns"), 1))
        errors.extend(require_int("textureAtlas.rows", texture_atlas.get("rows"), 1))
        errors.extend(require_int("textureAtlas.tileSize", texture_atlas.get("tileSize"), 1))
        texture_set_count = texture_atlas.get("columns", 0) * texture_atlas.get("rows", 0)
        if isinstance(material_presets, list) and len(material_presets) > texture_set_count:
            errors.append("materialPresets count must fit inside textureAtlas columns * rows")
        if isinstance(material_presets, list) and len(material_presets) != texture_set_count:
            errors.append("materialPresets count must exactly match textureAtlas columns * rows")
        for index in texture_set_indexes:
            if index >= texture_set_count:
                errors.append(f"materialPresets textureSetIndex {index} exceeds texture atlas set count {texture_set_count}")
    else:
        errors.append("textureAtlas must be an object")
    limits = data.get("limits", {})
    camera = data.get("camera", {})
    animation = data.get("animation", {})
    if isinstance(camera, dict):
        errors.extend(check_range("camera.distance", camera.get("distanceMin"), camera.get("distanceMax")))
        errors.extend(check_range("camera.fovDegrees", camera.get("fovMinDegrees"), camera.get("fovMaxDegrees")))
        errors.extend(check_range("camera.yawRadians", camera.get("yawMinRadians"), camera.get("yawMaxRadians")))
        errors.extend(check_range("camera.pitchRadians", camera.get("pitchMinRadians"), camera.get("pitchMaxRadians")))
        errors.extend(check_in_range("camera.defaultDistance", camera.get("defaultDistance"), camera.get("distanceMin"), camera.get("distanceMax")))
        errors.extend(check_in_range("camera.defaultFovDegrees", camera.get("defaultFovDegrees"), camera.get("fovMinDegrees"), camera.get("fovMaxDegrees")))
        errors.extend(check_in_range("camera.defaultYawRadians", camera.get("defaultYawRadians"), camera.get("yawMinRadians"), camera.get("yawMaxRadians")))
        errors.extend(check_in_range("camera.defaultPitchRadians", camera.get("defaultPitchRadians"), camera.get("pitchMinRadians"), camera.get("pitchMaxRadians")))
        for key in ("distanceStep", "fovStepDegrees", "orbitStepRadians"):
            if is_number(camera.get(key)) and camera[key] <= 0:
                errors.append(f"camera.{key} must be > 0")
    if isinstance(animation, dict):
        errors.extend(check_range("animation.speed", animation.get("speedMin"), animation.get("speedMax")))
        errors.extend(check_in_range("animation.defaultSpeed", animation.get("defaultSpeed"), animation.get("speedMin"), animation.get("speedMax")))
        for key in ("defaultTimeSeconds", "visibleFrameClampSeconds", "pausedStepSeconds", "rotationRadiansPerSecond", "headlessBaseAngleRadians", "headlessFrameStepSeconds", "headlessFrameAngleStepRadians"):
            if is_number(animation.get(key)) and animation[key] < 0:
                errors.append(f"animation.{key} must be >= 0")
    if isinstance(limits, dict):
        for prefix in ("clearColor", "materialTint", "materialTextureMix", "materialEmissive", "light"):
            errors.extend(check_range(f"limits.{prefix}", limits.get(f"{prefix}Min"), limits.get(f"{prefix}Max")))
        errors.extend(check_vec_range("clearColor", data.get("clearColor"), limits.get("clearColorMin"), limits.get("clearColorMax")))
        if isinstance(material, dict):
            errors.extend(check_vec_range("materialDefaults.tint", material.get("tint"), limits.get("materialTintMin"), limits.get("materialTintMax")))
            errors.extend(check_in_range("materialDefaults.textureMix", material.get("textureMix"), limits.get("materialTextureMixMin"), limits.get("materialTextureMixMax")))
            errors.extend(check_in_range("materialDefaults.emissive", material.get("emissive"), limits.get("materialEmissiveMin"), limits.get("materialEmissiveMax")))
        if isinstance(material_presets, list):
            for index, preset in enumerate(material_presets):
                if isinstance(preset, dict):
                    errors.extend(check_vec_range(f"materialPresets[{index}].tint", preset.get("tint"), limits.get("materialTintMin"), limits.get("materialTintMax")))
                    errors.extend(check_in_range(f"materialPresets[{index}].textureMix", preset.get("textureMix"), limits.get("materialTextureMixMin"), limits.get("materialTextureMixMax")))
                    errors.extend(check_in_range(f"materialPresets[{index}].emissive", preset.get("emissive"), limits.get("materialEmissiveMin"), limits.get("materialEmissiveMax")))
        if isinstance(lighting, dict):
            errors.extend(check_in_range("lightingDefaults.ambient", lighting.get("ambient"), limits.get("lightMin"), limits.get("lightMax")))
            errors.extend(check_in_range("lightingDefaults.diffuse", lighting.get("diffuse"), limits.get("lightMin"), limits.get("lightMax")))
        if is_number(limits.get("lightStep")) and limits["lightStep"] <= 0:
            errors.append("limits.lightStep must be > 0")
    scene_geometry = data.get("sceneGeometry")
    if not isinstance(scene_geometry, list) or not scene_geometry:
        errors.append("sceneGeometry must be a non-empty array")
    else:
        scene_names = data.get("scenes", [])
        geometry_names: list[str] = []
        scene_by_name = {}
        material_count = len(material_presets) if isinstance(material_presets, list) else 0
        for index, scene in enumerate(scene_geometry):
            if not isinstance(scene, dict):
                errors.append(f"sceneGeometry[{index}] must be an object")
                continue
            errors.extend(require_keys(f"sceneGeometry[{index}]", scene, ["name", "rotates", "instances"]))
            name = scene.get("name")
            if not isinstance(name, str) or not name:
                errors.append(f"sceneGeometry[{index}].name must be a non-empty string")
            else:
                geometry_names.append(name)
                scene_by_name[name] = scene
            if not isinstance(scene.get("rotates"), bool):
                errors.append(f"sceneGeometry[{index}].rotates must be a boolean")
            base = scene.get("baseGeometry")
            if base is not None and (not isinstance(base, str) or not base):
                errors.append(f"sceneGeometry[{index}].baseGeometry must be a non-empty string")
            if base is None:
                vertices = scene.get("vertices")
                indices = scene.get("indices")
                if not isinstance(vertices, list) or not vertices:
                    errors.append(f"sceneGeometry[{index}].vertices must be a non-empty array")
                else:
                    for vertex_index, vertex in enumerate(vertices):
                        if not isinstance(vertex, dict):
                            errors.append(f"sceneGeometry[{index}].vertices[{vertex_index}] must be an object")
                            continue
                        errors.extend(require_keys(f"sceneGeometry[{index}].vertices[{vertex_index}]", vertex, ["position", "normal", "color", "uv"]))
                        errors.extend(require_vec3(f"sceneGeometry[{index}].vertices[{vertex_index}].position", vertex.get("position")))
                        errors.extend(require_vec3(f"sceneGeometry[{index}].vertices[{vertex_index}].normal", vertex.get("normal")))
                        errors.extend(require_vec3(f"sceneGeometry[{index}].vertices[{vertex_index}].color", vertex.get("color")))
                        errors.extend(require_vec2(f"sceneGeometry[{index}].vertices[{vertex_index}].uv", vertex.get("uv")))
                        normal = vertex.get("normal")
                        if isinstance(normal, list) and len(normal) == 3 and all(is_number(item) for item in normal):
                            length = math.sqrt(sum(float(item) * float(item) for item in normal))
                            if abs(length - 1.0) > 0.001:
                                errors.append(f"sceneGeometry[{index}].vertices[{vertex_index}].normal must be unit length")
                        errors.extend(check_vec_range(f"sceneGeometry[{index}].vertices[{vertex_index}].color", vertex.get("color"), 0.0, 1.0))
                        errors.extend(check_vec_range(f"sceneGeometry[{index}].vertices[{vertex_index}].uv", vertex.get("uv"), 0.0, 1.0))
                    if len(vertices) > 65535:
                        errors.append(f"sceneGeometry[{index}].vertices must fit uint16 indices")
                if not isinstance(indices, list) or not indices:
                    errors.append(f"sceneGeometry[{index}].indices must be a non-empty array")
                else:
                    if len(indices) % 3 != 0:
                        errors.append(f"sceneGeometry[{index}].indices must contain complete triangles")
                    vertex_count = len(vertices) if isinstance(vertices, list) else 0
                    for index_index, item in enumerate(indices):
                        errors.extend(require_int(f"sceneGeometry[{index}].indices[{index_index}]", item, 0))
                        if isinstance(item, int) and not isinstance(item, bool) and vertex_count > 0 and item >= vertex_count:
                            errors.append(f"sceneGeometry[{index}].indices[{index_index}] references missing vertex {item}")
            instances = scene.get("instances")
            if not isinstance(instances, list):
                errors.append(f"sceneGeometry[{index}].instances must be an array")
            else:
                for instance_index, instance in enumerate(instances):
                    if not isinstance(instance, dict):
                        errors.append(f"sceneGeometry[{index}].instances[{instance_index}] must be an object")
                        continue
                    errors.extend(require_keys(f"sceneGeometry[{index}].instances[{instance_index}]", instance, ["offset", "scale", "spinOffset", "materialId"]))
                    errors.extend(require_vec3(f"sceneGeometry[{index}].instances[{instance_index}].offset", instance.get("offset")))
                    errors.extend(require_number(f"sceneGeometry[{index}].instances[{instance_index}].scale", instance.get("scale")))
                    errors.extend(require_number(f"sceneGeometry[{index}].instances[{instance_index}].spinOffset", instance.get("spinOffset")))
                    errors.extend(require_int(f"sceneGeometry[{index}].instances[{instance_index}].materialId", instance.get("materialId"), 0))
                    if is_number(instance.get("scale")) and instance["scale"] <= 0:
                        errors.append(f"sceneGeometry[{index}].instances[{instance_index}].scale must be > 0")
                    material_id = instance.get("materialId")
                    if isinstance(material_id, int) and not isinstance(material_id, bool) and material_count > 0 and material_id >= material_count:
                        errors.append(f"sceneGeometry[{index}].instances[{instance_index}].materialId exceeds material preset count")
        if len(set(geometry_names)) != len(geometry_names):
            errors.append("sceneGeometry must not contain duplicate names")
        if isinstance(scene_names, list) and set(geometry_names) != set(scene_names):
            errors.append("sceneGeometry names must exactly match scenes")
        for index, scene in enumerate(scene_geometry):
            if not isinstance(scene, dict):
                continue
            base = scene.get("baseGeometry")
            name = scene.get("name")
            if isinstance(base, str):
                if base == name:
                    errors.append(f"sceneGeometry[{index}].baseGeometry must not reference itself")
                if base not in scene_by_name:
                    errors.append(f"sceneGeometry[{index}].baseGeometry references missing scene {base}")
    input_bindings = data.get("inputBindings")
    if not isinstance(input_bindings, list) or not input_bindings:
        errors.append("inputBindings must be a non-empty array")
    else:
        render_modes = data.get("renderModes") if isinstance(data.get("renderModes"), list) else []
        render_mode_names = {mode for mode in render_modes if isinstance(mode, str)}
        mapped_render_modes: set[str] = set()
        view_presets = data.get("viewPresets") if isinstance(data.get("viewPresets"), list) else []
        view_preset_names = {preset.get("name") for preset in view_presets if isinstance(preset, dict) and isinstance(preset.get("name"), str)}
        required_view_preset_names = {name for name in view_preset_names if name != "custom"}
        mapped_view_presets: set[str] = set()
        required_camera_actions = {
            "orbit-left", "orbit-right", "orbit-up", "orbit-down", "zoom-in", "zoom-out", "fov-wider", "fov-narrower", "reset",
        }
        mapped_camera_actions: set[str] = set()
        required_animation_actions = {"pause-toggle", "step"}
        mapped_animation_actions: set[str] = set()
        required_light_actions = {
            "light-y-plus", "light-y-minus", "light-x-minus", "light-x-plus", "light-z-plus", "light-z-minus", "ambient-down",
            "ambient-up", "diffuse-down", "diffuse-up",
        }
        mapped_light_actions: set[str] = set()
        required_capture_actions = {"screenshot"}
        mapped_capture_actions: set[str] = set()
        required_window_actions = {"close"}
        mapped_window_actions: set[str] = set()
        binding_keys: set[str] = set()
        actions: set[str] = set()
        aliases: set[str] = set()
        for index, binding in enumerate(input_bindings):
            if not isinstance(binding, dict):
                errors.append(f"inputBindings[{index}] must be an object")
                continue
            errors.extend(require_keys(f"inputBindings[{index}]", binding, ["category", "action", "key", "aliases", "win32Key", "label"]))
            for key in ("category", "action", "key", "win32Key", "label"):
                if not isinstance(binding.get(key), str) or not binding.get(key):
                    errors.append(f"inputBindings[{index}].{key} must be a non-empty string")
            category = binding.get("category")
            action = binding.get("action")
            render_mode = binding.get("renderMode")
            if category == "render":
                if not isinstance(render_mode, str) or not render_mode:
                    errors.append(f"inputBindings[{index}].renderMode must be a non-empty string for render bindings")
                elif render_mode not in render_mode_names:
                    errors.append(f"inputBindings[{index}].renderMode references unknown render mode: {render_mode}")
                elif render_mode in mapped_render_modes:
                    errors.append(f"inputBindings renderMode is duplicated: {render_mode}")
                else:
                    mapped_render_modes.add(render_mode)
            elif "renderMode" in binding:
                errors.append(f"inputBindings[{index}].renderMode is only allowed for render bindings")
            view_preset = binding.get("viewPreset")
            is_camera_view_binding = category == "camera" and isinstance(action, str) and action.startswith("view-")
            if is_camera_view_binding:
                if not isinstance(view_preset, str) or not view_preset:
                    errors.append(f"inputBindings[{index}].viewPreset must be a non-empty string for camera view bindings")
                elif view_preset == "custom":
                    errors.append(f"inputBindings[{index}].viewPreset must not target custom")
                elif view_preset not in view_preset_names:
                    errors.append(f"inputBindings[{index}].viewPreset references unknown view preset: {view_preset}")
                elif view_preset in mapped_view_presets:
                    errors.append(f"inputBindings viewPreset is duplicated: {view_preset}")
                else:
                    mapped_view_presets.add(view_preset)
            elif "viewPreset" in binding:
                errors.append(f"inputBindings[{index}].viewPreset is only allowed for camera view bindings")
            is_camera_action_binding = category == "camera" and isinstance(action, str) and not action.startswith("view-")
            if is_camera_action_binding:
                if action not in required_camera_actions:
                    errors.append(f"inputBindings[{index}].action is not an allowed camera action: {action}")
                elif action in mapped_camera_actions:
                    errors.append(f"inputBindings camera action is duplicated: {action}")
                else:
                    mapped_camera_actions.add(action)
            is_animation_binding = category == "animation" and isinstance(action, str)
            if is_animation_binding:
                if action not in required_animation_actions:
                    errors.append(f"inputBindings[{index}].action is not an allowed animation action: {action}")
                elif action in mapped_animation_actions:
                    errors.append(f"inputBindings animation action is duplicated: {action}")
                else:
                    mapped_animation_actions.add(action)
            is_light_binding = category == "light" and isinstance(action, str)
            if is_light_binding:
                if action not in required_light_actions:
                    errors.append(f"inputBindings[{index}].action is not an allowed light action: {action}")
                elif action in mapped_light_actions:
                    errors.append(f"inputBindings light action is duplicated: {action}")
                else:
                    mapped_light_actions.add(action)
            is_capture_binding = category == "capture" and isinstance(action, str)
            if is_capture_binding:
                if action not in required_capture_actions:
                    errors.append(f"inputBindings[{index}].action is not an allowed capture action: {action}")
                elif action in mapped_capture_actions:
                    errors.append(f"inputBindings capture action is duplicated: {action}")
                else:
                    mapped_capture_actions.add(action)
            is_window_binding = category == "window" and isinstance(action, str)
            if is_window_binding:
                if action not in required_window_actions:
                    errors.append(f"inputBindings[{index}].action is not an allowed window action: {action}")
                elif action in mapped_window_actions:
                    errors.append(f"inputBindings window action is duplicated: {action}")
                else:
                    mapped_window_actions.add(action)
            if isinstance(action, str):
                if action in actions:
                    errors.append(f"inputBindings action is duplicated: {action}")
                actions.add(action)
            key = binding.get("key")
            if isinstance(key, str):
                if key in binding_keys:
                    errors.append(f"inputBindings key is duplicated: {key}")
                binding_keys.add(key)
            binding_aliases = binding.get("aliases")
            if not isinstance(binding_aliases, list):
                errors.append(f"inputBindings[{index}].aliases must be an array")
                continue
            for alias in [key, *binding_aliases]:
                if not isinstance(alias, str) or not alias:
                    errors.append(f"inputBindings[{index}] aliases must be non-empty strings")
                    continue
                if alias in aliases:
                    errors.append(f"inputBindings alias is duplicated: {alias}")
                aliases.add(alias)
            win32_key = binding.get("win32Key")
            allowed_virtual_keys = {
                "VK_LEFT", "VK_UP", "VK_RIGHT", "VK_DOWN", "VK_SPACE", "VK_F1", "VK_F2", "VK_F3", "VK_F4", "VK_OEM_PLUS",
                "VK_OEM_MINUS", "VK_OEM_4", "VK_OEM_6", "VK_ADD", "VK_SUBTRACT", "VK_ESCAPE",
            }
            if isinstance(win32_key, str):
                if win32_key.startswith("char:"):
                    if len(win32_key) != 6:
                        errors.append(f"inputBindings[{index}].win32Key char token must contain exactly one character")
                elif win32_key not in allowed_virtual_keys:
                    errors.append(f"inputBindings[{index}].win32Key is not an allowed virtual key token: {win32_key}")
            alternate_win32_keys = binding.get("alternateWin32Keys", [])
            if not isinstance(alternate_win32_keys, list):
                errors.append(f"inputBindings[{index}].alternateWin32Keys must be an array")
            else:
                seen_alternate_keys: set[str] = set()
                for alternate_index, alternate_key in enumerate(alternate_win32_keys):
                    if not isinstance(alternate_key, str) or not alternate_key:
                        errors.append(f"inputBindings[{index}].alternateWin32Keys[{alternate_index}] must be a non-empty string")
                    elif alternate_key in seen_alternate_keys:
                        errors.append(f"inputBindings[{index}].alternateWin32Keys contains duplicate key: {alternate_key}")
                    elif alternate_key.startswith("char:"):
                        if len(alternate_key) != 6:
                            errors.append(f"inputBindings[{index}].alternateWin32Keys[{alternate_index}] char token must contain exactly one character")
                    elif alternate_key not in allowed_virtual_keys:
                        errors.append(f"inputBindings[{index}].alternateWin32Keys[{alternate_index}] is not an allowed virtual key token: {alternate_key}")
                    seen_alternate_keys.add(alternate_key)
        if render_mode_names and mapped_render_modes != render_mode_names:
            missing = sorted(render_mode_names - mapped_render_modes)
            extra = sorted(mapped_render_modes - render_mode_names)
            if missing:
                errors.append("inputBindings render bindings missing render modes: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings render bindings contain unknown render modes: " + ", ".join(extra))
        if required_view_preset_names and mapped_view_presets != required_view_preset_names:
            missing = sorted(required_view_preset_names - mapped_view_presets)
            extra = sorted(mapped_view_presets - required_view_preset_names)
            if missing:
                errors.append("inputBindings camera view bindings missing view presets: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings camera view bindings contain unknown view presets: " + ", ".join(extra))
        if mapped_camera_actions != required_camera_actions:
            missing = sorted(required_camera_actions - mapped_camera_actions)
            extra = sorted(mapped_camera_actions - required_camera_actions)
            if missing:
                errors.append("inputBindings camera action bindings missing actions: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings camera action bindings contain unknown actions: " + ", ".join(extra))
        if mapped_animation_actions != required_animation_actions:
            missing = sorted(required_animation_actions - mapped_animation_actions)
            extra = sorted(mapped_animation_actions - required_animation_actions)
            if missing:
                errors.append("inputBindings animation action bindings missing actions: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings animation action bindings contain unknown actions: " + ", ".join(extra))
        if mapped_light_actions != required_light_actions:
            missing = sorted(required_light_actions - mapped_light_actions)
            extra = sorted(mapped_light_actions - required_light_actions)
            if missing:
                errors.append("inputBindings light action bindings missing actions: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings light action bindings contain unknown actions: " + ", ".join(extra))
        if mapped_capture_actions != required_capture_actions:
            missing = sorted(required_capture_actions - mapped_capture_actions)
            extra = sorted(mapped_capture_actions - required_capture_actions)
            if missing:
                errors.append("inputBindings capture action bindings missing actions: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings capture action bindings contain unknown actions: " + ", ".join(extra))
        if mapped_window_actions != required_window_actions:
            missing = sorted(required_window_actions - mapped_window_actions)
            extra = sorted(mapped_window_actions - required_window_actions)
            if missing:
                errors.append("inputBindings window action bindings missing actions: " + ", ".join(missing))
            if extra:
                errors.append("inputBindings window action bindings contain unknown actions: " + ", ".join(extra))
    usage_parts = data.get("commandLineUsage")
    command_line_options = data.get("commandLineOptions")
    registered_options: set[str] = set()
    if not isinstance(command_line_options, list) or not command_line_options:
        errors.append("commandLineOptions must be a non-empty array")
    else:
        for index, option in enumerate(command_line_options):
            if not isinstance(option, dict):
                errors.append(f"commandLineOptions[{index}] must be an object")
                continue
            errors.extend(require_keys(f"commandLineOptions[{index}]", option, ["name", "surfaces", "description"]))
            name = option.get("name")
            if not isinstance(name, str) or not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*", name):
                errors.append(f"commandLineOptions[{index}].name must be a CLI option like --example")
            elif name in registered_options:
                errors.append(f"commandLineOptions name is duplicated: {name}")
            elif isinstance(name, str):
                registered_options.add(name)
            surfaces = option.get("surfaces")
            if not isinstance(surfaces, list) or not surfaces or not all(isinstance(surface, str) and surface for surface in surfaces):
                errors.append(f"commandLineOptions[{index}].surfaces must be a non-empty string array")
            elif len(set(surfaces)) != len(surfaces):
                errors.append(f"commandLineOptions[{index}].surfaces must not contain duplicates")
            if not isinstance(option.get("description"), str) or not option.get("description"):
                errors.append(f"commandLineOptions[{index}].description must be a non-empty string")
    if not isinstance(usage_parts, list) or not usage_parts:
        errors.append("commandLineUsage must be a non-empty string array")
    else:
        allowed_placeholders = {"scenes", "renderModes", "viewPresets"}
        for index, part in enumerate(usage_parts):
            if not isinstance(part, str) or not part:
                errors.append(f"commandLineUsage[{index}] must be a non-empty string")
                continue
            for placeholder in re.findall(r"\{([^}]+)\}", part):
                if placeholder not in allowed_placeholders | {"statsHudProfiles"}:
                    errors.append(f"commandLineUsage[{index}] has unknown placeholder: {placeholder}")
            for option_name in re.findall(r"--[A-Za-z0-9][A-Za-z0-9-]*", part):
                if option_name not in registered_options:
                    errors.append(f"commandLineUsage[{index}] references unregistered option: {option_name}")
    scenario_render_options = data.get("scenarioRenderOptions")
    if not isinstance(scenario_render_options, list) or not scenario_render_options:
        errors.append("scenarioRenderOptions must be a non-empty array")
    else:
        allowed_types = {
            "artifact-path", "boolean", "mode", "non-negative-int", "number", "positive-int", "scene", "shader-mode",
            "stats-hud-profile", "string-or-number", "view",
        }
        keys: set[str] = set()
        for index, option in enumerate(scenario_render_options):
            if not isinstance(option, dict):
                errors.append(f"scenarioRenderOptions[{index}] must be an object")
                continue
            errors.extend(require_keys(f"scenarioRenderOptions[{index}]", option, ["key", "type"]))
            key = option.get("key")
            if not isinstance(key, str) or not key:
                errors.append(f"scenarioRenderOptions[{index}].key must be a non-empty string")
            elif key in keys:
                errors.append(f"scenarioRenderOptions key is duplicated: {key}")
            elif isinstance(key, str):
                keys.add(key)
            option_type = option.get("type")
            if option_type not in allowed_types:
                errors.append(f"scenarioRenderOptions[{index}].type is not allowed: {option_type}")
            verifier_option = option.get("verifierOption")
            if verifier_option is not None:
                if not isinstance(verifier_option, str) or not re.fullmatch(r"--[A-Za-z0-9][A-Za-z0-9-]*", verifier_option):
                    errors.append(f"scenarioRenderOptions[{index}].verifierOption must be a CLI option like --example")
                elif verifier_option not in registered_options:
                    errors.append(f"scenarioRenderOptions[{index}].verifierOption is unregistered: {verifier_option}")
    stats_hud = data.get("statsHud")
    if not isinstance(stats_hud, dict):
        errors.append("statsHud must be an object")
    else:
        errors.extend(require_keys("statsHud", stats_hud, [
            "defaultEnabled", "applicationName", "interactiveTitlePrefix", "interactiveTitleSeparator", "fallbackSceneName",
            "animationTitleLabel", "animationPausedLabel", "animationRunningLabel", "cameraDistanceTitleLabel",
            "cameraFovTitleLabel", "cameraYawTitleLabel", "cameraPitchTitleLabel", "lightAmbientTitleLabel",
            "lightDiffuseTitleLabel", "windowTitlePrefix", "disabledTitle", "separator", "labelValueSeparator",
            "sampleIntervalFrames", "sampleWindowFrames", "defaultProfile", "profiles", "overlay", "metrics",
        ]))
        if not isinstance(stats_hud.get("defaultEnabled"), bool):
            errors.append("statsHud.defaultEnabled must be a boolean")
        for key in (
            "applicationName", "interactiveTitlePrefix", "fallbackSceneName", "animationTitleLabel", "animationPausedLabel",
            "animationRunningLabel", "cameraDistanceTitleLabel", "cameraFovTitleLabel", "cameraYawTitleLabel",
            "cameraPitchTitleLabel", "lightAmbientTitleLabel", "lightDiffuseTitleLabel", "windowTitlePrefix", "disabledTitle",
        ):
            if not isinstance(stats_hud.get(key), str) or not stats_hud.get(key):
                errors.append(f"statsHud.{key} must be a non-empty string")
        for key in ("interactiveTitleSeparator", "separator", "labelValueSeparator"):
            if not isinstance(stats_hud.get(key), str):
                errors.append(f"statsHud.{key} must be a string")
        errors.extend(require_int("statsHud.sampleIntervalFrames", stats_hud.get("sampleIntervalFrames"), 1))
        errors.extend(require_int("statsHud.sampleWindowFrames", stats_hud.get("sampleWindowFrames"), 1))
        overlay = stats_hud.get("overlay")
        if not isinstance(overlay, dict):
            errors.append("statsHud.overlay must be an object")
        else:
            errors.extend(require_keys("statsHud.overlay", overlay, [
                "x", "y", "width", "height", "fontScale", "paddingX", "paddingY", "textColor", "backgroundColor",
            ]))
            errors.extend(require_int("statsHud.overlay.x", overlay.get("x"), 0))
            errors.extend(require_int("statsHud.overlay.y", overlay.get("y"), 0))
            errors.extend(require_int("statsHud.overlay.width", overlay.get("width"), 1))
            errors.extend(require_int("statsHud.overlay.height", overlay.get("height"), 1))
            errors.extend(require_int("statsHud.overlay.fontScale", overlay.get("fontScale"), 1))
            errors.extend(require_int("statsHud.overlay.paddingX", overlay.get("paddingX"), 0))
            errors.extend(require_int("statsHud.overlay.paddingY", overlay.get("paddingY"), 0))
            errors.extend(require_rgb8("statsHud.overlay.textColor", overlay.get("textColor")))
            errors.extend(require_rgb8("statsHud.overlay.backgroundColor", overlay.get("backgroundColor")))
        metrics = stats_hud.get("metrics")
        allowed_metric_sources = {"fps", "triangles", "cpu-ms", "gpu-ms", "frame"}
        allowed_metric_aggregations = {"instant", "average", "minimum", "maximum"}
        metric_ids: set[str] = set()
        if not isinstance(metrics, list) or not metrics:
            errors.append("statsHud.metrics must be a non-empty array")
        else:
            for index, metric in enumerate(metrics):
                if not isinstance(metric, dict):
                    errors.append(f"statsHud.metrics[{index}] must be an object")
                    continue
                errors.extend(require_keys(f"statsHud.metrics[{index}]", metric, ["id", "label", "unit", "precision", "source", "aggregation"]))
                metric_id = metric.get("id")
                if not isinstance(metric_id, str) or not metric_id:
                    errors.append(f"statsHud.metrics[{index}].id must be a non-empty string")
                elif metric_id in metric_ids:
                    errors.append(f"statsHud metric id is duplicated: {metric_id}")
                else:
                    metric_ids.add(metric_id)
                for key in ("label", "unit", "source", "aggregation"):
                    if not isinstance(metric.get(key), str):
                        errors.append(f"statsHud.metrics[{index}].{key} must be a string")
                source = metric.get("source")
                if isinstance(source, str) and source not in allowed_metric_sources:
                    errors.append(f"statsHud.metrics[{index}].source is not supported: {source}")
                aggregation = metric.get("aggregation")
                if isinstance(aggregation, str) and aggregation not in allowed_metric_aggregations:
                    errors.append(f"statsHud.metrics[{index}].aggregation is not supported: {aggregation}")
                if source in {"triangles", "frame"} and aggregation in {"average", "minimum", "maximum"}:
                    errors.append(f"statsHud.metrics[{index}] cannot aggregate source: {source}")
                errors.extend(require_int(f"statsHud.metrics[{index}].precision", metric.get("precision"), 0))
        profile_names: set[str] = set()
        profiles = stats_hud.get("profiles")
        if not isinstance(profiles, list) or not profiles:
            errors.append("statsHud.profiles must be a non-empty array")
        else:
            for index, profile in enumerate(profiles):
                if not isinstance(profile, dict):
                    errors.append(f"statsHud.profiles[{index}] must be an object")
                    continue
                errors.extend(require_keys(f"statsHud.profiles[{index}]", profile, ["name", "metrics"]))
                name = profile.get("name")
                if not isinstance(name, str) or not name:
                    errors.append(f"statsHud.profiles[{index}].name must be a non-empty string")
                elif name in profile_names:
                    errors.append(f"statsHud profile name is duplicated: {name}")
                else:
                    profile_names.add(name)
                profile_metrics = profile.get("metrics")
                if not isinstance(profile_metrics, list) or not profile_metrics:
                    errors.append(f"statsHud.profiles[{index}].metrics must be a non-empty array")
                else:
                    seen_profile_metrics: set[str] = set()
                    for metric_index, metric_id in enumerate(profile_metrics):
                        if not isinstance(metric_id, str) or not metric_id:
                            errors.append(f"statsHud.profiles[{index}].metrics[{metric_index}] must be a non-empty string")
                        elif metric_id not in metric_ids:
                            errors.append(f"statsHud.profiles[{index}].metrics[{metric_index}] references unknown metric: {metric_id}")
                        elif metric_id in seen_profile_metrics:
                            errors.append(f"statsHud.profiles[{index}].metrics[{metric_index}] is duplicated: {metric_id}")
                        else:
                            seen_profile_metrics.add(metric_id)
        default_profile = stats_hud.get("defaultProfile")
        if not isinstance(default_profile, str) or not default_profile:
            errors.append("statsHud.defaultProfile must be a non-empty string")
        elif default_profile not in profile_names:
            errors.append("statsHud.defaultProfile must reference a defined profile")
        glyphs = stats_hud.get("glyphs")
        if not isinstance(glyphs, dict):
            errors.append("statsHud.glyphs must be an object")
        else:
            errors.extend(require_keys("statsHud.glyphs", glyphs, ["width", "height", "advance", "fallback", "characters"]))
            errors.extend(require_int("statsHud.glyphs.width", glyphs.get("width"), 1))
            errors.extend(require_int("statsHud.glyphs.height", glyphs.get("height"), 1))
            errors.extend(require_int("statsHud.glyphs.advance", glyphs.get("advance"), 1))
            fallback = glyphs.get("fallback")
            if not isinstance(fallback, str) or len(fallback) != 1:
                errors.append("statsHud.glyphs.fallback must be one character")
            characters = glyphs.get("characters")
            glyph_width = glyphs.get("width")
            glyph_height = glyphs.get("height")
            glyph_chars: set[str] = set()
            if not isinstance(characters, list) or not characters:
                errors.append("statsHud.glyphs.characters must be a non-empty array")
            else:
                for index, glyph in enumerate(characters):
                    if not isinstance(glyph, dict):
                        errors.append(f"statsHud.glyphs.characters[{index}] must be an object")
                        continue
                    errors.extend(require_keys(f"statsHud.glyphs.characters[{index}]", glyph, ["char", "rows"]))
                    char = glyph.get("char")
                    if not isinstance(char, str) or len(char) != 1:
                        errors.append(f"statsHud.glyphs.characters[{index}].char must be one character")
                    elif char in glyph_chars:
                        errors.append(f"statsHud glyph char is duplicated: {char}")
                    else:
                        glyph_chars.add(char)
                    rows = glyph.get("rows")
                    if not isinstance(rows, list):
                        errors.append(f"statsHud.glyphs.characters[{index}].rows must be an array")
                        continue
                    if isinstance(glyph_height, int) and not isinstance(glyph_height, bool) and len(rows) != glyph_height:
                        errors.append(f"statsHud.glyphs.characters[{index}].rows must contain {glyph_height} rows")
                    for row_index, row in enumerate(rows):
                        if not isinstance(row, str):
                            errors.append(f"statsHud.glyphs.characters[{index}].rows[{row_index}] must be a string")
                            continue
                        if isinstance(glyph_width, int) and not isinstance(glyph_width, bool) and len(row) != glyph_width:
                            errors.append(f"statsHud.glyphs.characters[{index}].rows[{row_index}] must be {glyph_width} columns")
                        if any(ch not in "01" for ch in row):
                            errors.append(f"statsHud.glyphs.characters[{index}].rows[{row_index}] must contain only 0 or 1")
                if isinstance(fallback, str) and len(fallback) == 1 and fallback not in glyph_chars:
                    errors.append("statsHud.glyphs.fallback must reference a defined glyph")
    log_categories = data.get("logCategories")
    log_category_keys = [
        "appLifecycle",
        "rendererDeviceAdapter",
        "rendererFrameMetrics",
        "rendererStatsHud",
        "rendererRenderGraphContract",
        "rendererMaterialState",
        "rendererResourceLabel",
        "rendererResourceLeak",
        "rendererResourceLifecycle",
        "rendererResourceMemory",
        "rendererValidationMessage",
        "rendererValidationStatus",
    ]
    if not isinstance(log_categories, dict):
        errors.append("logCategories must be an object")
    else:
        errors.extend(require_keys("logCategories", log_categories, log_category_keys))
        seen_log_categories: set[str] = set()
        for key in log_category_keys:
            category = log_categories.get(key)
            if not isinstance(category, str) or not category:
                errors.append(f"logCategories.{key} must be a non-empty string")
            elif category in seen_log_categories:
                errors.append(f"logCategories category is duplicated: {category}")
            else:
                seen_log_categories.add(category)
    resource_labels = data.get("resourceLabels")
    resource_label_keys = [
        "sceneVertexBuffer",
        "sceneIndexBuffer",
        "cameraUniformBuffer",
        "cameraUniformBufferFramePrefix",
        "lightingUniformBuffer",
        "lightingUniformBufferFramePrefix",
        "instanceTransformBuffer",
        "instanceTransformBufferFramePrefix",
        "swapchainReadbackBuffer",
        "statsHudOverlayUploadBuffer",
        "offscreenReadbackBuffer",
        "defaultGpuBuffer",
        "defaultReadbackBuffer",
        "vmaAllocator",
        "offscreenColorImage",
        "depthImageResource",
        "proceduralTextureImage",
        "proceduralTextureStagingBuffer",
    ]
    if not isinstance(resource_labels, dict):
        errors.append("resourceLabels must be an object")
    else:
        errors.extend(require_keys("resourceLabels", resource_labels, resource_label_keys))
        seen_resource_labels: set[str] = set()
        for key in resource_label_keys:
            label = resource_labels.get(key)
            if not isinstance(label, str) or not label:
                errors.append(f"resourceLabels.{key} must be a non-empty string")
            elif label in seen_resource_labels:
                errors.append(f"resourceLabels label is duplicated: {label}")
            else:
                seen_resource_labels.add(label)
    diagnostic_messages = data.get("diagnosticMessages")
    diagnostic_message_keys = [
        "gpuStartupPath",
        "sceneGeometryPrefix",
        "statsHudOverlayCreated",
        "cameraControlsPrefix",
        "controlsCloseSuffix",
        "renderModeControlsPrefix",
        "lightControlsPrefix",
        "animationControlsPrefix",
        "captureControlsPrefix",
        "manualInputIsolated",
        "statsHudPrefix",
        "statsHudEnabled",
        "statsHudDisabled",
        "cameraPresetInitialPrefix",
        "animationSpeedPrefix",
        "initialReason",
        "deviceSelectedPrefix",
        "validationStatusPrefix",
        "validationMessagePrefix",
        "validationEnabled",
        "validationUnavailable",
        "validationNotRequested",
        "debugMessengerCreated",
        "vmaAllocatorCreated",
        "vertexBufferCreated",
        "indexBufferCreated",
        "instanceTransformBufferCreated",
        "cameraUniformBufferCreated",
        "lightingUniformBufferCreated",
        "textureDescriptorSetCreated",
        "depthImageCreated",
        "initialGraphicsPipelineVariantCreated",
        "graphicsPipelineCreated",
        "readbackBufferCreated",
        "offscreenImageCreatedPrefix",
        "headlessOffscreenShutdownComplete",
        "materialPrefix",
        "materialPresetPrefix",
        "materialPresetSeparator",
        "materialSceneIdCountPrefix",
        "materialTextureSetPrefix",
        "materialAtlasTilePrefix",
        "renderObjectsCountPrefix",
        "renderObjectsSourceInstancesPrefix",
        "renderObjectsMaterialIdCountPrefix",
        "frameResourceRingPrefix",
        "frameResourceCameraBuffersPrefix",
        "frameResourceLightingBuffersPrefix",
        "frameResourceInstanceBuffersPrefix",
        "frameResourceDescriptorSetsPrefix",
        "lightingDirectionPrefix",
        "lightingAmbientPrefix",
        "lightingDiffusePrefix",
        "lightingModePrefix",
        "sceneUsesRotatingInstanceTransforms",
        "sceneInstanceCountPrefix",
        "animationInitialTimePrefix",
        "screenshotRequestedCapturePrefix",
        "screenshotMetadataSidecarPrefix",
        "screenshotHotkeyCapturePrefix",
        "screenshotHotkeyCaptureSeparator",
        "screenshotReadbackPrefix",
        "screenshotErrorDimensionsMustBePositive",
        "screenshotErrorOutputOpenFailed",
        "screenshotOffscreenFrameDumpPrefix",
        "screenshotOffscreenReadbackPrefix",
        "screenshotHotkeyReadbackDisabled",
        "screenshotWindowCaptureFilePrefix",
        "screenshotFrameDumpFilePrefix",
        "screenshotWindowHotkeyCaptureKind",
        "screenshotWindowHotkeyRequestEvent",
        "screenshotImageWrittenEvent",
        "screenshotMetadataWrittenEvent",
        "screenshotWindowHotkeyRequestKind",
        "screenshotHeadlessFrameCaptureKind",
        "screenshotWindowFinalCaptureKind",
        "screenshotHeadlessFinalCaptureKind",
        "windowTitleTokenSeparator",
        "inputBindingEntrySeparator",
        "inputBindingKeyLabelSeparator",
        "dimensionSeparator",
        "statsHudUnavailableValue",
        "formatNameR8G8B8A8Unorm",
        "formatNameOther",
        "resourceEventRegistered",
        "resourceEventUnregisterUnknown",
        "resourceEventUnregistered",
        "resourceTypeAllocator",
        "memoryReasonAllocatorCreated",
        "memoryReasonVisibleResourceReady",
        "memoryReasonVisibleShutdown",
        "memoryReasonHeadlessResourceReady",
        "memoryReasonHeadlessShutdown",
        "lifecycleGpuWindowShutdownState",
        "descriptorEventModel",
        "descriptorEventLayoutCreated",
        "descriptorEventPoolCreated",
        "descriptorEventSetAllocated",
        "descriptorEventWritesUpdated",
        "pipelineEventSelected",
        "swapchainCapabilitiesPrefix",
        "swapchainCapabilitiesPresentModePrefix",
        "swapchainCapabilitiesImageCountPrefix",
        "swapchainCreatingResourcesPrefix",
        "swapchainCreated",
        "swapchainRecreateWhileMinimized",
        "swapchainRecreateAfterResize",
        "swapchainOutOfDateDuringAcquire",
        "swapchainRecreateAfterPresent",
        "swapchainRecreatingResources",
        "presentedFramePrefix",
        "frameMetricsPrefix",
        "renderedFramesTotalPrefix",
        "offscreenRenderSubmittedFramePrefix",
        "cameraStatePrefix",
        "cameraPresetPrefix",
        "renderModeStatePrefix",
        "lightStatePrefix",
        "animationStatePrefix",
        "animationPausedState",
        "animationResumedState",
        "animationStepRequestedState",
        "animationStepIgnoredWhileRunningState",
        "animationSteppedOneFrame",
        "controlReasonChanged",
        "controlReasonScripted",
        "scriptedInputScheduledPrefix",
        "scriptedResizeScheduledPrefix",
        "scriptedEventCountSuffix",
        "scriptedInputFramePrefix",
        "scriptedInputKeySeparator",
        "scriptedResizeFramePrefix",
        "scriptedResizeSizeSeparator",
        "windowCreated",
        "windowMinimized",
        "windowResizedPrefix",
        "windowDestroyed",
        "errorStatsHudOverlayCreateFailed",
        "errorUnsupportedScriptedInputKeyPrefix",
        "errorInvalidScriptedInputExpectedFrameKey",
        "errorInvalidScriptedInputFramePrefix",
        "errorInvalidScriptedResizeExpectedFrameSize",
        "errorInvalidScriptedResizePrefix",
        "errorGpuWindowCreateFailed",
        "errorStatsHudBrushCreateFailed",
        "errorNoVulkanPhysicalDevices",
        "errorSwapchainTransferSourceReadbackUnsupported",
        "errorSwapchainTransferDestinationHudUnsupported",
        "errorHeadlessGpuRequiresScreenshot",
        "errorRenderPassColorAttachmentRoleInvalid",
        "errorRenderPassColorAttachmentFormatUndefined",
        "errorRenderPassDepthAttachmentRoleInvalid",
        "errorRenderPassDepthAttachmentFormatUndefined",
        "errorUnsupportedFrameGraphPassKind",
        "errorSceneFrameGraphPassColorAttachmentCount",
        "errorSceneFrameGraphPassWritesDepth",
        "errorPipelineVariantCacheIndexOutOfRange",
        "errorPipelineVariantKeyFrameGraphMismatch",
        "errorPipelineVariantKeyShaderInterfaceMismatch",
        "errorPipelineVariantCacheKeyMismatch",
        "errorFileOpenPrefix",
        "errorOneTimeCommandRequiresFenceWaitBeforeCleanup",
        "errorOneTimeCommandNotInitialized",
        "errorVulkanLoaderNotFound",
        "errorVkGetInstanceProcAddrNotFound",
        "errorRequiredGlobalVulkanFunctionsMissing",
        "errorMissingVulkanFunctionPrefix",
        "errorNoGraphicsPresentQueueFamily",
        "errorNoGraphicsQueueFamily",
        "errorNoCompatibleVulkanMemoryType",
        "errorGpuScreenshotOutputOpenFailed",
        "errorVkResultFailureSeparator",
        "validationLayerEnabled",
        "validationLayerUnavailable",
        "debugUtilsExtensionEnabled",
        "debugUtilsExtensionUnavailable",
        "statsHudFramebufferUploadBufferCreated",
        "syncFramesInFlightPrefix",
        "timestampQueryEnabledPrefix",
        "timestampQueryUnavailablePrefix",
        "timestampQueryPeriodPrefix",
        "timestampQueryFrameSlotsPrefix",
        "visibleShutdownComplete",
        "headlessStartupPath",
        "gpuMemorySummaryPrefix",
        "gpuAllocatorCreated",
        "gpuBufferAllocatedPrefix",
        "gpuImageAllocatedPrefix",
        "resourceUnregisterUnknownPrefix",
        "resourceUnregisteredPrefix",
        "oneTimeCommandResourcesReleasedPrefix",
        "oneTimeCommandBeginPrefix",
        "oneTimeCommandQueueFamilySeparator",
        "oneTimeCommandSubmitPrefix",
        "oneTimeCommandWaitForFenceSeparator",
        "oneTimeCommandCompletePrefix",
        "oneTimeCommandWaitedTrueSuffix",
        "textureUploadPlanPrefix",
        "textureUploadStagingReadyPrefix",
        "textureUploadTransitionPrefix",
        "textureUploadTransitionSeparator",
        "textureUploadCopyPrefix",
        "textureUploadCopyExtentSeparator",
        "textureUploadExtentDimensionSeparator",
        "textureUploadSubmittedPrefix",
        "textureUploadTransientResourcesReleased",
        "shaderInterfaceContractPrefix",
        "shaderInterfaceVersionPrefix",
        "shaderInterfaceDescriptorSetPrefix",
        "shaderInterfaceDescriptorBindingsPrefix",
        "shaderInterfaceVertexBindingsPrefix",
        "shaderInterfaceVertexAttributesPrefix",
        "shaderInterfacePositionPrefix",
        "shaderInterfaceNormalPrefix",
        "shaderInterfaceColorPrefix",
        "shaderInterfaceUvPrefix",
        "shaderInterfaceInstanceTransformPrefix",
        "shaderInterfaceInstanceMaterialPrefix",
        "pipelineVariantPrefix",
        "pipelineVariantDescriptorBindingsPrefix",
        "pipelineVariantVertexBindingsPrefix",
        "pipelineVariantVertexAttributesPrefix",
        "pipelineVariantFrameGraphPrefix",
        "pipelineVariantColorAttachmentsPrefix",
        "pipelineVariantShaderInterfacePrefix",
        "pipelineVariantDepthTestPrefix",
        "pipelineVariantDepthWritePrefix",
        "pipelineVariantCacheHitPrefix",
        "pipelineVariantCacheMissPrefix",
        "pipelineVariantCacheCreatedPrefix",
        "pipelineCacheHitsSeparator",
        "pipelineCacheMissesSeparator",
        "pipelineCacheCreatesSeparator",
        "textureUploadPlanFormatPrefix",
        "textureUploadPlanExtentPrefix",
        "textureUploadPlanBytesPrefix",
        "textureUploadPlanBytesPerTexelPrefix",
        "textureUploadPlanInitialLayoutPrefix",
        "textureUploadPlanTransferLayoutPrefix",
        "textureUploadPlanShaderLayoutPrefix",
        "textureUploadPlanWaitForUploadFencePrefix",
        "resourceRegisteredPrefix",
        "resourceLabelAppliedPrefix",
        "bufferUploadInitialDataCopiedPrefix",
        "bufferUploadBytesSeparator",
        "descriptorModelPrefix",
        "descriptorLayoutCreatedPrefix",
        "descriptorPoolCreatedPrefix",
        "descriptorSetAllocated",
        "descriptorSetWroteBindingsPrefix",
        "frameGraphPassPrefix",
        "frameGraphColorAttachmentsPrefix",
        "frameGraphHasDepthPrefix",
        "frameGraphWritesDepthPrefix",
        "frameGraphColorInitialPrefix",
        "frameGraphColorFinalPrefix",
        "frameGraphDepthFinalPrefix",
        "liveResourcesPrefix",
        "resourceStillLiveAtShutdownPrefix",
        "textureSetProceduralAtlasPrefix",
        "textureSetTexturesGridPrefix",
        "textureSetTilePrefix",
        "controlSummarySeparator",
        "vectorComponentSeparator",
        "cameraDistanceSummaryPrefix",
        "cameraFovSummaryPrefix",
        "cameraYawSummaryPrefix",
        "cameraPitchSummaryPrefix",
        "cameraPausedSummaryPrefix",
        "diagnosticBooleanTrue",
        "diagnosticBooleanFalse",
        "lightDirectionSummaryPrefix",
        "lightAmbientSummaryPrefix",
        "lightDiffuseSummaryPrefix",
        "materialTintSummaryPrefix",
        "materialTextureMixSummaryPrefix",
        "materialEmissiveSummaryPrefix",
        "materialPresetReasonPrefix",
        "appLogFilterConfiguration",
        "appRenderGraphContractPackage",
        "appRenderGraphContractSelfCheckFailed",
        "appRenderGraphContractSelfCheckPassed",
        "appRenderGraphRuntimeSchedule",
        "appFatalPrefix",
        "appStartup",
        "appProcessIdPrefix",
        "appScenePrefix",
        "appFramesRequestedPrefix",
        "appValidationRequestedPrefix",
        "appShowWindowPrefix",
        "appGpuPathPrefix",
        "appHeadlessGpuPrefix",
        "appHoldSecondsPrefix",
        "appLightPrefix",
        "appClearColorPrefix",
        "appMaterialPrefix",
        "appRenderModePrefix",
        "appViewPresetPrefix",
        "appCameraLensPrefix",
        "appCustomCameraOrbitPrefix",
        "appAnimationTimePrefix",
        "appAnimationSpeedPrefix",
        "appStatsHudProfilePrefix",
        "appScriptedInputsPrefix",
        "appScriptedResizesPrefix",
        "appLogFilePrefix",
        "appScreenshotPathPrefix",
        "appFrameDumpDirPrefix",
        "appShaderDirPrefix",
        "appUnsupportedScenePrefix",
        "appUnsupportedRenderModePrefix",
        "appUnsupportedViewPresetPrefix",
        "appUnsupportedStatsHudProfilePrefix",
        "appCameraDistanceOutOfRangePrefix",
        "appCameraFovOutOfRangePrefix",
        "appCameraYawOutOfRangePrefix",
        "appCameraPitchOutOfRangePrefix",
        "appAnimationTimeOutOfRangePrefix",
        "appAnimationSpeedOutOfRangePrefix",
        "appClearColorChannelOutOfRangePrefix",
        "appMaterialTintChannelOutOfRangePrefix",
        "appMaterialTextureMixOutOfRangePrefix",
        "appMaterialEmissiveOutOfRangePrefix",
        "appValidationWithoutVulkanContext",
        "appRenderedPrefix",
        "appRenderedFrameSeparator",
        "appHeadlessGpuRenderPrefix",
        "appHeadlessGpuRenderSuffix",
        "appHeadlessGpuRenderCompleteSuffix",
        "appGpuWindowPrefix",
        "appGpuWindowSuffix",
        "appGpuWindowClosedSuffix",
        "appVisibleTriangleWindowShowing",
        "appVisibleTriangleWindowClosed",
        "appWroteScreenshotPrefix",
        "appShutdownState",
        "appShutdownComplete",
        "appErrorInvalidNonNegativeIntegerPrefix",
        "appErrorInvalidPositiveIntegerPrefix",
        "appErrorInvalidFloatPrefix",
        "appErrorInvalidVectorPrefix",
        "appErrorInvalidVectorExpectedSuffix",
        "appErrorMissingValuePrefix",
        "appErrorUnknownArgumentPrefix",
        "appRenderGraphSelfCheckExpectedQueueId",
        "appSelfCheckPassed",
        "appSelfCheckFailed",
        "resourceSummaryDefaultState",
        "windowLogPrefix",
        "windowPreviewTitle",
        "windowPreviewNote",
        "windowErrorGetLastErrorSeparator",
        "windowCreateReceived",
        "windowCloseTimerArmedPrefix",
        "windowCloseTimerArmedSuffix",
        "windowTimerDisabled",
        "windowShowWindowPrefix",
        "windowTimerElapsed",
        "windowCloseReceived",
        "windowDestroyPostingQuit",
        "windowPreparingVisiblePrefix",
        "windowClassAlreadyRegistered",
        "windowClassRegistered",
        "windowCreateSucceeded",
        "windowEnteredMessageLoop",
        "windowMessageLoopExited",
        "logErrorInvalidSeverityPrefix",
        "vulkanProbeLoaderNotFound",
        "vulkanProbeLoaderApiPrefix",
        "vulkanProbeLoaderNoApiVersion",
        "vulkanProbeEnumerateInstanceVersionUnavailable",
        "vulkanProbeWindowsOnly",
    ]
    if not isinstance(diagnostic_messages, dict):
        errors.append("diagnosticMessages must be an object")
    else:
        errors.extend(require_keys("diagnosticMessages", diagnostic_messages, diagnostic_message_keys))
        for key in diagnostic_message_keys:
            if not isinstance(diagnostic_messages.get(key), str) or not diagnostic_messages.get(key):
                errors.append(f"diagnosticMessages.{key} must be a non-empty string")
    file_format_contracts = data.get("fileFormatContracts")
    file_format_contract_keys = [
        "screenshotImageExtension",
        "screenshotMetadataExtension",
        "sceneVertexShaderFile",
        "sceneFragmentShaderFile",
        "ppmMagicHeader",
        "ppmDimensionSeparator",
        "ppmMaxValueSuffix",
    ]
    if not isinstance(file_format_contracts, dict):
        errors.append("fileFormatContracts must be an object")
    else:
        errors.extend(require_keys("fileFormatContracts", file_format_contracts, file_format_contract_keys))
        for key in file_format_contract_keys:
            value = file_format_contracts.get(key)
            if not isinstance(value, str) or not value:
                errors.append(f"fileFormatContracts.{key} must be a non-empty string")
        for key in ("screenshotImageExtension", "screenshotMetadataExtension"):
            value = file_format_contracts.get(key)
            if isinstance(value, str) and not value.startswith("."):
                errors.append(f"fileFormatContracts.{key} must start with .")
    errors.extend(require_vec3("clearColor", data.get("clearColor")))
    for section, keys in {
        "camera": ["defaultDistance", "defaultFovDegrees", "defaultYawRadians", "defaultPitchRadians", "distanceMin", "distanceMax",
                   "distanceStep", "fovMinDegrees", "fovMaxDegrees", "fovStepDegrees", "orbitStepRadians", "yawMinRadians",
                   "yawMaxRadians", "pitchMinRadians", "pitchMaxRadians"],
        "animation": ["defaultTimeSeconds", "defaultSpeed", "speedMin", "speedMax", "visibleFrameClampSeconds",
                      "pausedStepSeconds", "rotationRadiansPerSecond", "headlessBaseAngleRadians", "headlessFrameStepSeconds",
                      "headlessFrameAngleStepRadians"],
        "limits": ["clearColorMin", "clearColorMax", "materialTintMin", "materialTintMax", "materialTextureMixMin",
                   "materialTextureMixMax", "materialEmissiveMin", "materialEmissiveMax", "lightMin", "lightMax", "lightStep"],
    }.items():
        block = data.get(section)
        if not isinstance(block, dict):
            errors.append(f"{section} must be an object")
            continue
        errors.extend(require_keys(section, block, keys))
        for key in keys:
            errors.extend(require_number(f"{section}.{key}", block.get(key)))
    return errors


def cpp_string(value: str) -> str:
    return json.dumps(value)


def cpp_float(value: Any) -> str:
    text = f"{float(value):.9g}"
    if "e" not in text and "E" not in text and "." not in text:
        text += ".0"
    return f"{text}f"


def cpp_identifier(value: str) -> str:
    return "".join(part.capitalize() for part in value.replace("_", "-").split("-") if part)


def cpp_win32_key(value: str) -> str:
    virtual_keys = {
        "VK_LEFT": 37,
        "VK_UP": 38,
        "VK_RIGHT": 39,
        "VK_DOWN": 40,
        "VK_SPACE": 32,
        "VK_F1": 112,
        "VK_F2": 113,
        "VK_F3": 114,
        "VK_F4": 115,
        "VK_OEM_PLUS": 187,
        "VK_OEM_MINUS": 189,
        "VK_OEM_4": 219,
        "VK_OEM_6": 221,
        "VK_ADD": 107,
        "VK_SUBTRACT": 109,
        "VK_ESCAPE": 27,
    }
    if value.startswith("char:") and len(value) == 6:
        return str(ord(value[-1]))
    return str(virtual_keys[value])


def expand_usage_part(part: str, data: dict[str, Any]) -> str:
    return (
        part.replace("{scenes}", "|".join(data["scenes"]))
        .replace("{renderModes}", "|".join(data["renderModes"]))
        .replace("{viewPresets}", "|".join(preset["name"] for preset in data["viewPresets"]))
        .replace("{statsHudProfiles}", "|".join(profile["name"] for profile in data["statsHud"]["profiles"]))
    )


def resolve_scene_geometries(data: dict[str, Any]) -> list[dict[str, Any]]:
    by_name = {scene["name"]: scene for scene in data["sceneGeometry"]}
    resolved: list[dict[str, Any]] = []
    for scene in data["sceneGeometry"]:
        base = by_name.get(scene.get("baseGeometry", ""))
        resolved.append({
            "name": scene["name"],
            "rotates": scene["rotates"],
            "vertices": base["vertices"] if base else scene["vertices"],
            "indices": base["indices"] if base else scene["indices"],
            "instances": scene["instances"],
        })
    return resolved


def cpp_vertex(vertex: dict[str, Any]) -> str:
    return (
        "{"
        f"{{{cpp_float(vertex['position'][0])}, {cpp_float(vertex['position'][1])}, {cpp_float(vertex['position'][2])}}}, "
        f"{{{cpp_float(vertex['normal'][0])}, {cpp_float(vertex['normal'][1])}, {cpp_float(vertex['normal'][2])}}}, "
        f"{{{cpp_float(vertex['color'][0])}, {cpp_float(vertex['color'][1])}, {cpp_float(vertex['color'][2])}}}, "
        f"{{{cpp_float(vertex['uv'][0])}, {cpp_float(vertex['uv'][1])}}}"
        "}"
    )


def cpp_instance(instance: dict[str, Any]) -> str:
    return (
        "{"
        f"{{{cpp_float(instance['offset'][0])}, {cpp_float(instance['offset'][1])}, {cpp_float(instance['offset'][2])}}}, "
        f"{cpp_float(instance['scale'])}, {cpp_float(instance['spinOffset'])}, {instance['materialId']}"
        "}"
    )


def emit_header(data: dict[str, Any]) -> str:
    view_presets = data["viewPresets"]
    material_presets = data["materialPresets"]
    scene_geometries = resolve_scene_geometries(data)
    input_bindings = data["inputBindings"]
    usage_parts = [expand_usage_part(part, data) for part in data["commandLineUsage"]]
    texture_atlas = data["textureAtlas"]
    camera = data["camera"]
    animation = data["animation"]
    limits = data["limits"]
    light = data["lightingDefaults"]
    material = data["materialDefaults"]
    clear = data["clearColor"]
    app = data["appDefaults"]
    gpu = data["gpuDefaults"]
    stats_hud = data["statsHud"]
    log_categories = data["logCategories"]
    resource_labels = data["resourceLabels"]
    diagnostic_messages = data["diagnosticMessages"]
    file_format_contracts = data["fileFormatContracts"]
    render_mode_indices = {name: index for index, name in enumerate(data["renderModes"])}
    view_preset_indices = {preset["name"]: index for index, preset in enumerate(view_presets)}
    input_categories = sorted({binding["category"] for binding in input_bindings})
    stats_hud_metric_sources = sorted({metric["source"] for metric in stats_hud["metrics"]})
    stats_hud_metric_aggregations = sorted({metric["aggregation"] for metric in stats_hud["metrics"]})
    camera_action_bindings = [
        binding for binding in input_bindings
        if binding["category"] == "camera" and not binding["action"].startswith("view-")
    ]
    animation_action_bindings = [
        binding for binding in input_bindings
        if binding["category"] == "animation"
    ]
    light_action_bindings = [
        binding for binding in input_bindings
        if binding["category"] == "light"
    ]
    capture_action_bindings = [
        binding for binding in input_bindings
        if binding["category"] == "capture"
    ]
    window_action_bindings = [
        binding for binding in input_bindings
        if binding["category"] == "window"
    ]
    input_dispatch_routes = [
        {"route": "RenderMode", "bindings": [binding for binding in input_bindings if binding["category"] == "render"]},
        {
            "route": "CameraView",
            "bindings": [
                binding for binding in input_bindings
                if binding["category"] == "camera" and binding["action"].startswith("view-")
            ],
        },
        {"route": "CameraAction", "bindings": camera_action_bindings},
        {"route": "AnimationAction", "bindings": animation_action_bindings},
        {"route": "LightAction", "bindings": light_action_bindings},
        {"route": "CaptureAction", "bindings": capture_action_bindings},
        {"route": "WindowAction", "bindings": window_action_bindings},
    ]
    lines = [
        "#pragma once",
        "",
        "#include \"vksample/core/Types.hpp\"",
        "",
        "namespace vksample::runtime_config {",
        "",
        "struct ViewPresetConfig {",
        "    const char* name;",
        "    float32 yaw;",
        "    float32 pitch;",
        "};",
        "",
        "struct MaterialPresetConfig {",
        "    const char* name;",
        "    float32 tint[3];",
        "    float32 textureMix;",
        "    float32 emissive;",
        "    uint32 textureSetIndex;",
        "};",
        "",
        "struct SceneVertexConfig {",
        "    float32 position[3];",
        "    float32 normal[3];",
        "    float32 color[3];",
        "    float32 uv[2];",
        "};",
        "",
        "struct SceneInstanceConfig {",
        "    float32 offset[3];",
        "    float32 scale;",
        "    float32 spinOffset;",
        "    uint32 materialId;",
        "};",
        "",
        "struct SceneGeometryConfig {",
        "    const char* name;",
        "    const SceneVertexConfig* vertices;",
        "    uint32 vertexCount;",
        "    const uint16* indices;",
        "    uint32 indexCount;",
        "    bool rotates;",
        "    const SceneInstanceConfig* instances;",
        "    uint32 instanceCount;",
        "};",
        "",
        "struct InputBindingConfig {",
        "    const char* category;",
        "    const char* action;",
        "    const char* key;",
        "    int32 keyCode;",
        "    const char* label;",
        "};",
        "",
        "struct InputKeyAliasConfig {",
        "    const char* alias;",
        "    int32 keyCode;",
        "};",
        "",
        "enum class InputDispatchRoute : uint32 {",
    ]
    for route in input_dispatch_routes:
        lines.append(f"    {route['route']},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct InputDispatchBindingConfig {",
        "    int32 keyCode;",
        "    InputDispatchRoute route;",
        "    const char* category;",
        "    const char* action;",
        "};",
        "",
        "struct RenderModeInputBindingConfig {",
        "    int32 keyCode;",
        "    uint32 renderModeIndex;",
        "    const char* renderMode;",
        "};",
        "",
        "struct ViewPresetInputBindingConfig {",
        "    int32 keyCode;",
        "    uint32 viewPresetIndex;",
        "    const char* viewPreset;",
        "};",
        "",
        "enum class CameraInputActionHandle : uint32 {",
    ])
    for binding in camera_action_bindings:
        lines.append(f"    {cpp_identifier(binding['action'])},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct CameraInputBindingConfig {",
        "    int32 keyCode;",
        "    CameraInputActionHandle action;",
        "    const char* actionId;",
        "};",
        "",
        "enum class AnimationInputActionHandle : uint32 {",
    ])
    for binding in animation_action_bindings:
        lines.append(f"    {cpp_identifier(binding['action'])},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct AnimationInputBindingConfig {",
        "    int32 keyCode;",
        "    AnimationInputActionHandle action;",
        "    const char* actionId;",
        "};",
        "",
        "enum class LightInputActionHandle : uint32 {",
    ])
    for binding in light_action_bindings:
        lines.append(f"    {cpp_identifier(binding['action'])},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct LightInputBindingConfig {",
        "    int32 keyCode;",
        "    LightInputActionHandle action;",
        "    const char* actionId;",
        "};",
        "",
        "enum class CaptureInputActionHandle : uint32 {",
    ])
    for binding in capture_action_bindings:
        lines.append(f"    {cpp_identifier(binding['action'])},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct CaptureInputBindingConfig {",
        "    int32 keyCode;",
        "    CaptureInputActionHandle action;",
        "    const char* actionId;",
        "};",
        "",
        "enum class WindowInputActionHandle : uint32 {",
    ])
    for binding in window_action_bindings:
        lines.append(f"    {cpp_identifier(binding['action'])},")
    lines.extend([
        "    Count,",
        "};",
        "",
        "struct WindowInputBindingConfig {",
        "    int32 keyCode;",
        "    WindowInputActionHandle action;",
        "    const char* actionId;",
        "};",
        "",
        "struct StatsHudMetricConfig {",
        "    const char* id;",
        "    const char* label;",
        "    const char* unit;",
        "    uint32 precision;",
        "    const char* source;",
        "    const char* aggregation;",
        "};",
        "",
        "struct StatsHudGlyphConfig {",
        "    const char* character;",
        "    const char* bitmap;",
        "};",
        "",
        "struct StatsHudProfileMetricConfig {",
        "    const char* profile;",
        "    const char* metricId;",
        "};",
        "",
        f"inline constexpr const char* kScenes[] = {{{', '.join(cpp_string(item) for item in data['scenes'])}}};",
        f"inline constexpr const char* kRenderModes[] = {{{', '.join(cpp_string(item) for item in data['renderModes'])}}};",
        f"inline constexpr uint32 kRenderModeCount = {len(data['renderModes'])};",
        "inline constexpr uint32 kRenderModeDefaultIndex = 0;",
        f"inline constexpr uint32 kRenderModeLitIndex = {render_mode_indices['lit']};",
        f"inline constexpr uint32 kRenderModeAlbedoIndex = {render_mode_indices['albedo']};",
        f"inline constexpr uint32 kRenderModeNormalIndex = {render_mode_indices['normal']};",
        f"inline constexpr uint32 kRenderModeUvIndex = {render_mode_indices['uv']};",
        "inline constexpr const char* renderModeName(uint32 index) {",
        "    return index < kRenderModeCount ? kRenderModes[index] : kRenderModes[kRenderModeDefaultIndex];",
        "}",
        "",
    ])
    for category in input_categories:
        lines.append(f"inline constexpr const char* kInputBindingCategory{cpp_identifier(category)} = {cpp_string(category)};")
    lines.append("")
    for source in stats_hud_metric_sources:
        lines.append(f"inline constexpr const char* kStatsHudMetricSource{cpp_identifier(source)} = {cpp_string(source)};")
    for aggregation in stats_hud_metric_aggregations:
        lines.append(f"inline constexpr const char* kStatsHudMetricAggregation{cpp_identifier(aggregation)} = {cpp_string(aggregation)};")
    lines.append("")
    lines.append("inline constexpr RenderModeInputBindingConfig kRenderModeInputBindings[] = {")
    for binding in input_bindings:
        if binding["category"] == "render":
            lines.append(
                "    {" +
                f"{cpp_win32_key(binding['win32Key'])}, {render_mode_indices[binding['renderMode']]}, {cpp_string(binding['renderMode'])}" +
                "},"
            )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kRenderModeInputBindingCount = static_cast<uint32>(sizeof(kRenderModeInputBindings) / sizeof(kRenderModeInputBindings[0]));",
        "",
        "inline constexpr bool renderModeIndexForKey(int32 keyCode, uint32& outIndex) {",
        "    for (const RenderModeInputBindingConfig& binding : kRenderModeInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outIndex = binding.renderModeIndex;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr ViewPresetInputBindingConfig kViewPresetInputBindings[] = {")
    for binding in input_bindings:
        if binding["category"] == "camera" and binding["action"].startswith("view-"):
            lines.append(
                "    {" +
                f"{cpp_win32_key(binding['win32Key'])}, {view_preset_indices[binding['viewPreset']]}, {cpp_string(binding['viewPreset'])}" +
                "},"
            )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kViewPresetInputBindingCount = static_cast<uint32>(sizeof(kViewPresetInputBindings) / sizeof(kViewPresetInputBindings[0]));",
        "",
        "inline constexpr bool viewPresetIndexForKey(int32 keyCode, uint32& outIndex) {",
        "    for (const ViewPresetInputBindingConfig& binding : kViewPresetInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outIndex = binding.viewPresetIndex;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr CameraInputBindingConfig kCameraInputBindings[] = {")
    for binding in camera_action_bindings:
        key_codes = [binding["win32Key"], *binding.get("alternateWin32Keys", [])]
        for key_code in key_codes:
            action_name = cpp_identifier(binding["action"])
            lines.append(
                "    {" +
                f"{cpp_win32_key(key_code)}, CameraInputActionHandle::{action_name}, {cpp_string(binding['action'])}" +
                "},"
            )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kCameraInputBindingCount = static_cast<uint32>(sizeof(kCameraInputBindings) / sizeof(kCameraInputBindings[0]));",
        "",
        "inline constexpr bool cameraInputActionForKey(int32 keyCode, CameraInputActionHandle& outAction) {",
        "    for (const CameraInputBindingConfig& binding : kCameraInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outAction = binding.action;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr AnimationInputBindingConfig kAnimationInputBindings[] = {")
    for binding in animation_action_bindings:
        lines.append(
            "    {" +
            f"{cpp_win32_key(binding['win32Key'])}, AnimationInputActionHandle::{cpp_identifier(binding['action'])}, {cpp_string(binding['action'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kAnimationInputBindingCount = static_cast<uint32>(sizeof(kAnimationInputBindings) / sizeof(kAnimationInputBindings[0]));",
        "",
        "inline constexpr bool animationInputActionForKey(int32 keyCode, AnimationInputActionHandle& outAction) {",
        "    for (const AnimationInputBindingConfig& binding : kAnimationInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outAction = binding.action;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr LightInputBindingConfig kLightInputBindings[] = {")
    for binding in light_action_bindings:
        lines.append(
            "    {" +
            f"{cpp_win32_key(binding['win32Key'])}, LightInputActionHandle::{cpp_identifier(binding['action'])}, {cpp_string(binding['action'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kLightInputBindingCount = static_cast<uint32>(sizeof(kLightInputBindings) / sizeof(kLightInputBindings[0]));",
        "",
        "inline constexpr bool lightInputActionForKey(int32 keyCode, LightInputActionHandle& outAction) {",
        "    for (const LightInputBindingConfig& binding : kLightInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outAction = binding.action;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr CaptureInputBindingConfig kCaptureInputBindings[] = {")
    for binding in capture_action_bindings:
        lines.append(
            "    {" +
            f"{cpp_win32_key(binding['win32Key'])}, CaptureInputActionHandle::{cpp_identifier(binding['action'])}, {cpp_string(binding['action'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kCaptureInputBindingCount = static_cast<uint32>(sizeof(kCaptureInputBindings) / sizeof(kCaptureInputBindings[0]));",
        "",
        "inline constexpr bool captureInputActionForKey(int32 keyCode, CaptureInputActionHandle& outAction) {",
        "    for (const CaptureInputBindingConfig& binding : kCaptureInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outAction = binding.action;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr WindowInputBindingConfig kWindowInputBindings[] = {")
    for binding in window_action_bindings:
        lines.append(
            "    {" +
            f"{cpp_win32_key(binding['win32Key'])}, WindowInputActionHandle::{cpp_identifier(binding['action'])}, {cpp_string(binding['action'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kWindowInputBindingCount = static_cast<uint32>(sizeof(kWindowInputBindings) / sizeof(kWindowInputBindings[0]));",
        "",
        "inline constexpr bool windowInputActionForKey(int32 keyCode, WindowInputActionHandle& outAction) {",
        "    for (const WindowInputBindingConfig& binding : kWindowInputBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outAction = binding.action;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
    ])
    lines.append("inline constexpr InputDispatchBindingConfig kInputDispatchBindings[] = {")
    for route in input_dispatch_routes:
        for binding in route["bindings"]:
            key_codes = [binding["win32Key"], *binding.get("alternateWin32Keys", [])]
            for key_code in key_codes:
                lines.append(
                    "    {" +
                    f"{cpp_win32_key(key_code)}, InputDispatchRoute::{route['route']}, {cpp_string(binding['category'])}, {cpp_string(binding['action'])}" +
                    "},"
                )
    lines.extend([
        "};",
        "",
        "inline constexpr uint32 kInputDispatchBindingCount = static_cast<uint32>(sizeof(kInputDispatchBindings) / sizeof(kInputDispatchBindings[0]));",
        "",
        "inline constexpr bool inputDispatchRouteForKey(int32 keyCode, InputDispatchRoute& outRoute) {",
        "    for (const InputDispatchBindingConfig& binding : kInputDispatchBindings) {",
        "        if (binding.keyCode == keyCode) {",
        "            outRoute = binding.route;",
        "            return true;",
        "        }",
        "    }",
        "    return false;",
        "}",
        "",
        "inline constexpr ViewPresetConfig kViewPresets[] = {",
    ])
    for preset in view_presets:
        lines.append(f"    {{{cpp_string(preset['name'])}, {cpp_float(preset['yaw'])}, {cpp_float(preset['pitch'])}}},")
    lines.extend([
        "};",
        "",
        f"inline constexpr uint32 kDefaultViewPresetIndex = {view_preset_indices[app['viewPreset']]};",
        f"inline constexpr const char* kDefaultViewPresetName = {cpp_string(app['viewPreset'])};",
        "",
        "inline constexpr MaterialPresetConfig kMaterialPresets[] = {",
    ])
    for preset in material_presets:
        lines.append(
            "    {" +
            f"{cpp_string(preset['name'])}, "
            f"{{{cpp_float(preset['tint'][0])}, {cpp_float(preset['tint'][1])}, {cpp_float(preset['tint'][2])}}}, "
            f"{cpp_float(preset['textureMix'])}, {cpp_float(preset['emissive'])}, {preset['textureSetIndex']}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        f"inline constexpr uint32 kMaterialPresetCount = {len(material_presets)};",
        f"inline constexpr uint32 kTextureAtlasColumns = {texture_atlas['columns']};",
        f"inline constexpr uint32 kTextureAtlasRows = {texture_atlas['rows']};",
        "inline constexpr uint32 kTextureSetCount = kTextureAtlasColumns * kTextureAtlasRows;",
        f"inline constexpr uint32 kTextureAtlasTileSize = {texture_atlas['tileSize']};",
        "",
    ])
    for scene in scene_geometries:
        name = cpp_identifier(scene["name"])
        lines.append(f"inline constexpr SceneVertexConfig kScene{name}Vertices[] = {{")
        for vertex in scene["vertices"]:
            lines.append(f"    {cpp_vertex(vertex)},")
        lines.extend(["};", ""])
        lines.append(f"inline constexpr uint16 kScene{name}Indices[] = {{{', '.join(str(index) for index in scene['indices'])}}};")
        lines.append("")
        if scene["instances"]:
            lines.append(f"inline constexpr SceneInstanceConfig kScene{name}Instances[] = {{")
            for instance in scene["instances"]:
                lines.append(f"    {cpp_instance(instance)},")
            lines.extend(["};", ""])
    lines.append("inline constexpr SceneGeometryConfig kSceneGeometries[] = {")
    for scene in scene_geometries:
        name = cpp_identifier(scene["name"])
        instance_pointer = f"kScene{name}Instances" if scene["instances"] else "nullptr"
        lines.append(
            f"    {{{cpp_string(scene['name'])}, kScene{name}Vertices, {len(scene['vertices'])}, "
            f"kScene{name}Indices, {len(scene['indices'])}, {'true' if scene['rotates'] else 'false'}, "
            f"{instance_pointer}, {len(scene['instances'])}}},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr InputBindingConfig kInputBindings[] = {",
    ])
    for binding in input_bindings:
        lines.append(
            "    {" +
            f"{cpp_string(binding['category'])}, {cpp_string(binding['action'])}, {cpp_string(binding['key'])}, "
            f"{cpp_win32_key(binding['win32Key'])}, {cpp_string(binding['label'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr InputKeyAliasConfig kInputKeyAliases[] = {",
    ])
    for binding in input_bindings:
        for alias in [binding["key"], *binding["aliases"]]:
            lines.append(f"    {{{cpp_string(alias)}, {cpp_win32_key(binding['win32Key'])}}},")
    lines.extend([
        "};",
        "",
        "inline constexpr const char* kCommandLineUsageParts[] = {",
    ])
    for part in usage_parts:
        lines.append(f"    {cpp_string(part)},")
    lines.extend([
        "};",
        "",
        "inline constexpr StatsHudMetricConfig kStatsHudMetrics[] = {",
    ])
    for metric in stats_hud["metrics"]:
        lines.append(
            "    {" +
            f"{cpp_string(metric['id'])}, {cpp_string(metric['label'])}, {cpp_string(metric['unit'])}, {metric['precision']}, "
            f"{cpp_string(metric['source'])}, {cpp_string(metric['aggregation'])}" +
            "},"
        )
    lines.extend([
        "};",
        "",
        "inline constexpr StatsHudGlyphConfig kStatsHudGlyphs[] = {",
    ])
    for glyph in stats_hud["glyphs"]["characters"]:
        lines.append(f"    {{{cpp_string(glyph['char'])}, {cpp_string(''.join(glyph['rows']))}}},")
    lines.extend([
        "};",
        "",
        "inline constexpr const char* kStatsHudProfiles[] = {",
    ])
    for profile in stats_hud["profiles"]:
        lines.append(f"    {cpp_string(profile['name'])},")
    lines.extend([
        "};",
        "",
        "inline constexpr StatsHudProfileMetricConfig kStatsHudProfileMetrics[] = {",
    ])
    for profile in stats_hud["profiles"]:
        for metric_id in profile["metrics"]:
            lines.append(f"    {{{cpp_string(profile['name'])}, {cpp_string(metric_id)}}},")
    lines.extend([
        "};",
        "",
        f"inline constexpr bool kDefaultStatsHudEnabled = {'true' if stats_hud['defaultEnabled'] else 'false'};",
        f"inline constexpr const char* kDefaultStatsHudProfile = {cpp_string(stats_hud['defaultProfile'])};",
        f"inline constexpr const char* kApplicationName = {cpp_string(stats_hud['applicationName'])};",
        f"inline constexpr const char* kInteractiveWindowTitlePrefix = {cpp_string(stats_hud['interactiveTitlePrefix'])};",
        f"inline constexpr const char* kInteractiveWindowTitleSeparator = {cpp_string(stats_hud['interactiveTitleSeparator'])};",
        f"inline constexpr const char* kFallbackSceneName = {cpp_string(stats_hud['fallbackSceneName'])};",
        f"inline constexpr const char* kAnimationTitleLabel = {cpp_string(stats_hud['animationTitleLabel'])};",
        f"inline constexpr const char* kAnimationPausedLabel = {cpp_string(stats_hud['animationPausedLabel'])};",
        f"inline constexpr const char* kAnimationRunningLabel = {cpp_string(stats_hud['animationRunningLabel'])};",
        f"inline constexpr const char* kCameraDistanceTitleLabel = {cpp_string(stats_hud['cameraDistanceTitleLabel'])};",
        f"inline constexpr const char* kCameraFovTitleLabel = {cpp_string(stats_hud['cameraFovTitleLabel'])};",
        f"inline constexpr const char* kCameraYawTitleLabel = {cpp_string(stats_hud['cameraYawTitleLabel'])};",
        f"inline constexpr const char* kCameraPitchTitleLabel = {cpp_string(stats_hud['cameraPitchTitleLabel'])};",
        f"inline constexpr const char* kLightAmbientTitleLabel = {cpp_string(stats_hud['lightAmbientTitleLabel'])};",
        f"inline constexpr const char* kLightDiffuseTitleLabel = {cpp_string(stats_hud['lightDiffuseTitleLabel'])};",
        f"inline constexpr const char* kStatsHudWindowTitlePrefix = {cpp_string(stats_hud['windowTitlePrefix'])};",
        f"inline constexpr const char* kStatsHudDisabledTitle = {cpp_string(stats_hud['disabledTitle'])};",
        f"inline constexpr const char* kStatsHudSeparator = {cpp_string(stats_hud['separator'])};",
        f"inline constexpr const char* kStatsHudLabelValueSeparator = {cpp_string(stats_hud['labelValueSeparator'])};",
        f"inline constexpr uint32 kStatsHudSampleIntervalFrames = {stats_hud['sampleIntervalFrames']};",
        f"inline constexpr uint32 kStatsHudSampleWindowFrames = {stats_hud['sampleWindowFrames']};",
        f"inline constexpr int32 kStatsHudOverlayX = {stats_hud['overlay']['x']};",
        f"inline constexpr int32 kStatsHudOverlayY = {stats_hud['overlay']['y']};",
        f"inline constexpr int32 kStatsHudOverlayWidth = {stats_hud['overlay']['width']};",
        f"inline constexpr int32 kStatsHudOverlayHeight = {stats_hud['overlay']['height']};",
        f"inline constexpr int32 kStatsHudOverlayFontScale = {stats_hud['overlay']['fontScale']};",
        f"inline constexpr int32 kStatsHudOverlayPaddingX = {stats_hud['overlay']['paddingX']};",
        f"inline constexpr int32 kStatsHudOverlayPaddingY = {stats_hud['overlay']['paddingY']};",
        f"inline constexpr int32 kStatsHudGlyphWidth = {stats_hud['glyphs']['width']};",
        f"inline constexpr int32 kStatsHudGlyphHeight = {stats_hud['glyphs']['height']};",
        f"inline constexpr int32 kStatsHudGlyphAdvance = {stats_hud['glyphs']['advance']};",
        f"inline constexpr const char* kStatsHudFallbackGlyph = {cpp_string(stats_hud['glyphs']['fallback'])};",
        f"inline constexpr uint32 kStatsHudTextColorR = {stats_hud['overlay']['textColor'][0]};",
        f"inline constexpr uint32 kStatsHudTextColorG = {stats_hud['overlay']['textColor'][1]};",
        f"inline constexpr uint32 kStatsHudTextColorB = {stats_hud['overlay']['textColor'][2]};",
        f"inline constexpr uint32 kStatsHudBackgroundColorR = {stats_hud['overlay']['backgroundColor'][0]};",
        f"inline constexpr uint32 kStatsHudBackgroundColorG = {stats_hud['overlay']['backgroundColor'][1]};",
        f"inline constexpr uint32 kStatsHudBackgroundColorB = {stats_hud['overlay']['backgroundColor'][2]};",
        f"inline constexpr const char* kLogCategoryAppLifecycle = {cpp_string(log_categories['appLifecycle'])};",
        f"inline constexpr const char* kLogCategoryRendererDeviceAdapter = {cpp_string(log_categories['rendererDeviceAdapter'])};",
        f"inline constexpr const char* kLogCategoryRendererFrameMetrics = {cpp_string(log_categories['rendererFrameMetrics'])};",
        f"inline constexpr const char* kLogCategoryRendererStatsHud = {cpp_string(log_categories['rendererStatsHud'])};",
        f"inline constexpr const char* kLogCategoryRendererRenderGraphContract = {cpp_string(log_categories['rendererRenderGraphContract'])};",
        f"inline constexpr const char* kLogCategoryRendererMaterialState = {cpp_string(log_categories['rendererMaterialState'])};",
        f"inline constexpr const char* kLogCategoryRendererResourceLabel = {cpp_string(log_categories['rendererResourceLabel'])};",
        f"inline constexpr const char* kLogCategoryRendererResourceLeak = {cpp_string(log_categories['rendererResourceLeak'])};",
        f"inline constexpr const char* kLogCategoryRendererResourceLifecycle = {cpp_string(log_categories['rendererResourceLifecycle'])};",
        f"inline constexpr const char* kLogCategoryRendererResourceMemory = {cpp_string(log_categories['rendererResourceMemory'])};",
        f"inline constexpr const char* kLogCategoryRendererValidationMessage = {cpp_string(log_categories['rendererValidationMessage'])};",
        f"inline constexpr const char* kLogCategoryRendererValidationStatus = {cpp_string(log_categories['rendererValidationStatus'])};",
        f"inline constexpr const char* kSceneVertexBufferLabel = {cpp_string(resource_labels['sceneVertexBuffer'])};",
        f"inline constexpr const char* kSceneIndexBufferLabel = {cpp_string(resource_labels['sceneIndexBuffer'])};",
        f"inline constexpr const char* kCameraUniformBufferLabel = {cpp_string(resource_labels['cameraUniformBuffer'])};",
        f"inline constexpr const char* kCameraUniformBufferFrameLabelPrefix = {cpp_string(resource_labels['cameraUniformBufferFramePrefix'])};",
        f"inline constexpr const char* kLightingUniformBufferLabel = {cpp_string(resource_labels['lightingUniformBuffer'])};",
        f"inline constexpr const char* kLightingUniformBufferFrameLabelPrefix = {cpp_string(resource_labels['lightingUniformBufferFramePrefix'])};",
        f"inline constexpr const char* kInstanceTransformBufferLabel = {cpp_string(resource_labels['instanceTransformBuffer'])};",
        f"inline constexpr const char* kInstanceTransformBufferFrameLabelPrefix = {cpp_string(resource_labels['instanceTransformBufferFramePrefix'])};",
        f"inline constexpr const char* kSwapchainReadbackBufferLabel = {cpp_string(resource_labels['swapchainReadbackBuffer'])};",
        f"inline constexpr const char* kStatsHudOverlayUploadBufferLabel = {cpp_string(resource_labels['statsHudOverlayUploadBuffer'])};",
        f"inline constexpr const char* kOffscreenReadbackBufferLabel = {cpp_string(resource_labels['offscreenReadbackBuffer'])};",
        f"inline constexpr const char* kDefaultGpuBufferLabel = {cpp_string(resource_labels['defaultGpuBuffer'])};",
        f"inline constexpr const char* kDefaultReadbackBufferLabel = {cpp_string(resource_labels['defaultReadbackBuffer'])};",
        f"inline constexpr const char* kVmaAllocatorLabel = {cpp_string(resource_labels['vmaAllocator'])};",
        f"inline constexpr const char* kOffscreenColorImageLabel = {cpp_string(resource_labels['offscreenColorImage'])};",
        f"inline constexpr const char* kDepthImageResourceLabel = {cpp_string(resource_labels['depthImageResource'])};",
        f"inline constexpr const char* kProceduralTextureImageLabel = {cpp_string(resource_labels['proceduralTextureImage'])};",
        f"inline constexpr const char* kProceduralTextureStagingBufferLabel = {cpp_string(resource_labels['proceduralTextureStagingBuffer'])};",
        f"inline constexpr const char* kDiagnosticGpuStartupPath = {cpp_string(diagnostic_messages['gpuStartupPath'])};",
        f"inline constexpr const char* kDiagnosticSceneGeometryPrefix = {cpp_string(diagnostic_messages['sceneGeometryPrefix'])};",
        f"inline constexpr const char* kDiagnosticStatsHudOverlayCreated = {cpp_string(diagnostic_messages['statsHudOverlayCreated'])};",
        f"inline constexpr const char* kDiagnosticCameraControlsPrefix = {cpp_string(diagnostic_messages['cameraControlsPrefix'])};",
        f"inline constexpr const char* kDiagnosticControlsCloseSuffix = {cpp_string(diagnostic_messages['controlsCloseSuffix'])};",
        f"inline constexpr const char* kDiagnosticRenderModeControlsPrefix = {cpp_string(diagnostic_messages['renderModeControlsPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightControlsPrefix = {cpp_string(diagnostic_messages['lightControlsPrefix'])};",
        f"inline constexpr const char* kDiagnosticAnimationControlsPrefix = {cpp_string(diagnostic_messages['animationControlsPrefix'])};",
        f"inline constexpr const char* kDiagnosticCaptureControlsPrefix = {cpp_string(diagnostic_messages['captureControlsPrefix'])};",
        f"inline constexpr const char* kDiagnosticManualInputIsolated = {cpp_string(diagnostic_messages['manualInputIsolated'])};",
        f"inline constexpr const char* kDiagnosticStatsHudPrefix = {cpp_string(diagnostic_messages['statsHudPrefix'])};",
        f"inline constexpr const char* kDiagnosticStatsHudEnabled = {cpp_string(diagnostic_messages['statsHudEnabled'])};",
        f"inline constexpr const char* kDiagnosticStatsHudDisabled = {cpp_string(diagnostic_messages['statsHudDisabled'])};",
        f"inline constexpr const char* kDiagnosticCameraPresetInitialPrefix = {cpp_string(diagnostic_messages['cameraPresetInitialPrefix'])};",
        f"inline constexpr const char* kDiagnosticAnimationSpeedPrefix = {cpp_string(diagnostic_messages['animationSpeedPrefix'])};",
        f"inline constexpr const char* kDiagnosticInitialReason = {cpp_string(diagnostic_messages['initialReason'])};",
        f"inline constexpr const char* kDiagnosticDeviceSelectedPrefix = {cpp_string(diagnostic_messages['deviceSelectedPrefix'])};",
        f"inline constexpr const char* kDiagnosticValidationStatusPrefix = {cpp_string(diagnostic_messages['validationStatusPrefix'])};",
        f"inline constexpr const char* kDiagnosticValidationMessagePrefix = {cpp_string(diagnostic_messages['validationMessagePrefix'])};",
        f"inline constexpr const char* kDiagnosticValidationEnabled = {cpp_string(diagnostic_messages['validationEnabled'])};",
        f"inline constexpr const char* kDiagnosticValidationUnavailable = {cpp_string(diagnostic_messages['validationUnavailable'])};",
        f"inline constexpr const char* kDiagnosticValidationNotRequested = {cpp_string(diagnostic_messages['validationNotRequested'])};",
        f"inline constexpr const char* kDiagnosticDebugMessengerCreated = {cpp_string(diagnostic_messages['debugMessengerCreated'])};",
        f"inline constexpr const char* kDiagnosticVmaAllocatorCreated = {cpp_string(diagnostic_messages['vmaAllocatorCreated'])};",
        f"inline constexpr const char* kDiagnosticVertexBufferCreated = {cpp_string(diagnostic_messages['vertexBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticIndexBufferCreated = {cpp_string(diagnostic_messages['indexBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticInstanceTransformBufferCreated = {cpp_string(diagnostic_messages['instanceTransformBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticCameraUniformBufferCreated = {cpp_string(diagnostic_messages['cameraUniformBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticLightingUniformBufferCreated = {cpp_string(diagnostic_messages['lightingUniformBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticTextureDescriptorSetCreated = {cpp_string(diagnostic_messages['textureDescriptorSetCreated'])};",
        f"inline constexpr const char* kDiagnosticDepthImageCreated = {cpp_string(diagnostic_messages['depthImageCreated'])};",
        f"inline constexpr const char* kDiagnosticInitialGraphicsPipelineVariantCreated = {cpp_string(diagnostic_messages['initialGraphicsPipelineVariantCreated'])};",
        f"inline constexpr const char* kDiagnosticGraphicsPipelineCreated = {cpp_string(diagnostic_messages['graphicsPipelineCreated'])};",
        f"inline constexpr const char* kDiagnosticReadbackBufferCreated = {cpp_string(diagnostic_messages['readbackBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticOffscreenImageCreatedPrefix = {cpp_string(diagnostic_messages['offscreenImageCreatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticHeadlessOffscreenShutdownComplete = {cpp_string(diagnostic_messages['headlessOffscreenShutdownComplete'])};",
        f"inline constexpr const char* kDiagnosticMaterialPrefix = {cpp_string(diagnostic_messages['materialPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialPresetPrefix = {cpp_string(diagnostic_messages['materialPresetPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialPresetSeparator = {cpp_string(diagnostic_messages['materialPresetSeparator'])};",
        f"inline constexpr const char* kDiagnosticMaterialSceneIdCountPrefix = {cpp_string(diagnostic_messages['materialSceneIdCountPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialTextureSetPrefix = {cpp_string(diagnostic_messages['materialTextureSetPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialAtlasTilePrefix = {cpp_string(diagnostic_messages['materialAtlasTilePrefix'])};",
        f"inline constexpr const char* kDiagnosticRenderObjectsCountPrefix = {cpp_string(diagnostic_messages['renderObjectsCountPrefix'])};",
        f"inline constexpr const char* kDiagnosticRenderObjectsSourceInstancesPrefix = {cpp_string(diagnostic_messages['renderObjectsSourceInstancesPrefix'])};",
        f"inline constexpr const char* kDiagnosticRenderObjectsMaterialIdCountPrefix = {cpp_string(diagnostic_messages['renderObjectsMaterialIdCountPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameResourceRingPrefix = {cpp_string(diagnostic_messages['frameResourceRingPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameResourceCameraBuffersPrefix = {cpp_string(diagnostic_messages['frameResourceCameraBuffersPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameResourceLightingBuffersPrefix = {cpp_string(diagnostic_messages['frameResourceLightingBuffersPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameResourceInstanceBuffersPrefix = {cpp_string(diagnostic_messages['frameResourceInstanceBuffersPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameResourceDescriptorSetsPrefix = {cpp_string(diagnostic_messages['frameResourceDescriptorSetsPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightingDirectionPrefix = {cpp_string(diagnostic_messages['lightingDirectionPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightingAmbientPrefix = {cpp_string(diagnostic_messages['lightingAmbientPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightingDiffusePrefix = {cpp_string(diagnostic_messages['lightingDiffusePrefix'])};",
        f"inline constexpr const char* kDiagnosticLightingModePrefix = {cpp_string(diagnostic_messages['lightingModePrefix'])};",
        f"inline constexpr const char* kDiagnosticSceneUsesRotatingInstanceTransforms = {cpp_string(diagnostic_messages['sceneUsesRotatingInstanceTransforms'])};",
        f"inline constexpr const char* kDiagnosticSceneInstanceCountPrefix = {cpp_string(diagnostic_messages['sceneInstanceCountPrefix'])};",
        f"inline constexpr const char* kDiagnosticAnimationInitialTimePrefix = {cpp_string(diagnostic_messages['animationInitialTimePrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotRequestedCapturePrefix = {cpp_string(diagnostic_messages['screenshotRequestedCapturePrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotMetadataSidecarPrefix = {cpp_string(diagnostic_messages['screenshotMetadataSidecarPrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotHotkeyCapturePrefix = {cpp_string(diagnostic_messages['screenshotHotkeyCapturePrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotHotkeyCaptureSeparator = {cpp_string(diagnostic_messages['screenshotHotkeyCaptureSeparator'])};",
        f"inline constexpr const char* kDiagnosticScreenshotReadbackPrefix = {cpp_string(diagnostic_messages['screenshotReadbackPrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotErrorDimensionsMustBePositive = {cpp_string(diagnostic_messages['screenshotErrorDimensionsMustBePositive'])};",
        f"inline constexpr const char* kDiagnosticScreenshotErrorOutputOpenFailed = {cpp_string(diagnostic_messages['screenshotErrorOutputOpenFailed'])};",
        f"inline constexpr const char* kDiagnosticScreenshotOffscreenFrameDumpPrefix = {cpp_string(diagnostic_messages['screenshotOffscreenFrameDumpPrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotOffscreenReadbackPrefix = {cpp_string(diagnostic_messages['screenshotOffscreenReadbackPrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotHotkeyReadbackDisabled = {cpp_string(diagnostic_messages['screenshotHotkeyReadbackDisabled'])};",
        f"inline constexpr const char* kDiagnosticScreenshotWindowCaptureFilePrefix = {cpp_string(diagnostic_messages['screenshotWindowCaptureFilePrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotFrameDumpFilePrefix = {cpp_string(diagnostic_messages['screenshotFrameDumpFilePrefix'])};",
        f"inline constexpr const char* kDiagnosticScreenshotWindowHotkeyCaptureKind = {cpp_string(diagnostic_messages['screenshotWindowHotkeyCaptureKind'])};",
        f"inline constexpr const char* kDiagnosticScreenshotWindowHotkeyRequestEvent = {cpp_string(diagnostic_messages['screenshotWindowHotkeyRequestEvent'])};",
        f"inline constexpr const char* kDiagnosticScreenshotImageWrittenEvent = {cpp_string(diagnostic_messages['screenshotImageWrittenEvent'])};",
        f"inline constexpr const char* kDiagnosticScreenshotMetadataWrittenEvent = {cpp_string(diagnostic_messages['screenshotMetadataWrittenEvent'])};",
        f"inline constexpr const char* kDiagnosticScreenshotWindowHotkeyRequestKind = {cpp_string(diagnostic_messages['screenshotWindowHotkeyRequestKind'])};",
        f"inline constexpr const char* kDiagnosticScreenshotHeadlessFrameCaptureKind = {cpp_string(diagnostic_messages['screenshotHeadlessFrameCaptureKind'])};",
        f"inline constexpr const char* kDiagnosticScreenshotWindowFinalCaptureKind = {cpp_string(diagnostic_messages['screenshotWindowFinalCaptureKind'])};",
        f"inline constexpr const char* kDiagnosticScreenshotHeadlessFinalCaptureKind = {cpp_string(diagnostic_messages['screenshotHeadlessFinalCaptureKind'])};",
        f"inline constexpr const char* kDiagnosticWindowTitleTokenSeparator = {cpp_string(diagnostic_messages['windowTitleTokenSeparator'])};",
        f"inline constexpr const char* kDiagnosticInputBindingEntrySeparator = {cpp_string(diagnostic_messages['inputBindingEntrySeparator'])};",
        f"inline constexpr const char* kDiagnosticInputBindingKeyLabelSeparator = {cpp_string(diagnostic_messages['inputBindingKeyLabelSeparator'])};",
        f"inline constexpr const char* kDiagnosticDimensionSeparator = {cpp_string(diagnostic_messages['dimensionSeparator'])};",
        f"inline constexpr const char* kDiagnosticStatsHudUnavailableValue = {cpp_string(diagnostic_messages['statsHudUnavailableValue'])};",
        f"inline constexpr const char* kDiagnosticFormatNameR8G8B8A8Unorm = {cpp_string(diagnostic_messages['formatNameR8G8B8A8Unorm'])};",
        f"inline constexpr const char* kDiagnosticFormatNameOther = {cpp_string(diagnostic_messages['formatNameOther'])};",
        f"inline constexpr const char* kDiagnosticResourceEventRegistered = {cpp_string(diagnostic_messages['resourceEventRegistered'])};",
        f"inline constexpr const char* kDiagnosticResourceEventUnregisterUnknown = {cpp_string(diagnostic_messages['resourceEventUnregisterUnknown'])};",
        f"inline constexpr const char* kDiagnosticResourceEventUnregistered = {cpp_string(diagnostic_messages['resourceEventUnregistered'])};",
        f"inline constexpr const char* kDiagnosticResourceTypeAllocator = {cpp_string(diagnostic_messages['resourceTypeAllocator'])};",
        f"inline constexpr const char* kDiagnosticMemoryReasonAllocatorCreated = {cpp_string(diagnostic_messages['memoryReasonAllocatorCreated'])};",
        f"inline constexpr const char* kDiagnosticMemoryReasonVisibleResourceReady = {cpp_string(diagnostic_messages['memoryReasonVisibleResourceReady'])};",
        f"inline constexpr const char* kDiagnosticMemoryReasonVisibleShutdown = {cpp_string(diagnostic_messages['memoryReasonVisibleShutdown'])};",
        f"inline constexpr const char* kDiagnosticMemoryReasonHeadlessResourceReady = {cpp_string(diagnostic_messages['memoryReasonHeadlessResourceReady'])};",
        f"inline constexpr const char* kDiagnosticMemoryReasonHeadlessShutdown = {cpp_string(diagnostic_messages['memoryReasonHeadlessShutdown'])};",
        f"inline constexpr const char* kDiagnosticLifecycleGpuWindowShutdownState = {cpp_string(diagnostic_messages['lifecycleGpuWindowShutdownState'])};",
        f"inline constexpr const char* kDiagnosticDescriptorEventModel = {cpp_string(diagnostic_messages['descriptorEventModel'])};",
        f"inline constexpr const char* kDiagnosticDescriptorEventLayoutCreated = {cpp_string(diagnostic_messages['descriptorEventLayoutCreated'])};",
        f"inline constexpr const char* kDiagnosticDescriptorEventPoolCreated = {cpp_string(diagnostic_messages['descriptorEventPoolCreated'])};",
        f"inline constexpr const char* kDiagnosticDescriptorEventSetAllocated = {cpp_string(diagnostic_messages['descriptorEventSetAllocated'])};",
        f"inline constexpr const char* kDiagnosticDescriptorEventWritesUpdated = {cpp_string(diagnostic_messages['descriptorEventWritesUpdated'])};",
        f"inline constexpr const char* kDiagnosticPipelineEventSelected = {cpp_string(diagnostic_messages['pipelineEventSelected'])};",
        f"inline constexpr const char* kDiagnosticSwapchainCapabilitiesPrefix = {cpp_string(diagnostic_messages['swapchainCapabilitiesPrefix'])};",
        f"inline constexpr const char* kDiagnosticSwapchainCapabilitiesPresentModePrefix = {cpp_string(diagnostic_messages['swapchainCapabilitiesPresentModePrefix'])};",
        f"inline constexpr const char* kDiagnosticSwapchainCapabilitiesImageCountPrefix = {cpp_string(diagnostic_messages['swapchainCapabilitiesImageCountPrefix'])};",
        f"inline constexpr const char* kDiagnosticSwapchainCreatingResourcesPrefix = {cpp_string(diagnostic_messages['swapchainCreatingResourcesPrefix'])};",
        f"inline constexpr const char* kDiagnosticSwapchainCreated = {cpp_string(diagnostic_messages['swapchainCreated'])};",
        f"inline constexpr const char* kDiagnosticSwapchainRecreateWhileMinimized = {cpp_string(diagnostic_messages['swapchainRecreateWhileMinimized'])};",
        f"inline constexpr const char* kDiagnosticSwapchainRecreateAfterResize = {cpp_string(diagnostic_messages['swapchainRecreateAfterResize'])};",
        f"inline constexpr const char* kDiagnosticSwapchainOutOfDateDuringAcquire = {cpp_string(diagnostic_messages['swapchainOutOfDateDuringAcquire'])};",
        f"inline constexpr const char* kDiagnosticSwapchainRecreateAfterPresent = {cpp_string(diagnostic_messages['swapchainRecreateAfterPresent'])};",
        f"inline constexpr const char* kDiagnosticSwapchainRecreatingResources = {cpp_string(diagnostic_messages['swapchainRecreatingResources'])};",
        f"inline constexpr const char* kDiagnosticPresentedFramePrefix = {cpp_string(diagnostic_messages['presentedFramePrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameMetricsPrefix = {cpp_string(diagnostic_messages['frameMetricsPrefix'])};",
        f"inline constexpr const char* kDiagnosticRenderedFramesTotalPrefix = {cpp_string(diagnostic_messages['renderedFramesTotalPrefix'])};",
        f"inline constexpr const char* kDiagnosticOffscreenRenderSubmittedFramePrefix = {cpp_string(diagnostic_messages['offscreenRenderSubmittedFramePrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraStatePrefix = {cpp_string(diagnostic_messages['cameraStatePrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraPresetPrefix = {cpp_string(diagnostic_messages['cameraPresetPrefix'])};",
        f"inline constexpr const char* kDiagnosticRenderModeStatePrefix = {cpp_string(diagnostic_messages['renderModeStatePrefix'])};",
        f"inline constexpr const char* kDiagnosticLightStatePrefix = {cpp_string(diagnostic_messages['lightStatePrefix'])};",
        f"inline constexpr const char* kDiagnosticAnimationStatePrefix = {cpp_string(diagnostic_messages['animationStatePrefix'])};",
        f"inline constexpr const char* kDiagnosticAnimationPausedState = {cpp_string(diagnostic_messages['animationPausedState'])};",
        f"inline constexpr const char* kDiagnosticAnimationResumedState = {cpp_string(diagnostic_messages['animationResumedState'])};",
        f"inline constexpr const char* kDiagnosticAnimationStepRequestedState = {cpp_string(diagnostic_messages['animationStepRequestedState'])};",
        f"inline constexpr const char* kDiagnosticAnimationStepIgnoredWhileRunningState = {cpp_string(diagnostic_messages['animationStepIgnoredWhileRunningState'])};",
        f"inline constexpr const char* kDiagnosticAnimationSteppedOneFrame = {cpp_string(diagnostic_messages['animationSteppedOneFrame'])};",
        f"inline constexpr const char* kDiagnosticControlReasonChanged = {cpp_string(diagnostic_messages['controlReasonChanged'])};",
        f"inline constexpr const char* kDiagnosticControlReasonScripted = {cpp_string(diagnostic_messages['controlReasonScripted'])};",
        f"inline constexpr const char* kDiagnosticScriptedInputScheduledPrefix = {cpp_string(diagnostic_messages['scriptedInputScheduledPrefix'])};",
        f"inline constexpr const char* kDiagnosticScriptedResizeScheduledPrefix = {cpp_string(diagnostic_messages['scriptedResizeScheduledPrefix'])};",
        f"inline constexpr const char* kDiagnosticScriptedEventCountSuffix = {cpp_string(diagnostic_messages['scriptedEventCountSuffix'])};",
        f"inline constexpr const char* kDiagnosticScriptedInputFramePrefix = {cpp_string(diagnostic_messages['scriptedInputFramePrefix'])};",
        f"inline constexpr const char* kDiagnosticScriptedInputKeySeparator = {cpp_string(diagnostic_messages['scriptedInputKeySeparator'])};",
        f"inline constexpr const char* kDiagnosticScriptedResizeFramePrefix = {cpp_string(diagnostic_messages['scriptedResizeFramePrefix'])};",
        f"inline constexpr const char* kDiagnosticScriptedResizeSizeSeparator = {cpp_string(diagnostic_messages['scriptedResizeSizeSeparator'])};",
        f"inline constexpr const char* kDiagnosticWindowCreated = {cpp_string(diagnostic_messages['windowCreated'])};",
        f"inline constexpr const char* kDiagnosticWindowMinimized = {cpp_string(diagnostic_messages['windowMinimized'])};",
        f"inline constexpr const char* kDiagnosticWindowResizedPrefix = {cpp_string(diagnostic_messages['windowResizedPrefix'])};",
        f"inline constexpr const char* kDiagnosticWindowDestroyed = {cpp_string(diagnostic_messages['windowDestroyed'])};",
        f"inline constexpr const char* kDiagnosticErrorStatsHudOverlayCreateFailed = {cpp_string(diagnostic_messages['errorStatsHudOverlayCreateFailed'])};",
        f"inline constexpr const char* kDiagnosticErrorUnsupportedScriptedInputKeyPrefix = {cpp_string(diagnostic_messages['errorUnsupportedScriptedInputKeyPrefix'])};",
        f"inline constexpr const char* kDiagnosticErrorInvalidScriptedInputExpectedFrameKey = {cpp_string(diagnostic_messages['errorInvalidScriptedInputExpectedFrameKey'])};",
        f"inline constexpr const char* kDiagnosticErrorInvalidScriptedInputFramePrefix = {cpp_string(diagnostic_messages['errorInvalidScriptedInputFramePrefix'])};",
        f"inline constexpr const char* kDiagnosticErrorInvalidScriptedResizeExpectedFrameSize = {cpp_string(diagnostic_messages['errorInvalidScriptedResizeExpectedFrameSize'])};",
        f"inline constexpr const char* kDiagnosticErrorInvalidScriptedResizePrefix = {cpp_string(diagnostic_messages['errorInvalidScriptedResizePrefix'])};",
        f"inline constexpr const char* kDiagnosticErrorGpuWindowCreateFailed = {cpp_string(diagnostic_messages['errorGpuWindowCreateFailed'])};",
        f"inline constexpr const char* kDiagnosticErrorStatsHudBrushCreateFailed = {cpp_string(diagnostic_messages['errorStatsHudBrushCreateFailed'])};",
        f"inline constexpr const char* kDiagnosticErrorNoVulkanPhysicalDevices = {cpp_string(diagnostic_messages['errorNoVulkanPhysicalDevices'])};",
        f"inline constexpr const char* kDiagnosticErrorSwapchainTransferSourceReadbackUnsupported = {cpp_string(diagnostic_messages['errorSwapchainTransferSourceReadbackUnsupported'])};",
        f"inline constexpr const char* kDiagnosticErrorSwapchainTransferDestinationHudUnsupported = {cpp_string(diagnostic_messages['errorSwapchainTransferDestinationHudUnsupported'])};",
        f"inline constexpr const char* kDiagnosticErrorHeadlessGpuRequiresScreenshot = {cpp_string(diagnostic_messages['errorHeadlessGpuRequiresScreenshot'])};",
        f"inline constexpr const char* kDiagnosticErrorRenderPassColorAttachmentRoleInvalid = {cpp_string(diagnostic_messages['errorRenderPassColorAttachmentRoleInvalid'])};",
        f"inline constexpr const char* kDiagnosticErrorRenderPassColorAttachmentFormatUndefined = {cpp_string(diagnostic_messages['errorRenderPassColorAttachmentFormatUndefined'])};",
        f"inline constexpr const char* kDiagnosticErrorRenderPassDepthAttachmentRoleInvalid = {cpp_string(diagnostic_messages['errorRenderPassDepthAttachmentRoleInvalid'])};",
        f"inline constexpr const char* kDiagnosticErrorRenderPassDepthAttachmentFormatUndefined = {cpp_string(diagnostic_messages['errorRenderPassDepthAttachmentFormatUndefined'])};",
        f"inline constexpr const char* kDiagnosticErrorUnsupportedFrameGraphPassKind = {cpp_string(diagnostic_messages['errorUnsupportedFrameGraphPassKind'])};",
        f"inline constexpr const char* kDiagnosticErrorSceneFrameGraphPassColorAttachmentCount = {cpp_string(diagnostic_messages['errorSceneFrameGraphPassColorAttachmentCount'])};",
        f"inline constexpr const char* kDiagnosticErrorSceneFrameGraphPassWritesDepth = {cpp_string(diagnostic_messages['errorSceneFrameGraphPassWritesDepth'])};",
        f"inline constexpr const char* kDiagnosticErrorPipelineVariantCacheIndexOutOfRange = {cpp_string(diagnostic_messages['errorPipelineVariantCacheIndexOutOfRange'])};",
        f"inline constexpr const char* kDiagnosticErrorPipelineVariantKeyFrameGraphMismatch = {cpp_string(diagnostic_messages['errorPipelineVariantKeyFrameGraphMismatch'])};",
        f"inline constexpr const char* kDiagnosticErrorPipelineVariantKeyShaderInterfaceMismatch = {cpp_string(diagnostic_messages['errorPipelineVariantKeyShaderInterfaceMismatch'])};",
        f"inline constexpr const char* kDiagnosticErrorPipelineVariantCacheKeyMismatch = {cpp_string(diagnostic_messages['errorPipelineVariantCacheKeyMismatch'])};",
        f"inline constexpr const char* kDiagnosticErrorFileOpenPrefix = {cpp_string(diagnostic_messages['errorFileOpenPrefix'])};",
        f"inline constexpr const char* kDiagnosticErrorOneTimeCommandRequiresFenceWaitBeforeCleanup = {cpp_string(diagnostic_messages['errorOneTimeCommandRequiresFenceWaitBeforeCleanup'])};",
        f"inline constexpr const char* kDiagnosticErrorOneTimeCommandNotInitialized = {cpp_string(diagnostic_messages['errorOneTimeCommandNotInitialized'])};",
        f"inline constexpr const char* kDiagnosticErrorVulkanLoaderNotFound = {cpp_string(diagnostic_messages['errorVulkanLoaderNotFound'])};",
        f"inline constexpr const char* kDiagnosticErrorVkGetInstanceProcAddrNotFound = {cpp_string(diagnostic_messages['errorVkGetInstanceProcAddrNotFound'])};",
        f"inline constexpr const char* kDiagnosticErrorRequiredGlobalVulkanFunctionsMissing = {cpp_string(diagnostic_messages['errorRequiredGlobalVulkanFunctionsMissing'])};",
        f"inline constexpr const char* kDiagnosticErrorMissingVulkanFunctionPrefix = {cpp_string(diagnostic_messages['errorMissingVulkanFunctionPrefix'])};",
        f"inline constexpr const char* kDiagnosticErrorNoGraphicsPresentQueueFamily = {cpp_string(diagnostic_messages['errorNoGraphicsPresentQueueFamily'])};",
        f"inline constexpr const char* kDiagnosticErrorNoGraphicsQueueFamily = {cpp_string(diagnostic_messages['errorNoGraphicsQueueFamily'])};",
        f"inline constexpr const char* kDiagnosticErrorNoCompatibleVulkanMemoryType = {cpp_string(diagnostic_messages['errorNoCompatibleVulkanMemoryType'])};",
        f"inline constexpr const char* kDiagnosticErrorGpuScreenshotOutputOpenFailed = {cpp_string(diagnostic_messages['errorGpuScreenshotOutputOpenFailed'])};",
        f"inline constexpr const char* kDiagnosticErrorVkResultFailureSeparator = {cpp_string(diagnostic_messages['errorVkResultFailureSeparator'])};",
        f"inline constexpr const char* kDiagnosticValidationLayerEnabled = {cpp_string(diagnostic_messages['validationLayerEnabled'])};",
        f"inline constexpr const char* kDiagnosticValidationLayerUnavailable = {cpp_string(diagnostic_messages['validationLayerUnavailable'])};",
        f"inline constexpr const char* kDiagnosticDebugUtilsExtensionEnabled = {cpp_string(diagnostic_messages['debugUtilsExtensionEnabled'])};",
        f"inline constexpr const char* kDiagnosticDebugUtilsExtensionUnavailable = {cpp_string(diagnostic_messages['debugUtilsExtensionUnavailable'])};",
        f"inline constexpr const char* kDiagnosticStatsHudFramebufferUploadBufferCreated = {cpp_string(diagnostic_messages['statsHudFramebufferUploadBufferCreated'])};",
        f"inline constexpr const char* kDiagnosticSyncFramesInFlightPrefix = {cpp_string(diagnostic_messages['syncFramesInFlightPrefix'])};",
        f"inline constexpr const char* kDiagnosticTimestampQueryEnabledPrefix = {cpp_string(diagnostic_messages['timestampQueryEnabledPrefix'])};",
        f"inline constexpr const char* kDiagnosticTimestampQueryUnavailablePrefix = {cpp_string(diagnostic_messages['timestampQueryUnavailablePrefix'])};",
        f"inline constexpr const char* kDiagnosticTimestampQueryPeriodPrefix = {cpp_string(diagnostic_messages['timestampQueryPeriodPrefix'])};",
        f"inline constexpr const char* kDiagnosticTimestampQueryFrameSlotsPrefix = {cpp_string(diagnostic_messages['timestampQueryFrameSlotsPrefix'])};",
        f"inline constexpr const char* kDiagnosticVisibleShutdownComplete = {cpp_string(diagnostic_messages['visibleShutdownComplete'])};",
        f"inline constexpr const char* kDiagnosticHeadlessStartupPath = {cpp_string(diagnostic_messages['headlessStartupPath'])};",
        f"inline constexpr const char* kDiagnosticGpuMemorySummaryPrefix = {cpp_string(diagnostic_messages['gpuMemorySummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticGpuAllocatorCreated = {cpp_string(diagnostic_messages['gpuAllocatorCreated'])};",
        f"inline constexpr const char* kDiagnosticGpuBufferAllocatedPrefix = {cpp_string(diagnostic_messages['gpuBufferAllocatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticGpuImageAllocatedPrefix = {cpp_string(diagnostic_messages['gpuImageAllocatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticResourceUnregisterUnknownPrefix = {cpp_string(diagnostic_messages['resourceUnregisterUnknownPrefix'])};",
        f"inline constexpr const char* kDiagnosticResourceUnregisteredPrefix = {cpp_string(diagnostic_messages['resourceUnregisteredPrefix'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandResourcesReleasedPrefix = {cpp_string(diagnostic_messages['oneTimeCommandResourcesReleasedPrefix'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandBeginPrefix = {cpp_string(diagnostic_messages['oneTimeCommandBeginPrefix'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandQueueFamilySeparator = {cpp_string(diagnostic_messages['oneTimeCommandQueueFamilySeparator'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandSubmitPrefix = {cpp_string(diagnostic_messages['oneTimeCommandSubmitPrefix'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandWaitForFenceSeparator = {cpp_string(diagnostic_messages['oneTimeCommandWaitForFenceSeparator'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandCompletePrefix = {cpp_string(diagnostic_messages['oneTimeCommandCompletePrefix'])};",
        f"inline constexpr const char* kDiagnosticOneTimeCommandWaitedTrueSuffix = {cpp_string(diagnostic_messages['oneTimeCommandWaitedTrueSuffix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanPrefix = {cpp_string(diagnostic_messages['textureUploadPlanPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadStagingReadyPrefix = {cpp_string(diagnostic_messages['textureUploadStagingReadyPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadTransitionPrefix = {cpp_string(diagnostic_messages['textureUploadTransitionPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadTransitionSeparator = {cpp_string(diagnostic_messages['textureUploadTransitionSeparator'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadCopyPrefix = {cpp_string(diagnostic_messages['textureUploadCopyPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadCopyExtentSeparator = {cpp_string(diagnostic_messages['textureUploadCopyExtentSeparator'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadExtentDimensionSeparator = {cpp_string(diagnostic_messages['textureUploadExtentDimensionSeparator'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadSubmittedPrefix = {cpp_string(diagnostic_messages['textureUploadSubmittedPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadTransientResourcesReleased = {cpp_string(diagnostic_messages['textureUploadTransientResourcesReleased'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceContractPrefix = {cpp_string(diagnostic_messages['shaderInterfaceContractPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceVersionPrefix = {cpp_string(diagnostic_messages['shaderInterfaceVersionPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceDescriptorSetPrefix = {cpp_string(diagnostic_messages['shaderInterfaceDescriptorSetPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceDescriptorBindingsPrefix = {cpp_string(diagnostic_messages['shaderInterfaceDescriptorBindingsPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceVertexBindingsPrefix = {cpp_string(diagnostic_messages['shaderInterfaceVertexBindingsPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceVertexAttributesPrefix = {cpp_string(diagnostic_messages['shaderInterfaceVertexAttributesPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfacePositionPrefix = {cpp_string(diagnostic_messages['shaderInterfacePositionPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceNormalPrefix = {cpp_string(diagnostic_messages['shaderInterfaceNormalPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceColorPrefix = {cpp_string(diagnostic_messages['shaderInterfaceColorPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceUvPrefix = {cpp_string(diagnostic_messages['shaderInterfaceUvPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceInstanceTransformPrefix = {cpp_string(diagnostic_messages['shaderInterfaceInstanceTransformPrefix'])};",
        f"inline constexpr const char* kDiagnosticShaderInterfaceInstanceMaterialPrefix = {cpp_string(diagnostic_messages['shaderInterfaceInstanceMaterialPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantPrefix = {cpp_string(diagnostic_messages['pipelineVariantPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantDescriptorBindingsPrefix = {cpp_string(diagnostic_messages['pipelineVariantDescriptorBindingsPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantVertexBindingsPrefix = {cpp_string(diagnostic_messages['pipelineVariantVertexBindingsPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantVertexAttributesPrefix = {cpp_string(diagnostic_messages['pipelineVariantVertexAttributesPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantFrameGraphPrefix = {cpp_string(diagnostic_messages['pipelineVariantFrameGraphPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantColorAttachmentsPrefix = {cpp_string(diagnostic_messages['pipelineVariantColorAttachmentsPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantShaderInterfacePrefix = {cpp_string(diagnostic_messages['pipelineVariantShaderInterfacePrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantDepthTestPrefix = {cpp_string(diagnostic_messages['pipelineVariantDepthTestPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantDepthWritePrefix = {cpp_string(diagnostic_messages['pipelineVariantDepthWritePrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantCacheHitPrefix = {cpp_string(diagnostic_messages['pipelineVariantCacheHitPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantCacheMissPrefix = {cpp_string(diagnostic_messages['pipelineVariantCacheMissPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineVariantCacheCreatedPrefix = {cpp_string(diagnostic_messages['pipelineVariantCacheCreatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticPipelineCacheHitsSeparator = {cpp_string(diagnostic_messages['pipelineCacheHitsSeparator'])};",
        f"inline constexpr const char* kDiagnosticPipelineCacheMissesSeparator = {cpp_string(diagnostic_messages['pipelineCacheMissesSeparator'])};",
        f"inline constexpr const char* kDiagnosticPipelineCacheCreatesSeparator = {cpp_string(diagnostic_messages['pipelineCacheCreatesSeparator'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanFormatPrefix = {cpp_string(diagnostic_messages['textureUploadPlanFormatPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanExtentPrefix = {cpp_string(diagnostic_messages['textureUploadPlanExtentPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanBytesPrefix = {cpp_string(diagnostic_messages['textureUploadPlanBytesPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanBytesPerTexelPrefix = {cpp_string(diagnostic_messages['textureUploadPlanBytesPerTexelPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanInitialLayoutPrefix = {cpp_string(diagnostic_messages['textureUploadPlanInitialLayoutPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanTransferLayoutPrefix = {cpp_string(diagnostic_messages['textureUploadPlanTransferLayoutPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanShaderLayoutPrefix = {cpp_string(diagnostic_messages['textureUploadPlanShaderLayoutPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureUploadPlanWaitForUploadFencePrefix = {cpp_string(diagnostic_messages['textureUploadPlanWaitForUploadFencePrefix'])};",
        f"inline constexpr const char* kDiagnosticResourceRegisteredPrefix = {cpp_string(diagnostic_messages['resourceRegisteredPrefix'])};",
        f"inline constexpr const char* kDiagnosticResourceLabelAppliedPrefix = {cpp_string(diagnostic_messages['resourceLabelAppliedPrefix'])};",
        f"inline constexpr const char* kDiagnosticBufferUploadInitialDataCopiedPrefix = {cpp_string(diagnostic_messages['bufferUploadInitialDataCopiedPrefix'])};",
        f"inline constexpr const char* kDiagnosticBufferUploadBytesSeparator = {cpp_string(diagnostic_messages['bufferUploadBytesSeparator'])};",
        f"inline constexpr const char* kDiagnosticDescriptorModelPrefix = {cpp_string(diagnostic_messages['descriptorModelPrefix'])};",
        f"inline constexpr const char* kDiagnosticDescriptorLayoutCreatedPrefix = {cpp_string(diagnostic_messages['descriptorLayoutCreatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticDescriptorPoolCreatedPrefix = {cpp_string(diagnostic_messages['descriptorPoolCreatedPrefix'])};",
        f"inline constexpr const char* kDiagnosticDescriptorSetAllocated = {cpp_string(diagnostic_messages['descriptorSetAllocated'])};",
        f"inline constexpr const char* kDiagnosticDescriptorSetWroteBindingsPrefix = {cpp_string(diagnostic_messages['descriptorSetWroteBindingsPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphPassPrefix = {cpp_string(diagnostic_messages['frameGraphPassPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphColorAttachmentsPrefix = {cpp_string(diagnostic_messages['frameGraphColorAttachmentsPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphHasDepthPrefix = {cpp_string(diagnostic_messages['frameGraphHasDepthPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphWritesDepthPrefix = {cpp_string(diagnostic_messages['frameGraphWritesDepthPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphColorInitialPrefix = {cpp_string(diagnostic_messages['frameGraphColorInitialPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphColorFinalPrefix = {cpp_string(diagnostic_messages['frameGraphColorFinalPrefix'])};",
        f"inline constexpr const char* kDiagnosticFrameGraphDepthFinalPrefix = {cpp_string(diagnostic_messages['frameGraphDepthFinalPrefix'])};",
        f"inline constexpr const char* kDiagnosticLiveResourcesPrefix = {cpp_string(diagnostic_messages['liveResourcesPrefix'])};",
        f"inline constexpr const char* kDiagnosticResourceStillLiveAtShutdownPrefix = {cpp_string(diagnostic_messages['resourceStillLiveAtShutdownPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureSetProceduralAtlasPrefix = {cpp_string(diagnostic_messages['textureSetProceduralAtlasPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureSetTexturesGridPrefix = {cpp_string(diagnostic_messages['textureSetTexturesGridPrefix'])};",
        f"inline constexpr const char* kDiagnosticTextureSetTilePrefix = {cpp_string(diagnostic_messages['textureSetTilePrefix'])};",
        f"inline constexpr const char* kDiagnosticControlSummarySeparator = {cpp_string(diagnostic_messages['controlSummarySeparator'])};",
        f"inline constexpr const char* kDiagnosticVectorComponentSeparator = {cpp_string(diagnostic_messages['vectorComponentSeparator'])};",
        f"inline constexpr const char* kDiagnosticCameraDistanceSummaryPrefix = {cpp_string(diagnostic_messages['cameraDistanceSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraFovSummaryPrefix = {cpp_string(diagnostic_messages['cameraFovSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraYawSummaryPrefix = {cpp_string(diagnostic_messages['cameraYawSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraPitchSummaryPrefix = {cpp_string(diagnostic_messages['cameraPitchSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticCameraPausedSummaryPrefix = {cpp_string(diagnostic_messages['cameraPausedSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticBooleanTrue = {cpp_string(diagnostic_messages['diagnosticBooleanTrue'])};",
        f"inline constexpr const char* kDiagnosticBooleanFalse = {cpp_string(diagnostic_messages['diagnosticBooleanFalse'])};",
        f"inline constexpr const char* kDiagnosticLightDirectionSummaryPrefix = {cpp_string(diagnostic_messages['lightDirectionSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightAmbientSummaryPrefix = {cpp_string(diagnostic_messages['lightAmbientSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticLightDiffuseSummaryPrefix = {cpp_string(diagnostic_messages['lightDiffuseSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialTintSummaryPrefix = {cpp_string(diagnostic_messages['materialTintSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialTextureMixSummaryPrefix = {cpp_string(diagnostic_messages['materialTextureMixSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialEmissiveSummaryPrefix = {cpp_string(diagnostic_messages['materialEmissiveSummaryPrefix'])};",
        f"inline constexpr const char* kDiagnosticMaterialPresetReasonPrefix = {cpp_string(diagnostic_messages['materialPresetReasonPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppLogFilterConfiguration = {cpp_string(diagnostic_messages['appLogFilterConfiguration'])};",
        f"inline constexpr const char* kDiagnosticAppRenderGraphContractPackage = {cpp_string(diagnostic_messages['appRenderGraphContractPackage'])};",
        f"inline constexpr const char* kDiagnosticAppRenderGraphContractSelfCheckFailed = {cpp_string(diagnostic_messages['appRenderGraphContractSelfCheckFailed'])};",
        f"inline constexpr const char* kDiagnosticAppRenderGraphContractSelfCheckPassed = {cpp_string(diagnostic_messages['appRenderGraphContractSelfCheckPassed'])};",
        f"inline constexpr const char* kDiagnosticAppRenderGraphRuntimeSchedule = {cpp_string(diagnostic_messages['appRenderGraphRuntimeSchedule'])};",
        f"inline constexpr const char* kDiagnosticAppFatalPrefix = {cpp_string(diagnostic_messages['appFatalPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppStartup = {cpp_string(diagnostic_messages['appStartup'])};",
        f"inline constexpr const char* kDiagnosticAppProcessIdPrefix = {cpp_string(diagnostic_messages['appProcessIdPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppScenePrefix = {cpp_string(diagnostic_messages['appScenePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppFramesRequestedPrefix = {cpp_string(diagnostic_messages['appFramesRequestedPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppValidationRequestedPrefix = {cpp_string(diagnostic_messages['appValidationRequestedPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppShowWindowPrefix = {cpp_string(diagnostic_messages['appShowWindowPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppGpuPathPrefix = {cpp_string(diagnostic_messages['appGpuPathPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppHeadlessGpuPrefix = {cpp_string(diagnostic_messages['appHeadlessGpuPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppHoldSecondsPrefix = {cpp_string(diagnostic_messages['appHoldSecondsPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppLightPrefix = {cpp_string(diagnostic_messages['appLightPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppClearColorPrefix = {cpp_string(diagnostic_messages['appClearColorPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppMaterialPrefix = {cpp_string(diagnostic_messages['appMaterialPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppRenderModePrefix = {cpp_string(diagnostic_messages['appRenderModePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppViewPresetPrefix = {cpp_string(diagnostic_messages['appViewPresetPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCameraLensPrefix = {cpp_string(diagnostic_messages['appCameraLensPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCustomCameraOrbitPrefix = {cpp_string(diagnostic_messages['appCustomCameraOrbitPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppAnimationTimePrefix = {cpp_string(diagnostic_messages['appAnimationTimePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppAnimationSpeedPrefix = {cpp_string(diagnostic_messages['appAnimationSpeedPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppStatsHudProfilePrefix = {cpp_string(diagnostic_messages['appStatsHudProfilePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppScriptedInputsPrefix = {cpp_string(diagnostic_messages['appScriptedInputsPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppScriptedResizesPrefix = {cpp_string(diagnostic_messages['appScriptedResizesPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppLogFilePrefix = {cpp_string(diagnostic_messages['appLogFilePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppScreenshotPathPrefix = {cpp_string(diagnostic_messages['appScreenshotPathPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppFrameDumpDirPrefix = {cpp_string(diagnostic_messages['appFrameDumpDirPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppShaderDirPrefix = {cpp_string(diagnostic_messages['appShaderDirPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppUnsupportedScenePrefix = {cpp_string(diagnostic_messages['appUnsupportedScenePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppUnsupportedRenderModePrefix = {cpp_string(diagnostic_messages['appUnsupportedRenderModePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppUnsupportedViewPresetPrefix = {cpp_string(diagnostic_messages['appUnsupportedViewPresetPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppUnsupportedStatsHudProfilePrefix = {cpp_string(diagnostic_messages['appUnsupportedStatsHudProfilePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCameraDistanceOutOfRangePrefix = {cpp_string(diagnostic_messages['appCameraDistanceOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCameraFovOutOfRangePrefix = {cpp_string(diagnostic_messages['appCameraFovOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCameraYawOutOfRangePrefix = {cpp_string(diagnostic_messages['appCameraYawOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppCameraPitchOutOfRangePrefix = {cpp_string(diagnostic_messages['appCameraPitchOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppAnimationTimeOutOfRangePrefix = {cpp_string(diagnostic_messages['appAnimationTimeOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppAnimationSpeedOutOfRangePrefix = {cpp_string(diagnostic_messages['appAnimationSpeedOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppClearColorChannelOutOfRangePrefix = {cpp_string(diagnostic_messages['appClearColorChannelOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppMaterialTintChannelOutOfRangePrefix = {cpp_string(diagnostic_messages['appMaterialTintChannelOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppMaterialTextureMixOutOfRangePrefix = {cpp_string(diagnostic_messages['appMaterialTextureMixOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppMaterialEmissiveOutOfRangePrefix = {cpp_string(diagnostic_messages['appMaterialEmissiveOutOfRangePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppValidationWithoutVulkanContext = {cpp_string(diagnostic_messages['appValidationWithoutVulkanContext'])};",
        f"inline constexpr const char* kDiagnosticAppRenderedPrefix = {cpp_string(diagnostic_messages['appRenderedPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppRenderedFrameSeparator = {cpp_string(diagnostic_messages['appRenderedFrameSeparator'])};",
        f"inline constexpr const char* kDiagnosticAppHeadlessGpuRenderPrefix = {cpp_string(diagnostic_messages['appHeadlessGpuRenderPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppHeadlessGpuRenderSuffix = {cpp_string(diagnostic_messages['appHeadlessGpuRenderSuffix'])};",
        f"inline constexpr const char* kDiagnosticAppHeadlessGpuRenderCompleteSuffix = {cpp_string(diagnostic_messages['appHeadlessGpuRenderCompleteSuffix'])};",
        f"inline constexpr const char* kDiagnosticAppGpuWindowPrefix = {cpp_string(diagnostic_messages['appGpuWindowPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppGpuWindowSuffix = {cpp_string(diagnostic_messages['appGpuWindowSuffix'])};",
        f"inline constexpr const char* kDiagnosticAppGpuWindowClosedSuffix = {cpp_string(diagnostic_messages['appGpuWindowClosedSuffix'])};",
        f"inline constexpr const char* kDiagnosticAppVisibleTriangleWindowShowing = {cpp_string(diagnostic_messages['appVisibleTriangleWindowShowing'])};",
        f"inline constexpr const char* kDiagnosticAppVisibleTriangleWindowClosed = {cpp_string(diagnostic_messages['appVisibleTriangleWindowClosed'])};",
        f"inline constexpr const char* kDiagnosticAppWroteScreenshotPrefix = {cpp_string(diagnostic_messages['appWroteScreenshotPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppShutdownState = {cpp_string(diagnostic_messages['appShutdownState'])};",
        f"inline constexpr const char* kDiagnosticAppShutdownComplete = {cpp_string(diagnostic_messages['appShutdownComplete'])};",
        f"inline constexpr const char* kDiagnosticAppErrorInvalidNonNegativeIntegerPrefix = {cpp_string(diagnostic_messages['appErrorInvalidNonNegativeIntegerPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorInvalidPositiveIntegerPrefix = {cpp_string(diagnostic_messages['appErrorInvalidPositiveIntegerPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorInvalidFloatPrefix = {cpp_string(diagnostic_messages['appErrorInvalidFloatPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorInvalidVectorPrefix = {cpp_string(diagnostic_messages['appErrorInvalidVectorPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorInvalidVectorExpectedSuffix = {cpp_string(diagnostic_messages['appErrorInvalidVectorExpectedSuffix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorMissingValuePrefix = {cpp_string(diagnostic_messages['appErrorMissingValuePrefix'])};",
        f"inline constexpr const char* kDiagnosticAppErrorUnknownArgumentPrefix = {cpp_string(diagnostic_messages['appErrorUnknownArgumentPrefix'])};",
        f"inline constexpr const char* kDiagnosticAppRenderGraphSelfCheckExpectedQueueId = {cpp_string(diagnostic_messages['appRenderGraphSelfCheckExpectedQueueId'])};",
        f"inline constexpr const char* kDiagnosticAppSelfCheckPassed = {cpp_string(diagnostic_messages['appSelfCheckPassed'])};",
        f"inline constexpr const char* kDiagnosticAppSelfCheckFailed = {cpp_string(diagnostic_messages['appSelfCheckFailed'])};",
        f"inline constexpr const char* kDiagnosticResourceSummaryDefaultState = {cpp_string(diagnostic_messages['resourceSummaryDefaultState'])};",
        f"inline constexpr const char* kDiagnosticWindowLogPrefix = {cpp_string(diagnostic_messages['windowLogPrefix'])};",
        f"inline constexpr const char* kDiagnosticWindowPreviewTitle = {cpp_string(diagnostic_messages['windowPreviewTitle'])};",
        f"inline constexpr const char* kDiagnosticWindowPreviewNote = {cpp_string(diagnostic_messages['windowPreviewNote'])};",
        f"inline constexpr const char* kDiagnosticWindowErrorGetLastErrorSeparator = {cpp_string(diagnostic_messages['windowErrorGetLastErrorSeparator'])};",
        f"inline constexpr const char* kDiagnosticWindowCreateReceived = {cpp_string(diagnostic_messages['windowCreateReceived'])};",
        f"inline constexpr const char* kDiagnosticWindowCloseTimerArmedPrefix = {cpp_string(diagnostic_messages['windowCloseTimerArmedPrefix'])};",
        f"inline constexpr const char* kDiagnosticWindowCloseTimerArmedSuffix = {cpp_string(diagnostic_messages['windowCloseTimerArmedSuffix'])};",
        f"inline constexpr const char* kDiagnosticWindowTimerDisabled = {cpp_string(diagnostic_messages['windowTimerDisabled'])};",
        f"inline constexpr const char* kDiagnosticWindowShowWindowPrefix = {cpp_string(diagnostic_messages['windowShowWindowPrefix'])};",
        f"inline constexpr const char* kDiagnosticWindowTimerElapsed = {cpp_string(diagnostic_messages['windowTimerElapsed'])};",
        f"inline constexpr const char* kDiagnosticWindowCloseReceived = {cpp_string(diagnostic_messages['windowCloseReceived'])};",
        f"inline constexpr const char* kDiagnosticWindowDestroyPostingQuit = {cpp_string(diagnostic_messages['windowDestroyPostingQuit'])};",
        f"inline constexpr const char* kDiagnosticWindowPreparingVisiblePrefix = {cpp_string(diagnostic_messages['windowPreparingVisiblePrefix'])};",
        f"inline constexpr const char* kDiagnosticWindowClassAlreadyRegistered = {cpp_string(diagnostic_messages['windowClassAlreadyRegistered'])};",
        f"inline constexpr const char* kDiagnosticWindowClassRegistered = {cpp_string(diagnostic_messages['windowClassRegistered'])};",
        f"inline constexpr const char* kDiagnosticWindowCreateSucceeded = {cpp_string(diagnostic_messages['windowCreateSucceeded'])};",
        f"inline constexpr const char* kDiagnosticWindowEnteredMessageLoop = {cpp_string(diagnostic_messages['windowEnteredMessageLoop'])};",
        f"inline constexpr const char* kDiagnosticWindowMessageLoopExited = {cpp_string(diagnostic_messages['windowMessageLoopExited'])};",
        f"inline constexpr const char* kDiagnosticLogErrorInvalidSeverityPrefix = {cpp_string(diagnostic_messages['logErrorInvalidSeverityPrefix'])};",
        f"inline constexpr const char* kDiagnosticVulkanProbeLoaderNotFound = {cpp_string(diagnostic_messages['vulkanProbeLoaderNotFound'])};",
        f"inline constexpr const char* kDiagnosticVulkanProbeLoaderApiPrefix = {cpp_string(diagnostic_messages['vulkanProbeLoaderApiPrefix'])};",
        f"inline constexpr const char* kDiagnosticVulkanProbeLoaderNoApiVersion = {cpp_string(diagnostic_messages['vulkanProbeLoaderNoApiVersion'])};",
        f"inline constexpr const char* kDiagnosticVulkanProbeEnumerateInstanceVersionUnavailable = {cpp_string(diagnostic_messages['vulkanProbeEnumerateInstanceVersionUnavailable'])};",
        f"inline constexpr const char* kDiagnosticVulkanProbeWindowsOnly = {cpp_string(diagnostic_messages['vulkanProbeWindowsOnly'])};",
        "",
        f"inline constexpr const char* kFileFormatScreenshotImageExtension = {cpp_string(file_format_contracts['screenshotImageExtension'])};",
        f"inline constexpr const char* kFileFormatScreenshotMetadataExtension = {cpp_string(file_format_contracts['screenshotMetadataExtension'])};",
        f"inline constexpr const char* kFileFormatSceneVertexShaderFile = {cpp_string(file_format_contracts['sceneVertexShaderFile'])};",
        f"inline constexpr const char* kFileFormatSceneFragmentShaderFile = {cpp_string(file_format_contracts['sceneFragmentShaderFile'])};",
        f"inline constexpr const char* kFileFormatPpmMagicHeader = {cpp_string(file_format_contracts['ppmMagicHeader'])};",
        f"inline constexpr const char* kFileFormatPpmDimensionSeparator = {cpp_string(file_format_contracts['ppmDimensionSeparator'])};",
        f"inline constexpr const char* kFileFormatPpmMaxValueSuffix = {cpp_string(file_format_contracts['ppmMaxValueSuffix'])};",
        "",
        f"inline constexpr const char* kDefaultScene = {cpp_string(app['scene'])};",
        f"inline constexpr const char* kDefaultViewPreset = {cpp_string(app['viewPreset'])};",
        f"inline constexpr int32 kDefaultAppFrames = {app['frames']};",
        f"inline constexpr int32 kDefaultAppWidth = {app['width']};",
        f"inline constexpr int32 kDefaultAppHeight = {app['height']};",
        f"inline constexpr int32 kDefaultHoldSeconds = {app['holdSeconds']};",
        f"inline constexpr int32 kDefaultGpuFrames = {gpu['frames']};",
        f"inline constexpr int32 kDefaultGpuWidth = {gpu['width']};",
        f"inline constexpr int32 kDefaultGpuHeight = {gpu['height']};",
        f"inline constexpr float32 kDefaultLightDirectionX = {cpp_float(light['direction'][0])};",
        f"inline constexpr float32 kDefaultLightDirectionY = {cpp_float(light['direction'][1])};",
        f"inline constexpr float32 kDefaultLightDirectionZ = {cpp_float(light['direction'][2])};",
        f"inline constexpr float32 kDefaultLightAmbient = {cpp_float(light['ambient'])};",
        f"inline constexpr float32 kDefaultLightDiffuse = {cpp_float(light['diffuse'])};",
        f"inline constexpr float32 kDefaultClearColorR = {cpp_float(clear[0])};",
        f"inline constexpr float32 kDefaultClearColorG = {cpp_float(clear[1])};",
        f"inline constexpr float32 kDefaultClearColorB = {cpp_float(clear[2])};",
        f"inline constexpr float32 kDefaultMaterialTintR = {cpp_float(material['tint'][0])};",
        f"inline constexpr float32 kDefaultMaterialTintG = {cpp_float(material['tint'][1])};",
        f"inline constexpr float32 kDefaultMaterialTintB = {cpp_float(material['tint'][2])};",
        f"inline constexpr float32 kDefaultMaterialTextureMix = {cpp_float(material['textureMix'])};",
        f"inline constexpr float32 kDefaultMaterialEmissive = {cpp_float(material['emissive'])};",
        f"inline constexpr float32 kDefaultCameraDistance = {cpp_float(camera['defaultDistance'])};",
        f"inline constexpr float32 kDefaultCameraFovDegrees = {cpp_float(camera['defaultFovDegrees'])};",
        f"inline constexpr float32 kDefaultCameraYawRadians = {cpp_float(camera['defaultYawRadians'])};",
        f"inline constexpr float32 kDefaultCameraPitchRadians = {cpp_float(camera['defaultPitchRadians'])};",
        f"inline constexpr float32 kCameraDistanceMin = {cpp_float(camera['distanceMin'])};",
        f"inline constexpr float32 kCameraDistanceMax = {cpp_float(camera['distanceMax'])};",
        f"inline constexpr float32 kCameraDistanceStep = {cpp_float(camera['distanceStep'])};",
        f"inline constexpr float32 kCameraFovMinDegrees = {cpp_float(camera['fovMinDegrees'])};",
        f"inline constexpr float32 kCameraFovMaxDegrees = {cpp_float(camera['fovMaxDegrees'])};",
        f"inline constexpr float32 kCameraFovStepDegrees = {cpp_float(camera['fovStepDegrees'])};",
        f"inline constexpr float32 kCameraOrbitStepRadians = {cpp_float(camera['orbitStepRadians'])};",
        f"inline constexpr float32 kCameraYawMinRadians = {cpp_float(camera['yawMinRadians'])};",
        f"inline constexpr float32 kCameraYawMaxRadians = {cpp_float(camera['yawMaxRadians'])};",
        f"inline constexpr float32 kCameraPitchMinRadians = {cpp_float(camera['pitchMinRadians'])};",
        f"inline constexpr float32 kCameraPitchMaxRadians = {cpp_float(camera['pitchMaxRadians'])};",
        f"inline constexpr float32 kDefaultAnimationTimeSeconds = {cpp_float(animation['defaultTimeSeconds'])};",
        f"inline constexpr float32 kDefaultAnimationSpeed = {cpp_float(animation['defaultSpeed'])};",
        f"inline constexpr float32 kAnimationSpeedMin = {cpp_float(animation['speedMin'])};",
        f"inline constexpr float32 kAnimationSpeedMax = {cpp_float(animation['speedMax'])};",
        f"inline constexpr float32 kVisibleFrameClampSeconds = {cpp_float(animation['visibleFrameClampSeconds'])};",
        f"inline constexpr float32 kPausedStepSeconds = {cpp_float(animation['pausedStepSeconds'])};",
        f"inline constexpr float32 kRotationRadiansPerSecond = {cpp_float(animation['rotationRadiansPerSecond'])};",
        f"inline constexpr float32 kHeadlessBaseAngleRadians = {cpp_float(animation['headlessBaseAngleRadians'])};",
        f"inline constexpr float32 kHeadlessFrameStepSeconds = {cpp_float(animation['headlessFrameStepSeconds'])};",
        f"inline constexpr float32 kHeadlessFrameAngleStepRadians = {cpp_float(animation['headlessFrameAngleStepRadians'])};",
        f"inline constexpr float32 kClearColorMin = {cpp_float(limits['clearColorMin'])};",
        f"inline constexpr float32 kClearColorMax = {cpp_float(limits['clearColorMax'])};",
        f"inline constexpr float32 kMaterialTintMin = {cpp_float(limits['materialTintMin'])};",
        f"inline constexpr float32 kMaterialTintMax = {cpp_float(limits['materialTintMax'])};",
        f"inline constexpr float32 kMaterialTextureMixMin = {cpp_float(limits['materialTextureMixMin'])};",
        f"inline constexpr float32 kMaterialTextureMixMax = {cpp_float(limits['materialTextureMixMax'])};",
        f"inline constexpr float32 kMaterialEmissiveMin = {cpp_float(limits['materialEmissiveMin'])};",
        f"inline constexpr float32 kMaterialEmissiveMax = {cpp_float(limits['materialEmissiveMax'])};",
        f"inline constexpr float32 kLightMin = {cpp_float(limits['lightMin'])};",
        f"inline constexpr float32 kLightMax = {cpp_float(limits['lightMax'])};",
        f"inline constexpr float32 kLightStep = {cpp_float(limits['lightStep'])};",
        "",
        "} // namespace vksample::runtime_config",
        "",
    ])
    return "\n".join(lines)


def hlsl_float(value: Any) -> str:
    text = f"{float(value):.9g}"
    if "e" not in text and "E" not in text and "." not in text:
        text += ".0"
    return text


def emit_hlsl(data: dict[str, Any]) -> str:
    presets = data["materialPresets"]
    atlas = data["textureAtlas"]
    render_mode_indices = {name: index for index, name in enumerate(data["renderModes"])}
    max_index = len(presets) - 1
    lines = [
        "#ifndef VKSAMPLE_RUNTIME_MATERIAL_CONFIG_HLSL",
        "#define VKSAMPLE_RUNTIME_MATERIAL_CONFIG_HLSL",
        "",
        f"static const uint kMaterialPresetCount = {len(presets)};",
        f"static const uint kTextureAtlasColumns = {atlas['columns']};",
        f"static const uint kTextureAtlasRows = {atlas['rows']};",
        "static const uint kTextureSetCount = kTextureAtlasColumns * kTextureAtlasRows;",
        f"static const float kRenderModeAlbedoThreshold = {hlsl_float(render_mode_indices['albedo'] - 0.5)};",
        f"static const float kRenderModeNormalThreshold = {hlsl_float(render_mode_indices['normal'] - 0.5)};",
        f"static const float kRenderModeUvThreshold = {hlsl_float(render_mode_indices['uv'] - 0.5)};",
        "",
        "float3 runtimeMaterialPresetTint(float materialId) {",
        f"    uint selected = (uint)clamp(floor(materialId + 0.5), 0.0, {hlsl_float(max_index)});",
    ]
    for index, preset in enumerate(presets):
        prefix = "    if" if index == 0 else "    else if"
        lines.append(f"{prefix} (selected == {index}) {{")
        lines.append(
            "        return float3(" +
            f"{hlsl_float(preset['tint'][0])}, {hlsl_float(preset['tint'][1])}, {hlsl_float(preset['tint'][2])}" +
            ");"
        )
        lines.append("    }")
    lines.extend([
        "    return float3(1.0, 1.0, 1.0);",
        "}",
        "",
        "float runtimeMaterialPresetEmissive(float materialId) {",
        f"    uint selected = (uint)clamp(floor(materialId + 0.5), 0.0, {hlsl_float(max_index)});",
    ])
    for index, preset in enumerate(presets):
        prefix = "    if" if index == 0 else "    else if"
        lines.append(f"{prefix} (selected == {index}) {{")
        lines.append(f"        return {hlsl_float(preset['emissive'])};")
        lines.append("    }")
    lines.extend([
        "    return 0.0;",
        "}",
        "",
        "float2 runtimeAtlasUvForMaterial(float materialId, float2 uv) {",
        f"    uint selected = (uint)clamp(floor(materialId + 0.5), 0.0, {hlsl_float(max_index)});",
        "    uint tileX = selected % kTextureAtlasColumns;",
        "    uint tileY = selected / kTextureAtlasColumns;",
        "    float2 scale = float2(1.0 / (float)kTextureAtlasColumns, 1.0 / (float)kTextureAtlasRows);",
        "    return (frac(uv) + float2((float)tileX, (float)tileY)) * scale;",
        "}",
        "",
        "#endif",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DATA_PATH)
    parser.add_argument("--output", type=Path, default=HEADER_PATH)
    parser.add_argument("--hlsl-output", type=Path, default=HLSL_PATH)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    errors = validate(data)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    content = emit_header(data)
    hlsl_content = emit_hlsl(data)
    if args.check:
        actual = args.output.read_text(encoding="utf-8") if args.output.exists() else ""
        actual_hlsl = args.hlsl_output.read_text(encoding="utf-8") if args.hlsl_output.exists() else ""
        stale = []
        if actual != content:
            stale.append(str(args.output))
        if actual_hlsl != hlsl_content:
            stale.append(str(args.hlsl_output))
        status = "pass" if not stale else "fail"
        result: dict[str, Any] = {"status": status, "checked": True, "output": str(args.output), "hlslOutput": str(args.hlsl_output)}
        if status == "fail":
            result["errors"] = [f"generated file is stale: {path}" for path in stale]
        print(json.dumps(result, indent=2))
        return 0 if status == "pass" else 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content, encoding="utf-8")
    args.hlsl_output.parent.mkdir(parents=True, exist_ok=True)
    args.hlsl_output.write_text(hlsl_content, encoding="utf-8")
    print(json.dumps({"status": "pass", "generated": str(args.output), "hlslGenerated": str(args.hlsl_output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
