#include "vksample/App.hpp"

#include "vksample/BuildConfig.hpp"
#include "vksample/Log.hpp"
#include "vksample/TriangleImage.hpp"
#include "vksample/VulkanProbe.hpp"
#include "vksample/VulkanRendererUtils.hpp"
#include "vksample/Window.hpp"
#include "vksample/GpuTriangle.hpp"
#include "vksample/generated/RenderGraphContract.hpp"

#include <algorithm>
#include <charconv>
#include <cstdlib>
#include <iterator>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

namespace vksample {

namespace {
int parseNonNegativeInt(StringView text, const char* name) {
    int value = 0;
    const auto* first = text.data();
    const auto* last = text.data() + text.size();
    const auto result = std::from_chars(first, last, value);
    if (result.ec != std::errc{} || result.ptr != last || value < 0) {
        throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorInvalidNonNegativeIntegerPrefix) + name);
    }
    return value;
}

int parsePositiveInt(StringView text, const char* name) {
    int value = 0;
    const auto* first = text.data();
    const auto* last = text.data() + text.size();
    const auto result = std::from_chars(first, last, value);
    if (result.ec != std::errc{} || result.ptr != last || value <= 0) {
        throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorInvalidPositiveIntegerPrefix) + name);
    }
    return value;
}

float32 parseFloat(StringView text, const char* name) {
    String valueText(text);
    char* end = nullptr;
    const float32 value = std::strtof(valueText.c_str(), &end);
    if (!end || *end != '\0') {
        throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorInvalidFloatPrefix) + name);
    }
    return value;
}

void parseVec3(StringView text, const char* name, float32 out[3]) {
    const size_t firstComma = text.find(',');
    const size_t secondComma = firstComma == StringView::npos ? StringView::npos : text.find(',', firstComma + 1);
    if (firstComma == StringView::npos || secondComma == StringView::npos || text.find(',', secondComma + 1) != StringView::npos) {
        throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorInvalidVectorPrefix) + name +
                                 runtime_config::kDiagnosticAppErrorInvalidVectorExpectedSuffix);
    }
    out[0] = parseFloat(text.substr(0, firstComma), name);
    out[1] = parseFloat(text.substr(firstComma + 1, secondComma - firstComma - 1), name);
    out[2] = parseFloat(text.substr(secondComma + 1), name);
}

Vector<String> parseCommaList(StringView text) {
    Vector<String> values;
    size_t start = 0;
    while (start < text.size()) {
        const size_t comma = text.find(',', start);
        const size_t end = comma == StringView::npos ? text.size() : comma;
        String value(text.substr(start, end - start));
        const size_t first = value.find_first_not_of(" \t\r\n");
        const size_t last = value.find_last_not_of(" \t\r\n");
        if (first != String::npos) {
            values.push_back(value.substr(first, last - first + 1));
        }
        if (comma == StringView::npos) {
            break;
        }
        start = comma + 1;
    }
    return values;
}

String logSeverityName(LogSeverity severity) {
    switch (severity) {
    case LogSeverity::Trace:
        return "Trace";
    case LogSeverity::Debug:
        return "Debug";
    case LogSeverity::Info:
        return "Info";
    case LogSeverity::Warn:
        return "Warn";
    case LogSeverity::Error:
        return "Error";
    case LogSeverity::Fatal:
        return "Fatal";
    }
    return "Info";
}

LogEventContext logFilterContext(const LogFilterOptions& filters) {
    LogEventContext context;
    context.logFilter.enabled = true;
    context.logFilter.includeCategories = filters.includeCategories;
    context.logFilter.excludeCategories = filters.excludeCategories;
    context.logFilter.minSeverity = logSeverityName(filters.minSeverity);
    return context;
}

bool containsValue(const char* const* values, size_t count, const String& value) {
    for (size_t index = 0; index < count; ++index) {
        if (value == values[index]) {
            return true;
        }
    }
    return false;
}

bool containsViewPreset(const String& value) {
    for (const auto& preset : runtime_config::kViewPresets) {
        if (value == preset.name) {
            return true;
        }
    }
    return false;
}

bool stringVectorHas(const Vector<String>& values, const String& expected) {
    for (const String& value : values) {
        if (value == expected) {
            return true;
        }
    }
    return false;
}

bool boolVectorHasOnly(const Vector<bool>& values, bool expected) {
    for (const bool value : values) {
        if (value != expected) {
            return false;
        }
    }
    return true;
}

bool unsignedVectorHasOnly(const Vector<uint32>& values, uint32 expected) {
    for (const uint32 value : values) {
        if (value != expected) {
            return false;
        }
    }
    return true;
}

