#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_measurement_ingestion_contract import (
        OUTPUT as GENERATED_CONTRACT,
        generated_ingestion_contracts,
    )
    from tools.render_graph.generate_async_measurement_ingestion_report import (
        OUTPUT as INGESTION_REPORT,
        REPORT_SCHEMA_REF,
        build_report,
        sha256_file,
        validate_report,
    )
    from tools.render_graph.generate_async_measurement_truth_table_patch import (
        OUTPUT as TRUTH_TABLE_PATCH,
        PATCH_SCHEMA_REF,
        build_patch_preview,
        validate_patch_preview,
    )
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_measurement_ingestion_contract import OUTPUT as GENERATED_CONTRACT
    from .generate_async_measurement_ingestion_contract import generated_ingestion_contracts
    from .generate_async_measurement_ingestion_report import (
        OUTPUT as INGESTION_REPORT,
        REPORT_SCHEMA_REF,
        build_report,
        sha256_file,
        validate_report,
    )
    from .generate_async_measurement_truth_table_patch import (
        OUTPUT as TRUTH_TABLE_PATCH,
        PATCH_SCHEMA_REF,
        build_patch_preview,
        validate_patch_preview,
    )
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "build" / "async-measurement-ingestion" / "artifact-manifest.json"
MANIFEST_SCHEMA_PATH = Path("schemas") / "render-graph" / "async-measurement-ingestion-artifact-manifest.schema.json"
MANIFEST_SCHEMA_REF = repo_relative(ROOT / MANIFEST_SCHEMA_PATH)


def json_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, indent=2) + "\n").encode("utf-8")


def sha256_json(value: dict[str, Any]) -> str:
    return hashlib.sha256(json_bytes(value)).hexdigest()


