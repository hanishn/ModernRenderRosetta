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
    from tools.render_graph.render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_command_configured, quality_gate_evidence_step_count, repo_relative
else:
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import active_quality_gate_evidence, ROOT, load_json, quality_gate_allows_acceptance_refresh, quality_gate_command_configured, quality_gate_evidence_step_count, repo_relative


SOURCE = ROOT / "data" / "render-graph" / "phase9-developer-tools-platform-acceptance-skeleton.json"
SOURCE_SCHEMA_PATH = ROOT / "schemas" / "render-graph" / "phase9-developer-tools-platform-acceptance-skeleton-source.schema.json"
PRESENTATION_POLICY = ROOT / "data" / "render-graph" / "phase9-developer-tools-platform-presentation-policy.json"
PRESENTATION_POLICY_SCHEMA = ROOT / "schemas" / "render-graph" / "phase9-developer-tools-platform-presentation-policy.schema.json"
OUTPUT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.json"
MARKDOWN_OUTPUT = ROOT / "build" / "qa" / "phase9-developer-tools-platform-acceptance-report.md"
SCHEMA_PATH = ROOT / "schemas" / "qa" / "phase9-developer-tools-platform-acceptance-report.schema.json"
SCHEMA_REF = repo_relative(SCHEMA_PATH)
SOURCE_SCHEMA_REF = "../../" + repo_relative(SOURCE_SCHEMA_PATH)
MILESTONE_ID = "phase-9-developer-tools-platform"
ACCEPTED_DEPENDENCIES = ["phase-8-vfx-sequencing"]
REQUIRED_GATES = ["tool-schema-validate", "tool-screenshot-smoke"]
PLATFORM_INVENTORY = ROOT / "docs" / "render-graph" / "developer-tools-platform-inventory.json"
ARTIFACT_MANIFEST = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-artifact-manifest.json"
COMMAND_MATRIX = ROOT / "docs" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json"
RUNNER_CAPABILITY_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-runner-capability-contract.json"
PREFLIGHT_REQUEST_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-execution-preflight-request-contract.json"
PREFLIGHT_FIXTURE_MATRIX = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-fixture-matrix.json"
PREFLIGHT_VALIDATOR_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json"
PREFLIGHT_VALIDATOR_CLI_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-cli-contract.json"
PREFLIGHT_REQUEST_INSTANCE_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-instance-contract.json"
PREFLIGHT_REQUEST_BATCH_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-request-batch-contract.json"
PREFLIGHT_BATCH_RESULT_ARTIFACT_MANIFEST = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-artifact-manifest.json"
PREFLIGHT_BATCH_RESULT_DIFF_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-batch-result-diff-contract.json"
PREFLIGHT_DIFF_SEMANTIC_POLICY_INDEX = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-index.json"
PREFLIGHT_DIFF_SEMANTIC_POLICY_SUMMARY = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-diff-semantic-policy-summary.json"
PHASE8_ACCEPTANCE_REPORT = ROOT / "build" / "qa" / "phase8-vfx-sequencing-acceptance-report.json"
QUALITY_GATE_REPORT = ROOT / "build" / "quality-gate" / "quality-gate-report.json"
QUALITY_GATE_MANIFEST = ROOT / "build" / "qa" / "quality-gate-run-manifest.json"


def gate(status: str, evidence: str, command: str) -> dict[str, str]:
    return {"status": status, "evidence": evidence, "command": command}


def normalize_command(command: str) -> str:
    return " ".join(command.replace("\\", "/").strip().split()).lower()


def command_hash(command: str) -> str:
    return hashlib.sha256(normalize_command(command).encode("utf-8")).hexdigest()


def policy_rows_digest(rows: list[dict[str, Any]]) -> str:
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def policy_rows_digest_provenance(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "algorithm": "sha256",
        "canonicalization": "json.dumps(sort_keys=True,separators=(',',':'))",
        "digestSource": "validatorGatePolicy.rows",
        "rowCount": len(rows),
    }


POLICY_ROWS_DIGEST_CHECK_COMMAND = "python tools/render_graph/generate_phase9_developer_tools_platform_acceptance_report.py --check-policy-digest"


def load_presentation_policy() -> dict[str, Any]:
    return load_json(PRESENTATION_POLICY)


def validate_presentation_policy(policy: dict[str, Any] | None = None) -> list[str]:
    data = policy or load_presentation_policy()
    errors = validate_schema_subset(data, load_json(PRESENTATION_POLICY_SCHEMA), "phase9DeveloperToolsPlatformPresentationPolicy")
    if data.get("$schema") != "../../" + repo_relative(PRESENTATION_POLICY_SCHEMA):
        errors.append("phase9DeveloperToolsPlatformPresentationPolicy.$schema must match presentation policy schema")
    for collection_name in ("fields", "policyDigestFields"):
        fields = data.get("cliSummary", {}).get(collection_name, [])
        keys = [field.get("key") for field in fields if isinstance(field, dict)]
        if len(keys) != len(set(keys)):
            errors.append(f"phase9DeveloperToolsPlatformPresentationPolicy.cliSummary.{collection_name} keys must be unique")
    return errors


def pass_or_blocked_gate_ids(source: dict[str, Any] | None = None) -> list[str]:
    if source is None:
        source = load_json(SOURCE)
    return list(source.get("validatorGatePolicy", {}).get("passOrBlockedGateIds", []))


def validate_pass_or_blocked_gate_policy(source: dict[str, Any], gate_names: set[str]) -> list[str]:
    errors: list[str] = []
    for gate_name in pass_or_blocked_gate_ids(source):
        if gate_name not in gate_names:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds unknown gate {gate_name}")
    return errors


def _status_for(task_export: dict[str, Any], task_id: str) -> str:
    task_config = task_export.get("taskExport", {})
    return task_config.get("statusOverrides", {}).get(task_id, task_config.get("defaultStatus", "unknown"))


