from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class InputDispatchContractTests(unittest.TestCase):
    def run_checker(
        self,
        runtime_tuning: Path | None = None,
        runtime_config: Path | None = None,
        gpu_triangle: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "input-dispatch-contract.json"
            command = [
                sys.executable,
                "tools/check_input_dispatch_contract.py",
                "--check",
                "--output",
                str(output),
            ]
            if runtime_tuning:
                command.extend(["--runtime-tuning", str(runtime_tuning)])
            if runtime_config:
                command.extend(["--runtime-config", str(runtime_config)])
            if gpu_triangle:
                command.extend(["--gpu-triangle", str(gpu_triangle)])
            return subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_input_dispatch_contract_passes_and_writes_report(self) -> None:
        proc = self.run_checker()

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        summary = json.loads(proc.stdout)
        self.assertEqual(summary["status"], "pass")
        self.assertEqual(summary["counts"]["contracts"], 7)
        self.assertEqual(summary["counts"]["failedContracts"], 0)
        self.assertEqual(summary["counts"]["unknownCategories"], 0)

    def test_input_dispatch_contract_rejects_unknown_category(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            tuning = Path(temp) / "runtime-tuning.json"
            data = json.loads((ROOT / "data" / "runtime-tuning.json").read_text(encoding="utf-8"))
            invalid = copy.deepcopy(data)
            invalid["inputBindings"].append({
                "category": "debug",
                "action": "toggle-overlay",
                "key": "F9",
                "aliases": ["f9"],
                "win32Key": "VK_F9",
                "label": "toggle debug overlay",
            })
            tuning.write_text(json.dumps(invalid), encoding="utf-8")

            proc = self.run_checker(runtime_tuning=tuning)

        self.assertNotEqual(proc.returncode, 0)
        summary = json.loads(proc.stdout)
        self.assertEqual(summary["status"], "fail")
        self.assertIn("input binding category has no dispatch contract: debug", proc.stdout)

    def test_input_dispatch_contract_rejects_missing_runtime_consumer(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "GpuTriangle.cpp"
            source.write_text((ROOT / "src" / "GpuTriangle.cpp").read_text(encoding="utf-8").replace("applyWindowInputAction", "applyWindowInputActionMissing"), encoding="utf-8")

            proc = self.run_checker(gpu_triangle=source)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("window-action missing runtime consumer symbol", proc.stdout)


if __name__ == "__main__":
    unittest.main()
