#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_TUNING = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
ASYNC_MEASURED_DEFAULTS = json.loads((ROOT / "docs/render-graph/bootstrap-async-measured-defaults.json").read_text(encoding="utf-8"))
EXPECTED_ASYNC_SCHEDULER_CONTRACT = {
    **ASYNC_MEASURED_DEFAULTS["candidateDefaults"][0],
    "requiresDeviceTruthTable": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["deviceTruthTable"],
    "requiresGpuTiming": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["gpuTiming"],
    "requiresCpuTiming": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["cpuTiming"],
    "regressionWindow": ASYNC_MEASURED_DEFAULTS["evidenceRequired"]["regressionWindow"],
}

BAD_LOG_MARKERS = [
    "validation error",
    "device lost",
    "live resources: 1",
    "live resources: 2",
    "leak",
]

REQUIRED_LOG_MARKERS = [
    "Starting Vulkan Sample",
    "Process ID:",
    "Live resources: 0",
    "Shutdown complete",
]


def read_ppm(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    if not data.startswith(b"P6\n"):
        raise ValueError("screenshot is not a binary PPM")
    parts: list[bytes] = []
    idx = 3
    while len(parts) < 3:
        while idx < len(data) and data[idx:idx + 1].isspace():
            idx += 1
        if idx < len(data) and data[idx:idx + 1] == b"#":
            while idx < len(data) and data[idx:idx + 1] != b"\n":
                idx += 1
            continue
        start = idx
        while idx < len(data) and not data[idx:idx + 1].isspace():
            idx += 1
        parts.append(data[start:idx])
    width, height, max_value = map(int, parts)
    if max_value != 255:
        raise ValueError("unsupported PPM max value")
    if idx < len(data) and data[idx:idx + 1].isspace():
        idx += 1
    pixels = data[idx:]
    if len(pixels) != width * height * 3:
        raise ValueError("PPM payload size does not match dimensions")
    return width, height, pixels


def image_stats(path: Path) -> dict[str, float | int]:
    width, height, pixels = read_ppm(path)
    total = width * height
    colorful = 0
    non_background = 0
    for i in range(0, len(pixels), 3):
        r, g, b = pixels[i], pixels[i + 1], pixels[i + 2]
        if max(r, g, b) - min(r, g, b) > 20:
            colorful += 1
        if max(abs(r - 24), abs(g - 24), abs(b - 24)) > 20:
            non_background += 1
    return {
        "width": width,
        "height": height,
        "nonBackgroundRatio": non_background / total,
        "colorfulRatio": colorful / total,
    }


def stats_hud_pixel_stats(path: Path) -> dict[str, float | int]:
    width, height, pixels = read_ppm(path)
    hud = RUNTIME_TUNING["statsHud"]["overlay"]
    bg = tuple(hud["backgroundColor"])
    fg = tuple(hud["textColor"])
    x0 = int(hud["x"])
    y0 = int(hud["y"])
    rect_width = min(int(hud["width"]), width - x0)
    rect_height = min(int(hud["height"]), height - y0)
    total = max(rect_width * rect_height, 1)
    background = 0
    foreground = 0
    for y in range(y0, y0 + rect_height):
        for x in range(x0, x0 + rect_width):
            offset = (y * width + x) * 3
            color = (pixels[offset], pixels[offset + 1], pixels[offset + 2])
            if max(abs(color[index] - bg[index]) for index in range(3)) <= 3:
                background += 1
            if max(abs(color[index] - fg[index]) for index in range(3)) <= 3:
                foreground += 1
    return {
        "x": x0,
        "y": y0,
        "width": rect_width,
        "height": rect_height,
        "backgroundRatio": background / total,
        "foregroundRatio": foreground / total,
    }


def image_difference(a_path: Path, b_path: Path) -> dict[str, float | int]:
    a_width, a_height, a_pixels = read_ppm(a_path)
    b_width, b_height, b_pixels = read_ppm(b_path)
    if (a_width, a_height) != (b_width, b_height):
        raise ValueError("frame dimensions do not match")
    changed = 0
    total_delta = 0
    for a, b in zip(a_pixels, b_pixels):
        delta = abs(a - b)
        total_delta += delta
        if delta > 12:
            changed += 1
    return {
        "width": a_width,
        "height": a_height,
        "changedByteRatio": changed / len(a_pixels),
        "meanByteDelta": total_delta / len(a_pixels),
    }


def write_ppm(path: Path, width: int, height: int, pixels: bytes) -> None:
    path.write_bytes(f"P6\n{width} {height}\n255\n".encode("ascii") + pixels)


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    if len(pixels) != width * height * 3:
        raise ValueError("PNG payload size does not match dimensions")
    rows = bytearray()
    stride = width * 3
    for y in range(height):
        rows.append(0)
        start = y * stride
        rows.extend(pixels[start:start + stride])
    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(bytes(rows), level=9))
        + png_chunk(b"IEND", b"")
    )
    path.write_bytes(png)


