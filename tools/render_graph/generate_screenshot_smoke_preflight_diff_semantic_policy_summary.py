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


SOURCE_INDEX = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.schema.json"
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.md"


def build_report(index: dict[str, Any]) -> dict[str, Any]:
    counts = index["counts"]
    gates = {
        "coverageComplete": counts["uncoveredRequiredRows"] == 0
        and counts["negativeCoverageRequiredRows"] == counts["negativeFixtureCoverageRows"],
        "hashProvenanceComplete": counts["hashProvenanceRows"] == 3 and len(index["hashProvenanceRows"]) == 3,
        "runtimeUnchanged": counts["runtimeBehaviorChanged"] is False,
        "captureExecutionBlocked": counts["captureExecutionRows"] == 0,
        "rendererArtifactWritesBlocked": counts["rendererArtifactWriteRows"] == 0,
    }
    gate_reasons = [
        {
            "gate": "coverageComplete",
            "status": gates["coverageComplete"],
            "sourceFields": [
                "counts.uncoveredRequiredRows",
                "counts.negativeCoverageRequiredRows",
                "counts.negativeFixtureCoverageRows",
            ],
            "reason": (
                f"{counts['negativeFixtureCoverageRows']} linked negative fixture row(s) cover "
                f"{counts['negativeCoverageRequiredRows']} required row(s), with "
                f"{counts['uncoveredRequiredRows']} uncovered required row(s)."
            ),
        },
        {
            "gate": "hashProvenanceComplete",
            "status": gates["hashProvenanceComplete"],
            "sourceFields": ["counts.hashProvenanceRows", "hashProvenanceRows"],
            "reason": (
                f"{counts['hashProvenanceRows']} counted hash provenance row(s) and "
                f"{len(index['hashProvenanceRows'])} materialized provenance row(s) are present."
            ),
        },
        {
            "gate": "runtimeUnchanged",
            "status": gates["runtimeUnchanged"],
            "sourceFields": ["counts.runtimeBehaviorChanged"],
            "reason": f"Runtime behavior changed is `{counts['runtimeBehaviorChanged']}` in the source index.",
        },
        {
            "gate": "captureExecutionBlocked",
            "status": gates["captureExecutionBlocked"],
            "sourceFields": ["counts.captureExecutionRows"],
            "reason": f"{counts['captureExecutionRows']} capture execution row(s) are enabled in the source index.",
        },
        {
            "gate": "rendererArtifactWritesBlocked",
            "status": gates["rendererArtifactWritesBlocked"],
            "sourceFields": ["counts.rendererArtifactWriteRows"],
            "reason": f"{counts['rendererArtifactWriteRows']} renderer artifact write row(s) are enabled in the source index.",
        },
    ]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": "phase-9-screenshot-smoke-preflight-diff-semantic-policy-summary",
        "sourceIndex": repo_relative(SOURCE_INDEX),
        "status": "pass" if all(gates.values()) else "fail",
        "reviewerSummary": (
            "Screenshot smoke preflight diff semantic policy coverage is complete, hash provenance is present, "
            "and no runtime capture or renderer artifact writes are enabled."
        ),
        "citation": repo_relative(OUTPUT),
        "counts": {
            "semanticKeyRows": counts["semanticKeyRows"],
            "negativeCoverageRequiredRows": counts["negativeCoverageRequiredRows"],
            "negativeFixtureCoverageRows": counts["negativeFixtureCoverageRows"],
            "uncoveredRequiredRows": counts["uncoveredRequiredRows"],
            "hashProvenanceRows": counts["hashProvenanceRows"],
            "captureExecutionRows": counts["captureExecutionRows"],
            "rendererArtifactWriteRows": counts["rendererArtifactWriteRows"],
        },
        "gates": gates,
        "gateReasons": gate_reasons,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightDiffSemanticPolicySummary")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.$schema must be {OUTPUT_SCHEMA_REF}")
    if report.get("sourceIndex") != repo_relative(SOURCE_INDEX):
        errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.sourceIndex must be {repo_relative(SOURCE_INDEX)}")
    if report.get("citation") != repo_relative(OUTPUT):
        errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.citation must be {repo_relative(OUTPUT)}")
    counts = report.get("counts", {})
    for key, expected in {
        "semanticKeyRows": 6,
        "negativeCoverageRequiredRows": 4,
        "negativeFixtureCoverageRows": 4,
        "uncoveredRequiredRows": 0,
        "hashProvenanceRows": 3,
        "captureExecutionRows": 0,
        "rendererArtifactWriteRows": 0,
    }.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.{key} must be {expected}")
    for key in ("coverageComplete", "hashProvenanceComplete", "runtimeUnchanged", "captureExecutionBlocked", "rendererArtifactWritesBlocked"):
        if report.get("gates", {}).get(key) is not True:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.{key} must be true")
    expected_gate_reasons = {
        "coverageComplete": [
            "counts.uncoveredRequiredRows",
            "counts.negativeCoverageRequiredRows",
            "counts.negativeFixtureCoverageRows",
        ],
        "hashProvenanceComplete": ["counts.hashProvenanceRows", "hashProvenanceRows"],
        "runtimeUnchanged": ["counts.runtimeBehaviorChanged"],
        "captureExecutionBlocked": ["counts.captureExecutionRows"],
        "rendererArtifactWritesBlocked": ["counts.rendererArtifactWriteRows"],
    }
    gate_reasons = report.get("gateReasons", [])
    if [row.get("gate") for row in gate_reasons] != list(expected_gate_reasons):
        errors.append("screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons must match gate order")
    for row in gate_reasons:
        gate = row.get("gate")
        if gate not in expected_gate_reasons:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.{gate} must reference a known gate")
            continue
        if row.get("status") != report.get("gates", {}).get(gate):
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.{gate}.status must match gate status")
        if row.get("sourceFields") != expected_gate_reasons[gate]:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicySummary.gateReasons.{gate}.sourceFields must match source counts")
    if report.get("status") != "pass":
        errors.append("screenshotSmokePreflightDiffSemanticPolicySummary.status must be pass")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Diff Semantic Policy Summary",
        "",
        "Generated from `docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.json`. Do not hand-edit.",
        "",
        f"- Status: `{report['status']}`",
        f"- Citation: `{report['citation']}`",
        f"- Semantic key rows: `{report['counts']['semanticKeyRows']}`",
        f"- Required negative coverage rows: `{report['counts']['negativeCoverageRequiredRows']}`",
        f"- Linked negative fixture rows: `{report['counts']['negativeFixtureCoverageRows']}`",
        f"- Uncovered required rows: `{report['counts']['uncoveredRequiredRows']}`",
        f"- Hash provenance rows: `{report['counts']['hashProvenanceRows']}`",
        f"- Capture execution rows: `{report['counts']['captureExecutionRows']}`",
        f"- Renderer artifact write rows: `{report['counts']['rendererArtifactWriteRows']}`",
        "",
        "## Gates",
        "",
        "| Gate | Status | Source fields | Reason |",
        "|---|---|---|---|",
    ]
    for row in report["gateReasons"]:
        source_fields = ", ".join(f"`{field}`" for field in row["sourceFields"])
        lines.append(f"| `{row['gate']}` | `{row['status']}` | {source_fields} | {row['reason']} |")
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(report, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(report)}
    stale: list[str] = []
    for path, content in outputs.items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(repo_relative(path))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return stale