LogEventContext renderGraphContractLogContext() {
    namespace contract = vksample::generated::render_graph;
    LogEventContext context;
    context.renderGraphContract.enabled = true;
    context.renderGraphContract.packageVersion = contract::kContractPackageVersion;
    context.renderGraphContract.packageHash = contract::kContractPackageHash;
    context.renderGraphContract.packagePath = contract::kContractPackagePath;
    context.renderGraphContract.graphId = contract::kBootstrapGraphId;
    context.renderGraphContract.graphSource = contract::kBootstrapGraphSource;
    context.renderGraphContract.graphHash = contract::kBootstrapGraphHash;
    context.renderGraphContract.stateTraceHash = contract::kBootstrapStateTraceHash;
    context.renderGraphContract.backendBarriersHash = contract::kBootstrapBackendBarriersHash;
    context.renderGraphContract.queueScheduleHash = contract::kBootstrapQueueScheduleHash;
    context.renderGraphContract.queueCount = contract::kBootstrapQueueCount;
    context.renderGraphContract.resourceCount = contract::kBootstrapResourceCount;
    context.renderGraphContract.passCount = contract::kBootstrapPassCount;
    context.renderGraphContract.scheduleEntryCount = contract::kBootstrapScheduleEntryCount;
    for (const char* queueId : contract::kBootstrapQueueIds) {
        context.renderGraphContract.queueIds.push_back(queueId);
    }
    for (const char* resourceId : contract::kBootstrapResourceIds) {
        context.renderGraphContract.resourceIds.push_back(resourceId);
    }
    for (const char* passId : contract::kBootstrapPassIds) {
        context.renderGraphContract.passIds.push_back(passId);
    }
    for (int index = 0; index < contract::kBootstrapScheduleEntryCount; ++index) {
        const contract::ScheduleEntry entry = contract::scheduleEntryAt(index);
        context.renderGraphContract.schedulePassIds.push_back(String(contract::passId(entry.pass)));
        context.renderGraphContract.scheduleQueueIds.push_back(String(contract::queueId(entry.queue)));
        context.renderGraphContract.scheduleFallbackQueueIds.push_back(
            entry.hasFallbackQueue ? String(contract::queueId(entry.fallbackQueue)) : String());
        if (entry.asyncCandidate) {
            context.renderGraphContract.scheduleAsyncCandidatePassIds.push_back(String(contract::passId(entry.pass)));
        }
    }
    const AsyncSchedulerPlan asyncSchedulerPlan = makeBootstrapAsyncSchedulerPlan();
    for (uint32 index = 0; index < asyncSchedulerPlan.entryCount; ++index) {
        const AsyncSchedulerPlanEntry entry = asyncSchedulerPlan.entries[index];
        context.renderGraphContract.asyncSchedulerPlanPassIds.push_back(String(contract::passId(entry.pass)));
        context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.push_back(String(contract::queueId(entry.requestedQueue)));
        context.renderGraphContract.asyncSchedulerPlanExecutionQueueIds.push_back(String(contract::queueId(entry.executionQueue)));
        context.renderGraphContract.asyncSchedulerPlanModes.push_back(String(contract::asyncDefaultModeForPass(entry.pass)));
        context.renderGraphContract.asyncSchedulerPlanFallbackReasons.push_back(String(contract::asyncDefaultReasonForPass(entry.pass)));
        context.renderGraphContract.asyncSchedulerPlanActivationAllowed.push_back(entry.activationPreflightAllowed);
        context.renderGraphContract.asyncSchedulerPlanActivationDecisions.push_back(String(entry.activationPreflightDecision));
        context.renderGraphContract.asyncSchedulerPlanActivationReasons.push_back(String(entry.activationPreflightReason));
    }
    context.renderGraphContract.asyncSchedulerPlanAnyAsyncEnabled = asyncSchedulerPlan.anyAsyncEnabled;
    context.renderGraphContract.asyncSchedulerPlanSingleQueueFallback = asyncSchedulerPlan.singleQueueFallback;
    for (int index = 0; index < contract::kBootstrapAsyncBackendAdapterPlanEntryCount; ++index) {
        const contract::AsyncBackendAdapterPlanEntry entry = contract::asyncBackendAdapterPlanEntryAt(index);
        const int backendIndex = contract::backendIndex(entry.backend);
        context.renderGraphContract.asyncBackendAdapterBackendIds.push_back(String(contract::backendId(entry.backend)));
        context.renderGraphContract.asyncBackendAdapterAdapterIds.push_back(
            backendIndex >= 0 && backendIndex < contract::kBootstrapAsyncBackendAdapterCount
                ? String(contract::kBootstrapAsyncBackendAdapterIds[backendIndex])
                : String());
        context.renderGraphContract.asyncBackendAdapterPassIds.push_back(String(contract::passId(entry.pass)));
        context.renderGraphContract.asyncBackendAdapterRequestedQueueIds.push_back(String(contract::queueId(entry.requestedQueue)));
        context.renderGraphContract.asyncBackendAdapterExecutionQueueIds.push_back(String(contract::queueId(entry.executionQueue)));
        context.renderGraphContract.asyncBackendAdapterFallbackQueueIds.push_back(String(contract::queueId(entry.fallbackQueue)));
        context.renderGraphContract.asyncBackendAdapterModes.push_back(
            backendIndex >= 0 && backendIndex < contract::kBootstrapAsyncBackendAdapterCount
                ? String(contract::kBootstrapAsyncBackendAdapterModes[backendIndex])
                : String());
        context.renderGraphContract.asyncBackendAdapterCapabilities.push_back(
            backendIndex >= 0 && backendIndex < contract::kBootstrapAsyncBackendAdapterCount
                ? String(contract::kBootstrapAsyncBackendAdapterCapabilities[backendIndex])
                : String());
        context.renderGraphContract.asyncBackendAdapterAsyncEnabled.push_back(entry.asyncEnabled);
        context.renderGraphContract.asyncBackendAdapterSharedPlanCompatible.push_back(entry.sharedPlanCompatible);
        context.renderGraphContract.asyncBackendAdapterFallbackCompatible.push_back(entry.fallbackCompatible);
    }
    context.renderGraphContract.asyncBackendActivationMatrixPath = contract::kBootstrapAsyncBackendActivationMatrixPath;
    context.renderGraphContract.asyncBackendActivationMatrixStatus = contract::kBootstrapAsyncBackendActivationMatrixStatus;
    context.renderGraphContract.asyncBackendActivationMatrixGlobalActivationAllowed =
        contract::kBootstrapAsyncBackendActivationMatrixGlobalActivationAllowed;
    for (int index = 0; index < contract::kBootstrapAsyncBackendActivationMatrixRowCount; ++index) {
        const contract::AsyncBackendActivationMatrixRow row = contract::asyncBackendActivationMatrixRowAt(index);
        context.renderGraphContract.asyncBackendActivationMatrixBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncBackendActivationMatrixAdapterIds.push_back(String(row.adapter));
        context.renderGraphContract.asyncBackendActivationMatrixPassIds.push_back(String(contract::passId(row.pass)));
        context.renderGraphContract.asyncBackendActivationMatrixRequestedQueueIds.push_back(String(contract::queueId(row.requestedQueue)));
        context.renderGraphContract.asyncBackendActivationMatrixExecutionQueueIds.push_back(String(contract::queueId(row.executionQueue)));
        context.renderGraphContract.asyncBackendActivationMatrixFallbackQueueIds.push_back(String(contract::queueId(row.fallbackQueue)));
        context.renderGraphContract.asyncBackendActivationMatrixAdapterModes.push_back(String(row.adapterMode));
        context.renderGraphContract.asyncBackendActivationMatrixDecisions.push_back(String(row.activationDecision));
        context.renderGraphContract.asyncBackendActivationMatrixAllowed.push_back(row.activationAllowed);
        context.renderGraphContract.asyncBackendActivationMatrixEffectiveModes.push_back(String(row.effectiveSchedulerMode));
        context.renderGraphContract.asyncBackendActivationMatrixEffectiveAsyncEnabled.push_back(row.effectiveAsyncEnabled);
        context.renderGraphContract.asyncBackendActivationMatrixFallbackCompatible.push_back(row.fallbackCompatible);
        context.renderGraphContract.asyncBackendActivationMatrixDenialReasonCounts.push_back(static_cast<uint32>(row.denialReasonCount));
    }
    context.renderGraphContract.asyncDeviceTruthTablePath = contract::kBootstrapAsyncDeviceTruthTablePath;
    context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCount = contract::kBootstrapAsyncDeviceTruthTableMeasuredDeviceCount;
    context.renderGraphContract.asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault =
        contract::kBootstrapAsyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault;
    context.renderGraphContract.asyncDeviceTruthTableAllowUnknownDevices = contract::kBootstrapAsyncDeviceTruthTableAllowUnknownDevices;
    context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceMode = contract::kBootstrapAsyncDeviceTruthTableUnknownDeviceMode;
    context.renderGraphContract.asyncDeviceTruthTableBackendAsyncExecutionEnabled =
        contract::kBootstrapAsyncDeviceTruthTableBackendAsyncExecutionEnabled;
    context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowed = contract::kBootstrapAsyncDeviceTruthTableAsyncDefaultAllowed;
    for (const char* evidence : contract::kBootstrapAsyncDeviceTruthTableRequiredEvidence) {
        context.renderGraphContract.asyncDeviceTruthTableRequiredEvidence.push_back(evidence);
    }
    for (int index = 0; index < contract::kBootstrapAsyncDeviceTruthTableBackendRowCount; ++index) {
        const contract::AsyncDeviceTruthTableBackendRow row = contract::asyncDeviceTruthTableBackendRowAt(index);
        context.renderGraphContract.asyncDeviceTruthTableBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncDeviceTruthTableAsyncCapabilities.push_back(String(row.asyncCapability));
        context.renderGraphContract.asyncDeviceTruthTableAdapterIds.push_back(String(row.adapter));
        context.renderGraphContract.asyncDeviceTruthTableRequired.push_back(row.truthTableRequired);
        context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCounts.push_back(static_cast<uint32>(row.measuredDeviceCount));
        context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceModes.push_back(String(row.unknownDeviceMode));
        context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowedByBackend.push_back(row.asyncDefaultAllowed);
        context.renderGraphContract.asyncDeviceTruthTableFallbackCompatible.push_back(row.fallbackCompatible);
    }
    context.renderGraphContract.asyncDeviceIdentityCapturePath = contract::kBootstrapAsyncDeviceIdentityCapturePath;
    context.renderGraphContract.asyncDeviceIdentityCaptureDryRunOnly = contract::kBootstrapAsyncDeviceIdentityCaptureDryRunOnly;
    context.renderGraphContract.asyncDeviceIdentityCaptureAllowUnknownDevices =
        contract::kBootstrapAsyncDeviceIdentityCaptureAllowUnknownDevices;
    context.renderGraphContract.asyncDeviceIdentityCaptureUnknownDeviceMode =
        contract::kBootstrapAsyncDeviceIdentityCaptureUnknownDeviceMode;
    context.renderGraphContract.asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled =
        contract::kBootstrapAsyncDeviceIdentityCaptureBackendAsyncExecutionEnabled;
    context.renderGraphContract.asyncDeviceIdentityCaptureWritesTruthTableRows =
        contract::kBootstrapAsyncDeviceIdentityCaptureWritesTruthTableRows;
    context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowed =
        contract::kBootstrapAsyncDeviceIdentityCaptureAsyncDefaultAllowed;
    context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReadyCount =
        contract::kBootstrapAsyncDeviceIdentityCaptureOutputRowReadyCount;
    for (const char* evidence : contract::kBootstrapAsyncDeviceIdentityCaptureRequiredEvidence) {
        context.renderGraphContract.asyncDeviceIdentityCaptureRequiredEvidence.push_back(evidence);
    }
    for (const char* evidence : contract::kBootstrapAsyncDeviceIdentityCaptureCapturedEvidence) {
        context.renderGraphContract.asyncDeviceIdentityCaptureCapturedEvidence.push_back(evidence);
    }
    for (const char* evidence : contract::kBootstrapAsyncDeviceIdentityCaptureDeferredEvidence) {
        context.renderGraphContract.asyncDeviceIdentityCaptureDeferredEvidence.push_back(evidence);
    }
    for (int index = 0; index < contract::kBootstrapAsyncDeviceIdentityCaptureBackendRowCount; ++index) {
        const contract::AsyncDeviceIdentityCaptureBackendRow row = contract::asyncDeviceIdentityCaptureBackendRowAt(index);
        context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncDeviceIdentityCaptureModes.push_back(String(row.captureMode));
        context.renderGraphContract.asyncDeviceIdentityCaptureDeviceIdentitySources.push_back(String(row.deviceIdentitySource));
        context.renderGraphContract.asyncDeviceIdentityCaptureDriverVersionSources.push_back(String(row.driverVersionSource));
        context.renderGraphContract.asyncDeviceIdentityCaptureQueueTopologySources.push_back(String(row.queueFamilyTopologySource));
        context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReady.push_back(row.outputRowReady);
        context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend.push_back(row.asyncDefaultAllowed);
    }
    context.renderGraphContract.asyncTimingEvidenceCapturePath = contract::kBootstrapAsyncTimingEvidenceCapturePath;
    context.renderGraphContract.asyncTimingEvidenceCaptureDryRunOnly = contract::kBootstrapAsyncTimingEvidenceCaptureDryRunOnly;
    context.renderGraphContract.asyncTimingEvidenceCaptureAllowUnknownDevices =
        contract::kBootstrapAsyncTimingEvidenceCaptureAllowUnknownDevices;
    context.renderGraphContract.asyncTimingEvidenceCaptureUnknownDeviceMode =
        contract::kBootstrapAsyncTimingEvidenceCaptureUnknownDeviceMode;
    context.renderGraphContract.asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled =
        contract::kBootstrapAsyncTimingEvidenceCaptureBackendAsyncExecutionEnabled;
    context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementExecutionEnabled =
        contract::kBootstrapAsyncTimingEvidenceCaptureMeasurementExecutionEnabled;
    context.renderGraphContract.asyncTimingEvidenceCaptureWritesTruthTableRows =
        contract::kBootstrapAsyncTimingEvidenceCaptureWritesTruthTableRows;
    context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowed =
        contract::kBootstrapAsyncTimingEvidenceCaptureAsyncDefaultAllowed;
    context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReadyCount =
        contract::kBootstrapAsyncTimingEvidenceCaptureMeasurementOutputReadyCount;
    context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReadyCount =
        contract::kBootstrapAsyncTimingEvidenceCaptureOutputRowReadyCount;
    for (const char* evidence : contract::kBootstrapAsyncTimingEvidenceCaptureRequiredEvidence) {
        context.renderGraphContract.asyncTimingEvidenceCaptureRequiredEvidence.push_back(evidence);
    }
    for (const char* evidence : contract::kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidence) {
        context.renderGraphContract.asyncTimingEvidenceCapturePrerequisiteEvidence.push_back(evidence);
    }
    for (const char* evidence : contract::kBootstrapAsyncTimingEvidenceCaptureCapturedEvidence) {
        context.renderGraphContract.asyncTimingEvidenceCaptureCapturedEvidence.push_back(evidence);
    }
    for (int index = 0; index < contract::kBootstrapAsyncTimingEvidenceCaptureBackendRowCount; ++index) {
        const contract::AsyncTimingEvidenceCaptureBackendRow row = contract::asyncTimingEvidenceCaptureBackendRowAt(index);
        context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncTimingEvidenceCaptureModes.push_back(String(row.captureMode));
        context.renderGraphContract.asyncTimingEvidenceCaptureGpuTimingSources.push_back(String(row.gpuTimingSource));
        context.renderGraphContract.asyncTimingEvidenceCaptureCpuTimingSources.push_back(String(row.cpuTimingSource));
        context.renderGraphContract.asyncTimingEvidenceCaptureRegressionWindowSources.push_back(String(row.regressionWindowSource));
        context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReady.push_back(row.measurementOutputReady);
        context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReady.push_back(row.outputRowReady);
        context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend.push_back(row.asyncDefaultAllowed);
    }
    context.renderGraphContract.asyncTimingSampleExportContractPath = contract::kBootstrapAsyncTimingSampleExportContractPath;
    context.renderGraphContract.asyncTimingSampleExportDryRunOnly = contract::kBootstrapAsyncTimingSampleExportDryRunOnly;
    context.renderGraphContract.asyncTimingSampleExportRuntimeWritesEnabled =
        contract::kBootstrapAsyncTimingSampleExportRuntimeWritesEnabled;
    context.renderGraphContract.asyncTimingSampleExportMeasurementExecutionEnabled =
        contract::kBootstrapAsyncTimingSampleExportMeasurementExecutionEnabled;
    context.renderGraphContract.asyncTimingSampleExportWritesTruthTableRows =
        contract::kBootstrapAsyncTimingSampleExportWritesTruthTableRows;
    context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowed = contract::kBootstrapAsyncTimingSampleExportAsyncDefaultAllowed;
    context.renderGraphContract.asyncTimingSampleExportAllowUnknownDevices = contract::kBootstrapAsyncTimingSampleExportAllowUnknownDevices;
    context.renderGraphContract.asyncTimingSampleExportUnknownDeviceMode = contract::kBootstrapAsyncTimingSampleExportUnknownDeviceMode;
    context.renderGraphContract.asyncTimingSampleExportRoot = contract::kBootstrapAsyncTimingSampleExportRoot;
    context.renderGraphContract.asyncTimingSampleExportSampleFilePattern = contract::kBootstrapAsyncTimingSampleExportSampleFilePattern;
    context.renderGraphContract.asyncTimingSampleExportManifestFile = contract::kBootstrapAsyncTimingSampleExportManifestFile;
    context.renderGraphContract.asyncTimingSampleExportSchema = contract::kBootstrapAsyncTimingSampleExportSchema;
    context.renderGraphContract.asyncTimingSampleExportManifestFilesRepoRelative =
        contract::kBootstrapAsyncTimingSampleExportManifestFilesRepoRelative;
    context.renderGraphContract.asyncTimingSampleExportManifestFilesMatchPattern =
        contract::kBootstrapAsyncTimingSampleExportManifestFilesMatchPattern;
    context.renderGraphContract.asyncTimingSampleExportManifestFilesValidateAgainstSchema =
        contract::kBootstrapAsyncTimingSampleExportManifestFilesValidateAgainstSchema;
    for (const char* field : contract::kBootstrapAsyncTimingSampleExportManifestRequiredFields) {
        context.renderGraphContract.asyncTimingSampleExportManifestRequiredFields.push_back(field);
    }
    for (int index = 0; index < contract::kBootstrapAsyncTimingSampleExportBackendRowCount; ++index) {
        const contract::AsyncTimingSampleExportBackendRow row = contract::asyncTimingSampleExportBackendRowAt(index);
        context.renderGraphContract.asyncTimingSampleExportBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncTimingSampleExportRuntimeReady.push_back(row.runtimeExportReady);
        context.renderGraphContract.asyncTimingSampleExportSampleOutputReady.push_back(row.sampleOutputReady);
        context.renderGraphContract.asyncTimingSampleExportManifestOutputReady.push_back(row.manifestOutputReady);
        context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowedByBackend.push_back(row.asyncDefaultAllowed);
        const contract::AsyncTimingSampleExportWriteRequest request{row.backend, true, true, true, true};
        context.renderGraphContract.asyncTimingSampleExportWriteGuardBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncTimingSampleExportWriteGuardManifestValidated.push_back(request.manifestValidated);
        context.renderGraphContract.asyncTimingSampleExportWriteGuardPathMatchesManifest.push_back(request.samplePathMatchesManifest);
        context.renderGraphContract.asyncTimingSampleExportWriteGuardSamplePayloadValidated.push_back(request.samplePayloadValidated);
        context.renderGraphContract.asyncTimingSampleExportWriteGuardExplicitApproval.push_back(request.explicitWriteApproval);
        context.renderGraphContract.asyncTimingSampleExportWriteGuardAllowed.push_back(
            contract::asyncTimingSampleExportWriteAllowed(request));
    }
    context.renderGraphContract.asyncMeasurementIngestionContractPath = contract::kBootstrapAsyncMeasurementIngestionContractPath;
    context.renderGraphContract.asyncMeasurementIngestionDryRunOnly = contract::kBootstrapAsyncMeasurementIngestionDryRunOnly;
    context.renderGraphContract.asyncMeasurementIngestionRuntimeWritesEnabled =
        contract::kBootstrapAsyncMeasurementIngestionRuntimeWritesEnabled;
    context.renderGraphContract.asyncMeasurementIngestionMeasurementExecutionEnabled =
        contract::kBootstrapAsyncMeasurementIngestionMeasurementExecutionEnabled;
    context.renderGraphContract.asyncMeasurementIngestionWritesTruthTableRows =
        contract::kBootstrapAsyncMeasurementIngestionWritesTruthTableRows;
    context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowed =
        contract::kBootstrapAsyncMeasurementIngestionAsyncDefaultAllowed;
    context.renderGraphContract.asyncMeasurementIngestionAllowUnknownDevices =
        contract::kBootstrapAsyncMeasurementIngestionAllowUnknownDevices;
    context.renderGraphContract.asyncMeasurementIngestionUnknownDeviceMode = contract::kBootstrapAsyncMeasurementIngestionUnknownDeviceMode;
    context.renderGraphContract.asyncMeasurementIngestionTimingSampleManifest =
        contract::kBootstrapAsyncMeasurementIngestionTimingSampleManifest;
    context.renderGraphContract.asyncMeasurementIngestionTimingSampleSchema =
        contract::kBootstrapAsyncMeasurementIngestionTimingSampleSchema;
    context.renderGraphContract.asyncMeasurementIngestionSourceTruthTable = contract::kBootstrapAsyncMeasurementIngestionSourceTruthTable;
    context.renderGraphContract.asyncMeasurementIngestionTruthTableSchema = contract::kBootstrapAsyncMeasurementIngestionTruthTableSchema;
    context.renderGraphContract.asyncMeasurementIngestionStagedMeasurementRoot =
        contract::kBootstrapAsyncMeasurementIngestionStagedMeasurementRoot;
    context.renderGraphContract.asyncMeasurementIngestionCandidateTruthTablePatch =
        contract::kBootstrapAsyncMeasurementIngestionCandidateTruthTablePatch;
    context.renderGraphContract.asyncMeasurementIngestionReport = contract::kBootstrapAsyncMeasurementIngestionReport;
    context.renderGraphContract.asyncMeasurementIngestionReadyCount =
        static_cast<uint32>(contract::kBootstrapAsyncMeasurementIngestionReadyCount);
    context.renderGraphContract.asyncMeasurementIngestionRowsAcceptedCount =
        static_cast<uint32>(contract::kBootstrapAsyncMeasurementIngestionRowsAcceptedCount);
    context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReadyCount =
        static_cast<uint32>(contract::kBootstrapAsyncMeasurementIngestionTruthTablePatchReadyCount);
    for (const char* gate : contract::kBootstrapAsyncMeasurementIngestionRequiredValidationGates) {
        context.renderGraphContract.asyncMeasurementIngestionRequiredValidationGates.push_back(gate);
    }
    for (int index = 0; index < contract::kBootstrapAsyncMeasurementIngestionBackendRowCount; ++index) {
        const contract::AsyncMeasurementIngestionBackendRow row = contract::asyncMeasurementIngestionBackendRowAt(index);
        context.renderGraphContract.asyncMeasurementIngestionBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncMeasurementIngestionManifestSampleFilePresent.push_back(row.manifestSampleFilePresent);
        context.renderGraphContract.asyncMeasurementIngestionTimingSamplePresent.push_back(row.timingSamplePresent);
        context.renderGraphContract.asyncMeasurementIngestionTruthTableRequired.push_back(row.truthTableRequired);
        context.renderGraphContract.asyncMeasurementIngestionReady.push_back(row.ingestionReady);
        context.renderGraphContract.asyncMeasurementIngestionRowsAccepted.push_back(row.measurementRowsAccepted);
        context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReady.push_back(row.truthTablePatchReady);
        context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowedByBackend.push_back(row.asyncDefaultAllowed);
        const contract::AsyncMeasurementIngestionWriteRequest request{row.backend, true, true, true, true};
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardManifestValidated.push_back(request.manifestValidated);
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardSamplesValidated.push_back(request.samplesValidated);
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardTruthTablePatchValidated.push_back(request.truthTablePatchValidated);
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardExplicitApproval.push_back(request.explicitWriteApproval);
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardAllowed.push_back(
            contract::asyncMeasurementIngestionWriteAllowed(request));
    }
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPath =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestPath;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestMode =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestMode;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthority =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestAuthority;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKind =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestKind;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTable =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTable;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256 =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestSourceTruthTableSha256;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecision =
        contract::kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision;
    context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount =
        static_cast<uint32>(contract::kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount);
    for (int index = 0; index < contract::kBootstrapAsyncMeasurementIngestionArtifactManifestArtifactCount; ++index) {
        const contract::AsyncMeasurementIngestionArtifactManifestRow row = contract::asyncMeasurementIngestionArtifactManifestRowAt(index);
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKinds.push_back(String(row.kind));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPaths.push_back(String(row.path));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSha256s.push_back(String(row.sha256));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSchemas.push_back(String(row.schema));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTables.push_back(String(row.sourceTruthTable));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s.push_back(
            String(row.sourceTruthTableSha256));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthorities.push_back(String(row.authority));
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecisions.push_back(String(row.writeDecision));
    }
    context.renderGraphContract.asyncReadinessSummaryPath = contract::kBootstrapAsyncReadinessSummaryPath;
    context.renderGraphContract.asyncReadinessSummaryStatus = contract::kBootstrapAsyncReadinessSummaryStatus;
    for (int index = 0; index < contract::kBootstrapAsyncReadinessSummaryBackendRowCount; ++index) {
        const contract::AsyncReadinessSummaryBackendRow row = contract::asyncReadinessSummaryBackendRowAt(index);
        context.renderGraphContract.asyncReadinessSummaryBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncReadinessSummarySchedulerModes.push_back(String(row.schedulerMode));
        context.renderGraphContract.asyncReadinessSummaryExecutionQueueIds.push_back(String(contract::queueId(row.executionQueue)));
        context.renderGraphContract.asyncReadinessSummaryTruthTableMeasuredDeviceCounts.push_back(
            static_cast<uint32>(row.truthTableMeasuredDeviceCount));
        context.renderGraphContract.asyncReadinessSummaryIdentityOutputRowReady.push_back(row.identityOutputRowReady);
        context.renderGraphContract.asyncReadinessSummaryTimingMeasurementOutputReady.push_back(row.timingMeasurementOutputReady);
        context.renderGraphContract.asyncReadinessSummaryTimingOutputRowReady.push_back(row.timingOutputRowReady);
        context.renderGraphContract.asyncReadinessSummarySampleOutputReady.push_back(row.sampleOutputReady);
        context.renderGraphContract.asyncReadinessSummaryManifestOutputReady.push_back(row.manifestOutputReady);
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestPresent.push_back(row.ingestionArtifactManifestPresent);
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestArtifactCounts.push_back(
            static_cast<uint32>(row.ingestionArtifactManifestArtifactCount));
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable.push_back(
            row.ingestionArtifactManifestSharesSourceTruthTable);
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed.push_back(
            row.ingestionArtifactManifestTruthTableMutationAllowed);
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestWriteDecisions.push_back(
            String(row.ingestionArtifactManifestWriteDecision));
        context.renderGraphContract.asyncReadinessSummaryWriteGuardAllowed.push_back(row.writeGuardAllowed);
        context.renderGraphContract.asyncReadinessSummaryAsyncDefaultAllowed.push_back(row.asyncDefaultAllowed);
    }
    context.renderGraphContract.asyncSchedulerActivationPreflightPath = contract::kBootstrapAsyncSchedulerActivationPreflightPath;
    context.renderGraphContract.asyncSchedulerActivationPreflightStatus = contract::kBootstrapAsyncSchedulerActivationPreflightStatus;
    context.renderGraphContract.asyncSchedulerActivationAllowed = contract::kBootstrapAsyncSchedulerActivationAllowed;
    context.renderGraphContract.asyncSchedulerActivationDecision = contract::kBootstrapAsyncSchedulerActivationDecision;
    context.renderGraphContract.asyncSchedulerActivationReason = contract::kBootstrapAsyncSchedulerActivationReason;
    for (int index = 0; index < contract::kBootstrapAsyncSchedulerActivationPreflightBackendRowCount; ++index) {
        const contract::AsyncSchedulerActivationPreflightBackendRow row = contract::asyncSchedulerActivationPreflightBackendRowAt(index);
        context.renderGraphContract.asyncSchedulerActivationBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncSchedulerActivationReadinessStatuses.push_back(String(row.readinessStatus));
        context.renderGraphContract.asyncSchedulerActivationSchedulerModes.push_back(String(row.schedulerMode));
        context.renderGraphContract.asyncSchedulerActivationExecutionQueueIds.push_back(String(contract::queueId(row.executionQueue)));
        context.renderGraphContract.asyncSchedulerActivationReadinessBlocked.push_back(row.readinessBlocked);
        context.renderGraphContract.asyncSchedulerActivationManifestProvenanceReady.push_back(row.manifestProvenanceReady);
        context.renderGraphContract.asyncSchedulerActivationWriteGuardAllowed.push_back(row.writeGuardAllowed);
        context.renderGraphContract.asyncSchedulerActivationAsyncDefaultAllowed.push_back(row.asyncDefaultAllowed);
        context.renderGraphContract.asyncSchedulerActivationAllowedByBackend.push_back(row.asyncSchedulerActivationAllowed);
        context.renderGraphContract.asyncSchedulerActivationDecisions.push_back(String(row.decision));
        context.renderGraphContract.asyncSchedulerActivationDenialReasonCounts.push_back(static_cast<uint32>(row.denialReasonCount));
    }
    context.renderGraphContract.asyncSchedulerCoreContractPath = contract::kBootstrapAsyncSchedulerCoreContractPath;
    context.renderGraphContract.asyncSchedulerCoreStatus = contract::kBootstrapAsyncSchedulerCoreStatus;
    context.renderGraphContract.asyncSchedulerCoreSourceContract = contract::kBootstrapAsyncSchedulerCoreSourceContract;
    context.renderGraphContract.asyncSchedulerCoreSharedDefinitionRequired = contract::kBootstrapAsyncSchedulerCoreSharedDefinitionRequired;
    context.renderGraphContract.asyncSchedulerCoreRuntimeActivationDefault = contract::kBootstrapAsyncSchedulerCoreRuntimeActivationDefault;
    context.renderGraphContract.asyncSchedulerCoreFallbackExecutionRequired =
        contract::kBootstrapAsyncSchedulerCoreFallbackExecutionRequired;
    context.renderGraphContract.asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync =
        contract::kBootstrapAsyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync;
    context.renderGraphContract.asyncSchedulerCoreUnknownDeviceMode = contract::kBootstrapAsyncSchedulerCoreUnknownDeviceMode;
    context.renderGraphContract.asyncSchedulerCoreTruthTableRequired = contract::kBootstrapAsyncSchedulerCoreTruthTableRequired;
    context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionEnabled =
        contract::kBootstrapAsyncSchedulerCoreBackendAsyncExecutionEnabled;
    for (const char* backend : contract::kBootstrapAsyncSchedulerCoreRequiredBackends) {
        context.renderGraphContract.asyncSchedulerCoreRequiredBackends.push_back(backend);
    }
    for (int index = 0; index < contract::kBootstrapAsyncSchedulerCoreStageCount; ++index) {
        context.renderGraphContract.asyncSchedulerCoreStageIds.push_back(String(contract::kBootstrapAsyncSchedulerCoreStageIds[index]));
        context.renderGraphContract.asyncSchedulerCoreStageOwners.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreStageOwners[index]));
        context.renderGraphContract.asyncSchedulerCoreStageRequiredArtifacts.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreStageRequiredArtifacts[index]));
        context.renderGraphContract.asyncSchedulerCoreStageActivationBlockers.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreStageActivationBlockers[index]));
        context.renderGraphContract.asyncSchedulerCoreStageArtifactPresent.push_back(
            contract::kBootstrapAsyncSchedulerCoreStageArtifactPresent[index]);
    }
    for (int index = 0; index < contract::kBootstrapAsyncSchedulerCoreBackendRowCount; ++index) {
        const contract::AsyncSchedulerCoreBackendRow row = contract::asyncSchedulerCoreBackendRowAt(index);
        context.renderGraphContract.asyncSchedulerCoreBackendIds.push_back(String(contract::backendId(row.backend)));
        context.renderGraphContract.asyncSchedulerCoreBackendQueueModels.push_back(String(row.queueModel));
        context.renderGraphContract.asyncSchedulerCoreBackendRequiredFallbackQueues.push_back(
            String(contract::queueId(row.requiredFallbackQueue)));
        context.renderGraphContract.asyncSchedulerCoreBackendAdapterExecutionQueues.push_back(
            String(contract::queueId(row.adapterExecutionQueue)));
        context.renderGraphContract.asyncSchedulerCoreBackendPreflightExecutionQueues.push_back(
            String(contract::queueId(row.preflightExecutionQueue)));
        context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionQueues.push_back(
            String(contract::queueId(row.asyncExecutionQueue)));
        context.renderGraphContract.asyncSchedulerCoreBackendReadinessStatuses.push_back(String(row.readinessStatus));
        context.renderGraphContract.asyncSchedulerCoreBackendRuntimeActivationAllowed.push_back(row.runtimeActivationAllowed);
        context.renderGraphContract.asyncSchedulerCoreBackendAsyncDefaultAllowed.push_back(row.asyncDefaultAllowed);
        context.renderGraphContract.asyncSchedulerCoreBackendDecisions.push_back(String(row.decision));
    }
    for (int index = 0; index < contract::kBootstrapAsyncSchedulerCoreCandidateCount; ++index) {
        context.renderGraphContract.asyncSchedulerCoreCandidatePassIds.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreCandidatePassIds[index]));
        context.renderGraphContract.asyncSchedulerCoreCandidateRequestedQueueIds.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreCandidateRequestedQueueIds[index]));
        context.renderGraphContract.asyncSchedulerCoreCandidateFallbackQueueIds.push_back(
            String(contract::kBootstrapAsyncSchedulerCoreCandidateFallbackQueueIds[index]));
        context.renderGraphContract.asyncSchedulerCoreCandidateAcceptanceGateCounts.push_back(
            static_cast<uint32>(contract::kBootstrapAsyncSchedulerCoreCandidateAcceptanceGateCounts[index]));
        context.renderGraphContract.asyncSchedulerCoreCandidateRequiredGatesCovered.push_back(
            contract::kBootstrapAsyncSchedulerCoreCandidateRequiredGatesCovered[index]);
    }
    context.renderGraphContract.asyncActivationTransitionChecklistPath = contract::kBootstrapAsyncActivationTransitionChecklistPath;
    context.renderGraphContract.asyncActivationTransitionChecklistStatus = contract::kBootstrapAsyncActivationTransitionChecklistStatus;
    context.renderGraphContract.asyncActivationTransitionChecklistTransition =
        contract::kBootstrapAsyncActivationTransitionChecklistTransition;
    context.renderGraphContract.asyncActivationTransitionChecklistSourceActivationPreflight =
        contract::kBootstrapAsyncActivationTransitionChecklistSourceActivationPreflight;
    context.renderGraphContract.asyncActivationTransitionChecklistSourceBackendActivationMatrix =
        contract::kBootstrapAsyncActivationTransitionChecklistSourceBackendActivationMatrix;
    for (const char* backend : contract::kBootstrapAsyncActivationTransitionChecklistRequiredBackends) {
        context.renderGraphContract.asyncActivationTransitionChecklistRequiredBackends.push_back(backend);
    }
    for (const char* section : contract::kBootstrapAsyncActivationTransitionChecklistSectionIds) {
        context.renderGraphContract.asyncActivationTransitionChecklistSectionIds.push_back(section);
    }
    for (int index = 0; index < contract::kBootstrapAsyncActivationTransitionChecklistItemCount; ++index) {
        context.renderGraphContract.asyncActivationTransitionChecklistItemIds.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistItemIds[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistItemSectionIds.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistItemSectionIds[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistSurfaces.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistSurfaces[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistFields.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistFields[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistOwnerSurfaces.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistOwnerSurfaces[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistCurrentStates.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistCurrentStates[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistCurrentValues.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistCurrentValues[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistTargetValues.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistTargetValues[index]));
        context.renderGraphContract.asyncActivationTransitionChecklistVerifications.push_back(
            String(contract::kBootstrapAsyncActivationTransitionChecklistVerifications[index]));
    }
    context.renderGraphContract.asyncActivationDependencyGraphPath = contract::kBootstrapAsyncActivationDependencyGraphPath;
    context.renderGraphContract.asyncActivationDependencyGraphStatus = contract::kBootstrapAsyncActivationDependencyGraphStatus;
    context.renderGraphContract.asyncActivationDependencyGraphTransition = contract::kBootstrapAsyncActivationDependencyGraphTransition;
    context.renderGraphContract.asyncActivationDependencyGraphSourceChecklist =
        contract::kBootstrapAsyncActivationDependencyGraphSourceChecklist;
    for (const char* backend : contract::kBootstrapAsyncActivationDependencyGraphRequiredBackends) {
        context.renderGraphContract.asyncActivationDependencyGraphRequiredBackends.push_back(backend);
    }
    for (int index = 0; index < contract::kBootstrapAsyncActivationDependencyGraphNodeCount; ++index) {
        context.renderGraphContract.asyncActivationDependencyGraphNodeIds.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeIds[index]));
        context.renderGraphContract.asyncActivationDependencyGraphNodeKinds.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeKinds[index]));
        context.renderGraphContract.asyncActivationDependencyGraphNodeSurfaces.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeSurfaces[index]));
        context.renderGraphContract.asyncActivationDependencyGraphNodeOwnerSurfaces.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeOwnerSurfaces[index]));
        context.renderGraphContract.asyncActivationDependencyGraphNodeCurrentStates.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeCurrentStates[index]));
        context.renderGraphContract.asyncActivationDependencyGraphNodeTargetStates.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphNodeTargetStates[index]));
    }
    for (int index = 0; index < contract::kBootstrapAsyncActivationDependencyGraphEdgeCount; ++index) {
        context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphEdgeFromIds[index]));
        context.renderGraphContract.asyncActivationDependencyGraphEdgeToIds.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphEdgeToIds[index]));
        context.renderGraphContract.asyncActivationDependencyGraphEdgeRelations.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphEdgeRelations[index]));
        context.renderGraphContract.asyncActivationDependencyGraphEdgeRequiredForOptIn.push_back(
            contract::kBootstrapAsyncActivationDependencyGraphEdgeRequiredForOptIn[index]);
        context.renderGraphContract.asyncActivationDependencyGraphEdgeVerifications.push_back(
            String(contract::kBootstrapAsyncActivationDependencyGraphEdgeVerifications[index]));
    }
    const contract::ScheduleEntry statsSchedule = contract::scheduleEntryForPass(contract::PassHandle::StatsPrepare);
    const contract::AsyncBackendAdapterPlanEntry vulkanStatsAdapter =
        contract::asyncBackendAdapterPlanEntryForBackendAndPass(contract::BackendHandle::Vulkan, contract::PassHandle::StatsPrepare);
    const contract::AsyncBackendAdapterPlanEntry dx12StatsAdapter =
        contract::asyncBackendAdapterPlanEntryForBackendAndPass(contract::BackendHandle::Dx12, contract::PassHandle::StatsPrepare);
    const contract::AsyncBackendAdapterPlanEntry webgpuStatsAdapter =
        contract::asyncBackendAdapterPlanEntryForBackendAndPass(contract::BackendHandle::Webgpu, contract::PassHandle::StatsPrepare);
    const contract::AsyncDeviceTruthTableBackendRow vulkanTruthTableRow =
        contract::asyncDeviceTruthTableBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncDeviceTruthTableBackendRow dx12TruthTableRow =
        contract::asyncDeviceTruthTableBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncDeviceTruthTableBackendRow webgpuTruthTableRow =
        contract::asyncDeviceTruthTableBackendRowForBackend(contract::BackendHandle::Webgpu);
    const contract::AsyncDeviceIdentityCaptureBackendRow vulkanIdentityCaptureRow =
        contract::asyncDeviceIdentityCaptureBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncDeviceIdentityCaptureBackendRow dx12IdentityCaptureRow =
        contract::asyncDeviceIdentityCaptureBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncDeviceIdentityCaptureBackendRow webgpuIdentityCaptureRow =
        contract::asyncDeviceIdentityCaptureBackendRowForBackend(contract::BackendHandle::Webgpu);
    const contract::AsyncTimingEvidenceCaptureBackendRow vulkanTimingCaptureRow =
        contract::asyncTimingEvidenceCaptureBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncTimingEvidenceCaptureBackendRow dx12TimingCaptureRow =
        contract::asyncTimingEvidenceCaptureBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncTimingEvidenceCaptureBackendRow webgpuTimingCaptureRow =
        contract::asyncTimingEvidenceCaptureBackendRowForBackend(contract::BackendHandle::Webgpu);
    const contract::AsyncTimingSampleExportBackendRow vulkanTimingSampleExportRow =
        contract::asyncTimingSampleExportBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncTimingSampleExportBackendRow dx12TimingSampleExportRow =
        contract::asyncTimingSampleExportBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncTimingSampleExportBackendRow webgpuTimingSampleExportRow =
        contract::asyncTimingSampleExportBackendRowForBackend(contract::BackendHandle::Webgpu);
    const contract::AsyncMeasurementIngestionBackendRow vulkanMeasurementIngestionRow =
        contract::asyncMeasurementIngestionBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncMeasurementIngestionBackendRow dx12MeasurementIngestionRow =
        contract::asyncMeasurementIngestionBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncMeasurementIngestionBackendRow webgpuMeasurementIngestionRow =
        contract::asyncMeasurementIngestionBackendRowForBackend(contract::BackendHandle::Webgpu);
    const contract::AsyncReadinessSummaryBackendRow vulkanAsyncReadinessRow =
        contract::asyncReadinessSummaryBackendRowForBackend(contract::BackendHandle::Vulkan);
    const contract::AsyncReadinessSummaryBackendRow dx12AsyncReadinessRow =
        contract::asyncReadinessSummaryBackendRowForBackend(contract::BackendHandle::Dx12);
    const contract::AsyncReadinessSummaryBackendRow webgpuAsyncReadinessRow =
        contract::asyncReadinessSummaryBackendRowForBackend(contract::BackendHandle::Webgpu);
    context.renderGraphContract.selfCheckPassed =
        context.renderGraphContract.queueIds.size() == static_cast<size_t>(contract::kBootstrapQueueCount) &&
        context.renderGraphContract.resourceIds.size() == static_cast<size_t>(contract::kBootstrapResourceCount) &&
        context.renderGraphContract.passIds.size() == static_cast<size_t>(contract::kBootstrapPassCount) &&
        context.renderGraphContract.schedulePassIds.size() == static_cast<size_t>(contract::kBootstrapScheduleEntryCount) &&
        context.renderGraphContract.scheduleQueueIds.size() == context.renderGraphContract.schedulePassIds.size() &&
        context.renderGraphContract.scheduleFallbackQueueIds.size() == context.renderGraphContract.schedulePassIds.size() &&
        context.renderGraphContract.schedulePassIds == context.renderGraphContract.passIds &&
        context.renderGraphContract.asyncSchedulerPlanPassIds == context.renderGraphContract.scheduleAsyncCandidatePassIds &&
        context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerDefaultEntryCount) &&
        context.renderGraphContract.asyncSchedulerPlanExecutionQueueIds.size() ==
            context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() &&
        context.renderGraphContract.asyncSchedulerPlanModes.size() ==
            context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() &&
        context.renderGraphContract.asyncSchedulerPlanActivationAllowed.size() ==
            context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() &&
        context.renderGraphContract.asyncSchedulerPlanActivationDecisions.size() ==
            context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() &&
        context.renderGraphContract.asyncSchedulerPlanActivationReasons.size() ==
            context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds.size() &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerPlanActivationAllowed,
                          contract::kBootstrapAsyncSchedulerActivationAllowed) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerPlanActivationDecisions,
                        contract::kBootstrapAsyncSchedulerActivationDecision) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerPlanActivationReasons,
                        contract::kBootstrapAsyncSchedulerActivationReason) &&
        context.renderGraphContract.asyncSchedulerPlanAnyAsyncEnabled == false &&
        context.renderGraphContract.asyncSchedulerPlanSingleQueueFallback && contract::kBootstrapAsyncBackendAdapterCount == 3 &&
        contract::kBootstrapAsyncBackendAdapterPlanEntryCount == 3 && contract::kBootstrapAsyncBackendAdapterSharedPlanRequired &&
        contract::kBootstrapAsyncBackendAdapterFallbackExecutionRequired && !contract::kBootstrapAsyncBackendAdapterAsyncExecutionEnabled &&
        context.renderGraphContract.asyncBackendAdapterBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncBackendAdapterCount) &&
        context.renderGraphContract.asyncBackendAdapterAdapterIds.size() ==
            context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        context.renderGraphContract.asyncBackendAdapterPassIds.size() == context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        context.renderGraphContract.asyncBackendAdapterRequestedQueueIds.size() ==
            context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        context.renderGraphContract.asyncBackendAdapterExecutionQueueIds.size() ==
            context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        context.renderGraphContract.asyncBackendAdapterFallbackQueueIds.size() ==
            context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        context.renderGraphContract.asyncBackendAdapterModes.size() == context.renderGraphContract.asyncBackendAdapterBackendIds.size() &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendAdapterAsyncEnabled, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendAdapterSharedPlanCompatible, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendAdapterFallbackCompatible, true) &&
        context.renderGraphContract.asyncBackendActivationMatrixPath == contract::kBootstrapAsyncBackendActivationMatrixPath &&
        context.renderGraphContract.asyncBackendActivationMatrixStatus == contract::kBootstrapAsyncBackendActivationMatrixStatus &&
        !context.renderGraphContract.asyncBackendActivationMatrixGlobalActivationAllowed &&
        context.renderGraphContract.asyncBackendActivationMatrixBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncBackendActivationMatrixRowCount) &&
        context.renderGraphContract.asyncBackendActivationMatrixAdapterIds.size() ==
            context.renderGraphContract.asyncBackendActivationMatrixBackendIds.size() &&
        context.renderGraphContract.asyncBackendActivationMatrixPassIds.size() ==
            context.renderGraphContract.asyncBackendActivationMatrixBackendIds.size() &&
        context.renderGraphContract.asyncBackendActivationMatrixExecutionQueueIds.size() ==
            context.renderGraphContract.asyncBackendActivationMatrixBackendIds.size() &&
        context.renderGraphContract.asyncBackendActivationMatrixDenialReasonCounts.size() ==
            context.renderGraphContract.asyncBackendActivationMatrixBackendIds.size() &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendActivationMatrixAllowed, false) &&
        stringVectorHas(context.renderGraphContract.asyncBackendActivationMatrixDecisions,
                        contract::kBootstrapAsyncSchedulerActivationDecision) &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendActivationMatrixEffectiveAsyncEnabled, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncBackendActivationMatrixFallbackCompatible, true) &&
        context.renderGraphContract.asyncDeviceTruthTableRequiredEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceTruthTableRequiredEvidenceCount) &&
        context.renderGraphContract.asyncDeviceTruthTableBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceTruthTableBackendRowCount) &&
        context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCounts.size() ==
            context.renderGraphContract.asyncDeviceTruthTableBackendIds.size() &&
        context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceModes.size() ==
            context.renderGraphContract.asyncDeviceTruthTableBackendIds.size() &&
        context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowedByBackend.size() ==
            context.renderGraphContract.asyncDeviceTruthTableBackendIds.size() &&
        context.renderGraphContract.asyncDeviceTruthTableFallbackCompatible.size() ==
            context.renderGraphContract.asyncDeviceTruthTableBackendIds.size() &&
        context.renderGraphContract.asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault &&
        context.renderGraphContract.asyncDeviceTruthTableAllowUnknownDevices &&
        context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceMode == contract::kBootstrapAsyncDeviceTruthTableUnknownDeviceMode &&
        !context.renderGraphContract.asyncDeviceTruthTableBackendAsyncExecutionEnabled &&
        !context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowed &&
        context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCount == 0 &&
        boolVectorHasOnly(context.renderGraphContract.asyncDeviceTruthTableRequired, true) &&
        unsignedVectorHasOnly(context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCounts, 0) &&
        boolVectorHasOnly(context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowedByBackend, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncDeviceTruthTableFallbackCompatible, true) &&
        context.renderGraphContract.asyncDeviceIdentityCaptureRequiredEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceIdentityCaptureRequiredEvidenceCount) &&
        context.renderGraphContract.asyncDeviceIdentityCaptureCapturedEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceIdentityCaptureCapturedEvidenceCount) &&
        context.renderGraphContract.asyncDeviceIdentityCaptureDeferredEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceIdentityCaptureDeferredEvidenceCount) &&
        context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncDeviceIdentityCaptureBackendRowCount) &&
        context.renderGraphContract.asyncDeviceIdentityCaptureModes.size() ==
            context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds.size() &&
        context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReady.size() ==
            context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds.size() &&
        context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend.size() ==
            context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds.size() &&
        context.renderGraphContract.asyncDeviceIdentityCaptureDryRunOnly &&
        context.renderGraphContract.asyncDeviceIdentityCaptureAllowUnknownDevices &&
        context.renderGraphContract.asyncDeviceIdentityCaptureUnknownDeviceMode ==
            contract::kBootstrapAsyncDeviceIdentityCaptureUnknownDeviceMode &&
        !context.renderGraphContract.asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled &&
        !context.renderGraphContract.asyncDeviceIdentityCaptureWritesTruthTableRows &&
        !context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowed &&
        context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReadyCount == 0 &&
        boolVectorHasOnly(context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend, false) &&
        context.renderGraphContract.asyncTimingEvidenceCaptureRequiredEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingEvidenceCaptureRequiredEvidenceCount) &&
        context.renderGraphContract.asyncTimingEvidenceCapturePrerequisiteEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingEvidenceCapturePrerequisiteEvidenceCount) &&
        context.renderGraphContract.asyncTimingEvidenceCaptureCapturedEvidence.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingEvidenceCaptureCapturedEvidenceCount) &&
        context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingEvidenceCaptureBackendRowCount) &&
        context.renderGraphContract.asyncTimingEvidenceCaptureModes.size() ==
            context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.size() &&
        context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReady.size() ==
            context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.size() &&
        context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReady.size() ==
            context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.size() &&
        context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend.size() ==
            context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds.size() &&
        context.renderGraphContract.asyncTimingEvidenceCaptureDryRunOnly &&
        context.renderGraphContract.asyncTimingEvidenceCaptureAllowUnknownDevices &&
        context.renderGraphContract.asyncTimingEvidenceCaptureUnknownDeviceMode ==
            contract::kBootstrapAsyncTimingEvidenceCaptureUnknownDeviceMode &&
        !context.renderGraphContract.asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled &&
        !context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementExecutionEnabled &&
        !context.renderGraphContract.asyncTimingEvidenceCaptureWritesTruthTableRows &&
        !context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowed &&
        context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReadyCount == 0 &&
        context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReadyCount == 0 &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend, false) &&
        context.renderGraphContract.asyncTimingSampleExportManifestRequiredFields.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingSampleExportManifestRequiredFieldCount) &&
        context.renderGraphContract.asyncTimingSampleExportBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncTimingSampleExportBackendRowCount) &&
        context.renderGraphContract.asyncTimingSampleExportRuntimeReady.size() ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds.size() &&
        context.renderGraphContract.asyncTimingSampleExportSampleOutputReady.size() ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds.size() &&
        context.renderGraphContract.asyncTimingSampleExportManifestOutputReady.size() ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds.size() &&
        context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowedByBackend.size() ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds.size() &&
        context.renderGraphContract.asyncTimingSampleExportWriteGuardBackendIds ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds &&
        context.renderGraphContract.asyncTimingSampleExportWriteGuardAllowed.size() ==
            context.renderGraphContract.asyncTimingSampleExportBackendIds.size() &&
        context.renderGraphContract.asyncTimingSampleExportDryRunOnly &&
        !context.renderGraphContract.asyncTimingSampleExportRuntimeWritesEnabled &&
        !context.renderGraphContract.asyncTimingSampleExportMeasurementExecutionEnabled &&
        !context.renderGraphContract.asyncTimingSampleExportWritesTruthTableRows &&
        !context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowed &&
        context.renderGraphContract.asyncTimingSampleExportAllowUnknownDevices &&
        context.renderGraphContract.asyncTimingSampleExportUnknownDeviceMode ==
            contract::kBootstrapAsyncTimingSampleExportUnknownDeviceMode &&
        context.renderGraphContract.asyncTimingSampleExportRoot == contract::kBootstrapAsyncTimingSampleExportRoot &&
        context.renderGraphContract.asyncTimingSampleExportManifestFile == contract::kBootstrapAsyncTimingSampleExportManifestFile &&
        context.renderGraphContract.asyncTimingSampleExportManifestFilesRepoRelative &&
        context.renderGraphContract.asyncTimingSampleExportManifestFilesMatchPattern &&
        context.renderGraphContract.asyncTimingSampleExportManifestFilesValidateAgainstSchema &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportRuntimeReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportSampleOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportManifestOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowedByBackend, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportWriteGuardManifestValidated, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportWriteGuardPathMatchesManifest, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportWriteGuardSamplePayloadValidated, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportWriteGuardExplicitApproval, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncTimingSampleExportWriteGuardAllowed, false) &&
        context.renderGraphContract.asyncMeasurementIngestionContractPath == contract::kBootstrapAsyncMeasurementIngestionContractPath &&
        context.renderGraphContract.asyncMeasurementIngestionRequiredValidationGates.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncMeasurementIngestionValidationGateCount) &&
        context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncMeasurementIngestionBackendRowCount) &&
        context.renderGraphContract.asyncMeasurementIngestionManifestSampleFilePresent.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionTimingSamplePresent.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionTruthTableRequired.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionReady.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionRowsAccepted.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReady.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowedByBackend.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardBackendIds ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds &&
        context.renderGraphContract.asyncMeasurementIngestionWriteGuardAllowed.size() ==
            context.renderGraphContract.asyncMeasurementIngestionBackendIds.size() &&
        context.renderGraphContract.asyncMeasurementIngestionDryRunOnly &&
        !context.renderGraphContract.asyncMeasurementIngestionRuntimeWritesEnabled &&
        !context.renderGraphContract.asyncMeasurementIngestionMeasurementExecutionEnabled &&
        !context.renderGraphContract.asyncMeasurementIngestionWritesTruthTableRows &&
        !context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowed &&
        context.renderGraphContract.asyncMeasurementIngestionAllowUnknownDevices &&
        context.renderGraphContract.asyncMeasurementIngestionUnknownDeviceMode ==
            contract::kBootstrapAsyncMeasurementIngestionUnknownDeviceMode &&
        context.renderGraphContract.asyncMeasurementIngestionTimingSampleManifest ==
            contract::kBootstrapAsyncMeasurementIngestionTimingSampleManifest &&
        context.renderGraphContract.asyncMeasurementIngestionSourceTruthTable ==
            contract::kBootstrapAsyncMeasurementIngestionSourceTruthTable &&
        context.renderGraphContract.asyncMeasurementIngestionCandidateTruthTablePatch ==
            contract::kBootstrapAsyncMeasurementIngestionCandidateTruthTablePatch &&
        context.renderGraphContract.asyncMeasurementIngestionReadyCount == 0 &&
        context.renderGraphContract.asyncMeasurementIngestionRowsAcceptedCount == 0 &&
        context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReadyCount == 0 &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionManifestSampleFilePresent, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionTimingSamplePresent, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionTruthTableRequired, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionRowsAccepted, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowedByBackend, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionWriteGuardManifestValidated, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionWriteGuardSamplesValidated, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionWriteGuardTruthTablePatchValidated, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionWriteGuardExplicitApproval, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncMeasurementIngestionWriteGuardAllowed, false) &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPath ==
            contract::kBootstrapAsyncMeasurementIngestionArtifactManifestPath &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestMode ==
            contract::kBootstrapAsyncMeasurementIngestionArtifactManifestMode &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthority ==
            contract::kBootstrapAsyncMeasurementIngestionArtifactManifestAuthority &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKind ==
            contract::kBootstrapAsyncMeasurementIngestionArtifactManifestKind &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTable ==
            context.renderGraphContract.asyncMeasurementIngestionSourceTruthTable &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable &&
        !context.renderGraphContract.asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecision ==
            contract::kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount == 2 &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKinds.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPaths.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSha256s.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSchemas.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTables.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthorities.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecisions.size() ==
            context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKinds,
                        String(contract::asyncMeasurementIngestionArtifactManifestRowAt(0).kind)) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKinds,
                        String(contract::asyncMeasurementIngestionArtifactManifestRowAt(1).kind)) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPaths,
                        context.renderGraphContract.asyncMeasurementIngestionReport) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPaths,
                        context.renderGraphContract.asyncMeasurementIngestionCandidateTruthTablePatch) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthorities,
                        String(contract::asyncMeasurementIngestionArtifactManifestRowAt(0).authority)) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthorities,
                        String(contract::asyncMeasurementIngestionArtifactManifestRowAt(1).authority)) &&
        stringVectorHas(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecisions,
                        String(contract::asyncMeasurementIngestionArtifactManifestRowAt(0).writeDecision)) &&
        !contract::asyncMeasurementIngestionArtifactManifestWriteAllowed() &&
        context.renderGraphContract.asyncReadinessSummaryPath == contract::kBootstrapAsyncReadinessSummaryPath &&
        context.renderGraphContract.asyncReadinessSummaryStatus == contract::kBootstrapAsyncReadinessSummaryStatus &&
        context.renderGraphContract.asyncReadinessSummaryBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncReadinessSummaryBackendRowCount) &&
        context.renderGraphContract.asyncReadinessSummarySchedulerModes.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryExecutionQueueIds.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryTruthTableMeasuredDeviceCounts.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestPresent.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestArtifactCounts.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestWriteDecisions.size() ==
            context.renderGraphContract.asyncReadinessSummaryBackendIds.size() &&
        contract::asyncReadinessSummaryBlockedForAsyncEnablement() &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryIdentityOutputRowReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryTimingMeasurementOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryTimingOutputRowReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummarySampleOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryManifestOutputReady, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestPresent, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed, false) &&
        unsignedVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestArtifactCounts, 2) &&
        stringVectorHas(context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestWriteDecisions,
                        String(contract::kBootstrapAsyncMeasurementIngestionArtifactManifestWriteDecision)) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryWriteGuardAllowed, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryAsyncDefaultAllowed, false) &&
        unsignedVectorHasOnly(context.renderGraphContract.asyncReadinessSummaryTruthTableMeasuredDeviceCounts, 0) &&
        context.renderGraphContract.asyncSchedulerActivationPreflightPath == contract::kBootstrapAsyncSchedulerActivationPreflightPath &&
        context.renderGraphContract.asyncSchedulerActivationPreflightStatus ==
            contract::kBootstrapAsyncSchedulerActivationPreflightStatus &&
        !context.renderGraphContract.asyncSchedulerActivationAllowed &&
        context.renderGraphContract.asyncSchedulerActivationDecision == contract::kBootstrapAsyncSchedulerActivationDecision &&
        context.renderGraphContract.asyncSchedulerActivationBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerActivationPreflightBackendRowCount) &&
        context.renderGraphContract.asyncSchedulerActivationReadinessStatuses.size() ==
            context.renderGraphContract.asyncSchedulerActivationBackendIds.size() &&
        context.renderGraphContract.asyncSchedulerActivationSchedulerModes.size() ==
            context.renderGraphContract.asyncSchedulerActivationBackendIds.size() &&
        context.renderGraphContract.asyncSchedulerActivationExecutionQueueIds.size() ==
            context.renderGraphContract.asyncSchedulerActivationBackendIds.size() &&
        context.renderGraphContract.asyncSchedulerActivationDenialReasonCounts.size() ==
            context.renderGraphContract.asyncSchedulerActivationBackendIds.size() &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerActivationReadinessBlocked, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerActivationManifestProvenanceReady, true) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerActivationWriteGuardAllowed, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerActivationAsyncDefaultAllowed, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerActivationAllowedByBackend, false) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerActivationDecisions,
                        String(contract::kBootstrapAsyncSchedulerActivationDecision)) &&
        context.renderGraphContract.asyncSchedulerCoreContractPath == contract::kBootstrapAsyncSchedulerCoreContractPath &&
        context.renderGraphContract.asyncSchedulerCoreStatus == contract::kBootstrapAsyncSchedulerCoreStatus &&
        context.renderGraphContract.asyncSchedulerCoreSourceContract == contract::kBootstrapAsyncSchedulerCoreSourceContract &&
        context.renderGraphContract.asyncSchedulerCoreSharedDefinitionRequired &&
        context.renderGraphContract.asyncSchedulerCoreRuntimeActivationDefault ==
            contract::kBootstrapAsyncSchedulerCoreRuntimeActivationDefault &&
        context.renderGraphContract.asyncSchedulerCoreFallbackExecutionRequired &&
        context.renderGraphContract.asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync &&
        context.renderGraphContract.asyncSchedulerCoreUnknownDeviceMode == contract::kBootstrapAsyncSchedulerCoreUnknownDeviceMode &&
        context.renderGraphContract.asyncSchedulerCoreTruthTableRequired &&
        !context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionEnabled &&
        context.renderGraphContract.asyncSchedulerCoreRequiredBackends.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerCoreBackendRowCount) &&
        context.renderGraphContract.asyncSchedulerCoreStageIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerCoreStageCount) &&
        context.renderGraphContract.asyncSchedulerCoreStageRequiredArtifacts.size() ==
            context.renderGraphContract.asyncSchedulerCoreStageIds.size() &&
        context.renderGraphContract.asyncSchedulerCoreBackendIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerCoreBackendRowCount) &&
        context.renderGraphContract.asyncSchedulerCoreBackendRequiredFallbackQueues.size() ==
            context.renderGraphContract.asyncSchedulerCoreBackendIds.size() &&
        context.renderGraphContract.asyncSchedulerCoreBackendRuntimeActivationAllowed.size() ==
            context.renderGraphContract.asyncSchedulerCoreBackendIds.size() &&
        context.renderGraphContract.asyncSchedulerCoreCandidatePassIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerCoreCandidateCount) &&
        contract::asyncSchedulerCoreBlockedForAsyncActivation() &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerCoreStageArtifactPresent, true) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreBackendRequiredFallbackQueues,
                        String(contract::queueId(contract::QueueHandle::Graphics))) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreBackendAdapterExecutionQueues,
                        String(contract::queueId(contract::QueueHandle::Graphics))) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreBackendPreflightExecutionQueues,
                        String(contract::queueId(contract::QueueHandle::Graphics))) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionQueues,
                        String(contract::queueId(contract::QueueHandle::Compute))) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerCoreBackendRuntimeActivationAllowed, false) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerCoreBackendAsyncDefaultAllowed, false) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreBackendDecisions,
                        String(contract::asyncSchedulerCoreBackendRowAt(0).decision)) &&
        stringVectorHas(context.renderGraphContract.asyncSchedulerCoreCandidateFallbackQueueIds,
                        String(contract::queueId(contract::QueueHandle::Graphics))) &&
        boolVectorHasOnly(context.renderGraphContract.asyncSchedulerCoreCandidateRequiredGatesCovered, true) &&
        context.renderGraphContract.asyncActivationTransitionChecklistPath == contract::kBootstrapAsyncActivationTransitionChecklistPath &&
        context.renderGraphContract.asyncActivationTransitionChecklistStatus ==
            contract::kBootstrapAsyncActivationTransitionChecklistStatus &&
        context.renderGraphContract.asyncActivationTransitionChecklistTransition ==
            contract::kBootstrapAsyncActivationTransitionChecklistTransition &&
        context.renderGraphContract.asyncActivationTransitionChecklistSourceActivationPreflight ==
            contract::kBootstrapAsyncSchedulerActivationPreflightPath &&
        context.renderGraphContract.asyncActivationTransitionChecklistSourceBackendActivationMatrix ==
            contract::kBootstrapAsyncBackendActivationMatrixPath &&
        context.renderGraphContract.asyncActivationTransitionChecklistRequiredBackends.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncSchedulerActivationPreflightBackendRowCount) &&
        context.renderGraphContract.asyncActivationTransitionChecklistSectionIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncActivationTransitionChecklistSectionCount) &&
        context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncActivationTransitionChecklistItemCount) &&
        context.renderGraphContract.asyncActivationTransitionChecklistItemSectionIds.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistSurfaces.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistFields.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistOwnerSurfaces.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistCurrentStates.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistCurrentValues.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistTargetValues.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        context.renderGraphContract.asyncActivationTransitionChecklistVerifications.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistItemIds.size() &&
        contract::asyncActivationTransitionChecklistBlockedUntilMeasuredOptIn() &&
        stringVectorHas(context.renderGraphContract.asyncActivationTransitionChecklistItemIds,
                        String(contract::asyncActivationTransitionChecklistItemIdAt(0))) &&
        context.renderGraphContract.asyncActivationDependencyGraphPath == contract::kBootstrapAsyncActivationDependencyGraphPath &&
        context.renderGraphContract.asyncActivationDependencyGraphStatus == contract::kBootstrapAsyncActivationDependencyGraphStatus &&
        context.renderGraphContract.asyncActivationDependencyGraphTransition ==
            contract::kBootstrapAsyncActivationDependencyGraphTransition &&
        context.renderGraphContract.asyncActivationDependencyGraphSourceChecklist ==
            contract::kBootstrapAsyncActivationTransitionChecklistPath &&
        context.renderGraphContract.asyncActivationDependencyGraphRequiredBackends.size() ==
            context.renderGraphContract.asyncActivationTransitionChecklistRequiredBackends.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncActivationDependencyGraphNodeCount) &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeKinds.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeSurfaces.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeOwnerSurfaces.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeCurrentStates.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphNodeTargetStates.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphNodeIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.size() ==
            static_cast<size_t>(contract::kBootstrapAsyncActivationDependencyGraphEdgeCount) &&
        context.renderGraphContract.asyncActivationDependencyGraphEdgeToIds.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphEdgeRelations.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphEdgeRequiredForOptIn.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.size() &&
        context.renderGraphContract.asyncActivationDependencyGraphEdgeVerifications.size() ==
            context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds.size() &&
        contract::asyncActivationDependencyGraphBlockedUntilMeasuredOptIn() &&
        stringVectorHas(context.renderGraphContract.asyncActivationDependencyGraphNodeIds,
                        String(contract::asyncActivationDependencyGraphNodeIdAt(0))) &&
        boolVectorHasOnly(context.renderGraphContract.asyncActivationDependencyGraphEdgeRequiredForOptIn, true) &&
        vulkanStatsAdapter.requestedQueue == contract::QueueHandle::Compute &&
        vulkanStatsAdapter.executionQueue == contract::QueueHandle::Graphics &&
        vulkanStatsAdapter.fallbackQueue == contract::QueueHandle::Graphics && !vulkanStatsAdapter.asyncEnabled &&
        vulkanStatsAdapter.sharedPlanCompatible && vulkanStatsAdapter.fallbackCompatible &&
        dx12StatsAdapter.requestedQueue == contract::QueueHandle::Compute &&
        dx12StatsAdapter.executionQueue == contract::QueueHandle::Graphics &&
        dx12StatsAdapter.fallbackQueue == contract::QueueHandle::Graphics && !dx12StatsAdapter.asyncEnabled &&
        dx12StatsAdapter.sharedPlanCompatible && dx12StatsAdapter.fallbackCompatible &&
        webgpuStatsAdapter.requestedQueue == contract::QueueHandle::Compute &&
        webgpuStatsAdapter.executionQueue == contract::QueueHandle::Graphics &&
        webgpuStatsAdapter.fallbackQueue == contract::QueueHandle::Graphics && !webgpuStatsAdapter.asyncEnabled &&
        webgpuStatsAdapter.sharedPlanCompatible && webgpuStatsAdapter.fallbackCompatible && vulkanTruthTableRow.truthTableRequired &&
        vulkanTruthTableRow.measuredDeviceCount == 0 && !vulkanTruthTableRow.asyncDefaultAllowed &&
        vulkanTruthTableRow.fallbackCompatible && dx12TruthTableRow.truthTableRequired && dx12TruthTableRow.measuredDeviceCount == 0 &&
        !dx12TruthTableRow.asyncDefaultAllowed && dx12TruthTableRow.fallbackCompatible && webgpuTruthTableRow.truthTableRequired &&
        webgpuTruthTableRow.measuredDeviceCount == 0 && !webgpuTruthTableRow.asyncDefaultAllowed &&
        webgpuTruthTableRow.fallbackCompatible &&
        contract::asyncDeviceTruthTableUnknownDeviceModeForBackend(contract::BackendHandle::Webgpu) ==
            StringView(contract::kBootstrapAsyncDeviceTruthTableUnknownDeviceMode) &&
        !contract::asyncDeviceTruthTableAsyncDefaultAllowedForBackend(contract::BackendHandle::Vulkan) &&
        !vulkanIdentityCaptureRow.outputRowReady && !vulkanIdentityCaptureRow.asyncDefaultAllowed &&
        !dx12IdentityCaptureRow.outputRowReady && !dx12IdentityCaptureRow.asyncDefaultAllowed && !webgpuIdentityCaptureRow.outputRowReady &&
        !webgpuIdentityCaptureRow.asyncDefaultAllowed &&
        contract::asyncDeviceIdentityCaptureModeForBackend(contract::BackendHandle::Webgpu) ==
            StringView(contract::kBootstrapAsyncDeviceIdentityCaptureModes[contract::backendIndex(contract::BackendHandle::Webgpu)]) &&
        !contract::asyncDeviceIdentityCaptureOutputRowReadyForBackend(contract::BackendHandle::Vulkan) &&
        !vulkanTimingCaptureRow.measurementOutputReady && !vulkanTimingCaptureRow.outputRowReady &&
        !vulkanTimingCaptureRow.asyncDefaultAllowed && !dx12TimingCaptureRow.measurementOutputReady &&
        !dx12TimingCaptureRow.outputRowReady && !dx12TimingCaptureRow.asyncDefaultAllowed &&
        !webgpuTimingCaptureRow.measurementOutputReady && !webgpuTimingCaptureRow.outputRowReady &&
        !webgpuTimingCaptureRow.asyncDefaultAllowed &&
        contract::asyncTimingEvidenceCaptureModeForBackend(contract::BackendHandle::Dx12) ==
            StringView(contract::kBootstrapAsyncTimingEvidenceCaptureModes[contract::backendIndex(contract::BackendHandle::Dx12)]) &&
        !contract::asyncTimingEvidenceCaptureMeasurementOutputReadyForBackend(contract::BackendHandle::Webgpu) &&
        !vulkanTimingSampleExportRow.runtimeExportReady && !vulkanTimingSampleExportRow.sampleOutputReady &&
        !vulkanTimingSampleExportRow.manifestOutputReady && !vulkanTimingSampleExportRow.asyncDefaultAllowed &&
        !dx12TimingSampleExportRow.runtimeExportReady && !dx12TimingSampleExportRow.sampleOutputReady &&
        !dx12TimingSampleExportRow.manifestOutputReady && !dx12TimingSampleExportRow.asyncDefaultAllowed &&
        !webgpuTimingSampleExportRow.runtimeExportReady && !webgpuTimingSampleExportRow.sampleOutputReady &&
        !webgpuTimingSampleExportRow.manifestOutputReady && !webgpuTimingSampleExportRow.asyncDefaultAllowed &&
        !contract::asyncTimingSampleExportRuntimeReadyForBackend(contract::BackendHandle::Vulkan) &&
        !contract::asyncTimingSampleExportWriteAllowed({contract::BackendHandle::Vulkan, true, true, true, true}) &&
        !contract::asyncTimingSampleExportWriteAllowed({contract::BackendHandle::Dx12, false, true, true, true}) &&
        vulkanMeasurementIngestionRow.manifestSampleFilePresent && vulkanMeasurementIngestionRow.timingSamplePresent &&
        vulkanMeasurementIngestionRow.truthTableRequired && !vulkanMeasurementIngestionRow.ingestionReady &&
        !vulkanMeasurementIngestionRow.measurementRowsAccepted && !vulkanMeasurementIngestionRow.truthTablePatchReady &&
        !vulkanMeasurementIngestionRow.asyncDefaultAllowed && dx12MeasurementIngestionRow.manifestSampleFilePresent &&
        dx12MeasurementIngestionRow.timingSamplePresent && dx12MeasurementIngestionRow.truthTableRequired &&
        !dx12MeasurementIngestionRow.ingestionReady && !dx12MeasurementIngestionRow.measurementRowsAccepted &&
        !dx12MeasurementIngestionRow.truthTablePatchReady && !dx12MeasurementIngestionRow.asyncDefaultAllowed &&
        webgpuMeasurementIngestionRow.manifestSampleFilePresent && webgpuMeasurementIngestionRow.timingSamplePresent &&
        webgpuMeasurementIngestionRow.truthTableRequired && !webgpuMeasurementIngestionRow.ingestionReady &&
        !webgpuMeasurementIngestionRow.measurementRowsAccepted && !webgpuMeasurementIngestionRow.truthTablePatchReady &&
        !webgpuMeasurementIngestionRow.asyncDefaultAllowed &&
        !contract::asyncMeasurementIngestionReadyForBackend(contract::BackendHandle::Vulkan) &&
        !contract::asyncMeasurementIngestionWriteAllowed({contract::BackendHandle::Vulkan, true, true, true, true}) &&
        !contract::asyncMeasurementIngestionWriteAllowed({contract::BackendHandle::Webgpu, true, false, true, true}) &&
        vulkanAsyncReadinessRow.executionQueue == contract::QueueHandle::Graphics &&
        dx12AsyncReadinessRow.executionQueue == contract::QueueHandle::Graphics &&
        webgpuAsyncReadinessRow.executionQueue == contract::QueueHandle::Graphics &&
        vulkanAsyncReadinessRow.truthTableMeasuredDeviceCount == 0 && dx12AsyncReadinessRow.truthTableMeasuredDeviceCount == 0 &&
        webgpuAsyncReadinessRow.truthTableMeasuredDeviceCount == 0 && !vulkanAsyncReadinessRow.writeGuardAllowed &&
        !dx12AsyncReadinessRow.writeGuardAllowed && !webgpuAsyncReadinessRow.writeGuardAllowed &&
        !vulkanAsyncReadinessRow.asyncDefaultAllowed && !dx12AsyncReadinessRow.asyncDefaultAllowed &&
        !webgpuAsyncReadinessRow.asyncDefaultAllowed &&
        contract::asyncBackendAdapterExecutionQueueIdForBackendAndPass(contract::BackendHandle::Webgpu,
                                                                       contract::PassHandle::StatsPrepare) ==
            StringView(runtime_config::kDiagnosticAppRenderGraphSelfCheckExpectedQueueId) &&
        !contract::asyncBackendAdapterEnabledForBackendAndPass(contract::BackendHandle::Vulkan, contract::PassHandle::StatsPrepare) &&
        contract::queueIndex(contract::QueueHandle::Graphics) == 0 &&
        contract::resourceIndex(contract::ResourceHandle::SwapchainColor) == 0 &&
        contract::passIndex(contract::PassHandle::SceneDepthPrepass) == 0 && statsSchedule.queue == contract::QueueHandle::Compute &&
        statsSchedule.hasFallbackQueue && statsSchedule.fallbackQueue == contract::QueueHandle::Graphics &&
        contract::isAsyncCandidate(contract::PassHandle::StatsPrepare) &&
        contract::queueIdForScheduledPass(contract::PassHandle::SceneColorPass) ==
            StringView(runtime_config::kDiagnosticAppRenderGraphSelfCheckExpectedQueueId) &&
        context.renderGraphContract.passIds.back() == contract::kBootstrapPassIds[contract::kBootstrapPassCount - 1];
    context.renderGraphContract.selfCheckStatus = context.renderGraphContract.selfCheckPassed
                                                      ? runtime_config::kDiagnosticAppSelfCheckPassed
                                                      : runtime_config::kDiagnosticAppSelfCheckFailed;
    return context;
}

