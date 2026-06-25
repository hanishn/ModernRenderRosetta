#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import quality_gate
import generate_quality_gate_inventory_audit


REQUIRED_SCENARIO_MARKDOWN_SECTIONS = (
    "## Provenance",
    "## Log Contract",
    "## Evidence Index",
)

REQUIRED_BATCH_MARKDOWN_SECTIONS = (
    "## Scenarios",
    "## Visual Artifact Gallery",
)

GOLDEN_CONTEXT_REQUIREMENTS = {
    "headless-textured-cubes": ("device", "memory", "screenshot"),
    "visible-textured-cubes-smoke": ("device", "memory", "screenshot", "swapchain", "swapchainCapabilities"),
}

QUALITY_GATE_REPORT_SCHEMA = Path("schemas") / "qa" / "quality-gate-report.schema.json"
QUALITY_GATE_MANIFEST_SCHEMA = Path("schemas") / "qa" / "quality-gate-run-manifest.schema.json"
QUALITY_GATE_INVENTORY_AUDIT_SCHEMA = Path("schemas") / "qa" / "quality-gate-inventory-family-audit.schema.json"
QUALITY_GATE_ARTIFACT_SCHEMA_PATHS = (
    QUALITY_GATE_REPORT_SCHEMA,
    QUALITY_GATE_MANIFEST_SCHEMA,
    QUALITY_GATE_INVENTORY_AUDIT_SCHEMA,
)
SCHEMA_REF_SUBSET_DOC = Path("docs") / "qa" / "schema-ref-subset.md"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_report_path(root: Path, path: Path) -> Path:
    return path if path.is_absolute() else root / path


def load_schema(root: Path, relative_path: Path) -> dict[str, Any]:
    schema = json.loads((root / relative_path).read_text(encoding="utf-8"))
    if not isinstance(schema, dict):
        raise ValueError(f"{relative_path} must contain a JSON object schema")
    return schema


def _matches_json_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "number":
        return (isinstance(value, int) or isinstance(value, float)) and not isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "boolean":
        return isinstance(value, bool)
    return True


def resolve_schema_ref(root: Path, base_schema_path: Path, root_schema: dict[str, Any], schema: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], Path]:
    ref = schema.get("$ref")
    if not isinstance(ref, str):
        return schema, root_schema, base_schema_path
    ref_path, _, fragment = ref.partition("#")
    target_schema = root_schema
    target_path = base_schema_path
    if ref_path:
        target_path = base_schema_path.parent / ref_path
        if not (root / target_path).is_file():
            raise ValueError(f"{base_schema_path} $ref target is missing: {ref}")
        target_schema = load_schema(root, target_path)
    target: Any = target_schema
    if fragment:
        if not fragment.startswith("/"):
            raise ValueError(f"{base_schema_path} $ref fragment must be a JSON pointer: {ref}")
        parts = fragment.removeprefix("/").split("/")
        for part in parts:
            if isinstance(target, dict):
                target = target.get(part)
            else:
                target = None
            if target is None:
                raise ValueError(f"{base_schema_path} $ref fragment was not found: {ref}")
    if not isinstance(target, dict):
        raise ValueError(f"{base_schema_path} $ref target must resolve to a JSON object schema: {ref}")
    return target, target_schema, target_path


def iter_schema_refs(schema: Any, pointer: str = "#") -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    if isinstance(schema, dict):
        ref = schema.get("$ref")
        if isinstance(ref, str):
            refs.append((pointer, ref))
        for key, value in schema.items():
            if key == "$ref":
                continue
            refs.extend(iter_schema_refs(value, f"{pointer}/{key}"))
    elif isinstance(schema, list):
        for index, value in enumerate(schema):
            refs.extend(iter_schema_refs(value, f"{pointer}/{index}"))
    return refs