def write_png_from_ppm(ppm_path: Path, png_path: Path) -> None:
    width, height, pixels = read_ppm(ppm_path)
    write_png(png_path, width, height, pixels)


def write_diff_image(screenshot_path: Path, baseline_path: Path, diff_path: Path) -> None:
    width, height, screenshot_pixels = read_ppm(screenshot_path)
    baseline_width, baseline_height, baseline_pixels = read_ppm(baseline_path)
    if (width, height) != (baseline_width, baseline_height):
        raise ValueError("frame dimensions do not match")
    diff_pixels = bytearray(len(screenshot_pixels))
    for i in range(0, len(screenshot_pixels), 3):
        r_delta = abs(screenshot_pixels[i] - baseline_pixels[i])
        g_delta = abs(screenshot_pixels[i + 1] - baseline_pixels[i + 1])
        b_delta = abs(screenshot_pixels[i + 2] - baseline_pixels[i + 2])
        diff_pixels[i] = min(255, r_delta * 4)
        diff_pixels[i + 1] = min(255, g_delta * 4)
        diff_pixels[i + 2] = min(255, b_delta * 4)
    write_ppm(diff_path, width, height, bytes(diff_pixels))


def compare_baseline(
    screenshot_path: Path,
    baseline_path: Path,
    diff_path: Path,
    max_changed_byte_ratio: float,
    max_mean_byte_delta: float,
) -> tuple[dict[str, float | int | str], list[str]]:
    errors: list[str] = []
    try:
        stats = image_difference(screenshot_path, baseline_path)
    except Exception as exc:
        return {
            "status": "fail",
            "screenshot": str(screenshot_path),
            "baseline": str(baseline_path),
            "diff": str(diff_path),
            "maxChangedByteRatio": max_changed_byte_ratio,
            "maxMeanByteDelta": max_mean_byte_delta,
        }, [f"baseline comparison failed: {exc}"]

    try:
        write_diff_image(screenshot_path, baseline_path, diff_path)
    except Exception as exc:
        return {
            "status": "fail",
            "screenshot": str(screenshot_path),
            "baseline": str(baseline_path),
            "diff": str(diff_path),
            "width": stats["width"],
            "height": stats["height"],
            "changedByteRatio": stats["changedByteRatio"],
            "meanByteDelta": stats["meanByteDelta"],
            "maxChangedByteRatio": max_changed_byte_ratio,
            "maxMeanByteDelta": max_mean_byte_delta,
        }, [f"baseline diff image failed: {exc}"]

    if stats["changedByteRatio"] > max_changed_byte_ratio:
        errors.append(f"baseline changed byte ratio {stats['changedByteRatio']:.6f} exceeds {max_changed_byte_ratio:.6f}")
    if stats["meanByteDelta"] > max_mean_byte_delta:
        errors.append(f"baseline mean byte delta {stats['meanByteDelta']:.6f} exceeds {max_mean_byte_delta:.6f}")
    return {
        "status": "pass" if not errors else "fail",
        "screenshot": str(screenshot_path),
        "baseline": str(baseline_path),
        "diff": str(diff_path),
        "width": stats["width"],
        "height": stats["height"],
        "changedByteRatio": stats["changedByteRatio"],
        "meanByteDelta": stats["meanByteDelta"],
        "maxChangedByteRatio": max_changed_byte_ratio,
        "maxMeanByteDelta": max_mean_byte_delta,
    }, errors


