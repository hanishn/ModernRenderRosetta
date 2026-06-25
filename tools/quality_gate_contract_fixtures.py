from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path

import check_report_contract
import quality_gate_contract_steps


FIXTURE_PATH = Path(__file__).resolve().parent / "tests" / "fixtures" / "quality_gate_contract_evidence.json"
FIXTURE_SCHEMA_PATH = Path("schemas") / "qa" / "quality-gate-contract-evidence-fixture.schema.json"
FIXTURE_HEALTH_SCHEMA_PATH = Path("schemas") / "qa" / "quality-gate-contract-fixture-health.schema.json"
CONTRACT_EVIDENCE_SCHEMA_PATH = Path("schemas") / "qa" / "quality-gate-contract-evidence.schema.json"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def fixture_data() -> dict[str, object]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def fixture_block(name: str) -> dict[str, object]:
    return deepcopy(fixture_data()[name])


def contract_evidence_schema() -> dict[str, object]:
    return check_report_contract.load_schema(repo_root(), CONTRACT_EVIDENCE_SCHEMA_PATH)


def expected_contract_evidence_schema_commands(data: dict[str, object] | None = None) -> dict[str, object]:
    data = data or fixture_data()
    phase9 = data.get("phase9PolicyDigest") if isinstance(data.get("phase9PolicyDigest"), dict) else {}
    return {
        "phase9PolicyDigest": phase9.get("projectedCommand"),
        "schemaRefInventory": quality_gate_contract_steps.contract_gate_projected_command("schemaRefInventory"),
        "contractFixtureSchema": quality_gate_contract_steps.contract_gate_projected_command("contractFixtureSchema"),
    }


def validate_contract_evidence_schema_commands(
    data: dict[str, object] | None = None,
    schema: dict[str, object] | None = None,
) -> list[str]:
    schema = schema or contract_evidence_schema()
    properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    errors: list[str] = []
    for key, expected_command in expected_contract_evidence_schema_commands(data).items():
        schema_block = properties.get(key) if isinstance(properties.get(key), dict) else {}
        command_schema = schema_block.get("properties", {}).get("command", {}) if isinstance(schema_block.get("properties"), dict) else {}
        enum = command_schema.get("enum") if isinstance(command_schema, dict) else None
        if enum != [expected_command]:
            errors.append(f"contract evidence schema {key}.command enum must be [{expected_command!r}]: {enum}")
    return errors


def check_contract_evidence_schema_commands() -> dict[str, object]:
    errors = validate_contract_evidence_schema_commands()
    return {
        "status": "pass" if not errors else "fail",
        "stepId": "contractEvidenceSchemaCommands",
        "checked": "qualityGateContractEvidenceSchemaCommands",
        "schema": str(CONTRACT_EVIDENCE_SCHEMA_PATH).replace("\\", "/"),
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "errors": errors,
    }


def validate_fixture_schema(data: dict[str, object] | None = None) -> list[str]:
    return check_report_contract.validate_document_schema(
        repo_root(),
        data or fixture_data(),
        FIXTURE_SCHEMA_PATH,
        "qualityGateContractEvidenceFixture",
    )


def fixture_schema() -> dict[str, object]:
    return check_report_contract.load_schema(repo_root(), FIXTURE_SCHEMA_PATH)


def expected_fixture_commands() -> dict[str, dict[str, object]]:
    return {
        "schemaRefInventory": {
            "command": ["python", *quality_gate_contract_steps.contract_gate_command_args("schemaRefInventory")],
            "projectedCommand": quality_gate_contract_steps.contract_gate_projected_command("schemaRefInventory"),
        }
    }