String usageText() {
    std::ostringstream out;
    for (size_t index = 0; index < std::size(runtime_config::kCommandLineUsageParts); ++index) {
        if (index > 0) {
            out << ' ';
        }
        out << runtime_config::kCommandLineUsageParts[index];
    }
    return out.str();
}
} // namespace

AppOptions parseArgs(int argc, char** argv) {
    AppOptions options;
    options.logFilters = logFiltersFromEnvironment();
    options.shaderDir = std::filesystem::path(VKSAMPLE_SHADER_DIR);
    for (int i = 1; i < argc; ++i) {
        const StringView arg(argv[i]);
        auto requireValue = [&](const char* name) -> StringView {
            if (i + 1 >= argc) {
                throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorMissingValuePrefix) + name);
            }
            ++i;
            return argv[i];
        };

        if (arg == "--scene") {
            options.scene = String(requireValue("--scene"));
        } else if (arg == "--frames") {
            options.frames = parsePositiveInt(requireValue("--frames"), "--frames");
        } else if (arg == "--width") {
            options.width = parsePositiveInt(requireValue("--width"), "--width");
        } else if (arg == "--height") {
            options.height = parsePositiveInt(requireValue("--height"), "--height");
        } else if (arg == "--validate") {
            options.validate = true;
        } else if (arg == "--show-window") {
            options.showWindow = true;
        } else if (arg == "--gpu") {
            options.gpu = true;
            options.showWindow = true;
        } else if (arg == "--headless-gpu") {
            options.gpu = true;
            options.headlessGpu = true;
            options.showWindow = false;
        } else if (arg == "--isolate-input") {
            options.isolateInput = true;
        } else if (arg == "--hold-seconds") {
            options.holdSeconds = parseNonNegativeInt(requireValue("--hold-seconds"), "--hold-seconds");
        } else if (arg == "--log-file") {
            options.logFile = std::filesystem::path(String(requireValue("--log-file")));
        } else if (arg.rfind("--log-include=", 0) == 0) {
            options.logFilters.includeCategories = parseCommaList(arg.substr(14));
        } else if (arg == "--log-include") {
            options.logFilters.includeCategories = parseCommaList(requireValue("--log-include"));
        } else if (arg.rfind("--log-exclude=", 0) == 0) {
            options.logFilters.excludeCategories = parseCommaList(arg.substr(14));
        } else if (arg == "--log-exclude") {
            options.logFilters.excludeCategories = parseCommaList(requireValue("--log-exclude"));
        } else if (arg.rfind("--log-min-severity=", 0) == 0) {
            options.logFilters.minSeverity = parseLogSeverity(arg.substr(19));
        } else if (arg == "--log-min-severity") {
            options.logFilters.minSeverity = parseLogSeverity(requireValue("--log-min-severity"));
        } else if (arg == "--screenshot") {
            options.screenshot = std::filesystem::path(String(requireValue("--screenshot")));
        } else if (arg == "--frame-dump-dir") {
            options.frameDumpDir = std::filesystem::path(String(requireValue("--frame-dump-dir")));
        } else if (arg == "--shader-dir") {
            options.shaderDir = std::filesystem::path(String(requireValue("--shader-dir")));
        } else if (arg.rfind("--light-dir=", 0) == 0) {
            parseVec3(arg.substr(12), "--light-dir", options.lightDirection);
        } else if (arg == "--light-dir") {
            parseVec3(requireValue("--light-dir"), "--light-dir", options.lightDirection);
        } else if (arg.rfind("--light-ambient=", 0) == 0) {
            options.lightAmbient = parseFloat(arg.substr(16), "--light-ambient");
        } else if (arg == "--light-ambient") {
            options.lightAmbient = parseFloat(requireValue("--light-ambient"), "--light-ambient");
        } else if (arg.rfind("--light-diffuse=", 0) == 0) {
            options.lightDiffuse = parseFloat(arg.substr(16), "--light-diffuse");
        } else if (arg == "--light-diffuse") {
            options.lightDiffuse = parseFloat(requireValue("--light-diffuse"), "--light-diffuse");
        } else if (arg.rfind("--clear-color=", 0) == 0) {
            parseVec3(arg.substr(14), "--clear-color", options.clearColor);
        } else if (arg == "--clear-color") {
            parseVec3(requireValue("--clear-color"), "--clear-color", options.clearColor);
        } else if (arg.rfind("--material-tint=", 0) == 0) {
            parseVec3(arg.substr(16), "--material-tint", options.materialTint);
        } else if (arg == "--material-tint") {
            parseVec3(requireValue("--material-tint"), "--material-tint", options.materialTint);
        } else if (arg.rfind("--material-texture-mix=", 0) == 0) {
            options.materialTextureMix = parseFloat(arg.substr(23), "--material-texture-mix");
        } else if (arg == "--material-texture-mix") {
            options.materialTextureMix = parseFloat(requireValue("--material-texture-mix"), "--material-texture-mix");
        } else if (arg.rfind("--material-emissive=", 0) == 0) {
            options.materialEmissive = parseFloat(arg.substr(20), "--material-emissive");
        } else if (arg == "--material-emissive") {
            options.materialEmissive = parseFloat(requireValue("--material-emissive"), "--material-emissive");
        } else if (arg.rfind("--render-mode=", 0) == 0) {
            options.renderMode = String(arg.substr(14));
        } else if (arg == "--render-mode") {
            options.renderMode = String(requireValue("--render-mode"));
        } else if (arg.rfind("--view=", 0) == 0) {
            options.viewPreset = String(arg.substr(7));
        } else if (arg == "--view") {
            options.viewPreset = String(requireValue("--view"));
        } else if (arg.rfind("--camera-distance=", 0) == 0) {
            options.cameraDistance = parseFloat(arg.substr(18), "--camera-distance");
        } else if (arg == "--camera-distance") {
            options.cameraDistance = parseFloat(requireValue("--camera-distance"), "--camera-distance");
        } else if (arg.rfind("--camera-fov=", 0) == 0) {
            options.cameraFovDegrees = parseFloat(arg.substr(13), "--camera-fov");
        } else if (arg == "--camera-fov") {
            options.cameraFovDegrees = parseFloat(requireValue("--camera-fov"), "--camera-fov");
        } else if (arg.rfind("--camera-yaw=", 0) == 0) {
            options.hasCameraYaw = true;
            options.cameraYawRadians = parseFloat(arg.substr(13), "--camera-yaw");
        } else if (arg == "--camera-yaw") {
            options.hasCameraYaw = true;
            options.cameraYawRadians = parseFloat(requireValue("--camera-yaw"), "--camera-yaw");
        } else if (arg.rfind("--camera-pitch=", 0) == 0) {
            options.hasCameraPitch = true;
            options.cameraPitchRadians = parseFloat(arg.substr(15), "--camera-pitch");
        } else if (arg == "--camera-pitch") {
            options.hasCameraPitch = true;
            options.cameraPitchRadians = parseFloat(requireValue("--camera-pitch"), "--camera-pitch");
        } else if (arg.rfind("--animation-time=", 0) == 0) {
            options.animationTimeSeconds = parseFloat(arg.substr(17), "--animation-time");
        } else if (arg == "--animation-time") {
            options.animationTimeSeconds = parseFloat(requireValue("--animation-time"), "--animation-time");
        } else if (arg.rfind("--animation-speed=", 0) == 0) {
            options.animationSpeed = parseFloat(arg.substr(18), "--animation-speed");
        } else if (arg == "--animation-speed") {
            options.animationSpeed = parseFloat(requireValue("--animation-speed"), "--animation-speed");
        } else if (arg == "--stats-hud") {
            options.statsHud = true;
        } else if (arg.rfind("--stats-hud-profile=", 0) == 0) {
            options.statsHudProfile = String(arg.substr(20));
        } else if (arg == "--stats-hud-profile") {
            options.statsHudProfile = String(requireValue("--stats-hud-profile"));
        } else if (arg.rfind("--scripted-input=", 0) == 0) {
            options.scriptedInputs.push_back(String(arg.substr(17)));
        } else if (arg == "--scripted-input") {
            options.scriptedInputs.push_back(String(requireValue("--scripted-input")));
        } else if (arg.rfind("--scripted-resize=", 0) == 0) {
            options.scriptedResizes.push_back(String(arg.substr(18)));
        } else if (arg == "--scripted-resize") {
            options.scriptedResizes.push_back(String(requireValue("--scripted-resize")));
        } else if (arg == "--help" || arg == "-h") {
            throw std::runtime_error(usageText());
        } else {
            throw std::runtime_error(String(runtime_config::kDiagnosticAppErrorUnknownArgumentPrefix) + String(arg));
        }
    }
    return options;
}