def validate_schema_ref_subset(root: Path, base_schema_path: Path, ref: str) -> list[str]:
    errors: list[str] = []
    if not ref:
        return [f"{base_schema_path} has empty $ref"]
    ref_path, _, fragment = ref.partition("#")
    if "://" in ref:
        errors.append(f"{base_schema_path} $ref must be local, not remote: {ref}")
    if ref_path:
        candidate = Path(ref_path)
        if candidate.is_absolute() or ref_path.startswith(("/", "\\")):
            errors.append(f"{base_schema_path} $ref must be relative: {ref}")
        if any(part == ".." for part in candidate.parts):
            errors.append(f"{base_schema_path} $ref must not leave the schema directory: {ref}")
        if candidate.name != ref_path:
            errors.append(f"{base_schema_path} $ref must target a sibling schema by file name: {ref}")
        target_path = base_schema_path.parent / candidate
        if not (root / target_path).is_file():
            errors.append(f"{base_schema_path} $ref target is missing: {ref}")
    if fragment and not fragment.startswith("/"):
        errors.append(f"{base_schema_path} $ref fragment must be a JSON pointer: {ref}")
    return errors


def check_schema_ref_inventory(root: Path | None = None, schema_paths: tuple[Path, ...] = QUALITY_GATE_ARTIFACT_SCHEMA_PATHS) -> dict[str, Any]:
    root = root or repo_root()
    errors: list[str] = []
    refs: list[dict[str, str]] = []
    for schema_path in schema_paths:
        try:
            schema = load_schema(root, schema_path)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            errors.append(f"{schema_path} could not be loaded: {error}")
            continue
        for pointer, ref in iter_schema_refs(schema):
            refs.append({"schema": str(schema_path).replace("\\", "/"), "pointer": pointer, "ref": ref})
            errors.extend(f"{pointer}: {error}" for error in validate_schema_ref_subset(root, schema_path, ref))
    doc_path = root / SCHEMA_REF_SUBSET_DOC
    if not doc_path.is_file():
        errors.append(f"missing schema ref subset documentation: {SCHEMA_REF_SUBSET_DOC}")
    return {
        "status": "pass" if not errors else "fail",
        "checked": "schemaRefs",
        "schemas": [str(path).replace("\\", "/") for path in schema_paths],
        "refs": refs,
        "refCount": len(refs),
        "documentation": str(SCHEMA_REF_SUBSET_DOC).replace("\\", "/"),
        "errors": errors,
    }


