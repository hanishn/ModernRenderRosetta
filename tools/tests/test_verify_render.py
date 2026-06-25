from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_render


class VerifyRenderTests(unittest.TestCase):
    def test_ppm_stats_detect_nonblank_color(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.ppm"
            path.write_bytes(b"P6\n2 1\n255\n" + bytes([24, 24, 24, 255, 0, 0]))
            stats = verify_render.image_stats(path)
            self.assertEqual(stats["width"], 2)
            self.assertEqual(stats["height"], 1)
            self.assertGreater(stats["nonBackgroundRatio"], 0.0)
            self.assertGreater(stats["colorfulRatio"], 0.0)

    def test_bad_header_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.ppm"
            path.write_bytes(b"P3\n1 1\n255\n0 0 0\n")
            with self.assertRaises(ValueError):
                verify_render.read_ppm(path)

    def test_metadata_contract_accepts_complete_metadata(self) -> None:
        metadata = {
            "captureKind": "window-final",
            "image": "capture.ppm",
            "scene": "textured-cubes",
            "evidenceSchemaVersion": 2,
            "width": 960,
            "height": 640,
            "renderMode": "albedo",
            "viewPreset": "isometric",
            "animationTime": 1.25,
            "animationSpeed": 2.5,
            "clearColor": [0.18, 0.05, 0.22],
            "camera": {
                "distance": 3.1,
                "fovDegrees": 38.0,
                "yaw": -0.65,
                "pitch": -0.45,
                "paused": False,
            },
            "light": {
                "direction": [0.45, 0.72, 0.53],
                "ambient": 0.34,
                "diffuse": 0.76,
            },
            "material": {
                "tint": [1.0, 0.82, 0.68],
                "textureMix": 0.72,
                "emissive": 0.08,
                "presetCount": 4,
                "textureSetCount": 4,
                "textureAtlasGrid": [2, 2],
                "textureAtlasTileSize": 64,
            },
            "contracts": {
                "shaderInterfaceVersion": 2,
                "descriptorSet": 0,
                "descriptorBindings": 4,
                "vertexBindings": 2,
                "vertexAttributes": 9,
                "frameGraphPass": "scene-color-depth",
                "renderGraphPass": "scene-color-pass",
                "renderGraphMapped": True,
                "pipelineVariant": "scene-inspection-color-depth",
                "asyncScheduler": {
                    "pass": "stats-prepare",
                    "queue": "compute",
                    "fallbackQueue": "graphics",
                    "mode": "fallback",
                    "asyncEnabledByDefault": False,
                    "reason": "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists.",
                    "requiresDeviceTruthTable": True,
                    "requiresGpuTiming": True,
                    "requiresCpuTiming": True,
                    "regressionWindow": "future-ci-matrix",
                },
            },
        }
        errors = verify_render.validate_metadata_contract(metadata, {
            "scene": "textured-cubes",
            "width": 960,
            "height": 640,
            "renderMode": "albedo",
            "viewPreset": "isometric",
        })
        self.assertEqual(errors, [])

    def test_baseline_comparison_accepts_identical_image(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "same.ppm"
            diff = Path(tmp) / "diff.ppm"
            path.write_bytes(b"P6\n2 1\n255\n" + bytes([24, 24, 24, 255, 0, 0]))
            stats, errors = verify_render.compare_baseline(path, path, diff, 0.0, 0.0)
            self.assertEqual(errors, [])
            self.assertEqual(stats["status"], "pass")
            self.assertEqual(stats["changedByteRatio"], 0.0)
            self.assertTrue(diff.exists())
            _, _, diff_pixels = verify_render.read_ppm(diff)
            self.assertEqual(set(diff_pixels), {0})

    def test_png_writer_preserves_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ppm = Path(tmp) / "image.ppm"
            png = Path(tmp) / "image.png"
            ppm.write_bytes(b"P6\n2 1\n255\n" + bytes([24, 24, 24, 255, 0, 0]))
            verify_render.write_png_from_ppm(ppm, png)
            data = png.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(int.from_bytes(data[16:20], "big"), 2)
            self.assertEqual(int.from_bytes(data[20:24], "big"), 1)

    def test_baseline_comparison_reports_excessive_difference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.ppm"
            screenshot = Path(tmp) / "screenshot.ppm"
            diff = Path(tmp) / "diff.ppm"
            baseline.write_bytes(b"P6\n1 1\n255\n" + bytes([24, 24, 24]))
            screenshot.write_bytes(b"P6\n1 1\n255\n" + bytes([255, 0, 0]))
            stats, errors = verify_render.compare_baseline(screenshot, baseline, diff, 0.0, 0.0)
            self.assertEqual(stats["status"], "fail")
            self.assertTrue(any("changed byte ratio" in error for error in errors))
            self.assertTrue(diff.exists())
            _, _, diff_pixels = verify_render.read_ppm(diff)
            self.assertGreater(max(diff_pixels), 0)

    def test_baseline_comparison_reports_dimension_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.ppm"
            screenshot = Path(tmp) / "screenshot.ppm"
            diff = Path(tmp) / "diff.ppm"
            baseline.write_bytes(b"P6\n1 1\n255\n" + bytes([24, 24, 24]))
            screenshot.write_bytes(b"P6\n2 1\n255\n" + bytes([24, 24, 24, 24, 24, 24]))
            stats, errors = verify_render.compare_baseline(screenshot, baseline, diff, 0.0, 0.0)
            self.assertEqual(stats["status"], "fail")
            self.assertTrue(any("dimensions do not match" in error for error in errors))
            self.assertFalse(diff.exists())

    def test_metadata_contract_reports_specific_errors(self) -> None:
        metadata = {
            "captureKind": "window-final",
            "image": "capture.ppm",
            "scene": "textured-cubes",
            "width": 960,
            "height": 640,
            "renderMode": "lit",
            "viewPreset": "front",
            "animationTime": 1.25,
            "camera": {"distance": "far"},
            "light": {"direction": [1, 2], "ambient": "bright"},
            "material": {
                "tint": [1.0, "green", 0.68],
                "textureMix": "most",
                "presetCount": 0,
                "textureSetCount": False,
                "textureAtlasGrid": [2, 0],
                "textureAtlasTileSize": "large",
            },
        }
        errors = verify_render.validate_metadata_contract(metadata, {
            "renderMode": "albedo",
            "viewPreset": "isometric",
        })
        self.assertTrue(any("metadata.renderMode does not match expected albedo" in error for error in errors))
        self.assertTrue(any("metadata.camera missing field: fovDegrees" in error for error in errors))
        self.assertTrue(any("metadata.light.direction" in error for error in errors))
        self.assertTrue(any("metadata.material.tint" in error for error in errors))
        self.assertTrue(any("metadata.material.textureMix" in error for error in errors))
        self.assertTrue(any("metadata.material missing field: emissive" in error for error in errors))
        self.assertTrue(any("metadata.material.presetCount" in error for error in errors))
        self.assertTrue(any("metadata.material.textureSetCount" in error for error in errors))
        self.assertTrue(any("metadata.material.textureAtlasGrid" in error for error in errors))

    def test_metadata_contract_requires_async_scheduler_fallback_evidence(self) -> None:
        metadata = {
            "captureKind": "window-final",
            "image": "capture.ppm",
            "scene": "textured-cubes",
            "evidenceSchemaVersion": 2,
            "width": 960,
            "height": 640,
            "renderMode": "lit",
            "viewPreset": "isometric",
            "animationTime": 1.25,
            "animationSpeed": 1.0,
            "clearColor": [0.18, 0.05, 0.22],
            "camera": {"distance": 3.1, "fovDegrees": 38.0, "yaw": -0.65, "pitch": -0.45, "paused": False},
            "light": {"direction": [0.45, 0.72, 0.53], "ambient": 0.34, "diffuse": 0.76},
            "material": {
                "tint": [1.0, 0.82, 0.68],
                "textureMix": 0.72,
                "emissive": 0.08,
                "presetCount": 4,
                "textureSetCount": 4,
                "textureAtlasGrid": [2, 2],
                "textureAtlasTileSize": 64,
            },
            "contracts": {
                "shaderInterfaceVersion": 2,
                "descriptorSet": 0,
                "descriptorBindings": 4,
                "vertexBindings": 2,
                "vertexAttributes": 9,
                "frameGraphPass": "scene-color-depth",
                "renderGraphPass": "scene-color-pass",
                "renderGraphMapped": True,
                "pipelineVariant": "scene-color-depth",
            },
        }

        errors = verify_render.validate_metadata_contract(metadata, {})

        self.assertTrue(any("metadata.contracts.asyncScheduler must be an object" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