int run(const AppOptions& options) {
    Logger log(options.logFile, options.logFilters);
    log.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticAppLogFilterConfiguration,
              logFilterContext(options.logFilters));
    const LogEventContext renderGraphContractContext = renderGraphContractLogContext();
    log.event(LogSeverity::Info, LogCategory::RendererRenderGraphContract, runtime_config::kDiagnosticAppRenderGraphContractPackage,
              renderGraphContractContext);
    if (!renderGraphContractContext.renderGraphContract.selfCheckPassed) {
        log.event(LogSeverity::Fatal, LogCategory::RendererRenderGraphContract,
                  runtime_config::kDiagnosticAppRenderGraphContractSelfCheckFailed, renderGraphContractContext);
        return 3;
    }
    log.event(LogSeverity::Info, LogCategory::RendererRenderGraphContract, runtime_config::kDiagnosticAppRenderGraphContractSelfCheckPassed,
              renderGraphContractContext);
    log.event(LogSeverity::Info, LogCategory::RendererRenderGraphContract, runtime_config::kDiagnosticAppRenderGraphRuntimeSchedule,
              renderGraphContractContext);
    log.info(runtime_config::kDiagnosticAppStartup);
    log.info(String(runtime_config::kDiagnosticAppProcessIdPrefix) + std::to_string(GetCurrentProcessId()));
    log.info(String(runtime_config::kDiagnosticAppScenePrefix) + options.scene);
    log.info(String(runtime_config::kDiagnosticAppFramesRequestedPrefix) + std::to_string(options.frames));
    log.info(String(runtime_config::kDiagnosticAppValidationRequestedPrefix) +
             (options.validate ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse));
    log.info(String(runtime_config::kDiagnosticAppShowWindowPrefix) +
             (options.showWindow ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse));
    log.info(String(runtime_config::kDiagnosticAppGpuPathPrefix) +
             (options.gpu ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse));
    log.info(String(runtime_config::kDiagnosticAppHeadlessGpuPrefix) +
             (options.headlessGpu ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse));
    log.info(String(runtime_config::kDiagnosticAppHoldSecondsPrefix) + std::to_string(options.holdSeconds));
    log.info(String(runtime_config::kDiagnosticAppLightPrefix) + runtime_config::kDiagnosticLightDirectionSummaryPrefix +
             std::to_string(options.lightDirection[0]) + runtime_config::kDiagnosticVectorComponentSeparator +
             std::to_string(options.lightDirection[1]) + runtime_config::kDiagnosticVectorComponentSeparator +
             std::to_string(options.lightDirection[2]) + runtime_config::kDiagnosticLightAmbientSummaryPrefix +
             std::to_string(options.lightAmbient) + runtime_config::kDiagnosticLightDiffuseSummaryPrefix +
             std::to_string(options.lightDiffuse));
    log.info(String(runtime_config::kDiagnosticAppClearColorPrefix) + std::to_string(options.clearColor[0]) +
             runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(options.clearColor[1]) +
             runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(options.clearColor[2]));
    log.info(String(runtime_config::kDiagnosticAppMaterialPrefix) + runtime_config::kDiagnosticMaterialTintSummaryPrefix +
             std::to_string(options.materialTint[0]) + runtime_config::kDiagnosticVectorComponentSeparator +
             std::to_string(options.materialTint[1]) + runtime_config::kDiagnosticVectorComponentSeparator +
             std::to_string(options.materialTint[2]) + runtime_config::kDiagnosticMaterialTextureMixSummaryPrefix +
             std::to_string(options.materialTextureMix) + runtime_config::kDiagnosticMaterialEmissiveSummaryPrefix +
             std::to_string(options.materialEmissive));
    log.info(String(runtime_config::kDiagnosticAppRenderModePrefix) + options.renderMode);
    log.info(String(runtime_config::kDiagnosticAppViewPresetPrefix) + options.viewPreset);
    log.info(String(runtime_config::kDiagnosticAppCameraLensPrefix) + runtime_config::kDiagnosticCameraDistanceSummaryPrefix +
             std::to_string(options.cameraDistance) + runtime_config::kDiagnosticCameraFovSummaryPrefix +
             std::to_string(options.cameraFovDegrees));
    if (options.hasCameraYaw || options.hasCameraPitch) {
        log.info(String(runtime_config::kDiagnosticAppCustomCameraOrbitPrefix) + runtime_config::kDiagnosticCameraYawSummaryPrefix +
                 std::to_string(options.cameraYawRadians) + runtime_config::kDiagnosticCameraPitchSummaryPrefix +
                 std::to_string(options.cameraPitchRadians));
    }
    log.info(String(runtime_config::kDiagnosticAppAnimationTimePrefix) + std::to_string(options.animationTimeSeconds));
    log.info(String(runtime_config::kDiagnosticAppAnimationSpeedPrefix) + std::to_string(options.animationSpeed));
    log.info(String(runtime_config::kDiagnosticAppStatsHudProfilePrefix) + options.statsHudProfile);
    log.info(String(runtime_config::kDiagnosticAppScriptedInputsPrefix) + std::to_string(options.scriptedInputs.size()));
    log.info(String(runtime_config::kDiagnosticAppScriptedResizesPrefix) + std::to_string(options.scriptedResizes.size()));
    if (!options.logFile.empty())
        log.info(String(runtime_config::kDiagnosticAppLogFilePrefix) + options.logFile.string());
    if (!options.screenshot.empty())
        log.info(String(runtime_config::kDiagnosticAppScreenshotPathPrefix) + options.screenshot.string());
    if (!options.frameDumpDir.empty())
        log.info(String(runtime_config::kDiagnosticAppFrameDumpDirPrefix) + options.frameDumpDir.string());
    log.info(String(runtime_config::kDiagnosticAppShaderDirPrefix) + options.shaderDir.string());

    if (!containsValue(runtime_config::kScenes, std::size(runtime_config::kScenes), options.scene)) {
        log.error(String(runtime_config::kDiagnosticAppUnsupportedScenePrefix) + options.scene);
        return 3;
    }
    if (!containsValue(runtime_config::kRenderModes, std::size(runtime_config::kRenderModes), options.renderMode)) {
        log.error(String(runtime_config::kDiagnosticAppUnsupportedRenderModePrefix) + options.renderMode);
        return 3;
    }
    if (!containsViewPreset(options.viewPreset)) {
        log.error(String(runtime_config::kDiagnosticAppUnsupportedViewPresetPrefix) + options.viewPreset);
        return 3;
    }
    if (!containsValue(runtime_config::kStatsHudProfiles, std::size(runtime_config::kStatsHudProfiles), options.statsHudProfile)) {
        log.error(String(runtime_config::kDiagnosticAppUnsupportedStatsHudProfilePrefix) + options.statsHudProfile);
        return 3;
    }
    if (options.cameraDistance < runtime_config::kCameraDistanceMin || options.cameraDistance > runtime_config::kCameraDistanceMax) {
        log.error(String(runtime_config::kDiagnosticAppCameraDistanceOutOfRangePrefix) + std::to_string(options.cameraDistance));
        return 3;
    }
    if (options.cameraFovDegrees < runtime_config::kCameraFovMinDegrees ||
        options.cameraFovDegrees > runtime_config::kCameraFovMaxDegrees) {
        log.error(String(runtime_config::kDiagnosticAppCameraFovOutOfRangePrefix) + std::to_string(options.cameraFovDegrees));
        return 3;
    }
    if (options.hasCameraYaw && (options.cameraYawRadians < runtime_config::kCameraYawMinRadians ||
                                 options.cameraYawRadians > runtime_config::kCameraYawMaxRadians)) {
        log.error(String(runtime_config::kDiagnosticAppCameraYawOutOfRangePrefix) + std::to_string(options.cameraYawRadians));
        return 3;
    }
    if (options.hasCameraPitch && (options.cameraPitchRadians < runtime_config::kCameraPitchMinRadians ||
                                   options.cameraPitchRadians > runtime_config::kCameraPitchMaxRadians)) {
        log.error(String(runtime_config::kDiagnosticAppCameraPitchOutOfRangePrefix) + std::to_string(options.cameraPitchRadians));
        return 3;
    }
    if (options.animationTimeSeconds < runtime_config::kDefaultAnimationTimeSeconds) {
        log.error(String(runtime_config::kDiagnosticAppAnimationTimeOutOfRangePrefix) + std::to_string(options.animationTimeSeconds));
        return 3;
    }
    if (options.animationSpeed < runtime_config::kAnimationSpeedMin || options.animationSpeed > runtime_config::kAnimationSpeedMax) {
        log.error(String(runtime_config::kDiagnosticAppAnimationSpeedOutOfRangePrefix) + std::to_string(options.animationSpeed));
        return 3;
    }
    for (float32 channel : options.clearColor) {
        if (channel < runtime_config::kClearColorMin || channel > runtime_config::kClearColorMax) {
            log.error(String(runtime_config::kDiagnosticAppClearColorChannelOutOfRangePrefix) + std::to_string(channel));
            return 3;
        }
    }
    for (float32 channel : options.materialTint) {
        if (channel < runtime_config::kMaterialTintMin || channel > runtime_config::kMaterialTintMax) {
            log.error(String(runtime_config::kDiagnosticAppMaterialTintChannelOutOfRangePrefix) + std::to_string(channel));
            return 3;
        }
    }
    if (options.materialTextureMix < runtime_config::kMaterialTextureMixMin ||
        options.materialTextureMix > runtime_config::kMaterialTextureMixMax) {
        log.error(String(runtime_config::kDiagnosticAppMaterialTextureMixOutOfRangePrefix) + std::to_string(options.materialTextureMix));
        return 3;
    }
    if (options.materialEmissive < runtime_config::kMaterialEmissiveMin ||
        options.materialEmissive > runtime_config::kMaterialEmissiveMax) {
        log.error(String(runtime_config::kDiagnosticAppMaterialEmissiveOutOfRangePrefix) + std::to_string(options.materialEmissive));
        return 3;
    }

    const auto probe = probeVulkanLoader();
    if (probe.loaderAvailable) {
        log.info(probe.message);
    } else {
        log.warn(probe.message);
    }

    if (options.validate && !options.gpu) {
        log.warn(runtime_config::kDiagnosticAppValidationWithoutVulkanContext);
    }

    for (int frame = 0; frame < options.frames; ++frame) {
        log.info(String(runtime_config::kDiagnosticAppRenderedPrefix) + options.scene +
                 runtime_config::kDiagnosticAppRenderedFrameSeparator + std::to_string(frame + 1));
    }

    if (options.gpu && options.headlessGpu) {
        log.info(String(runtime_config::kDiagnosticAppHeadlessGpuRenderPrefix) + options.scene +
                 runtime_config::kDiagnosticAppHeadlessGpuRenderSuffix);
        GpuRunOptions gpuOptions;
        gpuOptions.width = options.width;
        gpuOptions.height = options.height;
        gpuOptions.frames = options.frames;
        gpuOptions.holdSeconds = options.holdSeconds;
        gpuOptions.validate = options.validate;
        gpuOptions.isolateInput = options.isolateInput;
        gpuOptions.scene = options.scene;
        gpuOptions.screenshot = options.screenshot;
        gpuOptions.frameDumpDir = options.frameDumpDir;
        gpuOptions.shaderDir = options.shaderDir;
        gpuOptions.statsHud = options.statsHud;
        gpuOptions.statsHudProfile = options.statsHudProfile;
        std::copy(std::begin(options.lightDirection), std::end(options.lightDirection), std::begin(gpuOptions.lightDirection));
        gpuOptions.lightAmbient = options.lightAmbient;
        gpuOptions.lightDiffuse = options.lightDiffuse;
        std::copy(std::begin(options.clearColor), std::end(options.clearColor), std::begin(gpuOptions.clearColor));
        std::copy(std::begin(options.materialTint), std::end(options.materialTint), std::begin(gpuOptions.materialTint));
        gpuOptions.materialTextureMix = options.materialTextureMix;
        gpuOptions.materialEmissive = options.materialEmissive;
        gpuOptions.renderMode = options.renderMode;
        gpuOptions.viewPreset = options.viewPreset;
        gpuOptions.cameraDistance = options.cameraDistance;
        gpuOptions.cameraFovDegrees = options.cameraFovDegrees;
        gpuOptions.hasCameraYaw = options.hasCameraYaw;
        gpuOptions.cameraYawRadians = options.cameraYawRadians;
        gpuOptions.hasCameraPitch = options.hasCameraPitch;
        gpuOptions.cameraPitchRadians = options.cameraPitchRadians;
        gpuOptions.animationTimeSeconds = options.animationTimeSeconds;
        gpuOptions.animationSpeed = options.animationSpeed;
        gpuOptions.scriptedInputs = options.scriptedInputs;
        gpuOptions.scriptedResizes = options.scriptedResizes;
        runGpuOffscreen(gpuOptions, log);
        log.info(String(runtime_config::kDiagnosticAppHeadlessGpuRenderPrefix) + options.scene +
                 runtime_config::kDiagnosticAppHeadlessGpuRenderCompleteSuffix);
    } else if (options.gpu) {
        log.info(String(runtime_config::kDiagnosticAppGpuWindowPrefix) + options.scene + runtime_config::kDiagnosticAppGpuWindowSuffix);
        GpuRunOptions gpuOptions;
        gpuOptions.width = options.width;
        gpuOptions.height = options.height;
        gpuOptions.frames = options.frames;
        gpuOptions.holdSeconds = options.holdSeconds;
        gpuOptions.validate = options.validate;
        gpuOptions.isolateInput = options.isolateInput;
        gpuOptions.scene = options.scene;
        gpuOptions.screenshot = options.screenshot;
        gpuOptions.frameDumpDir = options.frameDumpDir;
        gpuOptions.shaderDir = options.shaderDir;
        gpuOptions.statsHud = options.statsHud;
        gpuOptions.statsHudProfile = options.statsHudProfile;
        std::copy(std::begin(options.lightDirection), std::end(options.lightDirection), std::begin(gpuOptions.lightDirection));
        gpuOptions.lightAmbient = options.lightAmbient;
        gpuOptions.lightDiffuse = options.lightDiffuse;
        std::copy(std::begin(options.clearColor), std::end(options.clearColor), std::begin(gpuOptions.clearColor));
        std::copy(std::begin(options.materialTint), std::end(options.materialTint), std::begin(gpuOptions.materialTint));
        gpuOptions.materialTextureMix = options.materialTextureMix;
        gpuOptions.materialEmissive = options.materialEmissive;
        gpuOptions.renderMode = options.renderMode;
        gpuOptions.viewPreset = options.viewPreset;
        gpuOptions.cameraDistance = options.cameraDistance;
        gpuOptions.cameraFovDegrees = options.cameraFovDegrees;
        gpuOptions.hasCameraYaw = options.hasCameraYaw;
        gpuOptions.cameraYawRadians = options.cameraYawRadians;
        gpuOptions.hasCameraPitch = options.hasCameraPitch;
        gpuOptions.cameraPitchRadians = options.cameraPitchRadians;
        gpuOptions.animationTimeSeconds = options.animationTimeSeconds;
        gpuOptions.animationSpeed = options.animationSpeed;
        gpuOptions.scriptedInputs = options.scriptedInputs;
        gpuOptions.scriptedResizes = options.scriptedResizes;
        runGpuTriangle(gpuOptions, log);
        log.info(String(runtime_config::kDiagnosticAppGpuWindowPrefix) + options.scene +
                 runtime_config::kDiagnosticAppGpuWindowClosedSuffix);
    } else if (options.showWindow) {
        log.info(runtime_config::kDiagnosticAppVisibleTriangleWindowShowing);
        showTriangleWindow(options.width, options.height, options.holdSeconds, &log);
        log.info(runtime_config::kDiagnosticAppVisibleTriangleWindowClosed);
    }

    if (!options.screenshot.empty() && !options.gpu) {
        writeTrianglePpm(options.screenshot, options.width, options.height);
        log.info(String(runtime_config::kDiagnosticAppWroteScreenshotPrefix) + options.screenshot.string());
    }

    const uint64 liveResources = logGpuResourceSummary(log);
    LogEventContext shutdownContext;
    shutdownContext.lifecycle.enabled = true;
    shutdownContext.lifecycle.state = runtime_config::kDiagnosticAppShutdownState;
    shutdownContext.lifecycle.liveResources = liveResources;
    log.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticAppShutdownComplete, shutdownContext);
    return 0;
}

} // namespace vksample