def validate_metadata_contract(metadata: object, expected: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if not isinstance(metadata, dict):
        return ["metadata must be a JSON object"]

    required_fields = [
        "captureKind", "image", "scene", "evidenceSchemaVersion", "width", "height", "renderMode", "viewPreset",
        "animationTime", "clearColor", "camera", "light", "material", "contracts",
    ]
    for field in required_fields:
        if field not in metadata:
            errors.append(f"metadata missing required field: {field}")

    for field in ("captureKind", "image", "scene", "renderMode", "viewPreset"):
        if field in metadata and not isinstance(metadata[field], str):
            errors.append(f"metadata.{field} must be a string")
    for field in ("width", "height"):
        if field in metadata and (not isinstance(metadata[field], int) or isinstance(metadata[field], bool) or metadata[field] <= 0):
            errors.append(f"metadata.{field} must be a positive integer")
    if "animationTime" in metadata and not isinstance(metadata["animationTime"], (int, float)):
        errors.append("metadata.animationTime must be a number")
    if "animationSpeed" in metadata and not isinstance(metadata["animationSpeed"], (int, float)):
        errors.append("metadata.animationSpeed must be a number")
    clear_color = metadata.get("clearColor")
    if "clearColor" in metadata and (
        not isinstance(clear_color, list)
        or len(clear_color) != 3
        or not all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in clear_color)
    ):
        errors.append("metadata.clearColor must be a three-number list")
    if "evidenceSchemaVersion" in metadata and metadata["evidenceSchemaVersion"] != 2:
        errors.append("metadata.evidenceSchemaVersion must be 2")

    camera = metadata.get("camera")
    if "camera" in metadata and not isinstance(camera, dict):
        errors.append("metadata.camera must be an object")
    elif isinstance(camera, dict):
        for field in ("distance", "fovDegrees", "yaw", "pitch"):
            if field not in camera:
                errors.append(f"metadata.camera missing field: {field}")
            elif not isinstance(camera[field], (int, float)):
                errors.append(f"metadata.camera.{field} must be a number")
        if "paused" not in camera:
            errors.append("metadata.camera missing field: paused")
        elif not isinstance(camera["paused"], bool):
            errors.append("metadata.camera.paused must be a boolean")

    light = metadata.get("light")
    if "light" in metadata and not isinstance(light, dict):
        errors.append("metadata.light must be an object")
    elif isinstance(light, dict):
        direction = light.get("direction")
        if not isinstance(direction, list) or len(direction) != 3 or not all(isinstance(value, (int, float)) for value in direction):
            errors.append("metadata.light.direction must be a three-number list")
        for field in ("ambient", "diffuse"):
            if field not in light:
                errors.append(f"metadata.light missing field: {field}")
            elif not isinstance(light[field], (int, float)):
                errors.append(f"metadata.light.{field} must be a number")

    material = metadata.get("material")
    if "material" in metadata and not isinstance(material, dict):
        errors.append("metadata.material must be an object")
    elif isinstance(material, dict):
        tint = material.get("tint")
        if not isinstance(tint, list) or len(tint) != 3 or not all(isinstance(value, (int, float)) for value in tint):
            errors.append("metadata.material.tint must be a three-number list")
        for field in ("textureMix", "emissive"):
            if field not in material:
                errors.append(f"metadata.material missing field: {field}")
            elif not isinstance(material[field], (int, float)):
                errors.append(f"metadata.material.{field} must be a number")
        for field in ("presetCount", "textureSetCount"):
            if field not in material:
                errors.append(f"metadata.material missing field: {field}")
            elif not isinstance(material[field], int) or isinstance(material[field], bool) or material[field] <= 0:
                errors.append(f"metadata.material.{field} must be a positive integer")
        texture_atlas_grid = material.get("textureAtlasGrid")
        if (
            not isinstance(texture_atlas_grid, list)
            or len(texture_atlas_grid) != 2
            or not all(isinstance(value, int) and not isinstance(value, bool) and value > 0 for value in texture_atlas_grid)
        ):
            errors.append("metadata.material.textureAtlasGrid must be a two-positive-integer list")
        if "textureAtlasTileSize" not in material:
            errors.append("metadata.material missing field: textureAtlasTileSize")
        elif (
            not isinstance(material["textureAtlasTileSize"], int)
            or isinstance(material["textureAtlasTileSize"], bool)
            or material["textureAtlasTileSize"] <= 0
        ):
            errors.append("metadata.material.textureAtlasTileSize must be a positive integer")

    contracts = metadata.get("contracts")
    if "contracts" in metadata and not isinstance(contracts, dict):
        errors.append("metadata.contracts must be an object")
    elif isinstance(contracts, dict):
        expected_contract_numbers = {
            "shaderInterfaceVersion": 2,
            "descriptorSet": 0,
            "descriptorBindings": 4,
            "vertexBindings": 2,
            "vertexAttributes": 9,
        }
        for field, expected_value in expected_contract_numbers.items():
            if contracts.get(field) != expected_value:
                errors.append(f"metadata.contracts.{field} must be {expected_value}")
        if contracts.get("frameGraphPass") != "scene-color-depth":
            errors.append("metadata.contracts.frameGraphPass must be scene-color-depth")
        if contracts.get("renderGraphPass") != "scene-color-pass":
            errors.append("metadata.contracts.renderGraphPass must be scene-color-pass")
        if contracts.get("renderGraphMapped") is not True:
            errors.append("metadata.contracts.renderGraphMapped must be true")
        if contracts.get("pipelineVariant") not in {"scene-color-depth", "scene-inspection-color-depth"}:
            errors.append("metadata.contracts.pipelineVariant must be a known scene pipeline variant")
        async_scheduler = contracts.get("asyncScheduler")
        if not isinstance(async_scheduler, dict):
            errors.append("metadata.contracts.asyncScheduler must be an object")
        else:
            for field, expected_value in EXPECTED_ASYNC_SCHEDULER_CONTRACT.items():
                if async_scheduler.get(field) != expected_value:
                    errors.append(f"metadata.contracts.asyncScheduler.{field} must be {expected_value}")

    for field, expected_value in expected.items():
        if expected_value is not None and metadata.get(field) != expected_value:
            errors.append(f"metadata.{field} does not match expected {expected_value}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--scene", default="triangle")
    parser.add_argument("--frames", type=int, default=3)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--headless-gpu", action="store_true")
    parser.add_argument("--hold-seconds", type=int, default=1)
    parser.add_argument("--light-dir")
    parser.add_argument("--light-ambient")
    parser.add_argument("--light-diffuse")
    parser.add_argument("--clear-color")
    parser.add_argument("--material-tint")
    parser.add_argument("--material-texture-mix")
    parser.add_argument("--material-emissive")
    parser.add_argument("--render-mode")
    parser.add_argument("--view")
    parser.add_argument("--expect-screenshot-render-mode")
    parser.add_argument("--expect-screenshot-view")
    parser.add_argument("--camera-distance")
    parser.add_argument("--camera-fov")
    parser.add_argument("--camera-yaw")
    parser.add_argument("--camera-pitch")
    parser.add_argument("--animation-time")
    parser.add_argument("--animation-speed")
    parser.add_argument("--stats-hud", action="store_true")
    parser.add_argument("--stats-hud-profile")
    parser.add_argument("--cwd")
    parser.add_argument("--app-arg", action="append", default=[])
    parser.add_argument("--skip-log-marker-checks", action="store_true")
    parser.add_argument("--require-screenshot", action="store_true")
    parser.add_argument("--require-frame-diff", action="store_true")
    parser.add_argument("--baseline")
    parser.add_argument("--baseline-max-changed-byte-ratio", type=float, default=0.0)
    parser.add_argument("--baseline-max-mean-byte-delta", type=float, default=0.0)
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "app.log"
    screenshot_path = out_dir / f"{args.scene}.ppm"
    frame_dir = out_dir / "frames"
    stdout_path = out_dir / "stdout.txt"
    stderr_path = out_dir / "stderr.txt"
    results_path = out_dir / "results.json"

    cmd = [
        args.exe,
        "--scene", args.scene,
        "--frames", str(args.frames),
        "--width", str(args.width),
        "--height", str(args.height),
        "--validate",
        "--log-file", str(log_path),
        "--screenshot", str(screenshot_path),
    ]
    if args.require_frame_diff:
        cmd.extend(["--frame-dump-dir", str(frame_dir)])
    for value, flag in [
        (args.light_dir, "--light-dir"),
        (args.light_ambient, "--light-ambient"),
        (args.light_diffuse, "--light-diffuse"),
        (args.clear_color, "--clear-color"),
        (args.material_tint, "--material-tint"),
        (args.material_texture_mix, "--material-texture-mix"),
        (args.material_emissive, "--material-emissive"),
        (args.render_mode, "--render-mode"),
        (args.view, "--view"),
        (args.camera_distance, "--camera-distance"),
        (args.camera_fov, "--camera-fov"),
        (args.camera_yaw, "--camera-yaw"),
        (args.camera_pitch, "--camera-pitch"),
        (args.animation_time, "--animation-time"),
        (args.animation_speed, "--animation-speed"),
    ]:
        if value:
            cmd.extend([flag, value])
    if args.stats_hud:
        cmd.append("--stats-hud")
    if args.stats_hud_profile:
        cmd.extend(["--stats-hud-profile", args.stats_hud_profile])
    if args.gpu:
        cmd.extend(["--gpu", "--hold-seconds", str(args.hold_seconds)])
    elif args.headless_gpu:
        cmd.extend(["--headless-gpu", "--hold-seconds", str(args.hold_seconds)])
    cmd.extend(args.app_arg)

    proc = subprocess.run(cmd, cwd=args.cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    stdout_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")

    errors: list[str] = []
    if proc.returncode != 0:
        errors.append(f"process exited with {proc.returncode}")
    if not log_path.exists():
        errors.append("log file was not written")
        log_text = ""
        log_events = []
    else:
        raw_log_text = log_path.read_text(encoding="utf-8", errors="replace")
        log_events = []
        for line_number, line in enumerate(raw_log_text.splitlines(), start=1):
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
            for field in ("time", "thread", "severity", "category", "message", "context"):
                if field not in event:
                    errors.append(f"log line {line_number} missing field: {field}")
            if not isinstance(event.get("message"), str):
                errors.append(f"log line {line_number} message is not a string")
            log_events.append(event)
        log_text = "\n".join(str(event.get("message", "")) for event in log_events)

    lower_log = log_text.lower()
    if not args.skip_log_marker_checks:
        required_log_markers = list(REQUIRED_LOG_MARKERS)
        required_log_markers.append(f"Scene: {args.scene}")
        if args.render_mode:
            required_log_markers.append(f"Render mode: {args.render_mode}")
        required_log_markers.append(f"Rendered {args.scene} frame")
        if args.gpu or args.headless_gpu:
            required_log_markers.extend([
                f"GPU: scene geometry: {args.scene}",
                "GPU: VMA allocator created",
                "GPU: vertex buffer created",
                "GPU: index buffer created",
                "GPU: depth image created",
                "GPU: graphics pipeline created",
                "GPU: presented frame",
            ])
            if args.gpu:
                required_log_markers.append("GPU frame resource ring:")
            else:
                required_log_markers.extend([
                    "GPU: instance transform buffer created",
                    "GPU: camera uniform buffer created",
                    "GPU: lighting uniform buffer created",
                    "GPU: texture descriptor set created",
                ])
            if args.gpu:
                required_log_markers.extend([
                    "GPU: creating swapchain resources",
                    "GPU: swapchain created",
                    "GPU: wrote readback screenshot",
                ])
            if args.headless_gpu:
                required_log_markers.extend([
                    "Headless GPU: true",
                    "GPU: offscreen image created",
                    f"GPU: offscreen render submitted frame {args.frames}",
                    f"GPU: presented frame {args.frames}",
                    "GPU: wrote offscreen readback screenshot",
                    "GPU: headless offscreen shutdown complete",
                ])
                if args.require_frame_diff:
                    required_log_markers.append(f"GPU: wrote offscreen frame dump {args.frames}")
            if args.scene in ("quad", "textured-quad", "textured-cube", "textured-cubes"):
                required_log_markers.append("GPU: scene uses rotating instance transforms")
            if args.scene == "textured-cubes":
                required_log_markers.append("GPU: scene instance count 5")
            if "GPU: debug utils extension enabled" not in log_text and "GPU: VK_EXT_debug_utils is not available" not in log_text:
                errors.append("missing GPU debug-utils availability marker")
            if (
                "GPU: validation layer enabled" not in log_text
                and "GPU: validation requested but VK_LAYER_KHRONOS_validation is not available" not in log_text
            ):
                errors.append("missing GPU validation availability marker")
        for marker in required_log_markers:
            if marker not in log_text:
                errors.append(f"missing log marker: {marker}")
    for marker in BAD_LOG_MARKERS:
        if marker in lower_log:
            errors.append(f"bad log marker present: {marker}")

    stats = None
    diff_stats = None
    metadata = None
    baseline_stats = None
    screenshot_png_path = None
    hud_stats = None
    if args.require_screenshot:
        if not screenshot_path.exists():
            errors.append("screenshot was not written")
        else:
            try:
                stats = image_stats(screenshot_path)
                if args.stats_hud:
                    hud_stats = stats_hud_pixel_stats(screenshot_path)
                screenshot_png_path = screenshot_path.with_suffix(".png")
                write_png_from_ppm(screenshot_path, screenshot_png_path)
                if stats["width"] != args.width or stats["height"] != args.height:
                    errors.append(f"screenshot dimensions {stats['width']}x{stats['height']} do not match expected {args.width}x{args.height}")
                if stats["nonBackgroundRatio"] < 0.05:
                    errors.append("screenshot appears blank")
                if stats["colorfulRatio"] < 0.03:
                    errors.append("screenshot does not contain enough colored triangle pixels")
                if args.stats_hud and hud_stats:
                    if hud_stats["backgroundRatio"] <= 0.25:
                        errors.append("stats HUD framebuffer overlay background pixels were not detected")
                    if hud_stats["foregroundRatio"] <= 0.005:
                        errors.append("stats HUD framebuffer overlay text pixels were not detected")
            except Exception as exc:
                errors.append(f"screenshot parse failed: {exc}")

            metadata_path = screenshot_path.with_suffix(".json")
            if not metadata_path.exists():
                errors.append("screenshot metadata sidecar was not written")
            else:
                try:
                    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                    expected_render_mode = args.expect_screenshot_render_mode or args.render_mode
                    expected_view = args.expect_screenshot_view or args.view
                    errors.extend(validate_metadata_contract(metadata, {
                        "scene": args.scene,
                        "width": args.width,
                        "height": args.height,
                        "renderMode": expected_render_mode,
                        "viewPreset": expected_view,
                    }))
                except Exception as exc:
                    errors.append(f"screenshot metadata parse failed: {exc}")

            if args.baseline:
                baseline_path = Path(args.baseline)
                if not baseline_path.exists():
                    errors.append(f"baseline image does not exist: {baseline_path}")
                else:
                    baseline_diff_path = out_dir / f"{args.scene}_baseline_diff.ppm"
                    baseline_stats, baseline_errors = compare_baseline(
                        screenshot_path,
                        baseline_path,
                        baseline_diff_path,
                        args.baseline_max_changed_byte_ratio,
                        args.baseline_max_mean_byte_delta,
                    )
                    if baseline_stats and "diff" in baseline_stats and Path(str(baseline_stats["diff"])).exists():
                        diff_png_path = Path(str(baseline_stats["diff"])).with_suffix(".png")
                        write_png_from_ppm(Path(str(baseline_stats["diff"])), diff_png_path)
                        baseline_stats["diffPng"] = str(diff_png_path)
                    errors.extend(baseline_errors)

    if args.require_frame_diff:
        first_frame = frame_dir / "frame_001.ppm"
        last_frame = frame_dir / f"frame_{args.frames:03d}.ppm"
        if not first_frame.exists():
            errors.append("first frame dump was not written")
        if not last_frame.exists():
            errors.append("final frame dump was not written")
        if first_frame.exists() and last_frame.exists():
            try:
                diff_stats = image_difference(first_frame, last_frame)
                if diff_stats["width"] != args.width or diff_stats["height"] != args.height:
                    errors.append("frame dump dimensions do not match expected dimensions")
                if diff_stats["changedByteRatio"] < 0.01 or diff_stats["meanByteDelta"] < 1.0:
                    errors.append("frame dumps are too similar; animation/readback may be stale")
            except Exception as exc:
                errors.append(f"frame diff failed: {exc}")

    results = {
        "command": cmd,
        "returncode": proc.returncode,
        "log": str(log_path),
        "screenshot": str(screenshot_path),
        "screenshotPng": str(screenshot_png_path) if screenshot_png_path else None,
        "imageStats": stats,
        "metadata": metadata,
        "statsHudPixelStats": hud_stats,
        "baselineStats": baseline_stats,
        "frameDiffStats": diff_stats,
        "errors": errors,
        "status": "pass" if not errors else "fail",
    }
    results_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