def build_artifact_manifest(report: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    source_truth_table = report["sourceTruthTable"]
    source_truth_table_sha256 = report["sourceTruthTableSha256"]
    artifacts = [
        {
            "kind": "ingestion-report",
            "path": report["ingestionReport"],
            "sha256": sha256_json(report),
            "schema": REPORT_SCHEMA_REF,
            "sourceTruthTable": report["sourceTruthTable"],
            "sourceTruthTableSha256": report["sourceTruthTableSha256"],
            "authority": report["authority"],
            "writeDecision": "denied",
        },
        {
            "kind": "truth-table-patch-preview",
            "path": patch["candidateTruthTablePatch"],
            "sha256": sha256_json(patch),
            "schema": PATCH_SCHEMA_REF,
            "sourceTruthTable": patch["sourceTruthTable"],
            "sourceTruthTableSha256": patch["sourceTruthTableSha256"],
            "authority": patch["authority"],
            "writeDecision": patch["writeDecision"],
        },
    ]
    return {
        "$schema": MANIFEST_SCHEMA_REF,
        "graph": report["graph"],
        "mode": "dry-run",
        "authority": "non-authoritative-manifest",
        "artifactKind": "async-measurement-ingestion-artifact-manifest",
        "generatedBy": "tools/render_graph/generate_async_measurement_ingestion_artifact_manifest.py",
        "sourceContract": report["sourceContract"],
        "sourceGeneratedContract": repo_relative(GENERATED_CONTRACT),
        "sourceTruthTable": source_truth_table,
        "sourceTruthTableSha256": source_truth_table_sha256,
        "artifacts": artifacts,
        "artifactCount": len(artifacts),
        "allArtifactsShareSourceTruthTable": all(
            artifact["sourceTruthTable"] == source_truth_table
            and artifact["sourceTruthTableSha256"] == source_truth_table_sha256
            for artifact in artifacts
        ),
        "truthTableMutationAllowed": False,
        "writeDecision": "denied",
    }


def validate_artifact_manifest(manifest: dict[str, Any], report: dict[str, Any], patch: dict[str, Any], output_path: Path) -> list[str]:
    errors = validate_schema_subset(manifest, load_json(ROOT / MANIFEST_SCHEMA_PATH), "asyncMeasurementIngestionArtifactManifest")
    if manifest.get("$schema") != MANIFEST_SCHEMA_REF:
        errors.append(f"asyncMeasurementIngestionArtifactManifest.$schema must be {MANIFEST_SCHEMA_REF}: {manifest.get('$schema')}")
    if repo_relative(output_path) in {report["ingestionReport"], patch["candidateTruthTablePatch"]}:
        errors.append("asyncMeasurementIngestionArtifactManifest output must not overwrite report or patch artifacts")
    if manifest.get("mode") != "dry-run":
        errors.append("asyncMeasurementIngestionArtifactManifest.mode must be dry-run")
    if manifest.get("authority") != "non-authoritative-manifest":
        errors.append("asyncMeasurementIngestionArtifactManifest.authority must be non-authoritative-manifest")
    if manifest.get("artifactKind") != "async-measurement-ingestion-artifact-manifest":
        errors.append("asyncMeasurementIngestionArtifactManifest.artifactKind must be async-measurement-ingestion-artifact-manifest")
    if manifest.get("sourceGeneratedContract") != repo_relative(GENERATED_CONTRACT):
        errors.append("asyncMeasurementIngestionArtifactManifest.sourceGeneratedContract must match generated ingestion contract")
    if manifest.get("sourceTruthTable") != report["sourceTruthTable"]:
        errors.append("asyncMeasurementIngestionArtifactManifest.sourceTruthTable must match report")
    if manifest.get("sourceTruthTableSha256") != report["sourceTruthTableSha256"]:
        errors.append("asyncMeasurementIngestionArtifactManifest.sourceTruthTableSha256 must match report")
    if manifest.get("sourceTruthTableSha256") != patch["sourceTruthTableSha256"]:
        errors.append("asyncMeasurementIngestionArtifactManifest.sourceTruthTableSha256 must match patch")
    if manifest.get("sourceTruthTableSha256") != sha256_file(ROOT / report["sourceTruthTable"]):
        errors.append("asyncMeasurementIngestionArtifactManifest.sourceTruthTableSha256 must match source truth table")
    if manifest.get("artifactCount") != 2:
        errors.append("asyncMeasurementIngestionArtifactManifest.artifactCount must be 2")
    if manifest.get("allArtifactsShareSourceTruthTable") is not True:
        errors.append("asyncMeasurementIngestionArtifactManifest.allArtifactsShareSourceTruthTable must be true")
    if manifest.get("truthTableMutationAllowed") is not False:
        errors.append("asyncMeasurementIngestionArtifactManifest.truthTableMutationAllowed must be false")
    if manifest.get("writeDecision") != "denied":
        errors.append("asyncMeasurementIngestionArtifactManifest.writeDecision must be denied")
    expected = {
        "ingestion-report": {
            "path": report["ingestionReport"],
            "sha256": sha256_json(report),
            "schema": REPORT_SCHEMA_REF,
            "sourceTruthTable": report["sourceTruthTable"],
            "sourceTruthTableSha256": report["sourceTruthTableSha256"],
            "authority": report["authority"],
            "writeDecision": "denied",
        },
        "truth-table-patch-preview": {
            "path": patch["candidateTruthTablePatch"],
            "sha256": sha256_json(patch),
            "schema": PATCH_SCHEMA_REF,
            "sourceTruthTable": patch["sourceTruthTable"],
            "sourceTruthTableSha256": patch["sourceTruthTableSha256"],
            "authority": patch["authority"],
            "writeDecision": patch["writeDecision"],
        },
    }
    artifacts = manifest.get("artifacts", [])
    if not isinstance(artifacts, list):
        return errors
    kinds = [artifact.get("kind") for artifact in artifacts if isinstance(artifact, dict)]
    if sorted(kinds) != sorted(expected):
        errors.append(f"asyncMeasurementIngestionArtifactManifest.artifacts must contain {sorted(expected)} exactly: {kinds}")
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            continue
        kind = artifact.get("kind")
        if kind not in expected:
            continue
        for field, expected_value in expected[kind].items():
            if artifact.get(field) != expected_value:
                errors.append(f"asyncMeasurementIngestionArtifactManifest.{kind}.{field} must match generated artifact")
    return errors


def write_output(path: Path, content: str, check: bool) -> list[str]:
    if check:
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            return [repo_relative(path)]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    output_path = args.output if args.output.is_absolute() else ROOT / args.output
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        contract = generated_ingestion_contracts(data)["bootstrap-render-graph"]
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    report = build_report(contract, INGESTION_REPORT)
    report_errors = validate_report(report, contract, INGESTION_REPORT)
    if report_errors:
        print(json.dumps({"status": "fail", "errors": report_errors}, indent=2))
        return 1
    patch = build_patch_preview(report, TRUTH_TABLE_PATCH)
    patch_errors = validate_patch_preview(patch, report, TRUTH_TABLE_PATCH)
    if patch_errors:
        print(json.dumps({"status": "fail", "errors": patch_errors}, indent=2))
        return 1
    manifest = build_artifact_manifest(report, patch)
    manifest_errors = validate_artifact_manifest(manifest, report, patch, output_path)
    if manifest_errors:
        print(json.dumps({"status": "fail", "errors": manifest_errors}, indent=2))
        return 1
    content = json.dumps(manifest, indent=2) + "\n"
    stale = write_output(output_path, content, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "manifest": repo_relative(output_path),
        "artifactCount": manifest["artifactCount"],
        "allArtifactsShareSourceTruthTable": manifest["allArtifactsShareSourceTruthTable"],
        "truthTableMutationAllowed": manifest["truthTableMutationAllowed"],
        "writeDecision": manifest["writeDecision"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
