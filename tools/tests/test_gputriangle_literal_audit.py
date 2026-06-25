from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class GpuTriangleLiteralAuditTests(unittest.TestCase):
    def run_checker(self, policy: Path | None = None) -> tuple[subprocess.CompletedProcess[str], dict | None]:
        with tempfile.TemporaryDirectory() as temp:
            report_path = Path(temp) / "report.json"
            command = [
                sys.executable,
                "tools/check_gputriangle_literal_audit.py",
                "--check",
                "--output",
                str(report_path),
            ]
            if policy:
                command.extend(["--policy", str(policy)])
            proc = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None
            return proc, report

    def test_literal_audit_passes_with_no_unknown_or_cleanup_literals(self) -> None:
        proc, report = self.run_checker()

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        summary = json.loads(proc.stdout)
        self.assertEqual(summary["status"], "pass")
        self.assertEqual(summary["counts"]["unclassified"], 0)
        self.assertEqual(summary["counts"]["cleanupCandidates"], 0)
        self.assertEqual(summary["categoryCounts"]["diagnostic-log"], 0)
        self.assertEqual(summary["categoryCounts"]["file-format"], 0)
        self.assertEqual(summary["categoryCounts"]["resource-label"], 0)
        self.assertEqual(summary["categoryCounts"]["runtime-error"], 0)
        self.assertEqual(summary["categoryCounts"]["window-ui"], 0)

        self.assertIsNotNone(report)
        self.assertIn("src/GpuTriangle.cpp", report["sources"])
        self.assertIn("src/VulkanRendererUtils.cpp", report["sources"])
        self.assertIn("src/App.cpp", report["sources"])
        self.assertIn("src/Window.cpp", report["sources"])
        self.assertIn("src/Log.cpp", report["sources"])
        self.assertIn("src/VulkanProbe.cpp", report["sources"])
        self.assertIn("src/TriangleImage.cpp", report["sources"])
        self.assertIn("src/main.cpp", report["sources"])
        self.assertIn("include/vksample/VulkanRendererUtils.hpp", report["sources"])
        self.assertIn("include/vksample/Log.hpp", report["sources"])
        self.assertIn("src/SceneGeometry.cpp", report["sources"])
        self.assertIn("include/vksample/App.hpp", report["sources"])
        self.assertIn("include/vksample/GpuTriangle.hpp", report["sources"])
        self.assertIn("include/vksample/SceneGeometry.hpp", report["sources"])
        self.assertIn("include/vksample/TriangleImage.hpp", report["sources"])
        self.assertIn("include/vksample/VulkanProbe.hpp", report["sources"])
        self.assertIn("include/vksample/Window.hpp", report["sources"])

    def test_literal_audit_covers_current_runtime_source_surface(self) -> None:
        policy = json.loads((ROOT / "data" / "qa" / "gputriangle-runtime-literal-audit.json").read_text(encoding="utf-8"))
        audited = set(policy["sources"])
        source_paths = [
            *sorted((ROOT / "src").glob("*.cpp")),
            *sorted((ROOT / "include" / "vksample").glob("*.hpp")),
            *sorted((ROOT / "include" / "vksample" / "core").glob("*.hpp")),
        ]
        missing = []
        for path in source_paths:
            relative = path.relative_to(ROOT).as_posix()
            lines = path.read_text(encoding="utf-8").splitlines()
            has_scanned_literal = any(
                not line.lstrip().startswith("#include") and '"' in line
                for line in lines
            )
            has_include_literal = any(
                line.lstrip().startswith("#include") and '"' in line
                for line in lines
            )
            if (has_scanned_literal or has_include_literal) and relative not in audited:
                missing.append(relative)

        self.assertEqual(missing, [])

    def test_literal_audit_rejects_unknown_classifier_category(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            policy_path = Path(temp) / "policy.json"
            policy = json.loads((ROOT / "data" / "qa" / "gputriangle-runtime-literal-audit.json").read_text(encoding="utf-8"))
            policy["classifiers"][0]["category"] = "mystery"
            policy_path.write_text(json.dumps(policy), encoding="utf-8")

            proc, _ = self.run_checker(policy_path)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("classifier category is not allowed: mystery", proc.stderr)

    def test_literal_audit_rejects_unclassified_literal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            policy_path = Path(temp) / "policy.json"
            policy = json.loads((ROOT / "data" / "qa" / "gputriangle-runtime-literal-audit.json").read_text(encoding="utf-8"))
            policy["classifiers"] = []
            policy_path.write_text(json.dumps(policy), encoding="utf-8")

            proc, _ = self.run_checker(policy_path)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unclassified literal", proc.stdout)

    def test_literal_audit_accepts_legacy_single_source_policy(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            policy_path = Path(temp) / "policy.json"
            policy = json.loads((ROOT / "data" / "qa" / "gputriangle-runtime-literal-audit.json").read_text(encoding="utf-8"))
            policy["source"] = "src/GpuTriangle.cpp"
            del policy["sources"]
            policy_path.write_text(json.dumps(policy), encoding="utf-8")

            proc, report = self.run_checker(policy_path)

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIsNotNone(report)
        self.assertEqual(report["sources"], ["src/GpuTriangle.cpp"])


if __name__ == "__main__":
    unittest.main()