def validate_fixture_commands(data: dict[str, object] | None = None) -> list[str]:
    data = data or fixture_data()
    errors: list[str] = []
    for key, expected in expected_fixture_commands().items():
        block = data.get(key) if isinstance(data.get(key), dict) else {}
        if block.get("command") != expected["command"]:
            errors.append(f"quality gate contract evidence fixture {key}.command must mirror shared contract-step data: {expected['command']} != {block.get('command')}")
        if block.get("projectedCommand") != expected["projectedCommand"]:
            errors.append(
                "quality gate contract evidence fixture "
                f"{key}.projectedCommand must mirror shared contract-step data: {expected['projectedCommand']} != {block.get('projectedCommand')}"
            )
    return errors


def validate_fixture_schema_commands(schema: dict[str, object] | None = None) -> list[str]:
    schema = schema or fixture_schema()
    properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    errors: list[str] = []
    for key, expected in expected_fixture_commands().items():
        block = properties.get(key) if isinstance(properties.get(key), dict) else {}
        block_properties = block.get("properties") if isinstance(block.get("properties"), dict) else {}
        command_schema = block_properties.get("command") if isinstance(block_properties.get("command"), dict) else {}
        projected_schema = block_properties.get("projectedCommand") if isinstance(block_properties.get("projectedCommand"), dict) else {}
        command_enum = command_schema.get("enum") if isinstance(command_schema, dict) else None
        projected_enum = projected_schema.get("enum") if isinstance(projected_schema, dict) else None
        if command_enum != [expected["command"]]:
            errors.append(f"quality gate contract evidence fixture schema {key}.command enum must mirror shared contract-step data: {[expected['command']]} != {command_enum}")
        if projected_enum != [expected["projectedCommand"]]:
            errors.append(
                "quality gate contract evidence fixture schema "
                f"{key}.projectedCommand enum must mirror shared contract-step data: {[expected['projectedCommand']]} != {projected_enum}"
            )
    return errors


def check_fixture_schema_commands() -> dict[str, object]:
    errors = validate_fixture_schema_commands()
    return {
        "status": "pass" if not errors else "fail",
        "stepId": "contractFixtureSchemaCommands",
        "checked": "qualityGateContractEvidenceFixtureSchemaCommands",
        "schema": str(FIXTURE_SCHEMA_PATH).replace("\\", "/"),
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "errors": errors,
    }


def check_fixture_commands() -> dict[str, object]:
    errors = validate_fixture_commands()
    return {
        "status": "pass" if not errors else "fail",
        "stepId": "contractFixtureCommands",
        "checked": "qualityGateContractEvidenceFixtureCommands",
        "fixture": str(FIXTURE_PATH.relative_to(repo_root())).replace("\\", "/"),
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "errors": errors,
    }


FIXTURE_HEALTH_CHECKS = {
    "contractFixtureSchema": lambda: check_fixture_schema(),
    "contractFixtureCommands": lambda: check_fixture_commands(),
    "contractFixtureSchemaCommands": lambda: check_fixture_schema_commands(),
    "contractEvidenceHelperSchemaParity": lambda: check_contract_evidence_helper_schema_parity(),
    "contractEvidenceSchemaCommands": lambda: check_contract_evidence_schema_commands(),
}


def fixture_health_step_ids(requirements: list[dict[str, object]] | None = None) -> list[str]:
    rows = requirements or quality_gate_contract_steps.load_contract_gate_step_requirements()
    return [str(row["id"]) for row in rows if row.get("includedInFixtureHealth") is True]


def validate_fixture_health_membership(requirements: list[dict[str, object]] | None = None) -> list[str]:
    step_ids = fixture_health_step_ids(requirements)
    errors: list[str] = []
    if not step_ids:
        errors.append("quality gate contract fixture health membership must include at least one shared requirement row")
    if "contractFixtureHealth" in step_ids:
        errors.append("quality gate contract fixture health membership must not include contractFixtureHealth")
    for step_id in step_ids:
        if step_id not in FIXTURE_HEALTH_CHECKS:
            errors.append(f"quality gate contract fixture health membership has no check implementation for {step_id}")
    return errors


