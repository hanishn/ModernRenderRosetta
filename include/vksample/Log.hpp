#pragma once

#include <filesystem>
#include <fstream>
#include <chrono>

#include "vksample/RuntimeConfig.hpp"
#include "vksample/core/Types.hpp"

namespace vksample {

enum class LogSeverity { Trace, Debug, Info, Warn, Error, Fatal };

namespace LogCategory {
inline constexpr StringView AppLifecycle = runtime_config::kLogCategoryAppLifecycle;
inline constexpr StringView RendererDeviceAdapter = runtime_config::kLogCategoryRendererDeviceAdapter;
inline constexpr StringView RendererFrameMetrics = runtime_config::kLogCategoryRendererFrameMetrics;
inline constexpr StringView RendererStatsHud = runtime_config::kLogCategoryRendererStatsHud;
inline constexpr StringView RendererRenderGraphContract = runtime_config::kLogCategoryRendererRenderGraphContract;
inline constexpr StringView RendererMaterialState = runtime_config::kLogCategoryRendererMaterialState;
inline constexpr StringView RendererResourceLabel = runtime_config::kLogCategoryRendererResourceLabel;
inline constexpr StringView RendererResourceLeak = runtime_config::kLogCategoryRendererResourceLeak;
inline constexpr StringView RendererResourceLifecycle = runtime_config::kLogCategoryRendererResourceLifecycle;
inline constexpr StringView RendererResourceMemory = runtime_config::kLogCategoryRendererResourceMemory;
inline constexpr StringView RendererValidationMessage = runtime_config::kLogCategoryRendererValidationMessage;
inline constexpr StringView RendererValidationStatus = runtime_config::kLogCategoryRendererValidationStatus;
} // namespace LogCategory

struct LogFilterOptions {
    Vector<String> includeCategories;
    Vector<String> excludeCategories;
    LogSeverity minSeverity = LogSeverity::Info;
};

struct LogFilterContext {
    bool enabled = false;
    Vector<String> includeCategories;
    Vector<String> excludeCategories;
    String minSeverity;
};

struct LogResourceContext {
    bool enabled = false;
    ResourceId id{};
    String name;
    String type;
    String event;
    uint64 liveResourcesAfter = 0;
    bool liveResourcesAfterKnown = false;
};

struct LogFrameContext {
    bool enabled = false;
    FrameIndex index{};
    uint32 frameSlot = 0;
    uint32 swapchainImageIndex = 0;
    float32 cpuFrameMs = 0.0f;
    float32 gpuFrameMs = 0.0f;
    float32 animationSeconds = 0.0f;
    bool readback = false;
    bool gpuTimestampValid = false;
    bool metricsEnabled = false;
};

struct LogStatsHudContext {
    bool enabled = false;
    bool visible = false;
    String profile;
    String text;
    uint32 frame = 0;
    uint32 triangles = 0;
    float32 fps = 0.0f;
    float32 fpsAverage = 0.0f;
    float32 fpsMinimum = 0.0f;
    float32 fpsMaximum = 0.0f;
    float32 cpuFrameMs = 0.0f;
    float32 cpuFrameAverageMs = 0.0f;
    float32 cpuFrameMinimumMs = 0.0f;
    float32 cpuFrameMaximumMs = 0.0f;
    float32 gpuFrameMs = 0.0f;
    float32 gpuFrameAverageMs = 0.0f;
    float32 gpuFrameMinimumMs = 0.0f;
    float32 gpuFrameMaximumMs = 0.0f;
    uint32 sampleCount = 0;
    uint32 gpuSampleCount = 0;
    bool gpuTimestampValid = false;
};

struct LogVulkanContext {
    bool enabled = false;
    String handleType;
};

struct LogValidationContext {
    bool enabled = false;
    bool requested = false;
    bool validationEnabled = false;
    bool debugUtilsAvailable = false;
    bool debugMessengerCreated = false;
    String layerName;
    String messageSeverity;
    String messageType;
    String messageId;
};

struct LogDeviceContext {
    bool enabled = false;
    String event;
    String name;
    String type;
    uint32 vendorId = 0;
    uint32 deviceId = 0;
    uint32 apiVersion = 0;
    uint32 driverVersion = 0;
    uint32 queueFamily = 0;
    uint32 queueCount = 0;
    bool graphics = false;
    bool present = false;
    bool timestampSupported = false;
    uint32 timestampValidBits = 0;
    float32 timestampPeriodNanoseconds = 0.0f;
    bool geometryShader = false;
    bool samplerAnisotropy = false;
    bool fillModeNonSolid = false;
};

struct LogMemoryHeapBudgetContext {
    uint32 index = 0;
    uint64 allocationCount = 0;
    uint64 blockCount = 0;
    uint64 allocationBytes = 0;
    uint64 blockBytes = 0;
    uint64 usageBytes = 0;
    uint64 budgetBytes = 0;
};

struct LogMemoryContext {
    bool enabled = false;
    String event;
    uint64 allocationCount = 0;
    uint64 blockCount = 0;
    uint64 allocationBytes = 0;
    uint64 blockBytes = 0;
    bool budgetAvailable = false;
    uint32 heapCount = 0;
    uint64 heapUsageBytes = 0;
    uint64 heapBudgetBytes = 0;
    Vector<LogMemoryHeapBudgetContext> heaps;
};

struct LogInputContext {
    bool enabled = false;
    int32 frame = 0;
    String key;
};

struct LogRenderContext {
    bool enabled = false;
    String reason;
    String renderMode;
    String viewPreset;
};

struct LogCameraContext {
    bool enabled = false;
    String viewPreset;
    float32 distance = 0.0f;
    float32 fovDegrees = 0.0f;
    float32 yaw = 0.0f;
    float32 pitch = 0.0f;
    bool paused = false;
};

struct LogLightContext {
    bool enabled = false;
    String reason;
    float32 directionX = 0.0f;
    float32 directionY = 0.0f;
    float32 directionZ = 0.0f;
    float32 ambient = 0.0f;
    float32 diffuse = 0.0f;
};

struct LogMaterialContext {
    bool enabled = false;
    String reason;
    float32 tintR = 1.0f;
    float32 tintG = 1.0f;
    float32 tintB = 1.0f;
    float32 textureMix = 1.0f;
    float32 emissive = 0.0f;
    bool textureSetEnabled = false;
    uint32 textureSetIndex = 0;
    uint32 textureAtlasX = 0;
    uint32 textureAtlasY = 0;
    uint32 textureAtlasColumns = 1;
    uint32 textureAtlasRows = 1;
};

struct LogAnimationContext {
    bool enabled = false;
    String state;
    bool paused = false;
    bool stepRequested = false;
};

struct LogScreenshotContext {
    bool enabled = false;
    String event;
    String captureKind;
    uint32 sequence = 0;
    String path;
    String metadataPath;
    String renderMode;
    String viewPreset;
    uint32 width = 0;
    uint32 height = 0;
    String format;
    uint64 readbackBytes = 0;
    bool readback = false;
    bool metadata = false;
    bool waitForFence = false;
};

struct LogLifecycleContext {
    bool enabled = false;
    String state;
    uint64 liveResources = 0;
};

struct LogPipelineContext {
    bool enabled = false;
    String event;
    String variant;
    String frameGraphPass;
    String renderGraphPass;
    bool renderGraphMapped = false;
    uint32 descriptorBindings = 0;
    uint32 vertexBindings = 0;
    uint32 vertexAttributes = 0;
    uint32 colorAttachments = 0;
    uint32 shaderInterfaceVersion = 0;
    bool depthTest = false;
    bool depthWrite = false;
    uint32 hits = 0;
    uint32 misses = 0;
    uint32 creates = 0;
};

struct LogFrameGraphContext {
    bool enabled = false;
    String pass;
    String renderGraphPass;
    bool renderGraphMapped = false;
    uint32 colorAttachments = 0;
    bool hasDepth = false;
    bool writesDepth = false;
    String colorInitialLayout;
    String colorFinalLayout;
    String depthFinalLayout;
};

struct LogRenderGraphContractContext {
    bool enabled = false;
    int packageVersion = 0;
    String packageHash;
    String packagePath;
    String graphId;
    String graphSource;
    String graphHash;
    String stateTraceHash;
    String backendBarriersHash;
    String queueScheduleHash;
    uint32 queueCount = 0;
    uint32 resourceCount = 0;
    uint32 passCount = 0;
    uint32 scheduleEntryCount = 0;
    Vector<String> queueIds;
    Vector<String> resourceIds;
    Vector<String> passIds;
    Vector<String> schedulePassIds;
    Vector<String> scheduleQueueIds;
    Vector<String> scheduleFallbackQueueIds;
    Vector<String> scheduleAsyncCandidatePassIds;
    Vector<String> asyncSchedulerPlanPassIds;
    Vector<String> asyncSchedulerPlanRequestedQueueIds;
    Vector<String> asyncSchedulerPlanExecutionQueueIds;
    Vector<String> asyncSchedulerPlanModes;
    Vector<String> asyncSchedulerPlanFallbackReasons;
    Vector<bool> asyncSchedulerPlanActivationAllowed;
    Vector<String> asyncSchedulerPlanActivationDecisions;
    Vector<String> asyncSchedulerPlanActivationReasons;
    bool asyncSchedulerPlanAnyAsyncEnabled = false;
    bool asyncSchedulerPlanSingleQueueFallback = false;
    Vector<String> asyncBackendAdapterBackendIds;
    Vector<String> asyncBackendAdapterAdapterIds;
    Vector<String> asyncBackendAdapterPassIds;
    Vector<String> asyncBackendAdapterRequestedQueueIds;
    Vector<String> asyncBackendAdapterExecutionQueueIds;
    Vector<String> asyncBackendAdapterFallbackQueueIds;
    Vector<String> asyncBackendAdapterModes;
    Vector<String> asyncBackendAdapterCapabilities;
    Vector<bool> asyncBackendAdapterAsyncEnabled;
    Vector<bool> asyncBackendAdapterSharedPlanCompatible;
    Vector<bool> asyncBackendAdapterFallbackCompatible;
    String asyncBackendActivationMatrixPath;
    String asyncBackendActivationMatrixStatus;
    bool asyncBackendActivationMatrixGlobalActivationAllowed = false;
    Vector<String> asyncBackendActivationMatrixBackendIds;
    Vector<String> asyncBackendActivationMatrixAdapterIds;
    Vector<String> asyncBackendActivationMatrixPassIds;
    Vector<String> asyncBackendActivationMatrixRequestedQueueIds;
    Vector<String> asyncBackendActivationMatrixExecutionQueueIds;
    Vector<String> asyncBackendActivationMatrixFallbackQueueIds;
    Vector<String> asyncBackendActivationMatrixAdapterModes;
    Vector<String> asyncBackendActivationMatrixDecisions;
    Vector<bool> asyncBackendActivationMatrixAllowed;
    Vector<String> asyncBackendActivationMatrixEffectiveModes;
    Vector<bool> asyncBackendActivationMatrixEffectiveAsyncEnabled;
    Vector<bool> asyncBackendActivationMatrixFallbackCompatible;
    Vector<uint32> asyncBackendActivationMatrixDenialReasonCounts;
    String asyncDeviceTruthTablePath;
    uint32 asyncDeviceTruthTableMeasuredDeviceCount = 0;
    bool asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault = false;
    bool asyncDeviceTruthTableAllowUnknownDevices = false;
    String asyncDeviceTruthTableUnknownDeviceMode;
    bool asyncDeviceTruthTableBackendAsyncExecutionEnabled = false;
    bool asyncDeviceTruthTableAsyncDefaultAllowed = false;
    Vector<String> asyncDeviceTruthTableRequiredEvidence;
    Vector<String> asyncDeviceTruthTableBackendIds;
    Vector<String> asyncDeviceTruthTableAsyncCapabilities;
    Vector<String> asyncDeviceTruthTableAdapterIds;
    Vector<bool> asyncDeviceTruthTableRequired;
    Vector<uint32> asyncDeviceTruthTableMeasuredDeviceCounts;
    Vector<String> asyncDeviceTruthTableUnknownDeviceModes;
    Vector<bool> asyncDeviceTruthTableAsyncDefaultAllowedByBackend;
    Vector<bool> asyncDeviceTruthTableFallbackCompatible;
    String asyncDeviceIdentityCapturePath;
    bool asyncDeviceIdentityCaptureDryRunOnly = false;
    bool asyncDeviceIdentityCaptureAllowUnknownDevices = false;
    String asyncDeviceIdentityCaptureUnknownDeviceMode;
    bool asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled = false;
    bool asyncDeviceIdentityCaptureWritesTruthTableRows = false;
    bool asyncDeviceIdentityCaptureAsyncDefaultAllowed = false;
    uint32 asyncDeviceIdentityCaptureOutputRowReadyCount = 0;
    Vector<String> asyncDeviceIdentityCaptureRequiredEvidence;
    Vector<String> asyncDeviceIdentityCaptureCapturedEvidence;
    Vector<String> asyncDeviceIdentityCaptureDeferredEvidence;
    Vector<String> asyncDeviceIdentityCaptureBackendIds;
    Vector<String> asyncDeviceIdentityCaptureModes;
    Vector<String> asyncDeviceIdentityCaptureDeviceIdentitySources;
    Vector<String> asyncDeviceIdentityCaptureDriverVersionSources;
    Vector<String> asyncDeviceIdentityCaptureQueueTopologySources;
    Vector<bool> asyncDeviceIdentityCaptureOutputRowReady;
    Vector<bool> asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend;
    String asyncTimingEvidenceCapturePath;
    bool asyncTimingEvidenceCaptureDryRunOnly = false;
    bool asyncTimingEvidenceCaptureAllowUnknownDevices = false;
    String asyncTimingEvidenceCaptureUnknownDeviceMode;
    bool asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled = false;
    bool asyncTimingEvidenceCaptureMeasurementExecutionEnabled = false;
    bool asyncTimingEvidenceCaptureWritesTruthTableRows = false;
    bool asyncTimingEvidenceCaptureAsyncDefaultAllowed = false;
    uint32 asyncTimingEvidenceCaptureMeasurementOutputReadyCount = 0;
    uint32 asyncTimingEvidenceCaptureOutputRowReadyCount = 0;
    Vector<String> asyncTimingEvidenceCaptureRequiredEvidence;
    Vector<String> asyncTimingEvidenceCapturePrerequisiteEvidence;
    Vector<String> asyncTimingEvidenceCaptureCapturedEvidence;
    Vector<String> asyncTimingEvidenceCaptureBackendIds;
    Vector<String> asyncTimingEvidenceCaptureModes;
    Vector<String> asyncTimingEvidenceCaptureGpuTimingSources;
    Vector<String> asyncTimingEvidenceCaptureCpuTimingSources;
    Vector<String> asyncTimingEvidenceCaptureRegressionWindowSources;
    Vector<bool> asyncTimingEvidenceCaptureMeasurementOutputReady;
    Vector<bool> asyncTimingEvidenceCaptureOutputRowReady;
    Vector<bool> asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend;
    String asyncTimingSampleExportContractPath;
    bool asyncTimingSampleExportDryRunOnly = false;
    bool asyncTimingSampleExportRuntimeWritesEnabled = false;
    bool asyncTimingSampleExportMeasurementExecutionEnabled = false;
    bool asyncTimingSampleExportWritesTruthTableRows = false;
    bool asyncTimingSampleExportAsyncDefaultAllowed = false;
    bool asyncTimingSampleExportAllowUnknownDevices = false;
    String asyncTimingSampleExportUnknownDeviceMode;
    String asyncTimingSampleExportRoot;
    String asyncTimingSampleExportSampleFilePattern;
    String asyncTimingSampleExportManifestFile;
    String asyncTimingSampleExportSchema;
    bool asyncTimingSampleExportManifestFilesRepoRelative = false;
    bool asyncTimingSampleExportManifestFilesMatchPattern = false;
    bool asyncTimingSampleExportManifestFilesValidateAgainstSchema = false;
    Vector<String> asyncTimingSampleExportManifestRequiredFields;
    Vector<String> asyncTimingSampleExportBackendIds;
    Vector<bool> asyncTimingSampleExportRuntimeReady;
    Vector<bool> asyncTimingSampleExportSampleOutputReady;
    Vector<bool> asyncTimingSampleExportManifestOutputReady;
    Vector<bool> asyncTimingSampleExportAsyncDefaultAllowedByBackend;
    Vector<String> asyncTimingSampleExportWriteGuardBackendIds;
    Vector<bool> asyncTimingSampleExportWriteGuardManifestValidated;
    Vector<bool> asyncTimingSampleExportWriteGuardPathMatchesManifest;
    Vector<bool> asyncTimingSampleExportWriteGuardSamplePayloadValidated;
    Vector<bool> asyncTimingSampleExportWriteGuardExplicitApproval;
    Vector<bool> asyncTimingSampleExportWriteGuardAllowed;
    String asyncMeasurementIngestionContractPath;
    bool asyncMeasurementIngestionDryRunOnly = false;
    bool asyncMeasurementIngestionRuntimeWritesEnabled = false;
    bool asyncMeasurementIngestionMeasurementExecutionEnabled = false;
    bool asyncMeasurementIngestionWritesTruthTableRows = false;
    bool asyncMeasurementIngestionAsyncDefaultAllowed = false;
    bool asyncMeasurementIngestionAllowUnknownDevices = false;
    String asyncMeasurementIngestionUnknownDeviceMode;
    String asyncMeasurementIngestionTimingSampleManifest;
    String asyncMeasurementIngestionTimingSampleSchema;
    String asyncMeasurementIngestionSourceTruthTable;
    String asyncMeasurementIngestionTruthTableSchema;
    String asyncMeasurementIngestionStagedMeasurementRoot;
    String asyncMeasurementIngestionCandidateTruthTablePatch;
    String asyncMeasurementIngestionReport;
    uint32 asyncMeasurementIngestionReadyCount = 0;
    uint32 asyncMeasurementIngestionRowsAcceptedCount = 0;
    uint32 asyncMeasurementIngestionTruthTablePatchReadyCount = 0;
    Vector<String> asyncMeasurementIngestionRequiredValidationGates;
    Vector<String> asyncMeasurementIngestionBackendIds;
    Vector<bool> asyncMeasurementIngestionManifestSampleFilePresent;
    Vector<bool> asyncMeasurementIngestionTimingSamplePresent;
    Vector<bool> asyncMeasurementIngestionTruthTableRequired;
    Vector<bool> asyncMeasurementIngestionReady;
    Vector<bool> asyncMeasurementIngestionRowsAccepted;
    Vector<bool> asyncMeasurementIngestionTruthTablePatchReady;
    Vector<bool> asyncMeasurementIngestionAsyncDefaultAllowedByBackend;
    Vector<String> asyncMeasurementIngestionWriteGuardBackendIds;
    Vector<bool> asyncMeasurementIngestionWriteGuardManifestValidated;
    Vector<bool> asyncMeasurementIngestionWriteGuardSamplesValidated;
    Vector<bool> asyncMeasurementIngestionWriteGuardTruthTablePatchValidated;
    Vector<bool> asyncMeasurementIngestionWriteGuardExplicitApproval;
    Vector<bool> asyncMeasurementIngestionWriteGuardAllowed;
    String asyncMeasurementIngestionArtifactManifestPath;
    String asyncMeasurementIngestionArtifactManifestMode;
    String asyncMeasurementIngestionArtifactManifestAuthority;
    String asyncMeasurementIngestionArtifactManifestKind;
    String asyncMeasurementIngestionArtifactManifestSourceTruthTable;
    String asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256;
    bool asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable = false;
    bool asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed = false;
    String asyncMeasurementIngestionArtifactManifestWriteDecision;
    uint32 asyncMeasurementIngestionArtifactManifestArtifactCount = 0;
    Vector<String> asyncMeasurementIngestionArtifactManifestKinds;
    Vector<String> asyncMeasurementIngestionArtifactManifestPaths;
    Vector<String> asyncMeasurementIngestionArtifactManifestSha256s;
    Vector<String> asyncMeasurementIngestionArtifactManifestSchemas;
    Vector<String> asyncMeasurementIngestionArtifactManifestSourceTruthTables;
    Vector<String> asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s;
    Vector<String> asyncMeasurementIngestionArtifactManifestAuthorities;
    Vector<String> asyncMeasurementIngestionArtifactManifestWriteDecisions;
    String asyncReadinessSummaryPath;
    String asyncReadinessSummaryStatus;
    Vector<String> asyncReadinessSummaryBackendIds;
    Vector<String> asyncReadinessSummarySchedulerModes;
    Vector<String> asyncReadinessSummaryExecutionQueueIds;
    Vector<uint32> asyncReadinessSummaryTruthTableMeasuredDeviceCounts;
    Vector<bool> asyncReadinessSummaryIdentityOutputRowReady;
    Vector<bool> asyncReadinessSummaryTimingMeasurementOutputReady;
    Vector<bool> asyncReadinessSummaryTimingOutputRowReady;
    Vector<bool> asyncReadinessSummarySampleOutputReady;
    Vector<bool> asyncReadinessSummaryManifestOutputReady;
    Vector<bool> asyncReadinessSummaryIngestionArtifactManifestPresent;
    Vector<uint32> asyncReadinessSummaryIngestionArtifactManifestArtifactCounts;
    Vector<bool> asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable;
    Vector<bool> asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed;
    Vector<String> asyncReadinessSummaryIngestionArtifactManifestWriteDecisions;
    Vector<bool> asyncReadinessSummaryWriteGuardAllowed;
    Vector<bool> asyncReadinessSummaryAsyncDefaultAllowed;
    String asyncSchedulerActivationPreflightPath;
    String asyncSchedulerActivationPreflightStatus;
    bool asyncSchedulerActivationAllowed = false;
    String asyncSchedulerActivationDecision;
    String asyncSchedulerActivationReason;
    Vector<String> asyncSchedulerActivationBackendIds;
    Vector<String> asyncSchedulerActivationReadinessStatuses;
    Vector<String> asyncSchedulerActivationSchedulerModes;
    Vector<String> asyncSchedulerActivationExecutionQueueIds;
    Vector<bool> asyncSchedulerActivationReadinessBlocked;
    Vector<bool> asyncSchedulerActivationManifestProvenanceReady;
    Vector<bool> asyncSchedulerActivationWriteGuardAllowed;
    Vector<bool> asyncSchedulerActivationAsyncDefaultAllowed;
    Vector<bool> asyncSchedulerActivationAllowedByBackend;
    Vector<String> asyncSchedulerActivationDecisions;
    Vector<uint32> asyncSchedulerActivationDenialReasonCounts;
    String asyncSchedulerCoreContractPath;
    String asyncSchedulerCoreStatus;
    String asyncSchedulerCoreSourceContract;
    bool asyncSchedulerCoreSharedDefinitionRequired = false;
    String asyncSchedulerCoreRuntimeActivationDefault;
    bool asyncSchedulerCoreFallbackExecutionRequired = false;
    bool asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync = false;
    String asyncSchedulerCoreUnknownDeviceMode;
    bool asyncSchedulerCoreTruthTableRequired = false;
    bool asyncSchedulerCoreBackendAsyncExecutionEnabled = false;
    Vector<String> asyncSchedulerCoreRequiredBackends;
    Vector<String> asyncSchedulerCoreStageIds;
    Vector<String> asyncSchedulerCoreStageOwners;
    Vector<String> asyncSchedulerCoreStageRequiredArtifacts;
    Vector<String> asyncSchedulerCoreStageActivationBlockers;
    Vector<bool> asyncSchedulerCoreStageArtifactPresent;
    Vector<String> asyncSchedulerCoreBackendIds;
    Vector<String> asyncSchedulerCoreBackendQueueModels;
    Vector<String> asyncSchedulerCoreBackendRequiredFallbackQueues;
    Vector<String> asyncSchedulerCoreBackendAdapterExecutionQueues;
    Vector<String> asyncSchedulerCoreBackendPreflightExecutionQueues;
    Vector<String> asyncSchedulerCoreBackendAsyncExecutionQueues;
    Vector<String> asyncSchedulerCoreBackendReadinessStatuses;
    Vector<bool> asyncSchedulerCoreBackendRuntimeActivationAllowed;
    Vector<bool> asyncSchedulerCoreBackendAsyncDefaultAllowed;
    Vector<String> asyncSchedulerCoreBackendDecisions;
    Vector<String> asyncSchedulerCoreCandidatePassIds;
    Vector<String> asyncSchedulerCoreCandidateRequestedQueueIds;
    Vector<String> asyncSchedulerCoreCandidateFallbackQueueIds;
    Vector<uint32> asyncSchedulerCoreCandidateAcceptanceGateCounts;
    Vector<bool> asyncSchedulerCoreCandidateRequiredGatesCovered;
    String asyncActivationTransitionChecklistPath;
    String asyncActivationTransitionChecklistStatus;
    String asyncActivationTransitionChecklistTransition;
    String asyncActivationTransitionChecklistSourceActivationPreflight;
    String asyncActivationTransitionChecklistSourceBackendActivationMatrix;
    Vector<String> asyncActivationTransitionChecklistRequiredBackends;
    Vector<String> asyncActivationTransitionChecklistSectionIds;
    Vector<String> asyncActivationTransitionChecklistItemIds;
    Vector<String> asyncActivationTransitionChecklistItemSectionIds;
    Vector<String> asyncActivationTransitionChecklistSurfaces;
    Vector<String> asyncActivationTransitionChecklistFields;
    Vector<String> asyncActivationTransitionChecklistOwnerSurfaces;
    Vector<String> asyncActivationTransitionChecklistCurrentStates;
    Vector<String> asyncActivationTransitionChecklistCurrentValues;
    Vector<String> asyncActivationTransitionChecklistTargetValues;
    Vector<String> asyncActivationTransitionChecklistVerifications;
    String asyncActivationDependencyGraphPath;
    String asyncActivationDependencyGraphStatus;
    String asyncActivationDependencyGraphTransition;
    String asyncActivationDependencyGraphSourceChecklist;
    Vector<String> asyncActivationDependencyGraphRequiredBackends;
    Vector<String> asyncActivationDependencyGraphNodeIds;
    Vector<String> asyncActivationDependencyGraphNodeKinds;
    Vector<String> asyncActivationDependencyGraphNodeSurfaces;
    Vector<String> asyncActivationDependencyGraphNodeOwnerSurfaces;
    Vector<String> asyncActivationDependencyGraphNodeCurrentStates;
    Vector<String> asyncActivationDependencyGraphNodeTargetStates;
    Vector<String> asyncActivationDependencyGraphEdgeFromIds;
    Vector<String> asyncActivationDependencyGraphEdgeToIds;
    Vector<String> asyncActivationDependencyGraphEdgeRelations;
    Vector<bool> asyncActivationDependencyGraphEdgeRequiredForOptIn;
    Vector<String> asyncActivationDependencyGraphEdgeVerifications;
    bool selfCheckPassed = false;
    String selfCheckStatus;
};

struct LogTextureUploadContext {
    bool enabled = false;
    String event;
    String format;
    uint32 width = 0;
    uint32 height = 0;
    uint64 bytes = 0;
    uint32 bytesPerTexel = 0;
    String initialLayout;
    String transferLayout;
    String shaderLayout;
    String oldLayout;
    String newLayout;
    bool waitForUploadFence = false;
};

struct LogBufferUploadContext {
    bool enabled = false;
    String event;
    String name;
    String usage;
    uint64 bytes = 0;
    bool initialData = false;
    bool hostVisible = false;
    bool hostCoherent = false;
    bool staged = false;
    bool waitForFence = false;
};

struct LogDescriptorContext {
    bool enabled = false;
    String event;
    uint32 set = 0;
    uint32 bindingCount = 0;
    uint32 sceneTextureBinding = 0;
    uint32 sceneSamplerBinding = 0;
    uint32 cameraUniformBinding = 0;
    uint32 lightingUniformBinding = 0;
    uint32 poolSizeCount = 0;
    uint32 maxSets = 0;
    uint32 writeCount = 0;
};

struct LogOneTimeCommandContext {
    bool enabled = false;
    String event;
    String name;
    uint32 queueFamily = 0;
    bool queueFamilyKnown = false;
    bool waitForFence = false;
    bool submitted = false;
    bool waited = false;
};

struct LogShaderInterfaceContext {
    bool enabled = false;
    uint32 version = 0;
    uint32 descriptorSet = 0;
    uint32 descriptorBindings = 0;
    uint32 vertexBindings = 0;
    uint32 vertexAttributes = 0;
    uint32 positionLocation = 0;
    uint32 normalLocation = 0;
    uint32 colorLocation = 0;
    uint32 uvLocation = 0;
    uint32 instanceTransformLocation = 0;
    uint32 instanceMaterialLocation = 0;
};

struct LogFrameResourceContext {
    bool enabled = false;
    String event;
    uint32 frameSlot = 0;
    bool frameSlotKnown = false;
    uint32 slots = 0;
    uint32 cameraBuffers = 0;
    uint32 lightingBuffers = 0;
    uint32 instanceBuffers = 0;
    uint32 descriptorSets = 0;
    uint32 commandBuffers = 0;
    uint32 imageAvailableSemaphores = 0;
    uint32 renderFinishedSemaphores = 0;
    uint32 inFlightFences = 0;
    uint32 timestampQueryPools = 0;
    bool timestampSupported = false;
    bool readback = false;
};

struct LogSwapchainContext {
    bool enabled = false;
    String event;
    String reason;
    uint32 width = 0;
    uint32 height = 0;
    uint32 imageCount = 0;
    String format;
    String presentMode;
    bool readbackSupported = false;
    bool minimized = false;
    bool outOfDate = false;
    bool suboptimal = false;
    bool recreate = false;
};

struct LogSwapchainCapabilitiesContext {
    bool enabled = false;
    String event;
    uint32 minImageCount = 0;
    uint32 maxImageCount = 0;
    uint32 currentWidth = 0;
    uint32 currentHeight = 0;
    uint32 minWidth = 0;
    uint32 minHeight = 0;
    uint32 maxWidth = 0;
    uint32 maxHeight = 0;
    bool transferSrcSupported = false;
    Vector<String> formats;
    Vector<String> presentModes;
    String selectedFormat;
    String selectedPresentMode;
    String extentSource;
    String imageCountReason;
    uint32 selectedImageCount = 0;
};

struct LogEventContext {
    LogFilterContext logFilter;
    LogResourceContext resource;
    LogFrameContext frame;
    LogStatsHudContext statsHud;
    LogVulkanContext vulkan;
    LogValidationContext validation;
    LogDeviceContext device;
    LogMemoryContext memory;
    LogInputContext input;
    LogRenderContext render;
    LogCameraContext camera;
    LogLightContext light;
    LogMaterialContext material;
    LogAnimationContext animation;
    LogScreenshotContext screenshot;
    LogLifecycleContext lifecycle;
    LogPipelineContext pipeline;
    LogFrameGraphContext frameGraph;
    LogRenderGraphContractContext renderGraphContract;
    LogTextureUploadContext textureUpload;
    LogBufferUploadContext bufferUpload;
    LogDescriptorContext descriptor;
    LogOneTimeCommandContext oneTimeCommand;
    LogShaderInterfaceContext shaderInterface;
    LogFrameResourceContext frameResource;
    LogSwapchainContext swapchain;
    LogSwapchainCapabilitiesContext swapchainCapabilities;
};

class Logger {
  public:
    explicit Logger(const std::filesystem::path& path, const LogFilterOptions& filters = {});
    ~Logger();

    void info(const String& message);
    void warn(const String& message);
    void error(const String& message);
    void event(LogSeverity severity, StringView category, StringView message, const LogEventContext& context = {});
    [[nodiscard]] bool accepts(LogSeverity severity, StringView category) const;

  private:
    void write(LogSeverity severity, StringView category, StringView message, const LogEventContext& context);

    std::ofstream file_;
    LogFilterOptions filters_;
    std::chrono::steady_clock::time_point start_;
};

LogSeverity parseLogSeverity(StringView value);
LogFilterOptions logFiltersFromEnvironment();
Logger* activeLogger();
void setActiveLogger(Logger* logger);

} // namespace vksample
