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


OUTPUT = ROOT / "build" / "qa" / "qa-report-presentation-policy-inventory.json"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "qa-report-presentation-policy-inventory.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)

POLICY_BACKED_ROWS = {
    "qualityGate": (
        "data/qa/quality-gate-report-policy.json",
        "schemas/qa/quality-gate-report-policy.schema.json",
    ),
    "phase9DeveloperToolsPlatformAcceptance": (
        "data/render-graph/phase9-developer-tools-platform-presentation-policy.json",
        "schemas/render-graph/phase9-developer-tools-platform-presentation-policy.schema.json",
    ),
    "phase3PipelineShaderArchitectureAcceptance": (
        "data/render-graph/phase3-pipeline-shader-architecture-presentation-policy.json",
        "schemas/render-graph/phase3-pipeline-shader-architecture-presentation-policy.schema.json",
    ),
    "phase4CommercialVisualBaselineAcceptance": (
        "data/render-graph/phase4-commercial-visual-baseline-presentation-policy.json",
        "schemas/render-graph/phase4-commercial-visual-baseline-presentation-policy.schema.json",
    ),
    "phase5ContentPipelineFoundationAcceptance": (
        "data/render-graph/phase5-content-pipeline-foundation-presentation-policy.json",
        "schemas/render-graph/phase5-content-pipeline-foundation-presentation-policy.schema.json",
    ),
    "phase6VisibilityGpuWorkSubmissionAcceptance": (
        "data/render-graph/phase6-visibility-gpu-work-submission-presentation-policy.json",
        "schemas/render-graph/phase6-visibility-gpu-work-submission-presentation-policy.schema.json",
    ),
    "phase7ImageQualityPipelineAcceptance": (
        "data/render-graph/phase7-image-quality-pipeline-presentation-policy.json",
        "schemas/render-graph/phase7-image-quality-pipeline-presentation-policy.schema.json",
    ),
    "phase8VfxSequencingAcceptance": (
        "data/render-graph/phase8-vfx-sequencing-presentation-policy.json",
        "schemas/render-graph/phase8-vfx-sequencing-presentation-policy.schema.json",
    ),
    "phase1FrameGraphAcceptance": (
        "data/render-graph/phase1-frame-graph-foundation-presentation-policy.json",
        "schemas/render-graph/phase1-frame-graph-foundation-presentation-policy.schema.json",
    ),
    "phase1AsyncComputeCoreAcceptance": (
        "data/render-graph/phase1-async-compute-core-presentation-policy.json",
        "schemas/render-graph/phase1-async-compute-core-presentation-policy.schema.json",
    ),
    "phase2ResourceBindingArchitectureAcceptance": (
        "data/render-graph/phase2-resource-binding-architecture-presentation-policy.json",
        "schemas/render-graph/phase2-resource-binding-architecture-presentation-policy.schema.json",
    ),
    "featureFrameGraphAcceptance": (
        "data/render-graph/feature-frame-graph-presentation-policy.json",
        "schemas/render-graph/feature-frame-graph-presentation-policy.schema.json",
    ),
    "featureAsyncComputeAcceptance": (
        "data/render-graph/feature-async-compute-presentation-policy.json",
        "schemas/render-graph/feature-async-compute-presentation-policy.schema.json",
    ),
    "featureBindlessBoundedFallbackAcceptance": (
        "data/render-graph/feature-bindless-bounded-fallback-presentation-policy.json",
        "schemas/render-graph/feature-bindless-bounded-fallback-presentation-policy.schema.json",
    ),
    "featureVrsAcceptance": (
        "data/render-graph/feature-vrs-presentation-policy.json",
        "schemas/render-graph/feature-vrs-presentation-policy.schema.json",
    ),
    "asyncSchedulerCoreReadiness": (
        "data/render-graph/async-scheduler-core-readiness-presentation-policy.json",
        "schemas/render-graph/async-scheduler-core-readiness-presentation-policy.schema.json",
    ),
    "asyncMeasurementIngestionReport": (
        "data/render-graph/async-measurement-ingestion-presentation-policy.json",
        "schemas/render-graph/async-measurement-ingestion-presentation-policy.schema.json",
    ),
    "assetBuildReportSchemaFoundation": (
        "data/render-graph/asset-build-report-schema-foundation-presentation-policy.json",
        "schemas/render-graph/asset-build-report-schema-foundation-presentation-policy.schema.json",
    ),
    "assetBuildReportInstanceContract": (
        "data/render-graph/asset-build-report-instance-contract-presentation-policy.json",
        "schemas/render-graph/asset-build-report-instance-contract-presentation-policy.schema.json",
    ),
}