def validate_source(source: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(source, load_json(SOURCE_SCHEMA_PATH), "phase9DeveloperToolsPlatformAcceptanceSkeletonSource")
    if source.get("$schema") != SOURCE_SCHEMA_REF:
        errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.$schema must be {SOURCE_SCHEMA_REF}")
    roadmap = source.get("roadmap", {})
    if roadmap.get("phase") != MILESTONE_ID:
        errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.roadmap.phase must be {MILESTONE_ID}")
    if roadmap.get("requiredAcceptedDependencies") != ACCEPTED_DEPENDENCIES:
        errors.append(
            "phase9DeveloperToolsPlatformAcceptanceSkeletonSource.roadmap.requiredAcceptedDependencies must be "
            f"{ACCEPTED_DEPENDENCIES}"
        )
    if roadmap.get("acceptanceGates") != REQUIRED_GATES:
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.roadmap.acceptanceGates must match Phase 9 gates")
    policy = source.get("policy", {})
    for key in (
        "readyToAccept",
        "developerToolRuntimeBehaviorChanged",
        "screenshotRuntimeBehaviorChanged",
        "toolRuntimeAuthoritative",
        "captureExecutionAllowed",
        "researchOnlyFeaturesAllowed",
        "generatedRuntimeHeaderChangeAllowed",
    ):
        if policy.get(key) is not False:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.policy.{key} must be false")
    for key in (
        "roadmapStatusMustRemainPlanned",
        "blockedReportMustPassValidation",
        "backendParityEvidenceRequiredBeforeAcceptance",
        "realScreenshotArtifactsRequiredBeforeAcceptance",
        "broadHardwareOnly",
        "webgpuProductBaselineRequired",
        "commercialShippingFeaturesOnly",
    ):
        if policy.get(key) is not True:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.policy.{key} must be true")
    evidence_ids = [row.get("id") for row in source.get("requiredEvidenceRows", [])]
    if len(evidence_ids) != len(set(evidence_ids)):
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.requiredEvidenceRows contains duplicate ids")
    if len(evidence_ids) < 4:
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.requiredEvidenceRows must include at least four rows")
    blocker_ids = [row.get("id") for row in source.get("blockerRows", [])]
    if len(blocker_ids) != len(set(blocker_ids)):
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.blockerRows contains duplicate ids")
    if len(blocker_ids) < 4:
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.blockerRows must include at least four blockers")
    gate_ids = [row.get("id") for row in source.get("readinessGates", [])]
    for gate_id in ("runtime-unchanged", "tool-schema-validate", "tool-screenshot-smoke"):
        if gate_id not in gate_ids:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.readinessGates missing {gate_id}")
    if not any(row.get("status") == "blocked" for row in source.get("readinessGates", [])):
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.readinessGates must include a blocked gate")
    policy_gate_ids = pass_or_blocked_gate_ids(source)
    if len(policy_gate_ids) != len(set(policy_gate_ids)):
        errors.append("phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds contains duplicate ids")
    for gate_id in ("roadmapMilestone", "screenshotSmokePreflightDiffSemanticPolicySummary", "qualityGate", "reportContract"):
        if gate_id not in policy_gate_ids:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceSkeletonSource.validatorGatePolicy.passOrBlockedGateIds missing {gate_id}")
    return errors


def milestone_record() -> tuple[dict[str, Any], list[str]]:
    phases = load_json(ROOT / "data" / "roadmap" / "phases.json")
    task_export = load_json(ROOT / "data" / "roadmap" / "task-export.json")
    for phase in phases.get("phases", []):
        for milestone in phase.get("milestones", []):
            if milestone.get("id") != MILESTONE_ID:
                continue
            roadmap_status = _status_for(task_export, MILESTONE_ID)
            gates = milestone.get("acceptanceGates", [])
            errors: list[str] = []
            if gates != REQUIRED_GATES:
                errors.append(f"{MILESTONE_ID}.acceptanceGates must be {REQUIRED_GATES}: {gates}")
            if roadmap_status != "planned":
                errors.append(f"{MILESTONE_ID} roadmap status must remain planned until acceptance: {roadmap_status}")
            for dependency in ACCEPTED_DEPENDENCIES:
                if _status_for(task_export, dependency) != "accepted":
                    errors.append(f"{dependency} dependency must be accepted before Phase 9 acceptance")
            return {
                "id": MILESTONE_ID,
                "roadmapStatus": roadmap_status,
                "readyToAccept": False,
                "developerToolRuntimeBehaviorChanged": False,
                "screenshotRuntimeBehaviorChanged": False,
                "runtimeReadyTools": 0,
                "runtimeReadyWorkflows": 0,
                "runtimeReadyBackends": 0,
                "runtimeReadyScenarios": 0,
                "executableCommandRows": 0,
                "acceptanceGates": gates,
            }, errors
    return {
        "id": MILESTONE_ID,
        "roadmapStatus": "missing",
        "readyToAccept": False,
        "developerToolRuntimeBehaviorChanged": False,
        "screenshotRuntimeBehaviorChanged": False,
        "runtimeReadyTools": 0,
        "runtimeReadyWorkflows": 0,
        "runtimeReadyBackends": 0,
        "runtimeReadyScenarios": 0,
        "executableCommandRows": 0,
        "acceptanceGates": [],
    }, [f"missing roadmap milestone: {MILESTONE_ID}"]


def _load_existing(path: Path) -> tuple[dict[str, Any], list[str]]:
    if not path.exists():
        return {}, [f"missing required Phase 9 evidence: {repo_relative(path)}"]
    return load_json(path), []


def quality_gate() -> tuple[str, str, int]:
    active_gate = active_quality_gate_evidence()
    if active_gate:
        return "pass", active_gate[1], active_gate[2]
    if not QUALITY_GATE_REPORT.exists() or not QUALITY_GATE_MANIFEST.exists():
        active_gate = active_quality_gate_evidence()
        if active_gate:
            return "pass", active_gate[1], active_gate[2]
        return "fail", "quality gate report or run manifest is missing", 0
    report = load_json(QUALITY_GATE_REPORT)
    manifest = load_json(QUALITY_GATE_MANIFEST)
    self_check_configured = all(
        quality_gate_command_configured(script)
        for script in [
            "generate_screenshot_smoke_runner_capability_contract.py",
            "generate_screenshot_smoke_execution_preflight_request_contract.py",
            "generate_screenshot_smoke_preflight_request_fixture_matrix.py",
            "generate_screenshot_smoke_preflight_validator_contract.py",
            "generate_screenshot_smoke_preflight_validator_cli_contract.py",
            "generate_screenshot_smoke_preflight_request_instance_contract.py",
            "generate_screenshot_smoke_preflight_request_batch_contract.py",
            "generate_screenshot_smoke_preflight_batch_result_artifact_manifest.py",
            "generate_screenshot_smoke_preflight_batch_result_diff_contract.py",
            "generate_screenshot_smoke_preflight_diff_semantic_policy_index.py",
            "generate_screenshot_smoke_preflight_diff_semantic_policy_summary.py",
            "generate_phase9_developer_tools_platform_acceptance_report.py",
        ]
    )
    step_count = quality_gate_evidence_step_count(report)
    ok = quality_gate_allows_acceptance_refresh(report, manifest) and self_check_configured
    return (
        "pass" if ok else "blocked",
        f"quality gate report and manifest are non-failing evidence with {step_count} steps; Phase 9 self-check configured: {self_check_configured}",
        step_count,
    )


def build_report() -> dict[str, Any]:
    source = load_json(SOURCE)
    source_errors = validate_source(source)
    milestone, milestone_errors = milestone_record()
    platform, platform_errors = _load_existing(PLATFORM_INVENTORY)
    artifact_manifest, artifact_errors = _load_existing(ARTIFACT_MANIFEST)
    command_matrix, matrix_errors = _load_existing(COMMAND_MATRIX)
    runner_contract, runner_errors = _load_existing(RUNNER_CAPABILITY_CONTRACT)
    preflight_contract, preflight_errors = _load_existing(PREFLIGHT_REQUEST_CONTRACT)
    preflight_fixtures, preflight_fixture_errors = _load_existing(PREFLIGHT_FIXTURE_MATRIX)
    preflight_validator, preflight_validator_errors = _load_existing(PREFLIGHT_VALIDATOR_CONTRACT)
    preflight_validator_cli, preflight_validator_cli_errors = _load_existing(PREFLIGHT_VALIDATOR_CLI_CONTRACT)
    preflight_request_instances, preflight_request_instance_errors = _load_existing(PREFLIGHT_REQUEST_INSTANCE_CONTRACT)
    preflight_request_batches, preflight_request_batch_errors = _load_existing(PREFLIGHT_REQUEST_BATCH_CONTRACT)
    preflight_batch_result_artifacts, preflight_batch_result_artifact_errors = _load_existing(PREFLIGHT_BATCH_RESULT_ARTIFACT_MANIFEST)
    preflight_batch_result_diff, preflight_batch_result_diff_errors = _load_existing(PREFLIGHT_BATCH_RESULT_DIFF_CONTRACT)
    preflight_diff_semantic_policy, preflight_diff_semantic_policy_errors = _load_existing(PREFLIGHT_DIFF_SEMANTIC_POLICY_INDEX)
    preflight_diff_semantic_policy_summary, preflight_diff_semantic_policy_summary_errors = _load_existing(PREFLIGHT_DIFF_SEMANTIC_POLICY_SUMMARY)
    phase8, phase8_errors = _load_existing(PHASE8_ACCEPTANCE_REPORT)
    quality_status, quality_evidence, quality_steps = quality_gate()

    platform_counts = platform.get("counts", {})
    artifact_counts = artifact_manifest.get("counts", {})
    matrix_counts = command_matrix.get("counts", {})
    runner_counts = runner_contract.get("counts", {})
    preflight_counts = preflight_contract.get("counts", {})
    preflight_fixture_counts = preflight_fixtures.get("counts", {})
    preflight_validator_counts = preflight_validator.get("counts", {})
    preflight_validator_cli_counts = preflight_validator_cli.get("counts", {})
    preflight_request_instance_counts = preflight_request_instances.get("counts", {})
    preflight_request_batch_counts = preflight_request_batches.get("counts", {})
    preflight_batch_result_artifact_counts = preflight_batch_result_artifacts.get("counts", {})
    preflight_batch_result_diff_counts = preflight_batch_result_diff.get("counts", {})
    preflight_diff_semantic_policy_counts = preflight_diff_semantic_policy.get("counts", {})
    preflight_diff_semantic_policy_summary_counts = preflight_diff_semantic_policy_summary.get("counts", {})
    preflight_diff_semantic_policy_summary_reason_rows = preflight_diff_semantic_policy_summary.get("gateReasons", [])
    preflight_diff_semantic_policy_summary_reason_pass_rows = [
        row for row in preflight_diff_semantic_policy_summary_reason_rows if row.get("status") is True
    ]
    preflight_diff_semantic_policy_summary_reason_source_field_rows = sum(
        len(row.get("sourceFields", [])) for row in preflight_diff_semantic_policy_summary_reason_rows
    )
    phase8_ok = phase8.get("status") == "pass" and phase8.get("milestone", {}).get("roadmapStatus") == "accepted"
    gates = {
        "roadmapMilestone": gate(
            "pass" if not milestone_errors else "fail",
            "Phase 9 exists, remains planned, Phase 8 dependency is accepted, and gates match",
            "python tools/roadmap/validate_roadmap.py",
        ),
        "acceptedDependency": gate(
            "pass" if phase8_ok and not phase8_errors else "fail",
            "Phase 8 is accepted before Phase 9 acceptance skeleton",
            "python tools/render_graph/generate_phase8_vfx_sequencing_acceptance_report.py --check",
        ),
        "developerToolsPlatformInventory": gate(
            "pass" if platform_counts.get("screenshotSmokeWorkflows", 0) >= 1 and platform_counts.get("runtimeReadyTools") == 0 else "fail",
            f"{platform_counts.get('toolRows', 0)} tool row(s), {platform_counts.get('workflowRows', 0)} workflow row(s)",
            "python tools/render_graph/generate_developer_tools_platform_inventory.py --check",
        ),
        "screenshotSmokeArtifactManifest": gate(
            "pass" if artifact_counts.get("matrixCells") == 27 and artifact_counts.get("runtimeReadyScenarios") == 0 else "fail",
            f"{artifact_counts.get('captureArtifactRows', 0)} capture artifact row(s), {artifact_counts.get('matrixCells', 0)} base matrix cell(s)",
            "python tools/render_graph/generate_developer_tools_screenshot_smoke_artifact_manifest.py --check",
        ),
        "screenshotSmokeCommandMatrix": gate(
            "pass" if matrix_counts.get("commandRows") == 648 and matrix_counts.get("executableRows") == 0 else "fail",
            f"{matrix_counts.get('commandRows', 0)} command row(s), {matrix_counts.get('executableRows', 0)} executable row(s)",
            "python tools/render_graph/generate_developer_tools_screenshot_smoke_command_matrix.py --check",
        ),
        "screenshotSmokeRunnerCapabilityContract": gate(
            "pass"
            if runner_counts.get("capabilityRows") == 12
            and runner_counts.get("implementedExecutionCapabilities") == 0
            and runner_counts.get("artifactWriteCapabilitiesEnabled") == 0
            else "fail",
            (
                f"{runner_counts.get('capabilityRows', 0)} capability row(s), "
                f"{runner_counts.get('implementedExecutionCapabilities', 0)} implemented execution capability row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_runner_capability_contract.py --check",
        ),
        "screenshotSmokeExecutionPreflightRequestContract": gate(
            "pass"
            if preflight_counts.get("requestFieldRows") == 16
            and preflight_counts.get("allowUnknownRows") == 3
            and preflight_counts.get("executablePreflightRows") == 0
            and preflight_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_counts.get('requestFieldRows', 0)} request field row(s), "
                f"{preflight_counts.get('allowUnknownRows', 0)} allow-unknown row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_execution_preflight_request_contract.py --check",
        ),
        "screenshotSmokePreflightRequestFixtureMatrix": gate(
            "pass"
            if preflight_fixture_counts.get("fixtureRows") == 12
            and preflight_fixture_counts.get("positiveFixtureRows") == 4
            and preflight_fixture_counts.get("negativeFixtureRows") == 8
            and preflight_fixture_counts.get("expectedErrorRows") == 8
            and preflight_fixture_counts.get("executableFixtureRows") == 0
            and preflight_fixture_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_fixture_counts.get('fixtureRows', 0)} fixture row(s), "
                f"{preflight_fixture_counts.get('negativeFixtureRows', 0)} negative fixture row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_request_fixture_matrix.py --check",
        ),
        "screenshotSmokePreflightValidatorContract": gate(
            "pass"
            if preflight_validator_counts.get("validationRuleRows") == 8
            and preflight_validator_counts.get("validatorResultRows") == 12
            and preflight_validator_counts.get("passResultRows") == 4
            and preflight_validator_counts.get("failResultRows") == 8
            and preflight_validator_counts.get("executableValidatorRows") == 0
            and preflight_validator_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_validator_counts.get('validationRuleRows', 0)} validator rule row(s), "
                f"{preflight_validator_counts.get('validatorResultRows', 0)} fixture result row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_validator_contract.py --check",
        ),
        "screenshotSmokePreflightValidatorCliContract": gate(
            "pass"
            if preflight_validator_cli_counts.get("cliRows") == 4
            and preflight_validator_cli_counts.get("positiveCliRows") == 2
            and preflight_validator_cli_counts.get("negativeCliRows") == 2
            and preflight_validator_cli_counts.get("executableCliRows") == 0
            and preflight_validator_cli_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_validator_cli_counts.get('cliRows', 0)} CLI row(s), "
                f"{preflight_validator_cli_counts.get('negativeCliRows', 0)} negative CLI row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_validator_cli_contract.py --check",
        ),
        "screenshotSmokePreflightRequestInstanceContract": gate(
            "pass"
            if preflight_request_instance_counts.get("requestRows") == 2
            and preflight_request_instance_counts.get("positiveRequestRows") == 1
            and preflight_request_instance_counts.get("negativeRequestRows") == 1
            and preflight_request_instance_counts.get("executableRequestRows") == 0
            and preflight_request_instance_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_request_instance_counts.get('requestRows', 0)} request instance row(s), "
                f"{preflight_request_instance_counts.get('negativeRequestRows', 0)} negative request row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_request_instance_contract.py --check",
        ),
        "screenshotSmokePreflightRequestBatchContract": gate(
            "pass"
            if preflight_request_batch_counts.get("batchRows") == 1
            and preflight_request_batch_counts.get("requestRowsReferenced") == 2
            and preflight_request_batch_counts.get("negativeBatchRows") == 1
            and preflight_request_batch_counts.get("executableBatchRows") == 0
            and preflight_request_batch_counts.get("artifactWriteRowsEnabled") == 0
            else "fail",
            (
                f"{preflight_request_batch_counts.get('batchRows', 0)} batch row(s), "
                f"{preflight_request_batch_counts.get('requestRowsReferenced', 0)} referenced request row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_request_batch_contract.py --check",
        ),
        "screenshotSmokePreflightBatchResultArtifactManifest": gate(
            "pass"
            if preflight_batch_result_artifact_counts.get("resultArtifactRows") == 1
            and preflight_batch_result_artifact_counts.get("persistedDryRunRows") == 1
            and preflight_batch_result_artifact_counts.get("captureArtifactRows") == 0
            and preflight_batch_result_artifact_counts.get("rendererArtifactWriteRows") == 0
            else "fail",
            (
                f"{preflight_batch_result_artifact_counts.get('resultArtifactRows', 0)} result artifact row(s), "
                f"{preflight_batch_result_artifact_counts.get('persistedDryRunRows', 0)} persisted dry-run row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_batch_result_artifact_manifest.py --check",
        ),
        "screenshotSmokePreflightBatchResultDiffContract": gate(
            "pass"
            if preflight_batch_result_diff_counts.get("diffRows") == 1
            and preflight_batch_result_diff_counts.get("semanticDifferenceRows") == 0
            and preflight_batch_result_diff_counts.get("acceptedDifferenceRows") == 0
            and preflight_batch_result_diff_counts.get("semanticKeyRows") >= 6
            and preflight_batch_result_diff_counts.get("negativeFixtureCoverageRows") >= 4
            and preflight_batch_result_diff_counts.get("negativeFixtureRows") >= 4
            and preflight_batch_result_diff_counts.get("rejectedNegativeFixtureRows") >= 4
            and preflight_batch_result_diff_counts.get("captureExecutionRows") == 0
            and preflight_batch_result_diff_counts.get("rendererArtifactWriteRows") == 0
            else "fail",
            (
                f"{preflight_batch_result_diff_counts.get('diffRows', 0)} diff row(s), "
                f"{preflight_batch_result_diff_counts.get('semanticDifferenceRows', 0)} semantic difference row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py --check",
        ),
        "screenshotSmokePreflightDiffSemanticPolicyIndex": gate(
            "pass"
            if preflight_diff_semantic_policy_counts.get("semanticKeyRows") >= 6
            and preflight_diff_semantic_policy_counts.get("negativeCoverageRequiredRows") >= 4
            and preflight_diff_semantic_policy_counts.get("negativeFixtureCoverageRows") >= 4
            and preflight_diff_semantic_policy_counts.get("uncoveredRequiredRows") == 0
            and preflight_diff_semantic_policy_counts.get("captureExecutionRows") == 0
            and preflight_diff_semantic_policy_counts.get("rendererArtifactWriteRows") == 0
            else "fail",
            (
                f"{preflight_diff_semantic_policy_counts.get('semanticKeyRows', 0)} semantic key row(s), "
                f"{preflight_diff_semantic_policy_counts.get('negativeFixtureCoverageRows', 0)} coverage row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_index.py --check",
        ),
        "screenshotSmokePreflightDiffSemanticPolicySummary": gate(
            "pass"
            if preflight_diff_semantic_policy_summary.get("status") == "pass"
            and preflight_diff_semantic_policy_summary_counts.get("semanticKeyRows") >= 6
            and preflight_diff_semantic_policy_summary_counts.get("negativeCoverageRequiredRows") >= 4
            and preflight_diff_semantic_policy_summary_counts.get("negativeFixtureCoverageRows") >= 4
            and preflight_diff_semantic_policy_summary_counts.get("uncoveredRequiredRows") == 0
            and preflight_diff_semantic_policy_summary_counts.get("hashProvenanceRows") == 3
            and preflight_diff_semantic_policy_summary_counts.get("captureExecutionRows") == 0
            and preflight_diff_semantic_policy_summary_counts.get("rendererArtifactWriteRows") == 0
            and len(preflight_diff_semantic_policy_summary_reason_rows) == 5
            and len(preflight_diff_semantic_policy_summary_reason_pass_rows) == 5
            and preflight_diff_semantic_policy_summary_reason_source_field_rows >= 8
            else "fail",
            (
                f"{preflight_diff_semantic_policy_summary_counts.get('semanticKeyRows', 0)} summary semantic key row(s), "
                f"{len(preflight_diff_semantic_policy_summary_reason_pass_rows)} passing summary reason row(s)"
            ),
            "python tools/render_graph/generate_screenshot_smoke_preflight_diff_semantic_policy_summary.py --check",
        ),
        "captureExecution": gate(
            "blocked",
            "capture execution is intentionally blocked until runner capabilities, preflight request validation, fixture validation, validator reports, CLI dry-run surface, request instances, batch manifests, persisted dry-run result artifacts, diff evidence, and real capture artifacts exist",
            "python tools/screenshot_smoke.py --dry-run --backend vulkan --mode color-screenshot",
        ),
        "qualityGate": gate(quality_status, quality_evidence, "python tools/quality_gate.py"),
        "reportContract": gate("pass", "blocked acceptance report is schema-valid and intentionally not promotable", "python tools/check_report_contract.py"),
    }

    milestone["runtimeReadyTools"] = int(platform_counts.get("runtimeReadyTools", 0))
    milestone["runtimeReadyWorkflows"] = int(platform_counts.get("runtimeReadyWorkflows", 0))
    milestone["runtimeReadyBackends"] = int(platform_counts.get("runtimeReadyBackends", 0))
    milestone["runtimeReadyScenarios"] = int(artifact_counts.get("runtimeReadyScenarios", 0))
    milestone["executableCommandRows"] = int(matrix_counts.get("executableRows", 0))
    errors = [
        *source_errors,
        *milestone_errors,
        *platform_errors,
        *artifact_errors,
        *matrix_errors,
        *runner_errors,
        *preflight_errors,
        *preflight_fixture_errors,
        *preflight_validator_errors,
        *preflight_validator_cli_errors,
        *preflight_request_instance_errors,
        *preflight_request_batch_errors,
        *preflight_batch_result_artifact_errors,
        *preflight_batch_result_diff_errors,
        *preflight_diff_semantic_policy_errors,
        *preflight_diff_semantic_policy_summary_errors,
        *phase8_errors,
    ]
    errors.extend(f"{name}: {row['evidence']}" for name, row in gates.items() if row["status"] == "fail")
    errors.extend(validate_pass_or_blocked_gate_policy(source, set(gates)))
    policy_gate_ids = pass_or_blocked_gate_ids(source)
    policy_generated_gate_rows = sum(1 for gate_id in policy_gate_ids if gate_id in gates)
    policy_missing_generated_gate_rows = len(policy_gate_ids) - policy_generated_gate_rows
    policy_command_rows = sum(1 for gate_id in policy_gate_ids if gates.get(gate_id, {}).get("command"))
    policy_missing_command_rows = sum(1 for gate_id in policy_gate_ids if gate_id not in gates or "command" not in gates[gate_id])
    policy_blank_command_rows = sum(1 for gate_id in policy_gate_ids if gate_id in gates and not gates[gate_id].get("command"))
    policy_statuses = [gates.get(gate_id, {}).get("status") for gate_id in policy_gate_ids]
    policy_pass_rows = sum(1 for status in policy_statuses if status == "pass")
    policy_blocked_rows = sum(1 for status in policy_statuses if status == "blocked")
    policy_fail_rows = sum(1 for status in policy_statuses if status == "fail")
    policy_missing_status_rows = sum(1 for status in policy_statuses if status is None)
    policy_rows = [
        {
            "gateId": gate_id,
            "status": gates.get(gate_id, {}).get("status", "missing"),
            "command": gates.get(gate_id, {}).get("command", ""),
            "normalizedCommand": normalize_command(gates.get(gate_id, {}).get("command", "")),
            "commandHash": command_hash(gates.get(gate_id, {}).get("command", "")),
            "hasGeneratedGate": gate_id in gates,
            "hasCommand": bool(gates.get(gate_id, {}).get("command")),
        }
        for gate_id in policy_gate_ids
    ]
    policy_normalized_command_rows = sum(1 for row in policy_rows if row["normalizedCommand"])
    policy_command_hash_rows = sum(1 for row in policy_rows if row["commandHash"])

    return {
        "$schema": SCHEMA_REF,
        "status": "blocked",
        "milestone": milestone,
        "gates": gates,
        "validatorGatePolicy": {
            "source": repo_relative(SOURCE),
            "passOrBlockedGateIds": pass_or_blocked_gate_ids(source),
            "rows": policy_rows,
            "rowsDigest": policy_rows_digest(policy_rows),
            "rowsDigestProvenance": policy_rows_digest_provenance(policy_rows),
            "rowsDigestCheckCommand": POLICY_ROWS_DIGEST_CHECK_COMMAND,
        },
        "counts": {
            "toolRows": platform_counts.get("toolRows", 0),
            "workflowRows": platform_counts.get("workflowRows", 0),
            "artifactRows": platform_counts.get("artifactRows", 0),
            "backendParityRows": platform_counts.get("backendParityRows", 0),
            "captureArtifactRows": artifact_counts.get("captureArtifactRows", 0),
            "metadataRows": artifact_counts.get("metadataRows", 0),
            "viewportRows": artifact_counts.get("viewportRows", 0),
            "scenarioRows": artifact_counts.get("scenarioRows", 0),
            "captureModes": matrix_counts.get("captureModes", 0),
            "commandRows": matrix_counts.get("commandRows", 0),
            "blockedCommandRows": matrix_counts.get("blockedRows", 0),
            "executableCommandRows": matrix_counts.get("executableRows", 0),
            "runnerCapabilityRows": runner_counts.get("capabilityRows", 0),
            "runnerImplementedExecutionCapabilities": runner_counts.get("implementedExecutionCapabilities", 0),
            "runnerArtifactWriteCapabilitiesEnabled": runner_counts.get("artifactWriteCapabilitiesEnabled", 0),
            "preflightRequestFieldRows": preflight_counts.get("requestFieldRows", 0),
            "preflightAllowUnknownRows": preflight_counts.get("allowUnknownRows", 0),
            "preflightExecutableRows": preflight_counts.get("executablePreflightRows", 0),
            "preflightArtifactWriteRowsEnabled": preflight_counts.get("artifactWriteRowsEnabled", 0),
            "preflightFixtureRows": preflight_fixture_counts.get("fixtureRows", 0),
            "preflightPositiveFixtureRows": preflight_fixture_counts.get("positiveFixtureRows", 0),
            "preflightNegativeFixtureRows": preflight_fixture_counts.get("negativeFixtureRows", 0),
            "preflightExpectedErrorRows": preflight_fixture_counts.get("expectedErrorRows", 0),
            "preflightExecutableFixtureRows": preflight_fixture_counts.get("executableFixtureRows", 0),
            "preflightArtifactWriteFixtureRowsEnabled": preflight_fixture_counts.get("artifactWriteRowsEnabled", 0),
            "preflightValidatorRuleRows": preflight_validator_counts.get("validationRuleRows", 0),
            "preflightValidatorResultRows": preflight_validator_counts.get("validatorResultRows", 0),
            "preflightValidatorPassRows": preflight_validator_counts.get("passResultRows", 0),
            "preflightValidatorFailRows": preflight_validator_counts.get("failResultRows", 0),
            "preflightValidatorExecutableRows": preflight_validator_counts.get("executableValidatorRows", 0),
            "preflightValidatorArtifactWriteRowsEnabled": preflight_validator_counts.get("artifactWriteRowsEnabled", 0),
            "preflightValidatorCliRows": preflight_validator_cli_counts.get("cliRows", 0),
            "preflightValidatorPositiveCliRows": preflight_validator_cli_counts.get("positiveCliRows", 0),
            "preflightValidatorNegativeCliRows": preflight_validator_cli_counts.get("negativeCliRows", 0),
            "preflightValidatorExecutableCliRows": preflight_validator_cli_counts.get("executableCliRows", 0),
            "preflightValidatorArtifactWriteCliRowsEnabled": preflight_validator_cli_counts.get("artifactWriteRowsEnabled", 0),
            "preflightRequestInstanceRows": preflight_request_instance_counts.get("requestRows", 0),
            "preflightPositiveRequestInstanceRows": preflight_request_instance_counts.get("positiveRequestRows", 0),
            "preflightNegativeRequestInstanceRows": preflight_request_instance_counts.get("negativeRequestRows", 0),
            "preflightExecutableRequestInstanceRows": preflight_request_instance_counts.get("executableRequestRows", 0),
            "preflightArtifactWriteRequestInstanceRowsEnabled": preflight_request_instance_counts.get("artifactWriteRowsEnabled", 0),
            "preflightRequestBatchRows": preflight_request_batch_counts.get("batchRows", 0),
            "preflightRequestBatchReferencedRows": preflight_request_batch_counts.get("requestRowsReferenced", 0),
            "preflightNegativeRequestBatchRows": preflight_request_batch_counts.get("negativeBatchRows", 0),
            "preflightExecutableRequestBatchRows": preflight_request_batch_counts.get("executableBatchRows", 0),
            "preflightArtifactWriteRequestBatchRowsEnabled": preflight_request_batch_counts.get("artifactWriteRowsEnabled", 0),
            "preflightBatchResultArtifactRows": preflight_batch_result_artifact_counts.get("resultArtifactRows", 0),
            "preflightBatchPersistedDryRunRows": preflight_batch_result_artifact_counts.get("persistedDryRunRows", 0),
            "preflightBatchCaptureArtifactRows": preflight_batch_result_artifact_counts.get("captureArtifactRows", 0),
            "preflightBatchRendererArtifactWriteRows": preflight_batch_result_artifact_counts.get("rendererArtifactWriteRows", 0),
            "preflightBatchResultDiffRows": preflight_batch_result_diff_counts.get("diffRows", 0),
            "preflightBatchSemanticKeyRows": preflight_batch_result_diff_counts.get("semanticKeyRows", 0),
            "preflightBatchNegativeDiffCoverageRows": preflight_batch_result_diff_counts.get("negativeFixtureCoverageRows", 0),
            "preflightDiffSemanticPolicyKeyRows": preflight_diff_semantic_policy_counts.get("semanticKeyRows", 0),
            "preflightDiffSemanticPolicyRequiredCoverageRows": preflight_diff_semantic_policy_counts.get("negativeCoverageRequiredRows", 0),
            "preflightDiffSemanticPolicyCoverageRows": preflight_diff_semantic_policy_counts.get("negativeFixtureCoverageRows", 0),
            "preflightDiffSemanticPolicyUncoveredRequiredRows": preflight_diff_semantic_policy_counts.get("uncoveredRequiredRows", 0),
            "preflightDiffSemanticPolicyCaptureExecutionRows": preflight_diff_semantic_policy_counts.get("captureExecutionRows", 0),
            "preflightDiffSemanticPolicyRendererArtifactWriteRows": preflight_diff_semantic_policy_counts.get("rendererArtifactWriteRows", 0),
            "preflightDiffSemanticPolicySummaryKeyRows": preflight_diff_semantic_policy_summary_counts.get("semanticKeyRows", 0),
            "preflightDiffSemanticPolicySummaryRequiredCoverageRows": preflight_diff_semantic_policy_summary_counts.get("negativeCoverageRequiredRows", 0),
            "preflightDiffSemanticPolicySummaryCoverageRows": preflight_diff_semantic_policy_summary_counts.get("negativeFixtureCoverageRows", 0),
            "preflightDiffSemanticPolicySummaryUncoveredRequiredRows": preflight_diff_semantic_policy_summary_counts.get("uncoveredRequiredRows", 0),
            "preflightDiffSemanticPolicySummaryHashProvenanceRows": preflight_diff_semantic_policy_summary_counts.get("hashProvenanceRows", 0),
            "preflightDiffSemanticPolicySummaryCaptureExecutionRows": preflight_diff_semantic_policy_summary_counts.get("captureExecutionRows", 0),
            "preflightDiffSemanticPolicySummaryRendererArtifactWriteRows": preflight_diff_semantic_policy_summary_counts.get("rendererArtifactWriteRows", 0),
            "preflightDiffSemanticPolicySummaryReasonRows": len(preflight_diff_semantic_policy_summary_reason_rows),
            "preflightDiffSemanticPolicySummaryPassingReasonRows": len(preflight_diff_semantic_policy_summary_reason_pass_rows),
            "preflightDiffSemanticPolicySummaryReasonSourceFieldRows": preflight_diff_semantic_policy_summary_reason_source_field_rows,
            "preflightBatchSemanticDifferenceRows": preflight_batch_result_diff_counts.get("semanticDifferenceRows", 0),
            "preflightBatchAcceptedDifferenceRows": preflight_batch_result_diff_counts.get("acceptedDifferenceRows", 0),
            "preflightBatchNegativeDiffFixtureRows": preflight_batch_result_diff_counts.get("negativeFixtureRows", 0),
            "preflightBatchRejectedNegativeDiffFixtureRows": preflight_batch_result_diff_counts.get("rejectedNegativeFixtureRows", 0),
            "preflightBatchNegativeDiffFixtureSemanticDifferenceRows": preflight_batch_result_diff_counts.get("negativeFixtureSemanticDifferenceRows", 0),
            "preflightBatchDiffCaptureExecutionRows": preflight_batch_result_diff_counts.get("captureExecutionRows", 0),
            "preflightBatchDiffRendererArtifactWriteRows": preflight_batch_result_diff_counts.get("rendererArtifactWriteRows", 0),
            "validatorGatePolicyRows": len(policy_gate_ids),
            "validatorGatePolicyGeneratedGateRows": policy_generated_gate_rows,
            "validatorGatePolicyMissingGeneratedGateRows": policy_missing_generated_gate_rows,
            "validatorGatePolicyCommandRows": policy_command_rows,
            "validatorGatePolicyMissingCommandRows": policy_missing_command_rows,
            "validatorGatePolicyBlankCommandRows": policy_blank_command_rows,
            "validatorGatePolicyCommandTableRows": len(policy_gate_ids),
            "validatorGatePolicyMaterializedRows": len(policy_rows),
            "validatorGatePolicyNormalizedCommandRows": policy_normalized_command_rows,
            "validatorGatePolicyCommandHashRows": policy_command_hash_rows,
            "validatorGatePolicyPassRows": policy_pass_rows,
            "validatorGatePolicyBlockedRows": policy_blocked_rows,
            "validatorGatePolicyFailRows": policy_fail_rows,
            "validatorGatePolicyMissingStatusRows": policy_missing_status_rows,
            "blockerRows": len(source.get("blockerRows", [])),
            "qualityGateSteps": quality_steps,
        },
        "artifacts": [
            repo_relative(SOURCE),
            repo_relative(PLATFORM_INVENTORY),
            repo_relative(ARTIFACT_MANIFEST),
            repo_relative(COMMAND_MATRIX),
            repo_relative(RUNNER_CAPABILITY_CONTRACT),
            repo_relative(PREFLIGHT_REQUEST_CONTRACT),
            repo_relative(PREFLIGHT_FIXTURE_MATRIX),
            repo_relative(PREFLIGHT_VALIDATOR_CONTRACT),
            repo_relative(PREFLIGHT_VALIDATOR_CLI_CONTRACT),
            repo_relative(PREFLIGHT_REQUEST_INSTANCE_CONTRACT),
            repo_relative(PREFLIGHT_REQUEST_BATCH_CONTRACT),
            repo_relative(PREFLIGHT_BATCH_RESULT_ARTIFACT_MANIFEST),
            repo_relative(PREFLIGHT_BATCH_RESULT_DIFF_CONTRACT),
            repo_relative(PREFLIGHT_DIFF_SEMANTIC_POLICY_INDEX),
            repo_relative(PREFLIGHT_DIFF_SEMANTIC_POLICY_SUMMARY),
            repo_relative(PHASE8_ACCEPTANCE_REPORT),
            repo_relative(QUALITY_GATE_REPORT),
            repo_relative(QUALITY_GATE_MANIFEST),
        ],
        "blockers": source.get("blockerRows", []),
        "errors": errors,
    }


def validate_report(report: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(report, load_json(SCHEMA_PATH), "phase9DeveloperToolsPlatformAcceptanceReport")
    source = load_json(SOURCE)
    errors.extend(validate_source(source))
    if report.get("$schema") != SCHEMA_REF:
        errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.$schema must be {SCHEMA_REF}")
    milestone = report.get("milestone", {})
    if report.get("status") != "blocked":
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.status must be blocked")
    if milestone.get("readyToAccept") is not False:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.readyToAccept must be false")
    if milestone.get("roadmapStatus") != "planned":
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.roadmapStatus must remain planned")
    for key in (
        "developerToolRuntimeBehaviorChanged",
        "screenshotRuntimeBehaviorChanged",
        "runtimeReadyTools",
        "runtimeReadyWorkflows",
        "runtimeReadyBackends",
        "runtimeReadyScenarios",
        "executableCommandRows",
    ):
        expected = False if key.endswith("BehaviorChanged") else 0
        if milestone.get(key) != expected:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.{key} must remain {str(expected).lower()}")
    if not report.get("blockers"):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.blockers must be non-empty")
    if report.get("gates", {}).get("captureExecution", {}).get("status") != "blocked":
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.captureExecution must be blocked")
    for gate_name in pass_or_blocked_gate_ids(source):
        if report.get("gates", {}).get(gate_name, {}).get("status") not in {"pass", "blocked"}:
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.{gate_name} must pass or be blocked")
    if report.get("validatorGatePolicy", {}).get("passOrBlockedGateIds") != pass_or_blocked_gate_ids(source):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.passOrBlockedGateIds must match source")
    policy_rows = report.get("validatorGatePolicy", {}).get("rows", [])
    if len(policy_rows) != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows must contain 18 rows")
    if [row.get("gateId") for row in policy_rows] != pass_or_blocked_gate_ids(source):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows must match source order")
    if report.get("validatorGatePolicy", {}).get("rowsDigest") != policy_rows_digest(policy_rows):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigest must match validatorGatePolicy.rows")
    digest_provenance = report.get("validatorGatePolicy", {}).get("rowsDigestProvenance", {})
    if digest_provenance.get("algorithm") != "sha256":
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.algorithm must be sha256")
    if digest_provenance.get("canonicalization") != "json.dumps(sort_keys=True,separators=(',',':'))":
        errors.append(
            "phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.canonicalization must describe canonical JSON"
        )
    if digest_provenance.get("digestSource") != "validatorGatePolicy.rows":
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.digestSource must be validatorGatePolicy.rows")
    if digest_provenance.get("rowCount") != len(policy_rows):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestProvenance.rowCount must match validatorGatePolicy.rows")
    if report.get("validatorGatePolicy", {}).get("rowsDigestCheckCommand") != POLICY_ROWS_DIGEST_CHECK_COMMAND:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rowsDigestCheckCommand must match policy digest check command")
    for row in policy_rows:
        gate_id = row.get("gateId")
        gate_row = report.get("gates", {}).get(gate_id, {})
        if row.get("status") != gate_row.get("status", "missing"):
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.status must match gate status")
        if row.get("command") != gate_row.get("command", ""):
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.command must match gate command")
        if row.get("normalizedCommand") != normalize_command(gate_row.get("command", "")):
            errors.append(
                f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.normalizedCommand must match normalized gate command"
            )
        if row.get("commandHash") != command_hash(gate_row.get("command", "")):
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.commandHash must match normalized gate command")
        if row.get("hasGeneratedGate") != (gate_id in report.get("gates", {})):
            errors.append(
                f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.hasGeneratedGate must match generated gate coverage"
            )
        if row.get("hasCommand") != bool(gate_row.get("command")):
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.rows.{gate_id}.hasCommand must match command coverage")
    if report.get("counts", {}).get("validatorGatePolicyRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyGeneratedGateRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyGeneratedGateRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyMissingGeneratedGateRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingGeneratedGateRows must remain 0")
    if report.get("counts", {}).get("validatorGatePolicyCommandRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyMissingCommandRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingCommandRows must remain 0")
    if report.get("counts", {}).get("validatorGatePolicyBlankCommandRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyBlankCommandRows must remain 0")
    if report.get("counts", {}).get("validatorGatePolicyCommandTableRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandTableRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyCommandTableRows") != report.get("counts", {}).get("validatorGatePolicyRows"):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandTableRows must match validatorGatePolicyRows")
    if report.get("counts", {}).get("validatorGatePolicyMaterializedRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMaterializedRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyMaterializedRows") != len(policy_rows):
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMaterializedRows must match validatorGatePolicy.rows")
    if report.get("counts", {}).get("validatorGatePolicyNormalizedCommandRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyNormalizedCommandRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyCommandHashRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyCommandHashRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyPassRows") != 18:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyPassRows must remain 18")
    if report.get("counts", {}).get("validatorGatePolicyBlockedRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyBlockedRows must remain 0")
    if report.get("counts", {}).get("validatorGatePolicyFailRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyFailRows must remain 0")
    if report.get("counts", {}).get("validatorGatePolicyMissingStatusRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicyMissingStatusRows must remain 0")
    if report.get("counts", {}).get("executableCommandRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.executableCommandRows must remain 0")
    if report.get("counts", {}).get("runnerImplementedExecutionCapabilities") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.runnerImplementedExecutionCapabilities must remain 0")
    if report.get("counts", {}).get("runnerArtifactWriteCapabilitiesEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.runnerArtifactWriteCapabilitiesEnabled must remain 0")
    if report.get("counts", {}).get("preflightExecutableRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRows must remain 0")
    if report.get("counts", {}).get("preflightArtifactWriteRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightExecutableFixtureRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableFixtureRows must remain 0")
    if report.get("counts", {}).get("preflightArtifactWriteFixtureRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteFixtureRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightValidatorExecutableRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorExecutableRows must remain 0")
    if report.get("counts", {}).get("preflightValidatorArtifactWriteRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorArtifactWriteRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightValidatorExecutableCliRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorExecutableCliRows must remain 0")
    if report.get("counts", {}).get("preflightValidatorArtifactWriteCliRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightValidatorArtifactWriteCliRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightExecutableRequestInstanceRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRequestInstanceRows must remain 0")
    if report.get("counts", {}).get("preflightArtifactWriteRequestInstanceRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRequestInstanceRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightExecutableRequestBatchRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightExecutableRequestBatchRows must remain 0")
    if report.get("counts", {}).get("preflightArtifactWriteRequestBatchRowsEnabled") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightArtifactWriteRequestBatchRowsEnabled must remain 0")
    if report.get("counts", {}).get("preflightBatchCaptureArtifactRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchCaptureArtifactRows must remain 0")
    if report.get("counts", {}).get("preflightBatchRendererArtifactWriteRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchRendererArtifactWriteRows must remain 0")
    if report.get("counts", {}).get("preflightBatchSemanticDifferenceRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchSemanticDifferenceRows must remain 0")
    if report.get("counts", {}).get("preflightBatchAcceptedDifferenceRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchAcceptedDifferenceRows must remain 0")
    if report.get("counts", {}).get("preflightBatchDiffCaptureExecutionRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchDiffCaptureExecutionRows must remain 0")
    if report.get("counts", {}).get("preflightBatchDiffRendererArtifactWriteRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightBatchDiffRendererArtifactWriteRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicyUncoveredRequiredRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyUncoveredRequiredRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicyCaptureExecutionRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyCaptureExecutionRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicyRendererArtifactWriteRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicyRendererArtifactWriteRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryUncoveredRequiredRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryUncoveredRequiredRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryHashProvenanceRows") != 3:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryHashProvenanceRows must remain 3")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryCaptureExecutionRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryCaptureExecutionRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryRendererArtifactWriteRows") != 0:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryRendererArtifactWriteRows must remain 0")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryReasonRows") != 5:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonRows must remain 5")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryPassingReasonRows") != 5:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryPassingReasonRows must remain 5")
    if report.get("counts", {}).get("preflightDiffSemanticPolicySummaryReasonSourceFieldRows") < 8:
        errors.append("phase9DeveloperToolsPlatformAcceptanceReport.preflightDiffSemanticPolicySummaryReasonSourceFieldRows must be at least 8")
    return errors


def table_header(columns: list[str]) -> list[str]:
    return [
        "| " + " | ".join(columns) + " |",
        "|" + "|".join("---" for _ in columns) + "|",
    ]


def render_markdown(report: dict[str, Any], policy: dict[str, Any] | None = None) -> str:
    markdown = (policy or load_presentation_policy())["markdown"]
    sections = markdown["sections"]
    labels = markdown["labels"]
    tables = markdown["tables"]
    lines = [
        f"# {markdown['title']}",
        "",
        markdown["intro"],
        "",
        f"- {labels['status']}: `{report['status']}`",
        f"- {labels['milestone']}: `{report['milestone']['id']}`",
        f"- {labels['roadmapStatus']}: `{report['milestone']['roadmapStatus']}`",
        f"- {labels['readyToAccept']}: `{report['milestone']['readyToAccept']}`",
        f"- {labels['executableCommandRows']}: `{report['milestone']['executableCommandRows']}`",
        f"- {labels['runtimeReadyTools']}: `{report['milestone']['runtimeReadyTools']}`",
        f"- {labels['runtimeReadyScenarios']}: `{report['milestone']['runtimeReadyScenarios']}`",
        "",
        f"## {sections['gates']}",
        "",
        *table_header(tables["gates"]),
    ]
    for name, row in report["gates"].items():
        lines.append(f"| `{name}` | `{row['status']}` | {row['evidence']} | `{row['command']}` |")
    lines.extend(["", f"## {sections['validatorGatePolicy']}", ""])
    lines.append(f"- {labels['source']}: `{report['validatorGatePolicy']['source']}`")
    lines.append(f"- {labels['rowsDigest']}: `{report['validatorGatePolicy']['rowsDigest']}`")
    digest_provenance = report["validatorGatePolicy"]["rowsDigestProvenance"]
    lines.append(f"- {labels['rowsDigestAlgorithm']}: `{digest_provenance['algorithm']}`")
    lines.append(f"- {labels['rowsDigestCanonicalization']}: `{digest_provenance['canonicalization']}`")
    lines.append(f"- {labels['rowsDigestSource']}: `{digest_provenance['digestSource']}`")
    lines.append(f"- {labels['rowsDigestRowCount']}: `{digest_provenance['rowCount']}`")
    lines.append(f"- {labels['rowsDigestCheckCommand']}: `{report['validatorGatePolicy']['rowsDigestCheckCommand']}`")
    lines.append(f"- {labels['passOrBlockedGates']}:")
    lines.extend(f"  - `{gate_id}`" for gate_id in report["validatorGatePolicy"]["passOrBlockedGateIds"])
    lines.extend(["", *table_header(tables["validatorGatePolicy"])])
    for policy_row in report["validatorGatePolicy"]["rows"]:
        lines.append(f"| `{policy_row['gateId']}` | `{policy_row['status']}` | `{policy_row['command']}` |")
    lines.extend(["", f"## {sections['blockers']}", "", *table_header(tables["blockers"])])
    for blocker in report["blockers"]:
        lines.append(f"| `{blocker['id']}` | `{blocker['severity']}` | `{blocker['priority']}` | {blocker['evidence']} |")
    lines.extend(["", f"## {sections['counts']}", ""])
    for key, value in report["counts"].items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", f"## {sections['artifacts']}", ""])
    lines.extend(f"- `{artifact}`" for artifact in report["artifacts"])
    if report["errors"]:
        lines.extend(["", f"## {sections['errors']}", ""])
        lines.extend(f"- `{error}`" for error in report["errors"])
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


def summary_source_value(report: dict[str, Any], source: str, check: bool) -> Any:
    if source == "status.pass":
        return "pass"
    if source == "report.status":
        return report["status"]
    if source == "args.check":
        return check
    if source == "checked.policyDigest":
        return "policyDigest"
    if source == "artifact.report":
        return repo_relative(OUTPUT)
    if source == "artifact.markdown":
        return repo_relative(MARKDOWN_OUTPUT)
    if source == "milestone.readyToAccept":
        return report["milestone"]["readyToAccept"]
    if source == "milestone.roadmapStatus":
        return report["milestone"]["roadmapStatus"]
    if source.startswith("counts."):
        return report["counts"][source.split(".", 1)[1]]
    if source == "gates.sorted":
        return sorted(report["gates"])
    if source == "validatorGatePolicy.rowsDigest":
        return report["validatorGatePolicy"]["rowsDigest"]
    if source == "validatorGatePolicy.rowsDigestProvenance":
        return report["validatorGatePolicy"]["rowsDigestProvenance"]
    if source == "validatorGatePolicy.rows.count":
        return len(report["validatorGatePolicy"]["rows"])
    raise ValueError(f"unsupported Phase 9 summary source: {source}")


def summary_payload(report: dict[str, Any], check: bool, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {
        field["key"]: summary_source_value(report, field["source"], check)
        for field in fields
    }


def check_policy_rows_digest_artifact() -> tuple[dict[str, Any], list[str]]:
    expected = build_report()
    if not OUTPUT.exists():
        return expected, [f"missing generated acceptance artifact: {repo_relative(OUTPUT)}"]
    actual = load_json(OUTPUT)
    errors: list[str] = []
    expected_policy = expected.get("validatorGatePolicy", {})
    actual_policy = actual.get("validatorGatePolicy", {})
    for key in ("rows", "rowsDigest", "rowsDigestProvenance", "rowsDigestCheckCommand"):
        if actual_policy.get(key) != expected_policy.get(key):
            errors.append(f"phase9DeveloperToolsPlatformAcceptanceReport.validatorGatePolicy.{key} is stale")
    return actual, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-policy-digest", action="store_true")
    args = parser.parse_args()
    presentation_policy = load_presentation_policy()
    presentation_errors = validate_presentation_policy(presentation_policy)
    if presentation_errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": presentation_errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    if args.check_policy_digest:
        report, errors = check_policy_rows_digest_artifact()
        if errors:
            print(json.dumps({
                "status": "fail",
                "checked": "policyDigest",
                "errors": errors,
                "report": repo_relative(OUTPUT),
            }, indent=2))
            return 1
        print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["policyDigestFields"]), indent=2))
        return 0
    report = build_report()
    errors = validate_report(report)
    stale = write_outputs(report, args.check) if not errors else []
    if stale:
        errors.extend(f"stale generated acceptance artifact: {path}" for path in stale)
    if errors:
        print(json.dumps({"status": "fail", "checked": args.check, "errors": errors, "report": repo_relative(OUTPUT)}, indent=2))
        return 1
    print(json.dumps(summary_payload(report, args.check, presentation_policy["cliSummary"]["fields"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
