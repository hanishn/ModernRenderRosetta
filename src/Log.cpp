#include "vksample/Log.hpp"

#include "vksample/RuntimeConfig.hpp"

#include <algorithm>
#include <chrono>
#include <cctype>
#include <ctime>
#include <cstdlib>
#include <filesystem>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <thread>

namespace vksample {
namespace {

Logger* g_activeLogger = nullptr;

String toLower(String value) {
    std::transform(value.begin(), value.end(), value.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    return value;
}

String severityName(LogSeverity severity) {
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

int severityRank(LogSeverity severity) {
    switch (severity) {
    case LogSeverity::Trace:
        return 0;
    case LogSeverity::Debug:
        return 1;
    case LogSeverity::Info:
        return 2;
    case LogSeverity::Warn:
        return 3;
    case LogSeverity::Error:
        return 4;
    case LogSeverity::Fatal:
        return 5;
    }
    return 2;
}

Vector<String> splitList(StringView value) {
    Vector<String> result;
    size_t start = 0;
    while (start < value.size()) {
        const size_t comma = value.find(',', start);
        const size_t end = comma == StringView::npos ? value.size() : comma;
        String item(value.substr(start, end - start));
        const auto first = item.find_first_not_of(" \t\r\n");
        const auto last = item.find_last_not_of(" \t\r\n");
        if (first != String::npos) {
            result.push_back(item.substr(first, last - first + 1));
        }
        if (comma == StringView::npos) {
            break;
        }
        start = comma + 1;
    }
    return result;
}

bool categoryMatches(StringView category, StringView pattern) {
    if (pattern.size() >= 2 && pattern.substr(pattern.size() - 2) == ".*") {
        const StringView prefix = pattern.substr(0, pattern.size() - 1);
        return category.rfind(prefix, 0) == 0;
    }
    return category == pattern;
}

String jsonEscape(StringView value) {
    String escaped;
    escaped.reserve(value.size() + 8);
    for (const char c : value) {
        switch (c) {
        case '\\':
            escaped += "\\\\";
            break;
        case '"':
            escaped += "\\\"";
            break;
        case '\b':
            escaped += "\\b";
            break;
        case '\f':
            escaped += "\\f";
            break;
        case '\n':
            escaped += "\\n";
            break;
        case '\r':
            escaped += "\\r";
            break;
        case '\t':
            escaped += "\\t";
            break;
        default:
            if (static_cast<unsigned char>(c) < 0x20) {
                std::ostringstream out;
                out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << static_cast<int>(static_cast<unsigned char>(c));
                escaped += out.str();
            } else {
                escaped += c;
            }
            break;
        }
    }
    return escaped;
}

void writeStringArray(std::ostringstream& line, StringView name, const Vector<String>& values) {
    line << "\"" << name << "\":[";
    for (size_t index = 0; index < values.size(); ++index) {
        if (index > 0) {
            line << ",";
        }
        line << "\"" << jsonEscape(values[index]) << "\"";
    }
    line << ']';
}

void writeBoolArray(std::ostringstream& line, StringView name, const Vector<bool>& values) {
    line << "\"" << name << "\":[";
    for (size_t index = 0; index < values.size(); ++index) {
        if (index > 0) {
            line << ",";
        }
        line << (values[index] ? "true" : "false");
    }
    line << "]";
}

void writeUnsignedArray(std::ostringstream& line, StringView name, const Vector<uint32>& values) {
    line << "\"" << name << "\":[";
    for (size_t index = 0; index < values.size(); ++index) {
        if (index > 0) {
            line << ",";
        }
        line << values[index];
    }
    line << "]";
}

String utcTimestamp() {
    const auto now = std::chrono::system_clock::now();
    const auto millis = std::chrono::duration_cast<std::chrono::milliseconds>(now.time_since_epoch()) % 1000;
    const std::time_t time = std::chrono::system_clock::to_time_t(now);
    std::tm tm{};
#if defined(_WIN32)
    gmtime_s(&tm, &time);
#else
    gmtime_r(&time, &tm);
#endif
    std::ostringstream out;
    out << std::put_time(&tm, "%Y-%m-%dT%H:%M:%S") << "." << std::setw(3) << std::setfill('0') << millis.count() << "Z";
    return out.str();
}

String threadIdString() {
    std::ostringstream out;
    out << std::this_thread::get_id();
    return out.str();
}

const char* envValue(const char* name) {
    size_t size = 0;
    char* value = nullptr;
    if (_dupenv_s(&value, &size, name) != 0 || !value) {
        return nullptr;
    }
    static thread_local String storage;
    storage = value;
    std::free(value);
    return storage.c_str();
}

} // namespace

LogSeverity parseLogSeverity(StringView value) {
    const String lower = toLower(String(value));
    if (lower == "trace")
        return LogSeverity::Trace;
    if (lower == "debug")
        return LogSeverity::Debug;
    if (lower == "info")
        return LogSeverity::Info;
    if (lower == "warn" || lower == "warning")
        return LogSeverity::Warn;
    if (lower == "error")
        return LogSeverity::Error;
    if (lower == "fatal")
        return LogSeverity::Fatal;
    throw std::runtime_error(String(runtime_config::kDiagnosticLogErrorInvalidSeverityPrefix) + String(value));
}

LogFilterOptions logFiltersFromEnvironment() {
    LogFilterOptions filters;
    if (const char* include = envValue("VKSAMPLE_LOG_INCLUDE")) {
        filters.includeCategories = splitList(include);
    }
    if (const char* exclude = envValue("VKSAMPLE_LOG_EXCLUDE")) {
        filters.excludeCategories = splitList(exclude);
    }
    if (const char* minSeverity = envValue("VKSAMPLE_LOG_MIN_SEVERITY")) {
        filters.minSeverity = parseLogSeverity(minSeverity);
    }
    return filters;
}

Logger* activeLogger() {
    return g_activeLogger;
}

void setActiveLogger(Logger* logger) {
    g_activeLogger = logger;
}

Logger::Logger(const std::filesystem::path& path, const LogFilterOptions& filters)
    : filters_(filters), start_(std::chrono::steady_clock::now()) {
    if (!path.empty()) {
        if (path.has_parent_path()) {
            std::filesystem::create_directories(path.parent_path());
        }
        file_.open(path, std::ios::out | std::ios::trunc);
    }
    setActiveLogger(this);
}

Logger::~Logger() {
    if (activeLogger() == this) {
        setActiveLogger(nullptr);
    }
}

void Logger::info(const String& message) {
    event(LogSeverity::Info, LogCategory::AppLifecycle, message);
}

void Logger::warn(const String& message) {
    event(LogSeverity::Warn, LogCategory::AppLifecycle, message);
}

void Logger::error(const String& message) {
    event(LogSeverity::Error, LogCategory::AppLifecycle, message);
}

void Logger::event(LogSeverity severity, StringView category, StringView message, const LogEventContext& context) {
    if (!accepts(severity, category)) {
        return;
    }
    write(severity, category, message, context);
}

bool Logger::accepts(LogSeverity severity, StringView category) const {
    if (severityRank(severity) < severityRank(filters_.minSeverity)) {
        return false;
    }
    if (!filters_.includeCategories.empty()) {
        bool included = false;
        for (const String& include : filters_.includeCategories) {
            if (categoryMatches(category, include)) {
                included = true;
                break;
            }
        }
        if (!included) {
            return false;
        }
    }
    for (const String& exclude : filters_.excludeCategories) {
        if (categoryMatches(category, exclude)) {
            return false;
        }
    }
    return true;
}

void Logger::write(LogSeverity severity, StringView category, StringView message, const LogEventContext& context) {
    const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - start_).count();
    std::ostringstream line;
    line << "{\"time\":{\"utc\":\"" << utcTimestamp() << "\",\"elapsedMs\":" << elapsed << "},";
    line << "\"thread\":{\"id\":\"" << jsonEscape(threadIdString()) << "\",\"name\":null},";
    line << "\"severity\":\"" << severityName(severity) << "\",";
    line << "\"category\":\"" << jsonEscape(category) << "\",";
    line << "\"message\":\"" << jsonEscape(message) << "\",";
    line << "\"context\":{";
    bool wroteContext = false;
    if (context.logFilter.enabled) {
        line << "\"logFilter\":{";
        writeStringArray(line, "include", context.logFilter.includeCategories);
        line << ",";
        writeStringArray(line, "exclude", context.logFilter.excludeCategories);
        line << ",\"minSeverity\":\"" << jsonEscape(context.logFilter.minSeverity) << "\"}";
        wroteContext = true;
    }
    if (context.resource.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"resource\":{\"id\":" << context.resource.id.value() << ",\"name\":\"" << jsonEscape(context.resource.name)
             << "\",\"type\":\"" << jsonEscape(context.resource.type) << "\"";
        if (!context.resource.event.empty()) {
            line << ",\"event\":\"" << jsonEscape(context.resource.event) << "\"";
        }
        if (context.resource.liveResourcesAfterKnown) {
            line << ",\"liveResourcesAfter\":" << context.resource.liveResourcesAfter;
        }
        line << "}";
        wroteContext = true;
    }
    if (context.frame.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"frame\":{\"index\":" << context.frame.index.value();
        if (context.frame.metricsEnabled) {
            line << ",\"frameSlot\":" << context.frame.frameSlot << ",\"swapchainImageIndex\":" << context.frame.swapchainImageIndex
                 << ",\"cpuFrameMs\":" << context.frame.cpuFrameMs << ",\"gpuFrameMs\":" << context.frame.gpuFrameMs
                 << ",\"animationSeconds\":" << context.frame.animationSeconds
                 << ",\"readback\":" << (context.frame.readback ? "true" : "false")
                 << ",\"gpuTimestampValid\":" << (context.frame.gpuTimestampValid ? "true" : "false");
        }
        line << "}";
        wroteContext = true;
    }
    if (context.statsHud.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"statsHud\":{\"visible\":" << (context.statsHud.visible ? "true" : "false") << ",\"profile\":\""
             << jsonEscape(context.statsHud.profile) << "\",\"text\":\"" << jsonEscape(context.statsHud.text)
             << "\",\"frame\":" << context.statsHud.frame << ",\"triangles\":" << context.statsHud.triangles
             << ",\"fps\":" << context.statsHud.fps << ",\"fpsAverage\":" << context.statsHud.fpsAverage
             << ",\"fpsMinimum\":" << context.statsHud.fpsMinimum << ",\"fpsMaximum\":" << context.statsHud.fpsMaximum
             << ",\"cpuFrameMs\":" << context.statsHud.cpuFrameMs << ",\"cpuFrameAverageMs\":" << context.statsHud.cpuFrameAverageMs
             << ",\"cpuFrameMinimumMs\":" << context.statsHud.cpuFrameMinimumMs
             << ",\"cpuFrameMaximumMs\":" << context.statsHud.cpuFrameMaximumMs << ",\"gpuFrameMs\":" << context.statsHud.gpuFrameMs
             << ",\"gpuFrameAverageMs\":" << context.statsHud.gpuFrameAverageMs
             << ",\"gpuFrameMinimumMs\":" << context.statsHud.gpuFrameMinimumMs
             << ",\"gpuFrameMaximumMs\":" << context.statsHud.gpuFrameMaximumMs << ",\"sampleCount\":" << context.statsHud.sampleCount
             << ",\"gpuSampleCount\":" << context.statsHud.gpuSampleCount
             << ",\"gpuTimestampValid\":" << (context.statsHud.gpuTimestampValid ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.vulkan.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"vulkan\":{\"handleType\":\"" << jsonEscape(context.vulkan.handleType) << "\"}";
        wroteContext = true;
    }
    if (context.validation.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"validation\":{\"requested\":" << (context.validation.requested ? "true" : "false")
             << ",\"enabled\":" << (context.validation.validationEnabled ? "true" : "false")
             << ",\"debugUtilsAvailable\":" << (context.validation.debugUtilsAvailable ? "true" : "false")
             << ",\"debugMessengerCreated\":" << (context.validation.debugMessengerCreated ? "true" : "false");
        if (!context.validation.layerName.empty()) {
            line << ",\"layerName\":\"" << jsonEscape(context.validation.layerName) << "\"";
        }
        if (!context.validation.messageSeverity.empty()) {
            line << ",\"messageSeverity\":\"" << jsonEscape(context.validation.messageSeverity) << "\"";
        }
        if (!context.validation.messageType.empty()) {
            line << ",\"messageType\":\"" << jsonEscape(context.validation.messageType) << "\"";
        }
        if (!context.validation.messageId.empty()) {
            line << ",\"messageId\":\"" << jsonEscape(context.validation.messageId) << "\"";
        }
        line << "}";
        wroteContext = true;
    }
    if (context.device.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"device\":{\"event\":\"" << jsonEscape(context.device.event) << "\",\"name\":\"" << jsonEscape(context.device.name)
             << "\",\"type\":\"" << jsonEscape(context.device.type) << "\",\"vendorId\":" << context.device.vendorId
             << ",\"deviceId\":" << context.device.deviceId << ",\"apiVersion\":" << context.device.apiVersion
             << ",\"driverVersion\":" << context.device.driverVersion << ",\"queueFamily\":" << context.device.queueFamily
             << ",\"queueCount\":" << context.device.queueCount << ",\"graphics\":" << (context.device.graphics ? "true" : "false")
             << ",\"present\":" << (context.device.present ? "true" : "false")
             << ",\"timestampSupported\":" << (context.device.timestampSupported ? "true" : "false")
             << ",\"timestampValidBits\":" << context.device.timestampValidBits
             << ",\"timestampPeriodNanoseconds\":" << context.device.timestampPeriodNanoseconds
             << ",\"geometryShader\":" << (context.device.geometryShader ? "true" : "false")
             << ",\"samplerAnisotropy\":" << (context.device.samplerAnisotropy ? "true" : "false")
             << ",\"fillModeNonSolid\":" << (context.device.fillModeNonSolid ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.memory.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"memory\":{\"event\":\"" << jsonEscape(context.memory.event) << "\""
             << ",\"allocationCount\":" << context.memory.allocationCount << ",\"blockCount\":" << context.memory.blockCount
             << ",\"allocationBytes\":" << context.memory.allocationBytes << ",\"blockBytes\":" << context.memory.blockBytes
             << ",\"budgetAvailable\":" << (context.memory.budgetAvailable ? "true" : "false")
             << ",\"heapCount\":" << context.memory.heapCount << ",\"heapUsageBytes\":" << context.memory.heapUsageBytes
             << ",\"heapBudgetBytes\":" << context.memory.heapBudgetBytes << ",\"heaps\":[";
        for (size_t index = 0; index < context.memory.heaps.size(); ++index) {
            const LogMemoryHeapBudgetContext& heap = context.memory.heaps[index];
            if (index > 0)
                line << ",";
            line << "{\"index\":" << heap.index << ",\"allocationCount\":" << heap.allocationCount << ",\"blockCount\":" << heap.blockCount
                 << ",\"allocationBytes\":" << heap.allocationBytes << ",\"blockBytes\":" << heap.blockBytes
                 << ",\"usageBytes\":" << heap.usageBytes << ",\"budgetBytes\":" << heap.budgetBytes << "}";
        }
        line << "]}";
        wroteContext = true;
    }
    if (context.input.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"input\":{\"frame\":" << context.input.frame << ",\"key\":\"" << jsonEscape(context.input.key) << "\"}";
        wroteContext = true;
    }
    if (context.render.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"render\":{\"reason\":\"" << jsonEscape(context.render.reason) << "\",\"mode\":\""
             << jsonEscape(context.render.renderMode) << "\",\"viewPreset\":\"" << jsonEscape(context.render.viewPreset) << "\"}";
        wroteContext = true;
    }
    if (context.camera.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"camera\":{\"viewPreset\":\"" << jsonEscape(context.camera.viewPreset) << "\",\"distance\":" << context.camera.distance
             << ",\"fovDegrees\":" << context.camera.fovDegrees << ",\"yaw\":" << context.camera.yaw
             << ",\"pitch\":" << context.camera.pitch << ",\"paused\":" << (context.camera.paused ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.light.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"light\":{\"reason\":\"" << jsonEscape(context.light.reason) << "\",\"direction\":[" << context.light.directionX << ","
             << context.light.directionY << "," << context.light.directionZ << "],\"ambient\":" << context.light.ambient
             << ",\"diffuse\":" << context.light.diffuse << "}";
        wroteContext = true;
    }
    if (context.material.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"material\":{\"reason\":\"" << jsonEscape(context.material.reason) << "\",\"tint\":[" << context.material.tintR << ","
             << context.material.tintG << "," << context.material.tintB << "],\"textureMix\":" << context.material.textureMix
             << ",\"emissive\":" << context.material.emissive;
        if (context.material.textureSetEnabled) {
            line << ",\"textureSetIndex\":" << context.material.textureSetIndex << ",\"textureAtlasTile\":["
                 << context.material.textureAtlasX << "," << context.material.textureAtlasY << "],\"textureAtlasGrid\":["
                 << context.material.textureAtlasColumns << "," << context.material.textureAtlasRows << "]";
        }
        line << "}";
        wroteContext = true;
    }
    if (context.animation.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"animation\":{\"state\":\"" << jsonEscape(context.animation.state)
             << "\",\"paused\":" << (context.animation.paused ? "true" : "false")
             << ",\"stepRequested\":" << (context.animation.stepRequested ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.screenshot.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"screenshot\":{\"event\":\"" << jsonEscape(context.screenshot.event) << "\",\"captureKind\":\""
             << jsonEscape(context.screenshot.captureKind) << "\",\"sequence\":" << context.screenshot.sequence << ",\"path\":\""
             << jsonEscape(context.screenshot.path) << "\",\"metadataPath\":\"" << jsonEscape(context.screenshot.metadataPath)
             << "\",\"renderMode\":\"" << jsonEscape(context.screenshot.renderMode) << "\",\"viewPreset\":\""
             << jsonEscape(context.screenshot.viewPreset) << "\",\"width\":" << context.screenshot.width
             << ",\"height\":" << context.screenshot.height << ",\"format\":\"" << jsonEscape(context.screenshot.format)
             << "\",\"readbackBytes\":" << context.screenshot.readbackBytes
             << ",\"readback\":" << (context.screenshot.readback ? "true" : "false")
             << ",\"metadata\":" << (context.screenshot.metadata ? "true" : "false")
             << ",\"waitForFence\":" << (context.screenshot.waitForFence ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.lifecycle.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"lifecycle\":{\"state\":\"" << jsonEscape(context.lifecycle.state)
             << "\",\"liveResources\":" << context.lifecycle.liveResources << "}";
        wroteContext = true;
    }
    if (context.pipeline.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"pipeline\":{\"event\":\"" << jsonEscape(context.pipeline.event) << "\",\"variant\":\""
             << jsonEscape(context.pipeline.variant) << "\",\"frameGraphPass\":\"" << jsonEscape(context.pipeline.frameGraphPass)
             << "\",\"renderGraphPass\":\"" << jsonEscape(context.pipeline.renderGraphPass)
             << "\",\"renderGraphMapped\":" << (context.pipeline.renderGraphMapped ? "true" : "false")
             << ",\"descriptorBindings\":" << context.pipeline.descriptorBindings
             << ",\"vertexBindings\":" << context.pipeline.vertexBindings << ",\"vertexAttributes\":" << context.pipeline.vertexAttributes
             << ",\"colorAttachments\":" << context.pipeline.colorAttachments
             << ",\"shaderInterfaceVersion\":" << context.pipeline.shaderInterfaceVersion
             << ",\"depthTest\":" << (context.pipeline.depthTest ? "true" : "false")
             << ",\"depthWrite\":" << (context.pipeline.depthWrite ? "true" : "false") << ",\"hits\":" << context.pipeline.hits
             << ",\"misses\":" << context.pipeline.misses << ",\"creates\":" << context.pipeline.creates << "}";
        wroteContext = true;
    }
    if (context.frameGraph.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"frameGraph\":{\"pass\":\"" << jsonEscape(context.frameGraph.pass) << "\",\"renderGraphPass\":\""
             << jsonEscape(context.frameGraph.renderGraphPass)
             << "\",\"renderGraphMapped\":" << (context.frameGraph.renderGraphMapped ? "true" : "false")
             << ",\"colorAttachments\":" << context.frameGraph.colorAttachments
             << ",\"hasDepth\":" << (context.frameGraph.hasDepth ? "true" : "false")
             << ",\"writesDepth\":" << (context.frameGraph.writesDepth ? "true" : "false") << ",\"colorInitialLayout\":\""
             << jsonEscape(context.frameGraph.colorInitialLayout) << "\",\"colorFinalLayout\":\""
             << jsonEscape(context.frameGraph.colorFinalLayout) << "\",\"depthFinalLayout\":\""
             << jsonEscape(context.frameGraph.depthFinalLayout) << "\"}";
        wroteContext = true;
    }
    if (context.renderGraphContract.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"renderGraphContract\":{\"packageVersion\":" << context.renderGraphContract.packageVersion << ",\"packageHash\":\""
             << jsonEscape(context.renderGraphContract.packageHash) << "\",\"packagePath\":\""
             << jsonEscape(context.renderGraphContract.packagePath) << "\",\"graphId\":\""
             << jsonEscape(context.renderGraphContract.graphId) << "\",\"graphSource\":\""
             << jsonEscape(context.renderGraphContract.graphSource) << "\",\"graphHash\":\""
             << jsonEscape(context.renderGraphContract.graphHash) << "\",\"stateTraceHash\":\""
             << jsonEscape(context.renderGraphContract.stateTraceHash) << "\",\"backendBarriersHash\":\""
             << jsonEscape(context.renderGraphContract.backendBarriersHash) << "\",\"queueScheduleHash\":\""
             << jsonEscape(context.renderGraphContract.queueScheduleHash) << "\",\"queueCount\":" << context.renderGraphContract.queueCount
             << ",\"resourceCount\":" << context.renderGraphContract.resourceCount
             << ",\"passCount\":" << context.renderGraphContract.passCount
             << ",\"scheduleEntryCount\":" << context.renderGraphContract.scheduleEntryCount << ",";
        writeStringArray(line, "queueIds", context.renderGraphContract.queueIds);
        line << ",";
        writeStringArray(line, "resourceIds", context.renderGraphContract.resourceIds);
        line << ",";
        writeStringArray(line, "passIds", context.renderGraphContract.passIds);
        line << ",";
        writeStringArray(line, "schedulePassIds", context.renderGraphContract.schedulePassIds);
        line << ",";
        writeStringArray(line, "scheduleQueueIds", context.renderGraphContract.scheduleQueueIds);
        line << ",";
        writeStringArray(line, "scheduleFallbackQueueIds", context.renderGraphContract.scheduleFallbackQueueIds);
        line << ",";
        writeStringArray(line, "scheduleAsyncCandidatePassIds", context.renderGraphContract.scheduleAsyncCandidatePassIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanPassIds", context.renderGraphContract.asyncSchedulerPlanPassIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanRequestedQueueIds", context.renderGraphContract.asyncSchedulerPlanRequestedQueueIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanExecutionQueueIds", context.renderGraphContract.asyncSchedulerPlanExecutionQueueIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanModes", context.renderGraphContract.asyncSchedulerPlanModes);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanFallbackReasons", context.renderGraphContract.asyncSchedulerPlanFallbackReasons);
        line << ",";
        writeBoolArray(line, "asyncSchedulerPlanActivationAllowed", context.renderGraphContract.asyncSchedulerPlanActivationAllowed);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanActivationDecisions", context.renderGraphContract.asyncSchedulerPlanActivationDecisions);
        line << ",";
        writeStringArray(line, "asyncSchedulerPlanActivationReasons", context.renderGraphContract.asyncSchedulerPlanActivationReasons);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterBackendIds", context.renderGraphContract.asyncBackendAdapterBackendIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterAdapterIds", context.renderGraphContract.asyncBackendAdapterAdapterIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterPassIds", context.renderGraphContract.asyncBackendAdapterPassIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterRequestedQueueIds", context.renderGraphContract.asyncBackendAdapterRequestedQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterExecutionQueueIds", context.renderGraphContract.asyncBackendAdapterExecutionQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterFallbackQueueIds", context.renderGraphContract.asyncBackendAdapterFallbackQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterModes", context.renderGraphContract.asyncBackendAdapterModes);
        line << ",";
        writeStringArray(line, "asyncBackendAdapterCapabilities", context.renderGraphContract.asyncBackendAdapterCapabilities);
        line << ",";
        writeBoolArray(line, "asyncBackendAdapterAsyncEnabled", context.renderGraphContract.asyncBackendAdapterAsyncEnabled);
        line << ",";
        writeBoolArray(line, "asyncBackendAdapterSharedPlanCompatible",
                       context.renderGraphContract.asyncBackendAdapterSharedPlanCompatible);
        line << ",";
        writeBoolArray(line, "asyncBackendAdapterFallbackCompatible", context.renderGraphContract.asyncBackendAdapterFallbackCompatible);
        line << ",\"asyncBackendActivationMatrixPath\":\"" << jsonEscape(context.renderGraphContract.asyncBackendActivationMatrixPath)
             << "\",\"asyncBackendActivationMatrixStatus\":\"" << jsonEscape(context.renderGraphContract.asyncBackendActivationMatrixStatus)
             << "\",\"asyncBackendActivationMatrixGlobalActivationAllowed\":"
             << (context.renderGraphContract.asyncBackendActivationMatrixGlobalActivationAllowed ? "true" : "false") << ",";
        writeStringArray(line, "asyncBackendActivationMatrixBackendIds",
                         context.renderGraphContract.asyncBackendActivationMatrixBackendIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixAdapterIds",
                         context.renderGraphContract.asyncBackendActivationMatrixAdapterIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixPassIds", context.renderGraphContract.asyncBackendActivationMatrixPassIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixRequestedQueueIds",
                         context.renderGraphContract.asyncBackendActivationMatrixRequestedQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixExecutionQueueIds",
                         context.renderGraphContract.asyncBackendActivationMatrixExecutionQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixFallbackQueueIds",
                         context.renderGraphContract.asyncBackendActivationMatrixFallbackQueueIds);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixAdapterModes",
                         context.renderGraphContract.asyncBackendActivationMatrixAdapterModes);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixDecisions", context.renderGraphContract.asyncBackendActivationMatrixDecisions);
        line << ",";
        writeBoolArray(line, "asyncBackendActivationMatrixAllowed", context.renderGraphContract.asyncBackendActivationMatrixAllowed);
        line << ",";
        writeStringArray(line, "asyncBackendActivationMatrixEffectiveModes",
                         context.renderGraphContract.asyncBackendActivationMatrixEffectiveModes);
        line << ",";
        writeBoolArray(line, "asyncBackendActivationMatrixEffectiveAsyncEnabled",
                       context.renderGraphContract.asyncBackendActivationMatrixEffectiveAsyncEnabled);
        line << ",";
        writeBoolArray(line, "asyncBackendActivationMatrixFallbackCompatible",
                       context.renderGraphContract.asyncBackendActivationMatrixFallbackCompatible);
        line << ",";
        writeUnsignedArray(line, "asyncBackendActivationMatrixDenialReasonCounts",
                           context.renderGraphContract.asyncBackendActivationMatrixDenialReasonCounts);
        line << ",\"asyncDeviceTruthTablePath\":\"" << jsonEscape(context.renderGraphContract.asyncDeviceTruthTablePath)
             << "\",\"asyncDeviceTruthTableMeasuredDeviceCount\":" << context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCount
             << ",\"asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault\":"
             << (context.renderGraphContract.asyncDeviceTruthTableMeasurementRequiredBeforeAsyncDefault ? "true" : "false")
             << ",\"asyncDeviceTruthTableAllowUnknownDevices\":"
             << (context.renderGraphContract.asyncDeviceTruthTableAllowUnknownDevices ? "true" : "false")
             << ",\"asyncDeviceTruthTableUnknownDeviceMode\":\""
             << jsonEscape(context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceMode)
             << "\",\"asyncDeviceTruthTableBackendAsyncExecutionEnabled\":"
             << (context.renderGraphContract.asyncDeviceTruthTableBackendAsyncExecutionEnabled ? "true" : "false")
             << ",\"asyncDeviceTruthTableAsyncDefaultAllowed\":"
             << (context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowed ? "true" : "false") << ",";
        writeStringArray(line, "asyncDeviceTruthTableRequiredEvidence", context.renderGraphContract.asyncDeviceTruthTableRequiredEvidence);
        line << ",";
        writeStringArray(line, "asyncDeviceTruthTableBackendIds", context.renderGraphContract.asyncDeviceTruthTableBackendIds);
        line << ",";
        writeStringArray(line, "asyncDeviceTruthTableAsyncCapabilities",
                         context.renderGraphContract.asyncDeviceTruthTableAsyncCapabilities);
        line << ",";
        writeStringArray(line, "asyncDeviceTruthTableAdapterIds", context.renderGraphContract.asyncDeviceTruthTableAdapterIds);
        line << ",";
        writeBoolArray(line, "asyncDeviceTruthTableRequired", context.renderGraphContract.asyncDeviceTruthTableRequired);
        line << ",";
        writeUnsignedArray(line, "asyncDeviceTruthTableMeasuredDeviceCounts",
                           context.renderGraphContract.asyncDeviceTruthTableMeasuredDeviceCounts);
        line << ",";
        writeStringArray(line, "asyncDeviceTruthTableUnknownDeviceModes",
                         context.renderGraphContract.asyncDeviceTruthTableUnknownDeviceModes);
        line << ",";
        writeBoolArray(line, "asyncDeviceTruthTableAsyncDefaultAllowedByBackend",
                       context.renderGraphContract.asyncDeviceTruthTableAsyncDefaultAllowedByBackend);
        line << ",";
        writeBoolArray(line, "asyncDeviceTruthTableFallbackCompatible",
                       context.renderGraphContract.asyncDeviceTruthTableFallbackCompatible);
        line << ",\"asyncDeviceIdentityCapturePath\":\"" << jsonEscape(context.renderGraphContract.asyncDeviceIdentityCapturePath)
             << "\",\"asyncDeviceIdentityCaptureDryRunOnly\":"
             << (context.renderGraphContract.asyncDeviceIdentityCaptureDryRunOnly ? "true" : "false")
             << ",\"asyncDeviceIdentityCaptureAllowUnknownDevices\":"
             << (context.renderGraphContract.asyncDeviceIdentityCaptureAllowUnknownDevices ? "true" : "false")
             << ",\"asyncDeviceIdentityCaptureUnknownDeviceMode\":\""
             << jsonEscape(context.renderGraphContract.asyncDeviceIdentityCaptureUnknownDeviceMode)
             << "\",\"asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled\":"
             << (context.renderGraphContract.asyncDeviceIdentityCaptureBackendAsyncExecutionEnabled ? "true" : "false")
             << ",\"asyncDeviceIdentityCaptureWritesTruthTableRows\":"
             << (context.renderGraphContract.asyncDeviceIdentityCaptureWritesTruthTableRows ? "true" : "false")
             << ",\"asyncDeviceIdentityCaptureAsyncDefaultAllowed\":"
             << (context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowed ? "true" : "false")
             << ",\"asyncDeviceIdentityCaptureOutputRowReadyCount\":"
             << context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReadyCount << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureRequiredEvidence",
                         context.renderGraphContract.asyncDeviceIdentityCaptureRequiredEvidence);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureCapturedEvidence",
                         context.renderGraphContract.asyncDeviceIdentityCaptureCapturedEvidence);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureDeferredEvidence",
                         context.renderGraphContract.asyncDeviceIdentityCaptureDeferredEvidence);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureBackendIds", context.renderGraphContract.asyncDeviceIdentityCaptureBackendIds);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureModes", context.renderGraphContract.asyncDeviceIdentityCaptureModes);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureDeviceIdentitySources",
                         context.renderGraphContract.asyncDeviceIdentityCaptureDeviceIdentitySources);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureDriverVersionSources",
                         context.renderGraphContract.asyncDeviceIdentityCaptureDriverVersionSources);
        line << ",";
        writeStringArray(line, "asyncDeviceIdentityCaptureQueueTopologySources",
                         context.renderGraphContract.asyncDeviceIdentityCaptureQueueTopologySources);
        line << ",";
        writeBoolArray(line, "asyncDeviceIdentityCaptureOutputRowReady",
                       context.renderGraphContract.asyncDeviceIdentityCaptureOutputRowReady);
        line << ",";
        writeBoolArray(line, "asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend",
                       context.renderGraphContract.asyncDeviceIdentityCaptureAsyncDefaultAllowedByBackend);
        line << ",\"asyncTimingEvidenceCapturePath\":\"" << jsonEscape(context.renderGraphContract.asyncTimingEvidenceCapturePath)
             << "\",\"asyncTimingEvidenceCaptureDryRunOnly\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureDryRunOnly ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureAllowUnknownDevices\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureAllowUnknownDevices ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureUnknownDeviceMode\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingEvidenceCaptureUnknownDeviceMode)
             << "\",\"asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureBackendAsyncExecutionEnabled ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureMeasurementExecutionEnabled\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementExecutionEnabled ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureWritesTruthTableRows\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureWritesTruthTableRows ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureAsyncDefaultAllowed\":"
             << (context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowed ? "true" : "false")
             << ",\"asyncTimingEvidenceCaptureMeasurementOutputReadyCount\":"
             << context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReadyCount
             << ",\"asyncTimingEvidenceCaptureOutputRowReadyCount\":"
             << context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReadyCount << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureRequiredEvidence",
                         context.renderGraphContract.asyncTimingEvidenceCaptureRequiredEvidence);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCapturePrerequisiteEvidence",
                         context.renderGraphContract.asyncTimingEvidenceCapturePrerequisiteEvidence);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureCapturedEvidence",
                         context.renderGraphContract.asyncTimingEvidenceCaptureCapturedEvidence);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureBackendIds", context.renderGraphContract.asyncTimingEvidenceCaptureBackendIds);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureModes", context.renderGraphContract.asyncTimingEvidenceCaptureModes);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureGpuTimingSources",
                         context.renderGraphContract.asyncTimingEvidenceCaptureGpuTimingSources);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureCpuTimingSources",
                         context.renderGraphContract.asyncTimingEvidenceCaptureCpuTimingSources);
        line << ",";
        writeStringArray(line, "asyncTimingEvidenceCaptureRegressionWindowSources",
                         context.renderGraphContract.asyncTimingEvidenceCaptureRegressionWindowSources);
        line << ",";
        writeBoolArray(line, "asyncTimingEvidenceCaptureMeasurementOutputReady",
                       context.renderGraphContract.asyncTimingEvidenceCaptureMeasurementOutputReady);
        line << ",";
        writeBoolArray(line, "asyncTimingEvidenceCaptureOutputRowReady",
                       context.renderGraphContract.asyncTimingEvidenceCaptureOutputRowReady);
        line << ",";
        writeBoolArray(line, "asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend",
                       context.renderGraphContract.asyncTimingEvidenceCaptureAsyncDefaultAllowedByBackend);
        line << ",\"asyncTimingSampleExportContractPath\":\"" << jsonEscape(context.renderGraphContract.asyncTimingSampleExportContractPath)
             << "\",\"asyncTimingSampleExportDryRunOnly\":"
             << (context.renderGraphContract.asyncTimingSampleExportDryRunOnly ? "true" : "false")
             << ",\"asyncTimingSampleExportRuntimeWritesEnabled\":"
             << (context.renderGraphContract.asyncTimingSampleExportRuntimeWritesEnabled ? "true" : "false")
             << ",\"asyncTimingSampleExportMeasurementExecutionEnabled\":"
             << (context.renderGraphContract.asyncTimingSampleExportMeasurementExecutionEnabled ? "true" : "false")
             << ",\"asyncTimingSampleExportWritesTruthTableRows\":"
             << (context.renderGraphContract.asyncTimingSampleExportWritesTruthTableRows ? "true" : "false")
             << ",\"asyncTimingSampleExportAsyncDefaultAllowed\":"
             << (context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowed ? "true" : "false")
             << ",\"asyncTimingSampleExportAllowUnknownDevices\":"
             << (context.renderGraphContract.asyncTimingSampleExportAllowUnknownDevices ? "true" : "false")
             << ",\"asyncTimingSampleExportUnknownDeviceMode\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingSampleExportUnknownDeviceMode) << "\",\"asyncTimingSampleExportRoot\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingSampleExportRoot) << "\",\"asyncTimingSampleExportSampleFilePattern\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingSampleExportSampleFilePattern)
             << "\",\"asyncTimingSampleExportManifestFile\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingSampleExportManifestFile) << "\",\"asyncTimingSampleExportSchema\":\""
             << jsonEscape(context.renderGraphContract.asyncTimingSampleExportSchema)
             << "\",\"asyncTimingSampleExportManifestFilesRepoRelative\":"
             << (context.renderGraphContract.asyncTimingSampleExportManifestFilesRepoRelative ? "true" : "false")
             << ",\"asyncTimingSampleExportManifestFilesMatchPattern\":"
             << (context.renderGraphContract.asyncTimingSampleExportManifestFilesMatchPattern ? "true" : "false")
             << ",\"asyncTimingSampleExportManifestFilesValidateAgainstSchema\":"
             << (context.renderGraphContract.asyncTimingSampleExportManifestFilesValidateAgainstSchema ? "true" : "false") << ",";
        writeStringArray(line, "asyncTimingSampleExportManifestRequiredFields",
                         context.renderGraphContract.asyncTimingSampleExportManifestRequiredFields);
        line << ",";
        writeStringArray(line, "asyncTimingSampleExportBackendIds", context.renderGraphContract.asyncTimingSampleExportBackendIds);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportRuntimeReady", context.renderGraphContract.asyncTimingSampleExportRuntimeReady);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportSampleOutputReady",
                       context.renderGraphContract.asyncTimingSampleExportSampleOutputReady);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportManifestOutputReady",
                       context.renderGraphContract.asyncTimingSampleExportManifestOutputReady);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportAsyncDefaultAllowedByBackend",
                       context.renderGraphContract.asyncTimingSampleExportAsyncDefaultAllowedByBackend);
        line << ",";
        writeStringArray(line, "asyncTimingSampleExportWriteGuardBackendIds",
                         context.renderGraphContract.asyncTimingSampleExportWriteGuardBackendIds);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportWriteGuardManifestValidated",
                       context.renderGraphContract.asyncTimingSampleExportWriteGuardManifestValidated);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportWriteGuardPathMatchesManifest",
                       context.renderGraphContract.asyncTimingSampleExportWriteGuardPathMatchesManifest);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportWriteGuardSamplePayloadValidated",
                       context.renderGraphContract.asyncTimingSampleExportWriteGuardSamplePayloadValidated);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportWriteGuardExplicitApproval",
                       context.renderGraphContract.asyncTimingSampleExportWriteGuardExplicitApproval);
        line << ",";
        writeBoolArray(line, "asyncTimingSampleExportWriteGuardAllowed",
                       context.renderGraphContract.asyncTimingSampleExportWriteGuardAllowed);
        line << ",\"asyncMeasurementIngestionContractPath\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionContractPath)
             << "\",\"asyncMeasurementIngestionDryRunOnly\":"
             << (context.renderGraphContract.asyncMeasurementIngestionDryRunOnly ? "true" : "false")
             << ",\"asyncMeasurementIngestionRuntimeWritesEnabled\":"
             << (context.renderGraphContract.asyncMeasurementIngestionRuntimeWritesEnabled ? "true" : "false")
             << ",\"asyncMeasurementIngestionMeasurementExecutionEnabled\":"
             << (context.renderGraphContract.asyncMeasurementIngestionMeasurementExecutionEnabled ? "true" : "false")
             << ",\"asyncMeasurementIngestionWritesTruthTableRows\":"
             << (context.renderGraphContract.asyncMeasurementIngestionWritesTruthTableRows ? "true" : "false")
             << ",\"asyncMeasurementIngestionAsyncDefaultAllowed\":"
             << (context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowed ? "true" : "false")
             << ",\"asyncMeasurementIngestionAllowUnknownDevices\":"
             << (context.renderGraphContract.asyncMeasurementIngestionAllowUnknownDevices ? "true" : "false")
             << ",\"asyncMeasurementIngestionUnknownDeviceMode\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionUnknownDeviceMode)
             << "\",\"asyncMeasurementIngestionTimingSampleManifest\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionTimingSampleManifest)
             << "\",\"asyncMeasurementIngestionTimingSampleSchema\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionTimingSampleSchema)
             << "\",\"asyncMeasurementIngestionSourceTruthTable\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionSourceTruthTable)
             << "\",\"asyncMeasurementIngestionTruthTableSchema\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionTruthTableSchema)
             << "\",\"asyncMeasurementIngestionStagedMeasurementRoot\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionStagedMeasurementRoot)
             << "\",\"asyncMeasurementIngestionCandidateTruthTablePatch\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionCandidateTruthTablePatch)
             << "\",\"asyncMeasurementIngestionReport\":\"" << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionReport)
             << "\",\"asyncMeasurementIngestionReadyCount\":" << context.renderGraphContract.asyncMeasurementIngestionReadyCount
             << ",\"asyncMeasurementIngestionRowsAcceptedCount\":" << context.renderGraphContract.asyncMeasurementIngestionRowsAcceptedCount
             << ",\"asyncMeasurementIngestionTruthTablePatchReadyCount\":"
             << context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReadyCount << ",";
        writeStringArray(line, "asyncMeasurementIngestionRequiredValidationGates",
                         context.renderGraphContract.asyncMeasurementIngestionRequiredValidationGates);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionBackendIds", context.renderGraphContract.asyncMeasurementIngestionBackendIds);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionManifestSampleFilePresent",
                       context.renderGraphContract.asyncMeasurementIngestionManifestSampleFilePresent);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionTimingSamplePresent",
                       context.renderGraphContract.asyncMeasurementIngestionTimingSamplePresent);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionTruthTableRequired",
                       context.renderGraphContract.asyncMeasurementIngestionTruthTableRequired);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionReady", context.renderGraphContract.asyncMeasurementIngestionReady);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionRowsAccepted", context.renderGraphContract.asyncMeasurementIngestionRowsAccepted);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionTruthTablePatchReady",
                       context.renderGraphContract.asyncMeasurementIngestionTruthTablePatchReady);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionAsyncDefaultAllowedByBackend",
                       context.renderGraphContract.asyncMeasurementIngestionAsyncDefaultAllowedByBackend);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionWriteGuardBackendIds",
                         context.renderGraphContract.asyncMeasurementIngestionWriteGuardBackendIds);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionWriteGuardManifestValidated",
                       context.renderGraphContract.asyncMeasurementIngestionWriteGuardManifestValidated);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionWriteGuardSamplesValidated",
                       context.renderGraphContract.asyncMeasurementIngestionWriteGuardSamplesValidated);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionWriteGuardTruthTablePatchValidated",
                       context.renderGraphContract.asyncMeasurementIngestionWriteGuardTruthTablePatchValidated);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionWriteGuardExplicitApproval",
                       context.renderGraphContract.asyncMeasurementIngestionWriteGuardExplicitApproval);
        line << ",";
        writeBoolArray(line, "asyncMeasurementIngestionWriteGuardAllowed",
                       context.renderGraphContract.asyncMeasurementIngestionWriteGuardAllowed);
        line << ",\"asyncMeasurementIngestionArtifactManifestPath\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPath)
             << "\",\"asyncMeasurementIngestionArtifactManifestMode\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestMode)
             << "\",\"asyncMeasurementIngestionArtifactManifestAuthority\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthority)
             << "\",\"asyncMeasurementIngestionArtifactManifestKind\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKind)
             << "\",\"asyncMeasurementIngestionArtifactManifestSourceTruthTable\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTable)
             << "\",\"asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256)
             << "\",\"asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable\":"
             << (context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAllArtifactsShareSourceTruthTable ? "true" : "false")
             << ",\"asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed\":"
             << (context.renderGraphContract.asyncMeasurementIngestionArtifactManifestTruthTableMutationAllowed ? "true" : "false")
             << ",\"asyncMeasurementIngestionArtifactManifestWriteDecision\":\""
             << jsonEscape(context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecision)
             << "\",\"asyncMeasurementIngestionArtifactManifestArtifactCount\":"
             << context.renderGraphContract.asyncMeasurementIngestionArtifactManifestArtifactCount << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestKinds",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestKinds);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestPaths",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestPaths);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestSha256s",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSha256s);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestSchemas",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSchemas);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestSourceTruthTables",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTables);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestSourceTruthTableSha256s);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestAuthorities",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestAuthorities);
        line << ",";
        writeStringArray(line, "asyncMeasurementIngestionArtifactManifestWriteDecisions",
                         context.renderGraphContract.asyncMeasurementIngestionArtifactManifestWriteDecisions);
        line << ",\"asyncReadinessSummaryPath\":\"" << jsonEscape(context.renderGraphContract.asyncReadinessSummaryPath)
             << "\",\"asyncReadinessSummaryStatus\":\"" << jsonEscape(context.renderGraphContract.asyncReadinessSummaryStatus) << "\",";
        writeStringArray(line, "asyncReadinessSummaryBackendIds", context.renderGraphContract.asyncReadinessSummaryBackendIds);
        line << ",";
        writeStringArray(line, "asyncReadinessSummarySchedulerModes", context.renderGraphContract.asyncReadinessSummarySchedulerModes);
        line << ",";
        writeStringArray(line, "asyncReadinessSummaryExecutionQueueIds",
                         context.renderGraphContract.asyncReadinessSummaryExecutionQueueIds);
        line << ",";
        writeUnsignedArray(line, "asyncReadinessSummaryTruthTableMeasuredDeviceCounts",
                           context.renderGraphContract.asyncReadinessSummaryTruthTableMeasuredDeviceCounts);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryIdentityOutputRowReady",
                       context.renderGraphContract.asyncReadinessSummaryIdentityOutputRowReady);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryTimingMeasurementOutputReady",
                       context.renderGraphContract.asyncReadinessSummaryTimingMeasurementOutputReady);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryTimingOutputRowReady",
                       context.renderGraphContract.asyncReadinessSummaryTimingOutputRowReady);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummarySampleOutputReady", context.renderGraphContract.asyncReadinessSummarySampleOutputReady);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryManifestOutputReady",
                       context.renderGraphContract.asyncReadinessSummaryManifestOutputReady);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryIngestionArtifactManifestPresent",
                       context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestPresent);
        line << ",";
        writeUnsignedArray(line, "asyncReadinessSummaryIngestionArtifactManifestArtifactCounts",
                           context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestArtifactCounts);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable",
                       context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestSharesSourceTruthTable);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed",
                       context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestTruthTableMutationAllowed);
        line << ",";
        writeStringArray(line, "asyncReadinessSummaryIngestionArtifactManifestWriteDecisions",
                         context.renderGraphContract.asyncReadinessSummaryIngestionArtifactManifestWriteDecisions);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryWriteGuardAllowed", context.renderGraphContract.asyncReadinessSummaryWriteGuardAllowed);
        line << ",";
        writeBoolArray(line, "asyncReadinessSummaryAsyncDefaultAllowed",
                       context.renderGraphContract.asyncReadinessSummaryAsyncDefaultAllowed);
        line << ",\"asyncSchedulerActivationPreflightPath\":\""
             << jsonEscape(context.renderGraphContract.asyncSchedulerActivationPreflightPath)
             << "\",\"asyncSchedulerActivationPreflightStatus\":\""
             << jsonEscape(context.renderGraphContract.asyncSchedulerActivationPreflightStatus) << "\",\"asyncSchedulerActivationAllowed\":"
             << (context.renderGraphContract.asyncSchedulerActivationAllowed ? "true" : "false")
             << ",\"asyncSchedulerActivationDecision\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerActivationDecision)
             << "\",\"asyncSchedulerActivationReason\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerActivationReason)
             << "\",";
        writeStringArray(line, "asyncSchedulerActivationBackendIds", context.renderGraphContract.asyncSchedulerActivationBackendIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerActivationReadinessStatuses",
                         context.renderGraphContract.asyncSchedulerActivationReadinessStatuses);
        line << ",";
        writeStringArray(line, "asyncSchedulerActivationSchedulerModes",
                         context.renderGraphContract.asyncSchedulerActivationSchedulerModes);
        line << ",";
        writeStringArray(line, "asyncSchedulerActivationExecutionQueueIds",
                         context.renderGraphContract.asyncSchedulerActivationExecutionQueueIds);
        line << ",";
        writeBoolArray(line, "asyncSchedulerActivationReadinessBlocked",
                       context.renderGraphContract.asyncSchedulerActivationReadinessBlocked);
        line << ",";
        writeBoolArray(line, "asyncSchedulerActivationManifestProvenanceReady",
                       context.renderGraphContract.asyncSchedulerActivationManifestProvenanceReady);
        line << ",";
        writeBoolArray(line, "asyncSchedulerActivationWriteGuardAllowed",
                       context.renderGraphContract.asyncSchedulerActivationWriteGuardAllowed);
        line << ",";
        writeBoolArray(line, "asyncSchedulerActivationAsyncDefaultAllowed",
                       context.renderGraphContract.asyncSchedulerActivationAsyncDefaultAllowed);
        line << ",";
        writeBoolArray(line, "asyncSchedulerActivationAllowedByBackend",
                       context.renderGraphContract.asyncSchedulerActivationAllowedByBackend);
        line << ",";
        writeStringArray(line, "asyncSchedulerActivationDecisions", context.renderGraphContract.asyncSchedulerActivationDecisions);
        line << ",";
        writeUnsignedArray(line, "asyncSchedulerActivationDenialReasonCounts",
                           context.renderGraphContract.asyncSchedulerActivationDenialReasonCounts);
        line << ",\"asyncSchedulerCoreContractPath\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerCoreContractPath)
             << "\",\"asyncSchedulerCoreStatus\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerCoreStatus)
             << "\",\"asyncSchedulerCoreSourceContract\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerCoreSourceContract)
             << "\",\"asyncSchedulerCoreSharedDefinitionRequired\":"
             << (context.renderGraphContract.asyncSchedulerCoreSharedDefinitionRequired ? "true" : "false")
             << ",\"asyncSchedulerCoreRuntimeActivationDefault\":\""
             << jsonEscape(context.renderGraphContract.asyncSchedulerCoreRuntimeActivationDefault)
             << "\",\"asyncSchedulerCoreFallbackExecutionRequired\":"
             << (context.renderGraphContract.asyncSchedulerCoreFallbackExecutionRequired ? "true" : "false")
             << ",\"asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync\":"
             << (context.renderGraphContract.asyncSchedulerCoreMeasuredEvidenceRequiredBeforeAsync ? "true" : "false")
             << ",\"asyncSchedulerCoreUnknownDeviceMode\":\"" << jsonEscape(context.renderGraphContract.asyncSchedulerCoreUnknownDeviceMode)
             << "\",\"asyncSchedulerCoreTruthTableRequired\":"
             << (context.renderGraphContract.asyncSchedulerCoreTruthTableRequired ? "true" : "false")
             << ",\"asyncSchedulerCoreBackendAsyncExecutionEnabled\":"
             << (context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionEnabled ? "true" : "false") << ",";
        writeStringArray(line, "asyncSchedulerCoreRequiredBackends", context.renderGraphContract.asyncSchedulerCoreRequiredBackends);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreStageIds", context.renderGraphContract.asyncSchedulerCoreStageIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreStageOwners", context.renderGraphContract.asyncSchedulerCoreStageOwners);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreStageRequiredArtifacts",
                         context.renderGraphContract.asyncSchedulerCoreStageRequiredArtifacts);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreStageActivationBlockers",
                         context.renderGraphContract.asyncSchedulerCoreStageActivationBlockers);
        line << ",";
        writeBoolArray(line, "asyncSchedulerCoreStageArtifactPresent", context.renderGraphContract.asyncSchedulerCoreStageArtifactPresent);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendIds", context.renderGraphContract.asyncSchedulerCoreBackendIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendQueueModels", context.renderGraphContract.asyncSchedulerCoreBackendQueueModels);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendRequiredFallbackQueues",
                         context.renderGraphContract.asyncSchedulerCoreBackendRequiredFallbackQueues);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendAdapterExecutionQueues",
                         context.renderGraphContract.asyncSchedulerCoreBackendAdapterExecutionQueues);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendPreflightExecutionQueues",
                         context.renderGraphContract.asyncSchedulerCoreBackendPreflightExecutionQueues);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendAsyncExecutionQueues",
                         context.renderGraphContract.asyncSchedulerCoreBackendAsyncExecutionQueues);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendReadinessStatuses",
                         context.renderGraphContract.asyncSchedulerCoreBackendReadinessStatuses);
        line << ",";
        writeBoolArray(line, "asyncSchedulerCoreBackendRuntimeActivationAllowed",
                       context.renderGraphContract.asyncSchedulerCoreBackendRuntimeActivationAllowed);
        line << ",";
        writeBoolArray(line, "asyncSchedulerCoreBackendAsyncDefaultAllowed",
                       context.renderGraphContract.asyncSchedulerCoreBackendAsyncDefaultAllowed);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreBackendDecisions", context.renderGraphContract.asyncSchedulerCoreBackendDecisions);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreCandidatePassIds", context.renderGraphContract.asyncSchedulerCoreCandidatePassIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreCandidateRequestedQueueIds",
                         context.renderGraphContract.asyncSchedulerCoreCandidateRequestedQueueIds);
        line << ",";
        writeStringArray(line, "asyncSchedulerCoreCandidateFallbackQueueIds",
                         context.renderGraphContract.asyncSchedulerCoreCandidateFallbackQueueIds);
        line << ",";
        writeUnsignedArray(line, "asyncSchedulerCoreCandidateAcceptanceGateCounts",
                           context.renderGraphContract.asyncSchedulerCoreCandidateAcceptanceGateCounts);
        line << ",";
        writeBoolArray(line, "asyncSchedulerCoreCandidateRequiredGatesCovered",
                       context.renderGraphContract.asyncSchedulerCoreCandidateRequiredGatesCovered);
        line << ",\"asyncActivationTransitionChecklistPath\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationTransitionChecklistPath)
             << "\",\"asyncActivationTransitionChecklistStatus\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationTransitionChecklistStatus)
             << "\",\"asyncActivationTransitionChecklistTransition\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationTransitionChecklistTransition)
             << "\",\"asyncActivationTransitionChecklistSourceActivationPreflight\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationTransitionChecklistSourceActivationPreflight)
             << "\",\"asyncActivationTransitionChecklistSourceBackendActivationMatrix\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationTransitionChecklistSourceBackendActivationMatrix) << "\",";
        writeStringArray(line, "asyncActivationTransitionChecklistRequiredBackends",
                         context.renderGraphContract.asyncActivationTransitionChecklistRequiredBackends);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistSectionIds",
                         context.renderGraphContract.asyncActivationTransitionChecklistSectionIds);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistItemIds",
                         context.renderGraphContract.asyncActivationTransitionChecklistItemIds);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistItemSectionIds",
                         context.renderGraphContract.asyncActivationTransitionChecklistItemSectionIds);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistSurfaces",
                         context.renderGraphContract.asyncActivationTransitionChecklistSurfaces);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistFields",
                         context.renderGraphContract.asyncActivationTransitionChecklistFields);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistOwnerSurfaces",
                         context.renderGraphContract.asyncActivationTransitionChecklistOwnerSurfaces);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistCurrentStates",
                         context.renderGraphContract.asyncActivationTransitionChecklistCurrentStates);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistCurrentValues",
                         context.renderGraphContract.asyncActivationTransitionChecklistCurrentValues);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistTargetValues",
                         context.renderGraphContract.asyncActivationTransitionChecklistTargetValues);
        line << ",";
        writeStringArray(line, "asyncActivationTransitionChecklistVerifications",
                         context.renderGraphContract.asyncActivationTransitionChecklistVerifications);
        line << ",\"asyncActivationDependencyGraphPath\":\"" << jsonEscape(context.renderGraphContract.asyncActivationDependencyGraphPath)
             << "\",\"asyncActivationDependencyGraphStatus\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationDependencyGraphStatus)
             << "\",\"asyncActivationDependencyGraphTransition\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationDependencyGraphTransition)
             << "\",\"asyncActivationDependencyGraphSourceChecklist\":\""
             << jsonEscape(context.renderGraphContract.asyncActivationDependencyGraphSourceChecklist) << "\",";
        writeStringArray(line, "asyncActivationDependencyGraphRequiredBackends",
                         context.renderGraphContract.asyncActivationDependencyGraphRequiredBackends);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeIds", context.renderGraphContract.asyncActivationDependencyGraphNodeIds);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeKinds",
                         context.renderGraphContract.asyncActivationDependencyGraphNodeKinds);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeSurfaces",
                         context.renderGraphContract.asyncActivationDependencyGraphNodeSurfaces);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeOwnerSurfaces",
                         context.renderGraphContract.asyncActivationDependencyGraphNodeOwnerSurfaces);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeCurrentStates",
                         context.renderGraphContract.asyncActivationDependencyGraphNodeCurrentStates);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphNodeTargetStates",
                         context.renderGraphContract.asyncActivationDependencyGraphNodeTargetStates);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphEdgeFromIds",
                         context.renderGraphContract.asyncActivationDependencyGraphEdgeFromIds);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphEdgeToIds",
                         context.renderGraphContract.asyncActivationDependencyGraphEdgeToIds);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphEdgeRelations",
                         context.renderGraphContract.asyncActivationDependencyGraphEdgeRelations);
        line << ",";
        writeBoolArray(line, "asyncActivationDependencyGraphEdgeRequiredForOptIn",
                       context.renderGraphContract.asyncActivationDependencyGraphEdgeRequiredForOptIn);
        line << ",";
        writeStringArray(line, "asyncActivationDependencyGraphEdgeVerifications",
                         context.renderGraphContract.asyncActivationDependencyGraphEdgeVerifications);
        line << ",\"asyncSchedulerPlanAnyAsyncEnabled\":"
             << (context.renderGraphContract.asyncSchedulerPlanAnyAsyncEnabled ? "true" : "false")
             << ",\"asyncSchedulerPlanSingleQueueFallback\":"
             << (context.renderGraphContract.asyncSchedulerPlanSingleQueueFallback ? "true" : "false")
             << ",\"selfCheckPassed\":" << (context.renderGraphContract.selfCheckPassed ? "true" : "false") << ",\"selfCheckStatus\":\""
             << jsonEscape(context.renderGraphContract.selfCheckStatus) << "\"}";
        wroteContext = true;
    }
    if (context.textureUpload.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"textureUpload\":{\"event\":\"" << jsonEscape(context.textureUpload.event) << "\",\"format\":\""
             << jsonEscape(context.textureUpload.format) << "\",\"extent\":[" << context.textureUpload.width << ","
             << context.textureUpload.height << "]"
             << ",\"bytes\":" << context.textureUpload.bytes << ",\"bytesPerTexel\":" << context.textureUpload.bytesPerTexel
             << ",\"initialLayout\":\"" << jsonEscape(context.textureUpload.initialLayout) << "\",\"transferLayout\":\""
             << jsonEscape(context.textureUpload.transferLayout) << "\",\"shaderLayout\":\""
             << jsonEscape(context.textureUpload.shaderLayout)
             << "\",\"waitForUploadFence\":" << (context.textureUpload.waitForUploadFence ? "true" : "false");
        if (!context.textureUpload.oldLayout.empty() || !context.textureUpload.newLayout.empty()) {
            line << ",\"oldLayout\":\"" << jsonEscape(context.textureUpload.oldLayout) << "\",\"newLayout\":\""
                 << jsonEscape(context.textureUpload.newLayout) << "\"";
        }
        line << "}";
        wroteContext = true;
    }
    if (context.bufferUpload.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"bufferUpload\":{\"event\":\"" << jsonEscape(context.bufferUpload.event) << "\",\"name\":\""
             << jsonEscape(context.bufferUpload.name) << "\",\"usage\":\"" << jsonEscape(context.bufferUpload.usage)
             << "\",\"bytes\":" << context.bufferUpload.bytes
             << ",\"initialData\":" << (context.bufferUpload.initialData ? "true" : "false")
             << ",\"hostVisible\":" << (context.bufferUpload.hostVisible ? "true" : "false")
             << ",\"hostCoherent\":" << (context.bufferUpload.hostCoherent ? "true" : "false")
             << ",\"staged\":" << (context.bufferUpload.staged ? "true" : "false")
             << ",\"waitForFence\":" << (context.bufferUpload.waitForFence ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.descriptor.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"descriptor\":{\"event\":\"" << jsonEscape(context.descriptor.event) << "\",\"set\":" << context.descriptor.set
             << ",\"bindingCount\":" << context.descriptor.bindingCount
             << ",\"sceneTextureBinding\":" << context.descriptor.sceneTextureBinding
             << ",\"sceneSamplerBinding\":" << context.descriptor.sceneSamplerBinding
             << ",\"cameraUniformBinding\":" << context.descriptor.cameraUniformBinding
             << ",\"lightingUniformBinding\":" << context.descriptor.lightingUniformBinding
             << ",\"poolSizeCount\":" << context.descriptor.poolSizeCount << ",\"maxSets\":" << context.descriptor.maxSets
             << ",\"writeCount\":" << context.descriptor.writeCount << "}";
        wroteContext = true;
    }
    if (context.oneTimeCommand.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"oneTimeCommand\":{\"event\":\"" << jsonEscape(context.oneTimeCommand.event) << "\",\"name\":\""
             << jsonEscape(context.oneTimeCommand.name)
             << "\",\"queueFamilyKnown\":" << (context.oneTimeCommand.queueFamilyKnown ? "true" : "false");
        if (context.oneTimeCommand.queueFamilyKnown) {
            line << ",\"queueFamily\":" << context.oneTimeCommand.queueFamily;
        }
        line << ",\"waitForFence\":" << (context.oneTimeCommand.waitForFence ? "true" : "false")
             << ",\"submitted\":" << (context.oneTimeCommand.submitted ? "true" : "false")
             << ",\"waited\":" << (context.oneTimeCommand.waited ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.shaderInterface.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"shaderInterface\":{\"version\":" << context.shaderInterface.version
             << ",\"descriptorSet\":" << context.shaderInterface.descriptorSet
             << ",\"descriptorBindings\":" << context.shaderInterface.descriptorBindings
             << ",\"vertexBindings\":" << context.shaderInterface.vertexBindings
             << ",\"vertexAttributes\":" << context.shaderInterface.vertexAttributes
             << ",\"positionLocation\":" << context.shaderInterface.positionLocation
             << ",\"normalLocation\":" << context.shaderInterface.normalLocation
             << ",\"colorLocation\":" << context.shaderInterface.colorLocation << ",\"uvLocation\":" << context.shaderInterface.uvLocation
             << ",\"instanceTransformLocation\":" << context.shaderInterface.instanceTransformLocation
             << ",\"instanceMaterialLocation\":" << context.shaderInterface.instanceMaterialLocation << "}";
        wroteContext = true;
    }
    if (context.frameResource.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"frameResource\":{\"event\":\"" << jsonEscape(context.frameResource.event)
             << "\",\"frameSlotKnown\":" << (context.frameResource.frameSlotKnown ? "true" : "false");
        if (context.frameResource.frameSlotKnown) {
            line << ",\"frameSlot\":" << context.frameResource.frameSlot;
        }
        line << ",\"slots\":" << context.frameResource.slots << ",\"cameraBuffers\":" << context.frameResource.cameraBuffers
             << ",\"lightingBuffers\":" << context.frameResource.lightingBuffers
             << ",\"instanceBuffers\":" << context.frameResource.instanceBuffers
             << ",\"descriptorSets\":" << context.frameResource.descriptorSets
             << ",\"commandBuffers\":" << context.frameResource.commandBuffers
             << ",\"imageAvailableSemaphores\":" << context.frameResource.imageAvailableSemaphores
             << ",\"renderFinishedSemaphores\":" << context.frameResource.renderFinishedSemaphores
             << ",\"inFlightFences\":" << context.frameResource.inFlightFences
             << ",\"timestampQueryPools\":" << context.frameResource.timestampQueryPools
             << ",\"timestampSupported\":" << (context.frameResource.timestampSupported ? "true" : "false")
             << ",\"readback\":" << (context.frameResource.readback ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.swapchain.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"swapchain\":{\"event\":\"" << jsonEscape(context.swapchain.event) << "\",\"reason\":\""
             << jsonEscape(context.swapchain.reason) << "\",\"width\":" << context.swapchain.width
             << ",\"height\":" << context.swapchain.height << ",\"imageCount\":" << context.swapchain.imageCount << ",\"format\":\""
             << jsonEscape(context.swapchain.format) << "\",\"presentMode\":\"" << jsonEscape(context.swapchain.presentMode)
             << "\",\"readbackSupported\":" << (context.swapchain.readbackSupported ? "true" : "false")
             << ",\"minimized\":" << (context.swapchain.minimized ? "true" : "false")
             << ",\"outOfDate\":" << (context.swapchain.outOfDate ? "true" : "false")
             << ",\"suboptimal\":" << (context.swapchain.suboptimal ? "true" : "false")
             << ",\"recreate\":" << (context.swapchain.recreate ? "true" : "false") << "}";
        wroteContext = true;
    }
    if (context.swapchainCapabilities.enabled) {
        if (wroteContext)
            line << ",";
        line << "\"swapchainCapabilities\":{\"event\":\"" << jsonEscape(context.swapchainCapabilities.event)
             << "\",\"minImageCount\":" << context.swapchainCapabilities.minImageCount
             << ",\"maxImageCount\":" << context.swapchainCapabilities.maxImageCount << ",\"currentExtent\":["
             << context.swapchainCapabilities.currentWidth << "," << context.swapchainCapabilities.currentHeight << "]"
             << ",\"minExtent\":[" << context.swapchainCapabilities.minWidth << "," << context.swapchainCapabilities.minHeight << "]"
             << ",\"maxExtent\":[" << context.swapchainCapabilities.maxWidth << "," << context.swapchainCapabilities.maxHeight << "]"
             << ",\"transferSrcSupported\":" << (context.swapchainCapabilities.transferSrcSupported ? "true" : "false") << ",";
        writeStringArray(line, "formats", context.swapchainCapabilities.formats);
        line << ",";
        writeStringArray(line, "presentModes", context.swapchainCapabilities.presentModes);
        line << ",\"selectedFormat\":\"" << jsonEscape(context.swapchainCapabilities.selectedFormat) << "\",\"selectedPresentMode\":\""
             << jsonEscape(context.swapchainCapabilities.selectedPresentMode) << "\",\"extentSource\":\""
             << jsonEscape(context.swapchainCapabilities.extentSource) << "\",\"imageCountReason\":\""
             << jsonEscape(context.swapchainCapabilities.imageCountReason)
             << "\",\"selectedImageCount\":" << context.swapchainCapabilities.selectedImageCount << "}";
    }
    line << "}}";

    if (file_.is_open()) {
        file_ << line.str() << '\n';
        file_.flush();
    }
}

} // namespace vksample