GENERATOR_ROWS = [
    ("qualityGate", "tools/quality_gate.py", "json+markdown", "high"),
    ("assetBuildReportInstanceContract", "tools/render_graph/generate_asset_build_report_instance_contract.py", "json", "medium"),
    ("assetBuildReportSchemaFoundation", "tools/render_graph/generate_asset_build_report_schema_foundation.py", "json", "medium"),
    ("asyncMeasurementIngestionReport", "tools/render_graph/generate_async_measurement_ingestion_report.py", "json", "medium"),
    ("asyncSchedulerCoreReadiness", "tools/render_graph/generate_async_scheduler_core_readiness_report.py", "json", "medium"),
    ("featureAsyncComputeAcceptance", "tools/render_graph/generate_feature_async_compute_acceptance_report.py", "json+markdown", "high"),
    ("featureBindlessBoundedFallbackAcceptance", "tools/render_graph/generate_feature_bindless_bounded_fallback_acceptance_report.py", "json+markdown", "high"),
    ("featureFrameGraphAcceptance", "tools/render_graph/generate_feature_frame_graph_acceptance_report.py", "json+markdown", "high"),
    ("featureVrsAcceptance", "tools/render_graph/generate_feature_vrs_acceptance_report.py", "json+markdown", "high"),
    ("phase1AsyncComputeCoreAcceptance", "tools/render_graph/generate_phase1_async_compute_core_acceptance_report.py", "json+markdown", "high"),
    ("phase1FrameGraphAcceptance", "tools/render_graph/generate_phase1_frame_graph_acceptance_report.py", "json+markdown", "high"),
    ("phase2ResourceBindingArchitectureAcceptance", "tools/render_graph/generate_phase2_resource_binding_architecture_acceptance_report.py", "json+markdown", "high"),
    ("phase3PipelineShaderArchitectureAcceptance", "tools/render_graph/generate_phase3_pipeline_shader_architecture_acceptance_report.py", "json+markdown", "high"),
    ("phase4CommercialVisualBaselineAcceptance", "tools/render_graph/generate_phase4_commercial_visual_baseline_acceptance_report.py", "json+markdown", "high"),
    ("phase5ContentPipelineFoundationAcceptance", "tools/render_graph/generate_phase5_content_pipeline_foundation_acceptance_report.py", "json+markdown", "high"),
    ("phase6VisibilityGpuWorkSubmissionAcceptance", "tools/render_graph/generate_phase6_visibility_gpu_work_submission_acceptance_report.py", "json+markdown", "high"),
    ("phase7ImageQualityPipelineAcceptance", "tools/render_graph/generate_phase7_image_quality_pipeline_acceptance_report.py", "json+markdown", "high"),
    ("phase8VfxSequencingAcceptance", "tools/render_graph/generate_phase8_vfx_sequencing_acceptance_report.py", "json+markdown", "high"),
    ("phase9DeveloperToolsPlatformAcceptance", "tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py", "json+markdown", "high"),
]


def build_row(row: tuple[str, str, str, str]) -> dict[str, str]:
    row_id, generator_path, output_kind, priority = row
    policy = POLICY_BACKED_ROWS.get(row_id)
    status = "policyBacked" if policy else "hardcoded"
    return {
        "id": row_id,
        "generatorPath": generator_path,
        "outputKind": output_kind,
        "policyStatus": status,
        "presentationPolicyPath": policy[0] if policy else "",
        "presentationPolicySchemaPath": policy[1] if policy else "",
        "priority": priority,
        "nextAction": "maintain schema-backed presentation policy" if policy else "move presentation labels and CLI summary fields into schema-backed policy",
    }


