from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_scenarios


class RunScenariosTests(unittest.TestCase):
    def test_discover_scenarios_uses_normal_suite_when_present(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario_dir = root / "tests" / "scenarios"
            suite_dir = scenario_dir / "suites"
            suite_dir.mkdir(parents=True)
            first = scenario_dir / "b.json"
            second = scenario_dir / "a.json"
            first.write_text("{}", encoding="utf-8")
            second.write_text("{}", encoding="utf-8")
            (suite_dir / "normal.json").write_text(json.dumps({
                "name": "normal",
                "description": "Normal suite",
                "expectFailures": False,
                "scenarios": ["tests/scenarios/b.json", "tests/scenarios/a.json"],
            }), encoding="utf-8")

            self.assertEqual(
                [path.name for path in run_scenarios.discover_scenarios(root, [])],
                ["b.json", "a.json"],
            )

    def test_discover_scenarios_uses_sorted_default_directory_without_suite(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario_dir = root / "tests" / "scenarios"
            scenario_dir.mkdir(parents=True)
            (scenario_dir / "b.json").write_text("{}", encoding="utf-8")
            (scenario_dir / "a.json").write_text("{}", encoding="utf-8")
            self.assertEqual(
                [path.name for path in run_scenarios.discover_scenarios(root, [])],
                ["a.json", "b.json"],
            )

    def test_discover_scenarios_resolves_explicit_relative_paths(self) -> None:
        root = Path("G:/repo")
        paths = run_scenarios.discover_scenarios(root, [Path("tests/scenarios/one.json")])
        self.assertEqual(paths, [root / "tests/scenarios/one.json"])

    def test_load_suite_resolves_named_suite_and_scenario_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario = root / "tests" / "scenarios" / "one.json"
            suite = root / "tests" / "scenarios" / "suites" / "normal.json"
            scenario.parent.mkdir(parents=True)
            suite.parent.mkdir(parents=True)
            scenario.write_text("{}", encoding="utf-8")
            suite.write_text(json.dumps({
                "name": "normal",
                "description": "Normal suite",
                "expectFailures": False,
                "scenarios": ["tests/scenarios/one.json"],
            }), encoding="utf-8")

            loaded = run_scenarios.load_suite(root, "normal")

            self.assertEqual(loaded["name"], "normal")
            self.assertEqual(loaded["description"], "Normal suite")
            self.assertFalse(loaded["expectFailures"])
            self.assertEqual(loaded["path"], str(suite))
            self.assertEqual(loaded["scenarios"], [str(scenario)])

    def test_load_suite_rejects_missing_scenario_reference(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            suite = root / "tests" / "scenarios" / "suites" / "broken.json"
            suite.parent.mkdir(parents=True)
            suite.write_text(json.dumps({
                "scenarios": ["tests/scenarios/missing.json"],
            }), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "references missing scenario"):
                run_scenarios.load_suite(root, "broken")

    def test_validate_suite_manifests_accepts_disjoint_normal_and_failure_suites(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario_dir = root / "tests" / "scenarios"
            failure_dir = scenario_dir / "failures"
            suite_dir = scenario_dir / "suites"
            failure_dir.mkdir(parents=True)
            suite_dir.mkdir()
            (scenario_dir / "normal.json").write_text("{}", encoding="utf-8")
            (failure_dir / "expected.json").write_text("{}", encoding="utf-8")
            (suite_dir / "normal.json").write_text(json.dumps({
                "name": "normal",
                "description": "Normal suite",
                "expectFailures": False,
                "scenarios": ["tests/scenarios/normal.json"],
            }), encoding="utf-8")
            (suite_dir / "expected_failures.json").write_text(json.dumps({
                "name": "expected_failures",
                "description": "Expected failures",
                "expectFailures": True,
                "scenarios": ["tests/scenarios/failures/expected.json"],
            }), encoding="utf-8")

            report = run_scenarios.validate_suite_manifests(root)

            self.assertEqual(report["status"], "pass")
            self.assertEqual(report["counts"]["total"], 2)

    def test_validate_suite_manifests_rejects_duplicate_and_wrong_bucket_references(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario_dir = root / "tests" / "scenarios"
            failure_dir = scenario_dir / "failures"
            suite_dir = scenario_dir / "suites"
            failure_dir.mkdir(parents=True)
            suite_dir.mkdir()
            (scenario_dir / "normal.json").write_text("{}", encoding="utf-8")
            (failure_dir / "expected.json").write_text("{}", encoding="utf-8")
            (suite_dir / "normal.json").write_text(json.dumps({
                "name": "normal",
                "description": "Normal suite",
                "expectFailures": False,
                "scenarios": [
                    "tests/scenarios/normal.json",
                    "tests/scenarios/normal.json",
                    "tests/scenarios/failures/expected.json",
                ],
            }), encoding="utf-8")
            (suite_dir / "expected_failures.json").write_text(json.dumps({
                "name": "expected_failures",
                "description": "Expected failures",
                "expectFailures": True,
                "scenarios": ["tests/scenarios/normal.json"],
            }), encoding="utf-8")

            report = run_scenarios.validate_suite_manifests(root)

            self.assertEqual(report["status"], "fail")
            errors = "\n".join(error for suite in report["suites"] for error in suite["errors"])
            self.assertIn("duplicate scenario", errors)
            self.assertIn("normal suite references failure fixture", errors)
            self.assertIn("expected-failure suite references non-failure scenario", errors)
            self.assertIn("referenced by multiple suites", errors)

    def test_validate_scenario_files_accepts_valid_scenario(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            scenario = Path(temp) / "valid.json"
            scenario.write_text(json.dumps({
                "name": "valid",
                "render": {
                    "mode": "headless-gpu",
                    "scene": "triangle",
                    "frames": 1,
                    "width": 64,
                    "height": 64,
                },
            }), encoding="utf-8")

            results = run_scenarios.validate_scenario_files([scenario])

            self.assertEqual(results[0]["status"], "pass")
            self.assertEqual(results[0]["errors"], [])

    def test_validate_scenario_files_rejects_invalid_scenario(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            scenario = Path(temp) / "invalid.json"
            scenario.write_text(json.dumps({
                "render": {
                    "mode": "cinematic",
                },
            }), encoding="utf-8")

            results = run_scenarios.validate_scenario_files([scenario])

            self.assertEqual(results[0]["status"], "fail")
            self.assertTrue(any("render.mode" in error for error in results[0]["errors"]))

    def test_output_root_lock_rejects_concurrent_reuse(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_root = Path(temp)
            lock = run_scenarios.acquire_output_root_lock(out_root, ["run_scenarios.py"])
            try:
                self.assertTrue((out_root / run_scenarios.LOCK_FILE_NAME).exists())
                with self.assertRaisesRegex(RuntimeError, "already locked"):
                    run_scenarios.acquire_output_root_lock(out_root, ["run_scenarios.py", "--suite", "normal"])
            finally:
                lock.release()
            self.assertFalse((out_root / run_scenarios.LOCK_FILE_NAME).exists())

    def test_output_root_lock_writes_diagnostic_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_root = Path(temp)
            lock = run_scenarios.acquire_output_root_lock(out_root, ["run_scenarios.py", "--out-root", "out"])
            try:
                payload = json.loads((out_root / run_scenarios.LOCK_FILE_NAME).read_text(encoding="utf-8"))
                self.assertEqual(payload["argv"], ["run_scenarios.py", "--out-root", "out"])
                self.assertIn("createdUtc", payload)
                self.assertIn("distinct --out-root", payload["message"])
            finally:
                lock.release()

    def test_output_root_lock_force_unlock_recovers_existing_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_root = Path(temp)
            (out_root / run_scenarios.LOCK_FILE_NAME).write_text(json.dumps({"pid": 0}), encoding="utf-8")
            lock = run_scenarios.acquire_output_root_lock(out_root, ["run_scenarios.py"], force_unlock=True)
            try:
                payload = json.loads((out_root / run_scenarios.LOCK_FILE_NAME).read_text(encoding="utf-8"))
                self.assertEqual(payload["argv"], ["run_scenarios.py"])
            finally:
                lock.release()

    def test_lock_diagnostics_reports_age_and_liveness(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            lock_path = Path(temp) / run_scenarios.LOCK_FILE_NAME
            lock_path.write_text(json.dumps({"pid": 0}), encoding="utf-8")
            diagnostics = run_scenarios.lock_diagnostics(lock_path)
            self.assertIn("ageSeconds", diagnostics)
            self.assertFalse(diagnostics["pidRunning"])

    def test_scenario_artifact_isolation_rejects_escaped_log_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out_root = root / "out"
            scenario_dir = out_root / "one"
            scenario_dir.mkdir(parents=True)
            report = {
                "artifacts": {
                    "outDir": str(scenario_dir),
                    "log": str(out_root / "other" / "app.log"),
                    "verifierReport": str(scenario_dir / "results.json"),
                    "markdownReport": str(scenario_dir / "scenario-report.md"),
                    "jsonReport": str(scenario_dir / "scenario-report.json"),
                }
            }
            errors = run_scenarios.validate_scenario_artifact_isolation(root, out_root, report)
            self.assertTrue(any("artifacts.log" in error for error in errors))

    def test_aggregate_report_fails_when_any_scenario_fails(self) -> None:
        report = run_scenarios.aggregate_report([
            {"status": "pass", "actualStatus": "pass"},
            {"status": "fail", "actualStatus": "fail"},
        ], [], Path("out"))
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["counts"]["passed"], 1)
        self.assertEqual(report["counts"]["failed"], 1)
        self.assertEqual(report["counts"]["actualFailed"], 1)

    def test_aggregate_report_passes_for_expected_failures(self) -> None:
        report = run_scenarios.aggregate_report([
            {"status": "pass", "actualStatus": "fail", "expectedStatus": "fail"},
        ], [], Path("out"))
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["counts"]["passed"], 1)
        self.assertEqual(report["counts"]["actualFailed"], 1)

    def test_aggregate_report_fails_when_build_fails(self) -> None:
        report = run_scenarios.aggregate_report([], [{
            "status": "fail",
            "command": ["cmake", "--build"],
            "returncode": 1,
        }], Path("out"))
        self.assertEqual(report["status"], "fail")

    def test_markdown_report_includes_scenario_evidence_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "batch.md"
            report = run_scenarios.aggregate_report([{
                "scenario": "visible",
                "status": "pass",
                "actualStatus": "pass",
                "expectedStatus": "pass",
                "markdownReport": "visible/scenario-report.md",
                "log": "visible/app.log",
                "visualArtifacts": {
                    "screenshotPng": "visible/textured-cubes.png",
                    "baseline": "tests/baselines/headless.ppm",
                    "diffPng": "visible/textured-cubes_baseline_diff.png",
                    "baselineStatus": "pass",
                    "changedByteRatio": "0.0",
                    "meanByteDelta": "0.0",
                    "maxChangedByteRatio": "0.01",
                    "maxMeanByteDelta": "0.5",
                },
                "errors": [],
            }], [], Path("out"))
            run_scenarios.write_markdown_report(path, report)
            text = path.read_text(encoding="utf-8")
            self.assertIn("visible/scenario-report.md", text)
            self.assertIn("visible/app.log", text)
            self.assertIn("Actual: `pass` Expected: `pass`", text)
            self.assertIn("## Visual Artifact Gallery", text)
            self.assertIn("![visible screenshot](visible/textured-cubes.png)", text)
            self.assertIn("![visible baseline diff](visible/textured-cubes_baseline_diff.png)", text)
            self.assertIn("Baseline stats: status=`pass` changedByteRatio=`0.0`", text)

    def test_markdown_report_includes_suite_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "batch.md"
            report = run_scenarios.aggregate_report([], [], Path("out"), {
                "name": "expected_failures",
                "description": "Expected diagnostics",
                "path": "tests/scenarios/suites/expected_failures.json",
                "expectFailures": True,
                "scenarios": [],
            })
            run_scenarios.write_markdown_report(path, report)
            text = path.read_text(encoding="utf-8")
            self.assertIn("## Suite", text)
            self.assertIn("Name: `expected_failures`", text)
            self.assertIn("Manifest: `tests/scenarios/suites/expected_failures.json`", text)
            self.assertIn("Expect failures: `True`", text)

    def test_visual_artifacts_from_report_extracts_png_paths(self) -> None:
        artifacts = run_scenarios.visual_artifacts_from_report({
            "verifierArtifacts": {
                "screenshot": "out/scene.ppm",
                "screenshotPng": "out/scene.png",
                "baselineStats": {
                    "status": "pass",
                    "baseline": "tests/baselines/scene.ppm",
                    "diff": "out/scene_baseline_diff.ppm",
                    "diffPng": "out/scene_baseline_diff.png",
                    "changedByteRatio": 0.0,
                    "meanByteDelta": 0.0,
                },
            }
        })
        self.assertEqual(artifacts["screenshotPng"], "out/scene.png")
        self.assertEqual(artifacts["diffPng"], "out/scene_baseline_diff.png")
        self.assertEqual(artifacts["baselineStatus"], "pass")
        self.assertEqual(artifacts["changedByteRatio"], "0.0")


if __name__ == "__main__":
    unittest.main()
