#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, load_json, repo_relative


DEFAULT_MANIFEST = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-sample-manifest.json"
DEFAULT_CONTRACT = ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json"
DEFAULT_SAMPLES = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-timing-sample-manifest.schema.json"
SCHEMA_REF = "../../" + repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def is_repo_relative_path(value: Any) -> bool:
    return isinstance(value, str) and value and not Path(value).is_absolute() and ".." not in Path(value).parts


def expected_sample_path(pattern: str, backend: str, device_hash: str) -> str:
    return pattern.replace("{backend}", backend).replace("{deviceHash}", device_hash)


def validate_manifest(manifest: dict[str, Any], contract: dict[str, Any], samples: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(manifest, load_json(ROOT / SCHEMA_PATH), "asyncTimingSampleManifest")
    if manifest.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncTimingSampleManifest.$schema must be {SCHEMA_REF}: {manifest.get('$schema')}")
    required_fields = set(contract.get("manifestContract", {}).get("requiredFields", []))
    missing_fields = sorted(required_fields - set(manifest))
    if missing_fields:
        errors.append(f"asyncTimingSampleManifest missing export contract required fields: {', '.join(missing_fields)}")
    if manifest.get("schema") != contract.get("outputs", {}).get("schema"):
        errors.append("asyncTimingSampleManifest.schema must match export contract outputs.schema")
    if manifest.get("graph") != contract.get("graph"):
        errors.append(f"asyncTimingSampleManifest.graph must match export contract graph: {manifest.get('graph')} != {contract.get('graph')}")
    if manifest.get("graph") != samples.get("graph"):
        errors.append(f"asyncTimingSampleManifest.graph must match timing sample fixture graph: {manifest.get('graph')} != {samples.get('graph')}")
    if manifest.get("capturePlan") != contract.get("capturePlan"):
        errors.append("asyncTimingSampleManifest.capturePlan must match export contract capturePlan")
    if manifest.get("exportContract") != "data/render-graph/async-timing-sample-export-contract.json":
        errors.append("asyncTimingSampleManifest.exportContract must be data/render-graph/async-timing-sample-export-contract.json")
    if manifest.get("runtimeWritesEnabled") is not False:
        errors.append("asyncTimingSampleManifest.runtimeWritesEnabled must be false")
    policy = manifest.get("manifestPolicy", {})
    if policy.get("dryRunOnly") is not True:
        errors.append("asyncTimingSampleManifest.manifestPolicy.dryRunOnly must be true")
    if policy.get("measurementExecutionEnabled") is not False:
        errors.append("asyncTimingSampleManifest.manifestPolicy.measurementExecutionEnabled must be false")
    if policy.get("writesTruthTableRows") is not False:
        errors.append("asyncTimingSampleManifest.manifestPolicy.writesTruthTableRows must be false")
    if policy.get("manifestOutputReady") is not False:
        errors.append("asyncTimingSampleManifest.manifestPolicy.manifestOutputReady must be false")
    if policy.get("asyncDefaultAllowed") is not False:
        errors.append("asyncTimingSampleManifest.manifestPolicy.asyncDefaultAllowed must be false")
    if contract.get("exportPolicy", {}).get("runtimeWritesEnabled") is not False:
        errors.append("asyncTimingSampleManifest export contract runtimeWritesEnabled must be false")
    if contract.get("exportPolicy", {}).get("measurementExecutionEnabled") is not False:
        errors.append("asyncTimingSampleManifest export contract measurementExecutionEnabled must be false")
    if contract.get("manifestContract", {}).get("sampleFilesMustBeRepoRelative") is not True:
        errors.append("asyncTimingSampleManifest export contract must require repo-relative sample files")
    if contract.get("manifestContract", {}).get("sampleFilesMustMatchPattern") is not True:
        errors.append("asyncTimingSampleManifest export contract must require sample files to match pattern")
    if contract.get("manifestContract", {}).get("sampleFilesMustValidateAgainstSchema") is not True:
        errors.append("asyncTimingSampleManifest export contract must require sample files to validate against schema")

    sample_rows = samples.get("samples", [])
    sample_ids = {sample.get("sampleId"): sample for sample in sample_rows}
    sample_backends = {sample.get("backend") for sample in sample_rows}
    manifest_rows = manifest.get("sampleFiles", [])
    manifest_backends = [row.get("backend") for row in manifest_rows]
    if sorted(set(manifest_backends)) != REQUIRED_BACKENDS:
        errors.append(f"asyncTimingSampleManifest.sampleFiles must cover dx12, vulkan, webgpu exactly: {manifest_backends}")
    if set(manifest_backends) != sample_backends:
        errors.append("asyncTimingSampleManifest.sampleFiles backends must match timing sample fixture samples")
    sample_pattern = str(contract.get("outputs", {}).get("sampleFilePattern", ""))
    expected_schema = contract.get("outputs", {}).get("schema")
    seen_paths: set[str] = set()
    seen_sample_ids: set[str] = set()
    for row in manifest_rows:
        backend = str(row.get("backend", ""))
        sample_id = str(row.get("sampleId", ""))
        device_hash = str(row.get("deviceHash", ""))
        path = row.get("path")
        if sample_id in seen_sample_ids:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} duplicates a sample manifest row")
        seen_sample_ids.add(sample_id)
        if path in seen_paths:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} duplicates sample path {path}")
        if isinstance(path, str):
            seen_paths.add(path)
        if sample_id not in sample_ids:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} must reference a timing sample fixture row")
        else:
            sample = sample_ids[sample_id]
            if sample.get("backend") != backend:
                errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} backend must match timing sample fixture row")
            if sample.get("outputRowReady") is not False:
                errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} timing sample outputRowReady must be false")
            if sample.get("asyncDefaultAllowed") is not False:
                errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id} timing sample asyncDefaultAllowed must be false")
        if not is_repo_relative_path(path):
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id}.path must be a repo-relative path")
        expected_path = expected_sample_path(sample_pattern, backend, device_hash)
        if path != expected_path:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id}.path must match export contract pattern: {expected_path}")
        if row.get("schema") != expected_schema:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id}.schema must match export contract outputs.schema")
        if row.get("sampleOutputReady") is not False:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id}.sampleOutputReady must be false")
        if row.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncTimingSampleManifest.{backend}.{sample_id}.asyncDefaultAllowed must be false")
    missing_sample_ids = sorted(set(sample_ids) - seen_sample_ids)
    if missing_sample_ids:
        errors.append(f"asyncTimingSampleManifest.sampleFiles missing timing sample rows: {', '.join(missing_sample_ids)}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES)
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    contract_path = args.contract if args.contract.is_absolute() else ROOT / args.contract
    samples_path = args.samples if args.samples.is_absolute() else ROOT / args.samples
    manifest = load_json(manifest_path)
    contract = load_json(contract_path)
    samples = load_json(samples_path)
    errors = validate_manifest(manifest, contract, samples)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "manifest": repo_relative(manifest_path),
        "manifestFile": contract["outputs"]["manifestFile"],
        "sampleFiles": len(manifest["sampleFiles"]),
        "backends": sorted({row["backend"] for row in manifest["sampleFiles"]}),
        "runtimeWritesEnabled": manifest["runtimeWritesEnabled"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
