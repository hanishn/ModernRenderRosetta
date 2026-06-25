from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_scenario


def selected_device_event() -> dict:
    return {
        "time": {"utc": "2026-06-19T00:00:00.000Z", "elapsedMs": 1},
        "thread": {"id": "123"},
        "severity": "Info",
        "category": "renderer.device.adapter",
        "message": "GPU device selected",
        "context": {
            "device": {
                "event": "selected",
                "name": "Test GPU",
                "type": "discrete-gpu",
                "vendorId": 4318,
                "deviceId": 1234,
                "apiVersion": 4202496,
                "driverVersion": 1,
                "queueFamily": 0,
                "queueCount": 1,
                "graphics": True,
                "present": True,
                "timestampSupported": True,
                "timestampValidBits": 64,
                "timestampPeriodNanoseconds": 1.0,
                "geometryShader": True,
                "samplerAnisotropy": True,
                "fillModeNonSolid": False,
            }
        },
    }


def async_measurement_ingestion_artifact_manifest_fields() -> dict:
    manifest = run_scenario.ASYNC_MEASUREMENT_INGESTION_ARTIFACT_MANIFEST
    artifacts = manifest["artifacts"]
    return {
        "asyncMeasurementIngestionArtifactManifestPath": "build/async-measurement-ingestion/artifact-manifest.json",
        "asyncMeasurementIngestionArtifactManifestMode": "dry-run",
        "asyncMeasurementIngestionArtifactManifestAuthority": "non-authoritative-manifest",
        "asyncMeasurementIngestionArtifactManifestKind": "async-measurement-ingestion-artifact-manifest",
        "asyncMeasurementIngestionArtifactManifestSourceTruthTable": manifest["sourceTruthTable"],
        "asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256": manifest["sourceTruthTableSha256"],
        "asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable": True,
        "asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed": False,
        "asyncMeasurementIngestionArtifactManifestWriteDecision": "denied",
        "asyncMeasurementIngestionArtifactManifestArtifactCount": manifest["artifactCount"],
        "asyncMeasurementIngestionArtifactManifestKinds": [artifact["kind"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestPaths": [artifact["path"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestSha256s": [artifact["sha256"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestSchemas": [artifact["schema"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestSourceTruthTables": [artifact["sourceTruthTable"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s": [
            artifact["sourceTruthTableSha256"] for artifact in artifacts
        ],
        "asyncMeasurementIngestionArtifactManifestAuthorities": [artifact["authority"] for artifact in artifacts],
        "asyncMeasurementIngestionArtifactManifestWriteDecisions": [artifact["writeDecision"] for artifact in artifacts],
    }


def async_scheduler_activation_preflight_fields() -> dict:
    preflight = run_scenario.ASYNC_SCHEDULER_ACTIVATION_PREFLIGHT
    rows = preflight["backendRows"]
    return {
        "asyncSchedulerActivationPreflightPath": "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
        "asyncSchedulerActivationPreflightStatus": preflight["status"],
        "asyncSchedulerActivationAllowed": preflight["globalDecision"]["asyncSchedulerActivationAllowed"],
        "asyncSchedulerActivationDecision": preflight["globalDecision"]["decision"],
        "asyncSchedulerActivationReason": preflight["globalDecision"]["reason"],
        "asyncSchedulerActivationBackendIds": [row["backend"] for row in rows],
        "asyncSchedulerActivationReadinessStatuses": [row["readinessStatus"] for row in rows],
        "asyncSchedulerActivationSchedulerModes": [row["schedulerMode"] for row in rows],
        "asyncSchedulerActivationExecutionQueueIds": [row["executionQueue"] for row in rows],
        "asyncSchedulerActivationReadinessBlocked": [row["readinessBlocked"] for row in rows],
        "asyncSchedulerActivationManifestProvenanceReady": [row["manifestProvenanceReady"] for row in rows],
        "asyncSchedulerActivationWriteGuardAllowed": [row["writeGuardAllowed"] for row in rows],
        "asyncSchedulerActivationAsyncDefaultAllowed": [row["asyncDefaultAllowed"] for row in rows],
        "asyncSchedulerActivationAllowedByBackend": [row["asyncSchedulerActivationAllowed"] for row in rows],
        "asyncSchedulerActivationDecisions": [row["decision"] for row in rows],
        "asyncSchedulerActivationDenialReasonCounts": [len(row["denialReasons"]) for row in rows],
    }


def async_scheduler_core_contract_fields() -> dict:
    contract = run_scenario.ASYNC_SCHEDULER_CORE_CONTRACT
    policy = contract["schedulerPolicy"]
    stages = contract["schedulerStages"]
    rows = contract["backendRows"]
    candidates = contract["asyncCandidates"]
    return {
        "asyncSchedulerCoreContractPath": "docs/render-graph/bootstrap-async-scheduler-core-contract.json",
        "asyncSchedulerCoreStatus": contract["status"],
        "asyncSchedulerCoreSourceContract": contract["sourceContract"],
        "asyncSchedulerCoreSharedDefinitionRequired": policy["sharedDefinitionRequired"],
        "asyncSchedulerCoreRuntimeActivationDefault": policy["runtimeActivationDefault"],
        "asyncSchedulerCoreFallbackExecutionRequired": policy["fallbackExecutionRequired"],
        "asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync": policy["measuredEvidenceRequiredBeforeAsync"],
        "asyncSchedulerCoreUnknownDeviceMode": policy["unknownDeviceMode"],
        "asyncSchedulerCoreTruthTableRequired": policy["truthTableRequired"],
        "asyncSchedulerCoreBackendAsyncExecutionEnabled": policy["backendAsyncExecutionEnabled"],
        "asyncSchedulerCoreRequiredBackends": contract["requiredBackends"],
        "asyncSchedulerCoreStageIds": [stage["id"] for stage in stages],
        "asyncSchedulerCoreStageOwners": [stage["owner"] for stage in stages],
        "asyncSchedulerCoreStageRequiredArtifacts": [stage["requiredArtifact"] for stage in stages],
        "asyncSchedulerCoreStageActivationBlockers": [stage["activationBlocker"] for stage in stages],
        "asyncSchedulerCoreStageArtifactPresent": [stage["artifactPresent"] for stage in stages],
        "asyncSchedulerCoreBackendIds": [row["backend"] for row in rows],
        "asyncSchedulerCoreBackendQueueModels": [row["queueModel"] for row in rows],
        "asyncSchedulerCoreBackendRequiredFallbackQueues": [row["requiredFallbackQueue"] for row in rows],
        "asyncSchedulerCoreBackendAdapterExecutionQueues": [row["adapterExecutionQueue"] for row in rows],
        "asyncSchedulerCoreBackendPreflightExecutionQueues": [row["preflightExecutionQueue"] for row in rows],
        "asyncSchedulerCoreBackendAsyncExecutionQueues": [row["asyncExecutionQueue"] for row in rows],
        "asyncSchedulerCoreBackendReadinessStatuses": [row["readinessStatus"] for row in rows],
        "asyncSchedulerCoreBackendRuntimeActivationAllowed": [row["runtimeActivationAllowed"] for row in rows],
        "asyncSchedulerCoreBackendAsyncDefaultAllowed": [row["asyncDefaultAllowed"] for row in rows],
        "asyncSchedulerCoreBackendDecisions": [row["decision"] for row in rows],
        "asyncSchedulerCoreCandidatePassIds": [candidate["pass"] for candidate in candidates],
        "asyncSchedulerCoreCandidateRequestedQueueIds": [candidate["requestedQueue"] for candidate in candidates],
        "asyncSchedulerCoreCandidateFallbackQueueIds": [candidate["fallbackQueue"] for candidate in candidates],
        "asyncSchedulerCoreCandidateAcceptanceGateCounts": [len(candidate["acceptanceGates"]) for candidate in candidates],
        "asyncSchedulerCoreCandidateRequiredGatesCovered": [
            all(candidate["requiredGatesCovered"].values()) for candidate in candidates
        ],
    }


def async_backend_activation_matrix_fields() -> dict:
    matrix = run_scenario.ASYNC_BACKEND_ACTIVATION_MATRIX
    rows = matrix["backendRows"]
    return {
        "asyncBackendActivationMatrixPath": "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
        "asyncBackendActivationMatrixStatus": matrix["status"],
        "asyncBackendActivationMatrixGlobalActivationAllowed": matrix["globalActivationAllowed"],
        "asyncBackendActivationMatrixBackendIds": [row["backend"] for row in rows],
        "asyncBackendActivationMatrixAdapterIds": [row["adapter"] for row in rows],
        "asyncBackendActivationMatrixPassIds": [row["pass"] for row in rows],
        "asyncBackendActivationMatrixRequestedQueueIds": [row["requestedQueue"] for row in rows],
        "asyncBackendActivationMatrixExecutionQueueIds": [row["executionQueue"] for row in rows],
        "asyncBackendActivationMatrixFallbackQueueIds": [row["fallbackQueue"] for row in rows],
        "asyncBackendActivationMatrixAdapterModes": [row["adapterMode"] for row in rows],
        "asyncBackendActivationMatrixDecisions": [row["activationDecision"] for row in rows],
        "asyncBackendActivationMatrixAllowed": [row["activationAllowed"] for row in rows],
        "asyncBackendActivationMatrixEffectiveModes": [row["effectiveSchedulerMode"] for row in rows],
        "asyncBackendActivationMatrixEffectiveAsyncEnabled": [row["effectiveAsyncEnabled"] for row in rows],
        "asyncBackendActivationMatrixFallbackCompatible": [row["fallbackCompatible"] for row in rows],
        "asyncBackendActivationMatrixDenialReasonCounts": [row["denialReasonCount"] for row in rows],
    }


def async_activation_transition_checklist_fields() -> dict:
    checklist = run_scenario.ASYNC_ACTIVATION_TRANSITION_CHECKLIST
    items = run_scenario.REQUIRED_ASYNC_ACTIVATION_TRANSITION_ITEMS
    return {
        "asyncActivationTransitionChecklistPath": "docs/render-graph/bootstrap-async-activation-transition-checklist.json",
        "asyncActivationTransitionChecklistStatus": checklist["status"],
        "asyncActivationTransitionChecklistTransition": checklist["transition"],
        "asyncActivationTransitionChecklistSourceActivationPreflight": checklist["sourceActivationPreflight"],
        "asyncActivationTransitionChecklistSourceBackendActivationMatrix": checklist["sourceBackendActivationMatrix"],
        "asyncActivationTransitionChecklistRequiredBackends": checklist["requiredBackends"],
        "asyncActivationTransitionChecklistSectionIds": run_scenario.REQUIRED_ASYNC_ACTIVATION_TRANSITION_SECTION_IDS,
        "asyncActivationTransitionChecklistItemIds": [item["id"] for item in items],
        "asyncActivationTransitionChecklistItemSectionIds": [item["section"] for item in items],
        "asyncActivationTransitionChecklistSurfaces": [item["surface"] for item in items],
        "asyncActivationTransitionChecklistFields": [item["field"] for item in items],
        "asyncActivationTransitionChecklistOwnerSurfaces": [item["ownerSurface"] for item in items],
        "asyncActivationTransitionChecklistCurrentStates": [item["currentState"] for item in items],
        "asyncActivationTransitionChecklistCurrentValues": [item["currentValue"] for item in items],
        "asyncActivationTransitionChecklistTargetValues": [item["targetValue"] for item in items],
        "asyncActivationTransitionChecklistVerifications": [item["verification"] for item in items],
    }


def async_activation_dependency_graph_fields() -> dict:
    dependency_graph = run_scenario.ASYNC_ACTIVATION_DEPENDENCY_GRAPH
    nodes = dependency_graph["nodes"]
    edges = dependency_graph["edges"]
    return {
        "asyncActivationDependencyGraphPath": "docs/render-graph/bootstrap-async-activation-dependency-graph.json",
        "asyncActivationDependencyGraphStatus": dependency_graph["status"],
        "asyncActivationDependencyGraphTransition": dependency_graph["transition"],
        "asyncActivationDependencyGraphSourceChecklist": dependency_graph["sourceChecklist"],
        "asyncActivationDependencyGraphRequiredBackends": dependency_graph["requiredBackends"],
        "asyncActivationDependencyGraphNodeIds": [node["id"] for node in nodes],
        "asyncActivationDependencyGraphNodeKinds": [node["kind"] for node in nodes],
        "asyncActivationDependencyGraphNodeSurfaces": [node["surface"] for node in nodes],
        "asyncActivationDependencyGraphNodeOwnerSurfaces": [node["ownerSurface"] for node in nodes],
        "asyncActivationDependencyGraphNodeCurrentStates": [node["currentState"] for node in nodes],
        "asyncActivationDependencyGraphNodeTargetStates": [node["targetState"] for node in nodes],
        "asyncActivationDependencyGraphEdgeFromIds": [edge["from"] for edge in edges],
        "asyncActivationDependencyGraphEdgeToIds": [edge["to"] for edge in edges],
        "asyncActivationDependencyGraphEdgeRelations": [edge["relation"] for edge in edges],
        "asyncActivationDependencyGraphEdgeRequiredForOptIn": [edge["requiredForOptIn"] for edge in edges],
        "asyncActivationDependencyGraphEdgeVerifications": [edge["verification"] for edge in edges],
    }


def render_graph_contract_event() -> dict:
    return {
        "time": {"utc": "2026-06-19T00:00:00.000Z", "elapsedMs": 2},
        "thread": {"id": "123"},
        "severity": "Info",
        "category": "renderer.render_graph.contract",
        "message": "Render graph contract self-check passed",
        "context": {
            "renderGraphContract": {
                "packageVersion": 1,
                "packageHash": "abc123",
                "packagePath": "docs/render-graph/bootstrap-contract-package.json",
                "graphId": "bootstrap-render-graph",
                "graphSource": "data/render-graph/bootstrap-graph.json",
                "graphHash": "graph-hash",
                "stateTraceHash": "trace-hash",
                "backendBarriersHash": "barriers-hash",
                "queueScheduleHash": "schedule-hash",
                "queueCount": 2,
                "resourceCount": 4,
                "passCount": 4,
                "scheduleEntryCount": 4,
                "queueIds": ["graphics", "compute"],
                "resourceIds": ["swapchain-color", "scene-color", "depth", "stats-buffer"],
                "passIds": ["scene-depth-prepass", "scene-color-pass", "stats-prepare", "present-composite"],
                "schedulePassIds": ["scene-depth-prepass", "scene-color-pass", "stats-prepare", "present-composite"],
                "scheduleQueueIds": ["graphics", "graphics", "compute", "graphics"],
                "scheduleFallbackQueueIds": ["", "", "graphics", ""],
                "scheduleAsyncCandidatePassIds": ["stats-prepare"],
                "asyncSchedulerPlanPassIds": ["stats-prepare"],
                "asyncSchedulerPlanRequestedQueueIds": ["compute"],
                "asyncSchedulerPlanExecutionQueueIds": ["graphics"],
                "asyncSchedulerPlanModes": ["fallback"],
                "asyncSchedulerPlanFallbackReasons": ["fixture"],
                "asyncSchedulerPlanActivationAllowed": [False],
                "asyncSchedulerPlanActivationDecisions": ["denied"],
                "asyncSchedulerPlanActivationReasons": [
                    "Async scheduler activation requires unblocked readiness, measured backend evidence, compute execution, write approval, and async defaults."
                ],
                "asyncSchedulerPlanAnyAsyncEnabled": False,
                "asyncSchedulerPlanSingleQueueFallback": True,
                "asyncDeviceIdentityCapturePath": "docs/render-graph/bootstrap-async-device-identity-capture.json",
                "asyncDeviceIdentityCaptureDryRunOnly": True,
                "asyncDeviceIdentityCaptureWritesTruthTableRows": False,
                "asyncDeviceIdentityCaptureAsyncDefaultAllowed": False,
                "asyncDeviceIdentityCaptureOutputRowReadyCount": 0,
                "asyncDeviceIdentityCaptureCapturedEvidence": [
                    "device-identity",
                    "driver-version",
                    "queue-family-topology",
                ],
                "asyncDeviceIdentityCaptureDeferredEvidence": ["gpu-timing", "cpu-timing", "regression-window"],
                "asyncDeviceIdentityCaptureBackendIds": ["vulkan", "dx12", "webgpu"],
                "asyncDeviceIdentityCaptureModes": ["dry-run", "dry-run", "dry-run"],
                "asyncDeviceIdentityCaptureDeviceIdentitySources": [
                    "VkPhysicalDeviceProperties",
                    "DXGI_ADAPTER_DESC",
                    "GPUAdapterInfo",
                ],
                "asyncDeviceIdentityCaptureQueueTopologySources": [
                    "vkGetPhysicalDeviceQueueFamilyProperties",
                    "D3D12 command queue capability probe",
                    "WebGPU queue model",
                ],
                "asyncDeviceIdentityCaptureOutputRowReady": [False, False, False],
                "asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend": [False, False, False],
                "asyncTimingEvidenceCapturePath": "docs/render-graph/bootstrap-async-timing-evidence-capture.json",
                "asyncTimingEvidenceCaptureDryRunOnly": True,
                "asyncTimingEvidenceCaptureMeasurementExecutionEnabled": False,
                "asyncTimingEvidenceCaptureWritesTruthTableRows": False,
                "asyncTimingEvidenceCaptureAsyncDefaultAllowed": False,
                "asyncTimingEvidenceCaptureMeasurementOutputReadyCount": 0,
                "asyncTimingEvidenceCaptureOutputRowReadyCount": 0,
                "asyncTimingEvidenceCapturePrerequisiteEvidence": [
                    "device-identity",
                    "driver-version",
                    "queue-family-topology",
                ],
                "asyncTimingEvidenceCaptureCapturedEvidence": ["gpu-timing", "cpu-timing", "regression-window"],
                "asyncTimingEvidenceCaptureBackendIds": ["vulkan", "dx12", "webgpu"],
                "asyncTimingEvidenceCaptureModes": ["dry-run", "dry-run", "dry-run"],
                "asyncTimingEvidenceCaptureGpuTimingSources": [
                    "VkQueryPool timestamp queries",
                    "D3D12 timestamp query heap",
                    "WebGPU timestamp query when available",
                ],
                "asyncTimingEvidenceCaptureMeasurementOutputReady": [False, False, False],
                "asyncTimingEvidenceCaptureOutputRowReady": [False, False, False],
                "asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend": [False, False, False],
                "asyncTimingSampleExportContractPath": "data/render-graph/async-timing-sample-export-contract.json",
                "asyncTimingSampleExportDryRunOnly": True,
                "asyncTimingSampleExportRuntimeWritesEnabled": False,
                "asyncTimingSampleExportMeasurementExecutionEnabled": False,
                "asyncTimingSampleExportWritesTruthTableRows": False,
                "asyncTimingSampleExportAsyncDefaultAllowed": False,
                "asyncTimingSampleExportRoot": "build/async-timing-samples",
                "asyncTimingSampleExportSampleFilePattern": "build/async-timing-samples/{backend}/{deviceHash}/timing-sample.json",
                "asyncTimingSampleExportManifestFile": "build/async-timing-samples/manifest.json",
                "asyncTimingSampleExportManifestRequiredFields": [
                    "schema",
                    "graph",
                    "capturePlan",
                    "generatedUtc",
                    "runtimeWritesEnabled",
                    "sampleFiles",
                ],
                "asyncTimingSampleExportBackendIds": ["vulkan", "dx12", "webgpu"],
                "asyncTimingSampleExportRuntimeReady": [False, False, False],
                "asyncTimingSampleExportSampleOutputReady": [False, False, False],
                "asyncTimingSampleExportManifestOutputReady": [False, False, False],
                "asyncTimingSampleExportAsyncDefaultAllowedByBackend": [False, False, False],
                "asyncTimingSampleExportWriteGuardBackendIds": ["vulkan", "dx12", "webgpu"],
                "asyncTimingSampleExportWriteGuardManifestValidated": [True, True, True],
                "asyncTimingSampleExportWriteGuardPathMatchesManifest": [True, True, True],
                "asyncTimingSampleExportWriteGuardSamplePayloadValidated": [True, True, True],
                "asyncTimingSampleExportWriteGuardExplicitApproval": [True, True, True],
                "asyncTimingSampleExportWriteGuardAllowed": [False, False, False],
                "asyncMeasurementIngestionContractPath": "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
                "asyncMeasurementIngestionDryRunOnly": True,
                "asyncMeasurementIngestionRuntimeWritesEnabled": False,
                "asyncMeasurementIngestionMeasurementExecutionEnabled": False,
                "asyncMeasurementIngestionWritesTruthTableRows": False,
                "asyncMeasurementIngestionAsyncDefaultAllowed": False,
                "asyncMeasurementIngestionAllowUnknownDevices": True,
                "asyncMeasurementIngestionUnknownDeviceMode": "fallback",
                "asyncMeasurementIngestionTimingSampleManifest": "build/async-timing-samples/manifest.json",
                "asyncMeasurementIngestionTimingSampleSchema": "schemas/render-graph/async-timing-samples.schema.json",
                "asyncMeasurementIngestionSourceTruthTable": "data/render-graph/async-device-truth-table.json",
                "asyncMeasurementIngestionTruthTableSchema": "schemas/render-graph/async-device-truth-table-source.schema.json",
                "asyncMeasurementIngestionStagedMeasurementRoot": "build/async-measurement-ingestion",
                "asyncMeasurementIngestionCandidateTruthTablePatch": "build/async-measurement-ingestion/truth-table-patch.json",
                "asyncMeasurementIngestionReport": "build/async-measurement-ingestion/ingestion-report.json",
                "asyncMeasurementIngestionReadyCount": 0,
                "asyncMeasurementIngestionRowsAcceptedCount": 0,
                "asyncMeasurementIngestionTruthTablePatchReadyCount": 0,
                "asyncMeasurementIngestionRequiredValidationGates": [
                    "manifest-schema-valid",
                    "sample-schema-valid",
                    "backend-coverage-valid",
                    "device-identity-valid",
                    "driver-version-valid",
                    "queue-family-topology-valid",
                    "gpu-timing-valid",
                    "cpu-timing-valid",
                    "regression-window-valid",
                    "async-default-denied",
                    "truth-table-write-denied",
                ],
                "asyncMeasurementIngestionBackendIds": ["dx12", "vulkan", "webgpu"],
                "asyncMeasurementIngestionManifestSampleFilePresent": [True, True, True],
                "asyncMeasurementIngestionTimingSamplePresent": [True, True, True],
                "asyncMeasurementIngestionTruthTableRequired": [True, True, True],
                "asyncMeasurementIngestionReady": [False, False, False],
                "asyncMeasurementIngestionRowsAccepted": [False, False, False],
                "asyncMeasurementIngestionTruthTablePatchReady": [False, False, False],
                "asyncMeasurementIngestionAsyncDefaultAllowedByBackend": [False, False, False],
                "asyncMeasurementIngestionWriteGuardBackendIds": ["dx12", "vulkan", "webgpu"],
                "asyncMeasurementIngestionWriteGuardManifestValidated": [True, True, True],
                "asyncMeasurementIngestionWriteGuardSamplesValidated": [True, True, True],
                "asyncMeasurementIngestionWriteGuardTruthTablePatchValidated": [True, True, True],
                "asyncMeasurementIngestionWriteGuardExplicitApproval": [True, True, True],
                "asyncMeasurementIngestionWriteGuardAllowed": [False, False, False],
                **async_measurement_ingestion_artifact_manifest_fields(),
                "asyncReadinessSummaryPath": "docs/render-graph/bootstrap-async-readiness-summary.json",
                "asyncReadinessSummaryStatus": "blocked_for_async_enablement",
                "asyncReadinessSummaryBackendIds": ["dx12", "vulkan", "webgpu"],
                "asyncReadinessSummarySchedulerModes": ["fallback", "fallback", "fallback"],
                "asyncReadinessSummaryExecutionQueueIds": ["graphics", "graphics", "graphics"],
                "asyncReadinessSummaryTruthTableMeasuredDeviceCounts": [0, 0, 0],
                "asyncReadinessSummaryIdentityOutputRowReady": [False, False, False],
                "asyncReadinessSummaryTimingMeasurementOutputReady": [False, False, False],
                "asyncReadinessSummaryTimingOutputRowReady": [False, False, False],
                "asyncReadinessSummarySampleOutputReady": [False, False, False],
                "asyncReadinessSummaryManifestOutputReady": [False, False, False],
                "asyncReadinessSummaryIngestionArtifactManifestPresent": [True, True, True],
                "asyncReadinessSummaryIngestionArtifactManifestArtifactCounts": [2, 2, 2],
                "asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable": [True, True, True],
                "asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed": [False, False, False],
                "asyncReadinessSummaryIngestionArtifactManifestWriteDecisions": ["denied", "denied", "denied"],
                "asyncReadinessSummaryWriteGuardAllowed": [False, False, False],
                "asyncReadinessSummaryAsyncDefaultAllowed": [False, False, False],
                **async_scheduler_activation_preflight_fields(),
                **async_scheduler_core_contract_fields(),
                **async_backend_activation_matrix_fields(),
                **async_activation_transition_checklist_fields(),
                **async_activation_dependency_graph_fields(),
                "selfCheckPassed": True,
                "selfCheckStatus": "passed",
            }
        },
    }


class RunScenarioTests(unittest.TestCase):
    def test_event_matches_structured_context(self) -> None:
        event = {
            "severity": "Info",
            "category": "renderer.resource.memory",
            "message": "GPU buffer allocated: vertex-buffer",
            "context": {
                "resource": {"id": 7, "name": "vertex-buffer", "type": "buffer"},
                "vulkan": {"handleType": "VkBuffer"},
            },
        }
        self.assertTrue(run_scenario.event_matches(event, {
            "severity": "Info",
            "category": "renderer.resource.memory",
            "messageContains": "buffer allocated",
            "context": {
                "resource": {"type": "buffer"},
                "vulkan": {"handleType": "VkBuffer"},
            },
        }))

    def test_negative_expectations_report_errors(self) -> None:
        events = [
            {"severity": "Error", "category": "app.lifecycle", "message": "device lost", "context": {}}
        ]
        _, errors, relevant = run_scenario.evaluate_expectations(events, {
            "negative": {
                "noSeverityAtOrAbove": ["Error"],
                "messageNotContains": ["device lost"],
                "noCategoryOutside": ["renderer.resource.*"],
                "noCategoryMatching": ["app.*"],
            }
        })
        self.assertEqual(len(errors), 4)
        self.assertEqual(len(relevant), 4)

    def test_negative_category_matching_accepts_wildcards(self) -> None:
        events = [
            {"severity": "Info", "category": "renderer.resource.memory", "message": "GPU buffer allocated", "context": {}},
            {"severity": "Info", "category": "app.lifecycle", "message": "GPU started", "context": {}},
        ]
        results, errors, relevant = run_scenario.evaluate_expectations(events, {
            "negative": {"noCategoryMatching": ["renderer.resource.*"]}
        })
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(relevant), 1)
        self.assertEqual(results[0]["type"], "negativeCategoryMatching")
        self.assertEqual(results[0]["forbidden"], "renderer.resource.*")
        self.assertEqual(results[0]["matchCount"], 1)

    def test_negative_validation_messages_rejects_validation_callback_category(self) -> None:
        events = [
            {"severity": "Warn", "category": "renderer.validation.message", "message": "VUID-test", "context": {}}
        ]
        results, errors, relevant = run_scenario.evaluate_expectations(events, {
            "negative": {"noValidationMessages": True}
        })
        self.assertEqual(results[0]["type"], "negativeValidationMessages")
        self.assertFalse(results[0]["passed"])
        self.assertIn("found Vulkan validation callback messages", errors)
        self.assertEqual(relevant, events)

    def test_expected_event_results_include_matched_sample(self) -> None:
        events = [{
            "severity": "Info",
            "category": "app.lifecycle",
            "message": "GPU render mode: scripted albedo",
            "context": {"render": {"mode": "albedo"}},
        }]
        results, errors, _ = run_scenario.evaluate_expectations(events, {
            "events": [{"context": {"render": {"mode": "albedo"}}}]
        })
        self.assertEqual(errors, [])
        self.assertEqual(results[0]["matchedEvent"]["context"]["render"]["mode"], "albedo")

    def test_log_contract_accepts_known_context_blocks(self) -> None:
        result = run_scenario.validate_log_contract([{
            "time": {"utc": "2026-06-19T00:00:00.000Z", "elapsedMs": 1},
            "thread": {"id": "123", "name": None},
            "severity": "Info",
            "category": "app.lifecycle",
            "message": "GPU camera: scripted",
            "context": {
                "logFilter": {
                    "include": ["app.*", "renderer.*"],
                    "exclude": ["renderer.resource.*"],
                    "minSeverity": "Debug",
                },
                "device": {
                    "event": "selected",
                    "name": "Test GPU",
                    "type": "discrete-gpu",
                    "vendorId": 4318,
                    "deviceId": 1234,
                    "apiVersion": 4202496,
                    "driverVersion": 1,
                    "queueFamily": 0,
                    "queueCount": 1,
                    "graphics": True,
                    "present": True,
                    "timestampSupported": True,
                    "timestampValidBits": 64,
                    "timestampPeriodNanoseconds": 1.0,
                    "geometryShader": True,
                    "samplerAnisotropy": True,
                    "fillModeNonSolid": False,
                },
                "input": {"frame": 5, "key": "Space"},
                "render": {"reason": "scripted", "mode": "albedo", "viewPreset": "front"},
                "camera": {"viewPreset": "front", "distance": 3.1, "fovDegrees": 36, "yaw": 0, "pitch": 0, "paused": True},
                "light": {"reason": "scripted", "direction": [0.45, 0.72, 0.53], "ambient": 0.39, "diffuse": 0.76},
                "material": {
                    "reason": "initial",
                    "tint": [1.0, 0.8, 0.6],
                    "textureMix": 0.65,
                    "emissive": 0.15,
                    "textureSetIndex": 2,
                    "textureAtlasTile": [0, 1],
                    "textureAtlasGrid": [2, 2],
                },
                "animation": {"state": "paused", "paused": True, "stepRequested": False},
                "screenshot": {
                    "event": "image-written",
                    "captureKind": "window-hotkey",
                    "sequence": 1,
                    "path": "capture.ppm",
                    "metadataPath": "capture.json",
                    "renderMode": "albedo",
                    "viewPreset": "front",
                    "width": 960,
                    "height": 640,
                    "format": "b8g8r8a8-unorm",
                    "readbackBytes": 2457600,
                    "readback": True,
                    "metadata": True,
                    "waitForFence": True,
                },
                "resource": {"id": 1, "name": "scene-vertex-buffer", "type": "buffer", "event": "registered", "liveResourcesAfter": 3},
                "memory": {
                    "event": "visible-resource-ready",
                    "allocationCount": 8,
                    "blockCount": 2,
                    "allocationBytes": 1048576,
                    "blockBytes": 2097152,
                    "budgetAvailable": True,
                    "heapCount": 2,
                    "heapUsageBytes": 134217728,
                    "heapBudgetBytes": 8589934592,
                    "heaps": [
                        {
                            "index": 0,
                            "allocationCount": 6,
                            "blockCount": 1,
                            "allocationBytes": 524288,
                            "blockBytes": 1048576,
                            "usageBytes": 67108864,
                            "budgetBytes": 4294967296,
                        },
                        {
                            "index": 1,
                            "allocationCount": 2,
                            "blockCount": 1,
                            "allocationBytes": 524288,
                            "blockBytes": 1048576,
                            "usageBytes": 67108864,
                            "budgetBytes": 4294967296,
                        },
                    ],
                },
                "lifecycle": {"state": "shutdown", "liveResources": 0},
                "pipeline": {
                    "event": "selected",
                    "variant": "scene-inspection-color-depth",
                    "frameGraphPass": "scene-color-depth",
                    "renderGraphPass": "scene-color-pass",
                    "renderGraphMapped": True,
                    "descriptorBindings": 4,
                    "vertexBindings": 2,
                    "vertexAttributes": 9,
                    "colorAttachments": 1,
                    "shaderInterfaceVersion": 2,
                    "depthTest": True,
                    "depthWrite": True,
                    "hits": 0,
                    "misses": 1,
                    "creates": 0,
                },
                "frame": {"index": 1, "frameSlot": 0, "swapchainImageIndex": 2, "cpuFrameMs": 16.7, "gpuFrameMs": 0.42, "animationSeconds": 1.25, "readback": True, "gpuTimestampValid": True},
                "textureUpload": {
                    "event": "copy-buffer-to-image",
                    "format": "r8g8b8a8-unorm",
                    "extent": [128, 128],
                    "bytes": 65536,
                    "bytesPerTexel": 4,
                    "initialLayout": "undefined",
                    "transferLayout": "transfer-dst",
                    "shaderLayout": "shader-read-only",
                    "waitForUploadFence": True,
                },
                "bufferUpload": {
                    "event": "initial-data-copied",
                    "name": "scene-vertex-buffer",
                    "usage": "vertex",
                    "bytes": 960,
                    "initialData": True,
                    "hostVisible": True,
                    "hostCoherent": True,
                    "staged": False,
                    "waitForFence": False,
                },
                "descriptor": {
                    "event": "writes-updated",
                    "set": 0,
                    "bindingCount": 4,
                    "sceneTextureBinding": 0,
                    "sceneSamplerBinding": 1,
                    "cameraUniformBinding": 2,
                    "lightingUniformBinding": 3,
                    "poolSizeCount": 3,
                    "maxSets": 1,
                    "writeCount": 4,
                },
                "oneTimeCommand": {
                    "event": "complete",
                    "name": "texture-upload",
                    "queueFamilyKnown": False,
                    "waitForFence": True,
                    "submitted": True,
                    "waited": True,
                },
                "shaderInterface": {
                    "version": 2,
                    "descriptorSet": 0,
                    "descriptorBindings": 4,
                    "vertexBindings": 2,
                    "vertexAttributes": 9,
                    "positionLocation": 0,
                    "normalLocation": 1,
                    "colorLocation": 2,
                    "uvLocation": 3,
                    "instanceTransformLocation": 4,
                    "instanceMaterialLocation": 8,
                },
                "frameResource": {
                    "event": "active-frame",
                    "frameSlotKnown": True,
                    "frameSlot": 0,
                    "slots": 2,
                    "cameraBuffers": 2,
                    "lightingBuffers": 2,
                    "instanceBuffers": 2,
                    "descriptorSets": 2,
                    "commandBuffers": 2,
                    "imageAvailableSemaphores": 2,
                    "renderFinishedSemaphores": 2,
                    "inFlightFences": 2,
                    "timestampQueryPools": 2,
                    "timestampSupported": True,
                    "readback": True,
                },
                "swapchain": {
                    "event": "created",
                    "reason": "vkCreateSwapchainKHR",
                    "width": 960,
                    "height": 640,
                    "imageCount": 3,
                    "format": "b8g8r8a8-unorm",
                    "presentMode": "fifo",
                    "readbackSupported": True,
                    "minimized": False,
                    "outOfDate": False,
                    "suboptimal": False,
                    "recreate": False,
                },
                "swapchainCapabilities": {
                    "event": "selected",
                    "minImageCount": 2,
                    "maxImageCount": 8,
                    "currentExtent": [960, 640],
                    "minExtent": [64, 64],
                    "maxExtent": [4096, 4096],
                    "transferSrcSupported": True,
                    "formats": ["b8g8r8a8-unorm"],
                    "presentModes": ["fifo", "mailbox"],
                    "selectedFormat": "b8g8r8a8-unorm",
                    "selectedPresentMode": "fifo",
                    "extentSource": "surface-current",
                    "imageCountReason": "min-plus-one",
                    "selectedImageCount": 3,
                },
                "frameGraph": {
                    "pass": "scene-color-depth",
                    "renderGraphPass": "scene-color-pass",
                    "renderGraphMapped": True,
                    "colorAttachments": 1,
                    "hasDepth": True,
                    "writesDepth": True,
                    "colorInitialLayout": "color-attachment",
                    "colorFinalLayout": "transfer-src",
                    "depthFinalLayout": "depth-stencil-attachment",
                },
                "renderGraphContract": {
                    "packageVersion": 1,
                    "packageHash": "abc123",
                    "packagePath": "docs/render-graph/bootstrap-contract-package.json",
                    "graphId": "bootstrap-render-graph",
                    "graphSource": "data/render-graph/bootstrap-graph.json",
                    "graphHash": "graph-hash",
                    "stateTraceHash": "trace-hash",
                    "backendBarriersHash": "barriers-hash",
                    "queueScheduleHash": "schedule-hash",
                    "queueCount": 2,
                    "resourceCount": 4,
                    "passCount": 4,
                    "scheduleEntryCount": 4,
                    "queueIds": ["graphics", "compute"],
                    "resourceIds": ["swapchain-color", "scene-color", "depth", "stats-buffer"],
                    "passIds": ["scene-depth-prepass", "scene-color-pass", "stats-prepare", "present-composite"],
                    "schedulePassIds": ["scene-depth-prepass", "scene-color-pass", "stats-prepare", "present-composite"],
                    "scheduleQueueIds": ["graphics", "graphics", "compute", "graphics"],
                    "scheduleFallbackQueueIds": ["", "", "graphics", ""],
                    "scheduleAsyncCandidatePassIds": ["stats-prepare"],
                    "asyncSchedulerPlanPassIds": ["stats-prepare"],
                    "asyncSchedulerPlanRequestedQueueIds": ["compute"],
                    "asyncSchedulerPlanExecutionQueueIds": ["graphics"],
                    "asyncSchedulerPlanModes": ["fallback"],
                    "asyncSchedulerPlanFallbackReasons": [
                        "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists."
                    ],
                    "asyncSchedulerPlanActivationAllowed": [False],
                    "asyncSchedulerPlanActivationDecisions": ["denied"],
                    "asyncSchedulerPlanActivationReasons": [
                        "Async scheduler activation requires unblocked readiness, measured backend evidence, compute execution, write approval, and async defaults."
                    ],
                    "asyncSchedulerPlanAnyAsyncEnabled": False,
                    "asyncSchedulerPlanSingleQueueFallback": True,
                    "asyncBackendAdapterBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncBackendAdapterAdapterIds": [
                        "vulkan-single-queue-fallback",
                        "dx12-direct-queue-fallback",
                        "webgpu-single-queue-fallback",
                    ],
                    "asyncBackendAdapterPassIds": ["stats-prepare", "stats-prepare", "stats-prepare"],
                    "asyncBackendAdapterRequestedQueueIds": ["compute", "compute", "compute"],
                    "asyncBackendAdapterExecutionQueueIds": ["graphics", "graphics", "graphics"],
                    "asyncBackendAdapterFallbackQueueIds": ["graphics", "graphics", "graphics"],
                    "asyncBackendAdapterModes": ["fallback", "fallback", "fallback"],
                    "asyncBackendAdapterCapabilities": ["device-dependent", "device-dependent", "fallback-only"],
                    "asyncBackendAdapterAsyncEnabled": [False, False, False],
                    "asyncBackendAdapterSharedPlanCompatible": [True, True, True],
                    "asyncBackendAdapterFallbackCompatible": [True, True, True],
                    "asyncDeviceTruthTablePath": "docs/render-graph/bootstrap-async-device-truth-table.json",
                    "asyncDeviceTruthTableMeasuredDeviceCount": 0,
                    "asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault": True,
                    "asyncDeviceTruthTableAllowUnknownDevices": True,
                    "asyncDeviceTruthTableUnknownDeviceMode": "fallback",
                    "asyncDeviceTruthTableBackendAsyncExecutionEnabled": False,
                    "asyncDeviceTruthTableAsyncDefaultAllowed": False,
                    "asyncDeviceTruthTableRequiredEvidence": [
                        "device-identity",
                        "driver-version",
                        "queue-family-topology",
                        "gpu-timing",
                        "cpu-timing",
                        "regression-window",
                    ],
                    "asyncDeviceTruthTableBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncDeviceTruthTableAsyncCapabilities": ["device-dependent", "device-dependent", "fallback-only"],
                    "asyncDeviceTruthTableAdapterIds": [
                        "vulkan-single-queue-fallback",
                        "dx12-direct-queue-fallback",
                        "webgpu-single-queue-fallback",
                    ],
                    "asyncDeviceTruthTableRequired": [True, True, True],
                    "asyncDeviceTruthTableMeasuredDeviceCounts": [0, 0, 0],
                    "asyncDeviceTruthTableUnknownDeviceModes": ["fallback", "fallback", "fallback"],
                    "asyncDeviceTruthTableAsyncDefaultAllowedByBackend": [False, False, False],
                    "asyncDeviceTruthTableFallbackCompatible": [True, True, True],
                    "asyncDeviceIdentityCapturePath": "docs/render-graph/bootstrap-async-device-identity-capture.json",
                    "asyncDeviceIdentityCaptureDryRunOnly": True,
                    "asyncDeviceIdentityCaptureAllowUnknownDevices": True,
                    "asyncDeviceIdentityCaptureUnknownDeviceMode": "fallback",
                    "asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled": False,
                    "asyncDeviceIdentityCaptureWritesTruthTableRows": False,
                    "asyncDeviceIdentityCaptureAsyncDefaultAllowed": False,
                    "asyncDeviceIdentityCaptureOutputRowReadyCount": 0,
                    "asyncDeviceIdentityCaptureRequiredEvidence": [
                        "device-identity",
                        "driver-version",
                        "queue-family-topology",
                        "gpu-timing",
                        "cpu-timing",
                        "regression-window",
                    ],
                    "asyncDeviceIdentityCaptureCapturedEvidence": [
                        "device-identity",
                        "driver-version",
                        "queue-family-topology",
                    ],
                    "asyncDeviceIdentityCaptureDeferredEvidence": ["gpu-timing", "cpu-timing", "regression-window"],
                    "asyncDeviceIdentityCaptureBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncDeviceIdentityCaptureModes": ["dry-run", "dry-run", "dry-run"],
                    "asyncDeviceIdentityCaptureDeviceIdentitySources": [
                        "VkPhysicalDeviceProperties",
                        "DXGI_ADAPTER_DESC",
                        "GPUAdapterInfo",
                    ],
                    "asyncDeviceIdentityCaptureDriverVersionSources": [
                        "VkPhysicalDeviceProperties.driverVersion",
                        "DXGI adapter driver version query",
                        "browser adapter info when available",
                    ],
                    "asyncDeviceIdentityCaptureQueueTopologySources": [
                        "vkGetPhysicalDeviceQueueFamilyProperties",
                        "D3D12 command queue capability probe",
                        "WebGPU queue model",
                    ],
                    "asyncDeviceIdentityCaptureOutputRowReady": [False, False, False],
                    "asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend": [False, False, False],
                    "asyncTimingEvidenceCapturePath": "docs/render-graph/bootstrap-async-timing-evidence-capture.json",
                    "asyncTimingEvidenceCaptureDryRunOnly": True,
                    "asyncTimingEvidenceCaptureAllowUnknownDevices": True,
                    "asyncTimingEvidenceCaptureUnknownDeviceMode": "fallback",
                    "asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled": False,
                    "asyncTimingEvidenceCaptureMeasurementExecutionEnabled": False,
                    "asyncTimingEvidenceCaptureWritesTruthTableRows": False,
                    "asyncTimingEvidenceCaptureAsyncDefaultAllowed": False,
                    "asyncTimingEvidenceCaptureMeasurementOutputReadyCount": 0,
                    "asyncTimingEvidenceCaptureOutputRowReadyCount": 0,
                    "asyncTimingEvidenceCaptureRequiredEvidence": [
                        "device-identity",
                        "driver-version",
                        "queue-family-topology",
                        "gpu-timing",
                        "cpu-timing",
                        "regression-window",
                    ],
                    "asyncTimingEvidenceCapturePrerequisiteEvidence": [
                        "device-identity",
                        "driver-version",
                        "queue-family-topology",
                    ],
                    "asyncTimingEvidenceCaptureCapturedEvidence": ["gpu-timing", "cpu-timing", "regression-window"],
                    "asyncTimingEvidenceCaptureBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncTimingEvidenceCaptureModes": ["dry-run", "dry-run", "dry-run"],
                    "asyncTimingEvidenceCaptureGpuTimingSources": [
                        "VkQueryPool timestamp queries",
                        "D3D12 timestamp query heap",
                        "WebGPU timestamp query when available",
                    ],
                    "asyncTimingEvidenceCaptureCpuTimingSources": [
                        "host monotonic frame phase timer",
                        "host monotonic frame phase timer",
                        "browser performance timeline",
                    ],
                    "asyncTimingEvidenceCaptureRegressionWindowSources": [
                        "quality gate scenario timing history",
                        "quality gate scenario timing history",
                        "browser scenario timing history",
                    ],
                    "asyncTimingEvidenceCaptureMeasurementOutputReady": [False, False, False],
                    "asyncTimingEvidenceCaptureOutputRowReady": [False, False, False],
                    "asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend": [False, False, False],
                    "asyncTimingSampleExportContractPath": "data/render-graph/async-timing-sample-export-contract.json",
                    "asyncTimingSampleExportDryRunOnly": True,
                    "asyncTimingSampleExportRuntimeWritesEnabled": False,
                    "asyncTimingSampleExportMeasurementExecutionEnabled": False,
                    "asyncTimingSampleExportWritesTruthTableRows": False,
                    "asyncTimingSampleExportAsyncDefaultAllowed": False,
                    "asyncTimingSampleExportAllowUnknownDevices": True,
                    "asyncTimingSampleExportUnknownDeviceMode": "fallback",
                    "asyncTimingSampleExportRoot": "build/async-timing-samples",
                    "asyncTimingSampleExportSampleFilePattern": "build/async-timing-samples/{backend}/{deviceHash}/timing-sample.json",
                    "asyncTimingSampleExportManifestFile": "build/async-timing-samples/manifest.json",
                    "asyncTimingSampleExportSchema": "schemas/render-graph/async-timing-samples.schema.json",
                    "asyncTimingSampleExportManifestFilesRepoRelative": True,
                    "asyncTimingSampleExportManifestFilesMatchPattern": True,
                    "asyncTimingSampleExportManifestFilesValidateAgainstSchema": True,
                    "asyncTimingSampleExportManifestRequiredFields": [
                        "schema",
                        "graph",
                        "capturePlan",
                        "generatedUtc",
                        "runtimeWritesEnabled",
                        "sampleFiles",
                    ],
                    "asyncTimingSampleExportBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncTimingSampleExportRuntimeReady": [False, False, False],
                    "asyncTimingSampleExportSampleOutputReady": [False, False, False],
                    "asyncTimingSampleExportManifestOutputReady": [False, False, False],
                    "asyncTimingSampleExportAsyncDefaultAllowedByBackend": [False, False, False],
                    "asyncTimingSampleExportWriteGuardBackendIds": ["vulkan", "dx12", "webgpu"],
                    "asyncTimingSampleExportWriteGuardManifestValidated": [True, True, True],
                    "asyncTimingSampleExportWriteGuardPathMatchesManifest": [True, True, True],
                    "asyncTimingSampleExportWriteGuardSamplePayloadValidated": [True, True, True],
                    "asyncTimingSampleExportWriteGuardExplicitApproval": [True, True, True],
                    "asyncTimingSampleExportWriteGuardAllowed": [False, False, False],
                    "asyncMeasurementIngestionContractPath": "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
                    "asyncMeasurementIngestionDryRunOnly": True,
                    "asyncMeasurementIngestionRuntimeWritesEnabled": False,
                    "asyncMeasurementIngestionMeasurementExecutionEnabled": False,
                    "asyncMeasurementIngestionWritesTruthTableRows": False,
                    "asyncMeasurementIngestionAsyncDefaultAllowed": False,
                    "asyncMeasurementIngestionAllowUnknownDevices": True,
                    "asyncMeasurementIngestionUnknownDeviceMode": "fallback",
                    "asyncMeasurementIngestionTimingSampleManifest": "build/async-timing-samples/manifest.json",
                    "asyncMeasurementIngestionTimingSampleSchema": "schemas/render-graph/async-timing-samples.schema.json",
                    "asyncMeasurementIngestionSourceTruthTable": "data/render-graph/async-device-truth-table.json",
                    "asyncMeasurementIngestionTruthTableSchema": "schemas/render-graph/async-device-truth-table-source.schema.json",
                    "asyncMeasurementIngestionStagedMeasurementRoot": "build/async-measurement-ingestion",
                    "asyncMeasurementIngestionCandidateTruthTablePatch": "build/async-measurement-ingestion/truth-table-patch.json",
                    "asyncMeasurementIngestionReport": "build/async-measurement-ingestion/ingestion-report.json",
                    "asyncMeasurementIngestionReadyCount": 0,
                    "asyncMeasurementIngestionRowsAcceptedCount": 0,
                    "asyncMeasurementIngestionTruthTablePatchReadyCount": 0,
                    "asyncMeasurementIngestionRequiredValidationGates": [
                        "manifest-schema-valid",
                        "sample-schema-valid",
                        "backend-coverage-valid",
                        "device-identity-valid",
                        "driver-version-valid",
                        "queue-family-topology-valid",
                        "gpu-timing-valid",
                        "cpu-timing-valid",
                        "regression-window-valid",
                        "async-default-denied",
                        "truth-table-write-denied",
                    ],
                    "asyncMeasurementIngestionBackendIds": ["dx12", "vulkan", "webgpu"],
                    "asyncMeasurementIngestionManifestSampleFilePresent": [True, True, True],
                    "asyncMeasurementIngestionTimingSamplePresent": [True, True, True],
                    "asyncMeasurementIngestionTruthTableRequired": [True, True, True],
                    "asyncMeasurementIngestionReady": [False, False, False],
                    "asyncMeasurementIngestionRowsAccepted": [False, False, False],
                    "asyncMeasurementIngestionTruthTablePatchReady": [False, False, False],
                    "asyncMeasurementIngestionAsyncDefaultAllowedByBackend": [False, False, False],
                    "asyncMeasurementIngestionWriteGuardBackendIds": ["dx12", "vulkan", "webgpu"],
                    "asyncMeasurementIngestionWriteGuardManifestValidated": [True, True, True],
                    "asyncMeasurementIngestionWriteGuardSamplesValidated": [True, True, True],
                    "asyncMeasurementIngestionWriteGuardTruthTablePatchValidated": [True, True, True],
                    "asyncMeasurementIngestionWriteGuardExplicitApproval": [True, True, True],
                    "asyncMeasurementIngestionWriteGuardAllowed": [False, False, False],
                    **async_measurement_ingestion_artifact_manifest_fields(),
                    "asyncReadinessSummaryPath": "docs/render-graph/bootstrap-async-readiness-summary.json",
                    "asyncReadinessSummaryStatus": "blocked_for_async_enablement",
                    "asyncReadinessSummaryBackendIds": ["dx12", "vulkan", "webgpu"],
                    "asyncReadinessSummarySchedulerModes": ["fallback", "fallback", "fallback"],
                    "asyncReadinessSummaryExecutionQueueIds": ["graphics", "graphics", "graphics"],
                    "asyncReadinessSummaryTruthTableMeasuredDeviceCounts": [0, 0, 0],
                    "asyncReadinessSummaryIdentityOutputRowReady": [False, False, False],
                    "asyncReadinessSummaryTimingMeasurementOutputReady": [False, False, False],
                    "asyncReadinessSummaryTimingOutputRowReady": [False, False, False],
                    "asyncReadinessSummarySampleOutputReady": [False, False, False],
                    "asyncReadinessSummaryManifestOutputReady": [False, False, False],
                    "asyncReadinessSummaryIngestionArtifactManifestPresent": [True, True, True],
                    "asyncReadinessSummaryIngestionArtifactManifestArtifactCounts": [2, 2, 2],
                    "asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable": [True, True, True],
                    "asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed": [False, False, False],
                    "asyncReadinessSummaryIngestionArtifactManifestWriteDecisions": ["denied", "denied", "denied"],
                    "asyncReadinessSummaryWriteGuardAllowed": [False, False, False],
                    "asyncReadinessSummaryAsyncDefaultAllowed": [False, False, False],
                    **async_scheduler_activation_preflight_fields(),
                    **async_scheduler_core_contract_fields(),
                    **async_backend_activation_matrix_fields(),
                    **async_activation_transition_checklist_fields(),
                    **async_activation_dependency_graph_fields(),
                    "selfCheckPassed": True,
                    "selfCheckStatus": "passed",
                },
                "validation": {
                    "requested": True,
                    "enabled": True,
                    "debugUtilsAvailable": True,
                    "debugMessengerCreated": True,
                    "layerName": "VK_LAYER_KHRONOS_validation",
                    "messageSeverity": "warning",
                    "messageType": "validation",
                    "messageId": "VUID-test",
                },
            },
        }])
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["contextCounts"]["logFilter"], 1)
        self.assertEqual(result["contextCounts"]["device"], 1)
        self.assertEqual(result["contextCounts"]["camera"], 1)
        self.assertEqual(result["contextCounts"]["frame"], 1)
        self.assertEqual(result["contextCounts"]["renderGraphContract"], 1)
        self.assertEqual(result["contextCounts"]["memory"], 1)
        self.assertEqual(result["contextCounts"]["material"], 1)
        self.assertEqual(result["contextCounts"]["pipeline"], 1)
        self.assertEqual(result["contextCounts"]["textureUpload"], 1)
        self.assertEqual(result["contextCounts"]["bufferUpload"], 1)
        self.assertEqual(result["contextCounts"]["descriptor"], 1)
        self.assertEqual(result["contextCounts"]["oneTimeCommand"], 1)
        self.assertEqual(result["contextCounts"]["shaderInterface"], 1)
        self.assertEqual(result["contextCounts"]["frameResource"], 1)
        self.assertEqual(result["contextCounts"]["swapchain"], 1)
        self.assertEqual(result["contextCounts"]["swapchainCapabilities"], 1)
        self.assertEqual(result["contextCounts"]["validation"], 1)
        self.assertEqual(result["errors"], [])

    def test_log_contract_accepts_async_identity_capture_with_device_evidence(self) -> None:
        result = run_scenario.validate_log_contract([selected_device_event(), render_graph_contract_event()])

        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["contextCounts"]["device"], 1)
        self.assertEqual(result["contextCounts"]["renderGraphContract"], 1)
        self.assertEqual(result["errors"], [])

    def test_log_contract_rejects_async_identity_capture_without_device_evidence(self) -> None:
        result = run_scenario.validate_log_contract([render_graph_contract_event()])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("requires a renderer.device.adapter selected device log event" in error for error in result["errors"]))

    def test_log_contract_rejects_async_identity_capture_row_ready_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncDeviceIdentityCaptureOutputRowReady"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan output row ready must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_timing_measurement_ready_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncTimingEvidenceCaptureMeasurementOutputReady"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan measurement output ready must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_timing_sample_export_ready_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncTimingSampleExportRuntimeReady"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan runtime export ready must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_timing_sample_export_write_guard_allowed_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncTimingSampleExportWriteGuardAllowed"][1] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("dx12 write guard allowed must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_measurement_ingestion_ready_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncMeasurementIngestionReady"][1] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan ingestion ready must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_measurement_ingestion_write_guard_allowed_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncMeasurementIngestionWriteGuardAllowed"][2] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("webgpu write guard allowed must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_measurement_ingestion_artifact_manifest_mutation_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed"] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async measurement ingestion artifact manifest "
            "#1.asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed must be false",
            result["errors"],
        )

    def test_log_contract_rejects_async_measurement_ingestion_artifact_manifest_write_decision_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncMeasurementIngestionArtifactManifestWriteDecisions"][0] = "accepted"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("ingestion-report write decision must be denied" in error for error in result["errors"]))

    def test_log_contract_rejects_async_readiness_ready_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncReadinessSummaryWriteGuardAllowed"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("dx12 write guard allowed must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_readiness_execution_queue_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncReadinessSummaryExecutionQueueIds"][1] = "compute"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan execution queue must be graphics" in error for error in result["errors"]))

    def test_log_contract_rejects_async_readiness_ingestion_manifest_mutation_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(
            any("dx12 ingestion artifact manifest truth-table mutation allowed must be false" in error for error in result["errors"])
        )

    def test_log_contract_rejects_async_readiness_ingestion_manifest_write_decision_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncReadinessSummaryIngestionArtifactManifestWriteDecisions"][1] = "accepted"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan ingestion artifact manifest write decision must be denied" in error for error in result["errors"]))

    def test_log_contract_rejects_async_scheduler_activation_allowed_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncSchedulerActivationAllowed"] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async scheduler activation preflight #1.asyncSchedulerActivationAllowed must be false",
            result["errors"],
        )

    def test_log_contract_rejects_async_scheduler_activation_backend_allowed_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncSchedulerActivationAllowedByBackend"][2] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("webgpu activation allowed must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_scheduler_core_runtime_activation_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncSchedulerCoreBackendRuntimeActivationAllowed"][1] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("vulkan runtime activation allowed must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_scheduler_core_backend_async_execution_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncSchedulerCoreBackendAsyncExecutionEnabled"] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async scheduler core #1.asyncSchedulerCoreBackendAsyncExecutionEnabled must be false",
            result["errors"],
        )

    def test_log_contract_rejects_async_scheduler_plan_activation_allowed_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncSchedulerPlanActivationAllowed"][0] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async scheduler activation preflight #1.asyncSchedulerPlanActivationAllowed must match generated preflight decision",
            result["errors"],
        )

    def test_log_contract_rejects_async_backend_activation_effective_async_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncBackendActivationMatrixEffectiveAsyncEnabled"][1] = True

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("dx12.stats-prepare.effective async enabled must be false" in error for error in result["errors"]))

    def test_log_contract_rejects_async_activation_transition_checklist_status_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncActivationTransitionChecklistStatus"] = "ready"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async activation transition checklist #1.asyncActivationTransitionChecklistStatus must match generated transition checklist",
            result["errors"],
        )

    def test_log_contract_rejects_async_activation_transition_checklist_item_drift(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncActivationTransitionChecklistItemIds"][0] = "missing-audit-trail"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async activation transition checklist #1.asyncActivationTransitionChecklistItemIds must match generated transition checklist",
            result["errors"],
        )

    def test_log_contract_rejects_async_activation_dependency_graph_status_claim(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncActivationDependencyGraphStatus"] = "ready"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async activation dependency graph #1.asyncActivationDependencyGraphStatus must match generated dependency graph",
            result["errors"],
        )

    def test_log_contract_rejects_async_activation_dependency_graph_edge_drift(self) -> None:
        event = render_graph_contract_event()
        event["context"]["renderGraphContract"]["asyncActivationDependencyGraphEdgeToIds"][0] = "checklist:missing-audit-trail"

        result = run_scenario.validate_log_contract([selected_device_event(), event])

        self.assertEqual(result["status"], "fail")
        self.assertIn(
            "renderGraphContract async activation dependency graph #1.asyncActivationDependencyGraphEdgeToIds must match generated dependency graph",
            result["errors"],
        )

    def test_dependency_graph_contract_rejects_missing_checklist_node(self) -> None:
        dependency_graph = copy.deepcopy(run_scenario.ASYNC_ACTIVATION_DEPENDENCY_GRAPH)
        dependency_graph["nodes"] = [
            node for node in dependency_graph["nodes"] if node["id"] != "checklist:runtime-header-effective-async"
        ]

        errors = run_scenario.validate_async_activation_dependency_graph_contract(dependency_graph)

        self.assertIn(
            "async activation dependency graph.nodes missing checklist item nodes: checklist:runtime-header-effective-async",
            errors,
        )

    def test_dependency_graph_contract_rejects_async_state_claim(self) -> None:
        dependency_graph = copy.deepcopy(run_scenario.ASYNC_ACTIVATION_DEPENDENCY_GRAPH)
        dependency_graph["nodes"][0]["currentState"] = "async"

        errors = run_scenario.validate_async_activation_dependency_graph_contract(dependency_graph)

        self.assertTrue(any("currentState must remain blocked" in error for error in errors))

    def test_log_contract_rejects_unknown_category(self) -> None:
        result = run_scenario.validate_log_contract([{
            "time": {"utc": "2026-06-19T00:00:00.000Z", "elapsedMs": 1},
            "thread": {"id": "123"},
            "severity": "Info",
            "category": "renderer.surprise.taxonomy",
            "message": "bad category",
            "context": {},
        }])
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("category is unknown" in error for error in result["errors"]))

    def test_log_contract_rejects_bad_context_shape(self) -> None:
        result = run_scenario.validate_log_contract([{
            "time": {"utc": "2026-06-19T00:00:00.000Z", "elapsedMs": 1},
            "thread": {"id": "123"},
            "severity": "Banana",
            "category": "app.lifecycle",
            "message": "bad",
            "context": {
                "mystery": {},
                "logFilter": {"include": "app.*", "exclude": [False], "minSeverity": 2},
                "device": {
                    "event": 7,
                    "name": False,
                    "type": 3,
                    "vendorId": "nvidia",
                    "deviceId": False,
                    "apiVersion": "1.3",
                    "driverVersion": [],
                    "queueFamily": "zero",
                    "queueCount": False,
                    "graphics": "yes",
                    "present": "true",
                    "timestampSupported": "yes",
                    "timestampValidBits": "64",
                    "timestampPeriodNanoseconds": "one",
                    "geometryShader": "yes",
                    "samplerAnisotropy": "yes",
                    "fillModeNonSolid": "no",
                },
                "resource": {"id": 1, "name": "scene-vertex-buffer", "type": "buffer", "event": 7, "liveResourcesAfter": "many"},
                "memory": {
                    "event": 7,
                    "allocationCount": "many",
                    "blockCount": False,
                    "allocationBytes": "large",
                    "blockBytes": [],
                    "budgetAvailable": "yes",
                    "heapCount": "two",
                    "heapUsageBytes": False,
                    "heapBudgetBytes": "huge",
                    "heaps": [{"index": "zero", "usageBytes": "many"}],
                },
                "frame": {"index": 1, "cpuFrameMs": "fast", "gpuFrameMs": "instant", "gpuTimestampValid": "yes"},
                "material": {
                    "reason": "initial",
                    "tint": [1.0, "green", 0.6],
                    "textureMix": "most",
                    "emissive": 0.0,
                    "textureSetIndex": "two",
                    "textureAtlasTile": [0, False],
                    "textureAtlasGrid": [2, 0],
                },
                "camera": {"viewPreset": "front", "distance": "near", "fovDegrees": 36, "yaw": 0, "pitch": 0, "paused": "false"},
                "screenshot": {
                    "event": False,
                    "captureKind": 3,
                    "sequence": False,
                    "path": 7,
                    "metadataPath": False,
                    "renderMode": 1,
                    "viewPreset": 2,
                    "width": "wide",
                    "height": False,
                    "format": 44,
                    "readbackBytes": "many",
                    "readback": "yes",
                    "metadata": "true",
                    "waitForFence": "sometimes",
                },
                "textureUpload": {
                    "event": "plan",
                    "format": 7,
                    "extent": [128, False],
                    "bytes": "65536",
                    "bytesPerTexel": 4,
                    "initialLayout": "undefined",
                    "transferLayout": "transfer-dst",
                    "shaderLayout": "shader-read-only",
                    "waitForUploadFence": "yes",
                },
                "bufferUpload": {
                    "event": False,
                    "name": 3,
                    "usage": 7,
                    "bytes": "960",
                    "initialData": "yes",
                    "hostVisible": "true",
                    "hostCoherent": "true",
                    "staged": "no",
                    "waitForFence": "sometimes",
                },
                "descriptor": {
                    "event": 3,
                    "set": "zero",
                    "bindingCount": 4,
                    "sceneTextureBinding": 0,
                    "sceneSamplerBinding": 1,
                    "cameraUniformBinding": 2,
                    "lightingUniformBinding": 3,
                    "poolSizeCount": 3,
                    "maxSets": 1,
                    "writeCount": "four",
                },
                "oneTimeCommand": {
                    "event": 3,
                    "name": False,
                    "queueFamilyKnown": "yes",
                    "queueFamily": "zero",
                    "waitForFence": "true",
                    "submitted": True,
                    "waited": "eventually",
                },
                "shaderInterface": {
                    "version": "two",
                    "descriptorSet": 0,
                    "descriptorBindings": 4,
                    "vertexBindings": 2,
                    "vertexAttributes": 9,
                    "positionLocation": 0,
                    "normalLocation": 1,
                    "colorLocation": 2,
                    "uvLocation": 3,
                    "instanceTransformLocation": 4,
                    "instanceMaterialLocation": False,
                },
                "frameResource": {
                    "event": False,
                    "frameSlotKnown": "yes",
                    "frameSlot": False,
                    "slots": "two",
                    "cameraBuffers": 2,
                    "lightingBuffers": 2,
                    "instanceBuffers": 2,
                    "descriptorSets": 2,
                    "commandBuffers": 2,
                    "imageAvailableSemaphores": 2,
                    "renderFinishedSemaphores": 2,
                    "inFlightFences": 2,
                    "timestampQueryPools": 2,
                    "timestampSupported": "yes",
                    "readback": "true",
                },
                "swapchain": {
                    "event": False,
                    "reason": 7,
                    "width": "wide",
                    "height": False,
                    "imageCount": "three",
                    "format": 44,
                    "presentMode": False,
                    "readbackSupported": "yes",
                    "minimized": "false",
                    "outOfDate": "true",
                    "suboptimal": "no",
                    "recreate": "yes",
                },
                "swapchainCapabilities": {
                    "event": False,
                    "minImageCount": "two",
                    "maxImageCount": False,
                    "currentExtent": ["wide", 640],
                    "minExtent": [64],
                    "maxExtent": [4096, False],
                    "transferSrcSupported": "yes",
                    "formats": ["b8g8r8a8-unorm", False],
                    "presentModes": "fifo",
                    "selectedFormat": 7,
                    "selectedPresentMode": False,
                    "extentSource": 3,
                    "imageCountReason": False,
                    "selectedImageCount": "three",
                },
            },
        }])
        self.assertEqual(result["status"], "fail")
        self.assertTrue(any("unknown context keys" in error for error in result["errors"]))
        self.assertTrue(any("logFilter.include" in error for error in result["errors"]))
        self.assertTrue(any("logFilter.exclude" in error for error in result["errors"]))
        self.assertTrue(any("logFilter.minSeverity" in error for error in result["errors"]))
        self.assertTrue(any("device.event" in error for error in result["errors"]))
        self.assertTrue(any("device.vendorId" in error for error in result["errors"]))
        self.assertTrue(any("device.graphics" in error for error in result["errors"]))
        self.assertTrue(any("device.timestampPeriodNanoseconds" in error for error in result["errors"]))
        self.assertTrue(any("resource.event" in error for error in result["errors"]))
        self.assertTrue(any("resource.liveResourcesAfter" in error for error in result["errors"]))
        self.assertTrue(any("frame.cpuFrameMs" in error for error in result["errors"]))
        self.assertTrue(any("frame.gpuFrameMs" in error for error in result["errors"]))
        self.assertTrue(any("frame.gpuTimestampValid" in error for error in result["errors"]))
        self.assertTrue(any("material.tint" in error for error in result["errors"]))
        self.assertTrue(any("material.textureMix" in error for error in result["errors"]))
        self.assertTrue(any("material.textureSetIndex" in error for error in result["errors"]))
        self.assertTrue(any("material.textureAtlasTile" in error for error in result["errors"]))
        self.assertTrue(any("material.textureAtlasGrid" in error for error in result["errors"]))
        self.assertTrue(any("camera.distance" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.event" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.captureKind" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.sequence" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.path" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.metadataPath" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.width" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.height" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.format" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.readbackBytes" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.readback" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.metadata" in error for error in result["errors"]))
        self.assertTrue(any("screenshot.waitForFence" in error for error in result["errors"]))
        self.assertTrue(any("textureUpload.format" in error for error in result["errors"]))
        self.assertTrue(any("textureUpload.extent" in error for error in result["errors"]))
        self.assertTrue(any("textureUpload.bytes" in error for error in result["errors"]))
        self.assertTrue(any("textureUpload.waitForUploadFence" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.event" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.name" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.usage" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.bytes" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.initialData" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.hostVisible" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.staged" in error for error in result["errors"]))
        self.assertTrue(any("bufferUpload.waitForFence" in error for error in result["errors"]))
        self.assertTrue(any("descriptor.event" in error for error in result["errors"]))
        self.assertTrue(any("descriptor.set" in error for error in result["errors"]))
        self.assertTrue(any("descriptor.writeCount" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.event" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.name" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.queueFamilyKnown" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.queueFamily" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.waitForFence" in error for error in result["errors"]))
        self.assertTrue(any("oneTimeCommand.waited" in error for error in result["errors"]))
        self.assertTrue(any("shaderInterface.version" in error for error in result["errors"]))
        self.assertTrue(any("shaderInterface.instanceMaterialLocation" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.event" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.frameSlotKnown" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.frameSlot" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.slots" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.timestampSupported" in error for error in result["errors"]))
        self.assertTrue(any("frameResource.readback" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.event" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.reason" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.width" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.height" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.imageCount" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.format" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.presentMode" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.readbackSupported" in error for error in result["errors"]))
        self.assertTrue(any("swapchain.recreate" in error for error in result["errors"]))
        self.assertTrue(any("swapchainCapabilities.event" in error for error in result["errors"]))
        self.assertTrue(any("swapchainCapabilities.currentExtent" in error for error in result["errors"]))
        self.assertTrue(any("swapchainCapabilities.formats" in error for error in result["errors"]))
        self.assertTrue(any("swapchainCapabilities.presentModes" in error for error in result["errors"]))
        self.assertTrue(any("swapchainCapabilities.selectedImageCount" in error for error in result["errors"]))
        self.assertTrue(any("severity is unknown" in error for error in result["errors"]))

    def test_evidence_index_samples_context_blocks(self) -> None:
        index = run_scenario.build_evidence_index([
            {
                "severity": "Info",
                "category": "app.lifecycle",
                "message": "GPU: swapchain created",
                "context": {"swapchain": {"event": "created"}, "mystery": {}},
            },
            {
                "severity": "Info",
                "category": "renderer.frame.metrics",
                "message": "GPU frame metrics",
                "context": {"frame": {"index": 1}, "swapchain": {"event": "active"}},
            },
        ], sample_limit=1)

        self.assertEqual(index["swapchain"]["count"], 2)
        self.assertEqual(index["swapchain"]["samples"][0]["eventNumber"], 1)
        self.assertEqual(index["swapchain"]["samples"][0]["context"]["event"], "created")
        self.assertEqual(index["frame"]["count"], 1)
        self.assertNotIn("mystery", index)

    def test_verifier_command_adds_scripted_inputs(self) -> None:
        command = run_scenario.verifier_command({
            "render": {"mode": "gpu"},
            "inputs": [
                {"frame": 5, "key": "2"},
                {"frame": 10, "key": "F4"},
                {"frame": 15, "key": "Space"},
                {"frame": 20, "key": "]"},
                {"frame": 25, "resize": "800x540"},
            ],
        }, Path("app.exe"), Path("out"))
        self.assertIn("--app-arg=--isolate-input", command)
        self.assertIn("--app-arg=--scripted-input", command)
        self.assertIn("--app-arg=--scripted-resize", command)
        self.assertIn("--app-arg=5:2", command)
        self.assertIn("--app-arg=10:F4", command)
        self.assertIn("--app-arg=15:Space", command)
        self.assertIn("--app-arg=20:]", command)
        self.assertIn("--app-arg=25:800x540", command)

    def test_verifier_command_adds_baseline_options(self) -> None:
        command = run_scenario.verifier_command({
            "render": {
                "mode": "headless-gpu",
                "baseline": "tests/baselines/headless.ppm",
                "baselineMaxChangedByteRatio": 0.01,
                "baselineMaxMeanByteDelta": 0.5,
            }
        }, Path("app.exe"), Path("out"))
        self.assertIn("--baseline", command)
        self.assertIn("--baseline-max-changed-byte-ratio", command)
        self.assertIn("--baseline-max-mean-byte-delta", command)

    def test_verifier_command_adds_animation_speed(self) -> None:
        command = run_scenario.verifier_command({
            "render": {
                "mode": "headless-gpu",
                "animationTime": "0.50",
                "animationSpeed": "2.50",
            }
        }, Path("app.exe"), Path("out"))
        self.assertIn("--animation-time", command)
        self.assertIn("0.50", command)
        self.assertIn("--animation-speed", command)
        self.assertIn("2.50", command)

    def test_artifact_expectations_check_output_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_dir = Path(temp)
            artifact = out_dir / "window_capture_001.ppm"
            artifact.write_bytes(b"12345")
            results, errors = run_scenario.evaluate_artifacts(out_dir, {
                "artifacts": [{"path": "window_capture_001.ppm", "minBytes": 3}]
            })
            self.assertEqual(errors, [])
            self.assertTrue(results[0]["passed"])

    def test_artifact_expectations_accept_json_subset(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            out_dir = Path(temp)
            artifact = out_dir / "window_capture_001.json"
            artifact.write_text(json.dumps({
                "contracts": {
                    "frameGraphPass": "scene-color-depth",
                    "renderGraphPass": "scene-color-pass",
                    "renderGraphMapped": True,
                    "asyncScheduler": {
                        "pass": "stats-prepare",
                        "queue": "compute",
                        "fallbackQueue": "graphics",
                        "mode": "fallback",
                        "asyncEnabledByDefault": False,
                        "reason": "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists.",
                        "requiresDeviceTruthTable": True,
                        "requiresGpuTiming": True,
                        "requiresCpuTiming": True,
                        "regressionWindow": "future-ci-matrix",
                    },
                }
            }), encoding="utf-8")
            results, errors = run_scenario.evaluate_artifacts(out_dir, {
                "artifacts": [{
                    "path": "window_capture_001.json",
                    "minBytes": 3,
                    "jsonContains": {
                        "contracts": {
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                            "asyncScheduler": {
                                "pass": "stats-prepare",
                                "queue": "compute",
                                "fallbackQueue": "graphics",
                                "mode": "fallback",
                                "asyncEnabledByDefault": False,
                                "reason": "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists.",
                                "requiresDeviceTruthTable": True,
                                "requiresGpuTiming": True,
                                "requiresCpuTiming": True,
                                "regressionWindow": "future-ci-matrix",
                            },
                        }
                    },
                }]
            })
            self.assertEqual(errors, [])
            self.assertTrue(results[0]["passed"])
            self.assertTrue(results[0]["jsonMatch"])

    def test_artifact_expectations_reject_parent_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            _, errors = run_scenario.evaluate_artifacts(Path(temp), {
                "artifacts": [{"path": "../outside.ppm"}]
            })
            self.assertEqual(len(errors), 1)

    def test_verifier_artifact_summary_keeps_review_fields(self) -> None:
        summary = run_scenario.verifier_artifact_summary({
            "log": "app.log",
            "screenshot": "scene.ppm",
            "imageStats": {"width": 2, "height": 1},
            "metadata": {
                "captureKind": "window-final",
                "image": "scene.ppm",
                "scene": "textured-cubes",
                "width": 960,
                "height": 640,
                "renderMode": "albedo",
                "viewPreset": "isometric",
                "animationTime": 1.25,
                "animationSpeed": 2.5,
                "camera": {"yaw": -0.65},
                "light": {"ambient": 0.34},
            },
            "frameDiffStats": None,
        })
        self.assertEqual(summary["screenshot"], "scene.ppm")
        self.assertEqual(summary["metadata"]["renderMode"], "albedo")
        self.assertEqual(summary["metadata"]["viewPreset"], "isometric")
        self.assertEqual(summary["metadata"]["animationSpeed"], 2.5)

    def test_markdown_report_includes_structured_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scenario-report.md"
            report = {
                "scenario": {"name": "report-test", "feature": "Feature", "report": {"hints": []}},
                "status": "pass",
                "errors": [],
                "build": [],
                "verifier": {"command": ["python", "verify.py"], "returncode": 0, "stdoutTail": [], "stderrTail": []},
                "provenance": {
                    "preset": "vs2022-debug",
                    "executable": "build/vs2022-debug/bin/Debug/vulkan_sample.exe",
                    "executableExists": True,
                    "shaderDir": "build/shaders",
                    "commandHash": "abc123",
                    "runner": "tools/run_scenario.py",
                    "python": "3.12.0",
                },
                "verifierArtifacts": {
                    "screenshot": "scene.ppm",
                    "screenshotPng": "scene.png",
                    "imageStats": {"width": 960, "height": 640},
                    "frameDiffStats": None,
                    "metadata": {
                        "captureKind": "window-final",
                        "scene": "textured-cubes",
                        "renderMode": "albedo",
                        "viewPreset": "isometric",
                        "clearColor": [0.18, 0.05, 0.22],
                        "width": 960,
                        "height": 640,
                        "camera": {"yaw": -0.65},
                        "light": {"ambient": 0.34},
                        "contracts": {
                            "shaderInterfaceVersion": 2,
                            "descriptorSet": 0,
                            "descriptorBindings": 4,
                            "vertexBindings": 2,
                            "vertexAttributes": 9,
                            "frameGraphPass": "scene-color-depth",
                            "pipelineVariant": "scene-inspection-color-depth",
                        },
                    },
                },
                "expectations": [{
                    "type": "expectedEvent",
                    "index": 1,
                    "passed": True,
                    "matchCount": 1,
                    "matchedEvent": {
                        "severity": "Info",
                        "category": "app.lifecycle",
                        "message": "GPU render mode: scripted albedo",
                        "context": {"render": {"mode": "albedo"}},
                    },
                }, {
                    "type": "negativeSeverity",
                    "severityAtOrAbove": "Error",
                    "passed": True,
                    "matchCount": 0,
                }],
                "artifactExpectations": [],
                "logContract": {
                    "status": "pass",
                    "eventCount": 2,
                    "contextCounts": {"render": 1},
                    "errors": [],
                },
                "evidenceIndex": {
                    "render": {
                        "count": 1,
                        "samples": [{
                            "eventNumber": 12,
                            "severity": "Info",
                            "category": "app.lifecycle",
                            "message": "GPU render mode: scripted albedo",
                            "context": {"mode": "albedo", "viewPreset": "isometric"},
                        }],
                    }
                },
                "relevantEvents": [],
                "lastEvents": [],
                "artifacts": {
                    "outDir": "out",
                    "verifierReport": "results.json",
                    "log": "app.log",
                    "jsonReport": "scenario-report.json",
                },
            }
            run_scenario.write_markdown_report(path, report)
            text = path.read_text(encoding="utf-8")
            self.assertIn("## Render Evidence", text)
            self.assertIn("## Provenance", text)
            self.assertIn("Command hash: `abc123`", text)
            self.assertIn("Screenshot PNG", text)
            self.assertIn("mode=`albedo` view=`isometric`", text)
            self.assertIn("Clear color", text)
            self.assertIn("Contracts", text)
            self.assertIn("\"pipelineVariant\":\"scene-inspection-color-depth\"", text)
            self.assertIn("\"render\":{\"mode\":\"albedo\"}", text)
            self.assertIn("negativeSeverity `Error`", text)
            self.assertIn("## Log Contract", text)
            self.assertIn("Context counts", text)
            self.assertIn("## Evidence Index", text)
            self.assertIn("`render` count=`1`", text)
            self.assertIn("#12 `Info` `app.lifecycle`", text)
            self.assertIn("\"viewPreset\":\"isometric\"", text)

    def test_valid_scenario_schema_passes(self) -> None:
        scenario = {
            "name": "valid",
            "feature": "Valid scenario",
            "render": {
                "mode": "gpu",
                "scene": "textured-cubes",
                "frames": 30,
                "width": 320,
                "height": 240,
                "requireScreenshot": True,
                "renderMode": "lit",
                "clearColor": "0.11,0.17,0.23",
                "materialTint": "1.0,0.8,0.6",
                "materialTextureMix": 0.65,
                "materialEmissive": "0.15",
                "view": "front",
                "baseline": "tests/baselines/example.ppm",
                "baselineMaxChangedByteRatio": 0.01,
                "baselineMaxMeanByteDelta": 0.5,
            },
            "inputs": [{"frame": 5, "key": "Space"}, {"frame": 6, "key": "N"}, {"frame": 7, "key": "8"}, {"frame": 8, "key": "P"}, {"frame": 9, "resize": "800x540"}],
            "expectations": {
                "events": [{
                    "severity": "Info",
                    "category": "app.lifecycle",
                    "messageContains": "started",
                    "context": {
                        "pipeline": {
                            "event": "hit",
                            "variant": "scene-color-depth",
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                        },
                        "frameGraph": {
                            "pass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                            "colorFinalLayout": "present-src",
                        },
                    },
                }],
                "negative": {
                    "noSeverityAtOrAbove": ["Error"],
                    "messageNotContains": ["device lost"],
                    "noCategoryOutside": ["app.*"],
                    "noCategoryMatching": ["renderer.resource.*"],
                    "noValidationMessages": True,
                },
                "artifacts": [{"path": "window_capture_001.ppm", "minBytes": 100}],
            },
            "log": {"minSeverity": "debug"},
            "report": {"lastEvents": 10, "hints": ["Check JSONL first."]},
        }
        self.assertEqual(run_scenario.validate_scenario(scenario), [])

    def test_scenario_schema_reference_includes_current_runner_contract(self) -> None:
        text = run_scenario.scenario_schema_reference()
        for expected in (
            "`swapchainCapabilities`",
            "`device`",
            "`noCategoryMatching`",
            "`baselineMaxMeanByteDelta`",
            "`renderer.validation.message`",
        ):
            self.assertIn(expected, text)

    def test_checked_in_scenario_schema_reference_is_current(self) -> None:
        path = run_scenario.repo_root() / run_scenario.SCENARIO_SCHEMA_DOC_PATH
        self.assertEqual(path.read_text(encoding="utf-8"), run_scenario.scenario_schema_reference())

    def test_scenario_validation_rejects_unknown_top_level_key(self) -> None:
        errors = run_scenario.validate_scenario({"render": {}, "surprise": True})
        self.assertTrue(any("unknown top-level keys" in error for error in errors))

    def test_scenario_validation_requires_render_block(self) -> None:
        errors = run_scenario.validate_scenario({"name": "missing-render"})
        self.assertIn("missing required top-level key: render", errors)

    def test_scenario_validation_rejects_bad_render_mode(self) -> None:
        errors = run_scenario.validate_scenario({"render": {"mode": "cinematic"}})
        self.assertTrue(any("render.mode" in error for error in errors))

    def test_scenario_validation_rejects_bad_scripted_input(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "inputs": [{"frame": 0, "key": "PageUp"}],
        })
        self.assertTrue(any("inputs[1].frame" in error for error in errors))
        self.assertTrue(any("inputs[1].key" in error for error in errors))

    def test_scenario_validation_rejects_bad_scripted_resize(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "inputs": [{"frame": 1, "resize": "wide"}, {"frame": 2, "key": "P", "resize": "800x540"}],
        })
        self.assertTrue(any("inputs[1].resize" in error for error in errors))
        self.assertTrue(any("inputs[2] must include exactly one" in error for error in errors))

    def test_scenario_validation_rejects_unsafe_artifact_path(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {"artifacts": [{"path": "../escape.ppm"}]},
        })
        self.assertTrue(any("expectations.artifacts[1].path" in error for error in errors))

    def test_scenario_validation_accepts_full_render_graph_contract_subset(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {
                "artifacts": [{
                    "path": "scene.json",
                    "jsonContains": {
                        "contracts": {
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                            "asyncScheduler": {
                                "pass": "stats-prepare",
                                "queue": "compute",
                                "fallbackQueue": "graphics",
                                "mode": "fallback",
                                "asyncEnabledByDefault": False,
                                "reason": "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists.",
                                "requiresDeviceTruthTable": True,
                                "requiresGpuTiming": True,
                                "requiresCpuTiming": True,
                                "regressionWindow": "future-ci-matrix",
                            },
                        },
                    },
                }],
            },
        })
        self.assertFalse(any("jsonContains.contracts" in error for error in errors), errors)

    def test_scenario_validation_rejects_partial_render_graph_contract_subset(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {
                "artifacts": [{
                    "path": "scene.json",
                    "jsonContains": {
                        "contracts": {
                            "renderGraphPass": "scene-color-pass",
                        },
                    },
                }],
            },
        })
        self.assertTrue(any("jsonContains.contracts.frameGraphPass" in error for error in errors))
        self.assertTrue(any("jsonContains.contracts.renderGraphMapped" in error for error in errors))
        self.assertTrue(any("jsonContains.contracts.asyncScheduler" in error for error in errors))

    def test_scenario_validation_rejects_partial_frame_graph_context_mapping(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {
                "events": [{
                    "context": {
                        "frameGraph": {
                            "pass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                        },
                    },
                }],
            },
        })
        self.assertTrue(any("context.frameGraph.renderGraphMapped" in error for error in errors))

    def test_scenario_validation_rejects_partial_pipeline_context_mapping(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {
                "events": [{
                    "context": {
                        "pipeline": {
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphMapped": True,
                        },
                    },
                }],
            },
        })
        self.assertTrue(any("context.pipeline.renderGraphPass" in error for error in errors))

    def test_scenario_validation_accepts_full_render_graph_log_context_mapping(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {},
            "expectations": {
                "events": [{
                    "context": {
                        "frameGraph": {
                            "pass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                        },
                        "pipeline": {
                            "frameGraphPass": "scene-color-depth",
                            "renderGraphPass": "scene-color-pass",
                            "renderGraphMapped": True,
                        },
                    },
                }],
            },
        })
        self.assertFalse(any("context.frameGraph" in error or "context.pipeline" in error for error in errors), errors)

    def test_scenario_validation_rejects_unsafe_baseline_path(self) -> None:
        errors = run_scenario.validate_scenario({
            "render": {"baseline": "../escape.ppm"},
        })
        self.assertTrue(any("render.baseline" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