def load_valid_report() -> tuple[dict[str, Any], list[str]]:
    if not SOURCE_INDEX.exists():
        return {}, [f"screenshotSmokePreflightDiffSemanticPolicySummary missing source index: {repo_relative(SOURCE_INDEX)}"]
    report = build_report(load_json(SOURCE_INDEX))
    return report, validate_report(report)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report, errors = load_valid_report()
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated screenshot smoke preflight diff semantic policy summary: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors}, indent=2))
        return 1
    print(
        json.dumps(
            {
                "status": "pass",
                "checked": args.check,
                "report": repo_relative(OUTPUT),
                "markdown": repo_relative(MARKDOWN_OUTPUT),
                "semanticKeyRows": report["counts"]["semanticKeyRows"],
                "negativeCoverageRequiredRows": report["counts"]["negativeCoverageRequiredRows"],
                "negativeFixtureCoverageRows": report["counts"]["negativeFixtureCoverageRows"],
                "uncoveredRequiredRows": report["counts"]["uncoveredRequiredRows"],
                "hashProvenanceRows": report["counts"]["hashProvenanceRows"],
                "captureExecutionRows": report["counts"]["captureExecutionRows"],
                "rendererArtifactWriteRows": report["counts"]["rendererArtifactWriteRows"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
