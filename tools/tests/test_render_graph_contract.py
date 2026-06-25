from __future__ import annotations

import ast
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class RenderGraphContractTests(unittest.TestCase):
    def test_render_graph_validator_accepts_checked_in_data(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/validate_render_graph.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["graphs"], 1)
        self.assertEqual(result["passes"], 4)

    def test_generated_render_graph_docs_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_render_graph_docs.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "pass")

    def test_generated_frame_graph_parity_inventory_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_frame_graph_parity.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["mappings"], 1)

    def test_generated_render_graph_state_trace_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_state_trace.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["traces"], 1)
        self.assertGreater(result["events"], 0)

    def test_generated_backend_barrier_plan_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_backend_barriers.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["plans"], 1)
        self.assertGreater(result["barriers"], 0)

    def test_generated_queue_schedule_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_queue_schedule.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["schedules"], 1)
        self.assertEqual(result["asyncCandidates"], 1)

    def test_generated_async_capability_policy_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_capability_policy.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["policies"], 1)
        self.assertEqual(result["asyncCandidates"], 1)

    def test_generated_async_measured_defaults_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_measured_defaults.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["defaults"], 1)
        self.assertEqual(result["candidateDefaults"], 1)

    def test_generated_async_backend_plan_adapters_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_backend_plan_adapters.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["adapters"], 1)
        self.assertEqual(result["backendAdapters"], 3)

    def test_generated_async_device_truth_table_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_device_truth_table.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["truthTables"], 1)
        self.assertEqual(result["backendRows"], 3)
        self.assertEqual(result["measuredDeviceCount"], 0)

    def test_generated_async_device_identity_capture_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_device_identity_capture.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["capturePlans"], 1)
        self.assertEqual(result["captureRows"], 3)
        self.assertEqual(result["outputRowReadyCount"], 0)

    def test_generated_async_timing_evidence_capture_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_timing_evidence_capture.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["capturePlans"], 1)
        self.assertEqual(result["captureRows"], 3)
        self.assertEqual(result["measurementOutputReadyCount"], 0)
        self.assertEqual(result["outputRowReadyCount"], 0)

    def test_generated_contract_package_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_contract_package.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["graphs"], 1)
        self.assertEqual(len(result["packageHash"]), 64)

    def test_generated_runtime_contract_header_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_runtime_contract_header.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["output"], "include/vksample/generated/RenderGraphContract.hpp")

    def test_validator_rejects_unknown_resource_and_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            graph["passes"][0]["dependencies"] = ["present-composite"]
            graph["passes"][1]["reads"].append({"resource": "missing-resource", "usage": "sampled"})
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("references unknown resource", proc.stdout)
        self.assertIn("pass dependency cycle detected", proc.stdout)

    def test_validator_rejects_mapped_pass_missing_frame_graph_parity_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            for render_pass in graph["passes"]:
                if render_pass["id"] == "scene-color-pass":
                    render_pass["acceptanceGates"] = ["render-graph-validate", "resource-state-trace"]
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("mapped pass scene-color-pass missing gates: dual-path-parity, frame-graph-validate", proc.stdout)

    def test_validator_rejects_duplicate_pipeline_variant_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            graph["runtimeMappings"]["pipelineVariants"].append({"pipelineVariant": "scene-color-depth"})
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("runtimeMappings.pipelineVariants contains duplicate id: scene-color-depth", proc.stdout)

    def test_validator_rejects_invalid_shader_interface_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            graph["runtimeMappings"]["sceneShaderInterface"]["locations"]["normal"] = 0
            graph["runtimeMappings"]["sceneShaderInterface"]["locations"]["instanceMaterial"] = 9
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("sceneShaderInterface.locations contains duplicate shader locations", proc.stdout)
        self.assertIn("sceneShaderInterface.locations.instanceMaterial must be less than vertexAttributeCount 9", proc.stdout)

    def test_validator_rejects_invalid_descriptor_binding_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            graph["runtimeMappings"]["textureDescriptors"]["bindings"][1]["binding"] = 0
            graph["runtimeMappings"]["textureDescriptors"]["bindings"].pop()
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("textureDescriptors.bindings.indices contains duplicate id: 0", proc.stdout)
        self.assertIn("textureDescriptors.bindings count 3 must match sceneShaderInterface.descriptorBindingCount 4", proc.stdout)
        self.assertIn("textureDescriptors.bindings missing: lightingUniform", proc.stdout)

    def test_validator_rejects_invalid_descriptor_type_stage_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work_dir = Path(temp) / "render-graph"
            work_dir.mkdir()
            manifest = json.loads((ROOT / "data" / "render-graph" / "manifest.json").read_text(encoding="utf-8"))
            graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
            graph = copy.deepcopy(graph)
            binding = graph["runtimeMappings"]["textureDescriptors"]["bindings"][0]
            binding["descriptorType"] = "storage-texture"
            binding["descriptorCount"] = 0
            binding["stages"] = ["fragment", "fragment", "compute"]
            (work_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            (work_dir / "bootstrap-graph.json").write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "render_graph" / "validate_render_graph.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("uses unsupported descriptorType: storage-texture", proc.stdout)
        self.assertIn("descriptorCount must be >= 1", proc.stdout)
        self.assertIn("textureDescriptors.bindings.sceneTexture.stages contains duplicate id: fragment", proc.stdout)
        self.assertIn("uses unsupported shader stage: compute", proc.stdout)

    def test_render_graph_docs_include_backend_and_queue_contract(self) -> None:
        contract = (ROOT / "docs" / "render-graph" / "render-graph-contract.md").read_text(encoding="utf-8")
        graph_doc = (ROOT / "docs" / "render-graph" / "bootstrap-graph.md").read_text(encoding="utf-8")
        parity_doc = (ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.md").read_text(encoding="utf-8")
        scenario_evidence_doc = (ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-scenario-evidence.md").read_text(encoding="utf-8")

        self.assertIn("Vulkan, DX12, and WebGPU mappings are required", contract)
        self.assertIn("stats-prepare", graph_doc)
        self.assertIn("compute", graph_doc)
        self.assertIn("single-queue-fallback", graph_doc)
        self.assertIn("scene-color-depth", parity_doc)
        self.assertIn("dual-path-parity", parity_doc)
        self.assertIn("Frame graph events", scenario_evidence_doc)
        self.assertIn("windowed_interactive_controls", scenario_evidence_doc)

    def test_frame_graph_parity_inventory_covers_phase_1_gates(self) -> None:
        inventory = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json").read_text(encoding="utf-8"))
        mapping = inventory["mappings"][0]

        self.assertEqual(inventory["$schema"], "schemas/render-graph/frame-graph-parity.schema.json")
        self.assertEqual(mapping["frameGraphPass"], "scene-color-depth")
        self.assertEqual(mapping["renderGraphPass"], "scene-color-pass")
        self.assertEqual(mapping["gateCoverage"]["frame-graph-validate"], True)
        self.assertEqual(mapping["gateCoverage"]["dual-path-parity"], True)

    def test_frame_graph_parity_schema_validation_rejects_missing_schema(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_frame_graph_parity import validate_inventory_schema

        inventory = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json").read_text(encoding="utf-8"))
        del inventory["$schema"]

        errors = validate_inventory_schema(inventory)

        self.assertIn("frameGraphParity missing required property $schema", errors)
        self.assertIn(
            "frameGraphParity.$schema must be schemas/render-graph/frame-graph-parity.schema.json: None",
            errors,
        )

    def test_frame_graph_parity_schema_validation_rejects_bad_gate_coverage_type(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_frame_graph_parity import validate_inventory_schema

        inventory = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json").read_text(encoding="utf-8"))
        inventory["mappings"][0]["gateCoverage"]["dual-path-parity"] = "yes"

        errors = validate_inventory_schema(inventory)

        self.assertIn("frameGraphParity.mappings[0].gateCoverage.dual-path-parity must be a boolean", errors)

    def test_frame_graph_parity_scenario_evidence_accepts_normal_suite(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/validate_frame_graph_scenario_evidence.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["$schema"], "schemas/render-graph/frame-graph-scenario-evidence.schema.json")
        self.assertEqual(result["outputs"], [
            "docs/render-graph/bootstrap-frame-graph-scenario-evidence.json",
            "docs/render-graph/bootstrap-frame-graph-scenario-evidence.md",
        ])
        mapping = result["scenarioEvidence"]["mappings"][0]
        self.assertEqual(mapping["frameGraphPass"], "scene-color-depth")
        self.assertTrue(mapping["evidence"]["frameGraphEvents"])
        self.assertTrue(mapping["evidence"]["pipelineEvents"])
        self.assertTrue(mapping["evidence"]["artifactContracts"])

    def test_frame_graph_scenario_evidence_artifact_is_schema_backed(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_frame_graph_scenario_evidence import validate_report_schema

        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-scenario-evidence.json").read_text(encoding="utf-8"))

        self.assertEqual(validate_report_schema(report), [])
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["scenarioEvidence"]["scenarioCount"], 11)

    def test_frame_graph_parity_scenario_evidence_rejects_missing_artifact_contract(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_frame_graph_scenario_evidence import validate_scenario_evidence

        parity = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-frame-graph-parity.json").read_text(encoding="utf-8"))
        scenario = {
            "_sourcePath": "tests/scenarios/partial.json",
            "expectations": {
                "events": [{
                    "context": {
                        "frameGraph": {
                            "pass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                        },
                        "pipeline": {
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                        },
                    },
                }],
                "artifacts": [],
            },
        }

        _, errors = validate_scenario_evidence(parity, [scenario])

        self.assertIn(
            "scene-color-depth -> scene-color-pass missing scenario evidence: artifactContracts",
            errors,
        )

    def test_state_trace_preserves_transition_order_and_fallback(self) -> None:
        trace = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-state-trace.json").read_text(encoding="utf-8"))
        events = trace["events"]

        self.assertEqual([event["sequence"] for event in events], list(range(len(events))))
        self.assertEqual(events[0]["before"], "undefined")
        self.assertTrue(events[0]["transitionRequired"])
        self.assertTrue(any(event["pass"] == "stats-prepare" and event["fallbackQueue"] == "graphics" for event in events))
        self.assertEqual(trace["finalStates"]["swapchain-color"], "present-write")

    def test_backend_barrier_plan_contains_all_backend_mappings(self) -> None:
        plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-backend-barriers.json").read_text(encoding="utf-8"))
        trace = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-state-trace.json").read_text(encoding="utf-8"))
        transition_count = sum(1 for event in trace["events"] if event["transitionRequired"])

        self.assertEqual(set(plan["backends"]), {"vulkan", "dx12", "webgpu"})
        for backend in ("vulkan", "dx12", "webgpu"):
            self.assertEqual(len(plan["backends"][backend]["barriers"]), transition_count)
        self.assertIn("VK_IMAGE_LAYOUT_PRESENT_SRC_KHR", json.dumps(plan["backends"]["vulkan"]))
        self.assertIn("D3D12_RESOURCE_STATE_PRESENT", json.dumps(plan["backends"]["dx12"]))
        self.assertIn("current texture attachment", json.dumps(plan["backends"]["webgpu"]))

    def test_backend_barrier_docs_include_api_specific_terms(self) -> None:
        text = (ROOT / "docs" / "render-graph" / "bootstrap-backend-barriers.md").read_text(encoding="utf-8")

        self.assertIn("VkImageMemoryBarrier2", text)
        self.assertIn("D3D12 resource barriers", text)
        self.assertIn("implicit usage transitions", text)

    def test_queue_schedule_preserves_dependency_order_and_async_fallback(self) -> None:
        schedule = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-queue-schedule.json").read_text(encoding="utf-8"))
        by_pass = {entry["pass"]: entry for entry in schedule["entries"]}

        self.assertEqual(schedule["$schema"], "schemas/render-graph/queue-schedule.schema.json")
        self.assertLess(by_pass["scene-depth-prepass"]["slot"], by_pass["scene-color-pass"]["slot"])
        self.assertLess(by_pass["scene-color-pass"]["slot"], by_pass["stats-prepare"]["slot"])
        self.assertLess(by_pass["stats-prepare"]["slot"], by_pass["present-composite"]["slot"])
        self.assertTrue(by_pass["stats-prepare"]["asyncCandidate"])
        self.assertEqual(by_pass["stats-prepare"]["effectiveFallbackQueue"], "graphics")
        self.assertTrue(schedule["policy"]["webgpuMayCollapseToFallback"])

    def test_queue_schedule_docs_include_async_policy(self) -> None:
        text = (ROOT / "docs" / "render-graph" / "bootstrap-queue-schedule.md").read_text(encoding="utf-8")

        self.assertIn("WebGPU may collapse to fallback", text)
        self.assertIn("stats-prepare", text)
        self.assertIn("async-eligibility-declared", text)

    def test_async_capability_policy_is_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-capability-policy.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-capability-policy.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-capability-policy.md").read_text(encoding="utf-8")

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-capability-policy-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-capability-policy.schema.json")
        self.assertEqual(report["policy"]["defaultMode"], "fallback-until-measured")
        self.assertTrue(report["policy"]["truthTableRequired"])
        self.assertTrue(report["policy"]["measurementRequiredBeforeAsyncDefault"])
        self.assertEqual({backend["id"] for backend in report["backends"]}, {"vulkan", "dx12", "webgpu"})
        webgpu = next(backend for backend in report["backends"] if backend["id"] == "webgpu")
        self.assertEqual(webgpu["asyncCapability"], "fallback-only")
        self.assertEqual(report["asyncCandidates"][0]["pass"], "stats-prepare")
        self.assertEqual(report["asyncCandidates"][0]["fallbackQueue"], "graphics")
        self.assertIn("fallback-until-measured", doc)
        self.assertIn("stats-prepare", doc)

    def test_async_capability_policy_validation_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_capability_policy import validate_source_policy

        source = json.loads((ROOT / "data" / "render-graph" / "async-capability-policy.json").read_text(encoding="utf-8"))
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_policy(source, {"bootstrap-render-graph"})

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_capability_policy_validation_rejects_unmeasured_default(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_capability_policy import validate_source_policy

        source = json.loads((ROOT / "data" / "render-graph" / "async-capability-policy.json").read_text(encoding="utf-8"))
        source["policy"]["measurementRequiredBeforeAsyncDefault"] = False

        errors = validate_source_policy(source, {"bootstrap-render-graph"})

        self.assertIn("asyncCapabilityPolicySource.policy.measurementRequiredBeforeAsyncDefault must be true", errors)

    def test_async_measured_defaults_are_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-measured-defaults.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-measured-defaults.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-measured-defaults.md").read_text(encoding="utf-8")

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-measured-defaults-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-measured-defaults.schema.json")
        self.assertTrue(report["evidenceRequired"]["deviceTruthTable"])
        self.assertTrue(report["evidenceRequired"]["gpuTiming"])
        self.assertTrue(report["evidenceRequired"]["cpuTiming"])
        self.assertFalse(report["defaultDecision"]["asyncEnabledByDefault"])
        self.assertEqual(report["candidateDefaults"][0]["pass"], "stats-prepare")
        self.assertEqual(report["candidateDefaults"][0]["fallbackQueue"], "graphics")
        self.assertFalse(report["candidateDefaults"][0]["asyncEnabledByDefault"])
        self.assertIn("future-ci-matrix", doc)
        self.assertIn("stats-prepare", doc)

    def test_async_measured_defaults_validation_rejects_enabled_default(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measured_defaults import validate_source_defaults

        source = json.loads((ROOT / "data" / "render-graph" / "async-measured-defaults.json").read_text(encoding="utf-8"))
        source["defaultDecision"]["asyncEnabledByDefault"] = True

        errors = validate_source_defaults(source, {"bootstrap-render-graph"})

        self.assertIn("asyncMeasuredDefaultsSource.defaultDecision.asyncEnabledByDefault must be false", errors)

    def test_async_measured_defaults_validation_rejects_missing_evidence(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measured_defaults import validate_source_defaults

        source = json.loads((ROOT / "data" / "render-graph" / "async-measured-defaults.json").read_text(encoding="utf-8"))
        source["evidenceRequired"]["gpuTiming"] = False

        errors = validate_source_defaults(source, {"bootstrap-render-graph"})

        self.assertIn("asyncMeasuredDefaultsSource.evidenceRequired.gpuTiming must be true", errors)

    def test_async_backend_plan_adapters_are_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-backend-plan-adapters.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-backend-plan-adapters.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-backend-plan-adapters.md").read_text(encoding="utf-8")

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-backend-plan-adapters-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-backend-plan-adapters.schema.json")
        self.assertTrue(report["adapterPolicy"]["sharedPlanRequired"])
        self.assertTrue(report["adapterPolicy"]["fallbackExecutionRequired"])
        self.assertFalse(report["adapterPolicy"]["backendAsyncExecutionEnabled"])
        self.assertEqual({adapter["backend"] for adapter in report["backendAdapters"]}, {"vulkan", "dx12", "webgpu"})
        for adapter in report["backendAdapters"]:
            self.assertEqual(adapter["requestedQueue"], "compute")
            self.assertEqual(adapter["executionQueue"], "graphics")
            self.assertEqual(adapter["fallbackQueue"], "graphics")
            self.assertEqual(adapter["mode"], "fallback")
            self.assertFalse(adapter["asyncEnabled"])
            self.assertTrue(adapter["sharedPlanCompatible"])
            self.assertTrue(adapter["fallbackCompatible"])
            self.assertEqual(adapter["candidatePlans"][0]["pass"], "stats-prepare")
            self.assertEqual(adapter["candidatePlans"][0]["requestedQueue"], "compute")
            self.assertEqual(adapter["candidatePlans"][0]["executionQueue"], "graphics")
        webgpu = next(adapter for adapter in report["backendAdapters"] if adapter["backend"] == "webgpu")
        self.assertEqual(webgpu["asyncCapability"], "fallback-only")
        self.assertIn("vulkan-single-queue-fallback", doc)
        self.assertIn("webgpu-single-queue-fallback", doc)
        self.assertIn("stats-prepare", doc)

    def test_async_backend_plan_adapters_validation_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_backend_plan_adapters import validate_source_adapters

        source = json.loads((ROOT / "data" / "render-graph" / "async-backend-plan-adapters.json").read_text(encoding="utf-8"))
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_adapters(source, {"bootstrap-render-graph"})

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_backend_plan_adapters_validation_rejects_backend_async_enablement(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_backend_plan_adapters import validate_source_adapters

        source = json.loads((ROOT / "data" / "render-graph" / "async-backend-plan-adapters.json").read_text(encoding="utf-8"))
        source["adapterPolicy"]["backendAsyncExecutionEnabled"] = True

        errors = validate_source_adapters(source, {"bootstrap-render-graph"})

        self.assertIn("asyncBackendPlanAdaptersSource.adapterPolicy.backendAsyncExecutionEnabled must be false", errors)

    def test_async_backend_plan_adapters_validation_rejects_non_graphics_execution(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_backend_plan_adapters import validate_source_adapters

        source = json.loads((ROOT / "data" / "render-graph" / "async-backend-plan-adapters.json").read_text(encoding="utf-8"))
        source["backends"][0]["requiredExecutionQueue"] = "compute"

        errors = validate_source_adapters(source, {"bootstrap-render-graph"})

        self.assertIn(
            f"asyncBackendPlanAdaptersSource.backends.{source['backends'][0]['id']}.requiredExecutionQueue must be graphics",
            errors,
        )

    def test_async_device_truth_table_is_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.md").read_text(encoding="utf-8")

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-device-truth-table-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-device-truth-table.schema.json")
        self.assertTrue(report["truthTablePolicy"]["measurementRequiredBeforeAsyncDefault"])
        self.assertTrue(report["truthTablePolicy"]["allowUnknownDevices"])
        self.assertEqual(report["truthTablePolicy"]["unknownDeviceMode"], "fallback")
        self.assertFalse(report["truthTablePolicy"]["backendAsyncExecutionEnabled"])
        self.assertEqual(report["measuredDeviceCount"], 0)
        self.assertFalse(report["asyncDefaultAllowed"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        for row in report["backendRows"]:
            self.assertTrue(row["truthTableRequired"])
            self.assertEqual(row["measuredDeviceCount"], 0)
            self.assertEqual(row["unknownDeviceMode"], "fallback")
            self.assertFalse(row["asyncDefaultAllowed"])
            self.assertTrue(row["fallbackCompatible"])
        webgpu = next(row for row in report["backendRows"] if row["backend"] == "webgpu")
        self.assertEqual(webgpu["asyncCapability"], "fallback-only")
        self.assertIn("device-identity", report["requiredEvidence"])
        self.assertIn("gpu-timing", report["requiredEvidence"])
        self.assertIn("Bootstrap Async Device Truth Table", doc)
        self.assertIn("Measured device count: `0`", doc)

    def test_async_device_truth_table_validation_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_device_truth_table_validation_rejects_async_enablement(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        source["truthTablePolicy"]["backendAsyncExecutionEnabled"] = True

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertIn("asyncDeviceTruthTableSource.truthTablePolicy.backendAsyncExecutionEnabled must be false", errors)

    def test_async_device_truth_table_validation_rejects_missing_evidence(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        source["requiredEvidence"] = [item for item in source["requiredEvidence"] if item != "gpu-timing"]

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertTrue(any("requiredEvidence missing: gpu-timing" in error for error in errors))

    def test_async_device_truth_table_measured_device_fixture_stays_fallback_only(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import generated_truth_tables
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])

        truth_tables = generated_truth_tables(
            data,
            ROOT / "tests" / "fixtures" / "render-graph" / "async-device-truth-table-measured-devices.json",
        )
        report = truth_tables["bootstrap-render-graph"]

        self.assertEqual(report["measuredDeviceCount"], 3)
        self.assertFalse(report["asyncDefaultAllowed"])
        self.assertEqual(
            {row["backend"]: row["measuredDeviceCount"] for row in report["backendRows"]},
            {"vulkan": 1, "dx12": 1, "webgpu": 1},
        )
        for row in report["backendRows"]:
            self.assertEqual(row["unknownDeviceMode"], "fallback")
            self.assertFalse(row["asyncDefaultAllowed"])
            self.assertTrue(row["fallbackCompatible"])

    def test_async_device_truth_table_measured_device_rejects_missing_timing_evidence(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads(
            (ROOT / "tests" / "fixtures" / "render-graph" / "async-device-truth-table-measured-devices.json").read_text(
                encoding="utf-8"
            )
        )
        del source["backends"][0]["measuredDevices"][0]["gpuTiming"]

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertIn("asyncDeviceTruthTableSource.backends[0].measuredDevices[0] missing required property gpuTiming", errors)

    def test_async_device_truth_table_measured_device_rejects_async_default_enablement(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads(
            (ROOT / "tests" / "fixtures" / "render-graph" / "async-device-truth-table-measured-devices.json").read_text(
                encoding="utf-8"
            )
        )
        source["backends"][0]["measuredDevices"][0]["asyncDefaultAllowed"] = True

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertTrue(any("asyncDefaultAllowed must be false" in error for error in errors))

    def test_async_device_truth_table_measured_device_rejects_duplicate_device_rows(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_truth_table import validate_source_truth_table

        source = json.loads(
            (ROOT / "tests" / "fixtures" / "render-graph" / "async-device-truth-table-measured-devices.json").read_text(
                encoding="utf-8"
            )
        )
        source["backends"][0]["measuredDevices"].append(source["backends"][0]["measuredDevices"][0])

        errors = validate_source_truth_table(source, {"bootstrap-render-graph"})

        self.assertTrue(any("duplicates a measured device row" in error for error in errors))

    def test_async_device_identity_capture_is_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-device-identity-capture.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.md").read_text(encoding="utf-8")
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-device-identity-capture-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-device-identity-capture.schema.json")
        self.assertEqual(report["sourceCapturePlan"], "data/render-graph/async-device-identity-capture.json")
        self.assertEqual(report["sourceTruthTable"], truth_table["sourceTruthTable"])
        self.assertEqual(set(report["requiredTruthTableEvidence"]), set(truth_table["requiredEvidence"]))
        self.assertEqual(set(report["capturedEvidence"]), {"device-identity", "driver-version", "queue-family-topology"})
        self.assertEqual(set(report["deferredEvidence"]), {"gpu-timing", "cpu-timing", "regression-window"})
        self.assertTrue(report["capturePolicy"]["dryRunOnly"])
        self.assertFalse(report["capturePolicy"]["backendAsyncExecutionEnabled"])
        self.assertFalse(report["capturePolicy"]["writesTruthTableRows"])
        self.assertEqual(report["captureRowCount"], 3)
        self.assertEqual(report["outputRowReadyCount"], 0)
        self.assertFalse(report["asyncDefaultAllowed"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        for row in report["backendRows"]:
            self.assertEqual(row["captureMode"], "dry-run")
            self.assertFalse(row["outputRowReady"])
            self.assertFalse(row["asyncDefaultAllowed"])
        self.assertIn("Bootstrap Async Device Identity Capture", doc)
        self.assertIn("Writes truth-table rows: `False`", doc)

    def test_async_device_identity_capture_validation_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_identity_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-identity-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_device_identity_capture_validation_rejects_async_enablement(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_identity_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-identity-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        source["capturePolicy"]["backendAsyncExecutionEnabled"] = True
        source["backends"][0]["asyncDefaultAllowed"] = True

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table)

        self.assertIn("asyncDeviceIdentityCaptureSource.capturePolicy.backendAsyncExecutionEnabled must be false", errors)
        self.assertIn("asyncDeviceIdentityCaptureSource.backends.vulkan.asyncDefaultAllowed must be false", errors)

    def test_async_device_identity_capture_validation_rejects_row_ready(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_identity_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-identity-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        source["backends"][0]["outputRowReady"] = True

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table)

        self.assertIn("asyncDeviceIdentityCaptureSource.backends.vulkan.outputRowReady must be false", errors)

    def test_async_device_identity_capture_validation_rejects_evidence_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_device_identity_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-device-identity-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        source["deferredEvidence"] = [item for item in source["deferredEvidence"] if item != "gpu-timing"]

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table)

        self.assertIn("asyncDeviceIdentityCaptureSource.deferredEvidence must be gpu-timing, cpu-timing, regression-window", errors)
        self.assertIn("asyncDeviceIdentityCaptureSource captured plus deferred evidence must cover required truth-table evidence", errors)

    def test_async_timing_evidence_capture_is_schema_backed(self) -> None:
        source = json.loads((ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.md").read_text(encoding="utf-8")
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        identity_capture = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))

        self.assertEqual(source["$schema"], "../../schemas/render-graph/async-timing-evidence-capture-source.schema.json")
        self.assertEqual(report["$schema"], "schemas/render-graph/async-timing-evidence-capture.schema.json")
        self.assertEqual(report["sourceCapturePlan"], "data/render-graph/async-timing-evidence-capture.json")
        self.assertEqual(report["sourceTruthTable"], truth_table["sourceTruthTable"])
        self.assertEqual(report["sourceIdentityCapture"], identity_capture["sourceCapturePlan"])
        self.assertEqual(set(report["requiredTruthTableEvidence"]), set(truth_table["requiredEvidence"]))
        self.assertEqual(set(report["prerequisiteEvidence"]), set(identity_capture["capturedEvidence"]))
        self.assertEqual(set(report["capturedEvidence"]), {"gpu-timing", "cpu-timing", "regression-window"})
        self.assertTrue(report["capturePolicy"]["dryRunOnly"])
        self.assertFalse(report["capturePolicy"]["backendAsyncExecutionEnabled"])
        self.assertFalse(report["capturePolicy"]["measurementExecutionEnabled"])
        self.assertFalse(report["capturePolicy"]["writesTruthTableRows"])
        self.assertEqual(report["captureRowCount"], 3)
        self.assertEqual(report["measurementOutputReadyCount"], 0)
        self.assertEqual(report["outputRowReadyCount"], 0)
        self.assertFalse(report["asyncDefaultAllowed"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        for row in report["backendRows"]:
            self.assertEqual(row["captureMode"], "dry-run")
            self.assertFalse(row["measurementOutputReady"])
            self.assertFalse(row["outputRowReady"])
            self.assertFalse(row["asyncDefaultAllowed"])
        self.assertIn("Bootstrap Async Timing Evidence Capture", doc)
        self.assertIn("Measurement execution enabled: `False`", doc)

    def test_async_timing_evidence_capture_validation_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_timing_evidence_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        identity_capture = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table, identity_capture)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_timing_evidence_capture_validation_rejects_measurement_execution(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_timing_evidence_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        identity_capture = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))
        source["capturePolicy"]["measurementExecutionEnabled"] = True
        source["backends"][0]["measurementOutputReady"] = True

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table, identity_capture)

        self.assertIn("asyncTimingEvidenceCaptureSource.capturePolicy.measurementExecutionEnabled must be false", errors)
        self.assertIn("asyncTimingEvidenceCaptureSource.backends.vulkan.measurementOutputReady must be false", errors)

    def test_async_timing_evidence_capture_validation_rejects_row_ready(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_timing_evidence_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        identity_capture = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))
        source["backends"][0]["outputRowReady"] = True
        source["backends"][0]["asyncDefaultAllowed"] = True

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table, identity_capture)

        self.assertIn("asyncTimingEvidenceCaptureSource.backends.vulkan.outputRowReady must be false", errors)
        self.assertIn("asyncTimingEvidenceCaptureSource.backends.vulkan.asyncDefaultAllowed must be false", errors)

    def test_async_timing_evidence_capture_validation_rejects_evidence_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_timing_evidence_capture import validate_source_capture_plan

        source = json.loads((ROOT / "data" / "render-graph" / "async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-truth-table.json").read_text(encoding="utf-8"))
        identity_capture = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-device-identity-capture.json").read_text(encoding="utf-8"))
        source["capturedEvidence"] = [item for item in source["capturedEvidence"] if item != "gpu-timing"]

        errors = validate_source_capture_plan(source, {"bootstrap-render-graph"}, truth_table, identity_capture)

        self.assertIn("asyncTimingEvidenceCaptureSource.capturedEvidence must be gpu-timing, cpu-timing, regression-window", errors)
        self.assertIn("asyncTimingEvidenceCaptureSource prerequisite plus captured evidence must cover required truth-table evidence", errors)

    def test_resource_binding_architecture_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_resource_binding_architecture_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8")
        )
        doc = (ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/resource-binding-architecture-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-2-resource-binding-architecture")
        self.assertEqual(report["roadmap"]["feature"], "feature-bindless-bounded-fallback")
        self.assertFalse(report["policy"]["runtimeBindingBehaviorChanged"])
        self.assertFalse(report["policy"]["unboundedBindlessAllowed"])
        self.assertTrue(report["policy"]["boundedFallbackRequired"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["webgpuCompatible"] for row in report["backendRows"]))
        self.assertTrue(all(row["requiresBoundedFallback"] for row in report["backendRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendRows"]))
        self.assertIn("Resource Binding Architecture Inventory", doc)
        self.assertIn("Unbounded bindless allowed: `False`", doc)

    def test_resource_binding_architecture_inventory_rejects_missing_webgpu(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_architecture_inventory import validate_source_inventory

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]
        errors = validate_source_inventory(source)
        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_resource_binding_architecture_inventory_rejects_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_architecture_inventory import validate_source_inventory

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["backends"][0]["runtimeImplementationReady"] = True
        source["policy"]["runtimeBindingBehaviorChanged"] = True
        errors = validate_source_inventory(source)
        self.assertIn("resourceBindingArchitectureInventorySource.policy.runtimeBindingBehaviorChanged must be false", errors)
        self.assertIn(
            "resourceBindingArchitectureInventorySource.backends.vulkan.runtimeImplementationReady must be false",
            errors,
        )

    def test_pipeline_shader_architecture_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_pipeline_shader_architecture_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["pipelineClasses"], 2)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyVariantFamilies"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "pipeline-shader-architecture-inventory.json").read_text(encoding="utf-8")
        )
        doc = (ROOT / "docs" / "render-graph" / "pipeline-shader-architecture-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/pipeline-shader-architecture-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-3-pipeline-shader-architecture")
        self.assertFalse(report["policy"]["runtimePipelineBehaviorChanged"])
        self.assertTrue(report["policy"]["shaderInterfaceReflectionRequired"])
        self.assertTrue(report["policy"]["pipelineCacheHashRequired"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["webgpuCompatible"] for row in report["backendRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["variantFamilies"]))
        self.assertIn("Pipeline Shader Architecture Inventory", doc)
        self.assertIn("Runtime pipeline behavior changed: `False`", doc)

    def test_pipeline_shader_architecture_inventory_rejects_missing_webgpu(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_shader_architecture_inventory import validate_source_inventory

        source = json.loads(
            (ROOT / "data" / "render-graph" / "pipeline-shader-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["backends"] = [backend for backend in source["backends"] if backend["id"] != "webgpu"]
        errors = validate_source_inventory(source)
        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_pipeline_shader_architecture_inventory_rejects_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_shader_architecture_inventory import validate_source_inventory

        source = json.loads(
            (ROOT / "data" / "render-graph" / "pipeline-shader-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["policy"]["runtimePipelineBehaviorChanged"] = True
        source["backends"][0]["runtimeImplementationReady"] = True
        source["variantFamilies"][0]["runtimeImplementationReady"] = True
        errors = validate_source_inventory(source)
        self.assertIn("pipelineShaderArchitectureInventorySource.policy.runtimePipelineBehaviorChanged must be false", errors)
        self.assertIn(
            "pipelineShaderArchitectureInventorySource.backends.vulkan.runtimeImplementationReady must be false",
            errors,
        )
        self.assertIn(
            "pipelineShaderArchitectureInventorySource.variantFamilies.scene-lit.runtimeImplementationReady must be false",
            errors,
        )

    def test_commercial_visual_baseline_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_commercial_visual_baseline_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["featureGroups"], 6)
        self.assertEqual(result["visualCategories"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadyFeatureGroups"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["webgpuCompatibleFeatureGroups"], 6)
        report = json.loads((ROOT / "docs" / "render-graph" / "commercial-visual-baseline-inventory.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "commercial-visual-baseline-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/commercial-visual-baseline-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-4-commercial-visual-baseline")
        self.assertFalse(report["policy"]["runtimeVisualBehaviorChanged"])
        self.assertFalse(report["policy"]["researchOnlyFeaturesAllowed"])
        self.assertTrue(report["policy"]["webgpuProductBaselineRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["webgpuCompatible"] for row in report["featureGroups"]))
        self.assertTrue(all(row["broadHardwareReady"] for row in report["featureGroups"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["featureGroups"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendParityRows"]))
        self.assertIn("Commercial Visual Baseline Inventory", doc)
        self.assertIn("Runtime visual behavior changed: `False`", doc)

    def test_commercial_visual_baseline_inventory_rejects_runtime_ready_or_research_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_commercial_visual_baseline_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "commercial-visual-baseline-inventory.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVisualBehaviorChanged"] = True
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["featureGroups"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("commercialVisualBaselineInventorySource.policy.runtimeVisualBehaviorChanged must be false", errors)
        self.assertIn("commercialVisualBaselineInventorySource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("commercialVisualBaselineInventorySource.featureGroups.pbr-materials.runtimeImplementationReady must be false", errors)
        self.assertIn("commercialVisualBaselineInventorySource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_commercial_visual_baseline_inventory_rejects_non_webgpu_or_missing_golden_category(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_commercial_visual_baseline_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "commercial-visual-baseline-inventory.json").read_text(encoding="utf-8"))
        source["featureGroups"][0]["webgpuCompatible"] = False
        source["visualCategories"][0]["goldenTestRequired"] = False
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        errors = validate_source(source)
        self.assertIn("commercialVisualBaselineInventorySource.featureGroups.pbr-materials.webgpuCompatible must be true", errors)
        self.assertIn("commercialVisualBaselineInventorySource.visualCategories.materials.goldenTestRequired must be true", errors)
        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_visual_golden_scenario_manifest_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_visual_golden_scenario_manifest.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["goldenScenarios"], 5)
        self.assertEqual(result["visualCategoriesCovered"], 5)
        self.assertEqual(result["backendCoverageRows"], 3)
        self.assertEqual(result["runtimeReadyScenarios"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "visual-golden-scenario-manifest.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "visual-golden-scenario-manifest.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/visual-golden-scenario-manifest.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/commercial-visual-baseline-inventory.json")
        self.assertFalse(report["policy"]["runtimeVisualBehaviorChanged"])
        self.assertTrue(report["policy"]["webgpuParityRequired"])
        self.assertEqual({row["backend"] for row in report["backendCoverageRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertEqual({row["visualCategory"] for row in report["goldenScenarios"]}, {"materials", "lighting", "shadows", "hdr-post", "golden-tests"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["goldenScenarios"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendCoverageRows"]))
        self.assertIn("Visual Golden Scenario Manifest", doc)
        self.assertIn("Runtime visual behavior changed: `False`", doc)

    def test_visual_golden_scenario_manifest_rejects_missing_category_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visual_golden_scenario_manifest import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "visual-golden-scenario-manifest.json").read_text(encoding="utf-8"))
        source["goldenScenarios"] = [row for row in source["goldenScenarios"] if row["visualCategory"] != "materials"]
        errors = validate_dependencies(source)
        self.assertIn("visualGoldenScenarioManifestSource.goldenScenarios missing visual categories: materials", errors)

    def test_visual_golden_scenario_manifest_rejects_runtime_ready_or_backend_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visual_golden_scenario_manifest import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visual-golden-scenario-manifest.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVisualBehaviorChanged"] = True
        source["tolerancePolicy"]["runtimeImplementationReady"] = True
        source["goldenScenarios"][0]["requiredBackends"] = ["vulkan", "dx12"]
        source["goldenScenarios"][0]["runtimeImplementationReady"] = True
        source["backendCoverageRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("visualGoldenScenarioManifestSource.policy.runtimeVisualBehaviorChanged must be false", errors)
        self.assertIn("visualGoldenScenarioManifestSource.tolerancePolicy.runtimeImplementationReady must be false", errors)
        self.assertIn("visualGoldenScenarioManifestSource.goldenScenarios.golden-materials-baseline.requiredBackends must cover dx12, vulkan, webgpu exactly", errors)
        self.assertIn("visualGoldenScenarioManifestSource.goldenScenarios.golden-materials-baseline.runtimeImplementationReady must be false", errors)
        self.assertIn("visualGoldenScenarioManifestSource.backendCoverageRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_visual_backend_parity_matrix_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_visual_backend_parity_matrix.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backendRows"], 3)
        self.assertEqual(result["categoryParityRows"], 5)
        self.assertEqual(result["goldenScenariosCovered"], 5)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyCategories"], 0)
        self.assertEqual(result["webgpuCategoryCoverageRows"], 5)
        report = json.loads((ROOT / "docs" / "render-graph" / "visual-backend-parity-matrix.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "visual-backend-parity-matrix.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/visual-backend-parity-matrix.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/commercial-visual-baseline-inventory.json")
        self.assertEqual(report["goldenScenarioManifest"], "docs/render-graph/visual-golden-scenario-manifest.json")
        self.assertFalse(report["policy"]["runtimeVisualBehaviorChanged"])
        self.assertTrue(report["policy"]["backendParityEvidenceRequired"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertEqual({row["visualCategory"] for row in report["categoryParityRows"]}, {"materials", "lighting", "shadows", "hdr-post", "golden-tests"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["categoryParityRows"]))
        self.assertIn("Visual Backend Parity Matrix", doc)
        self.assertIn("Runtime visual behavior changed: `False`", doc)

    def test_visual_backend_parity_matrix_rejects_runtime_ready_or_backend_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visual_backend_parity_matrix import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visual-backend-parity-matrix.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVisualBehaviorChanged"] = True
        source["backendRows"] = [row for row in source["backendRows"] if row["backend"] != "webgpu"]
        source["categoryParityRows"][0]["requiredBackends"] = ["vulkan", "dx12"]
        source["categoryParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("visualBackendParityMatrixSource.policy.runtimeVisualBehaviorChanged must be false", errors)
        self.assertTrue(any("backendRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("visualBackendParityMatrixSource.categoryParityRows.materials.requiredBackends must cover dx12, vulkan, webgpu exactly", errors)
        self.assertIn("visualBackendParityMatrixSource.categoryParityRows.materials.runtimeImplementationReady must be false", errors)

    def test_visual_backend_parity_matrix_rejects_missing_dependency_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visual_backend_parity_matrix import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "visual-backend-parity-matrix.json").read_text(encoding="utf-8"))
        source["categoryParityRows"] = [row for row in source["categoryParityRows"] if row["visualCategory"] != "materials"]
        source["backendRows"][0]["requiredGoldenScenarios"] = [scenario for scenario in source["backendRows"][0]["requiredGoldenScenarios"] if scenario != "golden-materials-baseline"]
        errors = validate_dependencies(source)
        self.assertTrue(any("categoryParityRows must cover visual categories exactly" in error for error in errors))
        self.assertIn("visualBackendParityMatrixSource.backendRows.vulkan.requiredGoldenScenarios must cover planned golden scenarios exactly", errors)

    def test_content_pipeline_foundation_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_content_pipeline_foundation_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["sourceAssetCategories"], 5)
        self.assertEqual(result["derivedAssetCategories"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadySourceCategories"], 0)
        self.assertEqual(result["runtimeReadyDerivedCategories"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["hashRequiredDerivedCategories"], 5)
        report = json.loads((ROOT / "docs" / "render-graph" / "content-pipeline-foundation-inventory.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "content-pipeline-foundation-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/content-pipeline-foundation-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-5-content-pipeline-foundation")
        self.assertFalse(report["policy"]["runtimeAssetLoadingBehaviorChanged"])
        self.assertTrue(report["policy"]["reproducibleAssetBuildRequired"])
        self.assertTrue(report["policy"]["assetReportSchemaRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["sourceAssetCategories"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["derivedAssetCategories"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendParityRows"]))
        self.assertIn("Content Pipeline Foundation Inventory", doc)
        self.assertIn("Runtime asset loading behavior changed: `False`", doc)

    def test_content_pipeline_foundation_inventory_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_content_pipeline_foundation_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "content-pipeline-foundation-inventory.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeAssetLoadingBehaviorChanged"] = True
        source["policy"]["reproducibleAssetBuildRequired"] = False
        source["sourceAssetCategories"][0]["runtimeImplementationReady"] = True
        source["derivedAssetCategories"][0]["hashRequired"] = False
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("contentPipelineFoundationInventorySource.policy.runtimeAssetLoadingBehaviorChanged must be false", errors)
        self.assertIn("contentPipelineFoundationInventorySource.policy.reproducibleAssetBuildRequired must be true", errors)
        self.assertIn("contentPipelineFoundationInventorySource.sourceAssetCategories.gltf-scene.runtimeImplementationReady must be false", errors)
        self.assertIn("contentPipelineFoundationInventorySource.derivedAssetCategories.runtime-scene-manifest.hashRequired must be true", errors)
        self.assertIn("contentPipelineFoundationInventorySource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_content_pipeline_foundation_inventory_rejects_missing_backend_or_source_link(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_content_pipeline_foundation_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "content-pipeline-foundation-inventory.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["derivedAssetCategories"][0]["sourceCategories"] = ["missing-source"]
        errors = validate_source(source)
        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn(
            "contentPipelineFoundationInventorySource.derivedAssetCategories.runtime-scene-manifest references unknown source categories: missing-source",
            errors,
        )

    def test_visibility_gpu_work_submission_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_visibility_gpu_work_submission_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["visibilityCategories"], 5)
        self.assertEqual(result["submissionWorkItems"], 5)
        self.assertEqual(result["telemetryRows"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadyVisibilityCategories"], 0)
        self.assertEqual(result["runtimeReadySubmissionWorkItems"], 0)
        self.assertEqual(result["runtimeReadyTelemetryRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json").read_text(encoding="utf-8")
        )
        doc = (ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/visibility-gpu-work-submission-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-6-visibility-gpu-work-submission")
        self.assertFalse(report["policy"]["runtimeVisibilityBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeSubmissionBehaviorChanged"])
        self.assertTrue(report["policy"]["gpuWorkTelemetryRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["visibilityCategories"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["submissionWorkItems"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["telemetryRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendParityRows"]))
        self.assertIn("Visibility and GPU Work Submission Inventory", doc)
        self.assertIn("Runtime visibility behavior changed: `False`", doc)

    def test_visibility_gpu_work_submission_inventory_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visibility_gpu_work_submission_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visibility-gpu-work-submission-inventory.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVisibilityBehaviorChanged"] = True
        source["policy"]["gpuWorkTelemetryRequired"] = False
        source["visibilityCategories"][0]["runtimeImplementationReady"] = True
        source["submissionWorkItems"][0]["telemetryRequired"] = False
        source["telemetryRows"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("visibilityGpuWorkSubmissionInventorySource.policy.runtimeVisibilityBehaviorChanged must be false", errors)
        self.assertIn("visibilityGpuWorkSubmissionInventorySource.policy.gpuWorkTelemetryRequired must be true", errors)
        self.assertIn(
            "visibilityGpuWorkSubmissionInventorySource.visibilityCategories.camera-frustum-culling.runtimeImplementationReady must be false",
            errors,
        )
        self.assertIn("visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.draw-batch-building.telemetryRequired must be true", errors)
        self.assertIn("visibilityGpuWorkSubmissionInventorySource.telemetryRows.cpu-cull-time.runtimeImplementationReady must be false", errors)
        self.assertIn("visibilityGpuWorkSubmissionInventorySource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_visibility_gpu_work_submission_inventory_rejects_missing_backend_or_visibility_link(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visibility_gpu_work_submission_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visibility-gpu-work-submission-inventory.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["submissionWorkItems"][0]["visibilityCategory"] = "missing-visibility-category"
        errors = validate_source(source)
        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn(
            "visibilityGpuWorkSubmissionInventorySource.submissionWorkItems.draw-batch-building references unknown visibility category",
            errors,
        )

    def test_visibility_correctness_fixtures_are_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_visibility_correctness_fixtures.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["fixtureRows"], 5)
        self.assertEqual(result["visibilityCategoriesCovered"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["deterministicFixtureRows"], 5)
        self.assertEqual(result["runtimeReadyFixtureRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "visibility-correctness-fixtures.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "visibility-correctness-fixtures.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/visibility-correctness-fixtures.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/visibility-gpu-work-submission-inventory.json")
        self.assertFalse(report["policy"]["runtimeVisibilityBehaviorChanged"])
        self.assertFalse(report["policy"]["fixturesAreRuntimeAuthoritative"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["fixtureRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendParityRows"]))
        self.assertIn("Visibility Correctness Fixtures", doc)
        self.assertIn("Fixtures are runtime authoritative: `False`", doc)

    def test_visibility_correctness_fixtures_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visibility_correctness_fixtures import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visibility-correctness-fixtures.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVisibilityBehaviorChanged"] = True
        source["policy"]["fixturesAreRuntimeAuthoritative"] = True
        source["fixtureRows"][0]["deterministic"] = False
        source["fixtureRows"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("visibilityCorrectnessFixturesSource.policy.runtimeVisibilityBehaviorChanged must be false", errors)
        self.assertIn("visibilityCorrectnessFixturesSource.policy.fixturesAreRuntimeAuthoritative must be false", errors)
        self.assertIn("visibilityCorrectnessFixturesSource.fixtureRows.frustum-basic-visible-hidden.deterministic must be true", errors)
        self.assertIn("visibilityCorrectnessFixturesSource.fixtureRows.frustum-basic-visible-hidden.runtimeImplementationReady must be false", errors)
        self.assertIn("visibilityCorrectnessFixturesSource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_visibility_correctness_fixtures_rejects_missing_backend_or_category_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_visibility_correctness_fixtures import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "visibility-correctness-fixtures.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["fixtureRows"] = [row for row in source["fixtureRows"] if row["visibilityCategory"] != "lod-selection-policy"]
        errors = [*validate_source(source), *validate_dependencies(source, inventory)]
        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertTrue(any("fixtureRows must cover visibility categories exactly" in error for error in errors))

    def test_gpu_work_telemetry_manifest_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_gpu_work_telemetry_manifest.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["telemetryMetricRows"], 5)
        self.assertEqual(result["inventoryTelemetryRowsCovered"], 5)
        self.assertEqual(result["backendTelemetryRows"], 3)
        self.assertEqual(result["fallbackMetricRows"], 5)
        self.assertEqual(result["fallbackBackendRows"], 3)
        self.assertEqual(result["runtimeReadyMetricRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "gpu-work-telemetry-manifest.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "gpu-work-telemetry-manifest.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/gpu-work-telemetry-manifest.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/visibility-gpu-work-submission-inventory.json")
        self.assertFalse(report["policy"]["runtimeTelemetryBehaviorChanged"])
        self.assertFalse(report["policy"]["telemetryRowsAreRuntimeAuthoritative"])
        self.assertEqual({row["backend"] for row in report["backendTelemetryRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["telemetryMetricRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendTelemetryRows"]))
        self.assertIn("GPU Work Telemetry Manifest", doc)
        self.assertIn("Telemetry rows are runtime authoritative: `False`", doc)

    def test_gpu_work_telemetry_manifest_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_gpu_work_telemetry_manifest import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "gpu-work-telemetry-manifest.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeTelemetryBehaviorChanged"] = True
        source["policy"]["telemetryRowsAreRuntimeAuthoritative"] = True
        source["policy"]["cpuTimingRequired"] = False
        source["telemetryMetricRows"][0]["runtimeImplementationReady"] = True
        source["backendTelemetryRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("gpuWorkTelemetryManifestSource.policy.runtimeTelemetryBehaviorChanged must be false", errors)
        self.assertIn("gpuWorkTelemetryManifestSource.policy.telemetryRowsAreRuntimeAuthoritative must be false", errors)
        self.assertIn("gpuWorkTelemetryManifestSource.policy.cpuTimingRequired must be true", errors)
        self.assertIn("gpuWorkTelemetryManifestSource.telemetryMetricRows.cpu-cull-time-metric.runtimeImplementationReady must be false", errors)
        self.assertIn("gpuWorkTelemetryManifestSource.backendTelemetryRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_gpu_work_telemetry_manifest_rejects_missing_backend_or_telemetry_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_gpu_work_telemetry_manifest import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "gpu-work-telemetry-manifest.json").read_text(encoding="utf-8"))
        inventory = json.loads((ROOT / "docs" / "render-graph" / "visibility-gpu-work-submission-inventory.json").read_text(encoding="utf-8"))
        source["backendTelemetryRows"] = [row for row in source["backendTelemetryRows"] if row["backend"] != "webgpu"]
        source["telemetryMetricRows"] = [row for row in source["telemetryMetricRows"] if row["inventoryTelemetryRow"] != "gpu-pass-time"]
        errors = [*validate_source(source), *validate_dependencies(source, inventory)]
        self.assertTrue(any("backendTelemetryRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertTrue(any("telemetryMetricRows must cover inventory telemetry rows exactly" in error for error in errors))

    def test_vrs_capability_fallback_policy_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_vrs_capability_fallback_policy.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["capabilityRows"], 5)
        self.assertEqual(result["visualCorrectnessRows"], 5)
        self.assertEqual(result["backendCapabilityRows"], 3)
        self.assertEqual(result["fallbackCapabilityRows"], 5)
        self.assertEqual(result["fallbackBackendRows"], 3)
        self.assertEqual(result["vrsRequiredForCorrectnessRows"], 0)
        self.assertEqual(result["vrsDisabledBaselineRows"], 5)
        self.assertEqual(result["runtimeReadyCapabilityRows"], 0)
        self.assertEqual(result["runtimeReadyVisualCorrectnessRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/vrs-capability-fallback-policy.schema.json")
        self.assertEqual(report["roadmap"]["feature"], "feature-vrs")
        self.assertFalse(report["policy"]["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeVrsBehaviorChanged"])
        self.assertTrue(report["policy"]["vrsOptionalFeatureFlagRequired"])
        self.assertTrue(report["policy"]["visualCorrectnessWithoutVrsRequired"])
        self.assertFalse(report["policy"]["researchOnlyFeaturesAllowed"])
        self.assertEqual({row["backend"] for row in report["backendCapabilityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["vrsRequiredForCorrectness"] for row in report["capabilityRows"]))
        self.assertFalse(any(row["vrsRequiredForCorrectness"] for row in report["visualCorrectnessRows"]))
        self.assertIn("VRS Capability Fallback Policy", doc)
        self.assertIn("Visual correctness without VRS required: `True`", doc)

    def test_vrs_capability_fallback_policy_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vrs_capability_fallback_policy import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vrs-capability-fallback-policy.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeImageQualityBehaviorChanged"] = True
        source["policy"]["runtimeVrsBehaviorChanged"] = True
        source["policy"]["vrsOptionalFeatureFlagRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["capabilityRows"][0]["vrsRequiredForCorrectness"] = True
        source["visualCorrectnessRows"][0]["runtimeImplementationReady"] = True
        source["backendCapabilityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("vrsCapabilityFallbackPolicySource.policy.runtimeImageQualityBehaviorChanged must be false", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.policy.runtimeVrsBehaviorChanged must be false", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.policy.vrsOptionalFeatureFlagRequired must be true", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.capabilityRows.vrs-feature-flag.vrsRequiredForCorrectness must be false", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.visualCorrectnessRows.opaque-geometry-full-rate.runtimeImplementationReady must be false", errors)
        self.assertIn("vrsCapabilityFallbackPolicySource.backendCapabilityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_vrs_capability_fallback_policy_rejects_missing_backend_or_baseline(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vrs_capability_fallback_policy import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vrs-capability-fallback-policy.json").read_text(encoding="utf-8"))
        source["backendCapabilityRows"] = [row for row in source["backendCapabilityRows"] if row["backend"] != "webgpu"]
        source["visualCorrectnessRows"][0]["requiresVrsDisabledBaseline"] = False
        source["backendCapabilityRows"][0]["fallbackWhenUnavailable"] = ""
        errors = validate_source(source)
        self.assertTrue(any("backendCapabilityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn(
            "vrsCapabilityFallbackPolicySource.visualCorrectnessRows.opaque-geometry-full-rate.requiresVrsDisabledBaseline must be true",
            errors,
        )
        self.assertIn("vrsCapabilityFallbackPolicySource.backendCapabilityRows.vulkan.fallbackWhenUnavailable must be non-empty", errors)

    def test_vrs_disabled_visual_correctness_fixtures_are_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_vrs_disabled_visual_correctness_fixtures.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["fixtureRows"], 5)
        self.assertEqual(result["visualCorrectnessRowsCovered"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["deterministicFixtureRows"], 5)
        self.assertEqual(result["vrsDisabledFixtureRows"], 5)
        self.assertEqual(result["fullRateFixtureRows"], 5)
        self.assertEqual(result["fallbackBackendRows"], 3)
        self.assertEqual(result["runtimeReadyFixtureRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/vrs-disabled-visual-correctness-fixtures.schema.json")
        self.assertEqual(report["sourcePolicy"], "docs/render-graph/vrs-capability-fallback-policy.json")
        self.assertFalse(report["policy"]["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeVrsBehaviorChanged"])
        self.assertFalse(report["policy"]["fixturesAreRuntimeAuthoritative"])
        self.assertTrue(all(row["vrsDisabled"] for row in report["fixtureRows"]))
        self.assertTrue(all(row["fullRateShading"] for row in report["fixtureRows"]))
        self.assertTrue(all(row["deterministic"] for row in report["fixtureRows"]))
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertIn("VRS Disabled Visual Correctness Fixtures", doc)
        self.assertIn("VRS-disabled baseline required: `True`", doc)

    def test_vrs_disabled_visual_correctness_fixtures_reject_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vrs_disabled_visual_correctness_fixtures import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeImageQualityBehaviorChanged"] = True
        source["policy"]["runtimeVrsBehaviorChanged"] = True
        source["policy"]["fixturesAreRuntimeAuthoritative"] = True
        source["policy"]["vrsDisabledBaselineRequired"] = False
        source["fixtureRows"][0]["vrsDisabled"] = False
        source["fixtureRows"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.policy.runtimeImageQualityBehaviorChanged must be false", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.policy.runtimeVrsBehaviorChanged must be false", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.policy.fixturesAreRuntimeAuthoritative must be false", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.policy.vrsDisabledBaselineRequired must be true", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.opaque-geometry-edge-baseline.vrsDisabled must be true", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.opaque-geometry-edge-baseline.runtimeImplementationReady must be false", errors)
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_vrs_disabled_visual_correctness_fixtures_reject_missing_backend_or_policy_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vrs_disabled_visual_correctness_fixtures import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vrs-disabled-visual-correctness-fixtures.json").read_text(encoding="utf-8"))
        policy = json.loads((ROOT / "docs" / "render-graph" / "vrs-capability-fallback-policy.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["fixtureRows"] = [row for row in source["fixtureRows"] if row["visualCorrectnessRow"] != "ui-and-text-full-rate"]
        source["fixtureRows"][0]["fullRateShading"] = False
        errors = [*validate_source(source), *validate_dependencies(source, policy)]
        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("vrsDisabledVisualCorrectnessFixturesSource.fixtureRows.opaque-geometry-edge-baseline.fullRateShading must be true", errors)
        self.assertTrue(any("fixtureRows must cover VRS policy visual correctness rows exactly" in error for error in errors))

    def test_feature_vrs_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_feature_vrs_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(result["runtimeVrsBehaviorChanged"])
        self.assertEqual(result["runtimeReadyCapabilityRows"], 0)
        self.assertEqual(result["runtimeReadyVisualCorrectnessRows"], 0)
        self.assertEqual(result["runtimeReadyPolicyBackends"], 0)
        self.assertEqual(result["runtimeReadyFixtureRows"], 0)
        self.assertEqual(result["runtimeReadyFixtureBackends"], 0)
        report = json.loads((ROOT / "build" / "qa" / "feature-vrs-acceptance-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["$schema"], "schemas/qa/feature-vrs-acceptance-report.schema.json")
        self.assertEqual(report["feature"]["id"], "feature-vrs")
        self.assertEqual(report["feature"]["roadmapStatus"], "accepted")
        self.assertTrue(report["feature"]["readyToAccept"])
        self.assertEqual(report["gates"]["vrsCapabilityFallbackPolicy"]["status"], "pass")
        self.assertEqual(report["gates"]["vrsDisabledVisualCorrectnessFixtures"]["status"], "pass")
        self.assertEqual(report["counts"]["capabilityRows"], 5)
        self.assertEqual(report["counts"]["fixtureRows"], 5)
        self.assertEqual(report["counts"]["runtimeReadyPolicyBackends"], 0)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 88)

    def test_feature_vrs_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_vrs_acceptance_report import build_report, validate_report

        report = build_report()
        report["feature"]["runtimeImageQualityBehaviorChanged"] = True
        report["feature"]["runtimeVrsBehaviorChanged"] = True
        report["feature"]["runtimeReadyPolicyBackends"] = 1
        report["feature"]["runtimeReadyFixtureRows"] = 1
        report["gates"]["vrsDisabledVisualCorrectnessFixtures"]["status"] = "fail"
        errors = validate_report(report)

        self.assertIn("featureVrsAcceptanceReport.runtimeImageQualityBehaviorChanged must remain false", errors)
        self.assertIn("featureVrsAcceptanceReport.runtimeVrsBehaviorChanged must remain false", errors)
        self.assertIn("featureVrsAcceptanceReport.runtimeReadyPolicyBackends must remain 0", errors)
        self.assertIn("featureVrsAcceptanceReport.runtimeReadyFixtureRows must remain 0", errors)
        self.assertIn("featureVrsAcceptanceReport.vrsDisabledVisualCorrectnessFixtures must pass", errors)

    def test_feature_vrs_acceptance_report_allows_acceptance_quality_cycle(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph import generate_feature_vrs_acceptance_report as vrs_report

        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            quality_report = temp / "quality-gate-report.json"
            quality_manifest = temp / "quality-gate-run-manifest.json"
            quality_report.write_text(
                json.dumps({
                    "status": "fail",
                    "steps": [{
                        "name": "python tools/render_graph/generate_feature_vrs_acceptance_report.py --check",
                        "status": "fail",
                        "stdoutTail": [
                            "featureVrsAcceptanceReport.qualityGate must pass",
                            "featureVrsAcceptanceReport.reportContract must pass",
                        ],
                    }],
                }),
                encoding="utf-8",
            )
            quality_manifest.write_text(json.dumps({"status": "fail"}), encoding="utf-8")
            original_report = vrs_report.QUALITY_GATE_REPORT
            original_manifest = vrs_report.QUALITY_GATE_MANIFEST
            try:
                vrs_report.QUALITY_GATE_REPORT = quality_report
                vrs_report.QUALITY_GATE_MANIFEST = quality_manifest
                ok, evidence, step_count = vrs_report.quality_gate()
            finally:
                vrs_report.QUALITY_GATE_REPORT = original_report
                vrs_report.QUALITY_GATE_MANIFEST = original_manifest

        self.assertTrue(ok)
        self.assertTrue(
            "VRS feature self-check configured" in evidence
            or "active quality gate run" in evidence
        )
        self.assertGreaterEqual(step_count, 88)

    def test_feature_vrs_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_vrs_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "feature-vrs-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "feature": {
                "readyToAccept": True,
                "runtimeImageQualityBehaviorChanged": False,
                "runtimeVrsBehaviorChanged": False,
                "runtimeReadyCapabilityRows": 0,
                "runtimeReadyVisualCorrectnessRows": 0,
                "runtimeReadyPolicyBackends": 0,
                "runtimeReadyFixtureRows": 0,
                "runtimeReadyFixtureBackends": 0,
            },
            "gates": {"roadmapFeature": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/feature-vrs-acceptance-report.json",
                "markdown": "build/qa/feature-vrs-acceptance-report.md",
                "readyToAccept": True,
                "runtimeImageQualityBehaviorChanged": False,
                "runtimeVrsBehaviorChanged": False,
                "runtimeReadyCapabilityRows": 0,
                "runtimeReadyVisualCorrectnessRows": 0,
                "runtimeReadyPolicyBackends": 0,
                "runtimeReadyFixtureRows": 0,
                "runtimeReadyFixtureBackends": 0,
                "gates": ["roadmapFeature"],
            },
        )

    def test_image_quality_golden_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_image_quality_golden_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["tweakableControls"], 5)
        self.assertEqual(result["toleranceProfiles"], 3)
        self.assertEqual(result["goldenCategories"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadyControls"], 0)
        self.assertEqual(result["runtimeReadyToleranceProfiles"], 0)
        self.assertEqual(result["runtimeReadyGoldenCategories"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "image-quality-golden-inventory.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "image-quality-golden-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/image-quality-golden-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-7-image-quality-pipeline")
        self.assertFalse(report["policy"]["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeVrsBehaviorChanged"])
        self.assertTrue(report["policy"]["dataDrivenTolerancePolicyRequired"])
        self.assertTrue(report["policy"]["vrsFallbackPolicyRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["requiresVrsDisabledBaseline"] for row in report["goldenCategories"]))
        self.assertTrue(all(row["requiresFullRateShading"] for row in report["goldenCategories"]))
        self.assertTrue(all(row["deterministic"] for row in report["goldenCategories"]))
        self.assertIn("Image Quality Golden Inventory", doc)
        self.assertIn("Data-driven tolerance policy required: `True`", doc)

    def test_image_quality_golden_inventory_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_image_quality_golden_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "image-quality-golden-inventory.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeImageQualityBehaviorChanged"] = True
        source["policy"]["runtimeVrsBehaviorChanged"] = True
        source["policy"]["dataDrivenTolerancePolicyRequired"] = False
        source["policy"]["vrsFallbackPolicyRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["tweakableControls"][0]["runtimeImplementationReady"] = True
        source["toleranceProfiles"][0]["runtimeImplementationReady"] = True
        source["goldenCategories"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn("imageQualityGoldenInventorySource.policy.runtimeImageQualityBehaviorChanged must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.policy.runtimeVrsBehaviorChanged must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.policy.dataDrivenTolerancePolicyRequired must be true", errors)
        self.assertIn("imageQualityGoldenInventorySource.policy.vrsFallbackPolicyRequired must be true", errors)
        self.assertIn("imageQualityGoldenInventorySource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.tweakableControls.auto-exposure-range.runtimeImplementationReady must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.toleranceProfiles.hdr-post-rgba8-perceptual.runtimeImplementationReady must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.goldenCategories.bloom.runtimeImplementationReady must be false", errors)
        self.assertIn("imageQualityGoldenInventorySource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_image_quality_golden_inventory_rejects_missing_backend_or_tolerance_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_image_quality_golden_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "image-quality-golden-inventory.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["goldenCategories"][0]["requiresVrsDisabledBaseline"] = False
        source["goldenCategories"][0]["requiresFullRateShading"] = False
        source["goldenCategories"][0]["deterministic"] = False
        source["goldenCategories"][0]["toleranceProfile"] = "missing-profile"
        source["backendParityRows"][0]["fallbackWhenVrsUnavailable"] = ""
        errors = validate_source(source)

        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("imageQualityGoldenInventorySource.goldenCategories.bloom.requiresVrsDisabledBaseline must be true", errors)
        self.assertIn("imageQualityGoldenInventorySource.goldenCategories.bloom.requiresFullRateShading must be true", errors)
        self.assertIn("imageQualityGoldenInventorySource.goldenCategories.bloom.deterministic must be true", errors)
        self.assertIn("imageQualityGoldenInventorySource.goldenCategories.bloom.toleranceProfile references unknown profile", errors)
        self.assertIn("imageQualityGoldenInventorySource.backendParityRows.vulkan.fallbackWhenVrsUnavailable must be non-empty", errors)

    def test_image_quality_vrs_fallback_policy_matrix_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_image_quality_vrs_fallback_policy_matrix.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["categoryFallbackRows"], 5)
        self.assertEqual(result["backendCapabilityRows"], 3)
        self.assertEqual(result["vrsRequiredForCorrectnessRows"], 0)
        self.assertEqual(result["fullRateWebgpuBaselineRows"], 5)
        self.assertEqual(result["fallbackCategoryRows"], 5)
        self.assertEqual(result["fallbackBackendRows"], 3)
        self.assertEqual(result["runtimeReadyCategories"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/image-quality-vrs-fallback-policy-matrix.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-7-image-quality-pipeline")
        self.assertFalse(report["policy"]["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeVrsBehaviorChanged"])
        self.assertFalse(report["policy"]["vrsRequiredForCorrectnessAllowed"])
        self.assertTrue(report["policy"]["webgpuFullRateBaselineRequired"])
        self.assertEqual({row["backend"] for row in report["backendCapabilityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(not row["vrsRequiredForCorrectness"] for row in report["categoryFallbackRows"]))
        self.assertTrue(all(row["webgpuBaseline"] == "full-rate" for row in report["categoryFallbackRows"]))
        self.assertIn("Image Quality VRS Fallback Policy Matrix", doc)
        self.assertIn("WebGPU full-rate baseline required: `True`", doc)

    def test_image_quality_vrs_fallback_policy_matrix_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_image_quality_vrs_fallback_policy_matrix import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeImageQualityBehaviorChanged"] = True
        source["policy"]["runtimeVrsBehaviorChanged"] = True
        source["policy"]["vrsRequiredForCorrectnessAllowed"] = True
        source["policy"]["webgpuFullRateBaselineRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["categoryFallbackRows"][0]["vrsRequiredForCorrectness"] = True
        source["categoryFallbackRows"][0]["runtimeImplementationReady"] = True
        source["backendCapabilityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.policy.runtimeImageQualityBehaviorChanged must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.policy.runtimeVrsBehaviorChanged must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.policy.vrsRequiredForCorrectnessAllowed must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.policy.webgpuFullRateBaselineRequired must be true", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.bloom.vrsRequiredForCorrectness must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.bloom.runtimeImplementationReady must be false", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_image_quality_vrs_fallback_policy_matrix_rejects_missing_backend_or_category_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_image_quality_vrs_fallback_policy_matrix import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "image-quality-vrs-fallback-policy-matrix.json").read_text(encoding="utf-8"))
        source["backendCapabilityRows"] = [row for row in source["backendCapabilityRows"] if row["backend"] != "webgpu"]
        source["categoryFallbackRows"] = [row for row in source["categoryFallbackRows"] if row["goldenCategory"] != "ui-composition"]
        source["categoryFallbackRows"][0]["fallbackMode"] = ""
        source["categoryFallbackRows"][0]["webgpuBaseline"] = "not-full-rate"
        source["backendCapabilityRows"][0]["fallbackWhenUnavailable"] = ""
        errors = [*validate_source(source), *validate_dependencies(source)]

        self.assertTrue(any("backendCapabilityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.bloom.fallbackMode must be non-empty", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.categoryFallbackRows.bloom.webgpuBaseline must be full-rate", errors)
        self.assertIn("imageQualityVrsFallbackPolicyMatrixSource.backendCapabilityRows.vulkan.fallbackWhenUnavailable must be non-empty", errors)
        self.assertTrue(any("categoryFallbackRows must cover image-quality golden categories exactly" in error for error in errors))

    def test_phase7_image_quality_pipeline_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase7_image_quality_pipeline_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeImageQualityBehaviorChanged"])
        self.assertFalse(result["runtimeVrsBehaviorChanged"])
        self.assertEqual(result["runtimeReadyControls"], 0)
        self.assertEqual(result["runtimeReadyToleranceProfiles"], 0)
        self.assertEqual(result["runtimeReadyGoldenCategories"], 0)
        self.assertEqual(result["runtimeReadyGoldenBackends"], 0)
        self.assertEqual(result["runtimeReadyVrsCategories"], 0)
        self.assertEqual(result["runtimeReadyVrsBackends"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase7-image-quality-pipeline-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["$schema"], "schemas/qa/phase7-image-quality-pipeline-acceptance-report.schema.json")
        self.assertEqual(report["milestone"]["id"], "phase-7-image-quality-pipeline")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertEqual(report["gates"]["imageQualityGoldenInventory"]["status"], "pass")
        self.assertEqual(report["gates"]["imageQualityVrsFallbackPolicyMatrix"]["status"], "pass")
        self.assertEqual(report["counts"]["tweakableControls"], 5)
        self.assertEqual(report["counts"]["toleranceProfiles"], 3)
        self.assertEqual(report["counts"]["goldenCategories"], 5)
        self.assertEqual(report["counts"]["vrsCategoryFallbackRows"], 5)
        self.assertEqual(report["counts"]["vrsBackendCapabilityRows"], 3)
        self.assertEqual(report["counts"]["vrsRequiredForCorrectnessRows"], 0)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 92)

    def test_phase7_image_quality_pipeline_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase7_image_quality_pipeline_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["milestone"]["runtimeImageQualityBehaviorChanged"] = True
        report["milestone"]["runtimeVrsBehaviorChanged"] = True
        report["milestone"]["runtimeReadyGoldenCategories"] = 1
        report["milestone"]["runtimeReadyVrsBackends"] = 1
        report["gates"]["imageQualityVrsFallbackPolicyMatrix"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase7ImageQualityPipelineAcceptanceReport.runtimeImageQualityBehaviorChanged must remain false", errors)
        self.assertIn("phase7ImageQualityPipelineAcceptanceReport.runtimeVrsBehaviorChanged must remain false", errors)
        self.assertIn("phase7ImageQualityPipelineAcceptanceReport.runtimeReadyGoldenCategories must remain 0", errors)
        self.assertIn("phase7ImageQualityPipelineAcceptanceReport.runtimeReadyVrsBackends must remain 0", errors)
        self.assertIn("phase7ImageQualityPipelineAcceptanceReport.imageQualityVrsFallbackPolicyMatrix must pass", errors)

    def test_phase7_image_quality_pipeline_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase7_image_quality_pipeline_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase7-image-quality-pipeline-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeImageQualityBehaviorChanged": False,
                "runtimeVrsBehaviorChanged": False,
                "runtimeReadyControls": 0,
                "runtimeReadyToleranceProfiles": 0,
                "runtimeReadyGoldenCategories": 0,
                "runtimeReadyGoldenBackends": 0,
                "runtimeReadyVrsCategories": 0,
                "runtimeReadyVrsBackends": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase7-image-quality-pipeline-acceptance-report.json",
                "markdown": "build/qa/phase7-image-quality-pipeline-acceptance-report.md",
                "readyToAccept": True,
                "runtimeImageQualityBehaviorChanged": False,
                "runtimeVrsBehaviorChanged": False,
                "runtimeReadyControls": 0,
                "runtimeReadyToleranceProfiles": 0,
                "runtimeReadyGoldenCategories": 0,
                "runtimeReadyGoldenBackends": 0,
                "runtimeReadyVrsCategories": 0,
                "runtimeReadyVrsBackends": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_vfx_sequencing_requirements_are_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_vfx_sequencing_requirements.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["requirementRows"], 5)
        self.assertEqual(result["sequenceSchemaFields"], 8)
        self.assertEqual(result["trackTypeRows"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadyRequirements"], 0)
        self.assertEqual(result["runtimeReadySequenceFields"], 0)
        self.assertEqual(result["runtimeReadyTrackTypes"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "vfx-sequencing-requirements.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/vfx-sequencing-requirements.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-8-vfx-sequencing")
        self.assertFalse(report["policy"]["runtimeVfxBehaviorChanged"])
        self.assertTrue(report["policy"]["dataDrivenSequenceSchemaRequired"])
        self.assertTrue(report["policy"]["deterministicPlaybackRequired"])
        self.assertTrue(report["policy"]["transparentCompositionPolicyRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["required"] for row in report["sequenceSchemaFields"]))
        self.assertTrue(all(row["humanTweakable"] for row in report["sequenceSchemaFields"]))
        self.assertTrue(all(row["deterministicPlaybackRequired"] for row in report["trackTypeRows"]))
        self.assertIn("VFX Sequencing Requirements", doc)
        self.assertIn("Data-driven sequence schema required: `True`", doc)

    def test_vfx_sequencing_requirements_reject_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vfx_sequencing_requirements import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vfx-sequencing-requirements.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVfxBehaviorChanged"] = True
        source["policy"]["dataDrivenSequenceSchemaRequired"] = False
        source["policy"]["deterministicPlaybackRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["requirementRows"][0]["runtimeImplementationReady"] = True
        source["sequenceSchemaFields"][0]["runtimeImplementationReady"] = True
        source["trackTypeRows"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn("vfxSequencingRequirementsSource.policy.runtimeVfxBehaviorChanged must be false", errors)
        self.assertIn("vfxSequencingRequirementsSource.policy.dataDrivenSequenceSchemaRequired must be true", errors)
        self.assertIn("vfxSequencingRequirementsSource.policy.deterministicPlaybackRequired must be true", errors)
        self.assertIn("vfxSequencingRequirementsSource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("vfxSequencingRequirementsSource.requirementRows.timeline-authoring-model.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequencingRequirementsSource.sequenceSchemaFields.sequence-id.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequencingRequirementsSource.trackTypeRows.particle-spawn.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequencingRequirementsSource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_vfx_sequencing_requirements_reject_missing_backend_or_schema_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vfx_sequencing_requirements import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vfx-sequencing-requirements.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["sequenceSchemaFields"][0]["required"] = False
        source["sequenceSchemaFields"][0]["humanTweakable"] = False
        source["sequenceSchemaFields"][0]["schemaPath"] = "missing-reference"
        source["trackTypeRows"][0]["deterministicPlaybackRequired"] = False
        source["backendParityRows"][0]["asyncPolicy"] = "enabled-by-default"
        errors = validate_source(source)

        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("vfxSequencingRequirementsSource.sequenceSchemaFields.sequence-id.required must be true", errors)
        self.assertIn("vfxSequencingRequirementsSource.sequenceSchemaFields.sequence-id.humanTweakable must be true", errors)
        self.assertIn("vfxSequencingRequirementsSource.sequenceSchemaFields.sequence-id.schemaPath must reference schema", errors)
        self.assertIn("vfxSequencingRequirementsSource.trackTypeRows.particle-spawn.deterministicPlaybackRequired must be true", errors)
        self.assertIn("vfxSequencingRequirementsSource.backendParityRows.vulkan.asyncPolicy must require measured evidence", errors)

    def test_vfx_sequence_schema_validation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_vfx_sequence_schema_validation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["sampleSequences"], 3)
        self.assertEqual(result["timingValidationRows"], 4)
        self.assertEqual(result["easingValidationRows"], 4)
        self.assertEqual(result["compositionPolicyRows"], 3)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["runtimeReadySampleSequences"], 0)
        self.assertEqual(result["runtimeReadyTimingRows"], 0)
        self.assertEqual(result["runtimeReadyEasingRows"], 0)
        self.assertEqual(result["runtimeReadyCompositionRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "vfx-sequence-schema-validation.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "vfx-sequence-schema-validation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/vfx-sequence-schema-validation.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-8-vfx-sequencing")
        self.assertFalse(report["policy"]["runtimeVfxBehaviorChanged"])
        self.assertFalse(report["policy"]["sampleSequencesAreRuntimeAuthoritative"])
        self.assertTrue(report["policy"]["dataDrivenTimingRequired"])
        self.assertTrue(report["policy"]["dataDrivenEasingRequired"])
        self.assertEqual(report["counts"]["schemaFieldsCovered"], 8)
        self.assertEqual(report["counts"]["trackTypesCovered"], 5)
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertIn("VFX Sequence Schema Validation", doc)
        self.assertIn("Data-driven timing required: `True`", doc)

    def test_vfx_sequence_schema_validation_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vfx_sequence_schema_validation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vfx-sequence-schema-validation.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeVfxBehaviorChanged"] = True
        source["policy"]["sampleSequencesAreRuntimeAuthoritative"] = True
        source["policy"]["dataDrivenTimingRequired"] = False
        source["policy"]["dataDrivenEasingRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["sampleSequenceRows"][0]["runtimeImplementationReady"] = True
        source["timingValidationRows"][0]["runtimeImplementationReady"] = True
        source["easingValidationRows"][0]["runtimeImplementationReady"] = True
        source["compositionPolicyRows"][0]["runtimeImplementationReady"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn("vfxSequenceSchemaValidationSource.policy.runtimeVfxBehaviorChanged must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.policy.sampleSequencesAreRuntimeAuthoritative must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.policy.dataDrivenTimingRequired must be true", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.policy.dataDrivenEasingRequired must be true", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.sampleSequenceRows.impact-spark-burst.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.timingValidationRows.duration-positive.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.easingValidationRows.linear.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.compositionPolicyRows.additive-depth-tested.runtimeImplementationReady must be false", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_vfx_sequence_schema_validation_rejects_missing_coverage_or_fallback(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_vfx_sequence_schema_validation import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "vfx-sequence-schema-validation.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        for row in source["sampleSequenceRows"]:
            row["coveredSchemaFields"] = [field for field in row["coveredSchemaFields"] if field != "backend-policy"]
        source["sampleSequenceRows"][2]["coveredTrackTypes"] = [track for track in source["sampleSequenceRows"][2]["coveredTrackTypes"] if track != "simulation-impulse"]
        source["timingValidationRows"][0]["failureMode"] = "warn"
        source["easingValidationRows"][0]["requiresDataDefinition"] = False
        source["easingValidationRows"][0]["webgpuCompatible"] = False
        source["compositionPolicyRows"][0]["blendMode"] = ""
        source["compositionPolicyRows"][0]["webgpuCompatible"] = False
        source["backendParityRows"][0]["fallbackWhenAsyncUnavailable"] = ""
        errors = [*validate_source(source), *validate_dependencies(source)]

        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("vfxSequenceSchemaValidationSource.timingValidationRows.duration-positive.failureMode must be reject", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.easingValidationRows.linear.requiresDataDefinition must be true", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.easingValidationRows.linear.webgpuCompatible must be true", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.compositionPolicyRows.additive-depth-tested.blendMode must be non-empty", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.compositionPolicyRows.additive-depth-tested.webgpuCompatible must be true", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.backendParityRows.vulkan.fallbackWhenAsyncUnavailable must be non-empty", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.sampleSequenceRows must cover requirements sequence schema fields exactly", errors)
        self.assertIn("vfxSequenceSchemaValidationSource.sampleSequenceRows must cover requirements track types exactly", errors)

    def test_developer_tools_platform_inventory_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_developer_tools_platform_inventory.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["toolRows"], 5)
        self.assertEqual(result["workflowRows"], 4)
        self.assertEqual(result["artifactRows"], 5)
        self.assertEqual(result["backendParityRows"], 3)
        self.assertEqual(result["screenshotSmokeWorkflows"], 1)
        self.assertEqual(result["runtimeReadyTools"], 0)
        self.assertEqual(result["runtimeReadyWorkflows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/developer-tools-platform-inventory.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["toolRuntimeBehaviorChanged"])
        self.assertFalse(report["policy"]["toolsRuntimeAuthoritative"])
        self.assertTrue(report["policy"]["dataDrivenToolDefinitionsRequired"])
        self.assertTrue(report["policy"]["schemaBackedWorkflowsRequired"])
        self.assertTrue(report["policy"]["reproCommandsRequired"])
        self.assertEqual({row["backend"] for row in report["backendParityRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["humanTweakable"] for row in report["toolRows"]))
        self.assertTrue(all(row["reproCommandRequired"] for row in report["workflowRows"]))
        self.assertTrue(all(row["schemaBacked"] for row in report["artifactRows"]))
        self.assertIn("Developer Tools Platform Inventory", doc)
        self.assertIn("Screenshot smoke required: `True`", doc)

    def test_developer_tools_platform_inventory_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_developer_tools_platform_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "developer-tools-platform-inventory.json").read_text(encoding="utf-8"))
        source["policy"]["toolRuntimeBehaviorChanged"] = True
        source["policy"]["toolsRuntimeAuthoritative"] = True
        source["policy"]["dataDrivenToolDefinitionsRequired"] = False
        source["policy"]["schemaBackedWorkflowsRequired"] = False
        source["policy"]["researchOnlyFeaturesAllowed"] = True
        source["toolRows"][0]["runtimeImplementationReady"] = True
        source["workflowRows"][0]["runtimeImplementationReady"] = True
        source["artifactRows"][0]["runtimeAuthoritative"] = True
        source["backendParityRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn("developerToolsPlatformInventorySource.policy.toolRuntimeBehaviorChanged must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.policy.toolsRuntimeAuthoritative must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.policy.dataDrivenToolDefinitionsRequired must be true", errors)
        self.assertIn("developerToolsPlatformInventorySource.policy.schemaBackedWorkflowsRequired must be true", errors)
        self.assertIn("developerToolsPlatformInventorySource.policy.researchOnlyFeaturesAllowed must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.toolRows.schema-validator.runtimeImplementationReady must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.workflowRows.agent-sprint-audit.runtimeImplementationReady must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.artifactRows.tool-source-data.runtimeAuthoritative must be false", errors)
        self.assertIn("developerToolsPlatformInventorySource.backendParityRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_developer_tools_platform_inventory_rejects_missing_screenshot_or_schema_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_developer_tools_platform_inventory import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "developer-tools-platform-inventory.json").read_text(encoding="utf-8"))
        source["backendParityRows"] = [row for row in source["backendParityRows"] if row["backend"] != "webgpu"]
        source["toolRows"] = [row for row in source["toolRows"] if row["acceptanceGate"] != "tool-screenshot-smoke"]
        source["workflowRows"][0]["reproCommandRequired"] = False
        source["workflowRows"][-1]["screenshotSmokeRequired"] = False
        source["artifactRows"][0]["schemaBacked"] = False
        source["backendParityRows"][0]["screenshotPolicy"] = "manual-only"
        errors = validate_source(source)

        self.assertTrue(any("backendParityRows must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("developerToolsPlatformInventorySource.toolRows must include at least one tool-screenshot-smoke row", errors)
        self.assertIn("developerToolsPlatformInventorySource.workflowRows.agent-sprint-audit.reproCommandRequired must be true", errors)
        self.assertIn("developerToolsPlatformInventorySource.workflowRows must include at least one screenshot smoke workflow", errors)
        self.assertIn("developerToolsPlatformInventorySource.artifactRows.tool-source-data.schemaBacked must be true", errors)
        self.assertIn("developerToolsPlatformInventorySource.backendParityRows.vulkan.screenshotPolicy must require capture", errors)

    def test_developer_tools_screenshot_smoke_artifact_manifest_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_developer_tools_screenshot_smoke_artifact_manifest.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["captureArtifactRows"], 7)
        self.assertEqual(result["metadataRows"], 9)
        self.assertEqual(result["viewportRows"], 3)
        self.assertEqual(result["backendRows"], 3)
        self.assertEqual(result["scenarioRows"], 3)
        self.assertEqual(result["freshnessRows"], 3)
        self.assertEqual(result["matrixCells"], 27)
        self.assertEqual(result["subjectiveQualityClaims"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyScenarios"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/developer-tools-screenshot-smoke-artifact-manifest.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["screenshotRuntimeBehaviorChanged"])
        self.assertFalse(report["policy"]["screenshotArtifactsRuntimeAuthoritative"])
        self.assertFalse(report["policy"]["subjectiveQualityClaimsAllowed"])
        self.assertTrue(report["policy"]["dataDrivenCaptureDefinitionsRequired"])
        self.assertTrue(report["policy"]["metadataRequired"])
        self.assertTrue(report["policy"]["reproCommandsRequired"])
        self.assertTrue(report["policy"]["backendViewportMatrixRequired"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertEqual({row["id"] for row in report["viewportRows"]}, {"desktop-1080p", "mobile-portrait", "wide-desktop"})
        self.assertIn("Developer Tools Screenshot Smoke Artifact Manifest", doc)
        self.assertIn("Subjective quality claims allowed: `False`", doc)

    def test_developer_tools_screenshot_smoke_artifact_manifest_rejects_runtime_or_quality_claims(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_developer_tools_screenshot_smoke_artifact_manifest import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["screenshotRuntimeBehaviorChanged"] = True
        source["policy"]["screenshotArtifactsRuntimeAuthoritative"] = True
        source["policy"]["subjectiveQualityClaimsAllowed"] = True
        source["captureArtifactRows"][0]["runtimeAuthoritative"] = True
        source["backendRows"][0]["runtimeImplementationReady"] = True
        source["scenarioRows"][0]["subjectiveQualityClaim"] = True
        source["scenarioRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)

        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.policy.screenshotRuntimeBehaviorChanged must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.policy.screenshotArtifactsRuntimeAuthoritative must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.policy.subjectiveQualityClaimsAllowed must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.captureArtifactRows.scenario-id.runtimeAuthoritative must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.backendRows.vulkan.runtimeImplementationReady must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.visible-textured-cubes-smoke.subjectiveQualityClaim must be false",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.visible-textured-cubes-smoke.runtimeImplementationReady must be false",
            errors,
        )

    def test_developer_tools_screenshot_smoke_artifact_manifest_rejects_matrix_or_freshness_gaps(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_developer_tools_screenshot_smoke_artifact_manifest import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json").read_text(
                encoding="utf-8"
            )
        )
        source["captureArtifactRows"] = [row for row in source["captureArtifactRows"] if row["id"] != "hash"]
        source["metadataRows"][0]["required"] = False
        source["metadataRows"][1]["freshnessCritical"] = False
        source["metadataRows"][2]["humanTweakable"] = False
        source["viewportRows"] = [row for row in source["viewportRows"] if row["id"] != "wide-desktop"]
        source["backendRows"] = [row for row in source["backendRows"] if row["backend"] != "webgpu"]
        source["scenarioRows"][0]["requiredBackends"] = ["vulkan"]
        source["scenarioRows"][0]["requiredViewports"] = ["desktop-1080p"]
        source["scenarioRows"][0]["reproCommandTemplate"] = "python tools/run_scenarios.py --scenario visible-textured-cubes-smoke"
        source["freshnessRows"][0]["failureMode"] = "warn"
        errors = validate_source(source)

        self.assertTrue(any("captureArtifactRows must cover" in error for error in errors))
        self.assertIn("developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.timestamp.required must be true", errors)
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.scenarioId.freshnessCritical must be true",
            errors,
        )
        self.assertIn("developerToolsScreenshotSmokeArtifactManifestSource.metadataRows.backend.humanTweakable must be true", errors)
        self.assertTrue(any("viewportRows must cover" in error for error in errors))
        self.assertTrue(any("backendRows must cover" in error for error in errors))
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.visible-textured-cubes-smoke.requiredBackends "
            "must cover dx12, vulkan, webgpu exactly",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.visible-textured-cubes-smoke.requiredViewports "
            "must cover required viewport rows exactly",
            errors,
        )
        self.assertIn(
            "developerToolsScreenshotSmokeArtifactManifestSource.scenarioRows.visible-textured-cubes-smoke.reproCommandTemplate "
            "must include {backend} and {viewport}",
            errors,
        )
        self.assertIn("developerToolsScreenshotSmokeArtifactManifestSource.freshnessRows.source-data-hash.failureMode must be fail", errors)

    def test_developer_tools_screenshot_smoke_command_matrix_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_developer_tools_screenshot_smoke_command_matrix.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["captureModes"], 24)
        self.assertEqual(result["commandRows"], 648)
        self.assertEqual(result["expectedCommandRows"], 648)
        self.assertEqual(result["executableRows"], 0)
        self.assertEqual(result["blockedRows"], 648)
        self.assertEqual(result["subjectiveQualityClaims"], 0)
        self.assertEqual(result["researchOnlyModes"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/developer-tools-screenshot-smoke-command-matrix.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["commandMatrixRuntimeBehaviorChanged"])
        self.assertFalse(report["policy"]["commandMatrixRuntimeAuthoritative"])
        self.assertTrue(report["policy"]["dryRunOnly"])
        self.assertTrue(report["policy"]["failHardOnInvalidMatrix"])
        self.assertTrue(report["policy"]["allModesRequiredAcrossAllCells"])
        self.assertEqual(len({row["mode"] for row in report["commandRows"]}), 24)
        self.assertEqual(len({row["scenario"] for row in report["commandRows"]}), 3)
        self.assertEqual(len({row["backend"] for row in report["commandRows"]}), 3)
        self.assertEqual(len({row["viewport"] for row in report["commandRows"]}), 3)
        self.assertTrue(all(not row["executableNow"] for row in report["commandRows"]))
        self.assertTrue(all(row["blockedReason"] for row in report["commandRows"]))
        self.assertTrue(all(row["auditPaths"] for row in report["commandRows"]))
        self.assertTrue(all(row["outputPaths"] for row in report["commandRows"]))
        self.assertIn("Developer Tools Screenshot Smoke Command Matrix", doc)
        self.assertIn("Command rows: `648`", doc)

    def test_developer_tools_screenshot_smoke_command_matrix_rejects_policy_and_mode_gaps(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_developer_tools_screenshot_smoke_command_matrix import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["commandMatrixRuntimeBehaviorChanged"] = True
        source["policy"]["executableRowsAllowed"] = True
        source["policy"]["failHardOnInvalidMatrix"] = False
        source["commonAuditPathTemplates"]["metadataPath"] = "build/screenshot-smoke/metadata.json"
        source["commandTemplate"] = "python tools/screenshot_smoke.py --execute-capture"
        source["blockedReason"] = ""
        source["captureModeRows"][0]["priorityReason"] = "debug"
        source["captureModeRows"][0]["commercialRelevance"] = "useful"
        source["captureModeRows"][0]["broadHardwareRelevance"] = False
        source["captureModeRows"][0]["researchOnly"] = True
        source["captureModeRows"][0]["backendPortabilityRequired"] = False
        source["captureModeRows"][0]["outputs"] = []
        errors = validate_source(source)

        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.policy.commandMatrixRuntimeBehaviorChanged must be false", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.policy.executableRowsAllowed must be false", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.policy.failHardOnInvalidMatrix must be true", errors)
        self.assertIn(
            "developerToolsScreenshotSmokeCommandMatrixSource.commonAuditPathTemplates.metadataPath must include {backend}",
            errors,
        )
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.commandTemplate must include {backend}", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.blockedReason must be non-empty", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.priorityReason must be concrete", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.commercialRelevance must be concrete", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.broadHardwareRelevance must be true", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.researchOnly must be false", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.backendPortabilityRequired must be true", errors)
        self.assertIn("developerToolsScreenshotSmokeCommandMatrixSource.captureModeRows.color-screenshot.outputs must be non-empty", errors)

    def test_developer_tools_screenshot_smoke_command_matrix_cli_dry_run_is_non_executing(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/screenshot_smoke.py", "--dry-run", "--backend", "vulkan", "--mode", "color-screenshot"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["mode"], "dry-run")
        self.assertEqual(result["count"], 9)
        self.assertTrue(all(not row["executableNow"] for row in result["rows"]))
        self.assertTrue(all("blockedReason" in row for row in result["rows"]))

    def test_developer_tools_screenshot_smoke_command_matrix_cli_fails_on_unknown_filter(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/screenshot_smoke.py", "--dry-run", "--backend", "vulkan", "--mode", "unknown-mode"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "fail")
        self.assertIn("no screenshot smoke command matrix rows matched filters", result["errors"])

    def test_screenshot_smoke_runner_capability_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_runner_capability_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["capabilityRows"], 12)
        self.assertEqual(result["implementedExecutionCapabilities"], 0)
        self.assertEqual(result["executableRows"], 0)
        self.assertEqual(result["artifactWriteCapabilitiesEnabled"], 0)
        self.assertEqual(result["blockedCapabilities"], 12)
        self.assertEqual(result["commandMatrixRows"], 648)
        self.assertEqual(result["commandMatrixExecutableRows"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-runner-capability-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["runnerRuntimeBehaviorChanged"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertTrue(report["policy"]["capabilityDefinitionsDataDriven"])
        self.assertTrue(report["policy"]["schemaBackedCapabilitiesRequired"])
        self.assertTrue(report["policy"]["executionRequiresExplicitFutureGate"])
        self.assertEqual(report["counts"]["capabilityRows"], 12)
        self.assertEqual(report["counts"]["implementedExecutionCapabilities"], 0)
        self.assertEqual(report["counts"]["artifactWriteCapabilitiesEnabled"], 0)
        self.assertIn("Screenshot Smoke Runner Capability Contract", doc)

    def test_screenshot_smoke_runner_capability_contract_rejects_execution_or_vague_rows(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_runner_capability_contract import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-runner-capability-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["runnerRuntimeBehaviorChanged"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["schemaBackedCapabilitiesRequired"] = False
        source["readinessGates"] = [gate for gate in source["readinessGates"] if gate["id"] != "capture-execution"]
        source["capabilityRows"][0]["executableNow"] = True
        source["capabilityRows"][0]["artifactWritesAllowed"] = True
        source["capabilityRows"][0]["researchOnly"] = True
        source["capabilityRows"][0]["broadHardwareRelevance"] = False
        source["capabilityRows"][0]["backendPortabilityRequired"] = False
        source["capabilityRows"][0]["commercialRelevance"] = "useful"
        errors = validate_source(source)

        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.policy.captureExecutionEnabled must be false", errors)
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.policy.runnerRuntimeBehaviorChanged must be false", errors)
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.policy.artifactWritesAllowed must be false", errors)
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.policy.schemaBackedCapabilitiesRequired must be true", errors)
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.readinessGates missing capture-execution", errors)
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.executableNow must be false", errors)
        self.assertIn(
            "screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.artifactWritesAllowed must be false",
            errors,
        )
        self.assertIn("screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.researchOnly must be false", errors)
        self.assertIn(
            "screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.broadHardwareRelevance must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.backendPortabilityRequired must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeRunnerCapabilityContractSource.capabilityRows.capture-execution.commercialRelevance must be concrete",
            errors,
        )

    def test_screenshot_smoke_execution_preflight_request_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_execution_preflight_request_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["requestFieldRows"], 16)
        self.assertEqual(result["allowUnknownRows"], 3)
        self.assertEqual(result["unknownRequiresReasonRows"], 3)
        self.assertEqual(result["executablePreflightRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        self.assertEqual(result["commandMatrixRows"], 648)
        self.assertEqual(result["runnerCapabilityRows"], 12)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-execution-preflight-request-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["preflightRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedRequestRequired"])
        self.assertTrue(report["policy"]["dataDrivenRequestFieldsRequired"])
        self.assertTrue(report["policy"]["unknownValuesRequireReason"])
        self.assertEqual(report["counts"]["requestFieldRows"], 16)
        self.assertEqual(report["counts"]["allowUnknownRows"], 3)
        self.assertEqual(report["counts"]["unknownRequiresReasonRows"], 3)
        self.assertEqual(report["counts"]["executablePreflightRows"], 0)
        self.assertEqual(report["counts"]["artifactWriteRowsEnabled"], 0)
        self.assertIn("Screenshot Smoke Execution Preflight Request Contract", doc)

    def test_screenshot_smoke_execution_preflight_request_contract_rejects_execution_or_unknown_without_reason(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_execution_preflight_request_contract import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["preflightRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedRequestRequired"] = False
        source["readinessGates"] = [gate for gate in source["readinessGates"] if gate["id"] != "execution-preflight"]
        source["requestFieldRows"][0]["executableNow"] = True
        source["requestFieldRows"][0]["artifactWritesAllowed"] = True
        source["requestFieldRows"][0]["researchOnly"] = True
        source["requestFieldRows"][0]["broadHardwareRelevance"] = False
        source["requestFieldRows"][0]["backendPortabilityRequired"] = False
        source["requestFieldRows"][0]["commercialRelevance"] = "useful"
        source["requestFieldRows"][9]["allowUnknown"] = False
        source["requestFieldRows"][9]["unknownRequiresReason"] = False
        source["requestFieldRows"][9]["unknownAllowedReason"] = ""
        errors = validate_source(source)

        self.assertIn("screenshotSmokeExecutionPreflightRequestContractSource.policy.captureExecutionEnabled must be false", errors)
        self.assertIn("screenshotSmokeExecutionPreflightRequestContractSource.policy.artifactWritesAllowed must be false", errors)
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.policy.preflightRuntimeBehaviorChanged must be false",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.policy.schemaBackedRequestRequired must be true",
            errors,
        )
        self.assertIn("screenshotSmokeExecutionPreflightRequestContractSource.readinessGates missing execution-preflight", errors)
        self.assertIn("screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.executableNow must be false", errors)
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.artifactWritesAllowed must be false",
            errors,
        )
        self.assertIn("screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.researchOnly must be false", errors)
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.broadHardwareRelevance must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.backendPortabilityRequired must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.backend.commercialRelevance must be concrete",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.deviceIdentity.allowUnknown must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.deviceIdentity.unknownRequiresReason must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokeExecutionPreflightRequestContractSource.requestFieldRows.deviceIdentity.unknownAllowedReason must be concrete",
            errors,
        )

    def test_screenshot_smoke_preflight_request_fixture_matrix_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_request_fixture_matrix.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["fixtureRows"], 12)
        self.assertEqual(result["positiveFixtureRows"], 4)
        self.assertEqual(result["negativeFixtureRows"], 8)
        self.assertEqual(result["expectedErrorRows"], 8)
        self.assertEqual(result["executableFixtureRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        self.assertEqual(result["commandMatrixRows"], 648)
        self.assertEqual(result["preflightRequestFieldRows"], 16)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-request-fixture-matrix.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["fixtureRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedFixturesRequired"])
        self.assertTrue(report["policy"]["positiveAndNegativeFixturesRequired"])
        self.assertTrue(report["policy"]["negativeFixturesMustNameExpectedError"])
        self.assertEqual(report["counts"]["fixtureRows"], 12)
        self.assertEqual(report["counts"]["positiveFixtureRows"], 4)
        self.assertEqual(report["counts"]["negativeFixtureRows"], 8)
        self.assertEqual(report["counts"]["expectedErrorRows"], 8)
        self.assertEqual(report["counts"]["executableFixtureRows"], 0)
        self.assertEqual(report["counts"]["artifactWriteRowsEnabled"], 0)
        self.assertIn("Screenshot Smoke Preflight Request Fixture Matrix", doc)

    def test_screenshot_smoke_preflight_request_fixture_matrix_rejects_invalid_fixtures(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_request_fixture_matrix import validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["fixtureRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedFixturesRequired"] = False
        source["fixtureRows"][0]["executableNow"] = True
        source["fixtureRows"][0]["artifactWritesAllowed"] = True
        source["fixtureRows"][0]["researchOnly"] = True
        source["fixtureRows"][0]["broadHardwareRelevance"] = False
        source["fixtureRows"][0]["backendPortabilityRequired"] = False
        source["fixtureRows"][0]["commercialRelevance"] = "useful"
        source["fixtureRows"][0]["backend"] = "metal"
        source["fixtureRows"][0]["viewport"] = "cinema-8k"
        source["fixtureRows"][0]["scenario"] = "research-demo"
        source["fixtureRows"][0]["mode"] = "shader-toy"
        source["fixtureRows"][0]["expectedArtifacts"] = []
        source["fixtureRows"][0]["outputRoot"] = "../outside"
        source["fixtureRows"][0]["captureTimeout"] = "eventually"
        source["fixtureRows"][4]["expectedError"] = ""
        source["fixtureRows"][8]["kind"] = "positive"
        source["fixtureRows"][8]["unknownReason"] = ""
        errors = validate_source(source)

        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.policy.captureExecutionEnabled must be false", errors)
        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.policy.artifactWritesAllowed must be false", errors)
        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.policy.fixtureRuntimeBehaviorChanged must be false", errors)
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.policy.schemaBackedFixturesRequired must be true",
            errors,
        )
        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.executableNow must be false", errors)
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.artifactWritesAllowed must be false",
            errors,
        )
        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.researchOnly must be false", errors)
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.broadHardwareRelevance must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.backendPortabilityRequired must be true",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.commercialRelevance must be concrete",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.backend must be command-matrix backed",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.viewport must be artifact-manifest backed",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.scenario must be artifact-manifest backed",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.mode must be command-matrix backed",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.expectedArtifacts must be non-empty",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.outputRoot must stay under build/screenshot-smoke",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.valid-vulkan-color-smoke.captureTimeout must be data-defined",
            errors,
        )
        self.assertIn("screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.invalid-backend.expectedError must be concrete", errors)
        self.assertIn(
            "screenshotSmokePreflightRequestFixtureMatrixSource.fixtureRows.unknown-device-without-reason.unknownReason must be concrete",
            errors,
        )

    def test_screenshot_smoke_preflight_validator_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_validator_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["validationRuleRows"], 8)
        self.assertEqual(result["validatorResultRows"], 12)
        self.assertEqual(result["passResultRows"], 4)
        self.assertEqual(result["failResultRows"], 8)
        self.assertEqual(result["expectedErrorRows"], 8)
        self.assertEqual(result["executableValidatorRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        self.assertEqual(result["fixtureRowsConsumed"], 12)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-validator-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["validatorRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedValidatorRequired"])
        self.assertTrue(report["policy"]["negativeFixturesMustFail"])
        self.assertTrue(report["policy"]["positiveFixturesMustPass"])
        self.assertEqual(report["counts"]["validationRuleRows"], 8)
        self.assertEqual(report["counts"]["validatorResultRows"], 12)
        self.assertEqual(report["counts"]["executableValidatorRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Validator Contract", doc)

    def test_screenshot_smoke_preflight_validator_contract_rejects_invalid_semantics(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_validator_contract import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["validatorRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedValidatorRequired"] = False
        source["validationRuleRows"][0]["executableNow"] = True
        source["validationRuleRows"][0]["artifactWritesAllowed"] = True
        source["validationRuleRows"][0]["researchOnly"] = True
        source["validationRuleRows"][0]["broadHardwareRelevance"] = False
        source["validationRuleRows"][0]["backendPortabilityRequired"] = False
        source["validationRuleRows"][0]["commercialRelevance"] = "useful"
        source["validationRuleRows"][0]["expectedError"] = ""
        source["validatorResultRows"][0]["expectedError"] = "unexpected-error"
        source["validatorResultRows"][4]["expectedStatus"] = "pass"
        source["validatorResultRows"][4]["expectedError"] = ""
        source["validatorResultRows"][5]["expectedStatus"] = "blocked"
        source["validatorResultRows"][5]["executableNow"] = True
        source["validatorResultRows"][5]["artifactWritesAllowed"] = True
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightValidatorContractSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.policy.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.policy.validatorRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.policy.schemaBackedValidatorRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.executableNow must be false", source_errors)
        self.assertIn(
            "screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.artifactWritesAllowed must be false",
            source_errors,
        )
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.researchOnly must be false", source_errors)
        self.assertIn(
            "screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.broadHardwareRelevance must be true",
            source_errors,
        )
        self.assertIn(
            "screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.backendPortabilityRequired must be true",
            source_errors,
        )
        self.assertIn(
            "screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.commercialRelevance must be concrete",
            source_errors,
        )
        self.assertIn(
            "screenshotSmokePreflightValidatorContractSource.validationRuleRows.backend-in-command-matrix.expectedError must be concrete",
            source_errors,
        )
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.valid-vulkan-color-smoke.expectedError must be empty", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.invalid-mode.expectedStatus must not be blocked", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.invalid-mode.executableNow must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.invalid-mode.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.invalid-backend.expectedStatus must be fail", dependency_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.validatorResultRows.invalid-backend.expectedError must match fixture matrix", dependency_errors)
        self.assertIn("screenshotSmokePreflightValidatorContractSource.fixtureRows.invalid-backend.expectedError has no validation rule", dependency_errors)

    def test_screenshot_smoke_preflight_validator_cli_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_validator_cli_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["cliRows"], 4)
        self.assertEqual(result["positiveCliRows"], 2)
        self.assertEqual(result["negativeCliRows"], 2)
        self.assertEqual(result["expectedErrorRows"], 2)
        self.assertEqual(result["executableCliRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-validator-cli-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["cliRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedCliRequired"])
        self.assertTrue(report["policy"]["deterministicJsonRequired"])
        self.assertEqual(report["counts"]["cliRows"], 4)
        self.assertEqual(report["counts"]["executableCliRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Validator CLI Contract", doc)

    def test_screenshot_smoke_preflight_validator_cli_contract_rejects_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_validator_cli_contract import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["cliRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedCliRequired"] = False
        source["cliRows"][0]["command"] = "python tools/screenshot_smoke.py --wrong"
        source["cliRows"][0]["expectedProcessStatus"] = "fail"
        source["cliRows"][0]["expectedError"] = "unexpected-error"
        source["cliRows"][0]["commercialRelevance"] = "useful"
        source["cliRows"][0]["researchOnly"] = True
        source["cliRows"][0]["broadHardwareRelevance"] = False
        source["cliRows"][0]["backendPortabilityRequired"] = False
        source["cliRows"][0]["executableNow"] = True
        source["cliRows"][0]["artifactWritesAllowed"] = True
        source["cliRows"][2]["expectedValidationStatus"] = "pass"
        source["cliRows"][2]["expectedError"] = ""
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.policy.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.policy.cliRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.policy.schemaBackedCliRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.command must match fixture dry-run command", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.expectedProcessStatus must be pass", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.expectedError must be empty", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.researchOnly must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.broadHardwareRelevance must be true", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.backendPortabilityRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.executableNow must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.valid-vulkan-color-smoke-dry-run.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.invalid-backend-dry-run.expectedValidationStatus must match validator result", dependency_errors)
        self.assertIn("screenshotSmokePreflightValidatorCliContractSource.cliRows.invalid-backend-dry-run.expectedError must match validator result", dependency_errors)

    def test_screenshot_smoke_preflight_validate_cli_reports_expected_semantics(self) -> None:
        positive = subprocess.run(
            [sys.executable, "tools/screenshot_smoke.py", "--preflight-validate", "--fixture", "valid-vulkan-color-smoke"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        negative = subprocess.run(
            [sys.executable, "tools/screenshot_smoke.py", "--preflight-validate", "--fixture", "invalid-backend"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        missing = subprocess.run(
            [sys.executable, "tools/screenshot_smoke.py", "--preflight-validate", "--fixture", "missing-fixture"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
        positive_result = json.loads(positive.stdout)
        self.assertEqual(positive_result["status"], "pass")
        self.assertEqual(positive_result["validationStatus"], "pass")
        self.assertFalse(positive_result["captureExecutionEnabled"])
        self.assertFalse(positive_result["artifactWritesAllowed"])
        self.assertEqual(negative.returncode, 0, negative.stdout + negative.stderr)
        negative_result = json.loads(negative.stdout)
        self.assertEqual(negative_result["status"], "pass")
        self.assertEqual(negative_result["validationStatus"], "fail")
        self.assertEqual(negative_result["expectedError"], "backend-not-in-command-matrix")
        self.assertFalse(negative_result["captureExecutionEnabled"])
        self.assertFalse(negative_result["artifactWritesAllowed"])
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("unknown preflight fixture", missing.stdout)

    def test_screenshot_smoke_preflight_request_instance_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_request_instance_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["requestRows"], 2)
        self.assertEqual(result["positiveRequestRows"], 1)
        self.assertEqual(result["negativeRequestRows"], 1)
        self.assertEqual(result["expectedErrorRows"], 1)
        self.assertEqual(result["executableRequestRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-request-instance-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["requestInstanceRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedRequestInstancesRequired"])
        self.assertEqual(report["counts"]["requestRows"], 2)
        self.assertEqual(report["counts"]["executableRequestRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Request Instance Contract", doc)

    def test_screenshot_smoke_preflight_request_instance_contract_rejects_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_request_instance_contract import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["requestInstanceRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedRequestInstancesRequired"] = False
        source["requestRows"][0]["command"] = "python tools/screenshot_smoke.py --wrong"
        source["requestRows"][0]["expectedError"] = "unexpected-error"
        source["requestRows"][0]["commercialRelevance"] = "useful"
        source["requestRows"][0]["researchOnly"] = True
        source["requestRows"][0]["executableNow"] = True
        source["requestRows"][0]["artifactWritesAllowed"] = True
        source["requestRows"][1]["fixture"] = "wrong-fixture"
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.policy.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.policy.requestInstanceRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.policy.schemaBackedRequestInstancesRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.command must match request dry-run command", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.expectedError must be empty", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.researchOnly must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.executableNow must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.valid-vulkan-color-smoke-request.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestInstanceContractSource.requestRows.invalid-backend-request.fixture must match request", dependency_errors)

    def test_screenshot_smoke_preflight_validate_request_reports_expected_semantics(self) -> None:
        positive = subprocess.run(
            [
                sys.executable,
                "tools/screenshot_smoke.py",
                "--preflight-validate",
                "--request",
                "data/render-graph/screenshot-smoke-preflight-requests/valid-vulkan-color-smoke.json",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        negative = subprocess.run(
            [
                sys.executable,
                "tools/screenshot_smoke.py",
                "--preflight-validate",
                "--request",
                "data/render-graph/screenshot-smoke-preflight-requests/invalid-backend.json",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(positive.returncode, 0, positive.stdout + positive.stderr)
        positive_result = json.loads(positive.stdout)
        self.assertEqual(positive_result["status"], "pass")
        self.assertEqual(positive_result["validationStatus"], "pass")
        self.assertEqual(positive_result["request"], "data/render-graph/screenshot-smoke-preflight-requests/valid-vulkan-color-smoke.json")
        self.assertFalse(positive_result["captureExecutionEnabled"])
        self.assertFalse(positive_result["artifactWritesAllowed"])
        self.assertEqual(negative.returncode, 0, negative.stdout + negative.stderr)
        negative_result = json.loads(negative.stdout)
        self.assertEqual(negative_result["status"], "pass")
        self.assertEqual(negative_result["validationStatus"], "fail")
        self.assertEqual(negative_result["expectedError"], "backend-not-in-command-matrix")
        self.assertEqual(negative_result["request"], "data/render-graph/screenshot-smoke-preflight-requests/invalid-backend.json")
        self.assertFalse(negative_result["captureExecutionEnabled"])
        self.assertFalse(negative_result["artifactWritesAllowed"])

    def test_screenshot_smoke_preflight_request_batch_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_request_batch_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["batchRows"], 1)
        self.assertEqual(result["requestRowsReferenced"], 2)
        self.assertEqual(result["positiveBatchRows"], 0)
        self.assertEqual(result["negativeBatchRows"], 1)
        self.assertEqual(result["expectedErrorRows"], 1)
        self.assertEqual(result["executableBatchRows"], 0)
        self.assertEqual(result["artifactWriteRowsEnabled"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-request-batch-contract.schema.json")
        self.assertEqual(report["roadmap"]["phase"], "phase-9-developer-tools-platform")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["artifactWritesAllowed"])
        self.assertFalse(report["policy"]["batchRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedBatchManifestsRequired"])
        self.assertEqual(report["counts"]["batchRows"], 1)
        self.assertEqual(report["counts"]["executableBatchRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Request Batch Contract", doc)

    def test_screenshot_smoke_preflight_request_batch_contract_rejects_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_request_batch_contract import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["artifactWritesAllowed"] = True
        source["policy"]["batchRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedBatchManifestsRequired"] = False
        source["batchRows"][0]["command"] = "python tools/screenshot_smoke.py --wrong"
        source["batchRows"][0]["expectedError"] = ""
        source["batchRows"][0]["commercialRelevance"] = "useful"
        source["batchRows"][0]["researchOnly"] = True
        source["batchRows"][0]["executableNow"] = True
        source["batchRows"][0]["artifactWritesAllowed"] = True
        source["batchRows"][0]["expectedPassRows"] = 99
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.policy.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.policy.batchRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.policy.schemaBackedBatchManifestsRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.command must match batch dry-run command", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.expectedError must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.researchOnly must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.executableNow must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.artifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightRequestBatchContractSource.batchRows.default-smoke-batch.request count must match expected pass/fail rows", dependency_errors)

    def test_screenshot_smoke_preflight_validate_batch_reports_expected_semantics(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "tools/screenshot_smoke.py",
                "--preflight-validate",
                "--batch",
                "data/render-graph/screenshot-smoke-preflight-request-batches/default-smoke-batch.json",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["validationStatus"], "fail")
        self.assertEqual(result["expectedError"], "batch-contained-request-validation-failures")
        self.assertEqual(result["batch"], "data/render-graph/screenshot-smoke-preflight-request-batches/default-smoke-batch.json")
        self.assertEqual(result["counts"]["total"], 2)
        self.assertEqual(result["counts"]["passed"], 1)
        self.assertEqual(result["counts"]["failed"], 1)
        self.assertFalse(result["captureExecutionEnabled"])
        self.assertFalse(result["artifactWritesAllowed"])
        self.assertEqual(len(result["rows"]), 2)

    def test_screenshot_smoke_preflight_batch_result_artifact_manifest_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_batch_result_artifact_manifest.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["resultArtifactRows"], 1)
        self.assertEqual(result["persistedDryRunRows"], 1)
        self.assertEqual(result["captureArtifactRows"], 0)
        self.assertEqual(result["rendererArtifactWriteRows"], 0)
        self.assertEqual(result["batchRowsConsumed"], 1)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-batch-result-artifact-manifest.schema.json")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["rendererArtifactWritesAllowed"])
        self.assertFalse(report["policy"]["resultArtifactManifestRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedResultArtifactsRequired"])
        self.assertEqual(report["counts"]["captureArtifactRows"], 0)
        self.assertEqual(report["counts"]["rendererArtifactWriteRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Batch Result Artifact Manifest", doc)

    def test_screenshot_smoke_preflight_batch_result_artifact_manifest_rejects_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_batch_result_artifact_manifest import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["rendererArtifactWritesAllowed"] = True
        source["policy"]["resultArtifactManifestRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedResultArtifactsRequired"] = False
        source["artifactRows"][0]["producerCommand"] = "python tools/screenshot_smoke.py --wrong"
        source["artifactRows"][0]["commercialRelevance"] = "useful"
        source["artifactRows"][0]["persistedDryRunEvidence"] = False
        source["artifactRows"][0]["captureArtifact"] = True
        source["artifactRows"][0]["rendererArtifactWrite"] = True
        source["artifactRows"][0]["researchOnly"] = True
        source["artifactRows"][0]["expectedPassRows"] = 99
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.policy.rendererArtifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.policy.resultArtifactManifestRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.policy.schemaBackedResultArtifactsRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.producerCommand must match batch dry-run command", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.persistedDryRunEvidence must be true", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.captureArtifact must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.rendererArtifactWrite must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.researchOnly must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultArtifactManifestSource.artifactRows.default-smoke-batch-result.counts must match expected pass/fail rows", dependency_errors)

    def test_screenshot_smoke_preflight_batch_result_diff_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["diffRows"], 1)
        self.assertEqual(result["semanticDifferenceRows"], 0)
        self.assertEqual(result["acceptedDifferenceRows"], 0)
        self.assertEqual(result["captureExecutionRows"], 0)
        self.assertEqual(result["rendererArtifactWriteRows"], 0)
        self.assertEqual(result["artifactRowsConsumed"], 1)
        self.assertEqual(result["negativeFixtureRows"], 4)
        self.assertEqual(result["negativeFixtureSemanticDifferenceRows"], 4)
        self.assertEqual(result["rejectedNegativeFixtureRows"], 4)
        self.assertEqual(result["semanticKeyRows"], 6)
        self.assertEqual(result["negativeFixtureCoverageRows"], 4)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.schema.json")
        self.assertFalse(report["policy"]["captureExecutionEnabled"])
        self.assertFalse(report["policy"]["rendererArtifactWritesAllowed"])
        self.assertFalse(report["policy"]["diffRuntimeBehaviorChanged"])
        self.assertTrue(report["policy"]["schemaBackedDiffRequired"])
        self.assertEqual(report["counts"]["semanticDifferenceRows"], 0)
        self.assertEqual(report["counts"]["negativeFixtureRows"], 4)
        self.assertEqual(report["counts"]["negativeFixtureSemanticDifferenceRows"], 4)
        self.assertEqual(report["counts"]["rejectedNegativeFixtureRows"], 4)
        self.assertEqual(report["counts"]["semanticKeyRows"], 6)
        self.assertEqual(report["counts"]["negativeFixtureCoverageRows"], 4)
        self.assertEqual(
            [row["key"] for row in report["semanticPolicy"]["semanticKeys"]],
            ["batch", "status", "validationStatus", "expectedError", "counts", "rows"],
        )
        self.assertEqual([row["key"] for row in report["semanticPolicy"]["semanticKeys"] if row["negativeFixtureCoverageRequired"]], ["validationStatus", "expectedError", "counts", "rows"])
        self.assertTrue(all(len(row["rationale"]) >= 24 for row in report["semanticPolicy"]["semanticKeys"]))
        self.assertEqual(report["counts"]["rendererArtifactWriteRows"], 0)
        self.assertIn("Screenshot Smoke Preflight Batch Result Diff Contract", doc)
        self.assertIn("Semantic Policy", doc)
        self.assertIn("Negative Fixtures", doc)

    def test_screenshot_smoke_preflight_batch_result_diff_contract_rejects_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_batch_result_diff_contract import validate_dependencies, validate_source

        source = json.loads(
            (ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json").read_text(
                encoding="utf-8"
            )
        )
        source["policy"]["captureExecutionEnabled"] = True
        source["policy"]["rendererArtifactWritesAllowed"] = True
        source["policy"]["diffRuntimeBehaviorChanged"] = True
        source["policy"]["schemaBackedDiffRequired"] = False
        source["semanticPolicy"]["semanticKeys"].append(dict(source["semanticPolicy"]["semanticKeys"][0]))
        source["semanticPolicy"]["semanticKeys"][0]["rationale"] = "too short"
        source["semanticPolicy"]["semanticKeys"][0]["commercialRelevance"] = "useful"
        source["semanticPolicy"]["requiredNegativeFixtureCoverage"][0]["semanticKey"] = "notARealSemanticKey"
        source["semanticPolicy"]["requiredNegativeFixtureCoverage"][1]["negativeFixtureRow"] = source["semanticPolicy"]["requiredNegativeFixtureCoverage"][0]["negativeFixtureRow"]
        source["diffRows"][0]["diffCommand"] = "python tools/render_graph/wrong.py --check"
        source["diffRows"][0]["commercialRelevance"] = "useful"
        source["diffRows"][0]["expectedSemanticDifferences"] = 99
        source["diffRows"][0]["acceptedDifferences"] = 1
        source["diffRows"][0]["blockedDifferences"] = 1
        source["diffRows"][0]["captureExecutionEnabled"] = True
        source["diffRows"][0]["rendererArtifactWrite"] = True
        source["diffRows"][0]["researchOnly"] = True
        for row in source["negativeFixtureRows"]:
            row["diffCommand"] = "python tools/render_graph/wrong.py --check"
            row["commercialRelevance"] = "useful"
            row["expectedSemanticDifferences"] = 0
            row["expectedRejectionReason"] = "accepted"
            row["captureExecutionEnabled"] = True
            row["rendererArtifactWrite"] = True
            row["researchOnly"] = True
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)

        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.policy.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.policy.rendererArtifactWritesAllowed must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.policy.diffRuntimeBehaviorChanged must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.policy.schemaBackedDiffRequired must be true", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys contains duplicate keys", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys.batch.rationale must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.semanticKeys.batch.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage contains duplicate negative fixture rows", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage.notARealSemanticKey must reference a semantic key", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.semanticPolicy.requiredNegativeFixtureCoverage must match required semantic key order", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows must match semantic policy coverage order", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.diffCommand must match generator check command", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.commercialRelevance must be concrete", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.expectedSemanticDifferences must be 0", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.acceptedDifferences must be 0", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.blockedDifferences must be 0", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.captureExecutionEnabled must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.rendererArtifactWrite must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.researchOnly must be false", source_errors)
        for row_id in (
            "default-smoke-batch-result-validation-status-drift-negative-fixture",
            "default-smoke-batch-result-counts-drift-negative-fixture",
            "default-smoke-batch-result-rows-drift-negative-fixture",
            "default-smoke-batch-result-expected-error-drift-negative-fixture",
        ):
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.diffCommand must match generator check command", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.commercialRelevance must be concrete", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedSemanticDifferences must be at least 1", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedRejectionReason must be semantic-drift-not-accepted", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.captureExecutionEnabled must be false", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.rendererArtifactWrite must be false", source_errors)
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.researchOnly must be false", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows.default-smoke-batch-result-self-diff.expectedSemanticDifferences must match computed diff", dependency_errors)
        for row_id in (
            "default-smoke-batch-result-validation-status-drift-negative-fixture",
            "default-smoke-batch-result-counts-drift-negative-fixture",
            "default-smoke-batch-result-rows-drift-negative-fixture",
            "default-smoke-batch-result-expected-error-drift-negative-fixture",
        ):
            self.assertIn(f"screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows.{row_id}.expectedSemanticDifferences must match computed diff", dependency_errors)

    def test_screenshot_smoke_preflight_batch_result_diff_schema_rejects_malformed_rows(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_screenshot_smoke_preflight_batch_result_diff_contract import (
            build_report,
            validate_generated,
            validate_source,
        )

        source_path = ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"
        source = json.loads(source_path.read_text(encoding="utf-8"))
        del source["diffRows"][0]["baseline"]
        source["diffRows"][0]["unexpectedField"] = True
        del source["negativeFixtureRows"][0]["expectedRejectionReason"]
        source["negativeFixtureRows"][0]["unexpectedField"] = True
        source_errors = validate_source(source)

        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows[0] missing required property baseline", source_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContractSource.diffRows[0] has unexpected property unexpectedField", source_errors)
        self.assertIn(
            "screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows[0] missing required property expectedRejectionReason",
            source_errors,
        )
        self.assertIn(
            "screenshotSmokePreflightBatchResultDiffContractSource.negativeFixtureRows[0] has unexpected property unexpectedField",
            source_errors,
        )

        valid_source = json.loads(source_path.read_text(encoding="utf-8"))
        report = build_report(valid_source, source_path)
        report["diffRows"][0]["unexpectedField"] = True
        report["negativeFixtureRows"][0]["expectedSemanticDifferences"] = 0
        generated_errors = validate_generated(report)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContract.diffRows[0] has unexpected property unexpectedField", generated_errors)
        self.assertIn("screenshotSmokePreflightBatchResultDiffContract.negativeFixtureRows[0].expectedSemanticDifferences must be at least 1", generated_errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_index_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_index.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["semanticKeyRows"], 6)
        self.assertEqual(result["negativeCoverageRequiredRows"], 4)
        self.assertEqual(result["negativeFixtureCoverageRows"], 4)
        self.assertEqual(result["uncoveredRequiredRows"], 0)
        self.assertEqual(result["captureExecutionRows"], 0)
        self.assertEqual(result["rendererArtifactWriteRows"], 0)
        self.assertEqual(result["hashProvenanceRows"], 3)
        report = json.loads((ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.schema.json")
        self.assertEqual(report["counts"]["semanticKeyRows"], 6)
        self.assertEqual(report["counts"]["negativeCoverageRequiredRows"], 4)
        self.assertEqual(report["counts"]["uncoveredRequiredRows"], 0)
        self.assertEqual(report["sourceSummary"]["id"], "phase-9-screenshot-smoke-preflight-batch-result-diff-contract")
        self.assertEqual(
            report["sourceSummary"]["sourceContract"],
            "data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json",
        )
        self.assertRegex(report["sourceSummary"]["sourceContractSha256"], SHA256_RE)
        self.assertRegex(report["sourceSummary"]["sourceDataContractSha256"], SHA256_RE)
        self.assertRegex(report["sourceSummary"]["sourceArtifactManifestSha256"], SHA256_RE)
        self.assertEqual(report["sourceSummary"]["diffRows"], 1)
        self.assertEqual(report["sourceSummary"]["negativeFixtureRows"], 4)
        self.assertEqual(report["sourceSummary"]["semanticKeyRows"], 6)
        self.assertEqual(report["sourceSummary"]["negativeFixtureCoverageRows"], 4)
        self.assertEqual(report["sourceSummary"]["semanticDifferenceRows"], 0)
        self.assertEqual(report["counts"]["hashProvenanceRows"], 3)
        self.assertEqual(
            [row["hashField"] for row in report["hashProvenanceRows"]],
            ["sourceContractSha256", "sourceDataContractSha256", "sourceArtifactManifestSha256"],
        )
        self.assertEqual(
            [row["owningGate"] for row in report["hashProvenanceRows"]],
            [
                "screenshotSmokePreflightDiffSemanticPolicyIndex",
                "screenshotSmokePreflightBatchResultDiffContract",
                "screenshotSmokePreflightBatchResultArtifactManifest",
            ],
        )
        for row in report["hashProvenanceRows"]:
            self.assertRegex(row["sha256"], SHA256_RE)
            self.assertGreaterEqual(len(row["purpose"]), 24)
            self.assertGreaterEqual(len(row["driftRisk"]), 24)
        self.assertTrue(any(row["key"] == "expectedError" and row["negativeFixtureRow"] for row in report["semanticKeyRows"]))
        self.assertIn("Screenshot Smoke Preflight Diff Semantic Policy Index", doc)
        self.assertIn("Source contract id", doc)
        self.assertIn("Hash Provenance", doc)

    def test_screenshot_smoke_preflight_diff_semantic_policy_index_rejects_policy_drift(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_index import validate_report

        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json").read_text(
                encoding="utf-8"
            )
        )
        expected_source_contract_sha256 = report["sourceSummary"]["sourceContractSha256"]
        expected_source_data_contract_sha256 = report["sourceSummary"]["sourceDataContractSha256"]
        expected_source_artifact_manifest_sha256 = report["sourceSummary"]["sourceArtifactManifestSha256"]
        report["counts"]["uncoveredRequiredRows"] = 1
        report["counts"]["captureExecutionRows"] = 1
        report["counts"]["rendererArtifactWriteRows"] = 1
        report["sourceSummary"]["diffRows"] = 2
        report["sourceSummary"]["sourceContract"] = "data/render-graph/unreviewed-drift.json"
        report["sourceSummary"]["sourceContractSha256"] = "0" * 64
        report["sourceSummary"]["sourceDataContractSha256"] = "1" * 64
        report["sourceSummary"]["sourceArtifactManifestSha256"] = "2" * 64
        report["hashProvenanceRows"][0]["inputPath"] = "docs/render-graph/unreviewed-drift.json"
        for row in report["semanticKeyRows"]:
            if row["key"] == "expectedError":
                row["negativeFixtureRow"] = None
        errors = validate_report(report)

        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.uncoveredRequiredRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.captureExecutionRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.rendererArtifactWriteRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.diffRows must be 1", errors)
        self.assertIn(
            "screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.sourceContract must be data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json",
            errors,
        )
        self.assertIn(
            f"screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.sourceContractSha256 must be {expected_source_contract_sha256}",
            errors,
        )
        self.assertIn(
            f"screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.sourceDataContractSha256 must be {expected_source_data_contract_sha256}",
            errors,
        )
        self.assertIn(
            f"screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.sourceArtifactManifestSha256 must be {expected_source_artifact_manifest_sha256}",
            errors,
        )
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.hashProvenanceRows must match sourceSummary hash provenance", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.expectedError must link required negative fixture coverage", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_index_rejects_hash_provenance_degradation(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_index import validate_report

        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json").read_text(
                encoding="utf-8"
            )
        )
        report["hashProvenanceRows"][0], report["hashProvenanceRows"][1] = (
            report["hashProvenanceRows"][1],
            report["hashProvenanceRows"][0],
        )
        report["hashProvenanceRows"][0]["owningGate"] = "unowned"
        report["hashProvenanceRows"][1]["purpose"] = "too vague"
        report["hashProvenanceRows"][2]["driftRisk"] = "too vague"
        errors = validate_report(report)

        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.hashProvenanceRows[1].purpose must contain at least 24 character(s)", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.hashProvenanceRows[2].driftRisk must contain at least 24 character(s)", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.hashProvenanceRows must match sourceSummary hash provenance", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_index_rejects_source_coverage_drift(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_index import (
            build_report,
            validate_report,
        )

        diff_contract = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json").read_text(
                encoding="utf-8"
            )
        )
        diff_contract["semanticPolicy"]["requiredNegativeFixtureCoverage"] = [
            row
            for row in diff_contract["semanticPolicy"]["requiredNegativeFixtureCoverage"]
            if row["semanticKey"] != "expectedError"
        ]
        report = build_report(diff_contract)
        errors = validate_report(report)

        self.assertEqual(report["counts"]["negativeFixtureCoverageRows"], 3)
        self.assertEqual(report["counts"]["uncoveredRequiredRows"], 1)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.negativeFixtureCoverageRows must be 4", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.uncoveredRequiredRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicyIndex.expectedError must link required negative fixture coverage", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_summary.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["semanticKeyRows"], 6)
        self.assertEqual(result["negativeCoverageRequiredRows"], 4)
        self.assertEqual(result["negativeFixtureCoverageRows"], 4)
        self.assertEqual(result["uncoveredRequiredRows"], 0)
        self.assertEqual(result["hashProvenanceRows"], 3)
        self.assertEqual(result["captureExecutionRows"], 0)
        self.assertEqual(result["rendererArtifactWriteRows"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json").read_text(
                encoding="utf-8"
            )
        )
        doc = (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(report["$schema"], "schemas/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.schema.json")
        self.assertEqual(report["sourceIndex"], "docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.json")
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["citation"], "docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.json")
        self.assertGreaterEqual(len(report["reviewerSummary"]), 48)
        self.assertEqual(report["counts"]["semanticKeyRows"], 6)
        self.assertEqual(report["counts"]["negativeCoverageRequiredRows"], 4)
        self.assertEqual(report["counts"]["negativeFixtureCoverageRows"], 4)
        self.assertEqual(report["counts"]["uncoveredRequiredRows"], 0)
        self.assertEqual(report["counts"]["hashProvenanceRows"], 3)
        self.assertEqual(report["counts"]["captureExecutionRows"], 0)
        self.assertEqual(report["counts"]["rendererArtifactWriteRows"], 0)
        self.assertTrue(all(report["gates"].values()))
        self.assertEqual(
            [row["gate"] for row in report["gateReasons"]],
            [
                "coverageComplete",
                "hashProvenanceComplete",
                "runtimeUnchanged",
                "captureExecutionBlocked",
                "rendererArtifactWritesBlocked",
            ],
        )
        self.assertTrue(all(row["status"] is True for row in report["gateReasons"]))
        self.assertEqual(
            report["gateReasons"][0]["sourceFields"],
            [
                "counts.uncoveredRequiredRows",
                "counts.negativeCoverageRequiredRows",
                "counts.negativeFixtureCoverageRows",
            ],
        )
        self.assertEqual(report["gateReasons"][1]["sourceFields"], ["counts.hashProvenanceRows", "hashProvenanceRows"])
        self.assertEqual(report["gateReasons"][2]["sourceFields"], ["counts.runtimeBehaviorChanged"])
        self.assertEqual(report["gateReasons"][3]["sourceFields"], ["counts.captureExecutionRows"])
        self.assertEqual(report["gateReasons"][4]["sourceFields"], ["counts.rendererArtifactWriteRows"])
        self.assertTrue(all(len(row["reason"]) >= 24 for row in report["gateReasons"]))
        self.assertIn("Screenshot Smoke Preflight Diff Semantic Policy Summary", doc)
        self.assertIn("Hash provenance rows: `3`", doc)
        self.assertIn("| Gate | Status | Source fields | Reason |", doc)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_rejects_drift(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_summary import validate_report

        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json").read_text(
                encoding="utf-8"
            )
        )
        report["sourceIndex"] = "docs/render-graph/unreviewed-index.json"
        report["citation"] = "docs/render-graph/unreviewed-summary.json"
        report["status"] = "fail"
        report["counts"]["uncoveredRequiredRows"] = 1
        report["counts"]["hashProvenanceRows"] = 2
        report["counts"]["captureExecutionRows"] = 1
        report["counts"]["rendererArtifactWriteRows"] = 1
        report["gates"]["coverageComplete"] = False
        report["gates"]["hashProvenanceComplete"] = False
        report["gates"]["runtimeUnchanged"] = False
        report["gates"]["captureExecutionBlocked"] = False
        report["gates"]["rendererArtifactWritesBlocked"] = False
        report["gateReasons"][0], report["gateReasons"][1] = report["gateReasons"][1], report["gateReasons"][0]
        report["gateReasons"][0]["gate"] = "unreviewedGate"
        report["gateReasons"][1]["status"] = False
        report["gateReasons"][2]["sourceFields"] = ["counts.unreviewedRuntimeField"]
        errors = validate_report(report)

        self.assertIn(
            "screenshotSmokePreflightDiffSemanticPolicySummary.sourceIndex must be docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.json",
            errors,
        )
        self.assertIn(
            "screenshotSmokePreflightDiffSemanticPolicySummary.citation must be docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.json",
            errors,
        )
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.uncoveredRequiredRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.hashProvenanceRows must be 3", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.captureExecutionRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.rendererArtifactWriteRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.coverageComplete must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.hashProvenanceComplete must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.runtimeUnchanged must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.captureExecutionBlocked must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.rendererArtifactWritesBlocked must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must match gate order", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.unreviewedGate must reference a known gate", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.runtimeUnchanged.status must match gate status", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.runtimeUnchanged.sourceFields must match source counts", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.status must be pass", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_rejects_source_index_drift(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_summary import (
            build_report,
            validate_report,
        )

        index = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json").read_text(
                encoding="utf-8"
            )
        )
        index["counts"]["negativeFixtureCoverageRows"] = 3
        index["counts"]["uncoveredRequiredRows"] = 1
        index["counts"]["hashProvenanceRows"] = 2
        index["counts"]["runtimeBehaviorChanged"] = True
        index["counts"]["captureExecutionRows"] = 1
        index["counts"]["rendererArtifactWriteRows"] = 1
        index["hashProvenanceRows"].pop()
        report = build_report(index)
        errors = validate_report(report)

        self.assertEqual(report["status"], "fail")
        self.assertFalse(report["gates"]["coverageComplete"])
        self.assertFalse(report["gates"]["hashProvenanceComplete"])
        self.assertFalse(report["gates"]["runtimeUnchanged"])
        self.assertFalse(report["gates"]["captureExecutionBlocked"])
        self.assertFalse(report["gates"]["rendererArtifactWritesBlocked"])
        self.assertEqual([row["status"] for row in report["gateReasons"]], [False, False, False, False, False])
        self.assertIn("3 linked negative fixture row(s) cover 4 required row(s)", report["gateReasons"][0]["reason"])
        self.assertIn("2 counted hash provenance row(s)", report["gateReasons"][1]["reason"])
        self.assertIn("Runtime behavior changed is `True`", report["gateReasons"][2]["reason"])
        self.assertIn("1 capture execution row(s)", report["gateReasons"][3]["reason"])
        self.assertIn("1 renderer artifact write row(s)", report["gateReasons"][4]["reason"])
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.negativeFixtureCoverageRows must be 4", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.uncoveredRequiredRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.hashProvenanceRows must be 3", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.captureExecutionRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.rendererArtifactWriteRows must be 0", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.coverageComplete must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.hashProvenanceComplete must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.runtimeUnchanged must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.captureExecutionBlocked must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.rendererArtifactWritesBlocked must be true", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.status must be pass", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_rejects_reason_row_cardinality_drift(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_summary import validate_report

        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json").read_text(
                encoding="utf-8"
            )
        )
        report["gateReasons"] = [row for row in report["gateReasons"] if row["gate"] != "runtimeUnchanged"]
        report["gateReasons"].append(dict(report["gateReasons"][0]))
        errors = validate_report(report)

        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must match gate order", errors)
        self.assertNotIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must contain at least 5 item(s)", errors)

        report["gateReasons"] = [row for row in report["gateReasons"] if row["gate"] != "rendererArtifactWritesBlocked"]
        errors = validate_report(report)

        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must contain at least 5 item(s)", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must match gate order", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_rejects_reason_text_degradation(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_summary import validate_report

        report = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json").read_text(
                encoding="utf-8"
            )
        )
        report["gateReasons"][0]["reason"] = "too vague"
        report["gateReasons"][1]["sourceFields"] = []
        report["gateReasons"][2]["sourceFields"] = ["counts.unreviewedRuntimeField"]
        errors = validate_report(report)

        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons[0].reason must contain at least 24 character(s)", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons[1].sourceFields must contain at least 1 item(s)", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.hashProvenanceComplete.sourceFields must match source counts", errors)
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.runtimeUnchanged.sourceFields must match source counts", errors)

    def test_screenshot_smoke_preflight_diff_semantic_policy_summary_markdown_is_citeable(self) -> None:
        from tools.render_graph.generate_screenshot_smoke_preflight_diff_semantic_policy_summary import (
            build_report,
            render_markdown,
        )

        index = json.loads(
            (ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json").read_text(
                encoding="utf-8"
            )
        )
        report = build_report(index)
        doc = render_markdown(report)

        self.assertTrue(doc.startswith("# Screenshot Smoke Preflight Diff Semantic Policy Summary\n\n"))
        self.assertIn(
            "Generated from `docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.json`. Do not hand-edit.",
            doc,
        )
        for line in (
            "- Status: `pass`",
            "- Citation: `docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.json`",
            "- Semantic key rows: `6`",
            "- Required negative coverage rows: `4`",
            "- Linked negative fixture rows: `4`",
            "- Uncovered required rows: `0`",
            "- Hash provenance rows: `3`",
            "- Capture execution rows: `0`",
            "- Renderer artifact write rows: `0`",
            "## Gates",
            "| Gate | Status | Source fields | Reason |",
            "|---|---|---|---|",
            "| `coverageComplete` | `True` | `counts.uncoveredRequiredRows`, `counts.negativeCoverageRequiredRows`, `counts.negativeFixtureCoverageRows` | 4 linked negative fixture row(s) cover 4 required row(s), with 0 uncovered required row(s). |",
            "| `hashProvenanceComplete` | `True` | `counts.hashProvenanceRows`, `hashProvenanceRows` | 3 counted hash provenance row(s) and 3 materialized provenance row(s) are present. |",
            "| `runtimeUnchanged` | `True` | `counts.runtimeBehaviorChanged` | Runtime behavior changed is `False` in the source index. |",
            "| `captureExecutionBlocked` | `True` | `counts.captureExecutionRows` | 0 capture execution row(s) are enabled in the source index. |",
            "| `rendererArtifactWritesBlocked` | `True` | `counts.rendererArtifactWriteRows` | 0 renderer artifact write row(s) are enabled in the source index. |",
        ):
            self.assertIn(line, doc)
        self.assertTrue(doc.endswith("\n"))

    def test_phase8_vfx_sequencing_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase8_vfx_sequencing_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeVfxBehaviorChanged"])
        self.assertEqual(result["runtimeReadyRequirements"], 0)
        self.assertEqual(result["runtimeReadySequenceFields"], 0)
        self.assertEqual(result["runtimeReadyTrackTypes"], 0)
        self.assertEqual(result["runtimeReadyRequirementBackends"], 0)
        self.assertEqual(result["runtimeReadySampleSequences"], 0)
        self.assertEqual(result["runtimeReadyTimingRows"], 0)
        self.assertEqual(result["runtimeReadyEasingRows"], 0)
        self.assertEqual(result["runtimeReadyCompositionRows"], 0)
        self.assertEqual(result["runtimeReadyValidationBackends"], 0)
        report = json.loads((ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["$schema"], "schemas/qa/phase8-vfx-sequencing-acceptance-report.schema.json")
        self.assertEqual(report["milestone"]["id"], "phase-8-vfx-sequencing")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertEqual(report["gates"]["vfxSequencingRequirements"]["status"], "pass")
        self.assertEqual(report["gates"]["vfxSequenceSchemaValidation"]["status"], "pass")
        self.assertEqual(report["counts"]["requirementRows"], 5)
        self.assertEqual(report["counts"]["sequenceSchemaFields"], 8)
        self.assertEqual(report["counts"]["trackTypeRows"], 5)
        self.assertEqual(report["counts"]["requirementBackendParityRows"], 3)
        self.assertEqual(report["counts"]["sampleSequences"], 3)
        self.assertEqual(report["counts"]["timingValidationRows"], 4)
        self.assertEqual(report["counts"]["schemaFieldsCovered"], 8)
        self.assertEqual(report["counts"]["trackTypesCovered"], 5)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 95)

    def test_phase8_vfx_sequencing_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase8_vfx_sequencing_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["milestone"]["runtimeVfxBehaviorChanged"] = True
        report["milestone"]["runtimeReadyRequirements"] = 1
        report["milestone"]["runtimeReadyValidationBackends"] = 1
        report["gates"]["vfxSequenceSchemaValidation"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase8VfxSequencingAcceptanceReport.runtimeVfxBehaviorChanged must remain false", errors)
        self.assertIn("phase8VfxSequencingAcceptanceReport.runtimeReadyRequirements must remain 0", errors)
        self.assertIn("phase8VfxSequencingAcceptanceReport.runtimeReadyValidationBackends must remain 0", errors)
        self.assertIn("phase8VfxSequencingAcceptanceReport.vfxSequenceSchemaValidation must pass", errors)

    def test_phase8_vfx_sequencing_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase8_vfx_sequencing_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase8-vfx-sequencing-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeVfxBehaviorChanged": False,
                "runtimeReadyRequirements": 0,
                "runtimeReadySequenceFields": 0,
                "runtimeReadyTrackTypes": 0,
                "runtimeReadyRequirementBackends": 0,
                "runtimeReadySampleSequences": 0,
                "runtimeReadyTimingRows": 0,
                "runtimeReadyEasingRows": 0,
                "runtimeReadyCompositionRows": 0,
                "runtimeReadyValidationBackends": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase8-vfx-sequencing-acceptance-report.json",
                "markdown": "build/qa/phase8-vfx-sequencing-acceptance-report.md",
                "readyToAccept": True,
                "runtimeVfxBehaviorChanged": False,
                "runtimeReadyRequirements": 0,
                "runtimeReadySequenceFields": 0,
                "runtimeReadyTrackTypes": 0,
                "runtimeReadyRequirementBackends": 0,
                "runtimeReadySampleSequences": 0,
                "runtimeReadyTimingRows": 0,
                "runtimeReadyEasingRows": 0,
                "runtimeReadyCompositionRows": 0,
                "runtimeReadyValidationBackends": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase9_developer_tools_platform_acceptance_report_generates_blocked_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["acceptanceStatus"], "blocked")
        self.assertFalse(result["readyToAccept"])
        self.assertEqual(result["roadmapStatus"], "planned")
        self.assertEqual(result["commandRows"], 648)
        self.assertEqual(result["executableCommandRows"], 0)
        self.assertEqual(result["blockedCommandRows"], 648)
        self.assertEqual(result["blockerRows"], 4)
        report = json.loads((ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json").read_text(encoding="utf-8"))
        doc = (ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/qa/phase9-developer-tools-platform-acceptance-report.schema.json")
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["milestone"]["id"], "phase-9-developer-tools-platform")
        self.assertEqual(report["milestone"]["roadmapStatus"], "planned")
        self.assertFalse(report["milestone"]["readyToAccept"])
        self.assertEqual(report["milestone"]["executableCommandRows"], 0)
        self.assertEqual(report["gates"]["captureExecution"]["status"], "blocked")
        self.assertEqual(report["counts"]["captureModes"], 24)
        self.assertEqual(report["counts"]["commandRows"], 648)
        self.assertEqual(report["counts"]["executableCommandRows"], 0)
        self.assertEqual(report["counts"]["runnerCapabilityRows"], 12)
        self.assertEqual(report["counts"]["runnerImplementedExecutionCapabilities"], 0)
        self.assertEqual(report["counts"]["runnerArtifactWriteCapabilitiesEnabled"], 0)
        self.assertEqual(report["counts"]["preflightRequestFieldRows"], 16)
        self.assertEqual(report["counts"]["preflightAllowUnknownRows"], 3)
        self.assertEqual(report["counts"]["preflightExecutableRows"], 0)
        self.assertEqual(report["counts"]["preflightArtifactWriteRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightFixtureRows"], 12)
        self.assertEqual(report["counts"]["preflightPositiveFixtureRows"], 4)
        self.assertEqual(report["counts"]["preflightNegativeFixtureRows"], 8)
        self.assertEqual(report["counts"]["preflightExpectedErrorRows"], 8)
        self.assertEqual(report["counts"]["preflightExecutableFixtureRows"], 0)
        self.assertEqual(report["counts"]["preflightArtifactWriteFixtureRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightValidatorRuleRows"], 8)
        self.assertEqual(report["counts"]["preflightValidatorResultRows"], 12)
        self.assertEqual(report["counts"]["preflightValidatorPassRows"], 4)
        self.assertEqual(report["counts"]["preflightValidatorFailRows"], 8)
        self.assertEqual(report["counts"]["preflightValidatorExecutableRows"], 0)
        self.assertEqual(report["counts"]["preflightValidatorArtifactWriteRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightValidatorCliRows"], 4)
        self.assertEqual(report["counts"]["preflightValidatorPositiveCliRows"], 2)
        self.assertEqual(report["counts"]["preflightValidatorNegativeCliRows"], 2)
        self.assertEqual(report["counts"]["preflightValidatorExecutableCliRows"], 0)
        self.assertEqual(report["counts"]["preflightValidatorArtifactWriteCliRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightRequestInstanceRows"], 2)
        self.assertEqual(report["counts"]["preflightPositiveRequestInstanceRows"], 1)
        self.assertEqual(report["counts"]["preflightNegativeRequestInstanceRows"], 1)
        self.assertEqual(report["counts"]["preflightExecutableRequestInstanceRows"], 0)
        self.assertEqual(report["counts"]["preflightArtifactWriteRequestInstanceRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightRequestBatchRows"], 1)
        self.assertEqual(report["counts"]["preflightRequestBatchReferencedRows"], 2)
        self.assertEqual(report["counts"]["preflightNegativeRequestBatchRows"], 1)
        self.assertEqual(report["counts"]["preflightExecutableRequestBatchRows"], 0)
        self.assertEqual(report["counts"]["preflightArtifactWriteRequestBatchRowsEnabled"], 0)
        self.assertEqual(report["counts"]["preflightBatchResultArtifactRows"], 1)
        self.assertEqual(report["counts"]["preflightBatchPersistedDryRunRows"], 1)
        self.assertEqual(report["counts"]["preflightBatchCaptureArtifactRows"], 0)
        self.assertEqual(report["counts"]["preflightBatchRendererArtifactWriteRows"], 0)
        self.assertEqual(report["counts"]["preflightBatchResultDiffRows"], 1)
        self.assertEqual(report["counts"]["preflightBatchSemanticKeyRows"], 6)
        self.assertEqual(report["counts"]["preflightBatchNegativeDiffCoverageRows"], 4)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyKeyRows"], 6)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyRequiredCoverageRows"], 4)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyCoverageRows"], 4)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyUncoveredRequiredRows"], 0)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyCaptureExecutionRows"], 0)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicyRendererArtifactWriteRows"], 0)
        self.assertEqual(report["gates"]["screenshotSmokePreflightDiffSemanticPolicySummary"]["status"], "pass")
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryKeyRows"], 6)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryRequiredCoverageRows"], 4)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryCoverageRows"], 4)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryUncoveredRequiredRows"], 0)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryHashProvenanceRows"], 3)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryCaptureExecutionRows"], 0)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryRendererArtifactWriteRows"], 0)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryReasonRows"], 5)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryPassingReasonRows"], 5)
        self.assertEqual(report["counts"]["preflightDiffSemanticPolicySummaryReasonSourceFieldRows"], 8)
        self.assertEqual(report["counts"]["preflightBatchSemanticDifferenceRows"], 0)
        self.assertEqual(report["counts"]["preflightBatchAcceptedDifferenceRows"], 0)
        self.assertEqual(report["counts"]["preflightBatchNegativeDiffFixtureRows"], 4)
        self.assertEqual(report["counts"]["preflightBatchRejectedNegativeDiffFixtureRows"], 4)
        self.assertEqual(report["counts"]["preflightBatchNegativeDiffFixtureSemanticDifferenceRows"], 4)
        self.assertEqual(report["counts"]["preflightBatchDiffCaptureExecutionRows"], 0)
        self.assertEqual(report["counts"]["preflightBatchDiffRendererArtifactWriteRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyGeneratedGateRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyMissingGeneratedGateRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyCommandRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyMissingCommandRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyBlankCommandRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyCommandTableRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyPassRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyBlockedRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyFailRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyMissingStatusRows"], 0)
        self.assertEqual(report["counts"]["validatorGatePolicyNormalizedCommandRows"], 18)
        self.assertEqual(report["counts"]["validatorGatePolicyCommandHashRows"], 18)
        self.assertEqual(report["counts"]["blockerRows"], 4)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 100)
        self.assertIn("docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.json", report["artifacts"])
        self.assertEqual(
            report["validatorGatePolicy"]["source"],
            "data/render-graph/phase9-developer-tools-platform-acceptance-skeleton.json",
        )
        self.assertEqual(
            report["validatorGatePolicy"]["rowsDigest"],
            "7d32e4e700e307ae13d075fb41bea1183394a556f12464a078eaeb70abb8385e",
        )
        self.assertEqual(
            report["validatorGatePolicy"]["rowsDigestProvenance"],
            {
                "algorithm": "sha256",
                "canonicalization": "json.dumps(sort_keys=True,separators=(',',':'))",
                "digestSource": "validatorGatePolicy.rows",
                "rowCount": 18,
            },
        )
        self.assertEqual(
            report["validatorGatePolicy"]["rowsDigestCheckCommand"],
            "python tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest",
        )
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary", report["validatorGatePolicy"]["passOrBlockedGateIds"])
        self.assertEqual(report["counts"]["validatorGatePolicyMaterializedRows"], 18)
        self.assertEqual(len(report["validatorGatePolicy"]["rows"]), 18)
        self.assertEqual(
            [row["gateId"] for row in report["validatorGatePolicy"]["rows"]],
            report["validatorGatePolicy"]["passOrBlockedGateIds"],
        )
        self.assertEqual(
            report["validatorGatePolicy"]["rows"][0],
            {
                "gateId": "roadmapMilestone",
                "status": "pass",
                "command": "python tools/roadmap/validate_roadmap.py",
                "normalizedCommand": "python tools/roadmap/validate_roadmap.py",
                "commandHash": "4dc49659846110a187e7dbd12bf698c1e2144df005927af43de6217d291a4c69",
                "hasGeneratedGate": True,
                "hasCommand": True,
            },
        )
        self.assertEqual(
            report["validatorGatePolicy"]["rows"][-1],
            {
                "gateId": "reportContract",
                "status": "pass",
                "command": "python tools/check_report_contract.py",
                "normalizedCommand": "python tools/check_report_contract.py",
                "commandHash": "9bbc19d122983d697c43344ecf5eb3ed2a5695605278e87bd7a5eca27d99d66b",
                "hasGeneratedGate": True,
                "hasCommand": True,
            },
        )
        self.assertIn("validatorGatePolicy", json.loads((ROOT / "data" / "render-graph" / "phase9-developer-tools-platform-acceptance-skeleton.json").read_text(encoding="utf-8")))
        self.assertIn("Phase 9 Developer Tools Platform Acceptance Report", doc)
        self.assertIn("Ready to accept: `False`", doc)
        self.assertIn("## Validator Gate Policy", doc)
        self.assertIn("- Source: `data/render-graph/phase9-developer-tools-platform-acceptance-skeleton.json`", doc)
        self.assertIn("- Rows digest: `7d32e4e700e307ae13d075fb41bea1183394a556f12464a078eaeb70abb8385e`", doc)
        self.assertIn("- Rows digest algorithm: `sha256`", doc)
        self.assertIn("- Rows digest canonicalization: `json.dumps(sort_keys=True,separators=(',',':'))`", doc)
        self.assertIn("- Rows digest source: `validatorGatePolicy.rows`", doc)
        self.assertIn("- Rows digest row count: `18`", doc)
        self.assertIn(
            "- Rows digest check command: `python tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest`",
            doc,
        )
        self.assertIn("  - `screenshotSmokePreflightDiffSemanticPolicySummary`", doc)
        self.assertIn("| Policy gate | Status | Repro command |", doc)
        self.assertIn("| `roadmapMilestone` | `pass` | `python tools/roadmap/validate_roadmap.py` |", doc)
        self.assertIn(
            "| `screenshotSmokePreflightDiffSemanticPolicySummary` | `pass` | `python tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_summary.py --check` |",
            doc,
        )
        self.assertIn("| `qualityGate` | `pass` | `python tools/quality_gate.py` |", doc)
        self.assertIn("- `validatorGatePolicyRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyGeneratedGateRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyMissingGeneratedGateRows`: 0", doc)
        self.assertIn("- `validatorGatePolicyCommandRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyMissingCommandRows`: 0", doc)
        self.assertIn("- `validatorGatePolicyBlankCommandRows`: 0", doc)
        self.assertIn("- `validatorGatePolicyCommandTableRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyMaterializedRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyNormalizedCommandRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyCommandHashRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyPassRows`: 18", doc)
        self.assertIn("- `validatorGatePolicyBlockedRows`: 0", doc)
        self.assertIn("- `validatorGatePolicyFailRows`: 0", doc)
        self.assertIn("- `validatorGatePolicyMissingStatusRows`: 0", doc)
        self.assertIn("- `preflightDiffSemanticPolicySummaryReasonRows`: 5", doc)
        self.assertIn("- `preflightDiffSemanticPolicySummaryPassingReasonRows`: 5", doc)
        self.assertIn("- `preflightDiffSemanticPolicySummaryReasonSourceFieldRows`: 8", doc)

    def test_phase9_developer_tools_platform_presentation_policy_is_schema_backed(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            PRESENTATION_POLICY,
            load_presentation_policy,
            validate_presentation_policy,
        )

        policy = load_presentation_policy()

        self.assertEqual(PRESENTATION_POLICY.relative_to(ROOT).as_posix(), "data/render-graph/phase9-developer-tools-platform-presentation-policy.json")
        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(policy["markdown"]["title"], "Phase 9 Developer Tools Platform Acceptance Report")
        self.assertEqual(len(policy["cliSummary"]["fields"]), 12)
        self.assertEqual(len(policy["cliSummary"]["policyDigestFields"]), 6)

    def test_qa_report_presentation_policy_inventory_is_schema_backed(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_qa_report_presentation_policy_inventory import (
            build_inventory,
            validate_inventory,
        )

        inventory = build_inventory()

        self.assertEqual(validate_inventory(inventory), [])
        self.assertEqual(inventory["$schema"], "schemas/qa/qa-report-presentation-policy-inventory.schema.json")
        self.assertEqual(inventory["counts"]["totalRows"], 19)
        self.assertEqual(inventory["counts"]["policyBackedRows"], 19)
        self.assertEqual(inventory["counts"]["hardcodedRows"], 0)
        self.assertEqual(inventory["counts"]["partialRows"], 0)
        self.assertEqual(inventory["counts"]["highPriorityHardcodedRows"], 0)
        rows = {row["id"]: row for row in inventory["rows"]}
        self.assertEqual(rows["qualityGate"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["asyncMeasurementIngestionReport"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["asyncSchedulerCoreReadiness"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["assetBuildReportInstanceContract"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["assetBuildReportSchemaFoundation"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["featureAsyncComputeAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["featureBindlessBoundedFallbackAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["featureFrameGraphAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["featureVrsAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase1FrameGraphAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase1AsyncComputeCoreAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase2ResourceBindingArchitectureAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase3PipelineShaderArchitectureAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase4CommercialVisualBaselineAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase5ContentPipelineFoundationAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase6VisibilityGpuWorkSubmissionAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase7ImageQualityPipelineAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase8VfxSequencingAcceptance"]["policyStatus"], "policyBacked")
        self.assertEqual(rows["phase9DeveloperToolsPlatformAcceptance"]["policyStatus"], "policyBacked")

    def test_phase3_pipeline_shader_architecture_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase3_pipeline_shader_architecture_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase3-pipeline-shader-architecture-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimePipelineBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "runtimeReadyVariantFamilies": 0,
                "runtimeReadyInterfaces": 0,
                "runtimeReadyVariantCaches": 0,
                "runtimeReadyBackendCaches": 0,
                "runtimeReadyVariantStates": 0,
                "runtimeReadyBackendStates": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase3-pipeline-shader-architecture-acceptance-report.json",
                "markdown": "build/qa/phase3-pipeline-shader-architecture-acceptance-report.md",
                "readyToAccept": True,
                "runtimePipelineBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "runtimeReadyVariantFamilies": 0,
                "runtimeReadyInterfaces": 0,
                "runtimeReadyVariantCaches": 0,
                "runtimeReadyBackendCaches": 0,
                "runtimeReadyVariantStates": 0,
                "runtimeReadyBackendStates": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase4_commercial_visual_baseline_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase4_commercial_visual_baseline_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase4-commercial-visual-baseline-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeVisualBehaviorChanged": False,
                "runtimeReadyFeatureGroups": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyScenarios": 0,
                "runtimeReadyCategories": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase4-commercial-visual-baseline-acceptance-report.json",
                "markdown": "build/qa/phase4-commercial-visual-baseline-acceptance-report.md",
                "readyToAccept": True,
                "runtimeVisualBehaviorChanged": False,
                "runtimeReadyFeatureGroups": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyScenarios": 0,
                "runtimeReadyCategories": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase5_content_pipeline_foundation_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase5_content_pipeline_foundation_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase5-content-pipeline-foundation-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeAssetLoadingBehaviorChanged": False,
                "runtimeReadySourceCategories": 0,
                "runtimeReadyDerivedCategories": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyToolInputs": 0,
                "runtimeReadyBuildRows": 0,
                "runtimeReadyHashRows": 0,
                "runtimeReadyReportRows": 0,
                "runtimeReadySampleReports": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase5-content-pipeline-foundation-acceptance-report.json",
                "markdown": "build/qa/phase5-content-pipeline-foundation-acceptance-report.md",
                "readyToAccept": True,
                "runtimeAssetLoadingBehaviorChanged": False,
                "runtimeReadySourceCategories": 0,
                "runtimeReadyDerivedCategories": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyToolInputs": 0,
                "runtimeReadyBuildRows": 0,
                "runtimeReadyHashRows": 0,
                "runtimeReadyReportRows": 0,
                "runtimeReadySampleReports": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase6_visibility_gpu_work_submission_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase6_visibility_gpu_work_submission_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase6-visibility-gpu-work-submission-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeVisibilityBehaviorChanged": False,
                "runtimeSubmissionBehaviorChanged": False,
                "runtimeTelemetryBehaviorChanged": False,
                "runtimeReadyVisibilityCategories": 0,
                "runtimeReadySubmissionWorkItems": 0,
                "runtimeReadyTelemetryRows": 0,
                "runtimeReadyInventoryBackends": 0,
                "runtimeReadyFixtureRows": 0,
                "runtimeReadyFixtureBackends": 0,
                "runtimeReadyTelemetryMetricRows": 0,
                "runtimeReadyTelemetryBackends": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase6-visibility-gpu-work-submission-acceptance-report.json",
                "markdown": "build/qa/phase6-visibility-gpu-work-submission-acceptance-report.md",
                "readyToAccept": True,
                "runtimeVisibilityBehaviorChanged": False,
                "runtimeSubmissionBehaviorChanged": False,
                "runtimeTelemetryBehaviorChanged": False,
                "runtimeReadyVisibilityCategories": 0,
                "runtimeReadySubmissionWorkItems": 0,
                "runtimeReadyTelemetryRows": 0,
                "runtimeReadyInventoryBackends": 0,
                "runtimeReadyFixtureRows": 0,
                "runtimeReadyFixtureBackends": 0,
                "runtimeReadyTelemetryMetricRows": 0,
                "runtimeReadyTelemetryBackends": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase9_developer_tools_platform_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            summary_payload,
        )

        report = {
            "status": "blocked",
            "milestone": {
                "readyToAccept": False,
                "roadmapStatus": "planned",
            },
            "counts": {
                "commandRows": 648,
                "executableCommandRows": 0,
                "blockedCommandRows": 648,
                "blockerRows": 4,
            },
            "gates": {
                "qualityGate": {},
                "roadmapMilestone": {},
            },
            "validatorGatePolicy": {
                "rowsDigest": "abc",
                "rowsDigestProvenance": {"algorithm": "sha256"},
                "rows": [{}, {}],
            },
        }
        fields = [
            {"key": "state", "source": "report.status"},
            {"key": "rows", "source": "counts.commandRows"},
            {"key": "gateNames", "source": "gates.sorted"},
        ]

        self.assertEqual(
            summary_payload(report, True, fields),
            {
                "state": "blocked",
                "rows": 648,
                "gateNames": ["qualityGate", "roadmapMilestone"],
            },
        )

    def test_phase9_developer_tools_platform_markdown_rejects_hardcoded_presentation_labels(self) -> None:
        source = (ROOT / "tools" / "render_graph" / "generate_phase9_developer_tools_platform_acceptance_report.py").read_text(encoding="utf-8")
        module = ast.parse(source)
        writer_node = next(
            node for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == "render_markdown"
        )
        literal_strings = {
            node.value
            for node in ast.walk(writer_node)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        forbidden = {
            "# Phase 9 Developer Tools Platform Acceptance Report",
            "Generated from Phase 9 developer-tools evidence. Do not hand-edit.",
            "- Status: `",
            "- Milestone: `",
            "- Roadmap status: `",
            "- Ready to accept: `",
            "- Executable command rows: `",
            "- Runtime-ready tools: `",
            "- Runtime-ready scenarios: `",
            "## Gates",
            "| Gate | Status | Evidence | Repro command |",
            "## Validator Gate Policy",
            "- Source: `",
            "- Rows digest: `",
            "- Rows digest algorithm: `",
            "- Rows digest canonicalization: `",
            "- Rows digest source: `",
            "- Rows digest row count: `",
            "- Rows digest check command: `",
            "- Pass-or-blocked gates:",
            "| Policy gate | Status | Repro command |",
            "## Blockers",
            "| Blocker | Severity | Priority | Evidence |",
            "## Counts",
            "## Artifacts",
            "## Errors",
        }

        self.assertEqual(sorted(forbidden & literal_strings), [])

    def test_phase9_developer_tools_platform_acceptance_report_uses_source_gate_policy(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            SOURCE,
            load_json,
            pass_or_blocked_gate_ids,
        )

        source = load_json(SOURCE)
        self.assertEqual(pass_or_blocked_gate_ids(), source["validatorGatePolicy"]["passOrBlockedGateIds"])
        self.assertIn("screenshotSmokePreflightDiffSemanticPolicySummary", pass_or_blocked_gate_ids())

    def test_phase9_developer_tools_platform_acceptance_policy_digest_check_cli(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py",
                "--check-policy-digest",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "policyDigest")
        self.assertEqual(result["report"], "build/qa/phase9-developer-tools-platform-acceptance-report.json")
        self.assertEqual(result["rowsDigest"], "7d32e4e700e307ae13d075fb41bea1183394a556f12464a078eaeb70abb8385e")
        self.assertEqual(
            result["rowsDigestProvenance"],
            {
                "algorithm": "sha256",
                "canonicalization": "json.dumps(sort_keys=True,separators=(',',':'))",
                "digestSource": "validatorGatePolicy.rows",
                "rowCount": 18,
            },
        )
        self.assertEqual(result["rows"], 18)

    def test_phase9_developer_tools_platform_acceptance_report_rejects_promotion_or_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["status"] = "pass"
        report["milestone"]["readyToAccept"] = True
        report["milestone"]["roadmapStatus"] = "accepted"
        report["milestone"]["developerToolRuntimeBehaviorChanged"] = True
        report["milestone"]["screenshotRuntimeBehaviorChanged"] = True
        report["milestone"]["runtimeReadyTools"] = 1
        report["milestone"]["runtimeReadyScenarios"] = 1
        report["milestone"]["executableCommandRows"] = 1
        report["gates"]["captureExecution"]["status"] = "pass"
        report["blockers"] = []
        report["counts"]["executableCommandRows"] = 1
        report["counts"]["runnerImplementedExecutionCapabilities"] = 1
        report["counts"]["runnerArtifactWriteCapabilitiesEnabled"] = 1
        report["counts"]["preflightExecutableRows"] = 1
        report["counts"]["preflightArtifactWriteRowsEnabled"] = 1
        report["counts"]["preflightExecutableFixtureRows"] = 1
        report["counts"]["preflightArtifactWriteFixtureRowsEnabled"] = 1
        report["counts"]["preflightValidatorExecutableRows"] = 1
        report["counts"]["preflightValidatorArtifactWriteRowsEnabled"] = 1
        report["counts"]["preflightValidatorExecutableCliRows"] = 1
        report["counts"]["preflightValidatorArtifactWriteCliRowsEnabled"] = 1
        report["counts"]["preflightExecutableRequestInstanceRows"] = 1
        report["counts"]["preflightArtifactWriteRequestInstanceRowsEnabled"] = 1
        report["counts"]["preflightExecutableRequestBatchRows"] = 1
        report["counts"]["preflightArtifactWriteRequestBatchRowsEnabled"] = 1
        report["counts"]["preflightBatchCaptureArtifactRows"] = 1
        report["counts"]["preflightBatchRendererArtifactWriteRows"] = 1
        report["counts"]["preflightBatchSemanticDifferenceRows"] = 1
        report["counts"]["preflightBatchAcceptedDifferenceRows"] = 1
        report["counts"]["preflightBatchDiffCaptureExecutionRows"] = 1
        report["counts"]["preflightBatchDiffRendererArtifactWriteRows"] = 1
        report["counts"]["preflightDiffSemanticPolicyUncoveredRequiredRows"] = 1
        report["counts"]["preflightDiffSemanticPolicyCaptureExecutionRows"] = 1
        report["counts"]["preflightDiffSemanticPolicyRendererArtifactWriteRows"] = 1
        report["counts"]["preflightDiffSemanticPolicySummaryUncoveredRequiredRows"] = 1
        report["counts"]["preflightDiffSemanticPolicySummaryHashProvenanceRows"] = 2
        report["counts"]["preflightDiffSemanticPolicySummaryCaptureExecutionRows"] = 1
        report["counts"]["preflightDiffSemanticPolicySummaryRendererArtifactWriteRows"] = 1
        report["counts"]["preflightDiffSemanticPolicySummaryReasonRows"] = 4
        report["counts"]["preflightDiffSemanticPolicySummaryPassingReasonRows"] = 4
        report["counts"]["preflightDiffSemanticPolicySummaryReasonSourceFieldRows"] = 7
        errors = validate_report(report)

        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.status must be blocked", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.readyToAccept must be false", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.roadmapStatus must remain planned", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.developerToolRuntimeBehaviorChanged must remain false", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.screenshotRuntimeBehaviorChanged must remain false", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.runtimeReadyTools must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.runtimeReadyScenarios must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.executableCommandRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.blockers must be non-empty", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.captureExecution must be blocked", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.runnerImplementedExecutionCapabilities must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.runnerArtifactWriteCapabilitiesEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableFixtureRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteFixtureRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorExecutableRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorArtifactWriteRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorExecutableCliRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorArtifactWriteCliRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRequestInstanceRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRequestInstanceRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRequestBatchRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRequestBatchRowsEnabled must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchCaptureArtifactRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchRendererArtifactWriteRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchSemanticDifferenceRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchAcceptedDifferenceRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchDiffCaptureExecutionRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchDiffRendererArtifactWriteRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyUncoveredRequiredRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyCaptureExecutionRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyRendererArtifactWriteRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryUncoveredRequiredRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryHashProvenanceRows must remain 3", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryCaptureExecutionRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryRendererArtifactWriteRows must remain 0", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonRows must remain 5", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryPassingReasonRows must remain 5", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonSourceFieldRows must be at least 8", errors)

    def test_phase9_developer_tools_platform_acceptance_source_rejects_gate_policy_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            SOURCE,
            build_report,
            load_json,
            validate_pass_or_blocked_gate_policy,
            validate_source,
        )

        source = load_json(SOURCE)
        duplicate_source = copy.deepcopy(source)
        duplicate_source["validatorGatePolicy"]["passOrBlockedGateIds"].append(
            duplicate_source["validatorGatePolicy"]["passOrBlockedGateIds"][0]
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds contains duplicate ids",
            validate_source(duplicate_source),
        )

        missing_required_source = copy.deepcopy(source)
        missing_required_source["validatorGatePolicy"]["passOrBlockedGateIds"].remove(
            "screenshotSmokePreflightDiffSemanticPolicySummary"
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds missing screenshotSmokePreflightDiffSemanticPolicySummary",
            validate_source(missing_required_source),
        )

        report = build_report()
        unknown_source = copy.deepcopy(source)
        unknown_source["validatorGatePolicy"]["passOrBlockedGateIds"].append("unknownGeneratedGate")
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds unknown gate unknownGeneratedGate",
            validate_pass_or_blocked_gate_policy(unknown_source, set(report["gates"])),
        )

    def test_phase9_developer_tools_platform_acceptance_report_rejects_summary_reason_evidence_regression(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            build_report,
            validate_report,
        )

        cases = (
            (
                "preflightDiffSemanticPolicySummaryReasonRows",
                4,
                "phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonRows must remain 5",
            ),
            (
                "preflightDiffSemanticPolicySummaryPassingReasonRows",
                4,
                "phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryPassingReasonRows must remain 5",
            ),
            (
                "preflightDiffSemanticPolicySummaryReasonSourceFieldRows",
                7,
                "phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonSourceFieldRows must be at least 8",
            ),
        )
        for count_key, degraded_value, expected_error in cases:
            with self.subTest(count_key=count_key):
                report = build_report()
                report["counts"][count_key] = degraded_value

                errors = validate_report(report)

                self.assertIn(expected_error, errors)

    def test_phase9_developer_tools_platform_acceptance_report_rejects_gate_policy_citation_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["validatorGatePolicy"]["passOrBlockedGateIds"] = [
            gate_id
            for gate_id in report["validatorGatePolicy"]["passOrBlockedGateIds"]
            if gate_id != "screenshotSmokePreflightDiffSemanticPolicySummary"
        ]

        errors = validate_report(report)

        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.passOrBlockedGateIds must match source",
            errors,
        )

    def test_phase9_developer_tools_platform_acceptance_report_rejects_gate_policy_count_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            build_report,
            validate_report,
        )

        cases = (
            (
                "validatorGatePolicyRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyRows must remain 18",
            ),
            (
                "validatorGatePolicyGeneratedGateRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyGeneratedGateRows must remain 18",
            ),
            (
                "validatorGatePolicyMissingGeneratedGateRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingGeneratedGateRows must remain 0",
            ),
            (
                "validatorGatePolicyCommandRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandRows must remain 18",
            ),
            (
                "validatorGatePolicyMissingCommandRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingCommandRows must remain 0",
            ),
            (
                "validatorGatePolicyBlankCommandRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyBlankCommandRows must remain 0",
            ),
            (
                "validatorGatePolicyCommandTableRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandTableRows must remain 18",
            ),
            (
                "validatorGatePolicyMaterializedRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMaterializedRows must remain 18",
            ),
            (
                "validatorGatePolicyNormalizedCommandRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyNormalizedCommandRows must remain 18",
            ),
            (
                "validatorGatePolicyCommandHashRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandHashRows must remain 18",
            ),
            (
                "validatorGatePolicyPassRows",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyPassRows must remain 18",
            ),
            (
                "validatorGatePolicyBlockedRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyBlockedRows must remain 0",
            ),
            (
                "validatorGatePolicyFailRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyFailRows must remain 0",
            ),
            (
                "validatorGatePolicyMissingStatusRows",
                1,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingStatusRows must remain 0",
            ),
        )
        for count_key, degraded_value, expected_error in cases:
            with self.subTest(count_key=count_key):
                report = build_report()
                report["counts"][count_key] = degraded_value

                errors = validate_report(report)

                self.assertIn(expected_error, errors)

        report = build_report()
        report["counts"]["validatorGatePolicyRows"] = 17
        report["counts"]["validatorGatePolicyCommandTableRows"] = 18
        errors = validate_report(report)
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandTableRows must match validatorGatePolicyRows",
            errors,
        )

        report = build_report()
        report["validatorGatePolicy"]["rows"] = report["validatorGatePolicy"]["rows"][:-1]
        errors = validate_report(report)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows must contain 18 rows", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows must match source order", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigest must match validatorGatePolicy.rows", errors)

        report = build_report()
        report["validatorGatePolicy"]["rows"][0]["gateId"] = "reportContract"
        errors = validate_report(report)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows must match source order", errors)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigest must match validatorGatePolicy.rows", errors)

        report = build_report()
        report["validatorGatePolicy"]["rowsDigest"] = "0" * 64
        errors = validate_report(report)
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigest must match validatorGatePolicy.rows", errors)

        provenance_cases = (
            (
                "algorithm",
                "md5",
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.algorithm must be sha256",
            ),
            (
                "canonicalization",
                "json.dumps(sort_keys=False)",
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.canonicalization must describe canonical JSON",
            ),
            (
                "digestSource",
                "validatorGatePolicy.passOrBlockedGateIds",
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.digestSource must be validatorGatePolicy.rows",
            ),
            (
                "rowCount",
                17,
                "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.rowCount must match validatorGatePolicy.rows",
            ),
        )
        for provenance_key, degraded_value, expected_error in provenance_cases:
            with self.subTest(provenance_key=provenance_key):
                report = build_report()
                report["validatorGatePolicy"]["rowsDigestProvenance"][provenance_key] = degraded_value

                errors = validate_report(report)

                self.assertIn(expected_error, errors)

        report = build_report()
        report["validatorGatePolicy"]["rowsDigestCheckCommand"] = "python tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check"
        errors = validate_report(report)
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestCheckCommand must match policy digest check command",
            errors,
        )

        report = build_report()
        report["validatorGatePolicy"]["rows"][0]["status"] = "blocked"
        report["validatorGatePolicy"]["rows"][0]["command"] = ""
        report["validatorGatePolicy"]["rows"][0]["normalizedCommand"] = ""
        report["validatorGatePolicy"]["rows"][0]["commandHash"] = "0" * 64
        report["validatorGatePolicy"]["rows"][0]["hasGeneratedGate"] = False
        report["validatorGatePolicy"]["rows"][0]["hasCommand"] = False
        errors = validate_report(report)
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.status must match gate status",
            errors,
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.command must match gate command",
            errors,
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.normalizedCommand must match normalized gate command",
            errors,
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.commandHash must match normalized gate command",
            errors,
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.hasGeneratedGate must match generated gate coverage",
            errors,
        )
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.roadmapMilestone.hasCommand must match command coverage",
            errors,
        )
        self.assertIn("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigest must match validatorGatePolicy.rows", errors)

        report = build_report()
        report["counts"]["validatorGatePolicyMaterializedRows"] = 17
        errors = validate_report(report)
        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMaterializedRows must match validatorGatePolicy.rows",
            errors,
        )

    def test_phase9_developer_tools_platform_acceptance_report_rejects_summary_gate_failure(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase9_developer_tools_platform_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["gates"]["screenshotSmokePreflightDiffSemanticPolicySummary"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn(
            "phase9DeveloperToolsPlatformAcceptanceReport.screenshotSmokePreflightDiffSemanticPolicySummary must pass or be blocked",
            errors,
        )

    def test_reproducible_asset_build_manifest_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_reproducible_asset_build_manifest.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["toolInputs"], 5)
        self.assertEqual(result["buildRows"], 5)
        self.assertEqual(result["artifactHashRows"], 5)
        self.assertEqual(result["derivedCategoriesCovered"], 5)
        self.assertEqual(result["hashCoveredDerivedCategories"], 5)
        self.assertEqual(result["runtimeReadyBuildRows"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "reproducible-asset-build-manifest.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "reproducible-asset-build-manifest.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/reproducible-asset-build-manifest.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/content-pipeline-foundation-inventory.json")
        self.assertFalse(report["policy"]["runtimeAssetLoadingBehaviorChanged"])
        self.assertTrue(report["policy"]["deterministicToolInputsRequired"])
        self.assertTrue(all(row["deterministic"] for row in report["toolInputs"]))
        self.assertTrue(all(row["reproducible"] for row in report["buildRows"]))
        self.assertEqual({row["hashAlgorithm"] for row in report["artifactHashRows"]}, {"sha256"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["toolInputs"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["buildRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["artifactHashRows"]))
        self.assertIn("Reproducible Asset Build Manifest", doc)
        self.assertIn("Runtime asset loading behavior changed: `False`", doc)

    def test_reproducible_asset_build_manifest_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_reproducible_asset_build_manifest import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "reproducible-asset-build-manifest.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeAssetLoadingBehaviorChanged"] = True
        source["policy"]["deterministicToolInputsRequired"] = False
        source["toolInputs"][0]["deterministic"] = False
        source["buildRows"][0]["reproducible"] = False
        source["artifactHashRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("reproducibleAssetBuildManifestSource.policy.runtimeAssetLoadingBehaviorChanged must be false", errors)
        self.assertIn("reproducibleAssetBuildManifestSource.policy.deterministicToolInputsRequired must be true", errors)
        self.assertIn("reproducibleAssetBuildManifestSource.toolInputs.gltf-importer.deterministic must be true", errors)
        self.assertIn("reproducibleAssetBuildManifestSource.buildRows.build-runtime-scene-manifest.reproducible must be true", errors)
        self.assertIn("reproducibleAssetBuildManifestSource.artifactHashRows.runtime-scene-manifest.runtimeImplementationReady must be false", errors)

    def test_reproducible_asset_build_manifest_rejects_missing_dependency_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_reproducible_asset_build_manifest import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "reproducible-asset-build-manifest.json").read_text(encoding="utf-8"))
        source["buildRows"] = [row for row in source["buildRows"] if row["derivedCategory"] != "runtime-scene-manifest"]
        source["artifactHashRows"] = [row for row in source["artifactHashRows"] if row["derivedCategory"] != "runtime-scene-manifest"]
        source["buildRows"][0]["toolInput"] = "missing-tool"
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)
        self.assertIn("reproducibleAssetBuildManifestSource.buildRows.build-runtime-mesh-buffer.toolInput references unknown tool input", source_errors)
        self.assertTrue(any("buildRows must cover derived categories exactly" in error for error in dependency_errors))
        self.assertTrue(any("artifactHashRows must cover derived categories exactly" in error for error in dependency_errors))

    def test_asset_build_report_schema_foundation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_asset_build_report_schema_foundation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["reportFields"], 8)
        self.assertEqual(result["reportRows"], 5)
        self.assertEqual(result["backendReportRows"], 3)
        self.assertEqual(result["derivedCategoriesCovered"], 5)
        self.assertEqual(result["buildRowsCovered"], 5)
        self.assertEqual(result["runtimeReadyReportRows"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "asset-build-report-schema-foundation.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "asset-build-report-schema-foundation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/asset-build-report-schema-foundation.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/content-pipeline-foundation-inventory.json")
        self.assertEqual(report["reproducibleBuildManifest"], "docs/render-graph/reproducible-asset-build-manifest.json")
        self.assertFalse(report["policy"]["runtimeAssetLoadingBehaviorChanged"])
        self.assertTrue(report["policy"]["assetReportSchemaRequired"])
        self.assertEqual({row["backend"] for row in report["backendReportRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertEqual({row["fieldType"] for row in report["reportFields"]}, {"array-string", "path", "sha256", "string"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["reportFields"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["reportRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendReportRows"]))
        self.assertIn("Asset Build Report Schema Foundation", doc)
        self.assertIn("Runtime asset loading behavior changed: `False`", doc)

    def test_asset_build_report_schema_foundation_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_schema_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeAssetLoadingBehaviorChanged"] = True
        source["policy"]["assetReportSchemaRequired"] = False
        source["reportFields"][0]["required"] = False
        source["reportRows"][0]["runtimeImplementationReady"] = True
        source["backendReportRows"][0]["runtimeImplementationReady"] = True
        errors = validate_source(source)
        self.assertIn("assetBuildReportSchemaFoundationSource.policy.runtimeAssetLoadingBehaviorChanged must be false", errors)
        self.assertIn("assetBuildReportSchemaFoundationSource.policy.assetReportSchemaRequired must be true", errors)
        self.assertIn("assetBuildReportSchemaFoundationSource.reportFields.assetId.required must be true", errors)
        self.assertIn("assetBuildReportSchemaFoundationSource.reportRows.runtime-scene-manifest.runtimeImplementationReady must be false", errors)
        self.assertIn("assetBuildReportSchemaFoundationSource.backendReportRows.vulkan.runtimeImplementationReady must be false", errors)

    def test_asset_build_report_schema_foundation_rejects_missing_report_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_schema_foundation import validate_dependencies, validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation.json").read_text(encoding="utf-8"))
        source["reportRows"] = [row for row in source["reportRows"] if row["derivedCategory"] != "runtime-scene-manifest"]
        source["reportRows"][0]["requiredFields"] = ["assetId", "missingField"]
        source["backendReportRows"] = [row for row in source["backendReportRows"] if row["backend"] != "webgpu"]
        source_errors = validate_source(source)
        dependency_errors = validate_dependencies(source)
        self.assertIn(
            "assetBuildReportSchemaFoundationSource.reportRows.runtime-mesh-buffer references unknown required fields: missingField",
            source_errors,
        )
        self.assertTrue(any("requiredFields must cover required report fields exactly" in error for error in source_errors))
        self.assertTrue(any("backendReportRows must cover dx12, vulkan, webgpu exactly" in error for error in source_errors))
        self.assertTrue(any("reportRows must cover derived categories exactly" in error for error in dependency_errors))
        self.assertTrue(any("reportRows must cover reproducible build rows exactly" in error for error in dependency_errors))

    def test_asset_build_report_schema_foundation_rejects_manifest_mismatch(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_schema_foundation import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation.json").read_text(encoding="utf-8"))
        source["reportRows"][0]["buildRow"] = "build-runtime-mesh-buffer"
        source["reportRows"][1]["reportPath"] = "build/asset-reports/wrong.json"
        errors = validate_dependencies(source)
        self.assertIn("assetBuildReportSchemaFoundationSource.reportRows.runtime-scene-manifest.buildRow derived category mismatch", errors)
        self.assertIn("assetBuildReportSchemaFoundationSource.reportRows.runtime-mesh-buffer.reportPath must match artifact hash report path", errors)

    def test_asset_build_report_schema_foundation_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_schema_foundation import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "asset-build-report-schema-foundation-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "counts": {
                "reportFields": 8,
                "reportRows": 5,
                "backendReportRows": 3,
                "derivedCategoriesCovered": 5,
                "buildRowsCovered": 5,
                "runtimeReadyReportRows": 0,
            }
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "docs/render-graph/asset-build-report-schema-foundation.json",
                "markdown": "docs/render-graph/asset-build-report-schema-foundation.md",
                "reportFields": 8,
                "reportRows": 5,
                "backendReportRows": 3,
                "derivedCategoriesCovered": 5,
                "buildRowsCovered": 5,
                "runtimeReadyReportRows": 0,
            },
        )

    def test_asset_build_report_instance_contract_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_asset_build_report_instance_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["sampleReports"], 5)
        self.assertEqual(result["invalidCases"], 5)
        self.assertEqual(result["requiredFieldsCovered"], 8)
        self.assertEqual(result["derivedCategoriesCovered"], 5)
        self.assertEqual(result["buildRowsCovered"], 5)
        self.assertEqual(result["runtimeReadySampleReports"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "asset-build-report-instance-contract.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "asset-build-report-instance-contract.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/asset-build-report-instance-contract.schema.json")
        self.assertEqual(report["schemaFoundation"], "docs/render-graph/asset-build-report-schema-foundation.json")
        self.assertEqual(report["assetBuildReportSchema"], "schemas/render-graph/asset-build-report.schema.json")
        self.assertFalse(report["policy"]["runtimeAssetLoadingBehaviorChanged"])
        self.assertEqual({row["derivedCategory"] for row in report["sampleReports"]}, {
            "runtime-scene-manifest",
            "runtime-mesh-buffer",
            "runtime-texture-package",
            "runtime-material-package",
            "runtime-animation-package",
        })
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["sampleReports"]))
        self.assertTrue(all(row["status"] == "pass" for row in report["invalidCases"]))
        self.assertIn("Asset Build Report Instance Contract", doc)
        self.assertIn("Runtime asset loading behavior changed: `False`", doc)

    def test_asset_build_report_instance_contract_rejects_runtime_ready_or_policy_gap(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_instance_contract import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "asset-build-report-instance-contract.json").read_text(encoding="utf-8"))
        source["policy"]["runtimeAssetLoadingBehaviorChanged"] = True
        source["policy"]["allBuildRowsRequireSampleReport"] = False
        source["sampleReports"][0]["runtimeImplementationReady"] = True
        source["invalidCases"][0]["sampleReport"] = "missing-sample"
        source["invalidCases"][1].pop("value")
        errors = validate_source(source)
        self.assertIn("assetBuildReportInstanceContractSource.policy.runtimeAssetLoadingBehaviorChanged must be false", errors)
        self.assertIn("assetBuildReportInstanceContractSource.policy.allBuildRowsRequireSampleReport must be true", errors)
        self.assertIn("assetBuildReportInstanceContractSource.sampleReports.runtime-scene-manifest.runtimeImplementationReady must be false", errors)
        self.assertIn("assetBuildReportInstanceContractSource.invalidCases.missing-required-field.sampleReport references unknown sample report", errors)
        self.assertIn("assetBuildReportInstanceContractSource.invalidCases.bad-source-hash.value is required for set-field", errors)

    def test_asset_build_report_instance_contract_rejects_bad_instances(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_instance_contract import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "asset-build-report-instance-contract.json").read_text(encoding="utf-8"))
        source["sampleReports"] = [row for row in source["sampleReports"] if row["derivedCategory"] != "runtime-scene-manifest"]
        source["sampleReports"][0]["report"]["sourceHash"] = "not-a-sha256"
        source["sampleReports"][1]["report"]["toolInput"] = "unknown-tool"
        source["sampleReports"][2]["report"]["derivedPath"] = "build/assets/wrong.bin"
        source["sampleReports"][3]["reportPath"] = "build/asset-reports/wrong.json"
        errors = validate_dependencies(source)
        self.assertTrue(any("sampleReports must cover derived categories exactly" in error for error in errors))
        self.assertTrue(any("sampleReports must cover build rows exactly" in error for error in errors))
        self.assertIn("assetBuildReportInstanceContractSource.sampleReports.runtime-mesh-buffer.sourceHash must be lowercase sha256", errors)
        self.assertIn("assetBuildReportInstanceContractSource.sampleReports.runtime-texture-package.toolInput references unknown tool input", errors)
        self.assertIn("assetBuildReportInstanceContractSource.sampleReports.runtime-material-package.derivedPath must match build outputPath", errors)
        self.assertIn("assetBuildReportInstanceContractSource.sampleReports.runtime-animation-package.reportPath must match schema foundation", errors)

    def test_asset_build_report_instance_contract_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_asset_build_report_instance_contract import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "asset-build-report-instance-contract-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "counts": {
                "sampleReports": 5,
                "invalidCases": 5,
                "requiredFieldsCovered": 8,
                "derivedCategoriesCovered": 5,
                "buildRowsCovered": 5,
                "runtimeReadySampleReports": 0,
            }
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "docs/render-graph/asset-build-report-instance-contract.json",
                "markdown": "docs/render-graph/asset-build-report-instance-contract.md",
                "sampleReports": 5,
                "invalidCases": 5,
                "requiredFieldsCovered": 8,
                "derivedCategoriesCovered": 5,
                "buildRowsCovered": 5,
                "runtimeReadySampleReports": 0,
            },
        )

    def test_shader_interface_schema_foundation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_shader_interface_schema_foundation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["shaderInterfaces"], 1)
        self.assertEqual(result["descriptorBindings"], 4)
        self.assertEqual(result["vertexInputs"], 9)
        self.assertEqual(result["backendReflectionRows"], 3)
        self.assertEqual(result["runtimeReadyInterfaces"], 0)
        self.assertEqual(result["runtimeReadyReflectionBackends"], 0)
        report = json.loads((ROOT / "docs" / "render-graph" / "shader-interface-schema-foundation.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "shader-interface-schema-foundation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/shader-interface-schema-foundation.schema.json")
        self.assertFalse(report["policy"]["runtimePipelineBehaviorChanged"])
        self.assertFalse(report["policy"]["generatedRuntimeHeaderChangeAllowed"])
        self.assertEqual(report["shaderInterfaces"][0]["variantFamily"], "scene-lit")
        self.assertEqual({row["backend"] for row in report["backendReflection"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["webgpuCompatible"] for row in report["descriptorBindings"]))
        self.assertTrue(all(row["webgpuCompatible"] for row in report["vertexInputs"]))
        self.assertIn("Shader Interface Schema Foundation", doc)
        self.assertIn("Runtime pipeline behavior changed: `False`", doc)

    def test_shader_interface_schema_foundation_rejects_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_shader_interface_schema_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "shader-interface-schema-foundation.json").read_text(encoding="utf-8"))
        source["policy"]["runtimePipelineBehaviorChanged"] = True
        source["shaderInterfaces"][0]["runtimeImplementationReady"] = True
        source["backendReflection"][0]["runtimeReflectionReady"] = True
        errors = validate_source(source)
        self.assertIn("shaderInterfaceSchemaFoundationSource.policy.runtimePipelineBehaviorChanged must be false", errors)
        self.assertIn(
            "shaderInterfaceSchemaFoundationSource.shaderInterfaces.scene-lit-interface.runtimeImplementationReady must be false",
            errors,
        )
        self.assertIn("shaderInterfaceSchemaFoundationSource.backendReflection.vulkan.runtimeReflectionReady must be false", errors)

    def test_shader_interface_schema_foundation_rejects_missing_webgpu_reflection(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_shader_interface_schema_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "shader-interface-schema-foundation.json").read_text(encoding="utf-8"))
        source["backendReflection"] = [row for row in source["backendReflection"] if row["backend"] != "webgpu"]
        errors = validate_source(source)
        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_shader_interface_schema_foundation_rejects_bad_binding_linkage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_shader_interface_schema_foundation import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "shader-interface-schema-foundation.json").read_text(encoding="utf-8"))
        source["descriptorBindings"][0]["bindingLayout"] = "missing-layout"
        errors = validate_dependencies(source)
        self.assertIn("shaderInterfaceSchemaFoundationSource.descriptorBindings.sceneTexture bindingLayout not in binding contract", errors)

    def test_pipeline_cache_hash_foundation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_pipeline_cache_hash_foundation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["hashInputs"], 7)
        self.assertEqual(result["variantHashRows"], 3)
        self.assertEqual(result["backendHashRows"], 3)
        self.assertEqual(result["runtimeReadyVariantCaches"], 0)
        self.assertEqual(result["runtimeReadyBackendCaches"], 0)
        self.assertEqual(result["webgpuCompatibleHashInputs"], 7)
        report = json.loads((ROOT / "docs" / "render-graph" / "pipeline-cache-hash-foundation.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "pipeline-cache-hash-foundation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/pipeline-cache-hash-foundation.schema.json")
        self.assertFalse(report["policy"]["runtimePipelineCacheBehaviorChanged"])
        self.assertFalse(report["policy"]["generatedRuntimeHeaderChangeAllowed"])
        self.assertEqual({row["backend"] for row in report["backendHashRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["stable"] for row in report["hashInputs"]))
        self.assertTrue(all(row["webgpuCompatible"] for row in report["hashInputs"]))
        self.assertFalse(any(row["runtimeCacheReady"] for row in report["variantHashRows"]))
        self.assertFalse(any(row["runtimeCacheReady"] for row in report["backendHashRows"]))
        self.assertIn("Pipeline Cache Hash Foundation", doc)
        self.assertIn("Runtime pipeline cache behavior changed: `False`", doc)

    def test_pipeline_cache_hash_foundation_rejects_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_cache_hash_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-cache-hash-foundation.json").read_text(encoding="utf-8"))
        source["policy"]["runtimePipelineCacheBehaviorChanged"] = True
        source["variantHashRows"][0]["runtimeCacheReady"] = True
        source["backendHashRows"][0]["runtimeCacheReady"] = True
        errors = validate_source(source)
        self.assertIn("pipelineCacheHashFoundationSource.policy.runtimePipelineCacheBehaviorChanged must be false", errors)
        self.assertIn("pipelineCacheHashFoundationSource.variantHashRows.scene-lit.runtimeCacheReady must be false", errors)
        self.assertIn("pipelineCacheHashFoundationSource.backendHashRows.vulkan.runtimeCacheReady must be false", errors)

    def test_pipeline_cache_hash_foundation_rejects_missing_required_input_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_cache_hash_foundation import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-cache-hash-foundation.json").read_text(encoding="utf-8"))
        source["variantHashRows"][0]["hashInputs"].remove("depth-state")
        errors = validate_dependencies(source)
        self.assertIn("pipelineCacheHashFoundationSource.variantHashRows.scene-lit missing required inputs: depth-state", errors)

    def test_pipeline_cache_hash_foundation_rejects_non_webgpu_hash_input(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_cache_hash_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-cache-hash-foundation.json").read_text(encoding="utf-8"))
        source["hashInputs"][0]["webgpuCompatible"] = False
        errors = validate_source(source)
        self.assertIn("pipelineCacheHashFoundationSource.hashInputs.shader-bytecode.webgpuCompatible must be true", errors)

    def test_pipeline_state_schema_foundation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_pipeline_state_schema_foundation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["stateFamilies"], 7)
        self.assertEqual(result["stateRows"], 7)
        self.assertEqual(result["variantStateRows"], 3)
        self.assertEqual(result["backendStateRows"], 3)
        self.assertEqual(result["runtimeReadyStateFamilies"], 0)
        self.assertEqual(result["runtimeReadyVariantStates"], 0)
        self.assertEqual(result["runtimeReadyBackendStates"], 0)
        self.assertEqual(result["webgpuCompatibleStateRows"], 7)
        report = json.loads((ROOT / "docs" / "render-graph" / "pipeline-state-schema-foundation.json").read_text(encoding="utf-8"))
        doc = (ROOT / "docs" / "render-graph" / "pipeline-state-schema-foundation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/pipeline-state-schema-foundation.schema.json")
        self.assertFalse(report["policy"]["runtimePipelineBehaviorChanged"])
        self.assertFalse(report["policy"]["generatedRuntimeHeaderChangeAllowed"])
        self.assertEqual({row["backend"] for row in report["backendStateRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertTrue(all(row["stableForHash"] for row in report["stateRows"]))
        self.assertTrue(all(row["webgpuCompatible"] for row in report["stateRows"]))
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["stateFamilies"]))
        self.assertFalse(any(row["runtimeStateReady"] for row in report["variantStateRows"]))
        self.assertFalse(any(row["runtimeStateReady"] for row in report["backendStateRows"]))
        self.assertIn("Pipeline State Schema Foundation", doc)
        self.assertIn("Runtime pipeline behavior changed: `False`", doc)

    def test_pipeline_state_schema_foundation_rejects_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_state_schema_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-state-schema-foundation.json").read_text(encoding="utf-8"))
        source["policy"]["runtimePipelineBehaviorChanged"] = True
        source["stateFamilies"][0]["runtimeImplementationReady"] = True
        source["variantStateRows"][0]["runtimeStateReady"] = True
        source["backendStateRows"][0]["runtimeStateReady"] = True
        errors = validate_source(source)
        self.assertIn("pipelineStateSchemaFoundationSource.policy.runtimePipelineBehaviorChanged must be false", errors)
        self.assertIn("pipelineStateSchemaFoundationSource.stateFamilies.render-target-format.runtimeImplementationReady must be false", errors)
        self.assertIn("pipelineStateSchemaFoundationSource.variantStateRows.scene-lit.runtimeStateReady must be false", errors)
        self.assertIn("pipelineStateSchemaFoundationSource.backendStateRows.vulkan.runtimeStateReady must be false", errors)

    def test_pipeline_state_schema_foundation_rejects_missing_variant_state_coverage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_state_schema_foundation import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-state-schema-foundation.json").read_text(encoding="utf-8"))
        source["variantStateRows"][0]["stateFamilies"].remove("depth-state")
        errors = validate_dependencies(source)
        self.assertIn("pipelineStateSchemaFoundationSource.variantStateRows.scene-lit missing state families: depth-state", errors)

    def test_pipeline_state_schema_foundation_rejects_missing_cache_hash_linkage(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_state_schema_foundation import validate_dependencies

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-state-schema-foundation.json").read_text(encoding="utf-8"))
        source["stateFamilies"][0]["hashInput"] = "missing-hash-input"
        errors = validate_dependencies(source)
        self.assertIn("pipelineStateSchemaFoundationSource.stateFamilies.render-target-format.hashInput not in cache hash foundation", errors)

    def test_pipeline_state_schema_foundation_rejects_non_webgpu_state_row(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_pipeline_state_schema_foundation import validate_source

        source = json.loads((ROOT / "data" / "render-graph" / "pipeline-state-schema-foundation.json").read_text(encoding="utf-8"))
        source["stateRows"][0]["webgpuCompatible"] = False
        errors = validate_source(source)
        self.assertIn("pipelineStateSchemaFoundationSource.stateRows.swapchain-color-srgb.webgpuCompatible must be true", errors)

    def test_resource_binding_schema_foundation_is_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_resource_binding_schema_foundation.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertGreaterEqual(result["resourceLifetimes"], 4)
        self.assertGreaterEqual(result["bindingLayoutRows"], 5)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8")
        )
        doc = (ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/resource-binding-schema-foundation.schema.json")
        self.assertEqual(report["sourceInventory"], "docs/render-graph/resource-binding-architecture-inventory.json")
        self.assertFalse(report["policy"]["runtimeBindingBehaviorChanged"])
        self.assertFalse(report["policy"]["unboundedBindlessAllowed"])
        self.assertTrue(report["policy"]["webgpuCompatibleLayoutsRequired"])
        self.assertEqual({row["backend"] for row in report["backendRows"]}, {"vulkan", "dx12", "webgpu"})
        self.assertFalse(any(row["runtimeImplementationReady"] for row in report["backendRows"]))
        self.assertTrue(all(row["webgpuCompatible"] for row in report["bindingLayoutRows"]))
        self.assertFalse(any(row["unboundedBindless"] for row in report["bindingLayoutRows"]))
        self.assertIn("Resource Binding Schema Foundation", doc)
        self.assertIn("Unbounded bindless allowed: `False`", doc)

    def test_resource_binding_schema_foundation_rejects_unbounded_bindless(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_schema_foundation import validate_source_foundation

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8")
        )
        inventory = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["bindingSets"][1]["layouts"][0]["unboundedBindless"] = True
        source["policy"]["unboundedBindlessAllowed"] = True
        errors = validate_source_foundation(source, inventory)
        self.assertIn("resourceBindingSchemaFoundationSource.policy.unboundedBindlessAllowed must be false", errors)
        self.assertIn(
            "resourceBindingSchemaFoundationSource.layouts.material-textures.unboundedBindless must be false",
            errors,
        )

    def test_resource_binding_schema_foundation_rejects_webgpu_incompatible_layout(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_schema_foundation import validate_source_foundation

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8")
        )
        inventory = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8")
        )
        source["bindingSets"][2]["layouts"][0]["webgpuCompatible"] = False
        source["backendLimitClasses"][0]["webgpuBaseline"] = False
        errors = validate_source_foundation(source, inventory)
        self.assertIn(
            "resourceBindingSchemaFoundationSource.layouts.scene-storage.webgpuCompatible must be true",
            errors,
        )
        self.assertIn(
            "resourceBindingSchemaFoundationSource.backendLimitClasses.small-uniform-table.webgpuBaseline must be true",
            errors,
        )

    def test_resource_binding_layout_budgets_are_schema_backed(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_resource_binding_layout_budgets.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["overBudgetRows"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertGreaterEqual(result["layoutBudgetRows"], 5)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8")
        )
        doc = (ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.md").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/resource-binding-layout-budgets.schema.json")
        self.assertEqual(report["sourceFoundation"], "docs/render-graph/resource-binding-schema-foundation.json")
        self.assertFalse(report["policy"]["runtimeBindingBehaviorChanged"])
        self.assertFalse(report["policy"]["runtimeImplementationReady"])
        self.assertTrue(report["policy"]["webgpuBaselineRequired"])
        self.assertEqual({backend["backend"] for backend in report["backendBudgets"]}, {"vulkan", "dx12", "webgpu"})
        self.assertEqual(report["counts"]["overBudgetRows"], 0)
        self.assertFalse(any(backend["runtimeReady"] for backend in report["backendBudgets"]))
        self.assertTrue(all(row["withinWebgpuBaseline"] for row in report["layoutBudgetRows"]))
        self.assertFalse(any(row["runtimeReady"] for row in report["layoutBudgetRows"]))
        self.assertIn("Resource Binding Layout Budgets", doc)
        self.assertIn("Over-budget rows: `0`", doc)

    def test_resource_binding_layout_budgets_reject_over_budget_layout(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_layout_budgets import validate_source_budgets

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8")
        )
        foundation = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8")
        )
        source["layoutBudgets"][1]["declaredCount"] = 17
        errors = validate_source_budgets(source, foundation)
        self.assertTrue(any("material-textures" in error and "exceeds WebGPU baseline" in error for error in errors))

    def test_resource_binding_layout_budgets_reject_runtime_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_layout_budgets import validate_source_budgets

        source = json.loads(
            (ROOT / "data" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8")
        )
        foundation = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8")
        )
        source["policy"]["runtimeImplementationReady"] = True
        source["backendBudgets"][0]["runtimeReady"] = True
        errors = validate_source_budgets(source, foundation)
        self.assertIn("resourceBindingLayoutBudgetsSource.policy.runtimeImplementationReady must be false", errors)
        self.assertIn("resourceBindingLayoutBudgetsSource.backendBudgets.vulkan.runtimeReady must be false", errors)

    def test_resource_binding_contract_surface_generates_runtime_header(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_resource_binding_contract_surface.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["overBudgetRows"], 0)
        report = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-contract-surface.json").read_text(encoding="utf-8")
        )
        header = (ROOT / "include" / "vksample" / "generated" / "ResourceBindingContract.hpp").read_text(encoding="utf-8")
        self.assertEqual(report["$schema"], "schemas/render-graph/resource-binding-contract-surface.schema.json")
        self.assertEqual(report["header"], "include/vksample/generated/ResourceBindingContract.hpp")
        self.assertEqual(report["counts"]["layoutRows"], 5)
        self.assertEqual(report["counts"]["runtimeReadyBackends"], 0)
        self.assertEqual(report["counts"]["overBudgetRows"], 0)
        self.assertIn("enum class BindingSetHandle", header)
        self.assertIn("enum class BindingLayoutHandle", header)
        self.assertIn("kWebgpuBaselineRequired = true", header)
        self.assertIn("allBindingLayoutsFitWebgpuBaseline", header)
        self.assertIn("anyBackendRuntimeReady", header)

    def test_resource_binding_contract_surface_rejects_runtime_ready_budget(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_contract_surface import validate_budgets

        budgets = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8")
        )
        budgets["backendBudgets"][0]["runtimeReady"] = True
        budgets["counts"]["runtimeReadyBackends"] = 1
        errors = validate_budgets(budgets)
        self.assertIn("resourceBindingContractSurface.sourceBudgets.runtimeReadyBackends must be 0", errors)
        self.assertIn("resourceBindingContractSurface.backendBudgets.vulkan.runtimeReady must be false", errors)

    def test_resource_binding_contract_surface_rejects_over_budget_row(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_resource_binding_contract_surface import validate_budgets

        budgets = json.loads(
            (ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8")
        )
        budgets["layoutBudgetRows"][1]["withinWebgpuBaseline"] = False
        budgets["counts"]["overBudgetRows"] = 1
        errors = validate_budgets(budgets)
        self.assertIn("resourceBindingContractSurface.sourceBudgets.overBudgetRows must be 0", errors)
        self.assertIn(
            "resourceBindingContractSurface.layoutRows.material-textures.withinWebgpuBaseline must be true",
            errors,
        )

    def test_async_timing_sample_fixture_is_validated(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/validate_async_timing_samples.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["samples"], 3)
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])

    def test_async_timing_sample_fixture_rejects_measurement_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_samples import validate_timing_samples

        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples["samples"][0]["measurementOutputReady"] = True

        errors = validate_timing_samples(samples, capture_plan)

        self.assertIn("asyncTimingSamples.vulkan.fixture-vulkan-shared-queue.measurementOutputReady must be false", errors)

    def test_async_timing_sample_fixture_rejects_bad_timing_order(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_samples import validate_timing_samples

        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples["samples"][0]["gpuTiming"]["p95Microseconds"] = 1000

        errors = validate_timing_samples(samples, capture_plan)

        self.assertIn(
            "asyncTimingSamples.vulkan.fixture-vulkan-shared-queue.gpuTiming.p95Microseconds must be >= medianMicroseconds",
            errors,
        )

    def test_async_timing_sample_fixture_rejects_duplicate_device_row(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_samples import validate_timing_samples

        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples["samples"].append(dict(samples["samples"][0]))

        errors = validate_timing_samples(samples, capture_plan)

        self.assertTrue(any("duplicates a timing sample" in error for error in errors))

    def test_async_timing_sample_fixture_rejects_backend_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_samples import validate_timing_samples

        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples["samples"] = [sample for sample in samples["samples"] if sample["backend"] != "webgpu"]

        errors = validate_timing_samples(samples, capture_plan)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_timing_sample_export_contract_is_validated(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/validate_async_timing_sample_export_contract.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertFalse(result["runtimeWritesEnabled"])
        self.assertEqual(result["manifestFile"], "build/async-timing-samples/manifest.json")

    def test_async_timing_sample_export_contract_rejects_runtime_writes(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_export_contract import validate_export_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        contract["exportPolicy"]["runtimeWritesEnabled"] = True
        contract["backends"][0]["runtimeExportReady"] = True

        errors = validate_export_contract(contract, capture_plan, samples)

        self.assertIn("asyncTimingSampleExportContract.exportPolicy.runtimeWritesEnabled must be false", errors)
        self.assertIn("asyncTimingSampleExportContract.backends.vulkan.runtimeExportReady must be false", errors)

    def test_async_timing_sample_export_contract_rejects_absolute_output_path(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_export_contract import validate_export_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        contract["outputs"]["manifestFile"] = "C:/temp/manifest.json"

        errors = validate_export_contract(contract, capture_plan, samples)

        self.assertIn("asyncTimingSampleExportContract.outputs.manifestFile must be a repo-relative path", errors)

    def test_async_timing_sample_export_contract_rejects_missing_manifest_field(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_export_contract import validate_export_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        contract["manifestContract"]["requiredFields"] = [
            field for field in contract["manifestContract"]["requiredFields"] if field != "sampleFiles"
        ]

        errors = validate_export_contract(contract, capture_plan, samples)

        self.assertIn("asyncTimingSampleExportContract.manifestContract.requiredFields missing: sampleFiles", errors)

    def test_async_timing_sample_export_contract_rejects_backend_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_export_contract import validate_export_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        capture_plan = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        contract["backends"] = [backend for backend in contract["backends"] if backend["id"] != "webgpu"]

        errors = validate_export_contract(contract, capture_plan, samples)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_timing_sample_manifest_is_validated(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/validate_async_timing_sample_manifest.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["manifestFile"], "build/async-timing-samples/manifest.json")
        self.assertEqual(result["sampleFiles"], 3)
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertFalse(result["runtimeWritesEnabled"])

    def test_async_timing_sample_manifest_rejects_runtime_write_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_manifest import validate_manifest

        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        manifest["runtimeWritesEnabled"] = True
        manifest["manifestPolicy"]["manifestOutputReady"] = True

        errors = validate_manifest(manifest, contract, samples)

        self.assertIn("asyncTimingSampleManifest.runtimeWritesEnabled must be false", errors)
        self.assertIn("asyncTimingSampleManifest.manifestPolicy.manifestOutputReady must be false", errors)

    def test_async_timing_sample_manifest_rejects_path_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_manifest import validate_manifest

        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        manifest["sampleFiles"][0]["path"] = "build/async-timing-samples/vulkan/wrong/timing-sample.json"

        errors = validate_manifest(manifest, contract, samples)

        self.assertTrue(any("path must match export contract pattern" in error for error in errors))

    def test_async_timing_sample_manifest_rejects_missing_sample_row(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_manifest import validate_manifest

        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        manifest["sampleFiles"] = [row for row in manifest["sampleFiles"] if row["backend"] != "webgpu"]

        errors = validate_manifest(manifest, contract, samples)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))
        self.assertIn("asyncTimingSampleManifest.sampleFiles missing timing sample rows: fixture-webgpu-single-queue", errors)

    def test_async_timing_sample_manifest_rejects_sample_output_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.validate_async_timing_sample_manifest import validate_manifest

        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        contract = json.loads((ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        manifest["sampleFiles"][0]["sampleOutputReady"] = True

        errors = validate_manifest(manifest, contract, samples)

        self.assertIn(
            "asyncTimingSampleManifest.vulkan.fixture-vulkan-shared-queue.sampleOutputReady must be false",
            errors,
        )

    def test_async_measurement_ingestion_contract_is_generated_and_blocked(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_measurement_ingestion_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertEqual(result["ingestionReadyCount"], 0)
        self.assertEqual(result["measurementRowsAcceptedCount"], 0)
        self.assertEqual(result["truthTablePatchReadyCount"], 0)
        self.assertFalse(result["runtimeWritesEnabled"])
        report = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-measurement-ingestion-contract.json").read_text(encoding="utf-8"))
        self.assertEqual(report["outputs"]["candidateTruthTablePatch"], "build/async-measurement-ingestion/truth-table-patch.json")
        self.assertTrue(all(row["manifestSampleFilePresent"] for row in report["backendRows"]))
        self.assertTrue(all(row["timingSamplePresent"] for row in report["backendRows"]))
        self.assertTrue(all(row["truthTableRequired"] for row in report["backendRows"]))
        self.assertTrue(all(row["ingestionReady"] is False for row in report["backendRows"]))
        self.assertTrue(all(row["truthTablePatchReady"] is False for row in report["backendRows"]))
        self.assertTrue(all(row["asyncDefaultAllowed"] is False for row in report["backendRows"]))

    def test_async_measurement_ingestion_contract_rejects_write_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_contract import validate_source_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-measurement-ingestion-contract.json").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        contract["ingestionPolicy"]["runtimeWritesEnabled"] = True
        contract["ingestionPolicy"]["writesTruthTableRows"] = True
        contract["backends"][0]["truthTablePatchReady"] = True

        errors = validate_source_contract(contract, {"bootstrap-render-graph"}, manifest, samples, truth_table)

        self.assertIn("asyncMeasurementIngestionContractSource.ingestionPolicy.runtimeWritesEnabled must be false", errors)
        self.assertIn("asyncMeasurementIngestionContractSource.ingestionPolicy.writesTruthTableRows must be false", errors)
        self.assertIn("asyncMeasurementIngestionContractSource.backends.vulkan.truthTablePatchReady must be false", errors)

    def test_async_measurement_ingestion_contract_rejects_backend_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_contract import validate_source_contract

        contract = json.loads((ROOT / "data" / "render-graph" / "async-measurement-ingestion-contract.json").read_text(encoding="utf-8"))
        manifest = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json").read_text(encoding="utf-8"))
        samples = json.loads((ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json").read_text(encoding="utf-8"))
        truth_table = json.loads((ROOT / "data" / "render-graph" / "async-device-truth-table.json").read_text(encoding="utf-8"))
        contract["backends"] = [backend for backend in contract["backends"] if backend["id"] != "webgpu"]

        errors = validate_source_contract(contract, {"bootstrap-render-graph"}, manifest, samples, truth_table)

        self.assertTrue(any("must cover dx12, vulkan, webgpu exactly" in error for error in errors))

    def test_async_measurement_ingestion_report_is_generated_and_non_authoritative(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_measurement_ingestion_report.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["report"], "build/async-measurement-ingestion/ingestion-report.json")
        self.assertEqual(result["mode"], "dry-run")
        self.assertEqual(result["authority"], "non-authoritative-report")
        self.assertFalse(result["truthTableMutationAllowed"])
        self.assertFalse(result["candidateTruthTablePatchWritten"])
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        report = json.loads((ROOT / "build" / "async-measurement-ingestion" / "ingestion-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["sourceTruthTable"], "data/render-graph/async-device-truth-table.json")
        self.assertEqual(report["candidateTruthTablePatch"], "build/async-measurement-ingestion/truth-table-patch.json")
        self.assertFalse(report["truthTableWriteAttempted"])
        self.assertFalse(report["candidateTruthTablePatchReady"])
        self.assertTrue(all(row["writeDecision"] == "denied" for row in report["backendRows"]))
        self.assertTrue(all(row["measurementRowsAccepted"] is False for row in report["backendRows"]))

    def test_async_measurement_ingestion_report_rejects_authoritative_patch_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
        from tools.render_graph.generate_async_measurement_ingestion_report import build_report, validate_report
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        contract = generated_ingestion_contracts(data)["bootstrap-render-graph"]
        report = build_report(contract, ROOT / "build" / "async-measurement-ingestion" / "ingestion-report.json")
        report["authority"] = "truth-table-patch"
        report["truthTableMutationAllowed"] = True
        report["candidateTruthTablePatchWritten"] = True
        report["backendRows"][0]["writeDecision"] = "accepted"

        errors = validate_report(report, contract, ROOT / "build" / "async-measurement-ingestion" / "ingestion-report.json")

        self.assertIn("asyncMeasurementIngestionReport.authority must be non-authoritative-report", errors)
        self.assertIn("asyncMeasurementIngestionReport.truthTableMutationAllowed must be false", errors)
        self.assertIn("asyncMeasurementIngestionReport.candidateTruthTablePatchWritten must be false", errors)
        self.assertIn("asyncMeasurementIngestionReport.dx12.writeDecision must be denied", errors)

    def test_async_measurement_ingestion_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_report import (
            OUTPUT,
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "async-measurement-ingestion-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "mode": "dry-run",
            "authority": "non-authoritative-report",
            "truthTableMutationAllowed": False,
            "candidateTruthTablePatchWritten": False,
            "backendRows": [{"backend": "dx12"}, {"backend": "vulkan"}],
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, OUTPUT, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/async-measurement-ingestion/ingestion-report.json",
                "mode": "dry-run",
                "authority": "non-authoritative-report",
                "truthTableMutationAllowed": False,
                "candidateTruthTablePatchWritten": False,
                "backends": ["dx12", "vulkan"],
            },
        )

    def test_async_measurement_truth_table_patch_preview_is_empty_and_non_authoritative(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_measurement_truth_table_patch.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["patch"], "build/async-measurement-ingestion/truth-table-patch.json")
        self.assertEqual(result["authority"], "non-authoritative-preview")
        self.assertFalse(result["patchReady"])
        self.assertEqual(result["patchRowCount"], 0)
        self.assertEqual(result["acceptedMeasurementRowCount"], 0)
        self.assertEqual(result["writeDecision"], "denied")
        patch = json.loads((ROOT / "build" / "async-measurement-ingestion" / "truth-table-patch.json").read_text(encoding="utf-8"))
        self.assertEqual(patch["artifactKind"], "candidate-truth-table-patch-preview")
        self.assertEqual(patch["targetTruthTable"], "data/render-graph/async-device-truth-table.json")
        self.assertNotEqual(patch["candidateTruthTablePatch"], patch["targetTruthTable"])
        self.assertEqual(patch["patchRows"], [])
        self.assertFalse(patch["targetTruthTableMutationAllowed"])

    def test_async_measurement_truth_table_patch_preview_rejects_source_truth_table_masquerade(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
        from tools.render_graph.generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
        from tools.render_graph.generate_async_measurement_ingestion_report import build_report
        from tools.render_graph.generate_async_measurement_truth_table_patch import build_patch_preview, validate_patch_preview
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        contract = generated_ingestion_contracts(data)["bootstrap-render-graph"]
        report = build_report(contract, INGESTION_REPORT)
        output = ROOT / "build" / "async-measurement-ingestion" / "truth-table-patch.json"
        patch = build_patch_preview(report, output)
        patch["candidateTruthTablePatch"] = "data/render-graph/async-device-truth-table.json"
        patch["targetTruthTableMutationAllowed"] = True
        patch["patchRows"] = [{"backend": "vulkan"}]
        patch["patchRowCount"] = 1
        patch["writeDecision"] = "accepted"

        errors = validate_patch_preview(patch, report, output)

        self.assertIn("asyncMeasurementTruthTablePatch.candidateTruthTablePatch must not equal targetTruthTable", errors)
        self.assertIn("asyncMeasurementTruthTablePatch.candidateTruthTablePatch must not be the source truth table", errors)
        self.assertIn("asyncMeasurementTruthTablePatch.targetTruthTableMutationAllowed must be false", errors)
        self.assertIn("asyncMeasurementTruthTablePatch.patchRows must be empty", errors)
        self.assertIn("asyncMeasurementTruthTablePatch.patchRowCount must be 0", errors)
        self.assertIn("asyncMeasurementTruthTablePatch.writeDecision must be denied", errors)

    def test_async_measurement_ingestion_artifact_manifest_ties_report_and_patch_to_same_sources(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_measurement_ingestion_artifact_manifest.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["manifest"], "build/async-measurement-ingestion/artifact-manifest.json")
        self.assertEqual(result["artifactCount"], 2)
        self.assertTrue(result["allArtifactsShareSourceTruthTable"])
        self.assertFalse(result["truthTableMutationAllowed"])
        self.assertEqual(result["writeDecision"], "denied")
        manifest = json.loads((ROOT / "build" / "async-measurement-ingestion" / "artifact-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["authority"], "non-authoritative-manifest")
        self.assertEqual(manifest["sourceTruthTable"], "data/render-graph/async-device-truth-table.json")
        self.assertEqual({artifact["kind"] for artifact in manifest["artifacts"]}, {"ingestion-report", "truth-table-patch-preview"})
        self.assertTrue(all(artifact["sourceTruthTable"] == manifest["sourceTruthTable"] for artifact in manifest["artifacts"]))
        self.assertTrue(
            all(artifact["sourceTruthTableSha256"] == manifest["sourceTruthTableSha256"] for artifact in manifest["artifacts"])
        )
        self.assertTrue(all(artifact["writeDecision"] == "denied" for artifact in manifest["artifacts"]))

    def test_async_measurement_ingestion_artifact_manifest_rejects_hash_drift(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_measurement_ingestion_artifact_manifest import (
            build_artifact_manifest,
            validate_artifact_manifest,
        )
        from tools.render_graph.generate_async_measurement_ingestion_contract import generated_ingestion_contracts
        from tools.render_graph.generate_async_measurement_ingestion_report import OUTPUT as INGESTION_REPORT
        from tools.render_graph.generate_async_measurement_ingestion_report import build_report
        from tools.render_graph.generate_async_measurement_truth_table_patch import OUTPUT as TRUTH_TABLE_PATCH
        from tools.render_graph.generate_async_measurement_truth_table_patch import build_patch_preview
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        contract = generated_ingestion_contracts(data)["bootstrap-render-graph"]
        report = build_report(contract, INGESTION_REPORT)
        patch = build_patch_preview(report, TRUTH_TABLE_PATCH)
        manifest = build_artifact_manifest(report, patch)
        manifest["allArtifactsShareSourceTruthTable"] = False
        manifest["artifacts"][1]["sourceTruthTableSha256"] = "0" * 64
        manifest["artifacts"][1]["writeDecision"] = "accepted"

        errors = validate_artifact_manifest(
            manifest,
            report,
            patch,
            ROOT / "build" / "async-measurement-ingestion" / "artifact-manifest.json",
        )

        self.assertIn("asyncMeasurementIngestionArtifactManifest.allArtifactsShareSourceTruthTable must be true", errors)
        self.assertIn(
            "asyncMeasurementIngestionArtifactManifest.truth-table-patch-preview.sourceTruthTableSha256 must match generated artifact",
            errors,
        )
        self.assertIn(
            "asyncMeasurementIngestionArtifactManifest.truth-table-patch-preview.writeDecision must match generated artifact",
            errors,
        )

    def test_async_readiness_summary_is_generated_and_blocked(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_readiness_summary.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["readiness"], "blocked_for_async_enablement")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        summary = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["status"], "blocked_for_async_enablement")
        self.assertEqual(summary["gates"]["measurementIngestion"]["status"], "pass")
        self.assertEqual(summary["gates"]["ingestionArtifactManifest"]["status"], "pass")
        self.assertEqual(summary["gates"]["writeGuard"]["status"], "pass")
        self.assertTrue(all(row["schedulerMode"] == "fallback" for row in summary["backendRows"]))
        self.assertTrue(all(row["ingestionArtifactManifestPresent"] is True for row in summary["backendRows"]))
        self.assertTrue(all(row["ingestionArtifactManifestArtifactCount"] == 2 for row in summary["backendRows"]))
        self.assertTrue(all(row["ingestionArtifactManifestSharesSourceTruthTable"] is True for row in summary["backendRows"]))
        self.assertTrue(all(row["ingestionArtifactManifestTruthTableMutationAllowed"] is False for row in summary["backendRows"]))
        self.assertTrue(all(row["ingestionArtifactManifestWriteDecision"] == "denied" for row in summary["backendRows"]))
        self.assertTrue(all(row["writeGuardAllowed"] is False for row in summary["backendRows"]))
        self.assertTrue(all(row["asyncDefaultAllowed"] is False for row in summary["backendRows"]))

    def test_async_readiness_summary_rejects_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_readiness_summary import validate_summary

        summary = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-async-readiness-summary.json").read_text(encoding="utf-8"))
        summary["backendRows"][0]["writeGuardAllowed"] = True
        summary["backendRows"][1]["schedulerMode"] = "async"
        summary["backendRows"][2]["ingestionArtifactManifestWriteDecision"] = "accepted"

        errors = validate_summary(summary)

        self.assertIn("asyncReadinessSummary.dx12.writeGuardAllowed must be false", errors)
        self.assertIn("asyncReadinessSummary.vulkan.schedulerMode must be fallback", errors)
        self.assertIn("asyncReadinessSummary.webgpu.ingestionArtifactManifestWriteDecision must be denied", errors)

    def test_async_scheduler_core_contract_generates_denied_shared_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_scheduler_core_contract.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["activation"], "denied")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        self.assertGreaterEqual(result["asyncCandidates"], 1)
        contract = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(contract["status"], "blocked_for_async_activation")
        self.assertEqual(contract["schedulerPolicy"]["runtimeActivationDefault"], "denied")
        self.assertFalse(contract["schedulerPolicy"]["backendAsyncExecutionEnabled"])
        self.assertTrue(all(stage["artifactPresent"] is True for stage in contract["schedulerStages"]))
        self.assertTrue(all(row["requiredFallbackQueue"] == "graphics" for row in contract["backendRows"]))
        self.assertTrue(all(row["adapterExecutionQueue"] == "graphics" for row in contract["backendRows"]))
        self.assertTrue(all(row["preflightExecutionQueue"] == "graphics" for row in contract["backendRows"]))
        self.assertTrue(all(row["runtimeActivationAllowed"] is False for row in contract["backendRows"]))
        self.assertTrue(all(row["asyncDefaultAllowed"] is False for row in contract["backendRows"]))
        self.assertTrue(all(row["decision"] == "denied" for row in contract["backendRows"]))

    def test_async_scheduler_core_contract_rejects_runtime_activation_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_scheduler_core_contract import validate_generated_contract

        contract = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-core-contract.json").read_text(
                encoding="utf-8"
            )
        )
        contract["backendRows"][0]["runtimeActivationAllowed"] = True
        contract["backendRows"][1]["asyncDefaultAllowed"] = True
        contract["backendRows"][2]["decision"] = "allowed"

        errors = validate_generated_contract(contract)

        self.assertIn("asyncSchedulerCoreContract.dx12.runtimeActivationAllowed must be false", errors)
        self.assertIn("asyncSchedulerCoreContract.vulkan.asyncDefaultAllowed must be false", errors)
        self.assertIn("asyncSchedulerCoreContract.webgpu.decision must be denied", errors)

    def test_async_scheduler_core_source_rejects_missing_backend(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_scheduler_core_contract import validate_source_contract

        source = json.loads((ROOT / "data" / "render-graph" / "async-scheduler-core-contract.json").read_text(encoding="utf-8"))
        source["backendResponsibilities"] = [
            row for row in source["backendResponsibilities"] if row["backend"] != "webgpu"
        ]

        errors = validate_source_contract(source, {"bootstrap-render-graph"})

        self.assertTrue(
            any("backendResponsibilities must cover dx12, vulkan, webgpu exactly" in error for error in errors)
        )

    def test_async_scheduler_activation_preflight_generates_denied_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_scheduler_activation_preflight.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["activation"], "denied")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        preflight = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-scheduler-activation-preflight.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(preflight["status"], "blocked_for_async_activation")
        self.assertEqual(preflight["globalDecision"]["decision"], "denied")
        self.assertFalse(preflight["globalDecision"]["asyncSchedulerActivationAllowed"])
        self.assertTrue(all(row["manifestProvenanceReady"] is True for row in preflight["backendRows"]))
        self.assertTrue(all(row["asyncSchedulerActivationAllowed"] is False for row in preflight["backendRows"]))
        self.assertTrue(all(row["decision"] == "denied" for row in preflight["backendRows"]))

    def test_async_scheduler_activation_preflight_rejects_allowed_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_readiness_summary import build_summary
        from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight, validate_preflight
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        readiness = build_summary(data)
        preflight = build_preflight(readiness)
        preflight["globalDecision"]["asyncSchedulerActivationAllowed"] = True
        preflight["backendRows"][0]["asyncSchedulerActivationAllowed"] = True
        preflight["backendRows"][1]["decision"] = "allowed"

        errors = validate_preflight(preflight, readiness)

        self.assertIn("asyncSchedulerActivationPreflight.globalDecision.asyncSchedulerActivationAllowed must be false", errors)
        self.assertIn("asyncSchedulerActivationPreflight.dx12.asyncSchedulerActivationAllowed must be false", errors)
        self.assertIn("asyncSchedulerActivationPreflight.vulkan.decision must be denied", errors)

    def test_async_backend_activation_matrix_generates_fallback_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_backend_activation_matrix.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        matrix = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(matrix["status"], "blocked_for_backend_activation")
        self.assertFalse(matrix["globalActivationAllowed"])
        self.assertEqual([row["backend"] for row in matrix["backendRows"]], ["vulkan", "dx12", "webgpu"])
        self.assertTrue(all(row["activationDecision"] == "denied" for row in matrix["backendRows"]))
        self.assertTrue(all(row["activationAllowed"] is False for row in matrix["backendRows"]))
        self.assertTrue(all(row["effectiveSchedulerMode"] == "fallback" for row in matrix["backendRows"]))
        self.assertTrue(all(row["effectiveAsyncEnabled"] is False for row in matrix["backendRows"]))

    def test_async_backend_activation_matrix_rejects_activation_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_backend_activation_matrix import build_matrix, validate_matrix
        from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
        from tools.render_graph.generate_async_readiness_summary import build_summary
        from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        adapters = generated_adapters(data)["bootstrap-render-graph"]
        preflight = build_preflight(build_summary(data))
        matrix = build_matrix(adapters, preflight)
        matrix["globalActivationAllowed"] = True
        matrix["backendRows"][0]["activationAllowed"] = True
        matrix["backendRows"][1]["effectiveSchedulerMode"] = "async"
        matrix["backendRows"][2]["effectiveAsyncEnabled"] = True

        errors = validate_matrix(matrix, adapters, preflight)

        self.assertIn("asyncBackendActivationMatrix.globalActivationAllowed must be false", errors)
        self.assertIn("asyncBackendActivationMatrix.vulkan.activationAllowed must be false", errors)
        self.assertIn("asyncBackendActivationMatrix.dx12.effectiveSchedulerMode must be fallback", errors)
        self.assertIn("asyncBackendActivationMatrix.webgpu.effectiveAsyncEnabled must be false", errors)

    def test_async_activation_transition_checklist_generates_blocked_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_activation_transition_checklist.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["items"], 18)
        self.assertIn("activation-preflight", result["sections"])
        checklist = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-activation-transition-checklist.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(checklist["status"], "blocked_until_measured_opt_in")
        self.assertEqual(checklist["transition"], "denied-fallback-to-measured-opt-in")
        self.assertEqual(checklist["requiredBackends"], ["dx12", "vulkan", "webgpu"])
        item_ids = {
            item["id"]
            for section in checklist["sections"]
            for item in section["items"]
        }
        self.assertIn("truth-table-measured-devices", item_ids)
        self.assertIn("runtime-header-effective-async", item_ids)
        self.assertIn("activation-invariant", item_ids)

    def test_async_activation_transition_checklist_rejects_missing_required_item(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_activation_transition_checklist import build_checklist, validate_checklist
        from tools.render_graph.generate_async_backend_activation_matrix import build_matrix
        from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
        from tools.render_graph.generate_async_readiness_summary import build_summary
        from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        preflight = build_preflight(build_summary(data))
        matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
        checklist = build_checklist(preflight, matrix)
        checklist["sections"][0]["items"] = checklist["sections"][0]["items"][1:]

        errors = validate_checklist(checklist, preflight, matrix)

        self.assertIn(
            "asyncActivationTransitionChecklist missing required items: activation-preflight-global-allowed",
            errors,
        )

    def test_async_activation_dependency_graph_generates_blocked_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_activation_dependency_graph.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["nodes"], 31)
        self.assertGreaterEqual(result["edges"], 40)
        dependency_graph = json.loads(
            (ROOT / "docs" / "render-graph" / "bootstrap-async-activation-dependency-graph.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(dependency_graph["status"], "blocked_until_measured_opt_in")
        self.assertEqual(dependency_graph["sourceChecklist"], "docs/render-graph/bootstrap-async-activation-transition-checklist.json")
        node_ids = {node["id"] for node in dependency_graph["nodes"]}
        self.assertIn("checklist:truth-table-measured-devices", node_ids)
        self.assertIn("checklist:runtime-header-effective-async", node_ids)
        self.assertIn("scenario-validator", node_ids)

    def test_async_activation_dependency_graph_rejects_missing_predecessor(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_activation_dependency_graph import build_dependency_graph, validate_dependency_graph
        from tools.render_graph.generate_async_activation_transition_checklist import build_checklist
        from tools.render_graph.generate_async_backend_activation_matrix import build_matrix
        from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
        from tools.render_graph.generate_async_readiness_summary import build_summary
        from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
        from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, load_render_graphs

        data, load_errors = load_render_graphs(DEFAULT_MANIFEST)
        self.assertEqual(load_errors, [])
        preflight = build_preflight(build_summary(data))
        matrix = build_matrix(generated_adapters(data)["bootstrap-render-graph"], preflight)
        checklist = build_checklist(preflight, matrix)
        dependency_graph = build_dependency_graph(checklist)
        dependency_graph["edges"] = [
            edge for edge in dependency_graph["edges"] if edge["to"] != "checklist:truth-table-measured-devices"
        ]

        errors = validate_dependency_graph(dependency_graph, checklist)

        self.assertIn(
            "asyncActivationDependencyGraph checklist item has no predecessor: truth-table-measured-devices",
            errors,
        )

    def test_async_activation_invariant_report_generates_pass_contract(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/check_async_activation_invariants.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        report = json.loads((ROOT / "build" / "qa" / "async-activation-invariant-report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "pass")
        self.assertTrue(all(report["checks"].values()))
        self.assertTrue(all(row["scenarioEvidencePresent"] for row in report["backendRows"]))
        self.assertTrue(all(row["docEvidencePresent"] for row in report["backendRows"]))
        self.assertTrue(all(row["effectiveAsyncEnabled"] is False for row in report["backendRows"]))

    def test_async_activation_invariant_report_rejects_missing_scenario_evidence(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.check_async_activation_invariants import build_report, validate_report

        report = build_report()
        report["checks"]["scenarioEvidencePresent"] = False
        report["backendRows"][0]["scenarioEvidencePresent"] = False

        errors = validate_report(report)

        self.assertIn("asyncActivationInvariantReport.checks.scenarioEvidencePresent must be true", errors)
        self.assertIn("asyncActivationInvariantReport.vulkan.scenarioEvidencePresent must be true", errors)

    def test_phase1_frame_graph_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase1_frame_graph_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        report = json.loads(
            (ROOT / "build" / "qa" / "phase1-frame-graph-foundation-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-1-frame-graph-foundation")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertEqual(report["gates"]["frameGraphValidate"]["status"], "pass")
        self.assertEqual(report["gates"]["graphDocsFresh"]["status"], "pass")
        self.assertEqual(report["gates"]["dualPathParity"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["runtimeContractScenarioReports"], 1)

    def test_phase1_frame_graph_acceptance_report_rejects_missing_runtime_evidence(self) -> None:
        sys.path.insert(0, str(ROOT))
        import tools.render_graph.generate_phase1_frame_graph_acceptance_report as acceptance

        original_root = acceptance.SCENARIO_RUN_ROOT
        try:
            acceptance.SCENARIO_RUN_ROOT = ROOT / "build" / "missing-scenario-runs-for-test"
            report = acceptance.build_report()
            errors = acceptance.validate_report(report)
        finally:
            acceptance.SCENARIO_RUN_ROOT = original_root

        self.assertEqual(report["gates"]["runtimeContractEvidence"]["status"], "fail")
        self.assertIn("phase1FrameGraphFoundationAcceptanceReport.runtimeContractEvidence must pass", errors)

    def test_phase1_frame_graph_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase1_frame_graph_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase1-frame-graph-foundation-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {"readyToAccept": True},
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase1-frame-graph-foundation-acceptance-report.json",
                "markdown": "build/qa/phase1-frame-graph-foundation-acceptance-report.md",
                "readyToAccept": True,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_feature_frame_graph_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_feature_frame_graph_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        report = json.loads(
            (ROOT / "build" / "qa" / "feature-frame-graph-acceptance-report.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["feature"]["id"], "feature-frame-graph")
        self.assertEqual(report["feature"]["roadmapStatus"], "accepted")
        self.assertTrue(report["feature"]["readyToAccept"])
        self.assertEqual(report["gates"]["acceptedMilestones"]["status"], "pass")
        self.assertEqual(report["gates"]["foundationAcceptance"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 61)

    def test_feature_frame_graph_acceptance_report_rejects_missing_foundation_acceptance(self) -> None:
        sys.path.insert(0, str(ROOT))
        import tools.render_graph.generate_feature_frame_graph_acceptance_report as acceptance

        original_report = acceptance.FOUNDATION_REPORT
        try:
            acceptance.FOUNDATION_REPORT = ROOT / "build" / "qa" / "missing-foundation-acceptance-report.json"
            report = acceptance.build_report()
            errors = acceptance.validate_report(report)
        finally:
            acceptance.FOUNDATION_REPORT = original_report

        self.assertEqual(report["gates"]["foundationAcceptance"]["status"], "fail")
        self.assertIn("featureFrameGraphAcceptanceReport.foundationAcceptance must pass", errors)

    def test_feature_frame_graph_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_frame_graph_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "feature-frame-graph-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "feature": {"readyToAccept": True},
            "gates": {"roadmapFeature": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/feature-frame-graph-acceptance-report.json",
                "markdown": "build/qa/feature-frame-graph-acceptance-report.md",
                "readyToAccept": True,
                "gates": ["roadmapFeature"],
            },
        )

    def test_feature_async_compute_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_feature_async_compute_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeAsyncEnabled"])
        report = json.loads(
            (ROOT / "build" / "qa" / "feature-async-compute-acceptance-report.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["feature"]["id"], "feature-async-compute")
        self.assertEqual(report["feature"]["roadmapStatus"], "accepted")
        self.assertTrue(report["feature"]["readyToAccept"])
        self.assertFalse(report["feature"]["runtimeAsyncEnabled"])
        self.assertEqual(report["gates"]["asyncComputeCoreAcceptance"]["status"], "pass")
        self.assertEqual(report["gates"]["measuredDefaultPolicy"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 62)

    def test_feature_async_compute_acceptance_report_rejects_missing_core_acceptance(self) -> None:
        sys.path.insert(0, str(ROOT))
        import tools.render_graph.generate_feature_async_compute_acceptance_report as acceptance

        original_report = acceptance.ASYNC_CORE_REPORT
        try:
            acceptance.ASYNC_CORE_REPORT = ROOT / "build" / "qa" / "missing-async-compute-core-report.json"
            report = acceptance.build_report()
            errors = acceptance.validate_report(report)
        finally:
            acceptance.ASYNC_CORE_REPORT = original_report

        self.assertEqual(report["gates"]["asyncComputeCoreAcceptance"]["status"], "fail")
        self.assertIn("featureAsyncComputeAcceptanceReport.asyncComputeCoreAcceptance must pass", errors)

    def test_feature_async_compute_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_async_compute_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "feature-async-compute-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "feature": {"readyToAccept": True, "runtimeAsyncEnabled": False},
            "gates": {"roadmapFeature": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/feature-async-compute-acceptance-report.json",
                "markdown": "build/qa/feature-async-compute-acceptance-report.md",
                "readyToAccept": True,
                "runtimeAsyncEnabled": False,
                "gates": ["roadmapFeature"],
            },
        )

    def test_async_scheduler_core_readiness_report_generates_contract_review_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_async_scheduler_core_readiness_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyForContractReview"])
        self.assertFalse(result["readyForRuntimeAsync"])
        self.assertEqual(result["backends"], ["dx12", "vulkan", "webgpu"])
        report = json.loads(
            (ROOT / "build" / "qa" / "async-scheduler-core-readiness-report.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["status"], "pass")
        self.assertTrue(report["readiness"]["readyForContractReview"])
        self.assertFalse(report["readiness"]["readyForRuntimeAsync"])
        self.assertTrue(all(report["checks"].values()))
        self.assertTrue(all(row["scenarioEvidencePresent"] for row in report["backendRows"]))
        self.assertTrue(all(row["runtimeActivationAllowed"] is False for row in report["backendRows"]))
        self.assertTrue(all(row["asyncDefaultAllowed"] is False for row in report["backendRows"]))
        self.assertTrue(all(row["scenarioEvidencePresent"] for row in report["candidateRows"]))

    def test_async_scheduler_core_readiness_report_rejects_runtime_async_ready_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_scheduler_core_readiness_report import build_report, validate_report

        report = build_report()
        report["readiness"]["readyForRuntimeAsync"] = True
        report["checks"]["runtimeAsyncNotReady"] = False
        report["backendRows"][0]["runtimeActivationAllowed"] = True

        errors = validate_report(report)

        self.assertIn("asyncSchedulerCoreReadinessReport.readyForRuntimeAsync must be false", errors)
        self.assertIn("asyncSchedulerCoreReadinessReport.checks.runtimeAsyncNotReady must be true", errors)
        self.assertIn("asyncSchedulerCoreReadinessReport.dx12.runtimeActivationAllowed must be false", errors)

    def test_async_scheduler_core_readiness_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_async_scheduler_core_readiness_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "async-scheduler-core-readiness-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "readiness": {"readyForContractReview": True, "readyForRuntimeAsync": False},
            "backendRows": [{"backend": "vulkan"}, {"backend": "dx12"}],
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/async-scheduler-core-readiness-report.json",
                "markdown": "build/qa/async-scheduler-core-readiness-report.md",
                "readyForContractReview": True,
                "readyForRuntimeAsync": False,
                "backends": ["dx12", "vulkan"],
            },
        )

    def test_phase1_async_compute_core_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase1_async_compute_core_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeAsyncEnabled"])
        report = json.loads(
            (ROOT / "build" / "qa" / "phase1-async-compute-core-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-1-async-compute-core")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertFalse(report["milestone"]["runtimeAsyncEnabled"])
        self.assertEqual(report["gates"]["asyncSchedulerValidate"]["status"], "pass")
        self.assertEqual(report["gates"]["singleQueueFallback"]["status"], "pass")
        self.assertEqual(report["gates"]["measuredDefaultPolicy"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 60)

    def test_phase1_async_compute_core_acceptance_report_rejects_runtime_async_enabled_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase1_async_compute_core_acceptance_report import build_report, validate_report

        report = build_report()
        report["milestone"]["runtimeAsyncEnabled"] = True

        errors = validate_report(report)

        self.assertIn("phase1AsyncComputeCoreAcceptanceReport.runtimeAsyncEnabled must remain false", errors)

    def test_phase1_async_compute_core_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase1_async_compute_core_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase1-async-compute-core-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {"readyToAccept": True, "runtimeAsyncEnabled": False},
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase1-async-compute-core-acceptance-report.json",
                "markdown": "build/qa/phase1-async-compute-core-acceptance-report.md",
                "readyToAccept": True,
                "runtimeAsyncEnabled": False,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase2_resource_binding_architecture_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase2_resource_binding_architecture_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeBindingBehaviorChanged"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["overBudgetRows"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase2-resource-binding-architecture-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-2-resource-binding-architecture")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertFalse(report["milestone"]["runtimeBindingBehaviorChanged"])
        self.assertEqual(report["milestone"]["runtimeReadyBackends"], 0)
        self.assertEqual(report["milestone"]["overBudgetRows"], 0)
        self.assertEqual(report["gates"]["contractSurface"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 67)

    def test_phase2_resource_binding_architecture_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase2_resource_binding_architecture_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "phase2-resource-binding-architecture-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "milestone": {
                "readyToAccept": True,
                "runtimeBindingBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "overBudgetRows": 0,
            },
            "gates": {"roadmapMilestone": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/phase2-resource-binding-architecture-acceptance-report.json",
                "markdown": "build/qa/phase2-resource-binding-architecture-acceptance-report.md",
                "readyToAccept": True,
                "runtimeBindingBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "overBudgetRows": 0,
                "gates": ["roadmapMilestone"],
            },
        )

    def test_phase2_resource_binding_architecture_acceptance_report_rejects_bad_contract_surface(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase2_resource_binding_architecture_acceptance_report import build_report, validate_report

        report = build_report()
        report["gates"]["contractSurface"]["status"] = "fail"
        report["milestone"]["runtimeReadyBackends"] = 1

        errors = validate_report(report)

        self.assertIn("phase2ResourceBindingArchitectureAcceptanceReport.contractSurface must pass", errors)
        self.assertIn("phase2ResourceBindingArchitectureAcceptanceReport.runtimeReadyBackends must remain 0", errors)

    def test_phase3_pipeline_shader_architecture_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase3_pipeline_shader_architecture_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimePipelineBehaviorChanged"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyVariantFamilies"], 0)
        self.assertEqual(result["runtimeReadyInterfaces"], 0)
        self.assertEqual(result["runtimeReadyVariantCaches"], 0)
        self.assertEqual(result["runtimeReadyBackendCaches"], 0)
        self.assertEqual(result["runtimeReadyVariantStates"], 0)
        self.assertEqual(result["runtimeReadyBackendStates"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase3-pipeline-shader-architecture-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-3-pipeline-shader-architecture")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertFalse(report["milestone"]["runtimePipelineBehaviorChanged"])
        self.assertEqual(report["gates"]["pipelineShaderInventory"]["status"], "pass")
        self.assertEqual(report["gates"]["shaderInterfaceFoundation"]["status"], "pass")
        self.assertEqual(report["gates"]["pipelineCacheHashFoundation"]["status"], "pass")
        self.assertEqual(report["gates"]["pipelineStateSchemaFoundation"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 73)

    def test_phase3_pipeline_shader_architecture_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase3_pipeline_shader_architecture_acceptance_report import build_report, validate_report

        report = build_report()
        report["milestone"]["runtimePipelineBehaviorChanged"] = True
        report["milestone"]["runtimeReadyBackends"] = 1
        report["milestone"]["runtimeReadyVariantCaches"] = 1
        report["gates"]["pipelineCacheHashFoundation"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase3PipelineShaderArchitectureAcceptanceReport.runtimePipelineBehaviorChanged must remain false", errors)
        self.assertIn("phase3PipelineShaderArchitectureAcceptanceReport.runtimeReadyBackends must remain 0", errors)
        self.assertIn("phase3PipelineShaderArchitectureAcceptanceReport.runtimeReadyVariantCaches must remain 0", errors)
        self.assertIn("phase3PipelineShaderArchitectureAcceptanceReport.pipelineCacheHashFoundation must pass", errors)

    def test_phase4_commercial_visual_baseline_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase4_commercial_visual_baseline_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeVisualBehaviorChanged"])
        self.assertEqual(result["runtimeReadyFeatureGroups"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyScenarios"], 0)
        self.assertEqual(result["runtimeReadyCategories"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase4-commercial-visual-baseline-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-4-commercial-visual-baseline")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertFalse(report["milestone"]["runtimeVisualBehaviorChanged"])
        self.assertEqual(report["gates"]["commercialVisualInventory"]["status"], "pass")
        self.assertEqual(report["gates"]["visualGoldenManifest"]["status"], "pass")
        self.assertEqual(report["gates"]["visualBackendParityMatrix"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 77)

    def test_phase4_commercial_visual_baseline_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase4_commercial_visual_baseline_acceptance_report import build_report, validate_report

        report = build_report()
        report["milestone"]["runtimeVisualBehaviorChanged"] = True
        report["milestone"]["runtimeReadyBackends"] = 1
        report["milestone"]["runtimeReadyScenarios"] = 1
        report["gates"]["visualBackendParityMatrix"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase4CommercialVisualBaselineAcceptanceReport.runtimeVisualBehaviorChanged must remain false", errors)
        self.assertIn("phase4CommercialVisualBaselineAcceptanceReport.runtimeReadyBackends must remain 0", errors)
        self.assertIn("phase4CommercialVisualBaselineAcceptanceReport.runtimeReadyScenarios must remain 0", errors)
        self.assertIn("phase4CommercialVisualBaselineAcceptanceReport.visualBackendParityMatrix must pass", errors)

    def test_phase5_content_pipeline_foundation_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase5_content_pipeline_foundation_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeAssetLoadingBehaviorChanged"])
        self.assertEqual(result["runtimeReadySourceCategories"], 0)
        self.assertEqual(result["runtimeReadyDerivedCategories"], 0)
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["runtimeReadyToolInputs"], 0)
        self.assertEqual(result["runtimeReadyBuildRows"], 0)
        self.assertEqual(result["runtimeReadyHashRows"], 0)
        self.assertEqual(result["runtimeReadyReportRows"], 0)
        self.assertEqual(result["runtimeReadySampleReports"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase5-content-pipeline-foundation-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["milestone"]["id"], "phase-5-content-pipeline-foundation")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertFalse(report["milestone"]["runtimeAssetLoadingBehaviorChanged"])
        self.assertEqual(report["gates"]["contentPipelineInventory"]["status"], "pass")
        self.assertEqual(report["gates"]["reproducibleAssetBuildManifest"]["status"], "pass")
        self.assertEqual(report["gates"]["assetBuildReportSchemaFoundation"]["status"], "pass")
        self.assertEqual(report["gates"]["assetBuildReportInstanceContract"]["status"], "pass")
        self.assertEqual(report["counts"]["sourceAssetCategories"], 5)
        self.assertEqual(report["counts"]["derivedAssetCategories"], 5)
        self.assertEqual(report["counts"]["toolInputs"], 5)
        self.assertEqual(report["counts"]["buildRows"], 5)
        self.assertEqual(report["counts"]["reportFields"], 8)
        self.assertEqual(report["counts"]["sampleReports"], 5)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 82)

    def test_phase5_content_pipeline_foundation_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase5_content_pipeline_foundation_acceptance_report import build_report, validate_report

        report = build_report()
        report["milestone"]["runtimeAssetLoadingBehaviorChanged"] = True
        report["milestone"]["runtimeReadyBackends"] = 1
        report["milestone"]["runtimeReadyBuildRows"] = 1
        report["gates"]["assetBuildReportInstanceContract"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase5ContentPipelineFoundationAcceptanceReport.runtimeAssetLoadingBehaviorChanged must remain false", errors)
        self.assertIn("phase5ContentPipelineFoundationAcceptanceReport.runtimeReadyBackends must remain 0", errors)
        self.assertIn("phase5ContentPipelineFoundationAcceptanceReport.runtimeReadyBuildRows must remain 0", errors)
        self.assertIn("phase5ContentPipelineFoundationAcceptanceReport.assetBuildReportInstanceContract must pass", errors)

    def test_phase6_visibility_gpu_work_submission_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_phase6_visibility_gpu_work_submission_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeVisibilityBehaviorChanged"])
        self.assertFalse(result["runtimeSubmissionBehaviorChanged"])
        self.assertFalse(result["runtimeTelemetryBehaviorChanged"])
        self.assertEqual(result["runtimeReadyVisibilityCategories"], 0)
        self.assertEqual(result["runtimeReadySubmissionWorkItems"], 0)
        self.assertEqual(result["runtimeReadyTelemetryRows"], 0)
        self.assertEqual(result["runtimeReadyInventoryBackends"], 0)
        self.assertEqual(result["runtimeReadyFixtureRows"], 0)
        self.assertEqual(result["runtimeReadyFixtureBackends"], 0)
        self.assertEqual(result["runtimeReadyTelemetryMetricRows"], 0)
        self.assertEqual(result["runtimeReadyTelemetryBackends"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "phase6-visibility-gpu-work-submission-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["$schema"], "schemas/qa/phase6-visibility-gpu-work-submission-acceptance-report.schema.json")
        self.assertEqual(report["milestone"]["id"], "phase-6-visibility-gpu-work-submission")
        self.assertEqual(report["milestone"]["roadmapStatus"], "accepted")
        self.assertTrue(report["milestone"]["readyToAccept"])
        self.assertEqual(report["gates"]["visibilityGpuWorkSubmissionInventory"]["status"], "pass")
        self.assertEqual(report["gates"]["visibilityCorrectnessFixtures"]["status"], "pass")
        self.assertEqual(report["gates"]["gpuWorkTelemetryManifest"]["status"], "pass")
        self.assertEqual(report["counts"]["visibilityCategories"], 5)
        self.assertEqual(report["counts"]["submissionWorkItems"], 5)
        self.assertEqual(report["counts"]["inventoryTelemetryRows"], 5)
        self.assertEqual(report["counts"]["fixtureRows"], 5)
        self.assertEqual(report["counts"]["telemetryMetricRows"], 5)
        self.assertEqual(report["counts"]["telemetryBackends"], 3)
        self.assertEqual(report["counts"]["fallbackMetricRows"], 5)
        self.assertEqual(report["counts"]["fallbackBackendRows"], 3)
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 86)

    def test_phase6_visibility_gpu_work_submission_acceptance_report_rejects_runtime_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_phase6_visibility_gpu_work_submission_acceptance_report import (
            build_report,
            validate_report,
        )

        report = build_report()
        report["milestone"]["runtimeVisibilityBehaviorChanged"] = True
        report["milestone"]["runtimeSubmissionBehaviorChanged"] = True
        report["milestone"]["runtimeTelemetryBehaviorChanged"] = True
        report["milestone"]["runtimeReadyTelemetryBackends"] = 1
        report["gates"]["gpuWorkTelemetryManifest"]["status"] = "fail"

        errors = validate_report(report)

        self.assertIn("phase6VisibilityGpuWorkSubmissionAcceptanceReport.runtimeVisibilityBehaviorChanged must remain false", errors)
        self.assertIn("phase6VisibilityGpuWorkSubmissionAcceptanceReport.runtimeSubmissionBehaviorChanged must remain false", errors)
        self.assertIn("phase6VisibilityGpuWorkSubmissionAcceptanceReport.runtimeTelemetryBehaviorChanged must remain false", errors)
        self.assertIn("phase6VisibilityGpuWorkSubmissionAcceptanceReport.runtimeReadyTelemetryBackends must remain 0", errors)
        self.assertIn("phase6VisibilityGpuWorkSubmissionAcceptanceReport.gpuWorkTelemetryManifest must pass", errors)

    def test_feature_bindless_bounded_fallback_acceptance_report_generates_ready_evidence(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/render_graph/generate_feature_bindless_bounded_fallback_acceptance_report.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["readyToAccept"])
        self.assertFalse(result["runtimeBindingBehaviorChanged"])
        self.assertEqual(result["runtimeReadyBackends"], 0)
        self.assertEqual(result["overBudgetRows"], 0)
        report = json.loads(
            (ROOT / "build" / "qa" / "feature-bindless-bounded-fallback-acceptance-report.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["feature"]["id"], "feature-bindless-bounded-fallback")
        self.assertEqual(report["feature"]["roadmapStatus"], "accepted")
        self.assertTrue(report["feature"]["readyToAccept"])
        self.assertFalse(report["feature"]["runtimeBindingBehaviorChanged"])
        self.assertEqual(report["feature"]["runtimeReadyBackends"], 0)
        self.assertEqual(report["feature"]["overBudgetRows"], 0)
        self.assertEqual(report["gates"]["phase2Acceptance"]["status"], "pass")
        self.assertEqual(report["gates"]["contractSurface"]["status"], "pass")
        self.assertGreaterEqual(report["counts"]["qualityGateSteps"], 68)

    def test_feature_bindless_bounded_fallback_acceptance_report_rejects_runtime_binding_claim(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_bindless_bounded_fallback_acceptance_report import build_report, validate_report

        report = build_report()
        report["feature"]["runtimeBindingBehaviorChanged"] = True
        report["feature"]["runtimeReadyBackends"] = 1
        report["feature"]["overBudgetRows"] = 1

        errors = validate_report(report)

        self.assertIn("featureBindlessBoundedFallbackAcceptanceReport.runtimeBindingBehaviorChanged must remain false", errors)
        self.assertIn("featureBindlessBoundedFallbackAcceptanceReport.runtimeReadyBackends must remain 0", errors)
        self.assertIn("featureBindlessBoundedFallbackAcceptanceReport.overBudgetRows must remain 0", errors)

    def test_feature_bindless_bounded_fallback_policy_gates_reject_unbounded_or_non_webgpu_policy(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_bindless_bounded_fallback_acceptance_report import (
            budgets_gate,
            foundation_gate,
            inventory_gate,
        )

        inventory = json.loads((ROOT / "docs" / "render-graph" / "resource-binding-architecture-inventory.json").read_text(encoding="utf-8"))
        inventory["policy"]["unboundedBindlessAllowed"] = True
        inventory["backendRows"][0]["requiresBoundedFallback"] = False
        inventory_ok, _ = inventory_gate(inventory)

        foundation = json.loads((ROOT / "docs" / "render-graph" / "resource-binding-schema-foundation.json").read_text(encoding="utf-8"))
        foundation["policy"]["webgpuCompatibleLayoutsRequired"] = False
        foundation["bindingLayoutRows"][0]["webgpuCompatible"] = False
        foundation_ok, _ = foundation_gate(foundation)

        budgets = json.loads((ROOT / "docs" / "render-graph" / "resource-binding-layout-budgets.json").read_text(encoding="utf-8"))
        budgets["policy"]["webgpuBaselineRequired"] = False
        budgets["layoutBudgetRows"][0]["withinWebgpuBaseline"] = False
        budgets_ok, _ = budgets_gate(budgets)

        self.assertFalse(inventory_ok)
        self.assertFalse(foundation_ok)
        self.assertFalse(budgets_ok)

    def test_feature_bindless_bounded_fallback_summary_payload_is_policy_driven(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_feature_bindless_bounded_fallback_acceptance_report import (
            summary_payload,
            validate_presentation_policy,
        )

        policy = json.loads(
            (ROOT / "data" / "render-graph" / "feature-bindless-bounded-fallback-presentation-policy.json").read_text(
                encoding="utf-8"
            )
        )
        report = {
            "feature": {
                "readyToAccept": True,
                "runtimeBindingBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "overBudgetRows": 0,
            },
            "gates": {"roadmapFeature": {"status": "pass"}},
        }

        self.assertEqual(validate_presentation_policy(policy), [])
        self.assertEqual(
            summary_payload(report, True, policy["cliSummary"]["fields"]),
            {
                "status": "pass",
                "checked": True,
                "report": "build/qa/feature-bindless-bounded-fallback-acceptance-report.json",
                "markdown": "build/qa/feature-bindless-bounded-fallback-acceptance-report.md",
                "readyToAccept": True,
                "runtimeBindingBehaviorChanged": False,
                "runtimeReadyBackends": 0,
                "overBudgetRows": 0,
                "gates": ["roadmapFeature"],
            },
        )

    def test_quality_gate_acceptance_refresh_allows_only_stale_acceptance_artifacts(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.render_graph_common import quality_gate_allows_acceptance_refresh, quality_gate_commands_available

        stale_report = {
            "status": "fail",
            "steps": [{
                "name": "python tools/render_graph/generate_feature_bindless_bounded_fallback_acceptance_report.py --check",
                "status": "fail",
                "stdoutTail": ["stale generated acceptance artifact: build/qa/example.json"],
            }],
        }
        stale_manifest = {"status": "fail"}
        build_report = {
            "status": "fail",
            "steps": [{
                "name": "cmake --build --preset vs2022-debug",
                "status": "fail",
                "stdoutTail": ["compile failed"],
            }],
        }
        readiness_cycle_report = {
            "status": "fail",
            "steps": [{
                "name": "python tools/render_graph/generate_async_scheduler_core_readiness_report.py",
                "status": "fail",
                "stdoutTail": ["quality gate report and run manifest must be non-failing evidence"],
            }],
        }
        unittest_stale_report = {
            "status": "fail",
            "steps": [{
                "name": "python -m unittest discover -s tools/tests",
                "status": "fail",
                "stderrTail": [
                    "stale generated acceptance artifact: build/qa/phase1-async-compute-core-acceptance-report.json",
                    "FAILED (failures=2)",
                ],
            }],
        }
        acceptance_quality_cycle_report = {
            "status": "fail",
            "steps": [{
                "name": "python tools/render_graph/generate_feature_vrs_acceptance_report.py --check",
                "status": "fail",
                "stdoutTail": [
                    "featureVrsAcceptanceReport.qualityGate must pass",
                    "featureVrsAcceptanceReport.reportContract must pass",
                ],
            }],
        }

        self.assertTrue(quality_gate_allows_acceptance_refresh(stale_report, stale_manifest))
        self.assertTrue(quality_gate_allows_acceptance_refresh(readiness_cycle_report, stale_manifest))
        self.assertTrue(quality_gate_allows_acceptance_refresh(unittest_stale_report, stale_manifest))
        self.assertTrue(quality_gate_allows_acceptance_refresh(acceptance_quality_cycle_report, stale_manifest))
        self.assertFalse(quality_gate_allows_acceptance_refresh(build_report, stale_manifest))

        with tempfile.TemporaryDirectory() as temp_dir:
            partial_report = Path(temp_dir) / "quality-gate-report.json"
            partial_report.write_text(json.dumps(acceptance_quality_cycle_report), encoding="utf-8")
            self.assertTrue(
                quality_gate_commands_available(
                    partial_report,
                    ["generate_visibility_gpu_work_submission_inventory.py"],
                )
            )

    def test_active_quality_gate_evidence_unblocks_clean_copy_acceptance_report(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph import generate_phase6_visibility_gpu_work_submission_acceptance_report as phase6

        old_env = os.environ.copy()
        old_report = phase6.QUALITY_GATE_REPORT
        old_manifest = phase6.QUALITY_GATE_MANIFEST
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_dir = Path(temp_dir)
            failed_report = missing_dir / "quality-gate-report.json"
            failed_manifest = missing_dir / "quality-gate-run-manifest.json"
            failed_report.write_text(
                json.dumps({"status": "fail", "steps": [{"name": "old failure", "status": "fail"}]}),
                encoding="utf-8",
            )
            failed_manifest.write_text(json.dumps({"status": "fail"}), encoding="utf-8")
            phase6.QUALITY_GATE_REPORT = failed_report
            phase6.QUALITY_GATE_MANIFEST = failed_manifest
            try:
                os.environ["VULKAN_SAMPLE_QUALITY_GATE_ACTIVE"] = "1"
                os.environ["VULKAN_SAMPLE_QUALITY_GATE_EXPECTED_STEPS"] = "130"
                os.environ["VULKAN_SAMPLE_QUALITY_GATE_RUN_ID"] = "qg-test-clean-copy"
                ok, evidence, steps = phase6.quality_gate()
            finally:
                phase6.QUALITY_GATE_REPORT = old_report
                phase6.QUALITY_GATE_MANIFEST = old_manifest
                os.environ.clear()
                os.environ.update(old_env)

        self.assertTrue(ok)
        self.assertIn("active quality gate run qg-test-clean-copy", evidence)
        self.assertEqual(steps, 130)

    def test_queue_schedule_schema_validation_rejects_missing_schema(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_queue_schedule import validate_schedule_schema

        schedule = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-queue-schedule.json").read_text(encoding="utf-8"))
        del schedule["$schema"]

        errors = validate_schedule_schema(schedule)

        self.assertIn("queueSchedule missing required property $schema", errors)
        self.assertIn(
            "queueSchedule.$schema must be schemas/render-graph/queue-schedule.schema.json: None",
            errors,
        )

    def test_queue_schedule_schema_validation_rejects_bad_entry_shape(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_queue_schedule import validate_schedule_schema

        schedule = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-queue-schedule.json").read_text(encoding="utf-8"))
        schedule["entries"][0]["slot"] = "zero"
        schedule["entries"][0]["extra"] = True

        errors = validate_schedule_schema(schedule)

        self.assertIn("queueSchedule.entries[0] has unexpected property extra", errors)
        self.assertIn("queueSchedule.entries[0].slot must be an integer", errors)

    def test_contract_package_contains_all_sections_and_hashes(self) -> None:
        package = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-contract-package.json").read_text(encoding="utf-8"))
        graph = package["graphs"][0]

        self.assertEqual(package["packageVersion"], 1)
        self.assertEqual(set(graph["sections"]), {"graph", "stateTrace", "backendBarriers", "queueSchedule"})
        self.assertEqual(set(graph["hashes"]), {"graph", "stateTrace", "backendBarriers", "queueSchedule"})
        self.assertEqual(graph["sections"]["stateTrace"]["graph"], graph["id"])
        self.assertEqual(graph["sections"]["backendBarriers"]["graph"], graph["id"])
        self.assertEqual(graph["sections"]["queueSchedule"]["graph"], graph["id"])
        self.assertEqual(len(package["packageHash"]), 64)

    def test_contract_package_docs_include_hashes(self) -> None:
        text = (ROOT / "docs" / "render-graph" / "bootstrap-contract-package.md").read_text(encoding="utf-8")

        self.assertIn("Package hash", text)
        self.assertIn("State Trace Hash", text)
        self.assertIn("Queue Schedule Hash", text)

    def test_runtime_contract_header_matches_package(self) -> None:
        package = json.loads((ROOT / "docs" / "render-graph" / "bootstrap-contract-package.json").read_text(encoding="utf-8"))
        header = (ROOT / "include" / "vksample" / "generated" / "RenderGraphContract.hpp").read_text(encoding="utf-8")

        self.assertIn(package["packageHash"], header)
        self.assertIn(package["graphs"][0]["id"], header)
        self.assertIn(package["graphs"][0]["hashes"]["stateTrace"], header)
        self.assertIn("kBootstrapPassIds", header)
        self.assertIn("present-composite", header)
        self.assertIn("kBootstrapResourceCount = 4", header)
        self.assertIn("enum class QueueHandle", header)
        self.assertIn("enum class ResourceHandle", header)
        self.assertIn("enum class PassHandle", header)
        self.assertIn("enum class FrameGraphPassHandle", header)
        self.assertIn("enum class PipelineVariantHandle", header)
        self.assertIn("struct FrameGraphMapping", header)
        self.assertIn("kBootstrapFrameGraphMappings", header)
        self.assertIn("PresentComposite = 3", header)
        self.assertIn("kBootstrapFrameGraphMappingCount = 1", header)
        self.assertIn("kBootstrapPipelineVariantCount = 2", header)
        self.assertIn("kSceneShaderInterfaceVersion = 2", header)
        self.assertIn("kSceneShaderDescriptorBindingCount = 4", header)
        self.assertIn("kSceneShaderVertexBindingCount = 2", header)
        self.assertIn("kSceneShaderVertexAttributeCount = 9", header)
        self.assertIn("kSceneShaderInstanceMaterialLocation = 8", header)
        self.assertIn("kTextureDescriptorSetIndex = 0", header)
        self.assertIn("kTextureDescriptorBindingCount = 4", header)
        self.assertIn("kTextureDescriptorSceneTextureBinding = 0", header)
        self.assertIn("kTextureDescriptorSceneSamplerBinding = 1", header)
        self.assertIn("kTextureDescriptorCameraUniformBinding = 2", header)
        self.assertIn("kTextureDescriptorLightingUniformBinding = 3", header)
        self.assertIn("enum class TextureDescriptorTypeHandle", header)
        self.assertIn("kShaderStageVertexBit", header)
        self.assertIn("kShaderStageFragmentBit", header)
        self.assertIn("kTextureDescriptorSceneTextureType = TextureDescriptorTypeHandle::SampledImage", header)
        self.assertIn("kTextureDescriptorSceneTextureDescriptorCount = 1", header)
        self.assertIn("kTextureDescriptorSceneTextureStages = kShaderStageFragmentBit", header)
        self.assertIn("kTextureDescriptorCameraUniformType = TextureDescriptorTypeHandle::UniformBuffer", header)
        self.assertIn("kTextureDescriptorCameraUniformStages = kShaderStageVertexBit", header)
        self.assertIn("kScenePipelineDepthTestEnabled = true", header)
        self.assertIn("kScenePipelineDepthWriteEnabled = true", header)
        self.assertIn("kBootstrapFrameGraphPassIds", header)
        self.assertIn("kBootstrapPipelineVariantIds", header)
        self.assertIn("frameGraphPassId", header)
        self.assertIn("pipelineVariantId", header)
        self.assertIn("frameGraphMappingForFrameGraphPass", header)
        self.assertIn("renderGraphPassHandleForFrameGraphPass", header)
        self.assertIn("renderGraphPassIdForFrameGraphPass", header)
        self.assertIn("renderGraphPassForFrameGraphPass", header)
        self.assertIn("scene-color-depth", header)
        self.assertIn("kBootstrapScheduleEntryCount = 4", header)
        self.assertIn("kBootstrapAsyncSchedulerDefaultEntryCount = 1", header)
        self.assertIn("kBootstrapAsyncBackendAdapterCount = 3", header)
        self.assertIn("kBootstrapAsyncBackendAdapterPlanEntryCount = 3", header)
        self.assertIn("kBootstrapAsyncSchedulerEnabledByDefault = false", header)
        self.assertIn("kBootstrapAsyncSchedulerDefaultMode", header)
        self.assertIn("kBootstrapAsyncSchedulerRequiresDeviceTruthTable = true", header)
        self.assertIn("kBootstrapAsyncSchedulerRequiresGpuTiming = true", header)
        self.assertIn("kBootstrapAsyncSchedulerRequiresCpuTiming = true", header)
        self.assertIn("kBootstrapAsyncSchedulerRegressionWindow", header)
        self.assertIn("kBootstrapAsyncBackendAdapterSharedPlanRequired = true", header)
        self.assertIn("kBootstrapAsyncBackendAdapterFallbackExecutionRequired = true", header)
        self.assertIn("kBootstrapAsyncBackendAdapterAsyncExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncBackendPlanAdaptersPath", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTablePath", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableRequiredEvidenceCount = 6", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableMeasuredDeviceCount = 0", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault = true", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableAllowUnknownDevices = true", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableBackendAsyncExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowed = false", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCapturePath", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureRequiredEvidenceCount = 6", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureCapturedEvidenceCount = 3", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureDeferredEvidenceCount = 3", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureDryRunOnly = true", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureBackendAsyncExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureWritesTruthTableRows = false", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowed = false", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCapturePath", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureRequiredEvidenceCount = 6", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidenceCount = 3", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureCapturedEvidenceCount = 3", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReadyCount = 0", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureOutputRowReadyCount = 0", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureDryRunOnly = true", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureMeasurementExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureWritesTruthTableRows = false", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowed = false", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportContractPath", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportManifestRequiredFieldCount = 6", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportDryRunOnly = true", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled = false", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportWritesTruthTableRows = false", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed = false", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportManifestFile", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionContractPath", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionValidationGateCount = 11", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionReadyCount = 0", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionRowsAcceptedCount = 0", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionTruthTablePatchReadyCount = 0", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionDryRunOnly = true", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled = false", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled = false", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionWritesTruthTableRows = false", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed = false", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionCandidateTruthTablePatch", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryPath", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryStatus", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestPresent", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryIngestionArtifactManifestWriteDecisions", header)
        self.assertIn("kBootstrapAsyncSchedulerActivationPreflightPath", header)
        self.assertIn("kBootstrapAsyncSchedulerActivationPreflightBackendRowCount = 3", header)
        self.assertIn("kBootstrapAsyncSchedulerActivationAllowed = false", header)
        self.assertIn("kBootstrapAsyncBackendActivationMatrixPath", header)
        self.assertIn("kBootstrapAsyncBackendActivationMatrixRowCount = 3", header)
        self.assertIn("kBootstrapAsyncBackendActivationMatrixGlobalActivationAllowed = false", header)
        self.assertIn("kBootstrapAsyncActivationTransitionChecklistPath", header)
        self.assertIn("kBootstrapAsyncActivationTransitionChecklistItemCount = 18", header)
        self.assertIn("kBootstrapAsyncActivationTransitionChecklistStatus", header)
        self.assertIn("kBootstrapAsyncActivationTransitionChecklistItemIds", header)
        self.assertIn("runtime-header-effective-async", header)
        self.assertIn("kBootstrapAsyncActivationDependencyGraphPath", header)
        self.assertIn("kBootstrapAsyncActivationDependencyGraphNodeCount = 31", header)
        self.assertIn("kBootstrapAsyncActivationDependencyGraphEdgeCount = 48", header)
        self.assertIn("kBootstrapAsyncActivationDependencyGraphNodeIds", header)
        self.assertIn("checklist:runtime-header-effective-async", header)
        self.assertIn("struct ScheduleEntry", header)
        self.assertIn("struct AsyncSchedulerDefaultEntry", header)
        self.assertIn("struct AsyncBackendAdapterPlanEntry", header)
        self.assertIn("struct AsyncBackendActivationMatrixRow", header)
        self.assertIn("struct AsyncDeviceTruthTableBackendRow", header)
        self.assertIn("struct AsyncDeviceIdentityCaptureBackendRow", header)
        self.assertIn("struct AsyncTimingEvidenceCaptureBackendRow", header)
        self.assertIn("struct AsyncTimingSampleExportBackendRow", header)
        self.assertIn("struct AsyncMeasurementIngestionBackendRow", header)
        self.assertIn("struct AsyncMeasurementIngestionWriteRequest", header)
        self.assertIn("struct AsyncReadinessSummaryBackendRow", header)
        self.assertIn("struct AsyncSchedulerActivationPreflightBackendRow", header)
        self.assertIn("kBootstrapScheduleEntries", header)
        self.assertIn("kBootstrapSchedulePassIds", header)
        self.assertIn("kBootstrapScheduleAsyncCandidatePassIds", header)
        self.assertIn("kBootstrapAsyncSchedulerDefaultEntries", header)
        self.assertIn("kBootstrapAsyncSchedulerDefaultPassIds", header)
        self.assertIn("kBootstrapAsyncSchedulerDefaultFallbackQueueIds", header)
        self.assertIn("kBootstrapAsyncBackendIds", header)
        self.assertIn("kBootstrapAsyncBackendAdapterPlanEntries", header)
        self.assertIn("kBootstrapAsyncBackendActivationMatrixRows", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableRequiredEvidence", header)
        self.assertIn("kBootstrapAsyncDeviceTruthTableBackendRows", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureCapturedEvidence", header)
        self.assertIn("kBootstrapAsyncDeviceIdentityCaptureBackendRows", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureCapturedEvidence", header)
        self.assertIn("kBootstrapAsyncTimingEvidenceCaptureBackendRows", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportBackendRows", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportManifestRequiredFields", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionBackendRows", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionRequiredValidationGates", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryBackendRows", header)
        self.assertIn("kBootstrapAsyncReadinessSummaryTruthTableMeasuredDeviceCounts", header)
        self.assertIn("kBootstrapAsyncSchedulerActivationPreflightBackendRows", header)
        self.assertIn("kBootstrapAsyncSchedulerActivationAllowedByBackend", header)
        self.assertIn("enum class BackendHandle", header)
        self.assertIn("scheduleEntryForPass", header)
        self.assertIn("queueIdForScheduledPass", header)
        self.assertIn("fallbackQueueIdForScheduledPass", header)
        self.assertIn("isAsyncCandidate", header)
        self.assertIn("asyncSchedulerDefaultEntryForPass", header)
        self.assertIn("asyncEnabledByDefault", header)
        self.assertIn("asyncDefaultFallbackQueueIdForPass", header)
        self.assertIn("asyncDefaultModeForPass", header)
        self.assertIn("asyncDefaultReasonForPass", header)
        self.assertIn("backendId", header)
        self.assertIn("asyncBackendAdapterPlanEntryForBackendAndPass", header)
        self.assertIn("asyncBackendAdapterExecutionQueueIdForBackendAndPass", header)
        self.assertIn("asyncBackendAdapterEnabledForBackendAndPass", header)
        self.assertIn("asyncBackendActivationMatrixRowForBackendAndPass", header)
        self.assertIn("asyncBackendActivationEffectiveAsyncEnabledForBackendAndPass", header)
        self.assertIn("asyncActivationTransitionChecklistBlockedUntilMeasuredOptIn", header)
        self.assertIn("asyncActivationDependencyGraphBlockedUntilMeasuredOptIn", header)
        self.assertIn("asyncDeviceTruthTableBackendRowForBackend", header)
        self.assertIn("asyncDeviceTruthTableUnknownDeviceModeForBackend", header)
        self.assertIn("asyncDeviceTruthTableAsyncDefaultAllowedForBackend", header)
        self.assertIn("asyncDeviceIdentityCaptureBackendRowForBackend", header)
        self.assertIn("asyncDeviceIdentityCaptureModeForBackend", header)
        self.assertIn("asyncDeviceIdentityCaptureOutputRowReadyForBackend", header)
        self.assertIn("asyncTimingEvidenceCaptureBackendRowForBackend", header)
        self.assertIn("asyncTimingEvidenceCaptureModeForBackend", header)
        self.assertIn("asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend", header)
        self.assertIn("asyncTimingSampleExportBackendRowForBackend", header)
        self.assertIn("asyncTimingSampleExportRuntimeReadyForBackend", header)
        self.assertIn("struct AsyncTimingSampleExportWriteRequest", header)
        self.assertIn("asyncMeasurementIngestionBackendRowForBackend", header)
        self.assertIn("asyncMeasurementIngestionReadyForBackend", header)
        self.assertIn("asyncMeasurementIngestionWriteAllowed", header)
        self.assertIn("kBootstrapAsyncMeasurementIngestionArtifactManifestPath", header)
        self.assertIn("struct AsyncMeasurementIngestionArtifactManifestRow", header)
        self.assertIn("asyncMeasurementIngestionArtifactManifestRowAt", header)
        self.assertIn("asyncMeasurementIngestionArtifactManifestWriteAllowed", header)
        self.assertIn("asyncTimingSampleExportWriteAllowed", header)
        self.assertIn("kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled", header)
        self.assertIn("request.explicitWriteApproval", header)
        self.assertIn("asyncReadinessSummaryBackendRowForBackend", header)
        self.assertIn("asyncReadinessSummaryBlockedForAsyncEnablement", header)
        self.assertIn("asyncSchedulerActivationPreflightBackendRowForBackend", header)
        self.assertIn("asyncSchedulerActivationAllowedForBackend", header)
        self.assertIn("kBootstrapAsyncSchedulerCoreContractPath", header)
        self.assertIn("struct AsyncSchedulerCoreBackendRow", header)
        self.assertIn("asyncSchedulerCoreBackendRowForBackend", header)
        self.assertIn("asyncSchedulerCoreBlockedForAsyncActivation", header)
        self.assertIn("namespace vksample::generated::render_graph", header)

    def test_cpp_contract_anchor_includes_generated_header(self) -> None:
        source = (ROOT / "tests" / "render_graph_contract.cpp").read_text(encoding="utf-8")
        cmake = (ROOT / "tests" / "CMakeLists.txt").read_text(encoding="utf-8")

        self.assertIn('#include "vksample/generated/RenderGraphContract.hpp"', source)
        self.assertIn("checkRenderGraphContract", source)
        self.assertIn("render_graph_contract.cpp", cmake)
        self.assertIn("scheduleEntryForPass", source)
        self.assertIn("queueIdForScheduledPass", source)
        self.assertIn("asyncSchedulerDefaultEntryForPass", source)
        self.assertIn("asyncDefaultFallbackQueueIdForPass", source)
        self.assertIn("asyncDefaultModeForPass", source)
        self.assertIn("asyncBackendAdapterPlanEntryForBackendAndPass", source)
        self.assertIn("asyncBackendAdapterExecutionQueueIdForBackendAndPass", source)
        self.assertIn("asyncBackendActivationMatrixRowForBackendAndPass", source)
        self.assertIn("asyncBackendActivationEffectiveAsyncEnabledForBackendAndPass", source)
        self.assertIn("asyncDeviceTruthTableBackendRowForBackend", source)
        self.assertIn("asyncDeviceTruthTableUnknownDeviceModeForBackend", source)
        self.assertIn("asyncDeviceIdentityCaptureBackendRowForBackend", source)
        self.assertIn("asyncDeviceIdentityCaptureOutputRowReadyForBackend", source)
        self.assertIn("asyncTimingEvidenceCaptureBackendRowForBackend", source)
        self.assertIn("asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend", source)
        self.assertIn("asyncTimingSampleExportBackendRowForBackend", source)
        self.assertIn("asyncTimingSampleExportRuntimeReadyForBackend", source)
        self.assertIn("asyncTimingSampleExportWriteAllowed", source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestRowAt", source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestWriteAllowed", source)
        self.assertIn("asyncReadinessSummaryBackendRowForBackend", source)
        self.assertIn("asyncReadinessSummaryBlockedForAsyncEnablement", source)
        self.assertIn("asyncSchedulerActivationPreflightBackendRowForBackend", source)
        self.assertIn("asyncSchedulerActivationAllowedForBackend", source)
        self.assertIn("asyncSchedulerCoreBackendRowForBackend", source)
        self.assertIn("asyncSchedulerCoreBlockedForAsyncActivation", source)
        self.assertIn("BackendHandle::Count, true, true, true, true", source)
        self.assertIn("BackendHandle::Webgpu", source)
        self.assertIn("FrameGraphPassHandle::SceneColorDepth", source)
        self.assertIn("PipelineVariantHandle::SceneInspectionColorDepth", source)
        self.assertIn("renderGraphPassIdForFrameGraphPass", source)

    def test_runtime_uses_generated_frame_graph_pass_identity(self) -> None:
        renderer_source = (ROOT / "src" / "VulkanRendererUtils.cpp").read_text(encoding="utf-8")
        gpu_source = (ROOT / "src" / "GpuTriangle.cpp").read_text(encoding="utf-8")

        self.assertIn("frameGraphPassHandle(FrameGraphPassKind kind)", renderer_source)
        self.assertIn("contract::FrameGraphPassHandle::SceneColorDepth", renderer_source)
        self.assertIn("contract::frameGraphPassId(frameGraphPassHandle(kind))", renderer_source)
        self.assertIn("contract::renderGraphPassIdForFrameGraphPass(frameGraphPassHandle(kind))", renderer_source)
        self.assertNotIn('return "scene-color-depth";\n}\n\nStringView frameGraphRenderGraphPassName', renderer_source)
        self.assertIn("frameGraphPassForFrameGraphMetadata()", gpu_source)
        self.assertIn("contract::frameGraphPassId(contract::FrameGraphPassHandle::SceneColorDepth)", gpu_source)
        self.assertIn("contract::renderGraphPassIdForFrameGraphPass(contract::FrameGraphPassHandle::SceneColorDepth)", gpu_source)
        self.assertIn("asyncSchedulerDefaultPassForMetadata()", gpu_source)
        self.assertIn("contract::asyncSchedulerDefaultEntryForPass(contract::PassHandle::StatsPrepare)", gpu_source)
        self.assertIn("contract::asyncDefaultFallbackQueueIdForPass(contract::PassHandle::StatsPrepare)", gpu_source)
        self.assertIn("contract::asyncEnabledByDefault(contract::PassHandle::StatsPrepare)", gpu_source)
        self.assertIn("contract::asyncDefaultModeForPass(contract::PassHandle::StatsPrepare)", gpu_source)
        self.assertIn("contract::asyncDefaultReasonForPass(contract::PassHandle::StatsPrepare)", gpu_source)
        self.assertIn("contract::kBootstrapAsyncSchedulerRequiresDeviceTruthTable", gpu_source)
        self.assertNotIn('const StringView frameGraphPass = "scene-color-depth";', gpu_source)

    def test_runtime_async_scheduler_plan_consumes_generated_defaults(self) -> None:
        header = (ROOT / "include" / "vksample" / "VulkanRendererUtils.hpp").read_text(encoding="utf-8")
        app_source = (ROOT / "src" / "App.cpp").read_text(encoding="utf-8")
        log_header = (ROOT / "include" / "vksample" / "Log.hpp").read_text(encoding="utf-8")
        log_source = (ROOT / "src" / "Log.cpp").read_text(encoding="utf-8")

        self.assertIn("struct AsyncSchedulerPlanEntry", header)
        self.assertIn("struct AsyncSchedulerPlan", header)
        self.assertIn("makeAsyncSchedulerPlanEntry", header)
        self.assertIn("contract::asyncSchedulerDefaultEntryForPass(pass)", header)
        self.assertIn("entry.activationPreflightAllowed = contract::kBootstrapAsyncSchedulerActivationAllowed", header)
        self.assertIn("entry.asyncEnabled = defaultEntry.asyncEnabledByDefault && entry.activationPreflightAllowed", header)
        self.assertIn("entry.executionQueue = entry.asyncEnabled ? defaultEntry.queue : defaultEntry.fallbackQueue", header)
        self.assertIn("makeBootstrapAsyncSchedulerPlan", header)
        self.assertIn("contract::kBootstrapAsyncSchedulerDefaultEntryCount", header)
        self.assertIn("const AsyncSchedulerPlan asyncSchedulerPlan = makeBootstrapAsyncSchedulerPlan()", app_source)
        self.assertIn("asyncSchedulerPlanExecutionQueueIds", app_source)
        self.assertIn("asyncSchedulerPlanActivationAllowed.push_back", app_source)
        self.assertIn("asyncSchedulerPlanActivationDecisions.push_back", app_source)
        self.assertIn("asyncSchedulerPlanSingleQueueFallback", app_source)
        self.assertIn("asyncSchedulerPlanAnyAsyncEnabled == false", app_source)
        self.assertIn("contract::asyncBackendAdapterPlanEntryForBackendAndPass", app_source)
        self.assertIn("contract::asyncDeviceTruthTableBackendRowForBackend", app_source)
        self.assertIn("contract::asyncDeviceIdentityCaptureBackendRowForBackend", app_source)
        self.assertIn("contract::BackendHandle::Vulkan", app_source)
        self.assertIn("contract::BackendHandle::Dx12", app_source)
        self.assertIn("contract::BackendHandle::Webgpu", app_source)
        self.assertIn("contract::kBootstrapAsyncBackendAdapterPlanEntryCount == 3", app_source)
        self.assertIn("contract::asyncBackendAdapterExecutionQueueIdForBackendAndPass", app_source)
        self.assertIn("contract::asyncBackendAdapterEnabledForBackendAndPass", app_source)
        self.assertIn("contract::asyncDeviceTruthTableUnknownDeviceModeForBackend", app_source)
        self.assertIn("contract::asyncDeviceTruthTableAsyncDefaultAllowedForBackend", app_source)
        self.assertIn("contract::asyncDeviceIdentityCaptureModeForBackend", app_source)
        self.assertIn("contract::asyncDeviceIdentityCaptureOutputRowReadyForBackend", app_source)
        self.assertIn("contract::asyncTimingEvidenceCaptureModeForBackend", app_source)
        self.assertIn("contract::asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend", app_source)
        self.assertIn("contract::asyncTimingSampleExportBackendRowForBackend", app_source)
        self.assertIn("contract::asyncTimingSampleExportRuntimeReadyForBackend", app_source)
        self.assertIn("contract::asyncTimingSampleExportWriteAllowed", app_source)
        self.assertIn("contract::asyncReadinessSummaryBackendRowForBackend", app_source)
        self.assertIn("contract::asyncReadinessSummaryBlockedForAsyncEnablement", app_source)
        self.assertIn("contract::asyncActivationTransitionChecklistBlockedUntilMeasuredOptIn", app_source)
        self.assertIn("Vector<String> asyncSchedulerPlanExecutionQueueIds", log_header)
        self.assertIn("Vector<bool> asyncSchedulerPlanActivationAllowed", log_header)
        self.assertIn("Vector<String> asyncSchedulerPlanActivationDecisions", log_header)
        self.assertIn('"asyncSchedulerPlanExecutionQueueIds"', log_source)
        self.assertIn('"asyncSchedulerPlanActivationAllowed"', log_source)
        self.assertIn('"asyncSchedulerPlanActivationDecisions"', log_source)
        self.assertIn("Vector<String> asyncBackendAdapterBackendIds", log_header)
        self.assertIn("Vector<bool> asyncBackendAdapterAsyncEnabled", log_header)
        self.assertIn("String asyncBackendActivationMatrixPath", log_header)
        self.assertIn("Vector<bool> asyncBackendActivationMatrixEffectiveAsyncEnabled", log_header)
        self.assertIn("Vector<String> asyncDeviceTruthTableRequiredEvidence", log_header)
        self.assertIn("Vector<uint32> asyncDeviceTruthTableMeasuredDeviceCounts", log_header)
        self.assertIn("Vector<bool> asyncDeviceTruthTableAsyncDefaultAllowedByBackend", log_header)
        self.assertIn("Vector<String> asyncDeviceIdentityCaptureCapturedEvidence", log_header)
        self.assertIn("Vector<String> asyncDeviceIdentityCaptureDeviceIdentitySources", log_header)
        self.assertIn("Vector<bool> asyncDeviceIdentityCaptureOutputRowReady", log_header)
        self.assertIn("Vector<String> asyncTimingEvidenceCaptureCapturedEvidence", log_header)
        self.assertIn("Vector<String> asyncTimingEvidenceCaptureGpuTimingSources", log_header)
        self.assertIn("Vector<bool> asyncTimingEvidenceCaptureMeasurementOutputReady", log_header)
        self.assertIn("Vector<String> asyncTimingSampleExportManifestRequiredFields", log_header)
        self.assertIn("Vector<bool> asyncTimingSampleExportRuntimeReady", log_header)
        self.assertIn("Vector<String> asyncTimingSampleExportWriteGuardBackendIds", log_header)
        self.assertIn("Vector<bool> asyncTimingSampleExportWriteGuardAllowed", log_header)
        self.assertIn("String asyncMeasurementIngestionArtifactManifestPath", log_header)
        self.assertIn("Vector<String> asyncMeasurementIngestionArtifactManifestKinds", log_header)
        self.assertIn("Vector<String> asyncMeasurementIngestionArtifactManifestWriteDecisions", log_header)
        self.assertIn("String asyncReadinessSummaryPath", log_header)
        self.assertIn("Vector<String> asyncReadinessSummaryBackendIds", log_header)
        self.assertIn("Vector<uint32> asyncReadinessSummaryTruthTableMeasuredDeviceCounts", log_header)
        self.assertIn("Vector<bool> asyncReadinessSummaryIngestionArtifactManifestPresent", log_header)
        self.assertIn("Vector<uint32> asyncReadinessSummaryIngestionArtifactManifestArtifactCounts", log_header)
        self.assertIn("Vector<String> asyncReadinessSummaryIngestionArtifactManifestWriteDecisions", log_header)
        self.assertIn("Vector<bool> asyncReadinessSummaryWriteGuardAllowed", log_header)
        self.assertIn("String asyncSchedulerActivationPreflightPath", log_header)
        self.assertIn("Vector<bool> asyncSchedulerActivationAllowedByBackend", log_header)
        self.assertIn("Vector<uint32> asyncSchedulerActivationDenialReasonCounts", log_header)
        self.assertIn("String asyncSchedulerCoreContractPath", log_header)
        self.assertIn("Vector<String> asyncSchedulerCoreBackendIds", log_header)
        self.assertIn("Vector<bool> asyncSchedulerCoreBackendRuntimeActivationAllowed", log_header)
        self.assertIn("Vector<String> asyncSchedulerCoreCandidatePassIds", log_header)
        self.assertIn("String asyncActivationTransitionChecklistPath", log_header)
        self.assertIn("Vector<String> asyncActivationTransitionChecklistItemIds", log_header)
        self.assertIn("Vector<String> asyncActivationTransitionChecklistCurrentStates", log_header)
        self.assertIn("Vector<String> asyncActivationTransitionChecklistVerifications", log_header)
        self.assertIn("String asyncActivationDependencyGraphPath", log_header)
        self.assertIn("Vector<String> asyncActivationDependencyGraphNodeIds", log_header)
        self.assertIn("Vector<String> asyncActivationDependencyGraphEdgeToIds", log_header)
        self.assertIn("Vector<bool> asyncActivationDependencyGraphEdgeRequiredForOptIn", log_header)
        self.assertIn("writeBoolArray", log_source)
        self.assertIn("writeUnsignedArray", log_source)
        self.assertIn('"asyncBackendAdapterBackendIds"', log_source)
        self.assertIn('"asyncBackendAdapterExecutionQueueIds"', log_source)
        self.assertIn('"asyncBackendAdapterAsyncEnabled"', log_source)
        self.assertIn("asyncBackendActivationMatrixPath", log_source)
        self.assertIn('"asyncBackendActivationMatrixEffectiveAsyncEnabled"', log_source)
        self.assertIn('"asyncDeviceTruthTableRequiredEvidence"', log_source)
        self.assertIn('"asyncDeviceTruthTableMeasuredDeviceCounts"', log_source)
        self.assertIn('"asyncDeviceTruthTableAsyncDefaultAllowedByBackend"', log_source)
        self.assertIn('"asyncDeviceIdentityCaptureCapturedEvidence"', log_source)
        self.assertIn('"asyncDeviceIdentityCaptureDeviceIdentitySources"', log_source)
        self.assertIn('"asyncDeviceIdentityCaptureOutputRowReady"', log_source)
        self.assertIn('"asyncTimingEvidenceCaptureCapturedEvidence"', log_source)
        self.assertIn('"asyncTimingEvidenceCaptureGpuTimingSources"', log_source)
        self.assertIn('"asyncTimingEvidenceCaptureMeasurementOutputReady"', log_source)
        self.assertIn("asyncTimingSampleExportManifestFile", log_source)
        self.assertIn('"asyncTimingSampleExportRuntimeReady"', log_source)
        self.assertIn('"asyncTimingSampleExportWriteGuardAllowed"', log_source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestPath", log_source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestKinds", log_source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestWriteDecisions", log_source)
        self.assertIn("asyncReadinessSummaryPath", log_source)
        self.assertIn('"asyncReadinessSummaryBackendIds"', log_source)
        self.assertIn('"asyncReadinessSummaryTruthTableMeasuredDeviceCounts"', log_source)
        self.assertIn('"asyncReadinessSummaryIngestionArtifactManifestPresent"', log_source)
        self.assertIn('"asyncReadinessSummaryIngestionArtifactManifestArtifactCounts"', log_source)
        self.assertIn('"asyncReadinessSummaryIngestionArtifactManifestWriteDecisions"', log_source)
        self.assertIn('"asyncReadinessSummaryWriteGuardAllowed"', log_source)
        self.assertIn("asyncSchedulerActivationPreflightPath", log_source)
        self.assertIn('"asyncSchedulerActivationAllowedByBackend"', log_source)
        self.assertIn('"asyncSchedulerActivationDenialReasonCounts"', log_source)
        self.assertIn("asyncSchedulerCoreContractPath", log_source)
        self.assertIn('"asyncSchedulerCoreBackendRuntimeActivationAllowed"', log_source)
        self.assertIn('"asyncSchedulerCoreCandidatePassIds"', log_source)
        self.assertIn("asyncActivationTransitionChecklistPath", log_source)
        self.assertIn('"asyncActivationTransitionChecklistItemIds"', log_source)
        self.assertIn('"asyncActivationTransitionChecklistCurrentStates"', log_source)
        self.assertIn('"asyncActivationTransitionChecklistVerifications"', log_source)
        self.assertIn("asyncActivationDependencyGraphPath", log_source)
        self.assertIn('"asyncActivationDependencyGraphNodeIds"', log_source)
        self.assertIn('"asyncActivationDependencyGraphEdgeToIds"', log_source)
        self.assertIn('"asyncActivationDependencyGraphEdgeRequiredForOptIn"', log_source)
        self.assertIn("asyncBackendAdapterBackendIds.push_back", app_source)
        self.assertIn("asyncBackendAdapterExecutionQueueIds.size()", app_source)
        self.assertIn("boolVectorHasOnly(context.renderGraphContract.asyncBackendAdapterAsyncEnabled, false)", app_source)
        self.assertIn("contract::asyncBackendActivationMatrixRowAt", app_source)
        self.assertIn("asyncBackendActivationMatrixEffectiveAsyncEnabled.push_back", app_source)
        self.assertIn("contract::kBootstrapAsyncBackendActivationMatrixGlobalActivationAllowed", app_source)
        self.assertIn("asyncDeviceTruthTableRequiredEvidence.push_back", app_source)
        self.assertIn("asyncDeviceTruthTableMeasuredDeviceCounts.push_back", app_source)
        self.assertIn("asyncDeviceIdentityCaptureCapturedEvidence.push_back", app_source)
        self.assertIn("asyncDeviceIdentityCaptureDeviceIdentitySources.push_back", app_source)
        self.assertIn("asyncDeviceIdentityCaptureOutputRowReady.push_back", app_source)
        self.assertIn("asyncTimingEvidenceCaptureCapturedEvidence.push_back", app_source)
        self.assertIn("asyncTimingEvidenceCaptureGpuTimingSources.push_back", app_source)
        self.assertIn("asyncTimingEvidenceCaptureMeasurementOutputReady.push_back", app_source)
        self.assertIn("asyncTimingSampleExportManifestRequiredFields.push_back", app_source)
        self.assertIn("asyncTimingSampleExportRuntimeReady.push_back", app_source)
        self.assertIn("asyncTimingSampleExportWriteGuardAllowed.push_back", app_source)
        self.assertIn("contract::asyncMeasurementIngestionArtifactManifestRowAt", app_source)
        self.assertIn("asyncMeasurementIngestionArtifactManifestKinds.push_back", app_source)
        self.assertIn("contract::asyncMeasurementIngestionArtifactManifestWriteAllowed", app_source)
        self.assertIn("asyncReadinessSummaryBackendIds.push_back", app_source)
        self.assertIn("asyncReadinessSummaryIngestionArtifactManifestPresent.push_back", app_source)
        self.assertIn("asyncReadinessSummaryIngestionArtifactManifestWriteDecisions.push_back", app_source)
        self.assertIn("asyncReadinessSummaryWriteGuardAllowed.push_back", app_source)
        self.assertIn("contract::asyncSchedulerActivationPreflightBackendRowAt", app_source)
        self.assertIn("asyncSchedulerActivationAllowedByBackend.push_back", app_source)
        self.assertIn("contract::kBootstrapAsyncSchedulerActivationDecision", app_source)
        self.assertIn("contract::asyncSchedulerCoreBackendRowAt", app_source)
        self.assertIn("asyncSchedulerCoreBackendRuntimeActivationAllowed.push_back", app_source)
        self.assertIn("contract::asyncSchedulerCoreBlockedForAsyncActivation", app_source)
        self.assertIn("contract::kBootstrapAsyncActivationTransitionChecklistPath", app_source)
        self.assertIn("asyncActivationTransitionChecklistItemIds.push_back", app_source)
        self.assertIn("contract::kBootstrapAsyncActivationTransitionChecklistItemCount", app_source)
        self.assertIn("contract::kBootstrapAsyncActivationDependencyGraphPath", app_source)
        self.assertIn("asyncActivationDependencyGraphNodeIds.push_back", app_source)
        self.assertIn("contract::kBootstrapAsyncActivationDependencyGraphNodeCount", app_source)
        self.assertIn("contract::asyncActivationDependencyGraphBlockedUntilMeasuredOptIn", app_source)

    def test_runtime_uses_generated_pipeline_variant_identity(self) -> None:
        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schemas" / "render-graph" / "render-graph.schema.json").read_text(encoding="utf-8"))
        renderer_source = (ROOT / "src" / "VulkanRendererUtils.cpp").read_text(encoding="utf-8")
        gpu_source = (ROOT / "src" / "GpuTriangle.cpp").read_text(encoding="utf-8")

        self.assertEqual(
            graph["runtimeMappings"]["pipelineVariants"],
            [
                {"pipelineVariant": "scene-color-depth"},
                {"pipelineVariant": "scene-inspection-color-depth"},
            ],
        )
        self.assertIn("pipelineVariants", schema["properties"]["runtimeMappings"]["required"])
        self.assertIn("pipelineVariantHandle(PipelineVariantKind kind)", renderer_source)
        self.assertIn("contract::PipelineVariantHandle::SceneColorDepth", renderer_source)
        self.assertIn("contract::PipelineVariantHandle::SceneInspectionColorDepth", renderer_source)
        self.assertIn("contract::pipelineVariantId(pipelineVariantHandle(kind))", renderer_source)
        self.assertNotIn('return "scene-inspection-color-depth";', renderer_source)
        self.assertIn("pipelineVariantHandle(PipelineVariantKind kind)", gpu_source)
        self.assertIn("contract::PipelineVariantHandle::SceneInspectionColorDepth", gpu_source)
        self.assertIn("contract::pipelineVariantId(pipelineVariantHandle(kind))", gpu_source)
        self.assertNotIn('return "scene-inspection-color-depth";', gpu_source)

    def test_runtime_uses_generated_shader_interface_contract(self) -> None:
        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schemas" / "render-graph" / "render-graph.schema.json").read_text(encoding="utf-8"))
        header = (ROOT / "include" / "vksample" / "VulkanRendererUtils.hpp").read_text(encoding="utf-8")
        generated_header = (ROOT / "include" / "vksample" / "generated" / "RenderGraphContract.hpp").read_text(encoding="utf-8")

        shader_interface = graph["runtimeMappings"]["sceneShaderInterface"]
        self.assertEqual(shader_interface["version"], 2)
        self.assertEqual(shader_interface["descriptorSet"], 0)
        self.assertEqual(shader_interface["descriptorBindingCount"], 4)
        self.assertEqual(shader_interface["vertexBindingCount"], 2)
        self.assertEqual(shader_interface["vertexAttributeCount"], 9)
        self.assertEqual(shader_interface["locations"]["instanceMaterial"], 8)
        self.assertEqual(graph["runtimeMappings"]["scenePipeline"], {"depthTest": True, "depthWrite": True})
        self.assertIn("sceneShaderInterface", schema["properties"]["runtimeMappings"]["required"])
        self.assertIn("scenePipeline", schema["properties"]["runtimeMappings"]["required"])
        self.assertIn('#include "vksample/generated/RenderGraphContract.hpp"', header)
        self.assertIn("generated::render_graph::kSceneShaderInterfaceVersion", header)
        self.assertIn("generated::render_graph::kSceneShaderDescriptorBindingCount", header)
        self.assertIn("generated::render_graph::kSceneShaderVertexAttributeCount", header)
        self.assertIn("generated::render_graph::kScenePipelineDepthTestEnabled", header)
        self.assertNotIn("inline constexpr uint32 SceneShaderInterfaceVersion = 2;", header)
        self.assertNotIn("inline constexpr uint32 ScenePipelineVertexAttributeCount = 9;", header)
        self.assertIn("inline constexpr int kSceneShaderInterfaceVersion = 2;", generated_header)

    def test_runtime_uses_generated_descriptor_binding_contract(self) -> None:
        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schemas" / "render-graph" / "render-graph.schema.json").read_text(encoding="utf-8"))
        header = (ROOT / "include" / "vksample" / "VulkanRendererUtils.hpp").read_text(encoding="utf-8")
        generated_header = (ROOT / "include" / "vksample" / "generated" / "RenderGraphContract.hpp").read_text(encoding="utf-8")

        texture_descriptors = graph["runtimeMappings"]["textureDescriptors"]
        self.assertEqual(texture_descriptors["set"], 0)
        self.assertEqual(
            texture_descriptors["bindings"],
            [
                {"name": "sceneTexture", "binding": 0, "descriptorType": "sampled-image", "descriptorCount": 1, "stages": ["fragment"]},
                {"name": "sceneSampler", "binding": 1, "descriptorType": "sampler", "descriptorCount": 1, "stages": ["fragment"]},
                {"name": "cameraUniform", "binding": 2, "descriptorType": "uniform-buffer", "descriptorCount": 1, "stages": ["vertex"]},
                {"name": "lightingUniform", "binding": 3, "descriptorType": "uniform-buffer", "descriptorCount": 1, "stages": ["fragment"]},
            ],
        )
        self.assertIn("textureDescriptors", schema["properties"]["runtimeMappings"]["required"])
        self.assertIn("generated::render_graph::kTextureDescriptorSetIndex", header)
        self.assertIn("generated::render_graph::kTextureDescriptorBindingCount", header)
        self.assertIn("generated::render_graph::kTextureDescriptorSceneTextureBinding", header)
        self.assertIn("generated::render_graph::kTextureDescriptorLightingUniformBinding", header)
        self.assertIn("textureDescriptorType(generated::render_graph::kTextureDescriptorSceneTextureType)", header)
        self.assertIn("generated::render_graph::kTextureDescriptorCameraUniformDescriptorCount", header)
        self.assertIn("textureDescriptorStageFlags(generated::render_graph::kTextureDescriptorLightingUniformStages)", header)
        self.assertNotIn("inline constexpr uint32 TextureDescriptorSetIndex = 0;", header)
        self.assertNotIn("inline constexpr uint32 TextureDescriptorBindingCount = 4;", header)
        self.assertNotIn("TextureDescriptorBindingDesc{TextureDescriptorBinding::SceneTexture, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 1", header)
        self.assertIn("inline constexpr int kTextureDescriptorBindingCount = 4;", generated_header)

        renderer_source = (ROOT / "src" / "VulkanRendererUtils.cpp").read_text(encoding="utf-8")
        self.assertIn("write.descriptorCount = desc.descriptorCount;", renderer_source)
        self.assertIn("write.descriptorType = desc.descriptorType;", renderer_source)
        self.assertNotIn("descriptorType = VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE", renderer_source)
        self.assertNotIn("descriptorType = VK_DESCRIPTOR_TYPE_SAMPLER", renderer_source)
        self.assertNotIn("descriptorType = VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER", renderer_source)

    def test_state_trace_validation_rejects_non_contiguous_sequence(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_state_trace import build_trace, validate_trace

        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        graph["_sourcePath"] = "data/render-graph/bootstrap-graph.json"
        trace = build_trace(graph)
        trace["events"][1]["sequence"] = 99

        errors = validate_trace(trace, graph)

        self.assertTrue(any("sequence is not contiguous" in error for error in errors))

    def test_backend_barrier_validation_rejects_barrier_count_mismatch(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_backend_barriers import build_backend_plan, validate_backend_plan
        from tools.render_graph.generate_state_trace import build_trace

        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        graph["_sourcePath"] = "data/render-graph/bootstrap-graph.json"
        trace = build_trace(graph)
        plan = build_backend_plan(trace)
        plan["backends"]["vulkan"]["barriers"].pop()

        errors = validate_backend_plan(plan, trace)

        self.assertTrue(any("does not match transition count" in error for error in errors))

    def test_queue_schedule_validation_rejects_async_candidate_without_gate(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_queue_schedule import build_schedule, validate_schedule

        graph = json.loads((ROOT / "data" / "render-graph" / "bootstrap-graph.json").read_text(encoding="utf-8"))
        graph["_sourcePath"] = "data/render-graph/bootstrap-graph.json"
        for render_pass in graph["passes"]:
            if render_pass["id"] == "stats-prepare":
                render_pass["acceptanceGates"] = ["single-queue-fallback"]
        schedule = build_schedule(graph)
        errors = validate_schedule(schedule, graph)

        self.assertTrue(any("missing async-eligibility-declared gate" in error for error in errors))

    def test_contract_package_validation_rejects_hash_mismatch(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.render_graph.generate_contract_package import build_package, validate_package
        from tools.render_graph.render_graph_common import load_render_graphs

        data, errors = load_render_graphs()
        self.assertEqual(errors, [])
        package = build_package(data)
        package["graphs"][0]["hashes"]["graph"] = "bad-hash"

        validation_errors = validate_package(package)

        self.assertTrue(any("hash mismatch" in error for error in validation_errors))


if __name__ == "__main__":
    unittest.main()
