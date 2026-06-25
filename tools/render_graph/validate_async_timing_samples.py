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


DEFAULT_SAMPLES = ROOT / "tests" / "fixtures" / "render-graph" / "async-timing-samples.json"
DEFAULT_CAPTURE_PLAN = ROOT / "docs" / "render-graph" / "bootstrap-async-timing-evidence-capture.json"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-timing-samples.schema.json"
SCHEMA_REF = "../../" + repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def validate_timing_samples(samples: dict[str, Any], capture_plan: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(samples, load_json(ROOT / SCHEMA_PATH), "asyncTimingSamples")
    if samples.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncTimingSamples.$schema must be {SCHEMA_REF}: {samples.get('$schema')}")
    if samples.get("graph") != capture_plan.get("graph"):
        errors.append(f"asyncTimingSamples.graph must match timing capture graph: {samples.get('graph')} != {capture_plan.get('graph')}")
    if samples.get("capturePlan") != "docs/render-graph/bootstrap-async-timing-evidence-capture.json":
        errors.append("asyncTimingSamples.capturePlan must be docs/render-graph/bootstrap-async-timing-evidence-capture.json")
    policy = samples.get("samplePolicy", {})
    if policy.get("dryRunOnly") is not True:
        errors.append("asyncTimingSamples.samplePolicy.dryRunOnly must be true")
    if policy.get("measurementExecutionEnabled") is not False:
        errors.append("asyncTimingSamples.samplePolicy.measurementExecutionEnabled must be false")
    if policy.get("writesTruthTableRows") is not False:
        errors.append("asyncTimingSamples.samplePolicy.writesTruthTableRows must be false")
    if policy.get("asyncDefaultAllowed") is not False:
        errors.append("asyncTimingSamples.samplePolicy.asyncDefaultAllowed must be false")
    sample_rows = samples.get("samples", [])
    backend_ids = [sample.get("backend") for sample in sample_rows]
    if sorted(set(backend_ids)) != REQUIRED_BACKENDS:
        errors.append(f"asyncTimingSamples.samples must cover dx12, vulkan, webgpu exactly: {backend_ids}")
    capture_backends = {row.get("backend") for row in capture_plan.get("backendRows", [])}
    if set(backend_ids) != capture_backends:
        errors.append("asyncTimingSamples.samples backends must match timing capture backendRows")
    seen_keys: set[tuple[str, str, str, str]] = set()
    for sample in sample_rows:
        backend = str(sample.get("backend", ""))
        identity = sample.get("deviceIdentity", {})
        sample_key = (
            backend,
            str(identity.get("vendorId", "")),
            str(identity.get("deviceId", "")),
            str(sample.get("driverVersion", "")),
        )
        if sample_key in seen_keys:
            errors.append(f"asyncTimingSamples.{backend}.{identity.get('vendorId')}:{identity.get('deviceId')} duplicates a timing sample")
        seen_keys.add(sample_key)
        if sample.get("measurementOutputReady") is not False:
            errors.append(f"asyncTimingSamples.{backend}.{sample.get('sampleId')}.measurementOutputReady must be false")
        if sample.get("outputRowReady") is not False:
            errors.append(f"asyncTimingSamples.{backend}.{sample.get('sampleId')}.outputRowReady must be false")
        if sample.get("asyncDefaultAllowed") is not False:
            errors.append(f"asyncTimingSamples.{backend}.{sample.get('sampleId')}.asyncDefaultAllowed must be false")
        for timing_key in ("gpuTiming", "cpuTiming"):
            timing = sample.get(timing_key, {})
            median = timing.get("medianMicroseconds")
            p95 = timing.get("p95Microseconds")
            if isinstance(median, int) and isinstance(p95, int) and p95 < median:
                errors.append(f"asyncTimingSamples.{backend}.{sample.get('sampleId')}.{timing_key}.p95Microseconds must be >= medianMicroseconds")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES)
    parser.add_argument("--capture-plan", type=Path, default=DEFAULT_CAPTURE_PLAN)
    args = parser.parse_args()
    samples_path = args.samples if args.samples.is_absolute() else ROOT / args.samples
    capture_plan_path = args.capture_plan if args.capture_plan.is_absolute() else ROOT / args.capture_plan
    samples = load_json(samples_path)
    capture_plan = load_json(capture_plan_path)
    errors = validate_timing_samples(samples, capture_plan)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "samples": len(samples["samples"]),
        "backends": sorted({sample["backend"] for sample in samples["samples"]}),
        "capturePlan": repo_relative(capture_plan_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
