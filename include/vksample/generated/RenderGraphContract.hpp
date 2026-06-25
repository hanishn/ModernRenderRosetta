#pragma once

// Generated from data/render-graph. Do not hand-edit.

#include <string_view>

namespace vksample::generated::render_graph {

inline constexpr int kContractPackageVersion = 1;
inline constexpr const char* kContractPackageHash = "9cca8804ae337b28dd04989efefdecc3d828a145450c6009da560d47dc48ea21";
inline constexpr const char* kContractPackagePath = "docs/render-graph/bootstrap-contract-package.json";
inline constexpr const char* kBootstrapGraphId = "bootstrap-render-graph";
inline constexpr const char* kBootstrapGraphSource = "data/render-graph/bootstrap-graph.json";
inline constexpr const char* kBootstrapGraphHash = "db069b7458bcea1bc11e193c7011d16ba4340f208a0e03fcf4b7a6333313dd77";
inline constexpr const char* kBootstrapStateTraceHash = "d7a97eef8478239035e6a458dcee1dbb00794e2332712b0a9d5e6ecb2bf907e5";
inline constexpr const char* kBootstrapBackendBarriersHash = "315ac5c3b566e5972c3a9185944135510c1dbe844c2eef5a5df2c6c1635aa5dc";
inline constexpr const char* kBootstrapQueueScheduleHash = "cf4db9856faaaa8b0fec020488c8e7c3395b14d66ea38105f3a08a52a4c99f28";
inline constexpr const char* kBootstrapAsyncMeasuredDefaultsPath = "docs/render-graph/bootstrap-async-measured-defaults.json";
inline constexpr const char* kBootstrapAsyncBackendPlanAdaptersPath = "docs/render-graph/bootstrap-async-backend-plan-adapters.json";
inline constexpr const char* kBootstrapAsyncDeviceTruthTablePath = "docs/render-graph/bootstrap-async-device-truth-table.json";
inline constexpr const char* kBootstrapAsyncDeviceIdentityCapturePath = "docs/render-graph/bootstrap-async-device-identity-capture.json";
inline constexpr const char* kBootstrapAsyncTimingEvidenceCapturePath = "docs/render-graph/bootstrap-async-timing-evidence-capture.json";
inline constexpr const char* kBootstrapAsyncTimingSampleExportContractPath = "data/render-graph/async-timing-sample-export-contract.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionContractPath =
    "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestPath =
    "build/async-measurement-ingestion/artifact-manifest.json";
inline constexpr const char* kBootstrapAsyncReadinessSummaryPath = "docs/render-graph/bootstrap-async-readiness-summary.json";
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightPath =
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json";
inline constexpr const char* kBootstrapAsyncSchedulerCoreContractPath = "docs/render-graph/bootstrap-async-scheduler-core-contract.json";
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixPath =
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json";
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistPath =
    "docs/render-graph/bootstrap-async-activation-transition-checklist.json";
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphPath =
    "docs/render-graph/bootstrap-async-activation-dependency-graph.json";
inline constexpr int kBootstrapQueueCount = 2;
inline constexpr int kBootstrapResourceCount = 4;
inline constexpr int kBootstrapPassCount = 4;
inline constexpr int kBootstrapFrameGraphMappingCount = 1;
inline constexpr int kBootstrapPipelineVariantCount = 2;
inline constexpr int kBootstrapScheduleEntryCount = 4;
inline constexpr int kBootstrapAsyncSchedulerDefaultEntryCount = 1;
inline constexpr int kBootstrapAsyncBackendAdapterCount = 3;
inline constexpr int kBootstrapAsyncBackendAdapterPlanEntryCount = 3;
inline constexpr int kBootstrapAsyncDeviceTruthTableRequiredEvidenceCount = 6;
inline constexpr int kBootstrapAsyncDeviceTruthTableBackendRowCount = 3;
inline constexpr int kBootstrapAsyncDeviceTruthTableMeasuredDeviceCount = 0;
inline constexpr int kBootstrapAsyncDeviceIdentityCaptureRequiredEvidenceCount = 6;
inline constexpr int kBootstrapAsyncDeviceIdentityCaptureCapturedEvidenceCount = 3;
inline constexpr int kBootstrapAsyncDeviceIdentityCaptureDeferredEvidenceCount = 3;
inline constexpr int kBootstrapAsyncDeviceIdentityCaptureBackendRowCount = 3;
inline constexpr int kBootstrapAsyncDeviceIdentityCaptureOutputRowReadyCount = 0;
inline constexpr int kBootstrapAsyncTimingEvidenceCaptureRequiredEvidenceCount = 6;
inline constexpr int kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidenceCount = 3;
inline constexpr int kBootstrapAsyncTimingEvidenceCaptureCapturedEvidenceCount = 3;
inline constexpr int kBootstrapAsyncTimingEvidenceCaptureBackendRowCount = 3;
inline constexpr int kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReadyCount = 0;
inline constexpr int kBootstrapAsyncTimingEvidenceCaptureOutputRowReadyCount = 0;
inline constexpr int kBootstrapAsyncTimingSampleExportBackendRowCount = 3;
inline constexpr int kBootstrapAsyncTimingSampleExportManifestRequiredFieldCount = 6;
inline constexpr int kBootstrapAsyncMeasurementIngestionValidationGateCount = 11;
inline constexpr int kBootstrapAsyncMeasurementIngestionBackendRowCount = 3;
inline constexpr int kBootstrapAsyncMeasurementIngestionReadyCount = 0;
inline constexpr int kBootstrapAsyncMeasurementIngestionRowsAcceptedCount = 0;
inline constexpr int kBootstrapAsyncMeasurementIngestionTruthTablePatchReadyCount = 0;
inline constexpr int kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount = 2;
inline constexpr int kBootstrapAsyncReadinessSummaryBackendRowCount = 3;
inline constexpr int kBootstrapAsyncSchedulerActivationPreflightBackendRowCount = 3;
inline constexpr int kBootstrapAsyncSchedulerCoreStageCount = 5;
inline constexpr int kBootstrapAsyncSchedulerCoreBackendRowCount = 3;
inline constexpr int kBootstrapAsyncSchedulerCoreCandidateCount = 1;
inline constexpr int kBootstrapAsyncBackendActivationMatrixRowCount = 3;
inline constexpr int kBootstrapAsyncActivationTransitionChecklistSectionCount = 6;
inline constexpr int kBootstrapAsyncActivationTransitionChecklistItemCount = 18;
inline constexpr int kBootstrapAsyncActivationDependencyGraphNodeCount = 31;
inline constexpr int kBootstrapAsyncActivationDependencyGraphEdgeCount = 48;
inline constexpr bool kBootstrapAsyncSchedulerEnabledByDefault = false;
inline constexpr const char* kBootstrapAsyncSchedulerDefaultMode = "fallback";
inline constexpr const char* kBootstrapAsyncSchedulerDefaultReason = "No device truth-table and timing evidence has been collected yet.";
inline constexpr bool kBootstrapAsyncSchedulerRequiresDeviceTruthTable = true;
inline constexpr bool kBootstrapAsyncSchedulerRequiresGpuTiming = true;
inline constexpr bool kBootstrapAsyncSchedulerRequiresCpuTiming = true;
inline constexpr const char* kBootstrapAsyncSchedulerRegressionWindow = "future-ci-matrix";
inline constexpr bool kBootstrapAsyncBackendAdapterSharedPlanRequired = true;
inline constexpr bool kBootstrapAsyncBackendAdapterFallbackExecutionRequired = true;
inline constexpr bool kBootstrapAsyncBackendAdapterAsyncExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault = true;
inline constexpr bool kBootstrapAsyncDeviceTruthTableAllowUnknownDevices = true;
inline constexpr const char* kBootstrapAsyncDeviceTruthTableUnknownDeviceMode = "fallback";
inline constexpr bool kBootstrapAsyncDeviceTruthTableBackendAsyncExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowed = false;
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureDryRunOnly = true;
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureAllowUnknownDevices = true;
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureUnknownDeviceMode = "fallback";
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureBackendAsyncExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureWritesTruthTableRows = false;
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowed = false;
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureDryRunOnly = true;
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureAllowUnknownDevices = true;
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureUnknownDeviceMode = "fallback";
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureBackendAsyncExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureMeasurementExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureWritesTruthTableRows = false;
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowed = false;
inline constexpr bool kBootstrapAsyncTimingSampleExportDryRunOnly = true;
inline constexpr bool kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled = false;
inline constexpr bool kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncTimingSampleExportWritesTruthTableRows = false;
inline constexpr bool kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed = false;
inline constexpr bool kBootstrapAsyncTimingSampleExportAllowUnknownDevices = true;
inline constexpr const char* kBootstrapAsyncTimingSampleExportUnknownDeviceMode = "fallback";
inline constexpr const char* kBootstrapAsyncTimingSampleExportRoot = "build/async-timing-samples";
inline constexpr const char* kBootstrapAsyncTimingSampleExportSampleFilePattern =
    "build/async-timing-samples/{backend}/{deviceHash}/timing-sample.json";
inline constexpr const char* kBootstrapAsyncTimingSampleExportManifestFile = "build/async-timing-samples/manifest.json";
inline constexpr const char* kBootstrapAsyncTimingSampleExportSchema = "schemas/render-graph/async-timing-samples.schema.json";
inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesRepoRelative = true;
inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesMatchPattern = true;
inline constexpr bool kBootstrapAsyncTimingSampleExportManifestFilesValidateAgainstSchema = true;
inline constexpr bool kBootstrapAsyncMeasurementIngestionDryRunOnly = true;
inline constexpr bool kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled = false;
inline constexpr bool kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled = false;
inline constexpr bool kBootstrapAsyncMeasurementIngestionWritesTruthTableRows = false;
inline constexpr bool kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed = false;
inline constexpr bool kBootstrapAsyncMeasurementIngestionAllowUnknownDevices = true;
inline constexpr const char* kBootstrapAsyncMeasurementIngestionUnknownDeviceMode = "fallback";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionTimingSampleManifest = "build/async-timing-samples/manifest.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionTimingSampleSchema =
    "schemas/render-graph/async-timing-samples.schema.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionSourceTruthTable = "data/render-graph/async-device-truth-table.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionTruthTableSchema =
    "schemas/render-graph/async-device-truth-table-source.schema.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionStagedMeasurementRoot = "build/async-measurement-ingestion";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionCandidateTruthTablePatch =
    "build/async-measurement-ingestion/truth-table-patch.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionReport = "build/async-measurement-ingestion/ingestion-report.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestMode = "dry-run";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestAuthority = "non-authoritative-manifest";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestKind = "async-measurement-ingestion-artifact-manifest";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTable =
    "data/render-graph/async-device-truth-table.json";
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTableSha256 =
    "51afbd5785af506e0b97876218320dbda136e6095dcb7988f7589f2334ab2378";
inline constexpr bool kBootstrapAsyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable = true;
inline constexpr bool kBootstrapAsyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed = false;
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision = "denied";
inline constexpr const char* kBootstrapAsyncReadinessSummaryStatus = "blocked_for_async_enablement";
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightStatus = "blocked_for_async_activation";
inline constexpr bool kBootstrapAsyncSchedulerActivationAllowed = false;
inline constexpr const char* kBootstrapAsyncSchedulerActivationDecision = "denied";
inline constexpr const char* kBootstrapAsyncSchedulerActivationReason =
    "Async scheduler activation requires unblocked readiness, measured backend evidence, compute execution, write approval, and async "
    "defaults.";
inline constexpr const char* kBootstrapAsyncSchedulerCoreStatus = "blocked_for_async_activation";
inline constexpr const char* kBootstrapAsyncSchedulerCoreSourceContract = "data/render-graph/async-scheduler-core-contract.json";
inline constexpr bool kBootstrapAsyncSchedulerCoreSharedDefinitionRequired = true;
inline constexpr const char* kBootstrapAsyncSchedulerCoreRuntimeActivationDefault = "denied";
inline constexpr bool kBootstrapAsyncSchedulerCoreFallbackExecutionRequired = true;
inline constexpr bool kBootstrapAsyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync = true;
inline constexpr const char* kBootstrapAsyncSchedulerCoreUnknownDeviceMode = "fallback";
inline constexpr bool kBootstrapAsyncSchedulerCoreTruthTableRequired = true;
inline constexpr bool kBootstrapAsyncSchedulerCoreBackendAsyncExecutionEnabled = false;
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixStatus = "blocked_for_backend_activation";
inline constexpr bool kBootstrapAsyncBackendActivationMatrixGlobalActivationAllowed = false;
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistStatus = "blocked_until_measured_opt_in";
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistTransition = "denied-fallback-to-measured-opt-in";
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSourceActivationPreflight =
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json";
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSourceBackendActivationMatrix =
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json";
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphStatus = "blocked_until_measured_opt_in";
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphTransition = "denied-fallback-to-measured-opt-in";
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphSourceChecklist =
    "docs/render-graph/bootstrap-async-activation-transition-checklist.json";
inline constexpr int kSceneShaderInterfaceVersion = 2;
inline constexpr int kSceneShaderDescriptorSet = 0;
inline constexpr int kSceneShaderDescriptorBindingCount = 4;
inline constexpr int kSceneShaderVertexBindingCount = 2;
inline constexpr int kSceneShaderVertexAttributeCount = 9;
inline constexpr int kSceneShaderVertexPositionLocation = 0;
inline constexpr int kSceneShaderVertexNormalLocation = 1;
inline constexpr int kSceneShaderVertexColorLocation = 2;
inline constexpr int kSceneShaderVertexUvLocation = 3;
inline constexpr int kSceneShaderInstanceTransformLocation = 4;
inline constexpr int kSceneShaderInstanceMaterialLocation = 8;
inline constexpr int kTextureDescriptorSetIndex = 0;
inline constexpr int kTextureDescriptorBindingCount = 4;
inline constexpr int kTextureDescriptorSceneTextureBinding = 0;
inline constexpr int kTextureDescriptorSceneSamplerBinding = 1;
inline constexpr int kTextureDescriptorCameraUniformBinding = 2;
inline constexpr int kTextureDescriptorLightingUniformBinding = 3;
inline constexpr bool kScenePipelineDepthTestEnabled = true;
inline constexpr bool kScenePipelineDepthWriteEnabled = true;
inline constexpr const char* kBootstrapQueueIds[] = {"graphics", "compute"};
inline constexpr const char* kBootstrapResourceIds[] = {"swapchain-color", "scene-color", "depth", "stats-buffer"};
inline constexpr const char* kBootstrapPassIds[] = {"scene-depth-prepass", "scene-color-pass", "stats-prepare", "present-composite"};
inline constexpr const char* kBootstrapFrameGraphPassIds[] = {"scene-color-depth"};
inline constexpr const char* kBootstrapFrameGraphRenderGraphPassIds[] = {"scene-color-pass"};
inline constexpr const char* kBootstrapPipelineVariantIds[] = {"scene-color-depth", "scene-inspection-color-depth"};
inline constexpr const char* kBootstrapSchedulePassIds[] = {"scene-depth-prepass", "scene-color-pass", "stats-prepare",
                                                            "present-composite"};
inline constexpr const char* kBootstrapScheduleQueueIds[] = {"graphics", "graphics", "compute", "graphics"};
inline constexpr const char* kBootstrapScheduleFallbackQueueIds[] = {"", "", "graphics", ""};
inline constexpr const char* kBootstrapScheduleAsyncCandidatePassIds[] = {"stats-prepare"};
inline constexpr const char* kBootstrapAsyncSchedulerDefaultPassIds[] = {"stats-prepare"};
inline constexpr const char* kBootstrapAsyncSchedulerDefaultQueueIds[] = {"compute"};
inline constexpr const char* kBootstrapAsyncSchedulerDefaultFallbackQueueIds[] = {"graphics"};
inline constexpr const char* kBootstrapAsyncSchedulerDefaultModes[] = {"fallback"};
inline constexpr const char* kBootstrapAsyncSchedulerDefaultReasons[] = {
    "Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists."};
inline constexpr const char* kBootstrapAsyncBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncBackendAdapterIds[] = {"vulkan-single-queue-fallback", "dx12-direct-queue-fallback",
                                                                   "webgpu-single-queue-fallback"};
inline constexpr const char* kBootstrapAsyncBackendAdapterCapabilities[] = {"device-dependent", "device-dependent", "fallback-only"};
inline constexpr const char* kBootstrapAsyncBackendAdapterRequestedQueueIds[] = {"compute", "compute", "compute"};
inline constexpr const char* kBootstrapAsyncBackendAdapterExecutionQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncBackendAdapterFallbackQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncBackendAdapterModes[] = {"fallback", "fallback", "fallback"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixAdapterIds[] = {
    "vulkan-single-queue-fallback", "dx12-direct-queue-fallback", "webgpu-single-queue-fallback"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixPassIds[] = {"stats-prepare", "stats-prepare", "stats-prepare"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixRequestedQueueIds[] = {"compute", "compute", "compute"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixExecutionQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixFallbackQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixAdapterModes[] = {"fallback", "fallback", "fallback"};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixDecisions[] = {"denied", "denied", "denied"};
inline constexpr bool kBootstrapAsyncBackendActivationMatrixAllowed[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncBackendActivationMatrixEffectiveModes[] = {"fallback", "fallback", "fallback"};
inline constexpr bool kBootstrapAsyncBackendActivationMatrixEffectiveAsyncEnabled[] = {false, false, false};
inline constexpr bool kBootstrapAsyncBackendActivationMatrixFallbackCompatible[] = {true, true, true};
inline constexpr int kBootstrapAsyncBackendActivationMatrixDenialReasonCounts[] = {6, 6, 6};
inline constexpr const char* kBootstrapAsyncDeviceTruthTableRequiredEvidence[] = {
    "device-identity", "driver-version", "queue-family-topology", "gpu-timing", "cpu-timing", "regression-window"};
inline constexpr const char* kBootstrapAsyncDeviceTruthTableBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncDeviceTruthTableAsyncCapabilities[] = {"device-dependent", "device-dependent", "fallback-only"};
inline constexpr const char* kBootstrapAsyncDeviceTruthTableAdapterIds[] = {"vulkan-single-queue-fallback", "dx12-direct-queue-fallback",
                                                                            "webgpu-single-queue-fallback"};
inline constexpr bool kBootstrapAsyncDeviceTruthTableRequired[] = {true, true, true};
inline constexpr int kBootstrapAsyncDeviceTruthTableMeasuredDeviceCounts[] = {0, 0, 0};
inline constexpr const char* kBootstrapAsyncDeviceTruthTableUnknownDeviceModes[] = {"fallback", "fallback", "fallback"};
inline constexpr bool kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowedByBackend[] = {false, false, false};
inline constexpr bool kBootstrapAsyncDeviceTruthTableFallbackCompatible[] = {true, true, true};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureRequiredEvidence[] = {
    "device-identity", "driver-version", "queue-family-topology", "gpu-timing", "cpu-timing", "regression-window"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureCapturedEvidence[] = {"device-identity", "driver-version",
                                                                                       "queue-family-topology"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureDeferredEvidence[] = {"gpu-timing", "cpu-timing", "regression-window"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureModes[] = {"dry-run", "dry-run", "dry-run"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureDeviceIdentitySources[] = {"VkPhysicalDeviceProperties",
                                                                                            "DXGI_ADAPTER_DESC", "GPUAdapterInfo"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureDriverVersionSources[] = {
    "VkPhysicalDeviceProperties.driverVersion", "DXGI adapter driver version query", "browser adapter info when available"};
inline constexpr const char* kBootstrapAsyncDeviceIdentityCaptureQueueTopologySources[] = {
    "vkGetPhysicalDeviceQueueFamilyProperties", "D3D12 command queue capability probe", "WebGPU queue model"};
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureOutputRowReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureRequiredEvidence[] = {
    "device-identity", "driver-version", "queue-family-topology", "gpu-timing", "cpu-timing", "regression-window"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidence[] = {"device-identity", "driver-version",
                                                                                           "queue-family-topology"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureCapturedEvidence[] = {"gpu-timing", "cpu-timing", "regression-window"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureModes[] = {"dry-run", "dry-run", "dry-run"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureGpuTimingSources[] = {
    "VkQueryPool timestamp queries", "D3D12 timestamp query heap", "WebGPU timestamp query when available"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureCpuTimingSources[] = {
    "host monotonic frame phase timer", "host monotonic frame phase timer", "browser performance timeline"};
inline constexpr const char* kBootstrapAsyncTimingEvidenceCaptureRegressionWindowSources[] = {
    "quality gate scenario timing history", "quality gate scenario timing history", "browser scenario timing history"};
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureOutputRowReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncTimingSampleExportBackendIds[] = {"vulkan", "dx12", "webgpu"};
inline constexpr const char* kBootstrapAsyncTimingSampleExportManifestRequiredFields[] = {
    "schema", "graph", "capturePlan", "generatedUtc", "runtimeWritesEnabled", "sampleFiles"};
inline constexpr bool kBootstrapAsyncTimingSampleExportRuntimeReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncTimingSampleExportSampleOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncTimingSampleExportManifestOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncTimingSampleExportAsyncDefaultAllowedByBackend[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionRequiredValidationGates[] = {
    "manifest-schema-valid",   "sample-schema-valid",         "backend-coverage-valid",  "device-identity-valid",
    "driver-version-valid",    "queue-family-topology-valid", "gpu-timing-valid",        "cpu-timing-valid",
    "regression-window-valid", "async-default-denied",        "truth-table-write-denied"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionBackendIds[] = {"dx12", "vulkan", "webgpu"};
inline constexpr bool kBootstrapAsyncMeasurementIngestionManifestSampleFilePresent[] = {true, true, true};
inline constexpr bool kBootstrapAsyncMeasurementIngestionTimingSamplePresent[] = {true, true, true};
inline constexpr bool kBootstrapAsyncMeasurementIngestionTruthTableRequired[] = {true, true, true};
inline constexpr bool kBootstrapAsyncMeasurementIngestionReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncMeasurementIngestionRowsAccepted[] = {false, false, false};
inline constexpr bool kBootstrapAsyncMeasurementIngestionTruthTablePatchReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowedByBackend[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestKinds[] = {"ingestion-report", "truth-table-patch-preview"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestPaths[] = {
    "build/async-measurement-ingestion/ingestion-report.json", "build/async-measurement-ingestion/truth-table-patch.json"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSha256s[] = {
    "2b189ed49a0b61949c33df4fa4f64ab1c19e1b86e6467c8ee425884837c045cf", "955cea1c2bb0bbbbf4820eea15c3ffbf208fba34ac83d8fc3bc227a7dac9855a"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSchemas[] = {
    "schemas/render-graph/async-measurement-ingestion-report.schema.json",
    "schemas/render-graph/async-measurement-truth-table-patch.schema.json"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTables[] = {
    "data/render-graph/async-device-truth-table.json", "data/render-graph/async-device-truth-table.json"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s[] = {
    "51afbd5785af506e0b97876218320dbda136e6095dcb7988f7589f2334ab2378", "51afbd5785af506e0b97876218320dbda136e6095dcb7988f7589f2334ab2378"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestAuthorities[] = {"non-authoritative-report",
                                                                                                 "non-authoritative-preview"};
inline constexpr const char* kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecisions[] = {"denied", "denied"};
inline constexpr const char* kBootstrapAsyncReadinessSummaryBackendIds[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncReadinessSummarySchedulerModes[] = {"fallback", "fallback", "fallback"};
inline constexpr const char* kBootstrapAsyncReadinessSummaryExecutionQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr int kBootstrapAsyncReadinessSummaryTruthTableMeasuredDeviceCounts[] = {0, 0, 0};
inline constexpr bool kBootstrapAsyncReadinessSummaryIdentityOutputRowReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummaryTimingMeasurementOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummaryTimingOutputRowReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummarySampleOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummaryManifestOutputReady[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummaryIngestionArtifactManifestPresent[] = {true, true, true};
inline constexpr int kBootstrapAsyncReadinessSummaryIngestionArtifactManifestArtifactCounts[] = {2, 2, 2};
inline constexpr bool kBootstrapAsyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable[] = {true, true, true};
inline constexpr bool kBootstrapAsyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncReadinessSummaryIngestionArtifactManifestWriteDecisions[] = {"denied", "denied", "denied"};
inline constexpr bool kBootstrapAsyncReadinessSummaryWriteGuardAllowed[] = {false, false, false};
inline constexpr bool kBootstrapAsyncReadinessSummaryAsyncDefaultAllowed[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightBackendIds[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightReadinessStatuses[] = {
    "blocked_for_async_enablement", "blocked_for_async_enablement", "blocked_for_async_enablement"};
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightSchedulerModes[] = {"fallback", "fallback", "fallback"};
inline constexpr const char* kBootstrapAsyncSchedulerActivationPreflightExecutionQueueIds[] = {"graphics", "graphics", "graphics"};
inline constexpr bool kBootstrapAsyncSchedulerActivationPreflightReadinessBlocked[] = {true, true, true};
inline constexpr bool kBootstrapAsyncSchedulerActivationPreflightManifestProvenanceReady[] = {true, true, true};
inline constexpr bool kBootstrapAsyncSchedulerActivationPreflightWriteGuardAllowed[] = {false, false, false};
inline constexpr bool kBootstrapAsyncSchedulerActivationPreflightAsyncDefaultAllowed[] = {false, false, false};
inline constexpr bool kBootstrapAsyncSchedulerActivationAllowedByBackend[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncSchedulerActivationDecisions[] = {"denied", "denied", "denied"};
inline constexpr int kBootstrapAsyncSchedulerActivationDenialReasonCounts[] = {6, 6, 6};
inline constexpr const char* kBootstrapAsyncSchedulerCoreRequiredBackends[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreStageIds[] = {
    "declare-candidates", "resolve-backend-adapter", "apply-measured-defaults", "verify-device-truth-table", "run-activation-preflight"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreStageOwners[] = {"frame-graph", "backend-adapter", "scheduler", "qa", "qa"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreStageRequiredArtifacts[] = {
    "docs/render-graph/bootstrap-async-capability-policy.json", "docs/render-graph/bootstrap-async-backend-plan-adapters.json",
    "docs/render-graph/bootstrap-async-measured-defaults.json", "docs/render-graph/bootstrap-async-device-truth-table.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreStageActivationBlockers[] = {
    "candidate-policy-required", "backend-adapter-required", "measured-defaults-required", "truth-table-required",
    "activation-preflight-required"};
inline constexpr bool kBootstrapAsyncSchedulerCoreStageArtifactPresent[] = {true, true, true, true, true};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendIds[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendQueueModels[] = {"direct-queue-submit-with-compute-candidate-fallback",
                                                                                 "graphics-submit-with-compute-candidate-fallback",
                                                                                 "single-queue-ordered-fallback"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendRequiredFallbackQueues[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendAdapterExecutionQueues[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendPreflightExecutionQueues[] = {"graphics", "graphics", "graphics"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendAsyncExecutionQueues[] = {"compute", "compute", "compute"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendReadinessStatuses[] = {
    "blocked_for_async_enablement", "blocked_for_async_enablement", "blocked_for_async_enablement"};
inline constexpr bool kBootstrapAsyncSchedulerCoreBackendRuntimeActivationAllowed[] = {false, false, false};
inline constexpr bool kBootstrapAsyncSchedulerCoreBackendAsyncDefaultAllowed[] = {false, false, false};
inline constexpr const char* kBootstrapAsyncSchedulerCoreBackendDecisions[] = {"denied", "denied", "denied"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreCandidatePassIds[] = {"stats-prepare"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreCandidateRequestedQueueIds[] = {"compute"};
inline constexpr const char* kBootstrapAsyncSchedulerCoreCandidateFallbackQueueIds[] = {"graphics"};
inline constexpr int kBootstrapAsyncSchedulerCoreCandidateAcceptanceGateCounts[] = {2};
inline constexpr bool kBootstrapAsyncSchedulerCoreCandidateRequiredGatesCovered[] = {true};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistRequiredBackends[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSectionIds[] = {
    "activation-preflight", "backend-activation-matrix", "measurement-data", "runtime-surface", "scenario-evidence", "qa-report"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistItemIds[] = {"activation-preflight-global-allowed",
                                                                                      "activation-preflight-global-decision",
                                                                                      "activation-preflight-backend-allowed",
                                                                                      "activation-preflight-denial-reasons",
                                                                                      "backend-matrix-global-allowed",
                                                                                      "backend-matrix-effective-mode",
                                                                                      "backend-matrix-effective-async",
                                                                                      "truth-table-measured-devices",
                                                                                      "timing-sample-fixture",
                                                                                      "ingestion-write-guard",
                                                                                      "runtime-header-preflight",
                                                                                      "runtime-header-effective-async",
                                                                                      "runtime-scheduler-entry",
                                                                                      "scenario-plan-activation",
                                                                                      "scenario-backend-effective-async",
                                                                                      "scenario-validators",
                                                                                      "activation-invariant",
                                                                                      "transition-checklist-quality-gate"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistItemSectionIds[] = {"activation-preflight",
                                                                                             "activation-preflight",
                                                                                             "activation-preflight",
                                                                                             "activation-preflight",
                                                                                             "backend-activation-matrix",
                                                                                             "backend-activation-matrix",
                                                                                             "backend-activation-matrix",
                                                                                             "measurement-data",
                                                                                             "measurement-data",
                                                                                             "measurement-data",
                                                                                             "runtime-surface",
                                                                                             "runtime-surface",
                                                                                             "runtime-surface",
                                                                                             "scenario-evidence",
                                                                                             "scenario-evidence",
                                                                                             "scenario-evidence",
                                                                                             "qa-report",
                                                                                             "qa-report"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistSurfaces[] = {
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "data/render-graph/async-device-truth-table.json",
    "tests/fixtures/render-graph/async-timing-samples.json",
    "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
    "include/vksample/generated/RenderGraphContract.hpp",
    "include/vksample/generated/RenderGraphContract.hpp",
    "include/vksample/VulkanRendererUtils.hpp",
    "tests/scenarios/headless_textured_cubes.json",
    "tests/scenarios/headless_textured_cubes.json",
    "tools/run_scenario.py",
    "build/qa/async-activation-invariant-report.json",
    "docs/render-graph/bootstrap-async-activation-transition-checklist.json"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistFields[] = {
    "globalDecision.asyncSchedulerActivationAllowed",
    "globalDecision.decision",
    "backendRows[].asyncSchedulerActivationAllowed",
    "backendRows[].denialReasons",
    "globalActivationAllowed",
    "backendRows[].effectiveSchedulerMode",
    "backendRows[].effectiveAsyncEnabled",
    "measuredDevices",
    "samples[]",
    "writeDecision",
    "kBootstrapAsyncSchedulerActivationAllowed",
    "kBootstrapAsyncBackendActivationMatrixEffectiveAsyncEnabled",
    "AsyncSchedulerPlanEntry.asyncEnabled",
    "asyncSchedulerPlanActivationAllowed",
    "asyncBackendActivationMatrixEffectiveAsyncEnabled",
    "validate_async_scheduler_activation_preflight_log_evidence and validate_async_backend_activation_matrix_log_evidence",
    "invariant",
    "sections[].items[]"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistOwnerSurfaces[] = {
    "generated-doc", "generated-doc", "generated-doc", "generated-doc", "generated-doc", "generated-doc",
    "generated-doc", "data",          "data",          "generated-doc", "runtime",       "runtime",
    "runtime",       "scenario",      "scenario",      "scenario",      "qa-report",     "qa-report"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistCurrentStates[] = {
    "denied",  "denied", "denied", "blocked",       "denied",        "fallback-only", "denied",        "missing-measurement",
    "blocked", "denied", "denied", "fallback-only", "fallback-only", "denied",        "fallback-only", "blocked",
    "denied",  "blocked"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistCurrentValues[] = {
    "false",
    "denied",
    "false for dx12, vulkan, webgpu",
    "non-empty denial reasons for every backend",
    "false",
    "fallback for every backend row",
    "false for every backend row",
    "zero canonical measured device rows",
    "dry-run samples only; no measurement output ready",
    "denied",
    "false",
    "false for every backend row",
    "computed false because activation preflight is denied",
    "false",
    "false for every backend row",
    "validators reject activation-allowed and effective-async claims",
    "activationAllowed=false, activationDecision=denied, effectiveSchedulerMode=fallback",
    "all transition items are blocked, denied, missing-measurement, or fallback-only"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistTargetValues[] = {
    "true after measured readiness, write approval, and async defaults are proven",
    "allowed only after all backend activation rows opt in from measured evidence",
    "true only for measured backend rows that satisfy every denial reason",
    "empty only when every readiness blocker is removed by measured data",
    "true only after activation preflight allows all opted-in backend rows",
    "async only for measured opt-in backend rows",
    "true only for measured opt-in backend rows",
    "backend-specific rows with identity, driver, topology, GPU timing, CPU timing, and regression window evidence",
    "authoritative measured sample rows approved for truth-table ingestion",
    "accepted only with reviewed measured evidence and explicit truth-table mutation approval",
    "true only after regenerated activation preflight allows measured opt-in",
    "true only for backend rows with measured opt-in",
    "computed true only when generated default and activation preflight both allow it",
    "true only in measured opt-in scenario expectations",
    "true only for backend rows whose runtime logs prove measured opt-in",
    "validators accept opt-in only after generated contract fields change coherently",
    "measured opt-in invariant with matching scenario/doc/runtime evidence",
    "only checklist items backed by regenerated contracts may move toward measured opt-in"};
inline constexpr const char* kBootstrapAsyncActivationTransitionChecklistVerifications[] = {
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_device_truth_table.py --check",
    "python tools/render_graph/validate_async_timing_samples.py",
    "python tools/render_graph/generate_async_measurement_ingestion_contract.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python -m unittest tools.tests.test_render_graph_contract",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python -m unittest tools.tests.test_run_scenario",
    "python tools/render_graph/check_async_activation_invariants.py",
    "python tools/render_graph/generate_async_activation_transition_checklist.py --check"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphRequiredBackends[] = {"dx12", "vulkan", "webgpu"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeIds[] = {"readiness-summary",
                                                                                  "activation-preflight",
                                                                                  "backend-plan-adapters",
                                                                                  "backend-activation-matrix",
                                                                                  "truth-table",
                                                                                  "timing-samples",
                                                                                  "ingestion-contract",
                                                                                  "runtime-header",
                                                                                  "runtime-scheduler",
                                                                                  "scenario-expectations",
                                                                                  "scenario-validator",
                                                                                  "activation-invariant-report",
                                                                                  "transition-checklist",
                                                                                  "checklist:activation-preflight-global-allowed",
                                                                                  "checklist:activation-preflight-global-decision",
                                                                                  "checklist:activation-preflight-backend-allowed",
                                                                                  "checklist:activation-preflight-denial-reasons",
                                                                                  "checklist:backend-matrix-global-allowed",
                                                                                  "checklist:backend-matrix-effective-mode",
                                                                                  "checklist:backend-matrix-effective-async",
                                                                                  "checklist:truth-table-measured-devices",
                                                                                  "checklist:timing-sample-fixture",
                                                                                  "checklist:ingestion-write-guard",
                                                                                  "checklist:runtime-header-preflight",
                                                                                  "checklist:runtime-header-effective-async",
                                                                                  "checklist:runtime-scheduler-entry",
                                                                                  "checklist:scenario-plan-activation",
                                                                                  "checklist:scenario-backend-effective-async",
                                                                                  "checklist:scenario-validators",
                                                                                  "checklist:activation-invariant",
                                                                                  "checklist:transition-checklist-quality-gate"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeKinds[] = {
    "artifact",       "artifact",       "artifact",       "artifact",       "artifact",       "artifact",       "artifact",
    "artifact",       "artifact",       "artifact",       "gate",           "artifact",       "artifact",       "checklist-item",
    "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item",
    "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item", "checklist-item",
    "checklist-item", "checklist-item", "checklist-item"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeSurfaces[] = {
    "docs/render-graph/bootstrap-async-readiness-summary.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-backend-plan-adapters.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "data/render-graph/async-device-truth-table.json",
    "tests/fixtures/render-graph/async-timing-samples.json",
    "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
    "include/vksample/generated/RenderGraphContract.hpp",
    "include/vksample/VulkanRendererUtils.hpp",
    "tests/scenarios/headless_textured_cubes.json",
    "tools/run_scenario.py",
    "build/qa/async-activation-invariant-report.json",
    "docs/render-graph/bootstrap-async-activation-transition-checklist.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-scheduler-activation-preflight.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "docs/render-graph/bootstrap-async-backend-activation-matrix.json",
    "data/render-graph/async-device-truth-table.json",
    "tests/fixtures/render-graph/async-timing-samples.json",
    "docs/render-graph/bootstrap-async-measurement-ingestion-contract.json",
    "include/vksample/generated/RenderGraphContract.hpp",
    "include/vksample/generated/RenderGraphContract.hpp",
    "include/vksample/VulkanRendererUtils.hpp",
    "tests/scenarios/headless_textured_cubes.json",
    "tests/scenarios/headless_textured_cubes.json",
    "tools/run_scenario.py",
    "build/qa/async-activation-invariant-report.json",
    "docs/render-graph/bootstrap-async-activation-transition-checklist.json"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeOwnerSurfaces[] = {
    "generated-doc", "generated-doc", "generated-doc", "generated-doc", "data",      "data",          "generated-doc", "runtime",
    "runtime",       "scenario",      "scenario",      "qa-report",     "qa-report", "generated-doc", "generated-doc", "generated-doc",
    "generated-doc", "generated-doc", "generated-doc", "generated-doc", "data",      "data",          "generated-doc", "runtime",
    "runtime",       "runtime",       "scenario",      "scenario",      "scenario",  "qa-report",     "qa-report"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeCurrentStates[] = {"blocked",
                                                                                            "denied",
                                                                                            "fallback-only",
                                                                                            "fallback-only",
                                                                                            "missing-measurement",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "fallback-only",
                                                                                            "fallback-only",
                                                                                            "fallback-only",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "denied",
                                                                                            "denied",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "fallback-only",
                                                                                            "denied",
                                                                                            "missing-measurement",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "denied",
                                                                                            "fallback-only",
                                                                                            "fallback-only",
                                                                                            "denied",
                                                                                            "fallback-only",
                                                                                            "blocked",
                                                                                            "denied",
                                                                                            "blocked"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphNodeTargetStates[] = {
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "measured opt-in predecessor satisfied",
    "true after measured readiness, write approval, and async defaults are proven",
    "allowed only after all backend activation rows opt in from measured evidence",
    "true only for measured backend rows that satisfy every denial reason",
    "empty only when every readiness blocker is removed by measured data",
    "true only after activation preflight allows all opted-in backend rows",
    "async only for measured opt-in backend rows",
    "true only for measured opt-in backend rows",
    "backend-specific rows with identity, driver, topology, GPU timing, CPU timing, and regression window evidence",
    "authoritative measured sample rows approved for truth-table ingestion",
    "accepted only with reviewed measured evidence and explicit truth-table mutation approval",
    "true only after regenerated activation preflight allows measured opt-in",
    "true only for backend rows with measured opt-in",
    "computed true only when generated default and activation preflight both allow it",
    "true only in measured opt-in scenario expectations",
    "true only for backend rows whose runtime logs prove measured opt-in",
    "validators accept opt-in only after generated contract fields change coherently",
    "measured opt-in invariant with matching scenario/doc/runtime evidence",
    "only checklist items backed by regenerated contracts may move toward measured opt-in"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphEdgeFromIds[] = {"readiness-summary",
                                                                                      "activation-preflight",
                                                                                      "readiness-summary",
                                                                                      "activation-preflight",
                                                                                      "readiness-summary",
                                                                                      "activation-preflight",
                                                                                      "readiness-summary",
                                                                                      "activation-preflight",
                                                                                      "activation-preflight",
                                                                                      "backend-plan-adapters",
                                                                                      "backend-activation-matrix",
                                                                                      "activation-preflight",
                                                                                      "backend-plan-adapters",
                                                                                      "backend-activation-matrix",
                                                                                      "activation-preflight",
                                                                                      "backend-plan-adapters",
                                                                                      "backend-activation-matrix",
                                                                                      "truth-table",
                                                                                      "timing-samples",
                                                                                      "ingestion-contract",
                                                                                      "timing-samples",
                                                                                      "ingestion-contract",
                                                                                      "truth-table",
                                                                                      "timing-samples",
                                                                                      "ingestion-contract",
                                                                                      "activation-preflight",
                                                                                      "runtime-header",
                                                                                      "backend-activation-matrix",
                                                                                      "runtime-header",
                                                                                      "activation-preflight",
                                                                                      "runtime-header",
                                                                                      "runtime-scheduler",
                                                                                      "runtime-header",
                                                                                      "runtime-scheduler",
                                                                                      "scenario-expectations",
                                                                                      "scenario-validator",
                                                                                      "backend-activation-matrix",
                                                                                      "runtime-header",
                                                                                      "scenario-expectations",
                                                                                      "scenario-validator",
                                                                                      "transition-checklist",
                                                                                      "scenario-validator",
                                                                                      "activation-preflight",
                                                                                      "backend-activation-matrix",
                                                                                      "scenario-expectations",
                                                                                      "activation-invariant-report",
                                                                                      "transition-checklist",
                                                                                      "activation-invariant-report"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphEdgeToIds[] = {"checklist:activation-preflight-global-allowed",
                                                                                    "checklist:activation-preflight-global-allowed",
                                                                                    "checklist:activation-preflight-global-decision",
                                                                                    "checklist:activation-preflight-global-decision",
                                                                                    "checklist:activation-preflight-backend-allowed",
                                                                                    "checklist:activation-preflight-backend-allowed",
                                                                                    "checklist:activation-preflight-denial-reasons",
                                                                                    "checklist:activation-preflight-denial-reasons",
                                                                                    "checklist:backend-matrix-global-allowed",
                                                                                    "checklist:backend-matrix-global-allowed",
                                                                                    "checklist:backend-matrix-global-allowed",
                                                                                    "checklist:backend-matrix-effective-mode",
                                                                                    "checklist:backend-matrix-effective-mode",
                                                                                    "checklist:backend-matrix-effective-mode",
                                                                                    "checklist:backend-matrix-effective-async",
                                                                                    "checklist:backend-matrix-effective-async",
                                                                                    "checklist:backend-matrix-effective-async",
                                                                                    "checklist:truth-table-measured-devices",
                                                                                    "checklist:truth-table-measured-devices",
                                                                                    "checklist:truth-table-measured-devices",
                                                                                    "checklist:timing-sample-fixture",
                                                                                    "checklist:timing-sample-fixture",
                                                                                    "checklist:ingestion-write-guard",
                                                                                    "checklist:ingestion-write-guard",
                                                                                    "checklist:ingestion-write-guard",
                                                                                    "checklist:runtime-header-preflight",
                                                                                    "checklist:runtime-header-preflight",
                                                                                    "checklist:runtime-header-effective-async",
                                                                                    "checklist:runtime-header-effective-async",
                                                                                    "checklist:runtime-scheduler-entry",
                                                                                    "checklist:runtime-scheduler-entry",
                                                                                    "checklist:runtime-scheduler-entry",
                                                                                    "checklist:scenario-plan-activation",
                                                                                    "checklist:scenario-plan-activation",
                                                                                    "checklist:scenario-plan-activation",
                                                                                    "checklist:scenario-plan-activation",
                                                                                    "checklist:scenario-backend-effective-async",
                                                                                    "checklist:scenario-backend-effective-async",
                                                                                    "checklist:scenario-backend-effective-async",
                                                                                    "checklist:scenario-backend-effective-async",
                                                                                    "checklist:scenario-validators",
                                                                                    "checklist:scenario-validators",
                                                                                    "checklist:activation-invariant",
                                                                                    "checklist:activation-invariant",
                                                                                    "checklist:activation-invariant",
                                                                                    "checklist:activation-invariant",
                                                                                    "checklist:transition-checklist-quality-gate",
                                                                                    "checklist:transition-checklist-quality-gate"};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphEdgeRelations[] = {
    "proves",      "guards",    "proves",      "guards",   "proves", "guards",    "proves",      "guards",      "guards",      "proves",
    "guards",      "guards",    "proves",      "guards",   "guards", "proves",    "guards",      "unblocks",    "unblocks",    "guards",
    "unblocks",    "guards",    "unblocks",    "unblocks", "guards", "guards",    "regenerates", "guards",      "regenerates", "guards",
    "regenerates", "guards",    "regenerates", "guards",   "proves", "validates", "guards",      "regenerates", "proves",      "validates",
    "guards",      "validates", "guards",      "guards",   "proves", "validates", "guards",      "validates"};
inline constexpr bool kBootstrapAsyncActivationDependencyGraphEdgeRequiredForOptIn[] = {
    true, true, true, true, true, true, true, true, true, true, true, true, true, true, true, true,
    true, true, true, true, true, true, true, true, true, true, true, true, true, true, true, true,
    true, true, true, true, true, true, true, true, true, true, true, true, true, true, true, true};
inline constexpr const char* kBootstrapAsyncActivationDependencyGraphEdgeVerifications[] = {
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_scheduler_activation_preflight.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_backend_activation_matrix.py --check",
    "python tools/render_graph/generate_async_device_truth_table.py --check",
    "python tools/render_graph/generate_async_device_truth_table.py --check",
    "python tools/render_graph/generate_async_device_truth_table.py --check",
    "python tools/render_graph/validate_async_timing_samples.py",
    "python tools/render_graph/validate_async_timing_samples.py",
    "python tools/render_graph/generate_async_measurement_ingestion_contract.py --check",
    "python tools/render_graph/generate_async_measurement_ingestion_contract.py --check",
    "python tools/render_graph/generate_async_measurement_ingestion_contract.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python tools/render_graph/generate_runtime_contract_header.py --check",
    "python -m unittest tools.tests.test_render_graph_contract",
    "python -m unittest tools.tests.test_render_graph_contract",
    "python -m unittest tools.tests.test_render_graph_contract",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python tools/run_scenarios.py --suite normal --validate-only",
    "python -m unittest tools.tests.test_run_scenario",
    "python -m unittest tools.tests.test_run_scenario",
    "python tools/render_graph/check_async_activation_invariants.py",
    "python tools/render_graph/check_async_activation_invariants.py",
    "python tools/render_graph/check_async_activation_invariants.py",
    "python tools/render_graph/check_async_activation_invariants.py",
    "python tools/render_graph/generate_async_activation_transition_checklist.py --check",
    "python tools/render_graph/generate_async_activation_transition_checklist.py --check"};

enum class BackendHandle {
    Vulkan = 0,
    Dx12 = 1,
    Webgpu = 2,
    Count = 3,
};
enum class QueueHandle {
    Graphics = 0,
    Compute = 1,
    Count = 2,
};
enum class ResourceHandle {
    SwapchainColor = 0,
    SceneColor = 1,
    Depth = 2,
    StatsBuffer = 3,
    Count = 4,
};
enum class PassHandle {
    SceneDepthPrepass = 0,
    SceneColorPass = 1,
    StatsPrepare = 2,
    PresentComposite = 3,
    Count = 4,
};
enum class FrameGraphPassHandle {
    SceneColorDepth = 0,
    Count = 1,
};
enum class PipelineVariantHandle {
    SceneColorDepth = 0,
    SceneInspectionColorDepth = 1,
    Count = 2,
};
enum class TextureDescriptorTypeHandle {
    SampledImage = 0,
    Sampler = 1,
    UniformBuffer = 2,
    Count = 3,
};

inline constexpr unsigned int kShaderStageVertexBit = 1u << 0u;
inline constexpr unsigned int kShaderStageFragmentBit = 1u << 1u;

inline constexpr TextureDescriptorTypeHandle kTextureDescriptorSceneTextureType = TextureDescriptorTypeHandle::SampledImage;
inline constexpr int kTextureDescriptorSceneTextureDescriptorCount = 1;
inline constexpr unsigned int kTextureDescriptorSceneTextureStages = kShaderStageFragmentBit;
inline constexpr TextureDescriptorTypeHandle kTextureDescriptorSceneSamplerType = TextureDescriptorTypeHandle::Sampler;
inline constexpr int kTextureDescriptorSceneSamplerDescriptorCount = 1;
inline constexpr unsigned int kTextureDescriptorSceneSamplerStages = kShaderStageFragmentBit;
inline constexpr TextureDescriptorTypeHandle kTextureDescriptorCameraUniformType = TextureDescriptorTypeHandle::UniformBuffer;
inline constexpr int kTextureDescriptorCameraUniformDescriptorCount = 1;
inline constexpr unsigned int kTextureDescriptorCameraUniformStages = kShaderStageVertexBit;
inline constexpr TextureDescriptorTypeHandle kTextureDescriptorLightingUniformType = TextureDescriptorTypeHandle::UniformBuffer;
inline constexpr int kTextureDescriptorLightingUniformDescriptorCount = 1;
inline constexpr unsigned int kTextureDescriptorLightingUniformStages = kShaderStageFragmentBit;

struct FrameGraphMapping {
    FrameGraphPassHandle frameGraphPass;
    PassHandle renderGraphPass;
};

struct ScheduleEntry {
    PassHandle pass;
    QueueHandle queue;
    QueueHandle fallbackQueue;
    bool hasFallbackQueue;
    bool asyncCandidate;
};

struct AsyncSchedulerDefaultEntry {
    PassHandle pass;
    QueueHandle queue;
    QueueHandle fallbackQueue;
    bool asyncEnabledByDefault;
};

struct AsyncBackendAdapterPlanEntry {
    BackendHandle backend;
    PassHandle pass;
    QueueHandle requestedQueue;
    QueueHandle executionQueue;
    QueueHandle fallbackQueue;
    bool asyncEnabled;
    bool sharedPlanCompatible;
    bool fallbackCompatible;
};

struct AsyncBackendActivationMatrixRow {
    BackendHandle backend;
    const char* adapter;
    PassHandle pass;
    QueueHandle requestedQueue;
    QueueHandle executionQueue;
    QueueHandle fallbackQueue;
    const char* adapterMode;
    const char* activationDecision;
    bool activationAllowed;
    const char* effectiveSchedulerMode;
    bool effectiveAsyncEnabled;
    bool fallbackCompatible;
    int denialReasonCount;
};

struct AsyncDeviceTruthTableBackendRow {
    BackendHandle backend;
    const char* asyncCapability;
    const char* adapter;
    bool truthTableRequired;
    int measuredDeviceCount;
    const char* unknownDeviceMode;
    bool asyncDefaultAllowed;
    bool fallbackCompatible;
};

struct AsyncDeviceIdentityCaptureBackendRow {
    BackendHandle backend;
    const char* captureMode;
    const char* deviceIdentitySource;
    const char* driverVersionSource;
    const char* queueFamilyTopologySource;
    bool outputRowReady;
    bool asyncDefaultAllowed;
};

struct AsyncTimingEvidenceCaptureBackendRow {
    BackendHandle backend;
    const char* captureMode;
    const char* gpuTimingSource;
    const char* cpuTimingSource;
    const char* regressionWindowSource;
    bool measurementOutputReady;
    bool outputRowReady;
    bool asyncDefaultAllowed;
};

struct AsyncTimingSampleExportBackendRow {
    BackendHandle backend;
    bool runtimeExportReady;
    bool sampleOutputReady;
    bool manifestOutputReady;
    bool asyncDefaultAllowed;
};

struct AsyncTimingSampleExportWriteRequest {
    BackendHandle backend;
    bool manifestValidated;
    bool samplePathMatchesManifest;
    bool samplePayloadValidated;
    bool explicitWriteApproval;
};

struct AsyncMeasurementIngestionBackendRow {
    BackendHandle backend;
    bool manifestSampleFilePresent;
    bool timingSamplePresent;
    bool truthTableRequired;
    bool ingestionReady;
    bool measurementRowsAccepted;
    bool truthTablePatchReady;
    bool asyncDefaultAllowed;
};

struct AsyncMeasurementIngestionWriteRequest {
    BackendHandle backend;
    bool manifestValidated;
    bool samplesValidated;
    bool truthTablePatchValidated;
    bool explicitWriteApproval;
};

struct AsyncMeasurementIngestionArtifactManifestRow {
    const char* kind;
    const char* path;
    const char* sha256;
    const char* schema;
    const char* sourceTruthTable;
    const char* sourceTruthTableSha256;
    const char* authority;
    const char* writeDecision;
};

struct AsyncReadinessSummaryBackendRow {
    BackendHandle backend;
    const char* schedulerMode;
    QueueHandle executionQueue;
    int truthTableMeasuredDeviceCount;
    bool identityOutputRowReady;
    bool timingMeasurementOutputReady;
    bool timingOutputRowReady;
    bool sampleOutputReady;
    bool manifestOutputReady;
    bool ingestionArtifactManifestPresent;
    int ingestionArtifactManifestArtifactCount;
    bool ingestionArtifactManifestSharesSourceTruthTable;
    bool ingestionArtifactManifestTruthTableMutationAllowed;
    const char* ingestionArtifactManifestWriteDecision;
    bool writeGuardAllowed;
    bool asyncDefaultAllowed;
};

struct AsyncSchedulerActivationPreflightBackendRow {
    BackendHandle backend;
    const char* readinessStatus;
    const char* schedulerMode;
    QueueHandle executionQueue;
    bool readinessBlocked;
    bool manifestProvenanceReady;
    bool writeGuardAllowed;
    bool asyncDefaultAllowed;
    bool asyncSchedulerActivationAllowed;
    const char* decision;
    int denialReasonCount;
};

struct AsyncSchedulerCoreBackendRow {
    BackendHandle backend;
    const char* queueModel;
    QueueHandle requiredFallbackQueue;
    QueueHandle adapterExecutionQueue;
    QueueHandle preflightExecutionQueue;
    QueueHandle asyncExecutionQueue;
    const char* readinessStatus;
    bool runtimeActivationAllowed;
    bool asyncDefaultAllowed;
    const char* decision;
};

inline constexpr FrameGraphMapping kBootstrapFrameGraphMappings[] = {
    {FrameGraphPassHandle::SceneColorDepth, PassHandle::SceneColorPass},
};

inline constexpr ScheduleEntry kBootstrapScheduleEntries[] = {
    {PassHandle::SceneDepthPrepass, QueueHandle::Graphics, QueueHandle::Count, false, false},
    {PassHandle::SceneColorPass, QueueHandle::Graphics, QueueHandle::Count, false, false},
    {PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics, true, true},
    {PassHandle::PresentComposite, QueueHandle::Graphics, QueueHandle::Count, false, false},
};

inline constexpr AsyncSchedulerDefaultEntry kBootstrapAsyncSchedulerDefaultEntries[] = {
    {PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics, false},
};

inline constexpr AsyncBackendAdapterPlanEntry kBootstrapAsyncBackendAdapterPlanEntries[] = {
    {BackendHandle::Vulkan, PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics, QueueHandle::Graphics, false, true,
     true},
    {BackendHandle::Dx12, PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics, QueueHandle::Graphics, false, true, true},
    {BackendHandle::Webgpu, PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics, QueueHandle::Graphics, false, true,
     true},
};

inline constexpr AsyncBackendActivationMatrixRow kBootstrapAsyncBackendActivationMatrixRows[] = {
    {BackendHandle::Vulkan, "vulkan-single-queue-fallback", PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics,
     QueueHandle::Graphics, "fallback", "denied", false, "fallback", false, true, 6},
    {BackendHandle::Dx12, "dx12-direct-queue-fallback", PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics,
     QueueHandle::Graphics, "fallback", "denied", false, "fallback", false, true, 6},
    {BackendHandle::Webgpu, "webgpu-single-queue-fallback", PassHandle::StatsPrepare, QueueHandle::Compute, QueueHandle::Graphics,
     QueueHandle::Graphics, "fallback", "denied", false, "fallback", false, true, 6},
};

inline constexpr AsyncDeviceTruthTableBackendRow kBootstrapAsyncDeviceTruthTableBackendRows[] = {
    {BackendHandle::Vulkan, "device-dependent", "vulkan-single-queue-fallback", true, 0, "fallback", false, true},
    {BackendHandle::Dx12, "device-dependent", "dx12-direct-queue-fallback", true, 0, "fallback", false, true},
    {BackendHandle::Webgpu, "fallback-only", "webgpu-single-queue-fallback", true, 0, "fallback", false, true},
};

inline constexpr AsyncDeviceIdentityCaptureBackendRow kBootstrapAsyncDeviceIdentityCaptureBackendRows[] = {
    {BackendHandle::Vulkan, "dry-run", "VkPhysicalDeviceProperties", "VkPhysicalDeviceProperties.driverVersion",
     "vkGetPhysicalDeviceQueueFamilyProperties", false, false},
    {BackendHandle::Dx12, "dry-run", "DXGI_ADAPTER_DESC", "DXGI adapter driver version query", "D3D12 command queue capability probe",
     false, false},
    {BackendHandle::Webgpu, "dry-run", "GPUAdapterInfo", "browser adapter info when available", "WebGPU queue model", false, false},
};

inline constexpr AsyncTimingEvidenceCaptureBackendRow kBootstrapAsyncTimingEvidenceCaptureBackendRows[] = {
    {BackendHandle::Vulkan, "dry-run", "VkQueryPool timestamp queries", "host monotonic frame phase timer",
     "quality gate scenario timing history", false, false, false},
    {BackendHandle::Dx12, "dry-run", "D3D12 timestamp query heap", "host monotonic frame phase timer",
     "quality gate scenario timing history", false, false, false},
    {BackendHandle::Webgpu, "dry-run", "WebGPU timestamp query when available", "browser performance timeline",
     "browser scenario timing history", false, false, false},
};

inline constexpr AsyncTimingSampleExportBackendRow kBootstrapAsyncTimingSampleExportBackendRows[] = {
    {BackendHandle::Vulkan, false, false, false, false},
    {BackendHandle::Dx12, false, false, false, false},
    {BackendHandle::Webgpu, false, false, false, false},
};

inline constexpr AsyncMeasurementIngestionBackendRow kBootstrapAsyncMeasurementIngestionBackendRows[] = {
    {BackendHandle::Dx12, true, true, true, false, false, false, false},
    {BackendHandle::Vulkan, true, true, true, false, false, false, false},
    {BackendHandle::Webgpu, true, true, true, false, false, false, false},
};

inline constexpr AsyncMeasurementIngestionArtifactManifestRow kBootstrapAsyncMeasurementIngestionArtifactManifestRows[] = {
    {"ingestion-report", "build/async-measurement-ingestion/ingestion-report.json",
     "2b189ed49a0b61949c33df4fa4f64ab1c19e1b86e6467c8ee425884837c045cf",
     "schemas/render-graph/async-measurement-ingestion-report.schema.json", "data/render-graph/async-device-truth-table.json",
     "51afbd5785af506e0b97876218320dbda136e6095dcb7988f7589f2334ab2378", "non-authoritative-report", "denied"},
    {"truth-table-patch-preview", "build/async-measurement-ingestion/truth-table-patch.json",
     "955cea1c2bb0bbbbf4820eea15c3ffbf208fba34ac83d8fc3bc227a7dac9855a",
     "schemas/render-graph/async-measurement-truth-table-patch.schema.json", "data/render-graph/async-device-truth-table.json",
     "51afbd5785af506e0b97876218320dbda136e6095dcb7988f7589f2334ab2378", "non-authoritative-preview", "denied"},
};

inline constexpr AsyncReadinessSummaryBackendRow kBootstrapAsyncReadinessSummaryBackendRows[] = {
    {BackendHandle::Dx12, "fallback", QueueHandle::Graphics, 0, false, false, false, false, false, true, 2, true, false, "denied", false,
     false},
    {BackendHandle::Vulkan, "fallback", QueueHandle::Graphics, 0, false, false, false, false, false, true, 2, true, false, "denied", false,
     false},
    {BackendHandle::Webgpu, "fallback", QueueHandle::Graphics, 0, false, false, false, false, false, true, 2, true, false, "denied", false,
     false},
};

inline constexpr AsyncSchedulerActivationPreflightBackendRow kBootstrapAsyncSchedulerActivationPreflightBackendRows[] = {
    {BackendHandle::Dx12, "blocked_for_async_enablement", "fallback", QueueHandle::Graphics, true, true, false, false, false, "denied", 6},
    {BackendHandle::Vulkan, "blocked_for_async_enablement", "fallback", QueueHandle::Graphics, true, true, false, false, false, "denied",
     6},
    {BackendHandle::Webgpu, "blocked_for_async_enablement", "fallback", QueueHandle::Graphics, true, true, false, false, false, "denied",
     6},
};

inline constexpr AsyncSchedulerCoreBackendRow kBootstrapAsyncSchedulerCoreBackendRows[] = {
    {BackendHandle::Dx12, "direct-queue-submit-with-compute-candidate-fallback", QueueHandle::Graphics, QueueHandle::Graphics,
     QueueHandle::Graphics, QueueHandle::Compute, "blocked_for_async_enablement", false, false, "denied"},
    {BackendHandle::Vulkan, "graphics-submit-with-compute-candidate-fallback", QueueHandle::Graphics, QueueHandle::Graphics,
     QueueHandle::Graphics, QueueHandle::Compute, "blocked_for_async_enablement", false, false, "denied"},
    {BackendHandle::Webgpu, "single-queue-ordered-fallback", QueueHandle::Graphics, QueueHandle::Graphics, QueueHandle::Graphics,
     QueueHandle::Compute, "blocked_for_async_enablement", false, false, "denied"},
};

inline constexpr int backendIndex(BackendHandle handle) {
    return static_cast<int>(handle);
}
inline constexpr int queueIndex(QueueHandle handle) {
    return static_cast<int>(handle);
}
inline constexpr int resourceIndex(ResourceHandle handle) {
    return static_cast<int>(handle);
}
inline constexpr int passIndex(PassHandle handle) {
    return static_cast<int>(handle);
}
inline constexpr int frameGraphPassIndex(FrameGraphPassHandle handle) {
    return static_cast<int>(handle);
}
inline constexpr int pipelineVariantIndex(PipelineVariantHandle handle) {
    return static_cast<int>(handle);
}

inline constexpr std::string_view queueId(QueueHandle handle) {
    const int index = queueIndex(handle);
    if (index < 0 || index >= kBootstrapQueueCount) {
        return {};
    }
    return kBootstrapQueueIds[index];
}
inline constexpr std::string_view backendId(BackendHandle handle) {
    const int index = backendIndex(handle);
    if (index < 0 || index >= kBootstrapAsyncBackendAdapterCount) {
        return {};
    }
    return kBootstrapAsyncBackendIds[index];
}
inline constexpr std::string_view resourceId(ResourceHandle handle) {
    const int index = resourceIndex(handle);
    if (index < 0 || index >= kBootstrapResourceCount) {
        return {};
    }
    return kBootstrapResourceIds[index];
}
inline constexpr std::string_view passId(PassHandle handle) {
    const int index = passIndex(handle);
    if (index < 0 || index >= kBootstrapPassCount) {
        return {};
    }
    return kBootstrapPassIds[index];
}
inline constexpr std::string_view frameGraphPassId(FrameGraphPassHandle handle) {
    const int index = frameGraphPassIndex(handle);
    if (index < 0 || index >= kBootstrapFrameGraphMappingCount) {
        return {};
    }
    return kBootstrapFrameGraphPassIds[index];
}
inline constexpr std::string_view pipelineVariantId(PipelineVariantHandle handle) {
    const int index = pipelineVariantIndex(handle);
    if (index < 0 || index >= kBootstrapPipelineVariantCount) {
        return {};
    }
    return kBootstrapPipelineVariantIds[index];
}
inline constexpr FrameGraphMapping frameGraphMappingAt(int index) {
    if (index < 0 || index >= kBootstrapFrameGraphMappingCount) {
        return {FrameGraphPassHandle::Count, PassHandle::Count};
    }
    return kBootstrapFrameGraphMappings[index];
}
inline constexpr FrameGraphMapping frameGraphMappingForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {
    for (int index = 0; index < kBootstrapFrameGraphMappingCount; ++index) {
        if (kBootstrapFrameGraphMappings[index].frameGraphPass == frameGraphPass) {
            return kBootstrapFrameGraphMappings[index];
        }
    }
    return {FrameGraphPassHandle::Count, PassHandle::Count};
}
inline constexpr PassHandle renderGraphPassHandleForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {
    return frameGraphMappingForFrameGraphPass(frameGraphPass).renderGraphPass;
}
inline constexpr std::string_view renderGraphPassIdForFrameGraphPass(FrameGraphPassHandle frameGraphPass) {
    return passId(renderGraphPassHandleForFrameGraphPass(frameGraphPass));
}
inline constexpr ScheduleEntry scheduleEntryAt(int index) {
    if (index < 0 || index >= kBootstrapScheduleEntryCount) {
        return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false};
    }
    return kBootstrapScheduleEntries[index];
}
inline constexpr ScheduleEntry scheduleEntryForPass(PassHandle pass) {
    for (int index = 0; index < kBootstrapScheduleEntryCount; ++index) {
        if (kBootstrapScheduleEntries[index].pass == pass) {
            return kBootstrapScheduleEntries[index];
        }
    }
    return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false};
}
inline constexpr std::string_view queueIdForScheduledPass(PassHandle pass) {
    return queueId(scheduleEntryForPass(pass).queue);
}
inline constexpr std::string_view fallbackQueueIdForScheduledPass(PassHandle pass) {
    const ScheduleEntry entry = scheduleEntryForPass(pass);
    return entry.hasFallbackQueue ? queueId(entry.fallbackQueue) : std::string_view{};
}
inline constexpr bool isAsyncCandidate(PassHandle pass) {
    return scheduleEntryForPass(pass).asyncCandidate;
}
inline constexpr AsyncSchedulerDefaultEntry asyncSchedulerDefaultEntryAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncSchedulerDefaultEntryCount) {
        return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false};
    }
    return kBootstrapAsyncSchedulerDefaultEntries[index];
}
inline constexpr AsyncSchedulerDefaultEntry asyncSchedulerDefaultEntryForPass(PassHandle pass) {
    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {
        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {
            return kBootstrapAsyncSchedulerDefaultEntries[index];
        }
    }
    return {PassHandle::Count, QueueHandle::Count, QueueHandle::Count, false};
}
inline constexpr bool asyncEnabledByDefault(PassHandle pass) {
    return asyncSchedulerDefaultEntryForPass(pass).asyncEnabledByDefault;
}
inline constexpr std::string_view asyncDefaultFallbackQueueIdForPass(PassHandle pass) {
    return queueId(asyncSchedulerDefaultEntryForPass(pass).fallbackQueue);
}
inline constexpr std::string_view asyncDefaultModeForPass(PassHandle pass) {
    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {
        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {
            return kBootstrapAsyncSchedulerDefaultModes[index];
        }
    }
    return {};
}
inline constexpr std::string_view asyncDefaultReasonForPass(PassHandle pass) {
    for (int index = 0; index < kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {
        if (kBootstrapAsyncSchedulerDefaultEntries[index].pass == pass) {
            return kBootstrapAsyncSchedulerDefaultReasons[index];
        }
    }
    return {};
}
inline constexpr AsyncBackendAdapterPlanEntry asyncBackendAdapterPlanEntryAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncBackendAdapterPlanEntryCount) {
        return {BackendHandle::Count, PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false, false};
    }
    return kBootstrapAsyncBackendAdapterPlanEntries[index];
}
inline constexpr AsyncBackendAdapterPlanEntry asyncBackendAdapterPlanEntryForBackendAndPass(BackendHandle backend, PassHandle pass) {
    for (int index = 0; index < kBootstrapAsyncBackendAdapterPlanEntryCount; ++index) {
        const AsyncBackendAdapterPlanEntry entry = kBootstrapAsyncBackendAdapterPlanEntries[index];
        if (entry.backend == backend && entry.pass == pass) {
            return entry;
        }
    }
    return {BackendHandle::Count, PassHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, false, false, false};
}
inline constexpr std::string_view asyncBackendAdapterExecutionQueueIdForBackendAndPass(BackendHandle backend, PassHandle pass) {
    return queueId(asyncBackendAdapterPlanEntryForBackendAndPass(backend, pass).executionQueue);
}
inline constexpr bool asyncBackendAdapterEnabledForBackendAndPass(BackendHandle backend, PassHandle pass) {
    return asyncBackendAdapterPlanEntryForBackendAndPass(backend, pass).asyncEnabled;
}
inline constexpr AsyncBackendActivationMatrixRow asyncBackendActivationMatrixRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncBackendActivationMatrixRowCount) {
        return {BackendHandle::Count,
                "",
                PassHandle::Count,
                QueueHandle::Count,
                QueueHandle::Count,
                QueueHandle::Count,
                "",
                "",
                false,
                "",
                false,
                false,
                0};
    }
    return kBootstrapAsyncBackendActivationMatrixRows[index];
}
inline constexpr AsyncBackendActivationMatrixRow asyncBackendActivationMatrixRowForBackendAndPass(BackendHandle backend, PassHandle pass) {
    for (int index = 0; index < kBootstrapAsyncBackendActivationMatrixRowCount; ++index) {
        const AsyncBackendActivationMatrixRow row = kBootstrapAsyncBackendActivationMatrixRows[index];
        if (row.backend == backend && row.pass == pass) {
            return row;
        }
    }
    return {BackendHandle::Count,
            "",
            PassHandle::Count,
            QueueHandle::Count,
            QueueHandle::Count,
            QueueHandle::Count,
            "",
            "",
            false,
            "",
            false,
            false,
            0};
}
inline constexpr bool asyncBackendActivationEffectiveAsyncEnabledForBackendAndPass(BackendHandle backend, PassHandle pass) {
    return asyncBackendActivationMatrixRowForBackendAndPass(backend, pass).effectiveAsyncEnabled;
}
inline constexpr AsyncDeviceTruthTableBackendRow asyncDeviceTruthTableBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncDeviceTruthTableBackendRowCount) {
        return {BackendHandle::Count, "", "", false, 0, "", false, false};
    }
    return kBootstrapAsyncDeviceTruthTableBackendRows[index];
}
inline constexpr AsyncDeviceTruthTableBackendRow asyncDeviceTruthTableBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncDeviceTruthTableBackendRowCount; ++index) {
        const AsyncDeviceTruthTableBackendRow row = kBootstrapAsyncDeviceTruthTableBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", "", false, 0, "", false, false};
}
inline constexpr std::string_view asyncDeviceTruthTableUnknownDeviceModeForBackend(BackendHandle backend) {
    return asyncDeviceTruthTableBackendRowForBackend(backend).unknownDeviceMode;
}
inline constexpr bool asyncDeviceTruthTableAsyncDefaultAllowedForBackend(BackendHandle backend) {
    return asyncDeviceTruthTableBackendRowForBackend(backend).asyncDefaultAllowed;
}
inline constexpr AsyncDeviceIdentityCaptureBackendRow asyncDeviceIdentityCaptureBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncDeviceIdentityCaptureBackendRowCount) {
        return {BackendHandle::Count, "", "", "", "", false, false};
    }
    return kBootstrapAsyncDeviceIdentityCaptureBackendRows[index];
}
inline constexpr AsyncDeviceIdentityCaptureBackendRow asyncDeviceIdentityCaptureBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncDeviceIdentityCaptureBackendRowCount; ++index) {
        const AsyncDeviceIdentityCaptureBackendRow row = kBootstrapAsyncDeviceIdentityCaptureBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", "", "", "", false, false};
}
inline constexpr std::string_view asyncDeviceIdentityCaptureModeForBackend(BackendHandle backend) {
    return asyncDeviceIdentityCaptureBackendRowForBackend(backend).captureMode;
}
inline constexpr bool asyncDeviceIdentityCaptureOutputRowReadyForBackend(BackendHandle backend) {
    return asyncDeviceIdentityCaptureBackendRowForBackend(backend).outputRowReady;
}
inline constexpr AsyncTimingEvidenceCaptureBackendRow asyncTimingEvidenceCaptureBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncTimingEvidenceCaptureBackendRowCount) {
        return {BackendHandle::Count, "", "", "", "", false, false, false};
    }
    return kBootstrapAsyncTimingEvidenceCaptureBackendRows[index];
}
inline constexpr AsyncTimingEvidenceCaptureBackendRow asyncTimingEvidenceCaptureBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncTimingEvidenceCaptureBackendRowCount; ++index) {
        const AsyncTimingEvidenceCaptureBackendRow row = kBootstrapAsyncTimingEvidenceCaptureBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", "", "", "", false, false, false};
}
inline constexpr std::string_view asyncTimingEvidenceCaptureModeForBackend(BackendHandle backend) {
    return asyncTimingEvidenceCaptureBackendRowForBackend(backend).captureMode;
}
inline constexpr bool asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend(BackendHandle backend) {
    return asyncTimingEvidenceCaptureBackendRowForBackend(backend).measurementOutputReady;
}
inline constexpr AsyncTimingSampleExportBackendRow asyncTimingSampleExportBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncTimingSampleExportBackendRowCount) {
        return {BackendHandle::Count, false, false, false, false};
    }
    return kBootstrapAsyncTimingSampleExportBackendRows[index];
}
inline constexpr AsyncTimingSampleExportBackendRow asyncTimingSampleExportBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncTimingSampleExportBackendRowCount; ++index) {
        const AsyncTimingSampleExportBackendRow row = kBootstrapAsyncTimingSampleExportBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, false, false, false, false};
}
inline constexpr bool asyncTimingSampleExportRuntimeReadyForBackend(BackendHandle backend) {
    return asyncTimingSampleExportBackendRowForBackend(backend).runtimeExportReady;
}
inline constexpr bool asyncTimingSampleExportWriteAllowed(AsyncTimingSampleExportWriteRequest request) {
    const AsyncTimingSampleExportBackendRow row = asyncTimingSampleExportBackendRowForBackend(request.backend);
    return kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled && !kBootstrapAsyncTimingSampleExportDryRunOnly &&
           !kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled && !kBootstrapAsyncTimingSampleExportWritesTruthTableRows &&
           !kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed && kBootstrapAsyncTimingSampleExportManifestFilesRepoRelative &&
           kBootstrapAsyncTimingSampleExportManifestFilesMatchPattern &&
           kBootstrapAsyncTimingSampleExportManifestFilesValidateAgainstSchema && row.runtimeExportReady && row.sampleOutputReady &&
           row.manifestOutputReady && !row.asyncDefaultAllowed && request.manifestValidated && request.samplePathMatchesManifest &&
           request.samplePayloadValidated && request.explicitWriteApproval;
}
inline constexpr AsyncMeasurementIngestionBackendRow asyncMeasurementIngestionBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncMeasurementIngestionBackendRowCount) {
        return {BackendHandle::Count, false, false, false, false, false, false, false};
    }
    return kBootstrapAsyncMeasurementIngestionBackendRows[index];
}
inline constexpr AsyncMeasurementIngestionBackendRow asyncMeasurementIngestionBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncMeasurementIngestionBackendRowCount; ++index) {
        const AsyncMeasurementIngestionBackendRow row = kBootstrapAsyncMeasurementIngestionBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, false, false, false, false, false, false, false};
}
inline constexpr bool asyncMeasurementIngestionReadyForBackend(BackendHandle backend) {
    return asyncMeasurementIngestionBackendRowForBackend(backend).ingestionReady;
}
inline constexpr bool asyncMeasurementIngestionWriteAllowed(AsyncMeasurementIngestionWriteRequest request) {
    const AsyncMeasurementIngestionBackendRow row = asyncMeasurementIngestionBackendRowForBackend(request.backend);
    return kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled && !kBootstrapAsyncMeasurementIngestionDryRunOnly &&
           !kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled && kBootstrapAsyncMeasurementIngestionWritesTruthTableRows &&
           !kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed && row.manifestSampleFilePresent && row.timingSamplePresent &&
           row.truthTableRequired && row.ingestionReady && row.measurementRowsAccepted && row.truthTablePatchReady &&
           !row.asyncDefaultAllowed && request.manifestValidated && request.samplesValidated && request.truthTablePatchValidated &&
           request.explicitWriteApproval;
}
inline constexpr AsyncMeasurementIngestionArtifactManifestRow asyncMeasurementIngestionArtifactManifestRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount) {
        return {"", "", "", "", "", "", "", ""};
    }
    return kBootstrapAsyncMeasurementIngestionArtifactManifestRows[index];
}
inline constexpr bool asyncMeasurementIngestionArtifactManifestWriteAllowed() {
    return std::string_view{kBootstrapAsyncMeasurementIngestionArtifactManifestMode} != "dry-run" &&
           kBootstrapAsyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed &&
           std::string_view{kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision} != "denied";
}
inline constexpr AsyncReadinessSummaryBackendRow asyncReadinessSummaryBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncReadinessSummaryBackendRowCount) {
        return {
            BackendHandle::Count, "", QueueHandle::Count, 0, false, false, false, false, false, false, 0, false, false, "", false, false};
    }
    return kBootstrapAsyncReadinessSummaryBackendRows[index];
}
inline constexpr AsyncReadinessSummaryBackendRow asyncReadinessSummaryBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncReadinessSummaryBackendRowCount; ++index) {
        const AsyncReadinessSummaryBackendRow row = kBootstrapAsyncReadinessSummaryBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", QueueHandle::Count, 0, false, false, false, false, false, false, 0, false, false, "", false, false};
}
inline constexpr bool asyncReadinessSummaryBlockedForAsyncEnablement() {
    return std::string_view{kBootstrapAsyncReadinessSummaryStatus} == "blocked_for_async_enablement";
}
inline constexpr AsyncSchedulerActivationPreflightBackendRow asyncSchedulerActivationPreflightBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncSchedulerActivationPreflightBackendRowCount) {
        return {BackendHandle::Count, "", "", QueueHandle::Count, false, false, false, false, false, "", 0};
    }
    return kBootstrapAsyncSchedulerActivationPreflightBackendRows[index];
}
inline constexpr AsyncSchedulerActivationPreflightBackendRow asyncSchedulerActivationPreflightBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncSchedulerActivationPreflightBackendRowCount; ++index) {
        const AsyncSchedulerActivationPreflightBackendRow row = kBootstrapAsyncSchedulerActivationPreflightBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", "", QueueHandle::Count, false, false, false, false, false, "", 0};
}
inline constexpr bool asyncSchedulerActivationAllowedForBackend(BackendHandle backend) {
    return asyncSchedulerActivationPreflightBackendRowForBackend(backend).asyncSchedulerActivationAllowed;
}
inline constexpr AsyncSchedulerCoreBackendRow asyncSchedulerCoreBackendRowAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncSchedulerCoreBackendRowCount) {
        return {
            BackendHandle::Count, "", QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", false, false, ""};
    }
    return kBootstrapAsyncSchedulerCoreBackendRows[index];
}
inline constexpr AsyncSchedulerCoreBackendRow asyncSchedulerCoreBackendRowForBackend(BackendHandle backend) {
    for (int index = 0; index < kBootstrapAsyncSchedulerCoreBackendRowCount; ++index) {
        const AsyncSchedulerCoreBackendRow row = kBootstrapAsyncSchedulerCoreBackendRows[index];
        if (row.backend == backend) {
            return row;
        }
    }
    return {BackendHandle::Count, "", QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, QueueHandle::Count, "", false, false, ""};
}
inline constexpr bool asyncSchedulerCoreBlockedForAsyncActivation() {
    return std::string_view{kBootstrapAsyncSchedulerCoreStatus} == "blocked_for_async_activation" &&
           std::string_view{kBootstrapAsyncSchedulerCoreRuntimeActivationDefault} == "denied";
}
inline constexpr std::string_view asyncActivationTransitionChecklistItemIdAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncActivationTransitionChecklistItemCount) {
        return {};
    }
    return kBootstrapAsyncActivationTransitionChecklistItemIds[index];
}
inline constexpr bool asyncActivationTransitionChecklistBlockedUntilMeasuredOptIn() {
    return std::string_view{kBootstrapAsyncActivationTransitionChecklistStatus} == "blocked_until_measured_opt_in" &&
           std::string_view{kBootstrapAsyncActivationTransitionChecklistTransition} == "denied-fallback-to-measured-opt-in";
}
inline constexpr std::string_view asyncActivationDependencyGraphNodeIdAt(int index) {
    if (index < 0 || index >= kBootstrapAsyncActivationDependencyGraphNodeCount) {
        return {};
    }
    return kBootstrapAsyncActivationDependencyGraphNodeIds[index];
}
inline constexpr bool asyncActivationDependencyGraphBlockedUntilMeasuredOptIn() {
    return std::string_view{kBootstrapAsyncActivationDependencyGraphStatus} == "blocked_until_measured_opt_in" &&
           std::string_view{kBootstrapAsyncActivationDependencyGraphTransition} == "denied-fallback-to-measured-opt-in";
}

inline constexpr std::string_view renderGraphPassForFrameGraphPass(std::string_view frameGraphPass) {
    for (int index = 0; index < kBootstrapFrameGraphMappingCount; ++index) {
        if (frameGraphPass == kBootstrapFrameGraphPassIds[index]) {
            return kBootstrapFrameGraphRenderGraphPassIds[index];
        }
    }
    return {};
}

} // namespace vksample::generated::render_graph
