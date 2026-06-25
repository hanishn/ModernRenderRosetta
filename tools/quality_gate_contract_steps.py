from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

CONTRACT_GATE_STEP_REQUIREMENTS_PATH = Path("data") / "qa" / "quality-gate-contract-step-requirements.json"
CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH = Path("schemas") / "qa" / "quality-gate-contract-step-requirements.schema.json"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_contract_gate_step_requirements(root: Path | None = None) -> list[dict[str, Any]]:
    base = root or repo_root()
    data = json.loads((base / CONTRACT_GATE_STEP_REQUIREMENTS_PATH).read_text(encoding="utf-8"))
    requirements = data.get("requirements")
    if not isinstance(requirements, list):
        raise ValueError(f"{CONTRACT_GATE_STEP_REQUIREMENTS_PATH} requirements must be a list")
    return sorted(requirements, key=lambda requirement: requirement["order"])


def load_contract_gate_step_requirements_document(root: Path | None = None) -> dict[str, Any]:
    base = root or repo_root()
    return json.loads((base / CONTRACT_GATE_STEP_REQUIREMENTS_PATH).read_text(encoding="utf-8"))


def load_contract_gate_step_requirements_schema(root: Path | None = None) -> dict[str, Any]:
    base = root or repo_root()
    return json.loads((base / CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH).read_text(encoding="utf-8"))


def contract_gate_step_requirement(step_id: str, root: Path | None = None) -> dict[str, Any]:
    for requirement in load_contract_gate_step_requirements(root):
        if requirement.get("id") == step_id:
            return requirement
    raise KeyError(f"{CONTRACT_GATE_STEP_REQUIREMENTS_PATH} missing requirement {step_id}")


def contract_gate_command_args(step_id: str, root: Path | None = None) -> list[str]:
    command = contract_gate_step_requirement(step_id, root).get("command")
    if not isinstance(command, list) or not all(isinstance(arg, str) for arg in command):
        raise ValueError(f"{CONTRACT_GATE_STEP_REQUIREMENTS_PATH} {step_id}.command must be a string array")
    return command


def contract_gate_projected_command(step_id: str, root: Path | None = None) -> str:
    command = contract_gate_step_requirement(step_id, root).get("projectedCommand")
    if not isinstance(command, str):
        raise ValueError(f"{CONTRACT_GATE_STEP_REQUIREMENTS_PATH} {step_id}.projectedCommand must be a string")
    return command


def validate_contract_gate_step_requirements(requirements: list[dict[str, Any]] | None = None) -> list[str]:
    rows = requirements or load_contract_gate_step_requirements()
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_orders: set[int] = set()
    for row in rows:
        step_id = row.get("id")
        order = row.get("order")
        command = row.get("command")
        projected = row.get("projectedCommand")
        included_in_fixture_health = row.get("includedInFixtureHealth")
        if step_id in seen_ids:
            errors.append(f"contract gate step requirement id must be unique: {step_id}")
        if isinstance(step_id, str):
            seen_ids.add(step_id)
        if order in seen_orders:
            errors.append(f"contract gate step requirement order must be unique: {order}")
        if isinstance(order, int):
            seen_orders.add(order)
        if isinstance(command, list) and all(isinstance(arg, str) for arg in command):
            expected_projected = " ".join(command)
            if projected != expected_projected:
                errors.append(f"contract gate step requirement {step_id}.projectedCommand must match command: {projected} != {expected_projected}")
        else:
            errors.append(f"contract gate step requirement {step_id}.command must be a string array")
        if not isinstance(included_in_fixture_health, bool):
            errors.append(f"contract gate step requirement {step_id}.includedInFixtureHealth must be a boolean")
        if step_id == "contractFixtureHealth" and included_in_fixture_health is not False:
            errors.append("contract gate step requirement contractFixtureHealth.includedInFixtureHealth must be false")
    return errors


def serialized_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2) + "\n"


def contract_gate_step_ids(requirements: list[dict[str, Any]] | None = None) -> list[str]:
    rows = requirements or load_contract_gate_step_requirements()
    return [str(row["id"]) for row in rows]


def generate_contract_gate_step_requirements_schema(requirements: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    step_ids = contract_gate_step_ids(requirements)
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Quality Gate Contract Step Requirements",
        "type": "object",
        "additionalProperties": False,
        "required": ["$schema", "requirements"],
        "properties": {
            "$schema": {
                "type": "string",
                "enum": [str(CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH).replace("\\", "/")],
            },
            "requirements": {
                "type": "array",
                "minItems": len(step_ids),
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "id",
                        "command",
                        "projectedCommand",
                        "order",
                        "requiredInQualityGate",
                        "publishesContractEvidence",
                        "includedInFixtureHealth",
                        "purpose",
                    ],
                    "properties": {
                        "id": {"type": "string", "enum": step_ids},
                        "command": {
                            "type": "array",
                            "minItems": 1,
                            "items": {"type": "string", "minLength": 1},
                        },
                        "projectedCommand": {"type": "string", "minLength": 1},
                        "order": {"type": "integer", "minimum": 1},
                        "requiredInQualityGate": {"type": "boolean"},
                        "publishesContractEvidence": {"type": "boolean"},
                        "includedInFixtureHealth": {"type": "boolean"},
                        "purpose": {"type": "string", "minLength": 1},
                    },
                },
            },
        },
    }


def validate_generated_contract_gate_step_requirements_schema(schema: dict[str, Any] | None = None) -> list[str]:
    current = schema or load_contract_gate_step_requirements_schema()
    generated = generate_contract_gate_step_requirements_schema()
    if current != generated:
        return [f"stale generated contract gate step requirements schema: {str(CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH).replace(chr(92), '/')}"]
    return []


def generate_contract_gate_step_requirements_schema_file(check: bool = False) -> dict[str, Any]:
    generated = generate_contract_gate_step_requirements_schema()
    expected = serialized_json(generated)
    schema_path = str(CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH).replace("\\", "/")
    path = repo_root() / CONTRACT_GATE_STEP_REQUIREMENTS_SCHEMA_PATH
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    stale = current != expected
    if check:
        return {
            "status": "pass" if not stale else "fail",
            "checked": True,
            "schema": schema_path,
            "requirements": str(CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
            "errors": [] if not stale else [f"stale generated contract gate step requirements schema: {schema_path}"],
        }
    path.write_text(expected, encoding="utf-8")
    return {
        "status": "pass",
        "checked": False,
        "schema": schema_path,
        "requirements": str(CONTRACT_GATE_STEP_REQUIREMENTS_PATH).replace("\\", "/"),
        "generated": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate-schema", action="store_true", help="generate the contract-step requirements schema from shared data")
    parser.add_argument("--check-generated", action="store_true", help="check generated output without writing")
    args = parser.parse_args()
    if args.generate_schema:
        result = generate_contract_gate_step_requirements_schema_file(check=args.check_generated)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