def validate_schema_subset(
    value: Any,
    schema: dict[str, Any],
    label: str,
    root: Path,
    base_schema_path: Path,
    root_schema: dict[str, Any],
) -> list[str]:
    try:
        schema, root_schema, base_schema_path = resolve_schema_ref(root, base_schema_path, root_schema, schema)
    except ValueError as error:
        return [f"{label} schema ref error: {error}"]
    errors: list[str] = []
    expected_type = schema.get("type")
    if isinstance(expected_type, str) and not _matches_json_type(value, expected_type):
        return [f"{label} must be {expected_type}"]
    enum = schema.get("enum")
    if isinstance(enum, list) and value not in enum:
        errors.append(f"{label} must be one of {enum}: {value}")
    min_length = schema.get("minLength")
    if isinstance(min_length, int) and isinstance(value, str) and len(value) < min_length:
        errors.append(f"{label} length must be at least {min_length}")
    min_items = schema.get("minItems")
    if isinstance(min_items, int) and isinstance(value, list) and len(value) < min_items:
        errors.append(f"{label} item count must be at least {min_items}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if isinstance(required, list):
            for key in required:
                if key not in value:
                    errors.append(f"{label} missing required property {key}")
        if schema.get("additionalProperties") is False and isinstance(properties, dict):
            for key in value:
                if key not in properties:
                    errors.append(f"{label} has unknown property {key}")
        if isinstance(properties, dict):
            for key, child_schema in properties.items():
                if key in value and isinstance(child_schema, dict):
                    errors.extend(validate_schema_subset(value[key], child_schema, f"{label}.{key}", root, base_schema_path, root_schema))
    if isinstance(value, list):
        items_schema = schema.get("items")
        if isinstance(items_schema, dict):
            for index, item in enumerate(value):
                errors.extend(validate_schema_subset(item, items_schema, f"{label}[{index}]", root, base_schema_path, root_schema))
    return errors


def validate_document_schema(root: Path, document: dict[str, Any], schema_path: Path, label: str) -> list[str]:
    schema = load_schema(root, schema_path)
    errors = validate_schema_subset(document, schema, label, root, schema_path, schema)
    expected_schema = str(schema_path).replace("\\", "/")
    if document.get("$schema") != expected_schema:
        errors.append(f"{label}.$schema must be {expected_schema}: {document.get('$schema')}")
    return errors


def expected_quality_gate_validation_command(root: Path, report_path: Path, manifest_path: Path) -> list[str]:
    return [
        "python",
        "tools/check_report_contract.py",
        "--quality-gate-report",
        quality_gate.repo_relative(root, report_path),
        "--quality-gate-manifest",
        quality_gate.repo_relative(root, manifest_path),
    ]


def check_artifact_validation_command(root: Path, report: dict[str, Any], report_path: Path, manifest_path: Path) -> list[str]:
    actual = report.get("artifactValidation", {}).get("command")
    expected = expected_quality_gate_validation_command(root, report_path, manifest_path)
    if actual != expected:
        return [f"quality gate artifactValidation.command must be {expected}: {actual}"]
    return []


def check_artifact_validation_status(report: dict[str, Any], manifest_contract_errors: list[str]) -> list[str]:
    errors: list[str] = []
    artifact_validation = report.get("artifactValidation", {})
    expected_status = "pass" if report.get("status") == "pass" and not manifest_contract_errors else "fail"
    if report.get("status") == "planned":
        expected_status = "planned"
    actual_status = artifact_validation.get("status") if isinstance(artifact_validation, dict) else None
    if actual_status != expected_status:
        errors.append(f"quality gate artifactValidation.status must be {expected_status}: {actual_status}")
    manifest_contract = artifact_validation.get("runManifestContract") if isinstance(artifact_validation, dict) else None
    if not isinstance(manifest_contract, dict):
        return errors
    expected_contract_status = "pass" if not manifest_contract_errors else "fail"
    if manifest_contract.get("status") != expected_contract_status:
        errors.append(f"quality gate artifactValidation.runManifestContract.status must be {expected_contract_status}: {manifest_contract.get('status')}")
    if manifest_contract.get("errors") != manifest_contract_errors:
        errors.append(f"quality gate artifactValidation.runManifestContract.errors must be {manifest_contract_errors}: {manifest_contract.get('errors')}")
    return errors


def check_text_sections(path: Path, sections: tuple[str, ...]) -> list[str]:
    if not path.exists():
        return [f"missing markdown report: {path}"]
    text = path.read_text(encoding="utf-8", errors="replace")
    return [f"{path} missing section {section}" for section in sections if section not in text]


def require_context_count(report: dict[str, Any], context_name: str, path: Path) -> list[str]:
    count = report.get("logContract", {}).get("contextCounts", {}).get(context_name, 0)
    return [] if isinstance(count, int) and count > 0 else [f"{path} missing positive context count for {context_name}"]


def check_scenario_report(path: Path, scenario_name: str = "") -> list[str]:
    errors: list[str] = []
    markdown_path = path.with_suffix(".md")
    errors.extend(check_text_sections(markdown_path, REQUIRED_SCENARIO_MARKDOWN_SECTIONS))
    if not path.exists():
        return errors + [f"missing scenario JSON report: {path}"]
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("status") != "pass":
        errors.append(f"{path} status is not pass: {report.get('status')}")
    if report.get("verifierArtifacts", {}).get("screenshot"):
        errors.extend(check_text_sections(markdown_path, ("## Render Evidence",)))
    for context_name in GOLDEN_CONTEXT_REQUIREMENTS.get(scenario_name, ()):
        errors.extend(require_context_count(report, context_name, path))
    return errors


def check_batch_report(batch_json_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    if not batch_json_path.exists():
        return {"status": "fail", "errors": [f"missing batch report: {batch_json_path}"], "scenariosChecked": 0}
    batch = json.loads(batch_json_path.read_text(encoding="utf-8"))
    if batch.get("status") != "pass":
        errors.append(f"{batch_json_path} status is not pass: {batch.get('status')}")
    markdown_path = Path(batch.get("artifacts", {}).get("markdownReport", batch_json_path.with_suffix(".md")))
    errors.extend(check_text_sections(markdown_path, REQUIRED_BATCH_MARKDOWN_SECTIONS))
    scenarios = batch.get("scenarios", [])
    if not scenarios:
        errors.append(f"{batch_json_path} has no scenarios")
    for scenario in scenarios:
        scenario_report = Path(str(scenario.get("jsonReport", "")))
        errors.extend(check_scenario_report(scenario_report, str(scenario.get("scenario", ""))))
    return {
        "status": "pass" if not errors else "fail",
        "batchReport": str(batch_json_path),
        "scenariosChecked": len(scenarios),
        "errors": errors,
    }


def check_manifest_artifact_hashes(root: Path, manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    artifacts = manifest.get("artifacts")
    hashes = manifest.get("hashes")
    if not isinstance(artifacts, list):
        return ["quality gate manifest artifacts must be a list"]
    if not isinstance(hashes, dict):
        return ["quality gate manifest hashes must be an object"]
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            errors.append("quality gate manifest artifact entry must be an object")
            continue
        artifact_path = artifact.get("path")
        if not isinstance(artifact_path, str) or not artifact_path:
            errors.append("quality gate manifest artifact is missing path")
            continue
        resolved = resolve_report_path(root, Path(artifact_path))
        if not resolved.exists():
            errors.append(f"quality gate manifest artifact is missing on disk: {artifact_path}")
            continue
        expected_hash = artifact.get("sha256")
        indexed_hash = hashes.get(artifact_path)
        actual_hash = _sha256(resolved)
        if not expected_hash:
            errors.append(f"quality gate manifest artifact is missing sha256: {artifact_path}")
        elif expected_hash != actual_hash:
            errors.append(f"quality gate manifest artifact sha256 mismatch: {artifact_path}")
        if indexed_hash != actual_hash:
            errors.append(f"quality gate manifest hash index mismatch: {artifact_path}")
    return errors


def check_manifest_summary(manifest: dict[str, Any]) -> list[str]:
    commands = manifest.get("commands")
    summary = manifest.get("summary")
    if not isinstance(commands, list) or not isinstance(summary, dict):
        return []
    errors: list[str] = []
    expected_steps = len(commands)
    if summary.get("steps") != expected_steps:
        errors.append(f"quality gate manifest summary.steps must be {expected_steps}: {summary.get('steps')}")
    expected_failed = [command.get("name") for command in commands if isinstance(command, dict) and command.get("status") == "fail"]
    if summary.get("failedSteps") != expected_failed:
        errors.append(f"quality gate manifest summary.failedSteps must be {expected_failed}: {summary.get('failedSteps')}")
    return errors


def check_quality_gate_contract_evidence_parity(report: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    report_evidence = report.get("contractEvidence")
    manifest_evidence = manifest.get("contractEvidence")
    if report_evidence != manifest_evidence:
        return [f"quality gate report contractEvidence must match run manifest contractEvidence: {report_evidence} != {manifest_evidence}"]
    return []


def check_inventory_family_audit(root: Path, report: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    artifacts = report.get("artifacts")
    if not isinstance(artifacts, dict):
        return ["quality gate report artifacts must be an object"]
    audit_value = artifacts.get("inventoryAudit")
    if not isinstance(audit_value, str) or not audit_value:
        return ["quality gate report artifacts.inventoryAudit is required"]
    audit_path = resolve_report_path(root, Path(audit_value))
    if not audit_path.exists():
        return [f"missing quality gate inventory-family audit: {audit_path}"]
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    errors = validate_document_schema(root, audit, QUALITY_GATE_INVENTORY_AUDIT_SCHEMA, "qualityGateInventoryFamilyAudit")
    errors.extend(generate_quality_gate_inventory_audit.validate_audit(audit))
    manifest_artifacts = manifest.get("artifacts")
    manifest_paths = [artifact.get("path") for artifact in manifest_artifacts if isinstance(artifact, dict)] if isinstance(manifest_artifacts, list) else []
    audit_manifest_path = quality_gate.repo_relative(root, audit_path)
    if audit_manifest_path not in manifest_paths and str(audit_path) not in manifest_paths:
        errors.append(f"quality gate inventory-family audit must be listed in run manifest artifacts: {audit_manifest_path}")
    return errors


def check_quality_gate_artifacts(report_json_path: Path, manifest_json_path: Path | None = None) -> dict[str, Any]:
    root = repo_root()
    report_path = resolve_report_path(root, report_json_path)
    errors: list[str] = []
    if not report_path.exists():
        return {"status": "fail", "errors": [f"missing quality gate report: {report_path}"]}

    report = json.loads(report_path.read_text(encoding="utf-8"))
    errors.extend(validate_document_schema(root, report, QUALITY_GATE_REPORT_SCHEMA, "qualityGateReport"))
    if report.get("status") != "pass":
        errors.append(f"{report_path} status is not pass: {report.get('status')}")
    if report.get("runManifestContractErrors"):
        errors.append(f"{report_path} contains runManifestContractErrors")

    manifest_path = manifest_json_path
    if manifest_path is None:
        manifest_value = report.get("artifacts", {}).get("runManifest")
        manifest_path = Path(manifest_value) if manifest_value else Path("build") / "qa" / "quality-gate-run-manifest.json"
    manifest_path = resolve_report_path(root, manifest_path)
    errors.extend(check_artifact_validation_command(root, report, report_path, manifest_path))
    if not manifest_path.exists():
        errors.append(f"missing quality gate run manifest: {manifest_path}")
        return {
            "status": "fail",
            "qualityGateReport": str(report_path),
            "runManifest": str(manifest_path),
            "errors": errors,
        }

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors.extend(validate_document_schema(root, manifest, QUALITY_GATE_MANIFEST_SCHEMA, "runManifest"))
    if manifest.get("status") != "pass":
        errors.append(f"{manifest_path} status is not pass: {manifest.get('status')}")
    manifest_contract_errors = quality_gate.validate_run_manifest_contract(manifest)
    errors.extend(manifest_contract_errors)
    errors.extend(check_artifact_validation_status(report, manifest_contract_errors))
    errors.extend(check_manifest_artifact_hashes(root, manifest))
    errors.extend(check_manifest_summary(manifest))
    errors.extend(check_quality_gate_contract_evidence_parity(report, manifest))
    errors.extend(check_inventory_family_audit(root, report, manifest))

    report_steps = report.get("steps")
    manifest_commands = manifest.get("commands")
    if isinstance(report_steps, list) and isinstance(manifest_commands, list) and len(report_steps) != len(manifest_commands):
        errors.append(f"quality gate report step count does not match manifest command count: {len(report_steps)} != {len(manifest_commands)}")

    return {
        "status": "pass" if not errors else "fail",
        "qualityGateReport": str(report_path),
        "runManifest": str(manifest_path),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-report", type=Path, default=Path("build") / "scenario-runs" / "scenario-batch-report.json")
    parser.add_argument("--quality-gate-report", type=Path)
    parser.add_argument("--quality-gate-manifest", type=Path)
    parser.add_argument("--check-schema-refs", action="store_true")
    args = parser.parse_args()
    root = repo_root()
    if args.check_schema_refs:
        result = check_schema_ref_inventory(root)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    if args.quality_gate_report:
        result = check_quality_gate_artifacts(args.quality_gate_report, args.quality_gate_manifest)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "pass" else 1
    batch_report = args.batch_report if args.batch_report.is_absolute() else root / args.batch_report
    result = check_batch_report(batch_report)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