def fixture_health_schema() -> dict[str, object]:
    return check_report_contract.load_schema(repo_root(), FIXTURE_HEALTH_SCHEMA_PATH)


def serialized_json(data: dict[str, object]) -> str:
    return json.dumps(data, indent=2) + "\n"


def fixture_health_expected_check_names(requirements: list[dict[str, object]] | None = None) -> list[str]:
    return [str(FIXTURE_HEALTH_CHECKS[step_id]().get("checked")) for step_id in fixture_health_step_ids(requirements)]


def generate_fixture_health_schema(requirements: list[dict[str, object]] | None = None) -> dict[str, object]:
    expected_names = fixture_health_expected_check_names(requirements)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Quality Gate Contract Fixture Health",
        "type": "object",
        "additionalProperties": False,
        "required": ["$schema", "status", "checked", "fixture", "schemas", "requirements", "checks", "errors"],
        "properties": {
            "$schema": {"type": "string", "enum": [str(FIXTURE_HEALTH_SCHEMA_PATH).replace("\\", "/")]},
            "status": {"type": "string", "enum": ["pass", "fail"]},
            "checked": {"type": "string", "enum": ["qualityGateContractFixtureHealth"]},
            "fixture": {"type": "string", "enum": [str(FIXTURE_PATH.relative_to(repo_root())).replace("\\", "/")]},
            "schemas": {
                "type": "array",
                "minItems": 2,
                "uniqueItems": True,
                "items": {
                    "type": "string",
                    "enum": [
                        str(FIXTURE_SCHEMA_PATH).replace("\\", "/"),
                        str(CONTRACT_EVIDENCE_SCHEMA_PATH).replace("\\", "/"),
                    ],
                },
            },
            "requirements": {
                "type": "string",
                "enum": [str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/")],
            },
            "checks": {
                "type": "array",
                "minItems": len(expected_names),
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["name", "status", "command", "errors"],
                    "properties": {
                        "name": {"type": "string", "enum": expected_names},
                        "status": {"type": "string", "enum": ["pass", "fail"]},
                        "command": {"type": "string", "minLength": 1},
                        "errors": {"type": "array", "items": {"type": "string", "minLength": 1}},
                    },
                },
            },
            "errors": {"type": "array", "items": {"type": "string", "minLength": 1}},
        },
    }


def validate_generated_fixture_health_schema(schema: dict[str, object] | None = None) -> list[str]:
    current = schema or fixture_health_schema()
    generated = generate_fixture_health_schema()
    if current != generated:
        return [f"stale generated fixture health schema: {str(FIXTURE_HEALTH_SCHEMA_PATH).replace(chr(92), '/')}"]
    return []


def generate_fixture_health_schema_file(check: bool = False) -> dict[str, object]:
    generated = generate_fixture_health_schema()
    expected = serialized_json(generated)
    path = repo_root() / FIXTURE_HEALTH_SCHEMA_PATH
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    stale = current != expected
    schema_path = str(FIXTURE_HEALTH_SCHEMA_PATH).replace("\\", "/")
    if check:
        return {
            "status": "pass" if not stale else "fail",
            "checked": True,
            "schema": schema_path,
            "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
            "errors": [] if not stale else [f"stale generated fixture health schema: {schema_path}"],
        }
    path.write_text(expected, encoding="utf-8")
    return {
        "status": "pass",
        "checked": False,
        "schema": schema_path,
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "generated": True,
    }