def build_inventory() -> dict[str, Any]:
    rows = [build_row(row) for row in GENERATOR_ROWS]
    return {
        "$schema": SCHEMA_REF,
        "generatedBy": "tools/render_graph/generate_qa_report_presentation_policy_inventory.py",
        "rows": rows,
        "counts": {
            "totalRows": len(rows),
            "policyBackedRows": sum(1 for row in rows if row["policyStatus"] == "policyBacked"),
            "hardcodedRows": sum(1 for row in rows if row["policyStatus"] == "hardcoded"),
            "partialRows": sum(1 for row in rows if row["policyStatus"] == "partial"),
            "highPriorityHardcodedRows": sum(1 for row in rows if row["policyStatus"] == "hardcoded" and row["priority"] == "high"),
        },
    }


def validate_inventory(inventory: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(inventory, load_json(SCHEMA_PATH), "qaReportPresentationPolicyInventory")
    rows = inventory.get("rows", [])
    if not isinstance(rows, list):
        return errors
    ids = [row.get("id") for row in rows if isinstance(row, dict)]
    if len(ids) != len(set(ids)):
        errors.append("qaReportPresentationPolicyInventory.rows ids must be unique")
    for row in rows:
        if not isinstance(row, dict):
            continue
        generator_path = row.get("generatorPath")
        if isinstance(generator_path, str) and generator_path and not (ROOT / generator_path).is_file():
            errors.append(f"qaReportPresentationPolicyInventory.{row.get('id')}.generatorPath is missing: {generator_path}")
        policy_path = row.get("presentationPolicyPath")
        schema_path = row.get("presentationPolicySchemaPath")
        if row.get("policyStatus") == "policyBacked":
            if not isinstance(policy_path, str) or not policy_path or not (ROOT / policy_path).is_file():
                errors.append(f"qaReportPresentationPolicyInventory.{row.get('id')}.presentationPolicyPath is missing")
            if not isinstance(schema_path, str) or not schema_path or not (ROOT / schema_path).is_file():
                errors.append(f"qaReportPresentationPolicyInventory.{row.get('id')}.presentationPolicySchemaPath is missing")
        elif policy_path or schema_path:
            errors.append(f"qaReportPresentationPolicyInventory.{row.get('id')} hardcoded rows must not declare policy paths")
    counts = inventory.get("counts", {})
    if isinstance(counts, dict):
        expected = {
            "totalRows": len(rows),
            "policyBackedRows": sum(1 for row in rows if isinstance(row, dict) and row.get("policyStatus") == "policyBacked"),
            "hardcodedRows": sum(1 for row in rows if isinstance(row, dict) and row.get("policyStatus") == "hardcoded"),
            "partialRows": sum(1 for row in rows if isinstance(row, dict) and row.get("policyStatus") == "partial"),
            "highPriorityHardcodedRows": sum(
                1 for row in rows if isinstance(row, dict) and row.get("policyStatus") == "hardcoded" and row.get("priority") == "high"
            ),
        }
        for key, value in expected.items():
            if counts.get(key) != value:
                errors.append(f"qaReportPresentationPolicyInventory.counts.{key} must be {value}: {counts.get(key)}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    inventory = build_inventory()
    errors = validate_inventory(inventory)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    content = json.dumps(inventory, indent=2) + "\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != content:
            print(json.dumps({"status": "fail", "checked": True, "errors": [f"stale generated presentation policy inventory: {repo_relative(OUTPUT)}"]}, indent=2))
            return 1
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(content, encoding="utf-8")
    print(json.dumps({"status": "pass", "checked": args.check, "report": repo_relative(OUTPUT), "counts": inventory["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
