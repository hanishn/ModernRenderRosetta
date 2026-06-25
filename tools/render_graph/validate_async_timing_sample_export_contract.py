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


DEFAULT_CONTRACT = ROOT / "data" / "render-graph" / "async-timing-sample-export-contract.json"
DEFAULT_CAPTURE_PLAN = ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json"
DEFAULT_SAMPLES = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-timing-sample-export-contract.schema.json"
SCHEMA_REF = "../../" + repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]
REQUIRED_MANIFEST_FIELDS = {"schema", "graph", "capturePlan", "generatedUtc", "runtimeWritesEnabled", "sampleFiles"}


def is_repo_relative_path(value: Any) -> bool:
    return isinstance(value, str) and value and not Path(value).is_absolute() and ".." not in Path(value).parts


def validate_export_contract(contract: dict[str, Any], capture_plan: dict[str, Any], samples: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(contract, load_json(ROOT / SCHEMA_PATH), "asyncTimingSampleExportContract")
    if contract.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncTimingSampleExportContract.$schema must be {SCHEMA_REF}: {contract.get('$schema')}")
    if contract.get("graph") != capture_plan.get("graph"):
        errors.append(
            "asyncTimingSampleExportContract.graph must match timing capture graph: "
            f"{contract.get('graph')} != {capture_plan.get('graph')}"
        )
    if contract.get("graph") != samples.get("graph"):
        errors.append(
            "asyncTimingSampleExportContract.graph must match timing sample fixture graph: "
            f"{contract.get('graph')} != {samples.get('graph')}"
        )
    if contract.get("capturePlan") != "docs/render-graph/bootstrap-async-timing-evidence-capture.json":
        errors.append("asyncTimingSampleExportContract.capturePlan must be docs/render-graph/bootstrap-async-timing-evidence-capture.json")
    if contract.get("sampleFixture") != "tests/fixtures/render-graph/async-timing-samples.json":
        errors.append("asyncTimingSampleExportContract.sampleFixture must be tests/fixtures/render-graph/async-timing-samples.json")
    policy = contract.get("exportPolicy", {})
    if policy.get("dryRunOnly") is not True:
        errors.append("asyncTimingSampleExportContract.exportPolicy.dryRunOnly must be true")
    if policy.get("runtimeWritesEnabled") is not False:
        errors.append("asyncTimingSampleExportContract.exportPolicy.runtimeWritesEnabled must be false")
    if policy.get("measurementExecutionEnabled") is not False:
        errors.append("asyncTimingSampleExportContract.exportPolicy.measurementExecutionEnabled must be false")
    if policy.get("writesTruthTableRows") is not False:
        errors.append("asyncTimingSampleExportContract.exportPolicy.writesTruthTableRows must be false")
    if policy.get("asyncDefaultAllowed") is not False:
        errors.append("asyncTimingSampleExportContract.exportPolicy.asyncDefaultAllowed must be false")
    if policy.get("allowUnknownDevices") is not True:
        errors.append("asyncTimingSampleExportContract.exportPolicy.allowUnknownDevices must be true")
    if policy.get("unknownDeviceMode") != "fallback":
        errors.append("asyncTimingSampleExportContract.exportPolicy.unknownDeviceMode must be fallback")
    outputs = contract.get("outputs", {})
    for key in ("root", "sampleFilePattern", "manifestFile", "schema"):
        if not is_repo_relative_path(outputs.get(key)):
            errors.append(f"asyncTimingSampleExportContract.outputs.{key} must be a repo-relative path")
    if outputs.get("root") != "build/async-timing-samples":
        errors.append("asyncTimingSampleExportContract.outputs.root must be build/async-timing-samples")
    sample_pattern = outputs.get("sampleFilePattern")
    if isinstance(sample_pattern, str):
        for token in ("{backend}", "{deviceHash}"):
            if token not in sample_pattern:
                errors.append(f"asyncTimingSampleExportContract.outputs.sampleFilePattern missing token {token}")
    if outputs.get("manifestFile") != "build/async-timing-samples/manifest.json":
        errors.append("asyncTimingSampleExportContract.outputs.manifestFile must be build/async-timing-samples/manifest.json")
    if outputs.get("schema") != "schemas/render-graph/async-timing-samples.schema.json":
        errors.append("asyncTimingSampleExportContract.outputs.schema must be schemas/render-graph/async-timing-samples.schema.json")
    manifest = contract.get("manifestContract", {})
    manifest_fields = set(manifest.get("requiredFields", []))
    missing_manifest_fields = sorted(REQUIRED_MANIFEST_FIELDS - manifest_fields)
    if missing_manifest_fields:
        errors.append(f"asyncTimingSampleExportContract.manifestContract.requiredFields missing: {', '.join(missing_manifest_fields)}")
    for key in ("sampleFilesMustBeRepoRelative", "sampleFilesMustMatchPattern", "sampleFilesMustValidateAgainstSchema"):
        if manifest.get(key) is not True:
            errors.append(f"asyncTimingSampleExportContract.manifestContract.{key} must be true")
    backend_ids = [backend.get("id") for backend in contract.get("backends", [])]
    if sorted(backend_ids) != REQUIRED_BACKENDS:
        errors.append(f"asyncTimingSampleExportContract.backends must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    if set(backend_ids) != {row.get("backend") for row in capture_plan.get("backendRows", [])}:
        errors.append("asyncTimingSampleExportContract.backends must match timing capture backendRows")
    if set(backend_ids) != {sample.get("backend") for sample in samples.get("samples", [])}:
        errors.append("asyncTimingSampleExportContract.backends must match timing sample fixture samples")
    for backend in contract.get("backends", []):
        backend_id = backend.get("id")
        if backend.get("runtimeExportReady") is not False:
            errors.append(f"asyncTimingSampleExportContract.backends.{backend_id}.runtimeExportReady must be false")
        if backend.get("sampleOutputReady") is not False:
            errors.append(f"asyncTimingSampleExportContract.backends.{backend_id}.sampleOutputReady must be false")
        if backend.get("manifestOutputReady") is not False:
            errors.append(f"asyncTimingSampleExportContract.backends.{backend_id}.manifestOutputReady must be false")
        if backend.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncTimingSampleExportContract.backends.{backend_id}.asyncDefaultAllowed must be false")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--capture-plan", type=Path, default=DEFAULT_CAPTURE_PLAN)
    parser.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES)
    args = parser.parse_args()
    contract_path = args.contract if args.contract.is_absolute() else ROOT / args.contract
    capture_plan_path = args.capture_plan if args.capture_plan.is_absolute() else ROOT / args.capture_plan
    samples_path = args.samples if args.samples.is_absolute() else ROOT / args.samples
    contract = load_json(contract_path)
    capture_plan = load_json(capture_plan_path)
    samples = load_json(samples_path)
    errors = validate_export_contract(contract, capture_plan, samples)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "contract": repo_relative(contract_path),
        "backends": sorted({backend["id"] for backend in contract["backends"]}),
        "runtimeWritesEnabled": contract["exportPolicy"]["runtimeWritesEnabled"],
        "manifestFile": contract["outputs"]["manifestFile"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