def validate_fixture_health_schema_expectations(
    schema: dict[str, object] | None = None,
    requirements: list[dict[str, object]] | None = None,
) -> list[str]:
    schema = schema or fixture_health_schema()
    expected_names = fixture_health_expected_check_names(requirements)
    checks_schema = schema.get("properties", {}).get("checks", {}) if isinstance(schema.get("properties"), dict) else {}
    item_schema = checks_schema.get("items", {}) if isinstance(checks_schema, dict) else {}
    item_properties = item_schema.get("properties", {}) if isinstance(item_schema.get("properties"), dict) else {}
    name_schema = item_properties.get("name", {}) if isinstance(item_properties.get("name"), dict) else {}
    errors: list[str] = []
    if checks_schema.get("minItems") != len(expected_names):
        errors.append(f"quality gate contract fixture health schema checks.minItems must mirror shared membership count: {len(expected_names)} != {checks_schema.get('minItems')}")
    if name_schema.get("enum") != expected_names:
        errors.append(f"quality gate contract fixture health schema check name enum must mirror shared membership: {expected_names} != {name_schema.get('enum')}")
    errors.extend(validate_generated_fixture_health_schema(schema))
    return errors


def check_fixture_health_schema_expectations() -> dict[str, object]:
    errors = validate_fixture_health_schema_expectations()
    return {
        "status": "pass" if not errors else "fail",
        "checked": "qualityGateContractFixtureHealthSchemaExpectations",
        "schema": str(FIXTURE_HEALTH_SCHEMA_PATH).replace("\\", "/"),
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "errors": errors,
    }


def fixture_health_component_checks() -> list[dict[str, object]]:
    return [FIXTURE_HEALTH_CHECKS[step_id]() for step_id in fixture_health_step_ids()]


def validate_fixture_health(report: dict[str, object]) -> list[str]:
    return check_report_contract.validate_document_schema(
        repo_root(),
        report,
        FIXTURE_HEALTH_SCHEMA_PATH,
        "qualityGateContractFixtureHealth",
    )


