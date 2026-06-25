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
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import ROOT, load_json, repo_relative


DIFF_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"
OUTPUT_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.schema.json"
OUTPUT_SCHEMA_REF = repo_relative(OUTPUT_SCHEMA_PATH)
OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.md"
HASH_PROVENANCE_ROWS = [
    {
        "hashField": "sourceContractSha256",
        "inputPath": "docs/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json",
        "purpose": "Protects the generated diff contract consumed by the compact semantic policy index.",
        "driftRisk": "Count-preserving generated diff contract edits can change policy meaning without changing summary totals.",
        "owningGate": "screenshotSmokePreflightDiffSemanticPolicyIndex",
    },
    {
        "hashField": "sourceDataContractSha256",
        "inputPath": "data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json",
        "purpose": "Protects the human-authored source contract used to generate the screenshot smoke diff contract.",
        "driftRisk": "Source policy edits can alter semantic ownership or fixture requirements before generated counts change.",
        "owningGate": "screenshotSmokePreflightBatchResultDiffContract",
    },
    {
        "hashField": "sourceArtifactManifestSha256",
        "inputPath": "docs/render-graph/screenshot-smoke-preflight-batch-result-artifact-manifest.json",
        "purpose": "Protects the artifact manifest that identifies persisted preflight batch result evidence.",
        "driftRisk": "Artifact manifest drift can retarget evidence paths while preserving semantic policy row counts.",
        "owningGate": "screenshotSmokePreflightBatchResultArtifactManifest",
    },
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(diff_contract: dict[str, Any]) -> dict[str, Any]:
    coverage_by_key = {
        row["semanticKey"]: row["negativeFixtureRow"]
        for row in diff_contract["semanticPolicy"]["requiredNegativeFixtureCoverage"]
    }
    semantic_key_rows = []
    for row in diff_contract["semanticPolicy"]["semanticKeys"]:
        semantic_key_rows.append(
            {
                "key": row["key"],
                "owner": row["owner"],
                "rationale": row["rationale"],
                "commercialRelevance": row["commercialRelevance"],
                "negativeFixtureCoverageRequired": row["negativeFixtureCoverageRequired"],
                "negativeFixtureRow": coverage_by_key.get(row["key"]),
            }
        )
    uncovered_required_rows = sum(
        1 for row in semantic_key_rows if row["negativeFixtureCoverageRequired"] and not row["negativeFixtureRow"]
    )
    counts = diff_contract["counts"]
    source_contract_sha256 = sha256_file(DIFF_CONTRACT)
    source_data_contract_sha256 = sha256_file(ROOT / diff_contract["sourceContract"])
    source_artifact_manifest_sha256 = sha256_file(ROOT / diff_contract["sourceArtifactManifest"])
    hash_by_field = {
        "sourceContractSha256": source_contract_sha256,
        "sourceDataContractSha256": source_data_contract_sha256,
        "sourceArtifactManifestSha256": source_artifact_manifest_sha256,
    }
    hash_provenance_rows = [{**row, "sha256": hash_by_field[row["hashField"]]} for row in HASH_PROVENANCE_ROWS]
    return {
        "$schema": OUTPUT_SCHEMA_REF,
        "id": "phase-9-screenshot-smoke-preflight-diff-semantic-policy-index",
        "sourceContract": repo_relative(DIFF_CONTRACT),
        "sourceArtifactManifest": diff_contract["sourceArtifactManifest"],
        "sourceSummary": {
            "id": diff_contract["id"],
            "sourceContract": diff_contract["sourceContract"],
            "sourceContractSha256": source_contract_sha256,
            "sourceDataContractSha256": source_data_contract_sha256,
            "sourceArtifactManifestSha256": source_artifact_manifest_sha256,
            "diffRows": counts["diffRows"],
            "negativeFixtureRows": counts["negativeFixtureRows"],
            "semanticKeyRows": counts["semanticKeyRows"],
            "negativeFixtureCoverageRows": counts["negativeFixtureCoverageRows"],
            "semanticDifferenceRows": counts["semanticDifferenceRows"],
            "captureExecutionRows": counts["captureExecutionRows"],
            "rendererArtifactWriteRows": counts["rendererArtifactWriteRows"],
        },
        "hashProvenanceRows": hash_provenance_rows,
        "semanticKeyRows": semantic_key_rows,
        "coverageRows": diff_contract["semanticPolicy"]["requiredNegativeFixtureCoverage"],
        "counts": {
            "semanticKeyRows": len(semantic_key_rows),
            "negativeCoverageRequiredRows": sum(1 for row in semantic_key_rows if row["negativeFixtureCoverageRequired"]),
            "negativeFixtureCoverageRows": len(diff_contract["semanticPolicy"]["requiredNegativeFixtureCoverage"]),
            "uncoveredRequiredRows": uncovered_required_rows,
            "runtimeBehaviorChanged": counts["runtimeBehaviorChanged"],
            "captureExecutionRows": counts["captureExecutionRows"],
            "rendererArtifactWriteRows": counts["rendererArtifactWriteRows"],
            "hashProvenanceRows": len(hash_provenance_rows),
        },
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(OUTPUT_SCHEMA_PATH), "screenshotSmokePreflightDiffSemanticPolicyIndex")
    if report.get("$schema") != OUTPUT_SCHEMA_REF:
        errors.append(f"screenshotSmokePreflightDiffSemanticPolicyIndex.$schema must be {OUTPUT_SCHEMA_REF}")
    counts = report.get("counts", {})
    for key, expected in {
        "semanticKeyRows": 6,
        "negativeCoverageRequiredRows": 4,
        "negativeFixtureCoverageRows": 4,
        "uncoveredRequiredRows": 0,
        "captureExecutionRows": 0,
        "rendererArtifactWriteRows": 0,
        "hashProvenanceRows": 3,
    }.items():
        if counts.get(key) != expected:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicyIndex.{key} must be {expected}")
    if counts.get("runtimeBehaviorChanged") is not False:
        errors.append("screenshotSmokePreflightDiffSemanticPolicyIndex.runtimeBehaviorChanged must remain false")
    source_summary = report.get("sourceSummary", {})
    for key, expected in {
        "id": "phase-9-screenshot-smoke-preflight-batch-result-diff-contract",
        "sourceContract": "data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json",
        "sourceContractSha256": sha256_file(DIFF_CONTRACT),
        "sourceDataContractSha256": sha256_file(ROOT / "data" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"),
        "sourceArtifactManifestSha256": sha256_file(
            ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json"
        ),
        "diffRows": 1,
        "negativeFixtureRows": 4,
        "semanticKeyRows": 6,
        "negativeFixtureCoverageRows": 4,
        "semanticDifferenceRows": 0,
        "captureExecutionRows": 0,
        "rendererArtifactWriteRows": 0,
    }.items():
        if source_summary.get(key) != expected:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicyIndex.sourceSummary.{key} must be {expected}")
    expected_hash_rows = [
        {**row, "sha256": source_summary.get(row["hashField"])}
        for row in HASH_PROVENANCE_ROWS
    ]
    if report.get("hashProvenanceRows") != expected_hash_rows:
        errors.append("screenshotSmokePreflightDiffSemanticPolicyIndex.hashProvenanceRows must match sourceSummary hash provenance")
    coverage_by_key = {row["semanticKey"]: row["negativeFixtureRow"] for row in report.get("coverageRows", [])}
    for row in report.get("semanticKeyRows", []):
        if (
            row.get("negativeFixtureCoverageRequired") is True
            and (not row.get("negativeFixtureRow") or coverage_by_key.get(row.get("key")) != row.get("negativeFixtureRow"))
        ):
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicyIndex.{row.get('key')} must link required negative fixture coverage")
        if row.get("negativeFixtureCoverageRequired") is False and row.get("negativeFixtureRow") is not None:
            errors.append(f"screenshotSmokePreflightDiffSemanticPolicyIndex.{row.get('key')} must not link optional negative fixture coverage")
    return errors


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Screenshot Smoke Preflight Diff Semantic Policy Index",
        "",
        "Generated from `docs/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json`. Do not hand-edit.",
        "",
        f"- Semantic key rows: `{report['counts']['semanticKeyRows']}`",
        f"- Required negative coverage rows: `{report['counts']['negativeCoverageRequiredRows']}`",
        f"- Linked negative fixture rows: `{report['counts']['negativeFixtureCoverageRows']}`",
        f"- Uncovered required rows: `{report['counts']['uncoveredRequiredRows']}`",
        f"- Runtime behavior changed: `{report['counts']['runtimeBehaviorChanged']}`",
        f"- Capture execution rows: `{report['counts']['captureExecutionRows']}`",
        f"- Renderer artifact write rows: `{report['counts']['rendererArtifactWriteRows']}`",
        f"- Source contract id: `{report['sourceSummary']['id']}`",
        f"- Source data contract: `{report['sourceSummary']['sourceContract']}`",
        f"- Source generated contract sha256: `{report['sourceSummary']['sourceContractSha256']}`",
        f"- Source data contract sha256: `{report['sourceSummary']['sourceDataContractSha256']}`",
        f"- Source artifact manifest sha256: `{report['sourceSummary']['sourceArtifactManifestSha256']}`",
        f"- Source diff rows: `{report['sourceSummary']['diffRows']}`",
        f"- Source negative fixture rows: `{report['sourceSummary']['negativeFixtureRows']}`",
        "",
        "## Hash Provenance",
        "",
        "| Hash Field | Input | Purpose | Drift Risk | Owning Gate |",
        "|---|---|---|---|---|",
    ]
    for row in report["hashProvenanceRows"]:
        lines.append(
            f"| `{row['hashField']}` | `{row['inputPath']}` | {row['purpose']} | {row['driftRisk']} | `{row['owningGate']}` |"
        )
    lines.extend([
        "",
        "| Key | Owner | Requires Negative Coverage | Negative Fixture | Rationale |",
        "|---|---|---|---|---|",
    ])
    for row in report["semanticKeyRows"]:
        lines.append(
            f"| `{row['key']}` | `{row['owner']}` | `{row['negativeFixtureCoverageRequired']}` | "
            f"`{row['negativeFixtureRow'] or ''}` | {row['rationale']} |"
        )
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
    errors: list[str] = []
    if not DIFF_CONTRACT.exists():
        return {}, [f"screenshotSmokePreflightDiffSemanticPolicyIndex missing diff contract: {repo_relative(DIFF_CONTRACT)}"]
    diff_contract = load_json(DIFF_CONTRACT)
    report = build_report(diff_contract)
    errors.extend(validate_report(report))
    return report, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report, errors = load_valid_report()
    stale = write_outputs(report, args.check) if report and not errors else []
    if stale:
        errors.extend(f"stale generated screenshot smoke preflight diff semantic policy index: {path}" for path in stale)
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
                "captureExecutionRows": report["counts"]["captureExecutionRows"],
                "rendererArtifactWriteRows": report["counts"]["rendererArtifactWriteRows"],
                "hashProvenanceRows": report["counts"]["hashProvenanceRows"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
