from __future__ import annotations

import ast
import json
import re
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_report_contract
import generate_quality_gate_inventory_audit
import quality_gate
import quality_gate_contract_fixtures as contract_fixtures
import quality_gate_contract_steps


class QualityGateTests(unittest.TestCase):
    def phase9_policy_digest_command(self) -> dict[str, object]:
        return contract_fixtures.phase9_policy_digest_command()

    def phase9_policy_digest_contract_evidence(self) -> dict[str, object]:
        return contract_fixtures.phase9_policy_digest_contract_evidence()

    def schema_ref_inventory_command(self) -> dict[str, object]:
        return contract_fixtures.schema_ref_inventory_command()

    def schema_ref_inventory_contract_evidence(self) -> dict[str, object]:
        return contract_fixtures.schema_ref_inventory_contract_evidence()

    def contract_fixture_schema_command(self) -> dict[str, object]:
        return contract_fixtures.contract_fixture_schema_command()

    def contract_fixture_schema_contract_evidence(self) -> dict[str, object]:
        return contract_fixtures.contract_fixture_schema_contract_evidence()

    def contract_gate_step_commands(self) -> list[str]:
        return [
            " ".join(requirement["command"])
            for requirement in quality_gate.load_contract_gate_step_requirements()
            if requirement["requiredInQualityGate"]
        ]

    def test_contract_gate_quality_steps_are_driven_by_required_rows(self) -> None:
        root = quality_gate.repo_root()
        expected_commands = [
            [sys.executable, *requirement["command"]]
            for requirement in quality_gate.load_contract_gate_step_requirements(root)
            if requirement["requiredInQualityGate"]
        ]

        actual_commands = [
            step["command"]
            for step in quality_gate.contract_gate_quality_steps(root, sys.executable)
        ]

        self.assertEqual(actual_commands, expected_commands)

    def test_stale_generated_artifact_refresh_is_narrow(self) -> None:
        stale_result = {
            "stdoutJson": {
                "errors": [
                    "stale generated acceptance artifact: build/qa/example.json",
                    "stale generated screenshot smoke preflight diff semantic policy index: docs/render-graph/example.md",
                ]
            }
        }
        mixed_result = {
            "stdoutJson": {
                "errors": [
                    "stale generated acceptance artifact: build/qa/example.json",
                    "compile failed",
                ]
            }
        }

        self.assertTrue(quality_gate.stale_generated_artifact_failure(stale_result))
        self.assertFalse(quality_gate.stale_generated_artifact_failure(mixed_result))
        self.assertEqual(
            quality_gate.refresh_command_for_check(["python", "tools/render_graph/example.py", "--check"]),
            ["python", "tools/render_graph/example.py"],
        )
        self.assertIsNone(quality_gate.refresh_command_for_check(["python", "tools/render_graph/example.py"]))

    def test_render_graph_command_inventory_is_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        data = json.loads((root / quality_gate.RENDER_GRAPH_COMMAND_INVENTORY_PATH).read_text(encoding="utf-8"))

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                data,
                Path("schemas") / "qa" / "quality-gate-render-graph-command-inventory.schema.json",
                "qualityGateRenderGraphCommandInventory",
            ),
            [],
        )
        self.assertEqual(quality_gate.validate_render_graph_command_inventory(data["commands"]), [])

    def test_core_command_inventory_is_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        data = json.loads((root / quality_gate.CORE_COMMAND_INVENTORY_PATH).read_text(encoding="utf-8"))

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                data,
                Path("schemas") / "qa" / "quality-gate-core-command-inventory.schema.json",
                "qualityGateCoreCommandInventory",
            ),
            [],
        )
        self.assertEqual(quality_gate.validate_core_command_inventory(data["commands"]), [])

    def test_quality_gate_report_policy_is_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        data = json.loads((root / quality_gate.REPORT_POLICY_PATH).read_text(encoding="utf-8"))

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                data,
                Path("schemas") / "qa" / "quality-gate-report-policy.schema.json",
                "qualityGateReportPolicy",
            ),
            [],
        )
        self.assertEqual(quality_gate.validate_report_policy(data), [])

    def test_quality_gate_report_artifact_paths_are_policy_driven(self) -> None:
        root = Path("G:/repo")
        out_dir = root / "build" / "quality-gate"
        policy = quality_gate.load_report_policy()

        artifacts = quality_gate.report_artifact_paths(root, out_dir, policy)

        self.assertEqual(artifacts["jsonReport"], "G:\\repo\\build\\quality-gate\\quality-gate-report.json")
        self.assertEqual(artifacts["markdownReport"], "G:\\repo\\build\\quality-gate\\quality-gate-report.md")
        self.assertEqual(artifacts["runManifest"], "G:\\repo\\build\\qa\\quality-gate-run-manifest.json")
        self.assertEqual(artifacts["inventoryAudit"], "G:\\repo\\build\\qa\\quality-gate-inventory-family-audit.json")

    def test_quality_gate_cli_summary_payload_is_policy_driven(self) -> None:
        report = {
            "status": "planned",
            "steps": [{"status": "planned"}, {"status": "planned"}],
            "artifacts": {
                "markdownReport": "G:/repo/build/quality-gate/quality-gate-report.md",
                "jsonReport": "G:/repo/build/quality-gate/quality-gate-report.json",
                "runManifest": "G:/repo/build/qa/quality-gate-run-manifest.json",
            },
        }
        policy = {
            "cliSummary": {
                "fields": [
                    {"key": "state", "source": "status"},
                    {"key": "manifest", "source": "artifacts.runManifest"},
                    {"key": "stepCount", "source": "steps.count"},
                ]
            }
        }

        self.assertEqual(
            quality_gate.quality_gate_summary_payload(report, policy),
            {
                "state": "planned",
                "manifest": "G:/repo/build/qa/quality-gate-run-manifest.json",
                "stepCount": 2,
            },
        )

    def test_quality_gate_inventory_family_audit_is_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        audit = generate_quality_gate_inventory_audit.build_audit(root, "vs2022-debug")

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                audit,
                generate_quality_gate_inventory_audit.AUDIT_SCHEMA_PATH,
                "qualityGateInventoryFamilyAudit",
            ),
            [],
        )
        self.assertEqual(generate_quality_gate_inventory_audit.validate_audit(audit), [])

    def test_quality_gate_inventory_family_audit_matches_live_projection(self) -> None:
        root = quality_gate.repo_root()
        audit = generate_quality_gate_inventory_audit.build_audit(root, "vs2022-debug")

        self.assertEqual(audit["totals"]["inventoryCount"], 4)
        self.assertEqual(audit["totals"]["policySourceCount"], 1)
        self.assertEqual(audit["totals"]["projectedStepCount"], 130)
        self.assertEqual(audit["qualityGateProjection"]["totalSteps"], 131)
        self.assertEqual(audit["qualityGateProjection"]["commandSteps"], 130)
        self.assertEqual(audit["qualityGateProjection"]["checkSteps"], 1)
        self.assertEqual(audit["qualityGateProjection"]["nonInventoryCheckSteps"], ["batch-locks"])
        self.assertEqual([source["id"] for source in audit["policySources"]], ["qualityGateReportPolicy"])
        report_policy = audit["policySources"][0]
        self.assertEqual(report_policy["dataPath"], "data/qa/quality-gate-report-policy.json")
        self.assertEqual(report_policy["schemaPath"], "schemas/qa/quality-gate-report-policy.schema.json")
        self.assertEqual(report_policy["policyKeys"], ["artifactPaths", "cliSummary", "markdown"])
        self.assertEqual(report_policy["artifactPathCount"], 4)
        self.assertEqual(report_policy["cliSummaryFieldCount"], 5)
        self.assertEqual(report_policy["markdownLabelCount"], 41)
        self.assertGreaterEqual(report_policy["markdownSectionCount"], 1)
        self.assertGreaterEqual(report_policy["contractEvidenceSectionCount"], 1)

    def test_quality_gate_command_architecture_doc_names_inventory_contract(self) -> None:
        root = quality_gate.repo_root()
        text = (root / "docs" / "qa" / "quality-gate-command-architecture.md").read_text(encoding="utf-8")

        self.assertIn("Human-tweakable command policy belongs in schema-backed data files, not in Python literals.", text)
        self.assertIn("data/qa/quality-gate-core-command-inventory.json", text)
        self.assertIn("data/qa/quality-gate-render-graph-command-inventory.json", text)
        self.assertIn("data/qa/quality-gate-screenshot-smoke-command-inventory.json", text)
        self.assertIn("data/qa/quality-gate-contract-step-requirements.json", text)
        self.assertIn("data/qa/quality-gate-report-policy.json", text)
        self.assertIn("build/qa/quality-gate-inventory-family-audit.json", text)

    def test_quality_gate_command_architecture_doc_counts_match_audit(self) -> None:
        root = quality_gate.repo_root()
        text = (root / "docs" / "qa" / "quality-gate-command-architecture.md").read_text(encoding="utf-8")
        audit = generate_quality_gate_inventory_audit.build_audit(root, "vs2022-debug")

        expected_counts = {
            "inventory sources": audit["totals"]["inventoryCount"],
            "audited policy sources": audit["totals"]["policySourceCount"],
            "inventory-projected command steps": audit["totals"]["projectedStepCount"],
            "live quality-gate steps": audit["qualityGateProjection"]["totalSteps"],
            "non-inventory runtime checks": audit["qualityGateProjection"]["checkSteps"],
        }
        for label, expected in expected_counts.items():
            match = re.search(rf"- {re.escape(label)}: (\d+)", text)
            self.assertIsNotNone(match, label)
            self.assertEqual(int(match.group(1)), expected, label)
        self.assertIn("`batch-locks`", text)
        self.assertEqual(audit["qualityGateProjection"]["nonInventoryCheckSteps"], ["batch-locks"])

    def test_quality_steps_rejects_direct_command_policy_literals(self) -> None:
        root = quality_gate.repo_root()
        source = (root / "tools" / "quality_gate.py").read_text(encoding="utf-8")
        module = ast.parse(source)
        quality_steps_node = next(
            node for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == "quality_steps"
        )

        direct_command_literals: list[int] = []
        direct_check_literals: list[str] = []
        for node in ast.walk(quality_steps_node):
            if not isinstance(node, ast.Dict):
                continue
            keys = [
                key.value
                for key in node.keys
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            ]
            values = [
                value.value
                for value in node.values
                if isinstance(value, ast.Constant) and isinstance(value.value, str)
            ]
            if "command" in keys:
                direct_command_literals.append(node.lineno)
            if "kind" in keys and "check" in values:
                name = ""
                for key, value in zip(node.keys, node.values, strict=False):
                    if isinstance(key, ast.Constant) and key.value == "name" and isinstance(value, ast.Constant):
                        name = str(value.value)
                direct_check_literals.append(name)

        self.assertEqual(direct_command_literals, [])
        self.assertEqual(direct_check_literals, ["batch-locks"])

    def test_markdown_report_rejects_hardcoded_detail_labels(self) -> None:
        root = quality_gate.repo_root()
        source = (root / "tools" / "quality_gate.py").read_text(encoding="utf-8")
        module = ast.parse(source)
        writer_node = next(
            node for node in module.body
            if isinstance(node, ast.FunctionDef) and node.name == "write_markdown_report"
        )
        literal_strings = {
            node.value
            for node in ast.walk(writer_node)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        forbidden = {
            "- Status: `",
            "- Preset: `",
            "- Started UTC: `",
            "- Finished UTC: `",
            "- Duration seconds: `",
            "- Repro command: `",
            "- Run manifest contract: `",
            "- Contract error: `",
            "- Inventory family audit: `",
            "- Command: `",
            "- Command present: `",
            "- Checked: `",
            "- Rows: `",
            "- Rows digest: `",
            "- Digest provenance: `",
            "- Ref count: `",
            "- Documentation: `",
            "- Schemas: `",
            "- Errors: `",
            "- Fixture: `",
            "- Schema: `",
            "- Return code: `",
            "- Note: ",
            "- Locks: `",
            "Parsed tool report:",
            "Stdout tail:",
            "Stderr tail:",
        }

        self.assertEqual(sorted(forbidden & literal_strings), [])

    def test_core_inventory_rejects_projected_command_drift(self) -> None:
        commands = deepcopy(quality_gate.load_core_command_inventory())
        commands[0]["projectedCommand"] = "{python} tools/not_the_runtime_tuning.py --check"

        self.assertIn(
            "core command inventory runtimeTuningAssembly.projectedCommand must match command: "
            "{python} tools/not_the_runtime_tuning.py --check != "
            "{python} tools/assemble_runtime_tuning.py --check",
            quality_gate.validate_core_command_inventory(commands),
        )

    def test_core_inventory_rejects_expected_returncodes_without_note(self) -> None:
        commands = deepcopy(quality_gate.load_core_command_inventory())
        scan = next(row for row in commands if row["id"] == "negativeLogScan")
        del scan["note"]

        self.assertIn(
            "core command inventory negativeLogScan.note is required when expectedReturncodes is present",
            quality_gate.validate_core_command_inventory(commands),
        )

    def test_render_graph_inventory_rejects_projected_command_drift(self) -> None:
        commands = deepcopy(quality_gate.load_render_graph_command_inventory())
        commands[0]["projectedCommand"] = "tools/render_graph/not_the_command.py --check"

        self.assertIn(
            "render graph command inventory frameGraphParity.projectedCommand must match command: "
            "tools/render_graph/not_the_command.py --check != tools/render_graph/generate_frame_graph_parity.py --check",
            quality_gate.validate_render_graph_command_inventory(commands),
        )

    def test_screenshot_smoke_command_inventory_is_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        data = json.loads((root / quality_gate.SCREENSHOT_SMOKE_COMMAND_INVENTORY_PATH).read_text(encoding="utf-8"))

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                data,
                Path("schemas") / "qa" / "quality-gate-screenshot-smoke-command-inventory.schema.json",
                "qualityGateScreenshotSmokeCommandInventory",
            ),
            [],
        )
        self.assertEqual(quality_gate.validate_screenshot_smoke_command_inventory(data["commands"]), [])

    def test_screenshot_smoke_inventory_rejects_projected_command_drift(self) -> None:
        commands = deepcopy(quality_gate.load_screenshot_smoke_command_inventory())
        commands[0]["projectedCommand"] = "tools/screenshot_smoke.py --definitely-not-valid"

        self.assertIn(
            "screenshot smoke command inventory preflightValidFixture.projectedCommand must match command: "
            "tools/screenshot_smoke.py --definitely-not-valid != "
            "tools/screenshot_smoke.py --preflight-validate --fixture valid-vulkan-color-smoke",
            quality_gate.validate_screenshot_smoke_command_inventory(commands),
        )

    def test_render_graph_inventory_quality_steps_are_driven_by_required_rows(self) -> None:
        root = quality_gate.repo_root()
        expected_commands = [
            [sys.executable, *row["command"]]
            for row in quality_gate.load_render_graph_command_inventory(root)
            if row["requiredInQualityGate"]
        ]

        actual_commands = [
            step["command"]
            for step in quality_gate.render_graph_inventory_quality_steps(root, sys.executable)
        ]

        self.assertEqual(actual_commands, expected_commands)

    def test_screenshot_smoke_inventory_quality_steps_are_driven_by_required_rows(self) -> None:
        root = quality_gate.repo_root()
        expected_commands = [
            [sys.executable, *row["command"]]
            for row in quality_gate.load_screenshot_smoke_command_inventory(root)
            if row["requiredInQualityGate"]
        ]

        actual_commands = [
            step["command"]
            for step in quality_gate.screenshot_smoke_inventory_quality_steps(root, sys.executable)
        ]

        self.assertEqual(actual_commands, expected_commands)

    def test_core_inventory_quality_steps_are_driven_by_required_stage_rows(self) -> None:
        root = quality_gate.repo_root()
        rows = quality_gate.load_core_command_inventory(root)
        expected_commands = [
            quality_gate.resolve_quality_gate_command(row["command"], python=sys.executable, preset="vs2022-debug")
            for row in rows
            if row["requiredInQualityGate"] and row["stage"] == "preContract"
        ]

        actual_commands = [
            step["command"]
            for step in quality_gate.core_inventory_quality_steps(root, sys.executable, "vs2022-debug", "preContract")
        ]

        self.assertEqual(actual_commands, expected_commands)

    def test_core_inventory_projects_expected_returncodes(self) -> None:
        root = quality_gate.repo_root()
        steps = quality_gate.core_inventory_quality_steps(root, sys.executable, "vs2022-debug", "postContract")
        negative_log_step = next(step for step in steps if "build/scenario-runs" in step["command"])

        self.assertEqual(negative_log_step["expectedReturncodes"], {1})
        self.assertIn("ripgrep return code 1", negative_log_step["note"])

    def test_quality_steps_include_required_readiness_checks(self) -> None:
        commands = [
            " ".join(step.get("command", []))
            for step in quality_gate.quality_steps(Path("G:/repo"), "vs2022-debug")
            if step["kind"] == "command"
        ]
        self.assertTrue(any("unittest discover -s tools/tests" in command for command in commands))
        self.assertTrue(any("assemble_runtime_tuning.py --check" in command for command in commands))
        self.assertTrue(any(command.endswith("tools/generate_runtime_config.py") for command in commands))
        self.assertTrue(any("tools/render_graph/validate_render_graph.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_frame_graph_parity.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/validate_frame_graph_scenario_evidence.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_state_trace.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_backend_barriers.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_queue_schedule.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_capability_policy.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_measured_defaults.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_backend_plan_adapters.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_resource_binding_architecture_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_resource_binding_schema_foundation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_resource_binding_layout_budgets.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_resource_binding_contract_surface.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_pipeline_shader_architecture_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_shader_interface_schema_foundation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_pipeline_cache_hash_foundation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_pipeline_state_schema_foundation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_commercial_visual_baseline_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_visual_golden_scenario_manifest.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_visual_backend_parity_matrix.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_content_pipeline_foundation_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_reproducible_asset_build_manifest.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_asset_build_report_schema_foundation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_asset_build_report_instance_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_visibility_gpu_work_submission_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_visibility_correctness_fixtures.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_gpu_work_telemetry_manifest.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase6_visibility_gpu_work_submission_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_vrs_capability_fallback_policy.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_vrs_disabled_visual_correctness_fixtures.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_feature_vrs_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_image_quality_golden_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_image_quality_vrs_fallback_policy_matrix.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase7_image_quality_pipeline_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_vfx_sequencing_requirements.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_vfx_sequence_schema_validation.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase8_vfx_sequencing_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_developer_tools_platform_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_developer_tools_screenshot_smoke_artifact_manifest.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_developer_tools_screenshot_smoke_command_matrix.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_runner_capability_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_execution_preflight_request_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_request_fixture_matrix.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_validator_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_validator_cli_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_request_instance_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_request_batch_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_batch_result_artifact_manifest.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_index.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_summary.py --check" in command for command in commands))
        self.assertTrue(any("tools/screenshot_smoke.py --preflight-validate --fixture valid-vulkan-color-smoke" in command for command in commands))
        self.assertTrue(any("tools/screenshot_smoke.py --preflight-validate --fixture invalid-backend" in command for command in commands))
        self.assertTrue(
            any(
                "tools/screenshot_smoke.py --preflight-validate --request data/render-graph/screenshot-smoke-preflight-requests/valid-vulkan-color-smoke.json"
                in command
                for command in commands
            )
        )
        self.assertTrue(
            any(
                "tools/screenshot_smoke.py --preflight-validate --request data/render-graph/screenshot-smoke-preflight-requests/invalid-backend.json"
                in command
                for command in commands
            )
        )
        self.assertTrue(
            any(
                "tools/screenshot_smoke.py --preflight-validate --batch data/render-graph/screenshot-smoke-preflight-request-batches/default-smoke-batch.json"
                in command
                for command in commands
            )
        )
        self.assertTrue(any("tools/screenshot_smoke.py --dry-run --backend vulkan --mode color-screenshot" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_device_truth_table.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_device_identity_capture.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_timing_evidence_capture.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_measurement_ingestion_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_measurement_ingestion_report.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_measurement_truth_table_patch.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_measurement_ingestion_artifact_manifest.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_readiness_summary.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_scheduler_core_contract.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_scheduler_activation_preflight.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_activation_transition_checklist.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_activation_dependency_graph.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_backend_activation_matrix.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/check_async_activation_invariants.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_async_scheduler_core_readiness_report.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/validate_async_timing_samples.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/validate_async_timing_sample_export_contract.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/validate_async_timing_sample_manifest.py" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_contract_package.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_runtime_contract_header.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_render_graph_docs.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase1_frame_graph_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase1_async_compute_core_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase2_resource_binding_architecture_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase3_pipeline_shader_architecture_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase4_commercial_visual_baseline_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_phase5_content_pipeline_foundation_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_feature_bindless_bounded_fallback_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_feature_frame_graph_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_feature_async_compute_acceptance_report.py --check" in command for command in commands))
        self.assertTrue(any("tools/render_graph/generate_qa_report_presentation_policy_inventory.py --check" in command for command in commands))
        self.assertTrue(any("tools/roadmap/validate_roadmap.py" in command for command in commands))
        self.assertTrue(any("tools/roadmap/generate_roadmap_docs.py --check" in command for command in commands))
        self.assertTrue(any("tools/roadmap/check_roadmap_terminology.py" in command for command in commands))
        self.assertTrue(any("tools/roadmap/generate_roadmap_tasks.py --check" in command for command in commands))
        self.assertTrue(any("generate_qa_contract.py --check" in command for command in commands))
        self.assertTrue(any("validate_findings.py" in command for command in commands))
        self.assertTrue(any("check_magic_numbers.py" in command for command in commands))
        self.assertTrue(any("check_cli_options.py" in command for command in commands))
        self.assertTrue(any("check_format.py" in command for command in commands))
        self.assertTrue(any("configure_compile_database.py --preset ninja-debug-compile-db" in command for command in commands))
        self.assertTrue(any("check_static_analysis.py --preset ninja-debug-compile-db" in command for command in commands))
        self.assertTrue(any("check_lifetime_policy.py" in command for command in commands))
        self.assertTrue(any("cmake --build --preset vs2022-debug" in command for command in commands))
        self.assertTrue(any("ctest --preset vs2022-debug --output-on-failure" in command for command in commands))
        self.assertTrue(any("run_scenarios.py --validate-suites" in command for command in commands))
        self.assertTrue(any("run_scenarios.py --suite normal --validate-only" in command for command in commands))
        self.assertTrue(any("run_scenarios.py --suite normal --no-build" in command for command in commands))
        self.assertTrue(any("run_scenarios.py --suite expected_failures --no-build --expect-failures" in command for command in commands))
        self.assertTrue(any("run_scenarios.py --no-build" in command for command in commands))
        for required_command in self.contract_gate_step_commands():
            self.assertTrue(any(required_command in command for command in commands), required_command)
        self.assertTrue(any("write_scenario_schema.py --check" in command for command in commands))
        core_rows = {row["id"]: row for row in quality_gate.load_core_command_inventory()}
        self.assertTrue(any(core_rows["negativeLogScan"]["command"][2] in command for command in commands))
        self.assertTrue(any(core_rows["unknownCategoryScan"]["command"][2] in command for command in commands))

    def test_contract_gate_step_requirements_are_schema_backed(self) -> None:
        root = quality_gate.repo_root()
        data = json.loads((root / quality_gate.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).read_text(encoding="utf-8"))

        self.assertEqual(
            check_report_contract.validate_document_schema(
                root,
                data,
                Path("schemas") / "qa" / "quality-gate-contract-step-requirements.schema.json",
                "qualityGateContractStepRequirements",
            ),
            [],
        )
        self.assertEqual(quality_gate.validate_contract_gate_step_requirements(data["requirements"]), [])

    def test_contract_gate_step_requirements_schema_is_generated_from_data(self) -> None:
        schema = quality_gate_contract_steps.load_contract_gate_step_requirements_schema()

        self.assertEqual(schema, quality_gate_contract_steps.generate_contract_gate_step_requirements_schema())

        result = quality_gate_contract_steps.generate_contract_gate_step_requirements_schema_file(check=True)

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], True)
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-step-requirements.schema.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_contract_gate_step_requirements_schema_rejects_stale_generated_schema(self) -> None:
        schema = deepcopy(quality_gate_contract_steps.generate_contract_gate_step_requirements_schema())
        schema["properties"]["requirements"]["items"]["properties"]["id"]["enum"] = ["contractFixtureSchema"]

        self.assertEqual(
            quality_gate_contract_steps.validate_generated_contract_gate_step_requirements_schema(schema),
            ["stale generated contract gate step requirements schema: schemas/qa/quality-gate-contract-step-requirements.schema.json"],
        )

    def test_contract_gate_step_requirements_reject_projected_command_drift(self) -> None:
        requirements = deepcopy(quality_gate.load_contract_gate_step_requirements())
        requirements[0]["projectedCommand"] = "tools/not-the-contract-command.py --check"

        self.assertIn(
            "contract gate step requirement contractFixtureSchema.projectedCommand must match command: "
            "tools/not-the-contract-command.py --check != tools/quality_gate_contract_fixtures.py --check",
            quality_gate.validate_contract_gate_step_requirements(requirements),
        )

    def test_contract_gate_steps_follow_data_driven_order(self) -> None:
        commands = [
            " ".join(step.get("command", []))
            for step in quality_gate.quality_steps(Path("G:/repo"), "vs2022-debug")
            if step["kind"] == "command"
        ]

        ordered_requirement_commands = self.contract_gate_step_commands()
        observed_indexes = [
            commands.index(next(command for command in commands if command.endswith(required_command)))
            for required_command in ordered_requirement_commands
        ]

        self.assertEqual(observed_indexes, sorted(observed_indexes))

    def test_contract_fixture_schema_cli_reports_pass(self) -> None:
        result = contract_fixtures.check_fixture_schema()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractEvidenceFixture")
        self.assertEqual(result["fixture"], "tools/tests/fixtures/quality_gate_contract_evidence.json")
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-evidence-fixture.schema.json")
        self.assertEqual(result["errors"], [])

    def test_scenario_validation_steps_run_before_scenario_execution(self) -> None:
        commands = [
            " ".join(step.get("command", []))
            for step in quality_gate.quality_steps(Path("G:/repo"), "vs2022-debug")
            if step["kind"] == "command"
        ]

        suite_validation = next(index for index, command in enumerate(commands) if "run_scenarios.py --validate-suites" in command)
        normal_validation = next(index for index, command in enumerate(commands) if "run_scenarios.py --suite normal --validate-only" in command)
        normal_execution = next(index for index, command in enumerate(commands) if "run_scenarios.py --suite normal --no-build" in command)
        all_scenario_execution = next(index for index, command in enumerate(commands) if command.endswith("tools/run_scenarios.py --no-build"))
        phase1_acceptance = next(index for index, command in enumerate(commands) if "generate_phase1_frame_graph_acceptance_report.py --check" in command)
        feature_frame_graph_acceptance = next(index for index, command in enumerate(commands) if "generate_feature_frame_graph_acceptance_report.py --check" in command)
        unit_tests = next(index for index, command in enumerate(commands) if "unittest discover -s tools/tests" in command)

        self.assertLess(suite_validation, normal_validation)
        self.assertLess(normal_validation, normal_execution)
        self.assertLess(normal_execution, all_scenario_execution)
        self.assertLess(all_scenario_execution, phase1_acceptance)
        self.assertLess(phase1_acceptance, feature_frame_graph_acceptance)
        self.assertLess(feature_frame_graph_acceptance, unit_tests)

    def test_batch_lock_check_reports_leftover_locks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lock = root / "build" / "scenario-runs" / ".scenario-batch.lock"
            lock.parent.mkdir(parents=True)
            lock.write_text(json.dumps({"pid": 0}), encoding="utf-8")

            result = quality_gate.check_no_batch_locks(root)

            self.assertEqual(result["status"], "fail")
            self.assertEqual(result["locks"], [str(lock)])

    def test_manifest_command_record_preserves_structured_stdout(self) -> None:
        record = quality_gate.manifest_command_record({
            "name": "python tools/run_scenarios.py --validate-suites",
            "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
            "status": "pass",
            "returncode": 0,
            "stdoutJson": {"status": "pass", "counts": {"total": 2, "failed": 0}},
        })

        self.assertEqual(record["stdoutJson"]["counts"]["total"], 2)

    def test_manifest_command_record_omits_missing_structured_stdout(self) -> None:
        record = quality_gate.manifest_command_record({
            "name": "batch-locks",
            "status": "pass",
        })

        self.assertNotIn("stdoutJson", record)

    def test_markdown_report_documents_phase9_policy_digest_contract_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "quality-gate-report.md"
            report = {
                "status": "pass",
                "preset": "vs2022-debug",
                "startedUtc": "2026-06-24T00:00:00+00:00",
                "finishedUtc": "2026-06-24T00:00:01+00:00",
                "durationSeconds": 1,
                "steps": [self.phase9_policy_digest_command() | {
                    "name": "python tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest",
                    "kind": "command",
                    "returncode": 0,
                }],
                "contractEvidence": {
                    "phase9PolicyDigest": self.phase9_policy_digest_contract_evidence(),
                    "schemaRefInventory": self.schema_ref_inventory_contract_evidence(),
                    "contractFixtureSchema": self.contract_fixture_schema_contract_evidence(),
                },
            }

            quality_gate.write_markdown_report(path, report)

            text = path.read_text(encoding="utf-8")
            self.assertIn("## Contract Evidence", text)
            self.assertIn("### `contractEvidence.phase9PolicyDigest`", text)
            self.assertIn("generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest", text)
            self.assertIn("Rows digest: `7d32e4e700e307ae13d075fb41bea1183394a556f12464a078eaeb70abb8385e`", text)
            self.assertIn("Digest provenance: `algorithm=sha256 source=validatorGatePolicy.rows rowCount=18`", text)
            self.assertIn("### `contractEvidence.schemaRefInventory`", text)
            self.assertIn("tools/check_report_contract.py --check-schema-refs", text)
            self.assertIn("Ref count: `2`", text)
            self.assertIn("Documentation: `docs/qa/schema-ref-subset.md`", text)
            self.assertIn("### `contractEvidence.contractFixtureSchema`", text)
            self.assertIn("tools/quality_gate_contract_fixtures.py --check", text)
            self.assertIn("Fixture: `tools/tests/fixtures/quality_gate_contract_evidence.json`", text)
            self.assertIn("Schema: `schemas/qa/quality-gate-contract-evidence-fixture.schema.json`", text)

    def test_schema_ref_inventory_contract_evidence_preserves_structured_stdout(self) -> None:
        evidence = quality_gate.schema_ref_inventory_contract_evidence([self.schema_ref_inventory_command()])

        self.assertEqual(evidence, self.schema_ref_inventory_contract_evidence())

    def test_schema_ref_inventory_contract_evidence_reports_missing_command(self) -> None:
        evidence = quality_gate.schema_ref_inventory_contract_evidence([])

        self.assertEqual(evidence["command"], "tools/check_report_contract.py --check-schema-refs")
        self.assertFalse(evidence["commandPresent"])
        self.assertEqual(evidence["status"], "missing")
        self.assertEqual(evidence["checked"], "unknown")
        self.assertEqual(evidence["refCount"], 0)

    def test_validate_run_manifest_contract_accepts_scenario_validation_evidence(self) -> None:
        errors = quality_gate.validate_run_manifest_contract({
            "status": "pass",
            "commands": [{
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            }, {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            }, self.phase9_policy_digest_command(), self.schema_ref_inventory_command(), self.contract_fixture_schema_command()],
            "contractEvidence": {
                "phase9PolicyDigest": self.phase9_policy_digest_contract_evidence(),
                "schemaRefInventory": self.schema_ref_inventory_contract_evidence(),
                "contractFixtureSchema": self.contract_fixture_schema_contract_evidence(),
            },
        })

        self.assertEqual(errors, [])

    def test_validate_run_manifest_contract_rejects_missing_structured_evidence(self) -> None:
        errors = quality_gate.validate_run_manifest_contract({
            "status": "pass",
            "commands": [{
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
            }, {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 10, "failed": 1}},
            }],
        })

        self.assertTrue(any("missing structured stdoutJson" in error for error in errors))
        self.assertTrue(any("passed must equal total" in error for error in errors))
        self.assertTrue(any("failed must be 0" in error for error in errors))
        self.assertTrue(any("missing Phase 9 policy digest command evidence" in error for error in errors))

    def test_validate_run_manifest_contract_rejects_policy_digest_stdout_drift(self) -> None:
        errors = quality_gate.validate_run_manifest_contract({
            "status": "pass",
            "commands": [{
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            }, {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            }, {
                "command": [
                    "python",
                    "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py",
                    "--check-policy-digest",
                ],
                "status": "pass",
                "stdoutJson": {
                    "status": "pass",
                    "checked": "phase9",
                    "rowsDigest": "short",
                    "rowsDigestProvenance": {
                        "algorithm": "md5",
                        "canonicalization": "",
                        "digestSource": "validatorGatePolicy",
                        "rowCount": 17,
                    },
                    "rows": 18,
                },
            }],
            "contractEvidence": {
                "phase9PolicyDigest": {
                    "command": "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest",
                    "commandPresent": True,
                    "status": "pass",
                    "checked": "phase9",
                    "rowsDigest": "short",
                    "rowsDigestProvenance": {
                        "algorithm": "md5",
                        "canonicalization": "",
                        "digestSource": "validatorGatePolicy",
                        "rowCount": 17,
                    },
                    "rows": 18,
                },
            },
        })

        self.assertTrue(any("checked must be policyDigest" in error for error in errors))
        self.assertTrue(any("rowsDigest must be a sha256 hex string" in error for error in errors))
        self.assertTrue(any("algorithm must be sha256" in error for error in errors))
        self.assertTrue(any("digestSource must be validatorGatePolicy.rows" in error for error in errors))
        self.assertTrue(any("rowCount must equal stdoutJson.rows" in error for error in errors))
        self.assertTrue(any("canonicalization must be present" in error for error in errors))

    def test_validate_run_manifest_contract_rejects_policy_digest_summary_drift(self) -> None:
        command = self.phase9_policy_digest_command()
        evidence = self.phase9_policy_digest_contract_evidence()
        evidence["rowsDigestProvenance"]["rowCount"] = 17

        errors = quality_gate.validate_run_manifest_contract({
            "status": "pass",
            "commands": [{
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            }, {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            }, command],
            "contractEvidence": {
                "phase9PolicyDigest": evidence,
            },
        })

        self.assertTrue(any("phase9PolicyDigest.rowsDigestProvenance must be" in error for error in errors))

    def test_validate_run_manifest_contract_skips_planned_runs(self) -> None:
        self.assertEqual(quality_gate.validate_run_manifest_contract({
            "status": "planned",
            "commands": [],
        }), [])

    def test_artifact_validation_record_publishes_offline_repro_command(self) -> None:
        root = Path("G:/repo")
        report = {
            "status": "pass",
            "artifacts": {
                "jsonReport": "G:/repo/build/quality-gate/quality-gate-report.json",
                "runManifest": "G:/repo/build/qa/quality-gate-run-manifest.json",
            },
        }

        record = quality_gate.artifact_validation_record(root, report)

        self.assertEqual(record["status"], "pass")
        self.assertEqual(record["runManifestContract"]["status"], "pass")
        self.assertEqual(record["command"], [
            "python",
            "tools/check_report_contract.py",
            "--quality-gate-report",
            "build/quality-gate/quality-gate-report.json",
            "--quality-gate-manifest",
            "build/qa/quality-gate-run-manifest.json",
        ])

    def test_dry_run_writes_reports_without_executing_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_dir = Path(temp) / "quality"
            report = quality_gate.run_quality_gate(quality_gate.repo_root(), "vs2022-debug", out_dir, dry_run=True)

            self.assertEqual(report["status"], "planned")
            self.assertEqual(report["$schema"], "schemas/qa/quality-gate-report.schema.json")
            self.assertTrue((out_dir / "quality-gate-report.json").exists())
            self.assertTrue((out_dir / "quality-gate-report.md").exists())
            manifest_path = quality_gate.repo_root() / "build" / "qa" / "quality-gate-run-manifest.json"
            self.assertTrue(manifest_path.exists())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["$schema"], "schemas/qa/quality-gate-run-manifest.schema.json")
            self.assertEqual(manifest["runId"], report["runId"])
            self.assertEqual(manifest["status"], "planned")
            self.assertEqual(
                quality_gate.quality_gate_summary_payload(report),
                {
                    "status": "planned",
                    "report": str(out_dir / "quality-gate-report.md"),
                    "jsonReport": str(out_dir / "quality-gate-report.json"),
                    "runManifest": str(manifest_path),
                    "steps": 131,
                },
            )
            self.assertIn("environment", manifest)
            self.assertIn("commands", manifest)
            self.assertIn("artifacts", manifest)
            self.assertIn("hashes", manifest)
            self.assertIn("inventoryAudit", report["artifacts"])
            report_json = json.loads((out_dir / "quality-gate-report.json").read_text(encoding="utf-8"))
            self.assertIn("contractEvidence", report_json)
            self.assertEqual(report_json["contractEvidence"], manifest["contractEvidence"])
            self.assertIn("phase9PolicyDigest", report_json["contractEvidence"])
            self.assertIn("schemaRefInventory", report_json["contractEvidence"])
            self.assertIn("contractFixtureSchema", report_json["contractEvidence"])
            self.assertEqual(report_json["contractEvidence"]["schemaRefInventory"]["command"], "tools/check_report_contract.py --check-schema-refs")
            self.assertEqual(report_json["contractEvidence"]["contractFixtureSchema"]["command"], "tools/quality_gate_contract_fixtures.py --check")
            commands = [
                " ".join(command["command"])
                for command in manifest["commands"]
                if isinstance(command.get("command"), list)
            ]
            self.assertTrue(any("run_scenarios.py --validate-suites" in command for command in commands))
            self.assertTrue(any("run_scenarios.py --suite normal --validate-only" in command for command in commands))
            self.assertTrue(any("quality_gate_contract_fixtures.py --check-parity" in command for command in commands))
            artifact_paths = [artifact["path"] for artifact in manifest["artifacts"]]
            self.assertIn(str(out_dir / "quality-gate-report.json"), artifact_paths)
            self.assertIn(str(out_dir / "quality-gate-report.md"), artifact_paths)
            self.assertIn("build/qa/quality-gate-inventory-family-audit.json", artifact_paths)
            self.assertIn("build/qa/quality-gate-inventory-family-audit.json", manifest["hashes"])
            self.assertTrue(all(step["status"] == "planned" for step in report["steps"]))
            self.assertIn("artifactValidation", report)
            self.assertIn("--quality-gate-report", report["artifactValidation"]["command"])
            markdown = (out_dir / "quality-gate-report.md").read_text(encoding="utf-8")
            self.assertIn("## Artifact Validation", markdown)
            self.assertIn("python tools/check_report_contract.py", markdown)

    def test_default_run_manifest_uses_repo_relative_artifact_paths(self) -> None:
        report = quality_gate.run_quality_gate(quality_gate.repo_root(), "vs2022-debug", quality_gate.repo_root() / "build" / "quality-gate", dry_run=True)

        manifest = report["runManifest"]
        artifact_paths = [artifact["path"] for artifact in manifest["artifacts"]]
        self.assertIn("build/quality-gate/quality-gate-report.json", artifact_paths)
        self.assertIn("build/quality-gate/quality-gate-report.md", artifact_paths)
        self.assertIn("build/qa/quality-gate-inventory-family-audit.json", artifact_paths)
        self.assertTrue(all(not Path(path).is_absolute() for path in artifact_paths))
        self.assertIn("build/quality-gate/quality-gate-report.json", manifest["hashes"])
        self.assertIn("build/qa/quality-gate-inventory-family-audit.json", manifest["hashes"])

    def test_tool_summary_lines_include_discovery_evidence(self) -> None:
        lines = quality_gate._tool_summary_lines({
            "status": "skipped",
            "tool": "C:/LLVM/bin/clang-tidy.exe",
            "toolDiscovery": {
                "requested": "clang-tidy",
                "path": "C:/LLVM/bin/clang-tidy.exe",
                "source": "known-location",
            },
            "reasons": ["compile_commands.json was not found"],
        })

        self.assertTrue(any("Tool report status" in line for line in lines))
        self.assertTrue(any("known-location" in line for line in lines))
        self.assertTrue(any("compile_commands" in line for line in lines))

    def test_tool_summary_lines_include_structured_counts(self) -> None:
        lines = quality_gate._tool_summary_lines({
            "status": "pass",
            "counts": {
                "total": 11,
                "passed": 11,
                "failed": 0,
            },
        })

        self.assertIn("- Counts: `total=11, passed=11, failed=0`", lines)


if __name__ == "__main__":
    unittest.main()