def check_fixture_health(checks: list[dict[str, object]] | None = None) -> dict[str, object]:
    component_checks = checks or fixture_health_component_checks()
    errors = validate_fixture_health_membership()
    for error in validate_fixture_health_schema_expectations():
        errors.append(error)
    for check in component_checks:
        if check.get("status") != "pass":
            errors.append(f"{check.get('checked')} status must be pass: {check.get('status')}")
        for error in check.get("errors", []) if isinstance(check.get("errors"), list) else []:
            errors.append(f"{check.get('checked')}: {error}")

    report: dict[str, object] = {
        "$schema": str(FIXTURE_HEALTH_SCHEMA_PATH).replace("\\", "/"),
        "status": "pass" if not errors else "fail",
        "checked": "qualityGateContractFixtureHealth",
        "fixture": str(FIXTURE_PATH.relative_to(repo_root())).replace("\\", "/"),
        "schemas": [
            str(FIXTURE_SCHEMA_PATH).replace("\\", "/"),
            str(CONTRACT_EVIDENCE_SCHEMA_PATH).replace("\\", "/"),
        ],
        "requirements": str(quality_gate_contract_steps.CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "checks": [
            {
                "name": check.get("checked"),
                "status": check.get("status"),
                "command": quality_gate_contract_steps.contract_gate_projected_command(str(check.get("stepId"))),
                "errors": check.get("errors", []),
            }
            for check in component_checks
        ],
        "errors": errors,
    }
    schema_errors = validate_fixture_health(report)
    if schema_errors:
        report["status"] = "fail"
        report["errors"] = [*errors, *schema_errors]
    return report


def phase9_policy_digest_command() -> dict[str, object]:
    block = fixture_block("phase9PolicyDigest")
    return {
        "command": block["command"],
        "status": "pass",
        "stdoutJson": block["stdoutJson"],
    }


def phase9_policy_digest_contract_evidence() -> dict[str, object]:
    block = fixture_block("phase9PolicyDigest")
    evidence = {
        "command": block["projectedCommand"],
        "commandPresent": True,
    }
    evidence.update(block["stdoutJson"])
    return evidence


def schema_ref_inventory_command() -> dict[str, object]:
    block = fixture_block("schemaRefInventory")
    return {
        "command": block["command"],
        "status": "pass",
        "stdoutJson": block["stdoutJson"],
    }


def schema_ref_inventory_contract_evidence() -> dict[str, object]:
    block = fixture_block("schemaRefInventory")
    evidence = {
        "command": block["projectedCommand"],
        "commandPresent": True,
    }
    projected = block["stdoutJson"]
    projected.pop("refs")
    evidence.update(projected)
    return evidence


def contract_evidence() -> dict[str, object]:
    return {
        "phase9PolicyDigest": phase9_policy_digest_contract_evidence(),
        "schemaRefInventory": schema_ref_inventory_contract_evidence(),
        "contractFixtureSchema": contract_fixture_schema_contract_evidence(),
    }


def check_fixture_schema(data: dict[str, object] | None = None) -> dict[str, object]:
    errors = validate_fixture_schema(data)
    return {
        "status": "pass" if not errors else "fail",
        "stepId": "contractFixtureSchema",
        "checked": "qualityGateContractEvidenceFixture",
        "fixture": str(FIXTURE_PATH.relative_to(repo_root())).replace("\\", "/"),
        "schema": str(FIXTURE_SCHEMA_PATH).replace("\\", "/"),
        "errors": errors,
    }


def contract_fixture_schema_command() -> dict[str, object]:
    return {
        "command": ["python", *quality_gate_contract_steps.contract_gate_command_args("contractFixtureSchema")],
        "status": "pass",
        "stdoutJson": check_fixture_schema(),
    }


def contract_fixture_schema_contract_evidence() -> dict[str, object]:
    result = check_fixture_schema()
    return {
        "command": quality_gate_contract_steps.contract_gate_projected_command("contractFixtureSchema"),
        "commandPresent": True,
        "status": "pass",
        "checked": result["checked"],
        "fixture": result["fixture"],
        "schema": result["schema"],
        "errors": result["errors"],
    }


def validate_contract_evidence_helper_schema_parity(
    data: dict[str, object] | None = None,
    evidence: dict[str, object] | None = None,
    schema: dict[str, object] | None = None,
) -> list[str]:
    data = data or fixture_data()
    evidence = evidence or contract_evidence()
    schema = schema or contract_evidence_schema()
    errors = check_report_contract.validate_schema_subset(
        evidence,
        schema,
        "qualityGateContractEvidenceHelpers",
        repo_root(),
        CONTRACT_EVIDENCE_SCHEMA_PATH,
        schema,
    )
    properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
    required = schema.get("required") if isinstance(schema.get("required"), list) else []
    evidence_keys = set(evidence.keys())
    property_keys = set(properties.keys())
    required_keys = set(item for item in required if isinstance(item, str))
    if evidence_keys != required_keys:
        errors.append(f"contract evidence helper keys must match schema required keys: {sorted(required_keys)} != {sorted(evidence_keys)}")
    if property_keys != required_keys:
        errors.append(f"contract evidence schema properties must match required keys: {sorted(required_keys)} != {sorted(property_keys)}")

    expected_commands = expected_contract_evidence_schema_commands(data)
    for key, expected_command in expected_commands.items():
        block = evidence.get(key) if isinstance(evidence.get(key), dict) else {}
        schema_block = properties.get(key) if isinstance(properties.get(key), dict) else {}
        command_schema = schema_block.get("properties", {}).get("command", {}) if isinstance(schema_block.get("properties"), dict) else {}
        enum = command_schema.get("enum") if isinstance(command_schema, dict) else None
        if enum != [expected_command]:
            errors.append(f"contract evidence schema {key}.command enum must be [{expected_command!r}]: {enum}")
        if block.get("command") != expected_command:
            errors.append(f"contract evidence helper {key}.command must be {expected_command}: {block.get('command')}")
        if block.get("commandPresent") is not True:
            errors.append(f"contract evidence helper {key}.commandPresent must be true: {block.get('commandPresent')}")

    phase9 = data.get("phase9PolicyDigest", {}) if isinstance(data.get("phase9PolicyDigest"), dict) else {}
    phase9_stdout = phase9.get("stdoutJson", {}) if isinstance(phase9.get("stdoutJson"), dict) else {}
    phase9_evidence = evidence.get("phase9PolicyDigest", {}) if isinstance(evidence.get("phase9PolicyDigest"), dict) else {}
    for key in ("status", "checked", "rowsDigest", "rowsDigestProvenance", "rows"):
        if phase9_evidence.get(key) != phase9_stdout.get(key):
            errors.append(f"contract evidence helper phase9PolicyDigest.{key} must mirror fixture stdoutJson: {phase9_stdout.get(key)} != {phase9_evidence.get(key)}")

    schema_refs = data.get("schemaRefInventory", {}) if isinstance(data.get("schemaRefInventory"), dict) else {}
    schema_ref_stdout = schema_refs.get("stdoutJson", {}) if isinstance(schema_refs.get("stdoutJson"), dict) else {}
    schema_ref_evidence = evidence.get("schemaRefInventory", {}) if isinstance(evidence.get("schemaRefInventory"), dict) else {}
    for key in ("status", "checked", "schemas", "refCount", "documentation", "errors"):
        if schema_ref_evidence.get(key) != schema_ref_stdout.get(key):
            errors.append(f"contract evidence helper schemaRefInventory.{key} must mirror fixture stdoutJson: {schema_ref_stdout.get(key)} != {schema_ref_evidence.get(key)}")

    fixture_result = check_fixture_schema(data)
    fixture_evidence = evidence.get("contractFixtureSchema", {}) if isinstance(evidence.get("contractFixtureSchema"), dict) else {}
    for key in ("status", "checked", "fixture", "schema", "errors"):
        expected = fixture_result.get(key)
        actual = fixture_evidence.get(key)
        if key == "status":
            expected = "pass"
        if actual != expected:
            errors.append(f"contract evidence helper contractFixtureSchema.{key} must mirror fixture schema check: {expected} != {actual}")
    return errors


def check_contract_evidence_helper_schema_parity() -> dict[str, object]:
    errors = validate_contract_evidence_helper_schema_parity()
    return {
        "status": "pass" if not errors else "fail",
        "stepId": "contractEvidenceHelperSchemaParity",
        "checked": "qualityGateContractEvidenceHelperSchemaParity",
        "fixture": str(FIXTURE_PATH.relative_to(repo_root())).replace("\\", "/"),
        "schema": str(CONTRACT_EVIDENCE_SCHEMA_PATH).replace("\\", "/"),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="validate the shared quality gate contract-evidence fixture")
    parser.add_argument("--check-fixture-commands", action="store_true", help="validate fixture command projections against shared contract-step data")
    parser.add_argument("--check-fixture-schema-commands", action="store_true", help="validate fixture schema command enums against shared contract-step data")
    parser.add_argument("--check-health", action="store_true", help="validate aggregate quality gate contract fixture health")
    parser.add_argument("--check-health-schema", action="store_true", help="validate aggregate fixture health schema expectations against shared data")
    parser.add_argument("--generate-health-schema", action="store_true", help="generate aggregate fixture health schema from shared data")
    parser.add_argument("--check-generated", action="store_true", help="check generated output without writing")
    parser.add_argument("--check-parity", action="store_true", help="validate fixture/helper/schema parity for quality gate contract evidence")
    parser.add_argument("--check-schema-commands", action="store_true", help="validate quality gate contract evidence schema command enums")
    args = parser.parse_args()
    if args.generate_health_schema:
        result = generate_fixture_health_schema_file(check=args.check_generated)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_health_schema:
        result = check_fixture_health_schema_expectations()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_health:
        result = check_fixture_health()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_fixture_schema_commands:
        result = check_fixture_schema_commands()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_fixture_commands:
        result = check_fixture_commands()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_schema_commands:
        result = check_contract_evidence_schema_commands()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check_parity:
        result = check_contract_evidence_helper_schema_parity()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.check:
        result = check_fixture_schema()
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
