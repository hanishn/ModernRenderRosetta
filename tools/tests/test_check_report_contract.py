from __future__ import annotations

import json
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_report_contract
import generate_quality_gate_inventory_audit
import quality_gate_contract_fixtures as contract_fixtures
import quality_gate_contract_steps


class CheckReportContractTests(unittest.TestCase):
    def phase9_policy_digest_evidence(self) -> dict[str, object]:
        return contract_fixtures.phase9_policy_digest_command()

    def schema_ref_inventory_evidence(self) -> dict[str, object]:
        return contract_fixtures.schema_ref_inventory_command()

    def contract_fixture_schema_evidence(self) -> dict[str, object]:
        return contract_fixtures.contract_fixture_schema_command()

    def contract_evidence(self) -> dict[str, object]:
        return contract_fixtures.contract_evidence()

    def write_quality_gate_fixture(self, root: Path, command_evidence: list[dict[str, object]]) -> tuple[Path, Path]:
        command_evidence = list(command_evidence)
        if not any("--check-policy-digest" in command.get("command", []) for command in command_evidence):
            command_evidence.append(self.phase9_policy_digest_evidence())
        if not any("--check-schema-refs" in command.get("command", []) for command in command_evidence):
            command_evidence.append(self.schema_ref_inventory_evidence())
        if not any("quality_gate_contract_fixtures.py" in command.get("command", []) and "--check" in command.get("command", []) for command in command_evidence):
            command_evidence.append(self.contract_fixture_schema_evidence())
        report_path = root / "quality-gate-report.json"
        manifest_path = root / "quality-gate-run-manifest.json"
        audit_path = check_report_contract.repo_root() / "build" / "qa" / "quality-gate-inventory-family-audit.json"
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        audit_path.write_text(
            json.dumps(generate_quality_gate_inventory_audit.build_audit(check_report_contract.repo_root(), "vs2022-debug"), indent=2) + "\n",
            encoding="utf-8",
        )
        report = {
            "$schema": "schemas/qa/quality-gate-report.schema.json",
            "status": "pass",
            "steps": [{"status": "pass"} for _ in command_evidence],
            "artifacts": {
                "runManifest": str(manifest_path),
                "inventoryAudit": str(audit_path),
            },
            "contractEvidence": self.contract_evidence(),
            "artifactValidation": {
                "status": "pass",
                "command": [
                    "python",
                    "tools/check_report_contract.py",
                    "--quality-gate-report",
                    str(report_path),
                    "--quality-gate-manifest",
                    str(manifest_path),
                ],
                "runManifestContract": {"status": "pass", "errors": []},
            },
        }
        report_path.write_text(json.dumps(report), encoding="utf-8")
        manifest = {
            "$schema": "schemas/qa/quality-gate-run-manifest.schema.json",
            "status": "pass",
            "commands": command_evidence,
            "artifacts": [{"path": str(report_path), "sha256": check_report_contract._sha256(report_path)}],
            "hashes": {str(report_path): check_report_contract._sha256(report_path)},
            "contractEvidence": self.contract_evidence(),
            "summary": {
                "steps": len(command_evidence),
                "failedSteps": [command.get("name") for command in command_evidence if command.get("status") == "fail"],
            },
        }
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        audit_hash = check_report_contract._sha256(audit_path)
        manifest["artifacts"].append({"path": str(audit_path), "sha256": audit_hash})
        manifest["hashes"][str(audit_path)] = audit_hash
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return report_path, manifest_path

    def test_check_text_sections_reports_missing_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "report.md"
            path.write_text("## Provenance\n", encoding="utf-8")

            errors = check_report_contract.check_text_sections(path, ("## Provenance", "## Evidence Index"))

            self.assertEqual(len(errors), 1)
            self.assertIn("Evidence Index", errors[0])

    def test_quality_gate_contract_evidence_schema_is_shared(self) -> None:
        root = check_report_contract.repo_root()
        report_schema = json.loads((root / "schemas" / "qa" / "quality-gate-report.schema.json").read_text(encoding="utf-8"))
        manifest_schema = json.loads((root / "schemas" / "qa" / "quality-gate-run-manifest.schema.json").read_text(encoding="utf-8"))
        shared_schema = json.loads((root / "schemas" / "qa" / "quality-gate-contract-evidence.schema.json").read_text(encoding="utf-8"))

        expected_ref = "quality-gate-contract-evidence.schema.json"
        self.assertEqual(report_schema["properties"]["contractEvidence"], {"$ref": expected_ref})
        self.assertEqual(manifest_schema["properties"]["contractEvidence"], {"$ref": expected_ref})
        self.assertIn("phase9PolicyDigest", shared_schema["properties"])
        self.assertIn("schemaRefInventory", shared_schema["properties"])
        self.assertIn("contractFixtureSchema", shared_schema["properties"])
        self.assertEqual(shared_schema["required"], ["phase9PolicyDigest", "schemaRefInventory", "contractFixtureSchema"])
        self.assertEqual(
            shared_schema["properties"]["phase9PolicyDigest"]["properties"]["command"]["enum"],
            ["tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest"],
        )
        self.assertEqual(
            shared_schema["properties"]["schemaRefInventory"]["properties"]["command"]["enum"],
            [quality_gate_contract_steps.contract_gate_projected_command("schemaRefInventory")],
        )
        self.assertEqual(
            shared_schema["properties"]["contractFixtureSchema"]["properties"]["command"]["enum"],
            [quality_gate_contract_steps.contract_gate_projected_command("contractFixtureSchema")],
        )

    def test_quality_gate_contract_fixture_is_schema_backed(self) -> None:
        fixture = contract_fixtures.fixture_data()

        self.assertEqual(fixture["$schema"], "schemas/qa/quality-gate-contract-evidence-fixture.schema.json")
        self.assertEqual(contract_fixtures.validate_fixture_schema(fixture), [])

    def test_quality_gate_contract_fixture_schema_rejects_drift(self) -> None:
        fixture = deepcopy(contract_fixtures.fixture_data())

        fixture["phase9PolicyDigest"]["stdoutJson"]["rowsDigest"] = "short"
        fixture["schemaRefInventory"]["stdoutJson"]["refs"][0]["narrative"] = "not schema owned"
        del fixture["schemaRefInventory"]["stdoutJson"]["documentation"]

        errors = contract_fixtures.validate_fixture_schema(fixture)

        self.assertTrue(any("phase9PolicyDigest.stdoutJson.rowsDigest must be one of" in error for error in errors))
        self.assertIn(
            "qualityGateContractEvidenceFixture.schemaRefInventory.stdoutJson.refs[0] has unknown property narrative",
            errors,
        )
        self.assertIn(
            "qualityGateContractEvidenceFixture.schemaRefInventory.stdoutJson missing required property documentation",
            errors,
        )

    def test_quality_gate_contract_fixture_commands_accept_current_fixture(self) -> None:
        result = contract_fixtures.check_fixture_commands()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractEvidenceFixtureCommands")
        self.assertEqual(result["fixture"], "tools/tests/fixtures/quality_gate_contract_evidence.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_fixture_commands_reject_projected_command_drift(self) -> None:
        fixture = deepcopy(contract_fixtures.fixture_data())
        fixture["schemaRefInventory"]["projectedCommand"] = "tools/not-the-schema-ref.py --check"

        errors = contract_fixtures.validate_fixture_commands(fixture)

        self.assertIn(
            "quality gate contract evidence fixture schemaRefInventory.projectedCommand must mirror shared contract-step data: "
            f"{quality_gate_contract_steps.contract_gate_projected_command('schemaRefInventory')} != tools/not-the-schema-ref.py --check",
            errors,
        )

    def test_quality_gate_contract_fixture_commands_reject_command_array_drift(self) -> None:
        fixture = deepcopy(contract_fixtures.fixture_data())
        fixture["schemaRefInventory"]["command"] = ["python", "tools/not-the-schema-ref.py", "--check"]

        errors = contract_fixtures.validate_fixture_commands(fixture)

        self.assertIn(
            "quality gate contract evidence fixture schemaRefInventory.command must mirror shared contract-step data: "
            "['python', 'tools/check_report_contract.py', '--check-schema-refs'] != ['python', 'tools/not-the-schema-ref.py', '--check']",
            errors,
        )

    def test_quality_gate_contract_fixture_schema_commands_accept_current_schema(self) -> None:
        result = contract_fixtures.check_fixture_schema_commands()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractEvidenceFixtureSchemaCommands")
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-evidence-fixture.schema.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_fixture_schema_commands_reject_command_enum_drift(self) -> None:
        schema = deepcopy(contract_fixtures.fixture_schema())
        schema["properties"]["schemaRefInventory"]["properties"]["command"]["enum"] = [["python", "tools/not-the-schema-ref.py", "--check"]]

        errors = contract_fixtures.validate_fixture_schema_commands(schema)

        self.assertIn(
            "quality gate contract evidence fixture schema schemaRefInventory.command enum must mirror shared contract-step data: "
            "[['python', 'tools/check_report_contract.py', '--check-schema-refs']] != [['python', 'tools/not-the-schema-ref.py', '--check']]",
            errors,
        )

    def test_quality_gate_contract_fixture_schema_commands_reject_projected_command_enum_drift(self) -> None:
        schema = deepcopy(contract_fixtures.fixture_schema())
        schema["properties"]["schemaRefInventory"]["properties"]["projectedCommand"]["enum"] = ["tools/not-the-schema-ref.py --check"]

        errors = contract_fixtures.validate_fixture_schema_commands(schema)

        self.assertIn(
            "quality gate contract evidence fixture schema schemaRefInventory.projectedCommand enum must mirror shared contract-step data: "
            f"['{quality_gate_contract_steps.contract_gate_projected_command('schemaRefInventory')}'] != ['tools/not-the-schema-ref.py --check']",
            errors,
        )

    def test_quality_gate_contract_evidence_helper_schema_parity_accepts_current_contract(self) -> None:
        result = contract_fixtures.check_contract_evidence_helper_schema_parity()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractEvidenceHelperSchemaParity")
        self.assertEqual(result["fixture"], "tools/tests/fixtures/quality_gate_contract_evidence.json")
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-evidence.schema.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_evidence_schema_commands_accept_current_contract(self) -> None:
        result = contract_fixtures.check_contract_evidence_schema_commands()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractEvidenceSchemaCommands")
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-evidence.schema.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_fixture_health_accepts_current_contract(self) -> None:
        result = contract_fixtures.check_fixture_health()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractFixtureHealth")
        self.assertEqual(result["fixture"], "tools/tests/fixtures/quality_gate_contract_evidence.json")
        self.assertEqual(result["schemas"], ["schemas/qa/quality-gate-contract-evidence-fixture.schema.json", "schemas/qa/quality-gate-contract-evidence.schema.json"])
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])
        self.assertEqual(
            [check["name"] for check in result["checks"]],
            [
                "qualityGateContractEvidenceFixture",
                "qualityGateContractEvidenceFixtureCommands",
                "qualityGateContractEvidenceFixtureSchemaCommands",
                "qualityGateContractEvidenceHelperSchemaParity",
                "qualityGateContractEvidenceSchemaCommands",
            ],
        )
        self.assertEqual(
            contract_fixtures.fixture_health_step_ids(),
            [
                "contractFixtureSchema",
                "contractFixtureCommands",
                "contractFixtureSchemaCommands",
                "contractEvidenceHelperSchemaParity",
                "contractEvidenceSchemaCommands",
            ],
        )

    def test_quality_gate_contract_fixture_health_rejects_unsupported_membership(self) -> None:
        requirements = deepcopy(quality_gate_contract_steps.load_contract_gate_step_requirements())
        for row in requirements:
            if row["id"] == "reportContract":
                row["includedInFixtureHealth"] = True

        errors = contract_fixtures.validate_fixture_health_membership(requirements)

        self.assertIn("quality gate contract fixture health membership has no check implementation for reportContract", errors)

    def test_quality_gate_contract_fixture_health_rejects_self_membership(self) -> None:
        requirements = deepcopy(quality_gate_contract_steps.load_contract_gate_step_requirements())
        for row in requirements:
            if row["id"] == "contractFixtureHealth":
                row["includedInFixtureHealth"] = True

        errors = contract_fixtures.validate_fixture_health_membership(requirements)

        self.assertIn("quality gate contract fixture health membership must not include contractFixtureHealth", errors)

    def test_quality_gate_contract_fixture_health_rejects_component_failure(self) -> None:
        checks = contract_fixtures.fixture_health_component_checks()
        checks[1] = deepcopy(checks[1])
        checks[1]["status"] = "fail"
        checks[1]["errors"] = ["fixture command drift"]

        result = contract_fixtures.check_fixture_health(checks)

        self.assertEqual(result["status"], "fail")
        self.assertIn("qualityGateContractEvidenceFixtureCommands status must be pass: fail", result["errors"])
        self.assertIn("qualityGateContractEvidenceFixtureCommands: fixture command drift", result["errors"])

    def test_quality_gate_contract_fixture_health_rejects_schema_drift(self) -> None:
        report = contract_fixtures.check_fixture_health()
        report["checks"] = report["checks"][:-1]

        errors = contract_fixtures.validate_fixture_health(report)

        self.assertIn("qualityGateContractFixtureHealth.checks item count must be at least 5", errors)

    def test_quality_gate_contract_fixture_health_schema_expectations_accept_current_schema(self) -> None:
        result = contract_fixtures.check_fixture_health_schema_expectations()

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], "qualityGateContractFixtureHealthSchemaExpectations")
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-fixture-health.schema.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_fixture_health_schema_is_generated_from_shared_data(self) -> None:
        self.assertEqual(contract_fixtures.fixture_health_schema(), contract_fixtures.generate_fixture_health_schema())

        result = contract_fixtures.generate_fixture_health_schema_file(check=True)

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["checked"], True)
        self.assertEqual(result["schema"], "schemas/qa/quality-gate-contract-fixture-health.schema.json")
        self.assertEqual(result["requirements"], "data/qa/quality-gate-contract-step-requirements.json")
        self.assertEqual(result["errors"], [])

    def test_quality_gate_contract_fixture_health_schema_rejects_stale_generated_schema(self) -> None:
        schema = deepcopy(contract_fixtures.generate_fixture_health_schema())
        schema["properties"]["checks"]["minItems"] = 4

        errors = contract_fixtures.validate_generated_fixture_health_schema(schema)

        self.assertEqual(errors, ["stale generated fixture health schema: schemas/qa/quality-gate-contract-fixture-health.schema.json"])

    def test_quality_gate_contract_fixture_health_schema_expectations_reject_min_items_drift(self) -> None:
        schema = deepcopy(contract_fixtures.fixture_health_schema())
        schema["properties"]["checks"]["minItems"] = 4

        errors = contract_fixtures.validate_fixture_health_schema_expectations(schema=schema)

        self.assertIn("quality gate contract fixture health schema checks.minItems must mirror shared membership count: 5 != 4", errors)

    def test_quality_gate_contract_fixture_health_schema_expectations_reject_name_enum_drift(self) -> None:
        schema = deepcopy(contract_fixtures.fixture_health_schema())
        schema["properties"]["checks"]["items"]["properties"]["name"]["enum"] = ["qualityGateContractEvidenceFixture"]

        errors = contract_fixtures.validate_fixture_health_schema_expectations(schema=schema)

        self.assertIn(
            "quality gate contract fixture health schema check name enum must mirror shared membership: "
            "['qualityGateContractEvidenceFixture', 'qualityGateContractEvidenceFixtureCommands', "
            "'qualityGateContractEvidenceFixtureSchemaCommands', 'qualityGateContractEvidenceHelperSchemaParity', "
            "'qualityGateContractEvidenceSchemaCommands'] != ['qualityGateContractEvidenceFixture']",
            errors,
        )

    def test_quality_gate_contract_evidence_schema_commands_reject_schema_command_drift(self) -> None:
        schema = deepcopy(contract_fixtures.contract_evidence_schema())
        schema["properties"]["schemaRefInventory"]["properties"]["command"]["enum"] = ["tools/not-the-schema-ref.py --check"]

        errors = contract_fixtures.validate_contract_evidence_schema_commands(schema=schema)

        self.assertIn(
            "contract evidence schema schemaRefInventory.command enum must be "
            f"[{quality_gate_contract_steps.contract_gate_projected_command('schemaRefInventory')!r}]: ['tools/not-the-schema-ref.py --check']",
            errors,
        )

    def test_quality_gate_contract_evidence_helper_schema_parity_rejects_schema_command_drift(self) -> None:
        schema = deepcopy(contract_fixtures.contract_evidence_schema())
        schema["properties"]["contractFixtureSchema"]["properties"]["command"]["enum"] = ["tools/not-the-helper.py --check"]

        errors = contract_fixtures.validate_contract_evidence_helper_schema_parity(schema=schema)

        self.assertIn(
            "contract evidence schema contractFixtureSchema.command enum must be "
            f"[{quality_gate_contract_steps.contract_gate_projected_command('contractFixtureSchema')!r}]: ['tools/not-the-helper.py --check']",
            errors,
        )

    def test_quality_gate_contract_evidence_helper_schema_parity_rejects_helper_projection_drift(self) -> None:
        evidence = deepcopy(contract_fixtures.contract_evidence())
        evidence["schemaRefInventory"]["documentation"] = "docs/qa/not-the-schema-ref-doc.md"

        errors = contract_fixtures.validate_contract_evidence_helper_schema_parity(evidence=evidence)

        self.assertIn(
            "contract evidence helper schemaRefInventory.documentation must mirror fixture stdoutJson: docs/qa/schema-ref-subset.md != docs/qa/not-the-schema-ref-doc.md",
            errors,
        )

    def test_quality_gate_contract_evidence_helper_schema_parity_rejects_fixture_stdout_drift(self) -> None:
        data = deepcopy(contract_fixtures.fixture_data())
        data["phase9PolicyDigest"]["stdoutJson"]["rows"] = 17

        errors = contract_fixtures.validate_contract_evidence_helper_schema_parity(data=data)

        self.assertIn(
            "contract evidence helper phase9PolicyDigest.rows must mirror fixture stdoutJson: 17 != 18",
            errors,
        )

    def test_schema_ref_validation_rejects_missing_sibling_schema(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            schema_path = Path("schema.json")
            (root / schema_path).write_text(json.dumps({
                "type": "object",
                "properties": {"contract": {"$ref": "missing-schema.json"}},
            }), encoding="utf-8")
            document = {"$schema": "schema.json", "contract": {}}

            errors = check_report_contract.validate_document_schema(root, document, schema_path, "fixture")

            self.assertEqual(len(errors), 1)
            self.assertIn("$ref target is missing", errors[0])
            self.assertIn("missing-schema.json", errors[0])

    def test_schema_ref_validation_rejects_missing_local_fragment(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            schema_path = Path("schema.json")
            (root / schema_path).write_text(json.dumps({
                "type": "object",
                "$defs": {"existing": {"type": "object"}},
                "properties": {"contract": {"$ref": "#/$defs/missing"}},
            }), encoding="utf-8")
            document = {"$schema": "schema.json", "contract": {}}

            errors = check_report_contract.validate_document_schema(root, document, schema_path, "fixture")

            self.assertEqual(len(errors), 1)
            self.assertIn("$ref fragment was not found", errors[0])
            self.assertIn("#/$defs/missing", errors[0])

    def test_schema_ref_validation_rejects_malformed_external_schema(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            schema_path = Path("schema.json")
            (root / schema_path).write_text(json.dumps({
                "type": "object",
                "properties": {"contract": {"$ref": "malformed-schema.json"}},
            }), encoding="utf-8")
            (root / "malformed-schema.json").write_text(json.dumps([]), encoding="utf-8")
            document = {"$schema": "schema.json", "contract": {}}

            errors = check_report_contract.validate_document_schema(root, document, schema_path, "fixture")

            self.assertEqual(len(errors), 1)
            self.assertIn("malformed-schema.json must contain a JSON object schema", errors[0])

    def test_schema_ref_inventory_documents_current_quality_gate_refs(self) -> None:
        root = check_report_contract.repo_root()

        result = check_report_contract.check_schema_ref_inventory(root)

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["refCount"], 2)
        self.assertEqual(result["documentation"], "docs/qa/schema-ref-subset.md")
        self.assertEqual(
            result["refs"],
            [
                {
                    "schema": "schemas/qa/quality-gate-report.schema.json",
                    "pointer": "#/properties/contractEvidence",
                    "ref": "quality-gate-contract-evidence.schema.json",
                },
                {
                    "schema": "schemas/qa/quality-gate-run-manifest.schema.json",
                    "pointer": "#/properties/contractEvidence",
                    "ref": "quality-gate-contract-evidence.schema.json",
                },
            ],
        )

    def test_schema_ref_inventory_rejects_refs_outside_supported_subset(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            schema_dir = root / "schemas" / "qa"
            schema_dir.mkdir(parents=True)
            (root / "docs" / "qa").mkdir(parents=True)
            (root / check_report_contract.SCHEMA_REF_SUBSET_DOC).write_text("doc", encoding="utf-8")
            schema_path = Path("schemas") / "qa" / "schema.json"
            (root / schema_path).write_text(json.dumps({
                "type": "object",
                "properties": {
                    "remote": {"$ref": "https://example.invalid/schema.json"},
                    "parent": {"$ref": "../shared.schema.json"},
                    "nested": {"$ref": "shared/schema.json"},
                    "badFragment": {"$ref": "#bad-fragment"},
                    "empty": {"$ref": ""},
                },
            }), encoding="utf-8")

            result = check_report_contract.check_schema_ref_inventory(root, (schema_path,))

            self.assertEqual(result["status"], "fail")
            errors = "\n".join(result["errors"])
            self.assertIn("must be local, not remote", errors)
            self.assertIn("must not leave the schema directory", errors)
            self.assertIn("must target a sibling schema by file name", errors)
            self.assertIn("fragment must be a JSON pointer", errors)
            self.assertIn("has empty $ref", errors)

    def test_require_context_count_requires_positive_count(self) -> None:
        report = {"logContract": {"contextCounts": {"memory": 0, "device": 1}}}

        self.assertEqual(check_report_contract.require_context_count(report, "device", Path("report.json")), [])
        self.assertTrue(check_report_contract.require_context_count(report, "memory", Path("report.json")))

    def test_check_batch_report_accepts_minimal_valid_reports(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenario_json = root / "visible-one" / "scenario-report.json"
            scenario_md = root / "visible-one" / "scenario-report.md"
            batch_json = root / "scenario-batch-report.json"
            batch_md = root / "scenario-batch-report.md"
            scenario_json.parent.mkdir()
            scenario_json.write_text(json.dumps({
                "status": "pass",
                "verifierArtifacts": {"screenshot": "image.ppm"},
                "logContract": {"contextCounts": {
                    "device": 1,
                    "memory": 1,
                    "screenshot": 1,
                    "swapchain": 1,
                    "swapchainCapabilities": 1,
                }},
            }), encoding="utf-8")
            scenario_md.write_text("## Provenance\n## Render Evidence\n## Log Contract\n## Evidence Index\n", encoding="utf-8")
            batch_md.write_text("## Scenarios\n## Visual Artifact Gallery\n", encoding="utf-8")
            batch_json.write_text(json.dumps({
                "status": "pass",
                "artifacts": {"markdownReport": str(batch_md)},
                "scenarios": [{"scenario": "visible-textured-cubes-smoke", "jsonReport": str(scenario_json)}],
            }), encoding="utf-8")

            result = check_report_contract.check_batch_report(batch_json)

            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["scenariosChecked"], 1)

    def test_check_quality_gate_artifacts_accepts_valid_manifest_evidence(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "pass")

    def test_check_quality_gate_artifacts_rejects_schema_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report_path = root / "quality-gate-report.json"
            manifest_path = root / "quality-gate-run-manifest.json"
            report_path.write_text(json.dumps({
                "$schema": "schemas/qa/quality-gate-report.schema.json",
                "status": "pass",
                "steps": [],
                "artifacts": {"runManifest": str(manifest_path)},
                "contractEvidence": self.contract_evidence(),
                "artifactValidation": {
                    "status": "pass",
                    "command": ["python", "tools/check_report_contract.py"],
                    "runManifestContract": {"status": "pass", "errors": []},
                },
            }), encoding="utf-8")
            manifest_path.write_text(json.dumps({
                "$schema": "schemas/qa/quality-gate-run-manifest.schema.json",
                "status": "pass",
                "artifacts": [{"path": str(report_path), "sha256": check_report_contract._sha256(report_path)}],
                "hashes": {str(report_path): check_report_contract._sha256(report_path)},
            }), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest missing required property commands", result["errors"])

    def test_check_quality_gate_artifacts_rejects_missing_schema_declaration(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            del report["$schema"]
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("qualityGateReport missing required property $schema", result["errors"])
            self.assertIn("qualityGateReport.$schema must be schemas/qa/quality-gate-report.schema.json: None", result["errors"])

    def test_check_quality_gate_artifacts_rejects_unknown_report_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["surpriseField"] = True
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("qualityGateReport has unknown property surpriseField", result["errors"])

    def test_check_quality_gate_artifacts_rejects_unknown_manifest_artifact_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["artifacts"][0]["unexpected"] = "nope"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.artifacts[0] has unknown property unexpected", result["errors"])

    def test_check_quality_gate_artifacts_rejects_missing_phase9_policy_digest_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["contractEvidence"]["phase9PolicyDigest"]["rowsDigest"]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.phase9PolicyDigest missing required property rowsDigest", result["errors"])
            self.assertTrue(any("phase9PolicyDigest.rowsDigest must be" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_unknown_phase9_policy_digest_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["phase9PolicyDigest"]["extraDigestNarrative"] = "not schema owned"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.phase9PolicyDigest has unknown property extraDigestNarrative", result["errors"])

    def test_check_quality_gate_artifacts_rejects_missing_schema_ref_inventory_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["contractEvidence"]["schemaRefInventory"]["documentation"]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.schemaRefInventory missing required property documentation", result["errors"])
            self.assertTrue(any("schemaRefInventory.documentation must be" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_unknown_schema_ref_inventory_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["schemaRefInventory"]["narrative"] = "not schema owned"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.schemaRefInventory has unknown property narrative", result["errors"])

    def test_check_quality_gate_artifacts_rejects_schema_ref_inventory_contract_drift(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["schemaRefInventory"]["refCount"] = 3
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("quality gate manifest schemaRefInventory.refCount must be 2: 3", result["errors"])
            self.assertIn("quality gate artifactValidation.runManifestContract.status must be fail: pass", result["errors"])

    def test_check_quality_gate_artifacts_rejects_missing_contract_fixture_schema_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            del manifest["contractEvidence"]["contractFixtureSchema"]["schema"]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.contractFixtureSchema missing required property schema", result["errors"])
            self.assertTrue(any("contractFixtureSchema.schema must be" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_unknown_contract_fixture_schema_contract_field(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["contractFixtureSchema"]["narrative"] = "not schema owned"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("runManifest.contractEvidence.contractFixtureSchema has unknown property narrative", result["errors"])

    def test_check_quality_gate_artifacts_rejects_contract_fixture_schema_contract_drift(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["contractFixtureSchema"]["fixture"] = "tools/tests/fixtures/not-the-fixture.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn(
                "quality gate manifest contractFixtureSchema.fixture must be tools/tests/fixtures/quality_gate_contract_evidence.json: tools/tests/fixtures/not-the-fixture.json",
                result["errors"],
            )
            self.assertIn("quality gate artifactValidation.runManifestContract.status must be fail: pass", result["errors"])

    def test_check_quality_gate_artifacts_rejects_phase9_policy_digest_contract_drift(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["contractEvidence"]["phase9PolicyDigest"]["rows"] = 17
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("quality gate manifest phase9PolicyDigest.rows must be 18: 17", result["errors"])
            self.assertIn("quality gate artifactValidation.runManifestContract.status must be fail: pass", result["errors"])

    def test_check_quality_gate_artifacts_rejects_report_manifest_contract_evidence_drift(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["contractEvidence"]["phase9PolicyDigest"]["rows"] = 17
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("quality gate report contractEvidence must match run manifest contractEvidence" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_report_manifest_schema_ref_inventory_drift(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["contractEvidence"]["schemaRefInventory"]["refCount"] = 3
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("quality gate report contractEvidence must match run manifest contractEvidence" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_wrong_manifest_summary_steps(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["summary"]["steps"] = 99
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("quality gate manifest summary.steps must be 5: 99", result["errors"])

    def test_check_quality_gate_artifacts_rejects_wrong_manifest_summary_failed_steps(self) -> None:
        command_evidence = [
            {
                "name": "first",
                "status": "fail",
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "name": "second",
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["summary"]["failedSteps"] = []
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("quality gate manifest summary.failedSteps must be ['first']: []", result["errors"])

    def test_check_quality_gate_artifacts_rejects_empty_artifact_validation_command(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["artifactValidation"]["command"] = []
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("qualityGateReport.artifactValidation.command item count must be at least 1", result["errors"])

    def test_check_quality_gate_artifacts_rejects_wrong_artifact_validation_command(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["artifactValidation"]["command"] = [
                "python",
                "tools/check_report_contract.py",
                "--quality-gate-report",
                "wrong-report.json",
                "--quality-gate-manifest",
                str(manifest_path),
            ]
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertTrue(any("quality gate artifactValidation.command must be" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_wrong_artifact_validation_status(self) -> None:
        command_evidence = [
            {
                "command": ["python", "tools/run_scenarios.py", "--validate-suites"],
                "stdoutJson": {"status": "pass", "counts": {"total": 2, "passed": 2, "failed": 0}},
            },
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            report["artifactValidation"]["status"] = "fail"
            report_path.write_text(json.dumps(report), encoding="utf-8")

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("quality gate artifactValidation.status must be pass: fail", result["errors"])

    def test_check_quality_gate_artifacts_rejects_wrong_manifest_contract_self_report(self) -> None:
        command_evidence = [
            {"command": ["python", "tools/run_scenarios.py", "--validate-suites"]},
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("scenario suite validation is missing structured stdoutJson evidence", result["errors"])
            self.assertIn("quality gate artifactValidation.status must be fail: pass", result["errors"])
            self.assertIn("quality gate artifactValidation.runManifestContract.status must be fail: pass", result["errors"])
            self.assertTrue(any("quality gate artifactValidation.runManifestContract.errors must be" in error for error in result["errors"]))

    def test_check_quality_gate_artifacts_rejects_missing_structured_evidence(self) -> None:
        command_evidence = [
            {"command": ["python", "tools/run_scenarios.py", "--validate-suites"]},
            {
                "command": ["python", "tools/run_scenarios.py", "--suite", "normal", "--validate-only"],
                "stdoutJson": {"status": "pass", "counts": {"total": 11, "passed": 11, "failed": 0}},
            },
        ]
        with tempfile.TemporaryDirectory() as temp:
            report_path, manifest_path = self.write_quality_gate_fixture(Path(temp), command_evidence)

            result = check_report_contract.check_quality_gate_artifacts(report_path, manifest_path)

            self.assertEqual(result["status"], "fail")
            self.assertIn("scenario suite validation is missing structured stdoutJson evidence", result["errors"])


if __name__ == "__main__":
    unittest.main()
