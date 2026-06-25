from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class QaFindingsValidationTests(unittest.TestCase):
    def make_repo(self) -> Path:
        temp = Path(tempfile.mkdtemp())
        (temp / "docs/qa/spec").mkdir(parents=True)
        (temp / "docs/qa/findings").mkdir(parents=True)
        for name in ("diagnostic-contract.yml", "category-taxonomy.yml", "roster.yml"):
            shutil.copy(ROOT / "docs/qa/spec" / name, temp / "docs/qa/spec" / name)
        return temp

    def run_validator(self, root: Path) -> dict[str, object]:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "tools/qa/validate_findings.py"), "--root", str(root)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        result = json.loads(proc.stdout)
        result["returncode"] = proc.returncode
        result["stderr"] = proc.stderr
        return result

    def write_valid_finding(
        self,
        root: Path,
        *,
        evidence_hash: str | None = None,
        status: str = "partial",
        verification_hash: str | None = None,
    ) -> None:
        evidence = "diagnostic log line\n"
        evidence_path = root / "build/qa/fixtures/evidence.log"
        evidence_path.parent.mkdir(parents=True)
        evidence_path.write_text(evidence, encoding="utf-8")
        digest = evidence_hash or hashlib.sha256(evidence_path.read_bytes()).hexdigest()
        verification_block = ""
        if status in {"resolved", "closed"}:
            report = root / "docs/qa/evidence/verification-report.json"
            report.parent.mkdir(parents=True)
            report.write_text('{"status":"pass"}\n', encoding="utf-8")
            report_hash = verification_hash or hashlib.sha256(report.read_bytes()).hexdigest()
            verification_block = f"""
  completedRuns:
    - command: python tools/qa/validate_findings.py
      result: pass
      reportPath: docs/qa/evidence/verification-report.json
      evidenceHash: "sha256:{report_hash}"
"""
        finding = f"""---
id: qa-2026-06-20-render.frame_capture-synthetic-black-frame
title: Synthetic black frame diagnostic example
status: {status}
severity: major
priority: P1
confidence: suspected
category: render.frame_capture
createdBy: graphics-developer
owner: nhanish
createdAt: 2026-06-20T00:00:00Z
updatedAt: 2026-06-20T00:00:00Z
symptom:
  summary: Synthetic frame was black.
  impact: Demonstrates finding validation.
  confirmedSymptom:
    value: unknown
    reason: Synthetic fixture has no real repro.
rootCause:
  summary:
    value: unknown
    reason: Root cause is intentionally unknown in this partial example.
  status:
    value: unknown
    reason: Diagnosis is incomplete.
  evidence:
    value: unknown
    reason: Evidence is synthetic.
  unknownReason: Synthetic example.
fix:
  proposedFix:
    value: unknown
    reason: Root cause is unknown.
  implementedFix:
    value: unknown
    reason: No fix implemented.
  noCodeOrConfigChangeRationale:
    value: unknown
    reason: Not applicable yet.
verification:
  proposedVerification: Run the synthetic validator fixture.
  completedVerification: {"Synthetic fixture verification passed." if status in {"resolved", "closed"} else "{value: unknown, reason: No verification run yet.}"}
{verification_block.rstrip()}
reproducibility:
  reproCommand:
    value: unknown
    reason: Synthetic fixture has no repro command.
  reproSteps:
    value: unknown
    reason: Synthetic fixture has no repro steps.
  expectedBehavior: Non-black frame.
  actualBehavior: Black frame.
  frequency:
    value: unknown
    reason: Frequency has not been measured.
  determinism:
    value: unknown
    reason: Determinism has not been measured.
  requiredAssetsConfig:
    value: unknown
    reason: Assets are not relevant to this fixture.
  lastReproducedAt:
    value: unknown
    reason: Not reproduced.
environment:
  os: Windows
  cpu:
    value: unknown
    reason: Test fixture does not inspect CPU.
  gpu:
    value: unknown
    reason: Test fixture does not inspect GPU.
  driver:
    value: unknown
    reason: Test fixture does not inspect driver.
  vulkanSdk:
    value: unknown
    reason: Test fixture does not inspect Vulkan SDK.
  compiler:
    value: unknown
    reason: Test fixture does not inspect compiler.
  linker:
    value: unknown
    reason: Test fixture does not inspect linker.
  cmake:
    value: unknown
    reason: Test fixture does not inspect CMake.
  ninja:
    value: unknown
    reason: Test fixture does not inspect Ninja.
  python:
    value: unknown
    reason: Test fixture does not inspect Python.
  shell:
    value: unknown
    reason: Test fixture does not inspect shell.
  rc:
    value: unknown
    reason: Test fixture does not inspect rc.exe.
  mt:
    value: unknown
    reason: Test fixture does not inspect mt.exe.
evidence:
  - id: ev-log
    role: primary
    type: log
    path: build/qa/fixtures/evidence.log
    sha256: "{digest}"
claimDiscipline:
  known:
    - Synthetic validator fixture exists.
  inferred: []
  unknown:
    - Real root cause.
  doNotConclude:
    - Do not conclude this is a product defect.
links:
  - type: sprint
    id: sprint-test
audit:
  - timestampUtc: 2026-06-20T00:00:00Z
    actor: graphics-developer
    from: null
    to: {status}
    reason: Created synthetic validation fixture.
    evidenceRef: ev-log
---
# Synthetic Finding
"""
        (root / "docs/qa/findings/qa-2026-06-20-render.frame_capture-synthetic-black-frame.md").write_text(
            finding,
            encoding="utf-8",
        )

    def test_valid_partial_finding_passes(self) -> None:
        root = self.make_repo()
        self.addCleanup(shutil.rmtree, root)
        self.write_valid_finding(root)
        result = self.run_validator(root)
        self.assertEqual(result["status"], "pass", result)

    def test_hash_mismatch_fails(self) -> None:
        root = self.make_repo()
        self.addCleanup(shutil.rmtree, root)
        self.write_valid_finding(root, evidence_hash="0" * 64)
        result = self.run_validator(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("sha256 mismatch" in error for error in result["errors"]))

    def test_unknown_owner_fails(self) -> None:
        root = self.make_repo()
        self.addCleanup(shutil.rmtree, root)
        self.write_valid_finding(root)
        path = next((root / "docs/qa/findings").glob("*.md"))
        text = path.read_text(encoding="utf-8").replace("owner: nhanish", "owner: mystery-bot")
        path.write_text(text, encoding="utf-8")
        result = self.run_validator(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("owner is not in roster" in error for error in result["errors"]))

    def test_resolved_finding_checks_completed_run_hash(self) -> None:
        root = self.make_repo()
        self.addCleanup(shutil.rmtree, root)
        self.write_valid_finding(root, status="resolved")
        result = self.run_validator(root)
        self.assertEqual(result["status"], "pass", result)

    def test_resolved_finding_fails_completed_run_hash_mismatch(self) -> None:
        root = self.make_repo()
        self.addCleanup(shutil.rmtree, root)
        self.write_valid_finding(root, status="resolved", verification_hash="0" * 64)
        result = self.run_validator(root)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("verification.completedRuns[0] evidenceHash mismatch" in error for error in result["errors"]))

    def test_current_repo_with_no_real_findings_passes(self) -> None:
        result = self.run_validator(ROOT)
        self.assertEqual(result["status"], "pass", result)


if __name__ == "__main__":
    unittest.main()
