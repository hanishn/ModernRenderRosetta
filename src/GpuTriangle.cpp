#include "vksample/GpuTriangle.hpp"

#include "vksample/Log.hpp"
#include "vksample/SceneGeometry.hpp"
#include "vksample/VulkanRendererUtils.hpp"
#include "vksample/generated/RenderGraphContract.hpp"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <algorithm>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cctype>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>

namespace vksample {
namespace {

constexpr float32 kPi = 3.14159265358979323846f;
constexpr uint32 kIndicesPerTriangle = 3;
constexpr float32 kMillisecondsPerSecond = 1000.0f;
constexpr int32 kColorChannels = 4;

struct Mat4 {
    float32 m[4][4]{};
};

struct LightingUniform {
    float32 direction[4];
    float32 params[4];
    float32 materialColor[4];
    float32 materialParams[4];
};

static_assert(sizeof(LightingUniform) == sizeof(float32) * 16);

struct CameraControls {
    float32 distance = runtime_config::kDefaultCameraDistance;
    float32 fovDegrees = runtime_config::kDefaultCameraFovDegrees;
    float32 orbitYaw = runtime_config::kDefaultCameraYawRadians;
    float32 orbitPitch = runtime_config::kDefaultCameraPitchRadians;
    bool paused = false;
};

struct LightControls {
    float32 direction[3] = {runtime_config::kDefaultLightDirectionX, runtime_config::kDefaultLightDirectionY,
                            runtime_config::kDefaultLightDirectionZ};
    float32 ambient = runtime_config::kDefaultLightAmbient;
    float32 diffuse = runtime_config::kDefaultLightDiffuse;
};

struct MaterialControls {
    float32 tint[3] = {runtime_config::kDefaultMaterialTintR, runtime_config::kDefaultMaterialTintG, runtime_config::kDefaultMaterialTintB};
    float32 textureMix = runtime_config::kDefaultMaterialTextureMix;
    float32 emissive = runtime_config::kDefaultMaterialEmissive;
};

struct VisibleFrameGpuResources {
    GpuBuffer cameraBuffer;
    GpuBuffer lightingBuffer;
    GpuBuffer instanceBuffer;
    TextureDescriptors descriptors;

    VisibleFrameGpuResources() = default;
    VisibleFrameGpuResources(const VisibleFrameGpuResources&) = delete;
    VisibleFrameGpuResources& operator=(const VisibleFrameGpuResources&) = delete;
    VisibleFrameGpuResources(VisibleFrameGpuResources&&) noexcept = default;
    VisibleFrameGpuResources& operator=(VisibleFrameGpuResources&&) noexcept = default;

    void reset() {
        descriptors.reset();
        instanceBuffer.reset();
        lightingBuffer.reset();
        cameraBuffer.reset();
    }
};

static_assert(!std::is_copy_constructible_v<VisibleFrameGpuResources>);
static_assert(!std::is_copy_assignable_v<VisibleFrameGpuResources>);
static_assert(std::is_move_constructible_v<VisibleFrameGpuResources>);
static_assert(std::is_move_assignable_v<VisibleFrameGpuResources>);

LogEventContext frameResourceLogContext(StringView event, uint32 slots, bool timestampSupported, bool readback, uint32 frameSlot = 0,
                                        bool frameSlotKnown = false) {
    LogEventContext context;
    context.frameResource.enabled = true;
    context.frameResource.event = String(event);
    context.frameResource.frameSlot = frameSlot;
    context.frameResource.frameSlotKnown = frameSlotKnown;
    context.frameResource.slots = slots;
    context.frameResource.cameraBuffers = slots;
    context.frameResource.lightingBuffers = slots;
    context.frameResource.instanceBuffers = slots;
    context.frameResource.descriptorSets = slots;
    context.frameResource.commandBuffers = slots;
    context.frameResource.imageAvailableSemaphores = slots;
    context.frameResource.renderFinishedSemaphores = slots;
    context.frameResource.inFlightFences = slots;
    context.frameResource.timestampQueryPools = timestampSupported ? slots : 0;
    context.frameResource.timestampSupported = timestampSupported;
    context.frameResource.readback = readback;
    return context;
}

const char* swapchainFormatName(VkFormat format) {
    switch (format) {
    case VK_FORMAT_B8G8R8A8_UNORM:
        return "b8g8r8a8-unorm";
    case VK_FORMAT_B8G8R8A8_SRGB:
        return "b8g8r8a8-srgb";
    case VK_FORMAT_R8G8B8A8_UNORM:
        return "r8g8b8a8-unorm";
    default:
        return "other";
    }
}

const char* presentModeName(VkPresentModeKHR presentMode) {
    switch (presentMode) {
    case VK_PRESENT_MODE_FIFO_KHR:
        return "fifo";
    case VK_PRESENT_MODE_IMMEDIATE_KHR:
        return "immediate";
    case VK_PRESENT_MODE_MAILBOX_KHR:
        return "mailbox";
    case VK_PRESENT_MODE_FIFO_RELAXED_KHR:
        return "fifo-relaxed";
    default:
        return "other";
    }
}

String surfaceFormatName(VkSurfaceFormatKHR format) {
    return String(swapchainFormatName(format.format));
}

Vector<String> surfaceFormatNames(const Vector<VkSurfaceFormatKHR>& formats) {
    Vector<String> names;
    names.reserve(formats.size());
    for (const VkSurfaceFormatKHR& format : formats) {
        names.push_back(surfaceFormatName(format));
    }
    return names;
}

Vector<String> presentModeNames(const Vector<VkPresentModeKHR>& presentModes) {
    Vector<String> names;
    names.reserve(presentModes.size());
    for (VkPresentModeKHR mode : presentModes) {
        names.push_back(presentModeName(mode));
    }
    return names;
}

LogEventContext swapchainCapabilitiesLogContext(const VkSurfaceCapabilitiesKHR& caps, const Vector<VkSurfaceFormatKHR>& formats,
                                                const Vector<VkPresentModeKHR>& presentModes, VkSurfaceFormatKHR selectedFormat,
                                                VkPresentModeKHR selectedPresentMode, StringView extentSource, uint32 selectedImageCount,
                                                StringView imageCountReason, bool transferSrcSupported) {
    LogEventContext context;
    context.swapchainCapabilities.enabled = true;
    context.swapchainCapabilities.event = "selected";
    context.swapchainCapabilities.minImageCount = caps.minImageCount;
    context.swapchainCapabilities.maxImageCount = caps.maxImageCount;
    context.swapchainCapabilities.currentWidth =
        caps.currentExtent.width == std::numeric_limits<uint32>::max() ? 0 : caps.currentExtent.width;
    context.swapchainCapabilities.currentHeight =
        caps.currentExtent.height == std::numeric_limits<uint32>::max() ? 0 : caps.currentExtent.height;
    context.swapchainCapabilities.minWidth = caps.minImageExtent.width;
    context.swapchainCapabilities.minHeight = caps.minImageExtent.height;
    context.swapchainCapabilities.maxWidth = caps.maxImageExtent.width;
    context.swapchainCapabilities.maxHeight = caps.maxImageExtent.height;
    context.swapchainCapabilities.transferSrcSupported = transferSrcSupported;
    context.swapchainCapabilities.formats = surfaceFormatNames(formats);
    context.swapchainCapabilities.presentModes = presentModeNames(presentModes);
    context.swapchainCapabilities.selectedFormat = surfaceFormatName(selectedFormat);
    context.swapchainCapabilities.selectedPresentMode = presentModeName(selectedPresentMode);
    context.swapchainCapabilities.extentSource = String(extentSource);
    context.swapchainCapabilities.imageCountReason = String(imageCountReason);
    context.swapchainCapabilities.selectedImageCount = selectedImageCount;
    return context;
}

LogEventContext swapchainLogContext(StringView event, StringView reason, VkExtent2D extent, uint32 imageCount, VkFormat format,
                                    VkPresentModeKHR presentMode, bool readbackSupported, bool minimized = false, bool outOfDate = false,
                                    bool suboptimal = false, bool recreate = false) {
    LogEventContext context;
    context.swapchain.enabled = true;
    context.swapchain.event = String(event);
    context.swapchain.reason = String(reason);
    context.swapchain.width = extent.width;
    context.swapchain.height = extent.height;
    context.swapchain.imageCount = imageCount;
    context.swapchain.format = swapchainFormatName(format);
    context.swapchain.presentMode = presentModeName(presentMode);
    context.swapchain.readbackSupported = readbackSupported;
    context.swapchain.minimized = minimized;
    context.swapchain.outOfDate = outOfDate;
    context.swapchain.suboptimal = suboptimal;
    context.swapchain.recreate = recreate;
    return context;
}

uint64 screenshotReadbackBytes(VkExtent2D extent) {
    return static_cast<uint64>(extent.width) * static_cast<uint64>(extent.height) * 4u;
}

std::filesystem::path metadataPathForImage(const std::filesystem::path& imagePath);

LogEventContext screenshotLogContext(StringView event, StringView captureKind, uint32 sequence, const std::filesystem::path& path,
                                     StringView renderMode, StringView viewPreset, VkExtent2D extent, VkFormat format, bool readback,
                                     bool metadata, bool waitForFence) {
    LogEventContext context;
    context.screenshot.enabled = true;
    context.screenshot.event = String(event);
    context.screenshot.captureKind = String(captureKind);
    context.screenshot.sequence = sequence;
    context.screenshot.path = path.string();
    context.screenshot.metadataPath = path.empty() ? String() : metadataPathForImage(path).string();
    context.screenshot.renderMode = String(renderMode);
    context.screenshot.viewPreset = String(viewPreset);
    context.screenshot.width = extent.width;
    context.screenshot.height = extent.height;
    context.screenshot.format = swapchainFormatName(format);
    context.screenshot.readbackBytes = screenshotReadbackBytes(extent);
    context.screenshot.readback = readback;
    context.screenshot.metadata = metadata;
    context.screenshot.waitForFence = waitForFence;
    return context;
}

enum class RenderMode : uint32 {
    Lit = runtime_config::kRenderModeLitIndex,
    Albedo = runtime_config::kRenderModeAlbedoIndex,
    Normal = runtime_config::kRenderModeNormalIndex,
    Uv = runtime_config::kRenderModeUvIndex,
};

struct WindowState {
    Logger* logger = nullptr;
    String scene;
    String viewPreset = runtime_config::kDefaultViewPresetName;
    CameraControls camera;
    LightControls light;
    MaterialControls material;
    RenderMode renderMode = RenderMode::Lit;
    bool closeRequested = false;
    bool framebufferResized = false;
    bool minimized = false;
    bool screenshotRequested = false;
    bool animationStepRequested = false;
    bool isolateInput = false;
    bool statsHudEnabled = false;
    HWND statsHudWindow = nullptr;
    HBRUSH statsHudBrush = nullptr;
    uint32 screenshotSequence = 0;
    uint32 width = 0;
    uint32 height = 0;
};

struct ScriptedInputEvent {
    int32 frame = 1;
    String keyName;
    WPARAM key = 0;
};

struct ScriptedResizeEvent {
    int32 frame = 1;
    int32 width = 960;
    int32 height = 640;
};

String validationSeverityName(VkDebugUtilsMessageSeverityFlagBitsEXT severity) {
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT)
        return "error";
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT)
        return "warning";
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_INFO_BIT_EXT)
        return "info";
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_VERBOSE_BIT_EXT)
        return "verbose";
    return "unknown";
}

String validationMessageTypeName(VkDebugUtilsMessageTypeFlagsEXT type) {
    Vector<String> names;
    if (type & VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT)
        names.push_back("general");
    if (type & VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT)
        names.push_back("validation");
    if (type & VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT)
        names.push_back("performance");
    if (names.empty())
        return "unknown";
    String joined = names.front();
    for (size_t i = 1; i < names.size(); ++i) {
        joined += "+";
        joined += names[i];
    }
    return joined;
}

struct TimestampQuerySupport {
    bool supported = false;
    uint32 validBits = 0;
    float32 periodNanoseconds = 0.0f;
};

TimestampQuerySupport timestampQuerySupport(VkFns& f, VkPhysicalDevice gpu, uint32 queueFamily, const VkPhysicalDeviceProperties& props) {
    uint32 count = 0;
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, nullptr);
    Vector<VkQueueFamilyProperties> families(count);
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, families.data());
    TimestampQuerySupport support{};
    if (queueFamily < count) {
        support.validBits = families[queueFamily].timestampValidBits;
    }
    support.periodNanoseconds = props.limits.timestampPeriod;
    support.supported = support.validBits > 0 && support.periodNanoseconds > 0.0f;
    return support;
}

String physicalDeviceTypeName(VkPhysicalDeviceType type) {
    switch (type) {
    case VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU:
        return "integrated-gpu";
    case VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU:
        return "discrete-gpu";
    case VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU:
        return "virtual-gpu";
    case VK_PHYSICAL_DEVICE_TYPE_CPU:
        return "cpu";
    case VK_PHYSICAL_DEVICE_TYPE_OTHER:
        return "other";
    default:
        return "unknown";
    }
}

LogEventContext deviceLogContext(VkFns& f, VkPhysicalDevice gpu, const VkPhysicalDeviceProperties& props, uint32 queueFamily, bool present,
                                 const TimestampQuerySupport& timestampSupport) {
    uint32 queueFamilyCount = 0;
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &queueFamilyCount, nullptr);
    Vector<VkQueueFamilyProperties> families(queueFamilyCount);
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &queueFamilyCount, families.data());
    VkPhysicalDeviceFeatures features{};
    f.GetPhysicalDeviceFeatures(gpu, &features);

    LogEventContext context;
    context.device.enabled = true;
    context.device.event = "selected";
    context.device.name = props.deviceName;
    context.device.type = physicalDeviceTypeName(props.deviceType);
    context.device.vendorId = props.vendorID;
    context.device.deviceId = props.deviceID;
    context.device.apiVersion = props.apiVersion;
    context.device.driverVersion = props.driverVersion;
    context.device.queueFamily = queueFamily;
    context.device.queueCount = queueFamily < queueFamilyCount ? families[queueFamily].queueCount : 0;
    context.device.graphics = queueFamily < queueFamilyCount && ((families[queueFamily].queueFlags & VK_QUEUE_GRAPHICS_BIT) != 0);
    context.device.present = present;
    context.device.timestampSupported = timestampSupport.supported;
    context.device.timestampValidBits = timestampSupport.validBits;
    context.device.timestampPeriodNanoseconds = timestampSupport.periodNanoseconds;
    context.device.geometryShader = features.geometryShader == VK_TRUE;
    context.device.samplerAnisotropy = features.samplerAnisotropy == VK_TRUE;
    context.device.fillModeNonSolid = features.fillModeNonSolid == VK_TRUE;
    return context;
}

void logSelectedDevice(Logger& logger, VkFns& f, VkPhysicalDevice gpu, const VkPhysicalDeviceProperties& props, uint32 queueFamily,
                       bool present, const TimestampQuerySupport& timestampSupport) {
    logger.event(LogSeverity::Info, LogCategory::RendererDeviceAdapter,
                 String(runtime_config::kDiagnosticDeviceSelectedPrefix) + props.deviceName,
                 deviceLogContext(f, gpu, props, queueFamily, present, timestampSupport));
}

bool readTimestampFrameMs(VkFns& f, VkDevice device, const FrameSyncResources& frame, const TimestampQuerySupport& support,
                          float32& frameMs) {
    if (!support.supported || !frame.timestampSubmitted || !frame.timestampQueryPool) {
        return false;
    }
    Array<uint64, 4> results{};
    const VkResult result =
        f.GetQueryPoolResults(device, frame.timestampQueryPool.get(), 0, 2, sizeof(uint64) * results.size(), results.data(),
                              sizeof(uint64) * 2, VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WITH_AVAILABILITY_BIT);
    if (result != VK_SUCCESS && result != VK_NOT_READY) {
        throw std::runtime_error("vkGetQueryPoolResults failed with VkResult " + std::to_string(result));
    }
    if (results[1] == 0 || results[3] == 0 || results[2] < results[0]) {
        return false;
    }
    const uint64 elapsedTicks = results[2] - results[0];
    const float64 elapsedNanoseconds = static_cast<float64>(elapsedTicks) * static_cast<float64>(support.periodNanoseconds);
    frameMs = static_cast<float32>(elapsedNanoseconds / 1000000.0);
    return true;
}

void logValidationStatus(Logger& logger, bool requested, bool validationEnabled, bool debugUtilsAvailable, bool debugMessengerCreated) {
    LogEventContext context;
    context.validation.enabled = true;
    context.validation.requested = requested;
    context.validation.validationEnabled = validationEnabled;
    context.validation.debugUtilsAvailable = debugUtilsAvailable;
    context.validation.debugMessengerCreated = debugMessengerCreated;
    context.validation.layerName = "VK_LAYER_KHRONOS_validation";
    const String state = validationEnabled ? runtime_config::kDiagnosticValidationEnabled
                                           : (requested ? runtime_config::kDiagnosticValidationUnavailable
                                                        : runtime_config::kDiagnosticValidationNotRequested);
    logger.event(LogSeverity::Info, LogCategory::RendererValidationStatus,
                 String(runtime_config::kDiagnosticValidationStatusPrefix) + state, context);
}

RenderMode renderModeFromString(const String& value) {
    for (uint32 index = 0; index < runtime_config::kRenderModeCount; ++index) {
        if (value == runtime_config::kRenderModes[index]) {
            return static_cast<RenderMode>(index);
        }
    }
    return RenderMode::Lit;
}

const char* renderModeName(RenderMode mode) {
    return runtime_config::renderModeName(static_cast<uint32>(mode));
}

bool renderModeForInputKey(WPARAM key, RenderMode& outMode) {
    uint32 renderModeIndex = runtime_config::kRenderModeDefaultIndex;
    if (!runtime_config::renderModeIndexForKey(static_cast<int32>(key), renderModeIndex)) {
        return false;
    }
    outMode = static_cast<RenderMode>(renderModeIndex);
    return true;
}

PipelineVariantKind pipelineVariantKindForRenderMode(RenderMode mode) {
    return mode == RenderMode::Lit ? PipelineVariantKind::SceneColorDepth : PipelineVariantKind::SceneInspectionColorDepth;
}

vksample::generated::render_graph::PipelineVariantHandle pipelineVariantHandle(PipelineVariantKind kind) {
    namespace contract = vksample::generated::render_graph;
    switch (kind) {
    case PipelineVariantKind::SceneColorDepth:
        return contract::PipelineVariantHandle::SceneColorDepth;
    case PipelineVariantKind::SceneInspectionColorDepth:
        return contract::PipelineVariantHandle::SceneInspectionColorDepth;
    }
    return contract::PipelineVariantHandle::Count;
}

StringView pipelineVariantMetadataName(PipelineVariantKind kind) {
    namespace contract = vksample::generated::render_graph;
    return contract::pipelineVariantId(pipelineVariantHandle(kind));
}

StringView frameGraphPassForFrameGraphMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::frameGraphPassId(contract::FrameGraphPassHandle::SceneColorDepth);
}

StringView renderGraphPassForFrameGraphMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::renderGraphPassIdForFrameGraphPass(contract::FrameGraphPassHandle::SceneColorDepth);
}

StringView asyncSchedulerDefaultPassForMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::passId(contract::PassHandle::StatsPrepare);
}

StringView asyncSchedulerDefaultQueueForMetadata() {
    namespace contract = vksample::generated::render_graph;
    const auto entry = contract::asyncSchedulerDefaultEntryForPass(contract::PassHandle::StatsPrepare);
    return contract::queueId(entry.queue);
}

StringView asyncSchedulerDefaultFallbackQueueForMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::asyncDefaultFallbackQueueIdForPass(contract::PassHandle::StatsPrepare);
}

bool asyncSchedulerEnabledByDefaultForMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::asyncEnabledByDefault(contract::PassHandle::StatsPrepare);
}

StringView asyncSchedulerDefaultModeForMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::asyncDefaultModeForPass(contract::PassHandle::StatsPrepare);
}

StringView asyncSchedulerDefaultReasonForMetadata() {
    namespace contract = vksample::generated::render_graph;
    return contract::asyncDefaultReasonForPass(contract::PassHandle::StatsPrepare);
}

float32 renderModeCode(RenderMode mode) {
    return static_cast<float32>(static_cast<uint32>(mode));
}

String formatCameraControls(const CameraControls& camera) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2) << runtime_config::kDiagnosticCameraDistanceSummaryPrefix << camera.distance
        << runtime_config::kDiagnosticCameraFovSummaryPrefix << camera.fovDegrees << runtime_config::kDiagnosticCameraYawSummaryPrefix
        << camera.orbitYaw << runtime_config::kDiagnosticCameraPitchSummaryPrefix << camera.orbitPitch
        << runtime_config::kDiagnosticCameraPausedSummaryPrefix
        << (camera.paused ? runtime_config::kDiagnosticBooleanTrue : runtime_config::kDiagnosticBooleanFalse);
    return out.str();
}

void logCameraControls(WindowState& state, const char* reason) {
    if (!state.logger)
        return;
    LogEventContext context;
    context.camera.enabled = true;
    context.camera.viewPreset = state.viewPreset;
    context.camera.distance = state.camera.distance;
    context.camera.fovDegrees = state.camera.fovDegrees;
    context.camera.yaw = state.camera.orbitYaw;
    context.camera.pitch = state.camera.orbitPitch;
    context.camera.paused = state.camera.paused;
    state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                        String(runtime_config::kDiagnosticCameraStatePrefix) + reason + runtime_config::kDiagnosticControlSummarySeparator +
                            formatCameraControls(state.camera),
                        context);
}

void applyCameraPreset(WindowState& state, const char* name, float32 yaw, float32 pitch) {
    state.viewPreset = name;
    state.camera.orbitYaw = yaw;
    state.camera.orbitPitch = pitch;
    if (state.logger) {
        LogEventContext context;
        context.camera.enabled = true;
        context.camera.viewPreset = state.viewPreset;
        context.camera.distance = state.camera.distance;
        context.camera.fovDegrees = state.camera.fovDegrees;
        context.camera.yaw = state.camera.orbitYaw;
        context.camera.pitch = state.camera.orbitPitch;
        context.camera.paused = state.camera.paused;
        state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                            String(runtime_config::kDiagnosticCameraPresetPrefix) + name +
                                runtime_config::kDiagnosticControlSummarySeparator + formatCameraControls(state.camera),
                            context);
    }
}

bool applyCameraPresetForInputKey(WindowState& state, WPARAM key) {
    uint32 viewPresetIndex = runtime_config::kViewPresetInputBindingCount;
    if (!runtime_config::viewPresetIndexForKey(static_cast<int32>(key), viewPresetIndex)) {
        return false;
    }
    const runtime_config::ViewPresetConfig& preset = runtime_config::kViewPresets[viewPresetIndex];
    applyCameraPreset(state, preset.name, preset.yaw, preset.pitch);
    return true;
}

bool applyCameraInputAction(WindowState& state, WPARAM key) {
    runtime_config::CameraInputActionHandle action = runtime_config::CameraInputActionHandle::Count;
    if (!runtime_config::cameraInputActionForKey(static_cast<int32>(key), action)) {
        return false;
    }
    switch (action) {
    case runtime_config::CameraInputActionHandle::OrbitLeft:
        state.viewPreset = "custom";
        state.camera.orbitYaw -= runtime_config::kCameraOrbitStepRadians;
        return true;
    case runtime_config::CameraInputActionHandle::OrbitRight:
        state.viewPreset = "custom";
        state.camera.orbitYaw += runtime_config::kCameraOrbitStepRadians;
        return true;
    case runtime_config::CameraInputActionHandle::OrbitUp:
        state.viewPreset = "custom";
        state.camera.orbitPitch = std::clamp(state.camera.orbitPitch - runtime_config::kCameraOrbitStepRadians,
                                             runtime_config::kCameraPitchMinRadians, runtime_config::kCameraPitchMaxRadians);
        return true;
    case runtime_config::CameraInputActionHandle::OrbitDown:
        state.viewPreset = "custom";
        state.camera.orbitPitch = std::clamp(state.camera.orbitPitch + runtime_config::kCameraOrbitStepRadians,
                                             runtime_config::kCameraPitchMinRadians, runtime_config::kCameraPitchMaxRadians);
        return true;
    case runtime_config::CameraInputActionHandle::ZoomIn:
        state.camera.distance = std::max(runtime_config::kCameraDistanceMin, state.camera.distance - runtime_config::kCameraDistanceStep);
        return true;
    case runtime_config::CameraInputActionHandle::ZoomOut:
        state.camera.distance = std::min(runtime_config::kCameraDistanceMax, state.camera.distance + runtime_config::kCameraDistanceStep);
        return true;
    case runtime_config::CameraInputActionHandle::FovWider:
        state.camera.fovDegrees =
            std::min(runtime_config::kCameraFovMaxDegrees, state.camera.fovDegrees + runtime_config::kCameraFovStepDegrees);
        return true;
    case runtime_config::CameraInputActionHandle::FovNarrower:
        state.camera.fovDegrees =
            std::max(runtime_config::kCameraFovMinDegrees, state.camera.fovDegrees - runtime_config::kCameraFovStepDegrees);
        return true;
    case runtime_config::CameraInputActionHandle::Reset:
        state.viewPreset = runtime_config::kDefaultViewPresetName;
        state.camera = CameraControls{};
        return true;
    case runtime_config::CameraInputActionHandle::Count:
        break;
    }
    return false;
}

CameraControls cameraControlsFromViewPreset(const String& value) {
    CameraControls camera{};
    for (const auto& preset : runtime_config::kViewPresets) {
        if (value == preset.name) {
            camera.orbitYaw = preset.yaw;
            camera.orbitPitch = preset.pitch;
            break;
        }
    }
    return camera;
}

CameraControls cameraControlsFromOptions(const GpuRunOptions& options) {
    CameraControls camera = cameraControlsFromViewPreset(options.viewPreset);
    camera.distance = options.cameraDistance;
    camera.fovDegrees = options.cameraFovDegrees;
    if (options.hasCameraYaw) {
        camera.orbitYaw = options.cameraYawRadians;
    }
    if (options.hasCameraPitch) {
        camera.orbitPitch = options.cameraPitchRadians;
    }
    return camera;
}

String effectiveViewPreset(const GpuRunOptions& options) {
    return (options.hasCameraYaw || options.hasCameraPitch) ? String("custom") : options.viewPreset;
}

void logRenderMode(WindowState& state, const char* reason) {
    if (!state.logger)
        return;
    LogEventContext context;
    context.render.enabled = true;
    context.render.reason = reason;
    context.render.renderMode = renderModeName(state.renderMode);
    context.render.viewPreset = state.viewPreset;
    state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                        String(runtime_config::kDiagnosticRenderModeStatePrefix) + reason +
                            runtime_config::kDiagnosticControlSummarySeparator + renderModeName(state.renderMode),
                        context);
}

LightControls lightControlsFromOptions(const GpuRunOptions& options) {
    LightControls light{};
    light.direction[0] = options.lightDirection[0];
    light.direction[1] = options.lightDirection[1];
    light.direction[2] = options.lightDirection[2];
    light.ambient = options.lightAmbient;
    light.diffuse = options.lightDiffuse;
    return light;
}

MaterialControls materialControlsFromOptions(const GpuRunOptions& options) {
    MaterialControls material{};
    material.tint[0] = std::clamp(options.materialTint[0], runtime_config::kMaterialTintMin, runtime_config::kMaterialTintMax);
    material.tint[1] = std::clamp(options.materialTint[1], runtime_config::kMaterialTintMin, runtime_config::kMaterialTintMax);
    material.tint[2] = std::clamp(options.materialTint[2], runtime_config::kMaterialTintMin, runtime_config::kMaterialTintMax);
    material.textureMix =
        std::clamp(options.materialTextureMix, runtime_config::kMaterialTextureMixMin, runtime_config::kMaterialTextureMixMax);
    material.emissive = std::clamp(options.materialEmissive, runtime_config::kMaterialEmissiveMin, runtime_config::kMaterialEmissiveMax);
    return material;
}

String formatLightControls(const LightControls& light) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2) << runtime_config::kDiagnosticLightDirectionSummaryPrefix << light.direction[0]
        << runtime_config::kDiagnosticVectorComponentSeparator << light.direction[1] << runtime_config::kDiagnosticVectorComponentSeparator
        << light.direction[2] << runtime_config::kDiagnosticLightAmbientSummaryPrefix << light.ambient
        << runtime_config::kDiagnosticLightDiffuseSummaryPrefix << light.diffuse;
    return out.str();
}

String formatMaterialControls(const MaterialControls& material) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2) << runtime_config::kDiagnosticMaterialTintSummaryPrefix << material.tint[0]
        << runtime_config::kDiagnosticVectorComponentSeparator << material.tint[1] << runtime_config::kDiagnosticVectorComponentSeparator
        << material.tint[2] << runtime_config::kDiagnosticMaterialTextureMixSummaryPrefix << material.textureMix
        << runtime_config::kDiagnosticMaterialEmissiveSummaryPrefix << material.emissive;
    return out.str();
}

uint32 textureSetIndexForMaterial(uint32 materialId) {
    return runtime_config::kMaterialPresets[materialId % MaterialPresetCount].textureSetIndex;
}

uint32 textureAtlasXForSet(uint32 textureSetIndex) {
    return textureSetIndex % TextureAtlasColumns;
}

uint32 textureAtlasYForSet(uint32 textureSetIndex) {
    return textureSetIndex / TextureAtlasColumns;
}

uint32 sceneMaterialIdCount(const SceneGeometry& geometry) {
    uint32 maxId = 0;
    for (const SceneInstance& instance : geometry.instances) {
        maxId = std::max(maxId, instance.materialId);
    }
    return std::min(maxId + 1, MaterialPresetCount);
}

void logLightControls(WindowState& state, const char* reason) {
    if (!state.logger)
        return;
    LogEventContext context;
    context.light.enabled = true;
    context.light.reason = reason;
    context.light.directionX = state.light.direction[0];
    context.light.directionY = state.light.direction[1];
    context.light.directionZ = state.light.direction[2];
    context.light.ambient = state.light.ambient;
    context.light.diffuse = state.light.diffuse;
    state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                        String(runtime_config::kDiagnosticLightStatePrefix) + reason + runtime_config::kDiagnosticControlSummarySeparator +
                            formatLightControls(state.light),
                        context);
}

bool applyLightInputAction(WindowState& state, WPARAM key) {
    runtime_config::LightInputActionHandle action = runtime_config::LightInputActionHandle::Count;
    if (!runtime_config::lightInputActionForKey(static_cast<int32>(key), action)) {
        return false;
    }
    switch (action) {
    case runtime_config::LightInputActionHandle::LightYPlus:
        state.light.direction[1] += runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::LightYMinus:
        state.light.direction[1] -= runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::LightXMinus:
        state.light.direction[0] -= runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::LightXPlus:
        state.light.direction[0] += runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::LightZPlus:
        state.light.direction[2] += runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::LightZMinus:
        state.light.direction[2] -= runtime_config::kLightStep;
        return true;
    case runtime_config::LightInputActionHandle::AmbientDown:
        state.light.ambient = std::max(runtime_config::kLightMin, state.light.ambient - runtime_config::kLightStep);
        return true;
    case runtime_config::LightInputActionHandle::AmbientUp:
        state.light.ambient = std::min(runtime_config::kLightMax, state.light.ambient + runtime_config::kLightStep);
        return true;
    case runtime_config::LightInputActionHandle::DiffuseDown:
        state.light.diffuse = std::max(runtime_config::kLightMin, state.light.diffuse - runtime_config::kLightStep);
        return true;
    case runtime_config::LightInputActionHandle::DiffuseUp:
        state.light.diffuse = std::min(runtime_config::kLightMax, state.light.diffuse + runtime_config::kLightStep);
        return true;
    case runtime_config::LightInputActionHandle::Count:
        break;
    }
    return false;
}

bool applyCaptureInputAction(WindowState& state, WPARAM key) {
    runtime_config::CaptureInputActionHandle action = runtime_config::CaptureInputActionHandle::Count;
    if (!runtime_config::captureInputActionForKey(static_cast<int32>(key), action)) {
        return false;
    }
    switch (action) {
    case runtime_config::CaptureInputActionHandle::Screenshot:
        state.screenshotRequested = true;
        ++state.screenshotSequence;
        if (state.logger) {
            LogEventContext context =
                screenshotLogContext(runtime_config::kDiagnosticScreenshotWindowHotkeyRequestEvent,
                                     runtime_config::kDiagnosticScreenshotWindowHotkeyRequestKind, state.screenshotSequence, {},
                                     renderModeName(state.renderMode), state.viewPreset, {}, VK_FORMAT_UNDEFINED, false, false, false);
            state.logger->event(
                LogSeverity::Info, LogCategory::AppLifecycle,
                String(runtime_config::kDiagnosticScreenshotRequestedCapturePrefix) + std::to_string(state.screenshotSequence), context);
        }
        return true;
    case runtime_config::CaptureInputActionHandle::Count:
        break;
    }
    return false;
}

bool applyWindowInputAction(WindowState& state, HWND hwnd, WPARAM key) {
    runtime_config::WindowInputActionHandle action = runtime_config::WindowInputActionHandle::Count;
    if (!runtime_config::windowInputActionForKey(static_cast<int32>(key), action)) {
        return false;
    }
    switch (action) {
    case runtime_config::WindowInputActionHandle::Close:
        state.closeRequested = true;
        DestroyWindow(hwnd);
        return true;
    case runtime_config::WindowInputActionHandle::Count:
        break;
    }
    return false;
}

void logMaterialControls(WindowState& state, const char* reason) {
    if (!state.logger)
        return;
    LogEventContext context;
    context.material.enabled = true;
    context.material.reason = reason;
    context.material.tintR = state.material.tint[0];
    context.material.tintG = state.material.tint[1];
    context.material.tintB = state.material.tint[2];
    context.material.textureMix = state.material.textureMix;
    context.material.emissive = state.material.emissive;
    state.logger->event(LogSeverity::Info, LogCategory::RendererMaterialState,
                        String(runtime_config::kDiagnosticMaterialPrefix) + reason + runtime_config::kDiagnosticControlSummarySeparator +
                            formatMaterialControls(state.material),
                        context);
}

void logMaterialPreset(Logger& logger, uint32 presetId, const MaterialControls& material) {
    const uint32 textureSetIndex = textureSetIndexForMaterial(presetId);
    LogEventContext context;
    context.material.enabled = true;
    context.material.reason = String(runtime_config::kDiagnosticMaterialPresetReasonPrefix) + std::to_string(presetId);
    context.material.tintR = material.tint[0];
    context.material.tintG = material.tint[1];
    context.material.tintB = material.tint[2];
    context.material.textureMix = material.textureMix;
    context.material.emissive = material.emissive;
    context.material.textureSetEnabled = true;
    context.material.textureSetIndex = textureSetIndex;
    context.material.textureAtlasX = textureAtlasXForSet(textureSetIndex);
    context.material.textureAtlasY = textureAtlasYForSet(textureSetIndex);
    context.material.textureAtlasColumns = TextureAtlasColumns;
    context.material.textureAtlasRows = TextureAtlasRows;
    logger.event(LogSeverity::Info, LogCategory::RendererMaterialState,
                 String(runtime_config::kDiagnosticMaterialPresetPrefix) + std::to_string(presetId) +
                     runtime_config::kDiagnosticMaterialPresetSeparator + formatMaterialControls(material) +
                     runtime_config::kDiagnosticMaterialTextureSetPrefix + std::to_string(textureSetIndex) +
                     runtime_config::kDiagnosticMaterialAtlasTilePrefix + std::to_string(context.material.textureAtlasX) +
                     runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(context.material.textureAtlasY),
                 context);
}

void logMaterialPresets(Logger& logger) {
    for (uint32 presetId = 0; presetId < MaterialPresetCount; ++presetId) {
        const auto& preset = runtime_config::kMaterialPresets[presetId];
        logMaterialPreset(logger, presetId,
                          MaterialControls{{preset.tint[0], preset.tint[1], preset.tint[2]}, preset.textureMix, preset.emissive});
    }
}

void logAnimationControls(WindowState& state, const char* animationState, bool stepRequested) {
    if (!state.logger)
        return;
    LogEventContext context;
    context.animation.enabled = true;
    context.animation.state = animationState;
    context.animation.paused = state.camera.paused;
    context.animation.stepRequested = stepRequested;
    state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                        String(runtime_config::kDiagnosticAnimationStatePrefix) + animationState, context);
}

bool applyAnimationInputAction(WindowState& state, WPARAM key) {
    runtime_config::AnimationInputActionHandle action = runtime_config::AnimationInputActionHandle::Count;
    if (!runtime_config::animationInputActionForKey(static_cast<int32>(key), action)) {
        return false;
    }
    switch (action) {
    case runtime_config::AnimationInputActionHandle::PauseToggle:
        state.camera.paused = !state.camera.paused;
        logAnimationControls(
            state, state.camera.paused ? runtime_config::kDiagnosticAnimationPausedState : runtime_config::kDiagnosticAnimationResumedState,
            false);
        return true;
    case runtime_config::AnimationInputActionHandle::Step:
        if (state.camera.paused) {
            state.animationStepRequested = true;
            logAnimationControls(state, runtime_config::kDiagnosticAnimationStepRequestedState, true);
        } else {
            logAnimationControls(state, runtime_config::kDiagnosticAnimationStepIgnoredWhileRunningState, false);
        }
        return true;
    case runtime_config::AnimationInputActionHandle::Count:
        break;
    }
    return false;
}

std::wstring toWideAscii(const String& value) {
    return std::wstring(value.begin(), value.end());
}

String formatWindowTitle(const WindowState& state) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2) << runtime_config::kInteractiveWindowTitlePrefix
        << runtime_config::kInteractiveWindowTitleSeparator << (state.scene.empty() ? runtime_config::kFallbackSceneName : state.scene)
        << runtime_config::kInteractiveWindowTitleSeparator << renderModeName(state.renderMode)
        << runtime_config::kInteractiveWindowTitleSeparator << runtime_config::kAnimationTitleLabel
        << runtime_config::kDiagnosticWindowTitleTokenSeparator
        << (state.camera.paused ? runtime_config::kAnimationPausedLabel : runtime_config::kAnimationRunningLabel)
        << runtime_config::kInteractiveWindowTitleSeparator << runtime_config::kCameraDistanceTitleLabel << state.camera.distance
        << runtime_config::kDiagnosticWindowTitleTokenSeparator << runtime_config::kCameraFovTitleLabel << state.camera.fovDegrees
        << runtime_config::kDiagnosticWindowTitleTokenSeparator << runtime_config::kCameraYawTitleLabel << state.camera.orbitYaw
        << runtime_config::kDiagnosticWindowTitleTokenSeparator << runtime_config::kCameraPitchTitleLabel << state.camera.orbitPitch
        << runtime_config::kInteractiveWindowTitleSeparator << runtime_config::kLightAmbientTitleLabel << state.light.ambient
        << runtime_config::kDiagnosticWindowTitleTokenSeparator << runtime_config::kLightDiffuseTitleLabel << state.light.diffuse;
    return out.str();
}

void updateWindowTitle(HWND hwnd, const WindowState& state) {
    if (state.statsHudEnabled) {
        return;
    }
    const std::wstring title = toWideAscii(formatWindowTitle(state));
    SetWindowTextW(hwnd, title.c_str());
}

bool applyGeneratedInputDispatch(WindowState& state, HWND hwnd, WPARAM key, const char* logReason) {
    runtime_config::InputDispatchRoute route = runtime_config::InputDispatchRoute::Count;
    if (!runtime_config::inputDispatchRouteForKey(static_cast<int32>(key), route)) {
        return false;
    }

    switch (route) {
    case runtime_config::InputDispatchRoute::RenderMode: {
        RenderMode inputRenderMode = state.renderMode;
        if (!renderModeForInputKey(key, inputRenderMode)) {
            return false;
        }
        state.renderMode = inputRenderMode;
        logRenderMode(state, logReason);
        updateWindowTitle(hwnd, state);
        return true;
    }
    case runtime_config::InputDispatchRoute::CameraView:
        if (applyCameraPresetForInputKey(state, key)) {
            updateWindowTitle(hwnd, state);
            return true;
        }
        return false;
    case runtime_config::InputDispatchRoute::CameraAction:
        if (applyCameraInputAction(state, key)) {
            logCameraControls(state, logReason);
            updateWindowTitle(hwnd, state);
            return true;
        }
        return false;
    case runtime_config::InputDispatchRoute::AnimationAction:
        if (applyAnimationInputAction(state, key)) {
            updateWindowTitle(hwnd, state);
            return true;
        }
        return false;
    case runtime_config::InputDispatchRoute::LightAction:
        if (applyLightInputAction(state, key)) {
            logLightControls(state, logReason);
            updateWindowTitle(hwnd, state);
            return true;
        }
        return false;
    case runtime_config::InputDispatchRoute::CaptureAction:
        return applyCaptureInputAction(state, key);
    case runtime_config::InputDispatchRoute::WindowAction:
        return applyWindowInputAction(state, hwnd, key);
    case runtime_config::InputDispatchRoute::Count:
        break;
    }
    return false;
}

COLORREF statsHudTextColor() {
    return RGB(runtime_config::kStatsHudTextColorR, runtime_config::kStatsHudTextColorG, runtime_config::kStatsHudTextColorB);
}

COLORREF statsHudBackgroundColor() {
    return RGB(runtime_config::kStatsHudBackgroundColorR, runtime_config::kStatsHudBackgroundColorG,
               runtime_config::kStatsHudBackgroundColorB);
}

HWND createStatsHudWindow(HWND parent, HINSTANCE instanceHandle) {
    HWND hwnd = CreateWindowExW(0, L"STATIC", L"", WS_CHILD | WS_VISIBLE | SS_LEFT | SS_CENTERIMAGE, runtime_config::kStatsHudOverlayX,
                                runtime_config::kStatsHudOverlayY, runtime_config::kStatsHudOverlayWidth,
                                runtime_config::kStatsHudOverlayHeight, parent, nullptr, instanceHandle, nullptr);
    if (!hwnd) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorStatsHudOverlayCreateFailed);
    }
    SendMessageW(hwnd, WM_SETFONT, reinterpret_cast<WPARAM>(GetStockObject(DEFAULT_GUI_FONT)), TRUE);
    return hwnd;
}

String formatHudNumber(float32 value, uint32 precision) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(static_cast<int>(precision)) << value;
    return out.str();
}

struct StatsHudSample {
    float32 fps = 0.0f;
    float32 cpuFrameMs = 0.0f;
    float32 gpuFrameMs = 0.0f;
    bool gpuTimestampValid = false;
};

struct StatsHudDerivedValues {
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

void appendStatsHudSample(Vector<StatsHudSample>& samples, float32 cpuFrameMs, float32 gpuFrameMs, bool gpuTimestampValid) {
    if (samples.size() >= runtime_config::kStatsHudSampleWindowFrames) {
        samples.erase(samples.begin());
    }
    samples.push_back({
        cpuFrameMs > 0.0f ? kMillisecondsPerSecond / cpuFrameMs : 0.0f,
        cpuFrameMs,
        gpuTimestampValid ? gpuFrameMs : 0.0f,
        gpuTimestampValid,
    });
}

StatsHudDerivedValues makeStatsHudDerivedValues(uint32 frameIndex, uint32 triangleCount, float32 cpuFrameMs, float32 gpuFrameMs,
                                                bool gpuTimestampValid, const Vector<StatsHudSample>& samples) {
    StatsHudDerivedValues values{};
    values.frame = frameIndex;
    values.triangles = triangleCount;
    values.fps = cpuFrameMs > 0.0f ? kMillisecondsPerSecond / cpuFrameMs : 0.0f;
    values.cpuFrameMs = cpuFrameMs;
    values.gpuFrameMs = gpuTimestampValid ? gpuFrameMs : 0.0f;
    values.gpuTimestampValid = gpuTimestampValid;
    values.sampleCount = static_cast<uint32>(samples.size());
    if (samples.empty()) {
        return values;
    }

    float32 fpsSum = 0.0f;
    float32 cpuSum = 0.0f;
    float32 gpuSum = 0.0f;
    values.fpsMinimum = samples.front().fps;
    values.fpsMaximum = samples.front().fps;
    values.cpuFrameMinimumMs = samples.front().cpuFrameMs;
    values.cpuFrameMaximumMs = samples.front().cpuFrameMs;
    bool initializedGpuRange = false;

    for (const auto& sample : samples) {
        fpsSum += sample.fps;
        values.fpsMinimum = std::min(values.fpsMinimum, sample.fps);
        values.fpsMaximum = std::max(values.fpsMaximum, sample.fps);
        cpuSum += sample.cpuFrameMs;
        values.cpuFrameMinimumMs = std::min(values.cpuFrameMinimumMs, sample.cpuFrameMs);
        values.cpuFrameMaximumMs = std::max(values.cpuFrameMaximumMs, sample.cpuFrameMs);
        if (sample.gpuTimestampValid) {
            gpuSum += sample.gpuFrameMs;
            if (!initializedGpuRange) {
                values.gpuFrameMinimumMs = sample.gpuFrameMs;
                values.gpuFrameMaximumMs = sample.gpuFrameMs;
                initializedGpuRange = true;
            } else {
                values.gpuFrameMinimumMs = std::min(values.gpuFrameMinimumMs, sample.gpuFrameMs);
                values.gpuFrameMaximumMs = std::max(values.gpuFrameMaximumMs, sample.gpuFrameMs);
            }
            ++values.gpuSampleCount;
        }
    }

    const float32 sampleCount = static_cast<float32>(samples.size());
    values.fpsAverage = fpsSum / sampleCount;
    values.cpuFrameAverageMs = cpuSum / sampleCount;
    if (values.gpuSampleCount > 0) {
        values.gpuFrameAverageMs = gpuSum / static_cast<float32>(values.gpuSampleCount);
    }
    return values;
}

bool statsHudMetricValue(const runtime_config::StatsHudMetricConfig& metric, const StatsHudDerivedValues& values, float32& value) {
    const StringView source(metric.source);
    const StringView aggregation(metric.aggregation);
    if (aggregation == runtime_config::kStatsHudMetricAggregationInstant) {
        if (source == runtime_config::kStatsHudMetricSourceFps) {
            value = values.fps;
        } else if (source == runtime_config::kStatsHudMetricSourceTriangles) {
            value = static_cast<float32>(values.triangles);
        } else if (source == runtime_config::kStatsHudMetricSourceCpuMs) {
            value = values.cpuFrameMs;
        } else if (source == runtime_config::kStatsHudMetricSourceGpuMs) {
            if (!values.gpuTimestampValid) {
                return false;
            }
            value = values.gpuFrameMs;
        } else if (source == runtime_config::kStatsHudMetricSourceFrame) {
            value = static_cast<float32>(values.frame);
        } else {
            return false;
        }
        return true;
    }
    if (source == runtime_config::kStatsHudMetricSourceFps) {
        if (aggregation == runtime_config::kStatsHudMetricAggregationAverage) {
            value = values.fpsAverage;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMinimum) {
            value = values.fpsMinimum;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMaximum) {
            value = values.fpsMaximum;
        } else {
            return false;
        }
        return values.sampleCount > 0;
    }
    if (source == runtime_config::kStatsHudMetricSourceCpuMs) {
        if (aggregation == runtime_config::kStatsHudMetricAggregationAverage) {
            value = values.cpuFrameAverageMs;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMinimum) {
            value = values.cpuFrameMinimumMs;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMaximum) {
            value = values.cpuFrameMaximumMs;
        } else {
            return false;
        }
        return values.sampleCount > 0;
    }
    if (source == runtime_config::kStatsHudMetricSourceGpuMs) {
        if (aggregation == runtime_config::kStatsHudMetricAggregationAverage) {
            value = values.gpuFrameAverageMs;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMinimum) {
            value = values.gpuFrameMinimumMs;
        } else if (aggregation == runtime_config::kStatsHudMetricAggregationMaximum) {
            value = values.gpuFrameMaximumMs;
        } else {
            return false;
        }
        return values.gpuSampleCount > 0;
    }
    return false;
}

bool statsHudProfileIncludesMetric(StringView profileName, StringView metricId) {
    for (const auto& entry : runtime_config::kStatsHudProfileMetrics) {
        if (profileName == entry.profile && metricId == entry.metricId) {
            return true;
        }
    }
    return false;
}

String formatStatsHudText(StringView profileName, const StatsHudDerivedValues& values) {
    std::ostringstream out;
    out << runtime_config::kStatsHudWindowTitlePrefix;
    for (const auto& metric : runtime_config::kStatsHudMetrics) {
        if (!statsHudProfileIncludesMetric(profileName, metric.id)) {
            continue;
        }
        out << runtime_config::kStatsHudSeparator << metric.label << runtime_config::kStatsHudLabelValueSeparator;
        float32 metricValue = 0.0f;
        out << (statsHudMetricValue(metric, values, metricValue) ? formatHudNumber(metricValue, metric.precision)
                                                                 : String(runtime_config::kDiagnosticStatsHudUnavailableValue));
        out << metric.unit;
    }
    return out.str();
}

void updateStatsHudTitle(HWND hwnd, const String& text) {
    const std::wstring title = toWideAscii(text);
    SetWindowTextW(hwnd, title.c_str());
}

void updateStatsHudOverlay(HWND hwnd, const String& text) {
    if (!hwnd) {
        return;
    }
    const std::wstring overlayText = toWideAscii(text);
    SetWindowTextW(hwnd, overlayText.c_str());
    InvalidateRect(hwnd, nullptr, TRUE);
}

void logStatsHud(Logger& logger, StringView profileName, const String& text, const StatsHudDerivedValues& values) {
    LogEventContext context;
    context.statsHud.enabled = true;
    context.statsHud.visible = true;
    context.statsHud.profile = String(profileName);
    context.statsHud.text = text;
    context.statsHud.frame = values.frame;
    context.statsHud.triangles = values.triangles;
    context.statsHud.fps = values.fps;
    context.statsHud.fpsAverage = values.fpsAverage;
    context.statsHud.fpsMinimum = values.fpsMinimum;
    context.statsHud.fpsMaximum = values.fpsMaximum;
    context.statsHud.cpuFrameMs = values.cpuFrameMs;
    context.statsHud.cpuFrameAverageMs = values.cpuFrameAverageMs;
    context.statsHud.cpuFrameMinimumMs = values.cpuFrameMinimumMs;
    context.statsHud.cpuFrameMaximumMs = values.cpuFrameMaximumMs;
    context.statsHud.gpuFrameMs = values.gpuFrameMs;
    context.statsHud.gpuFrameAverageMs = values.gpuFrameAverageMs;
    context.statsHud.gpuFrameMinimumMs = values.gpuFrameMinimumMs;
    context.statsHud.gpuFrameMaximumMs = values.gpuFrameMaximumMs;
    context.statsHud.sampleCount = values.sampleCount;
    context.statsHud.gpuSampleCount = values.gpuSampleCount;
    context.statsHud.gpuTimestampValid = values.gpuTimestampValid;
    logger.event(LogSeverity::Info, LogCategory::RendererStatsHud, String(runtime_config::kDiagnosticStatsHudPrefix) + text, context);
}

const runtime_config::StatsHudGlyphConfig& findStatsHudGlyph(char value) {
    const char normalized = static_cast<char>(std::toupper(static_cast<unsigned char>(value)));
    const char fallback = runtime_config::kStatsHudFallbackGlyph[0];
    const runtime_config::StatsHudGlyphConfig* fallbackGlyph = &runtime_config::kStatsHudGlyphs[0];
    for (const auto& glyph : runtime_config::kStatsHudGlyphs) {
        if (glyph.character[0] == fallback) {
            fallbackGlyph = &glyph;
        }
        if (glyph.character[0] == normalized || glyph.character[0] == value) {
            return glyph;
        }
    }
    return *fallbackGlyph;
}

void writeHudPixel(Vector<uint8>& pixels, int32 x, int32 y, const Array<uint8, 4>& color) {
    if (x < 0 || y < 0 || x >= runtime_config::kStatsHudOverlayWidth || y >= runtime_config::kStatsHudOverlayHeight) {
        return;
    }
    const size_t offset = (static_cast<size_t>(y) * runtime_config::kStatsHudOverlayWidth + static_cast<size_t>(x)) * kColorChannels;
    pixels[offset + 0] = color[0];
    pixels[offset + 1] = color[1];
    pixels[offset + 2] = color[2];
    pixels[offset + 3] = color[3];
}

Vector<uint8> makeStatsHudBitmap(const String& text, VkFormat format) {
    const bool bgra = format == VK_FORMAT_B8G8R8A8_UNORM || format == VK_FORMAT_B8G8R8A8_SRGB;
    const Array<uint8, 4> background = {
        bgra ? static_cast<uint8>(runtime_config::kStatsHudBackgroundColorB)
             : static_cast<uint8>(runtime_config::kStatsHudBackgroundColorR),
        static_cast<uint8>(runtime_config::kStatsHudBackgroundColorG),
        bgra ? static_cast<uint8>(runtime_config::kStatsHudBackgroundColorR)
             : static_cast<uint8>(runtime_config::kStatsHudBackgroundColorB),
        255,
    };
    const Array<uint8, 4> foreground = {
        bgra ? static_cast<uint8>(runtime_config::kStatsHudTextColorB) : static_cast<uint8>(runtime_config::kStatsHudTextColorR),
        static_cast<uint8>(runtime_config::kStatsHudTextColorG),
        bgra ? static_cast<uint8>(runtime_config::kStatsHudTextColorR) : static_cast<uint8>(runtime_config::kStatsHudTextColorB),
        255,
    };
    Vector<uint8> pixels(static_cast<size_t>(runtime_config::kStatsHudOverlayWidth) * runtime_config::kStatsHudOverlayHeight *
                         kColorChannels);
    for (size_t index = 0; index < pixels.size(); index += kColorChannels) {
        pixels[index + 0] = background[0];
        pixels[index + 1] = background[1];
        pixels[index + 2] = background[2];
        pixels[index + 3] = background[3];
    }
    int32 cursorX = runtime_config::kStatsHudOverlayPaddingX;
    const int32 cursorY = runtime_config::kStatsHudOverlayPaddingY;
    const int32 scale = runtime_config::kStatsHudOverlayFontScale;
    for (char ch : text) {
        const auto& glyph = findStatsHudGlyph(ch);
        for (int32 row = 0; row < runtime_config::kStatsHudGlyphHeight; ++row) {
            for (int32 col = 0; col < runtime_config::kStatsHudGlyphWidth; ++col) {
                if (glyph.bitmap[row * runtime_config::kStatsHudGlyphWidth + col] != '1') {
                    continue;
                }
                for (int32 y = 0; y < scale; ++y) {
                    for (int32 x = 0; x < scale; ++x) {
                        writeHudPixel(pixels, cursorX + col * scale + x, cursorY + row * scale + y, foreground);
                    }
                }
            }
        }
        cursorX += runtime_config::kStatsHudGlyphAdvance * scale;
        if (cursorX >= runtime_config::kStatsHudOverlayWidth) {
            break;
        }
    }
    return pixels;
}

void uploadStatsHudBitmap(const GpuBuffer& buffer, const String& text, VkFormat format) {
    const Vector<uint8> pixels = makeStatsHudBitmap(text, format);
    void* mapped = mapBuffer(buffer);
    std::memcpy(mapped, pixels.data(), pixels.size());
    unmapBuffer(buffer);
}

void copyStatsHudToSwapchainImage(VkFns& f, VkCommandBuffer cmd, VkImage image, const GpuBuffer& buffer) {
    VkImageMemoryBarrier toTransfer{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    toTransfer.srcAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
    toTransfer.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    toTransfer.oldLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
    toTransfer.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    toTransfer.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toTransfer.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toTransfer.image = image;
    toTransfer.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    toTransfer.subresourceRange.levelCount = 1;
    toTransfer.subresourceRange.layerCount = 1;
    f.CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr, 1,
                         &toTransfer);

    VkBufferImageCopy copy{};
    copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    copy.imageSubresource.layerCount = 1;
    copy.imageOffset = {runtime_config::kStatsHudOverlayX, runtime_config::kStatsHudOverlayY, 0};
    copy.imageExtent = {static_cast<uint32>(runtime_config::kStatsHudOverlayWidth),
                        static_cast<uint32>(runtime_config::kStatsHudOverlayHeight), 1};
    f.CmdCopyBufferToImage(cmd, buffer.handle(), image, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &copy);
}

WPARAM scriptedKeyCode(StringView key) {
    for (const auto& alias : runtime_config::kInputKeyAliases) {
        if (key == alias.alias) {
            return static_cast<WPARAM>(alias.keyCode);
        }
    }
    throw std::runtime_error(String(runtime_config::kDiagnosticErrorUnsupportedScriptedInputKeyPrefix) + String(key));
}

String inputBindingSummary(StringView category) {
    std::ostringstream out;
    bool first = true;
    for (const auto& binding : runtime_config::kInputBindings) {
        if (category != binding.category) {
            continue;
        }
        if (!first) {
            out << runtime_config::kDiagnosticInputBindingEntrySeparator;
        }
        out << binding.key << runtime_config::kDiagnosticInputBindingKeyLabelSeparator << binding.label;
        first = false;
    }
    return out.str();
}

Vector<ScriptedInputEvent> parseScriptedInputs(const Vector<String>& specs) {
    Vector<ScriptedInputEvent> events;
    for (const String& spec : specs) {
        const size_t separator = spec.find(':');
        if (separator == String::npos || separator == 0 || separator + 1 >= spec.size()) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorInvalidScriptedInputExpectedFrameKey);
        }
        int32 frame = 0;
        const StringView frameText(spec.data(), separator);
        const auto* first = frameText.data();
        const auto* last = frameText.data() + frameText.size();
        const auto result = std::from_chars(first, last, frame);
        if (result.ec != std::errc{} || result.ptr != last || frame <= 0) {
            throw std::runtime_error(String(runtime_config::kDiagnosticErrorInvalidScriptedInputFramePrefix) + spec);
        }
        String keyName = spec.substr(separator + 1);
        events.push_back(ScriptedInputEvent{frame, keyName, scriptedKeyCode(keyName)});
    }
    std::stable_sort(events.begin(), events.end(),
                     [](const ScriptedInputEvent& left, const ScriptedInputEvent& right) { return left.frame < right.frame; });
    return events;
}

Vector<ScriptedResizeEvent> parseScriptedResizes(const Vector<String>& specs) {
    Vector<ScriptedResizeEvent> events;
    events.reserve(specs.size());
    for (const String& spec : specs) {
        const size_t colon = spec.find(':');
        const size_t separator = spec.find('x', colon == String::npos ? 0 : colon + 1);
        if (colon == String::npos || separator == String::npos) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorInvalidScriptedResizeExpectedFrameSize);
        }
        int32 frame = 0;
        int32 width = 0;
        int32 height = 0;
        auto frameResult = std::from_chars(spec.data(), spec.data() + colon, frame);
        auto widthResult = std::from_chars(spec.data() + colon + 1, spec.data() + separator, width);
        auto heightResult = std::from_chars(spec.data() + separator + 1, spec.data() + spec.size(), height);
        if (frameResult.ec != std::errc{} || frame <= 0 || widthResult.ec != std::errc{} || width <= 0 || heightResult.ec != std::errc{} ||
            height <= 0) {
            throw std::runtime_error(String(runtime_config::kDiagnosticErrorInvalidScriptedResizePrefix) + spec);
        }
        events.push_back(ScriptedResizeEvent{frame, width, height});
    }
    std::stable_sort(events.begin(), events.end(),
                     [](const ScriptedResizeEvent& left, const ScriptedResizeEvent& right) { return left.frame < right.frame; });
    return events;
}

void resizeWindowClientArea(HWND hwnd, int32 width, int32 height) {
    RECT rect{0, 0, width, height};
    const DWORD style = static_cast<DWORD>(GetWindowLongPtrW(hwnd, GWL_STYLE));
    const DWORD exStyle = static_cast<DWORD>(GetWindowLongPtrW(hwnd, GWL_EXSTYLE));
    AdjustWindowRectEx(&rect, style, FALSE, exStyle);
    SetWindowPos(hwnd, nullptr, 0, 0, rect.right - rect.left, rect.bottom - rect.top, SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
}

void applyScriptedResize(WindowState& state, HWND hwnd, const ScriptedResizeEvent& event) {
    if (state.logger) {
        LogEventContext context;
        context.input.enabled = true;
        context.input.frame = event.frame;
        context.input.key = "resize";
        state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                            String(runtime_config::kDiagnosticScriptedResizeFramePrefix) + std::to_string(event.frame) +
                                runtime_config::kDiagnosticScriptedResizeSizeSeparator + std::to_string(event.width) +
                                runtime_config::kDiagnosticDimensionSeparator + std::to_string(event.height),
                            context);
    }
    resizeWindowClientArea(hwnd, event.width, event.height);
}

void applyScriptedInput(WindowState& state, HWND hwnd, const ScriptedInputEvent& event) {
    if (state.logger) {
        LogEventContext context;
        context.input.enabled = true;
        context.input.frame = event.frame;
        context.input.key = event.keyName;
        state.logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                            String(runtime_config::kDiagnosticScriptedInputFramePrefix) + std::to_string(event.frame) +
                                runtime_config::kDiagnosticScriptedInputKeySeparator + event.keyName,
                            context);
    }
    if (applyGeneratedInputDispatch(state, hwnd, event.key, runtime_config::kDiagnosticControlReasonScripted)) {
        return;
    }
    throw std::runtime_error(String(runtime_config::kDiagnosticErrorUnsupportedScriptedInputKeyPrefix) + event.keyName);
}

LRESULT CALLBACK gpuWindowProc(HWND hwnd, UINT msg, WPARAM wparam, LPARAM lparam) {
    auto* state = reinterpret_cast<WindowState*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
    switch (msg) {
    case WM_CREATE: {
        auto* create = reinterpret_cast<CREATESTRUCTW*>(lparam);
        state = reinterpret_cast<WindowState*>(create->lpCreateParams);
        SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(state));
        if (state)
            updateWindowTitle(hwnd, *state);
        if (state && state->logger)
            state->logger->info(runtime_config::kDiagnosticWindowCreated);
        return 0;
    }
    case WM_CLOSE:
        if (state)
            state->closeRequested = true;
        DestroyWindow(hwnd);
        return 0;
    case WM_SIZE:
        if (state) {
            state->width = LOWORD(lparam);
            state->height = HIWORD(lparam);
            state->minimized = wparam == SIZE_MINIMIZED || state->width == 0 || state->height == 0;
            state->framebufferResized = !state->minimized;
            if (state->logger) {
                if (state->minimized) {
                    state->logger->info(runtime_config::kDiagnosticWindowMinimized);
                } else {
                    state->logger->info(String(runtime_config::kDiagnosticWindowResizedPrefix) + std::to_string(state->width) +
                                        runtime_config::kDiagnosticDimensionSeparator + std::to_string(state->height));
                }
            }
        }
        return 0;
    case WM_CTLCOLORSTATIC:
        if (state && reinterpret_cast<HWND>(lparam) == state->statsHudWindow) {
            HDC dc = reinterpret_cast<HDC>(wparam);
            SetTextColor(dc, statsHudTextColor());
            SetBkColor(dc, statsHudBackgroundColor());
            return reinterpret_cast<LRESULT>(state->statsHudBrush);
        }
        break;
    case WM_KEYDOWN:
    case WM_SYSKEYDOWN:
        if (state && state->isolateInput) {
            return 0;
        }
        if (state && (lparam & (1 << 30)) == 0) {
            if (applyGeneratedInputDispatch(*state, hwnd, wparam, runtime_config::kDiagnosticControlReasonChanged)) {
                return 0;
            }
            return 0;
        }
        break;
    case WM_DESTROY:
        if (state && state->logger)
            state->logger->info(runtime_config::kDiagnosticWindowDestroyed);
        return 0;
    default:
        return DefWindowProcW(hwnd, msg, wparam, lparam);
    }
    return DefWindowProcW(hwnd, msg, wparam, lparam);
}

VKAPI_ATTR VkBool32 VKAPI_CALL debugCallback(VkDebugUtilsMessageSeverityFlagBitsEXT severity, VkDebugUtilsMessageTypeFlagsEXT type,
                                             const VkDebugUtilsMessengerCallbackDataEXT* data, void* userData) {
    auto* logger = static_cast<Logger*>(userData);
    if (!logger || !data || !data->pMessage)
        return VK_FALSE;
    const String message = String(runtime_config::kDiagnosticValidationMessagePrefix) + data->pMessage;
    LogEventContext context;
    context.validation.enabled = true;
    context.validation.requested = true;
    context.validation.validationEnabled = true;
    context.validation.debugUtilsAvailable = true;
    context.validation.debugMessengerCreated = true;
    context.validation.layerName = "VK_LAYER_KHRONOS_validation";
    context.validation.messageSeverity = validationSeverityName(severity);
    context.validation.messageType = validationMessageTypeName(type);
    if (data->pMessageIdName) {
        context.validation.messageId = data->pMessageIdName;
    }
    if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT) {
        logger->event(LogSeverity::Error, LogCategory::RendererValidationMessage, message, context);
    } else if (severity & VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT) {
        logger->event(LogSeverity::Warn, LogCategory::RendererValidationMessage, message, context);
    } else {
        logger->event(LogSeverity::Info, LogCategory::RendererValidationMessage, message, context);
    }
    return VK_FALSE;
}

Mat4 identity() {
    Mat4 result{};
    for (int i = 0; i < 4; ++i)
        result.m[i][i] = 1.0f;
    return result;
}

Mat4 multiply(const Mat4& a, const Mat4& b) {
    Mat4 result{};
    for (int row = 0; row < 4; ++row) {
        for (int col = 0; col < 4; ++col) {
            for (int k = 0; k < 4; ++k) {
                result.m[row][col] += a.m[row][k] * b.m[k][col];
            }
        }
    }
    return result;
}

Mat4 rotationZ(float32 angle) {
    Mat4 result = identity();
    const float32 s = std::sin(angle);
    const float32 c = std::cos(angle);
    result.m[0][0] = c;
    result.m[0][1] = -s;
    result.m[1][0] = s;
    result.m[1][1] = c;
    return result;
}

Mat4 rotationY(float32 angle) {
    Mat4 result = identity();
    const float32 s = std::sin(angle);
    const float32 c = std::cos(angle);
    result.m[0][0] = c;
    result.m[0][2] = s;
    result.m[2][0] = -s;
    result.m[2][2] = c;
    return result;
}

Mat4 rotationX(float32 angle) {
    Mat4 result = identity();
    const float32 s = std::sin(angle);
    const float32 c = std::cos(angle);
    result.m[1][1] = c;
    result.m[1][2] = -s;
    result.m[2][1] = s;
    result.m[2][2] = c;
    return result;
}

Mat4 translation(float32 x, float32 y, float32 z) {
    Mat4 result = identity();
    result.m[0][3] = x;
    result.m[1][3] = y;
    result.m[2][3] = z;
    return result;
}

Mat4 scale(float32 value) {
    Mat4 result = identity();
    result.m[0][0] = value;
    result.m[1][1] = value;
    result.m[2][2] = value;
    return result;
}

Mat4 perspective(float32 fovYRadians, float32 aspect, float32 nearZ, float32 farZ) {
    Mat4 result{};
    const float32 f = 1.0f / std::tan(fovYRadians * 0.5f);
    result.m[0][0] = f / aspect;
    result.m[1][1] = f;
    result.m[2][2] = farZ / (farZ - nearZ);
    result.m[2][3] = -(farZ * nearZ) / (farZ - nearZ);
    result.m[3][2] = 1.0f;
    return result;
}

SceneInstance defaultInstance() {
    return {{0.0f, 0.0f, 0.0f}, 1.0f, 0.0f};
}

InstanceTransformRows rowsFromMatrix(const Mat4& matrix) {
    InstanceTransformRows rows{};
    for (int col = 0; col < 4; ++col) {
        rows.row0[col] = matrix.m[0][col];
        rows.row1[col] = matrix.m[1][col];
        rows.row2[col] = matrix.m[2][col];
        rows.row3[col] = matrix.m[3][col];
    }
    return rows;
}

InstanceTransformRows makeCameraRows(VkExtent2D extent, const CameraControls& camera = {}) {
    const float32 aspect = extent.height == 0 ? 1.0f : static_cast<float32>(extent.width) / static_cast<float32>(extent.height);
    const Mat4 orbit = multiply(rotationX(camera.orbitPitch), rotationY(camera.orbitYaw));
    const Mat4 view = multiply(translation(0.0f, 0.0f, camera.distance), orbit);
    const Mat4 projection = perspective(camera.fovDegrees * kPi / 180.0f, aspect, 0.1f, 20.0f);
    return rowsFromMatrix(multiply(projection, view));
}

InstanceTransformRows makeModelRows(const SceneGeometry& geometry, float32 angle, const SceneInstance& instance = defaultInstance()) {
    const float32 instanceAngle = angle + instance.spinOffset;
    const Mat4 spin = geometry.rotates ? multiply(rotationZ(instanceAngle), rotationY(instanceAngle * 0.73f)) : identity();
    const Mat4 model =
        multiply(translation(instance.offset[0], instance.offset[1], instance.offset[2]), multiply(spin, scale(instance.scale)));
    return rowsFromMatrix(model);
}

uint32 sceneInstanceCount(const SceneGeometry& geometry) {
    return static_cast<uint32>(std::max<size_t>(geometry.instances.size(), 1));
}

uint32 renderObjectCount(const SceneGeometry& geometry) {
    return sceneInstanceCount(geometry);
}

Vector<SceneRenderObject> makeSceneRenderObjects(const SceneGeometry& geometry, float32 angle) {
    Vector<SceneRenderObject> objects;
    if (geometry.instances.empty()) {
        objects.push_back(SceneRenderObject{makeModelRows(geometry, angle), 0});
    } else {
        objects.reserve(geometry.instances.size());
        for (const SceneInstance& sceneInstance : geometry.instances) {
            objects.push_back(SceneRenderObject{makeModelRows(geometry, angle, sceneInstance), sceneInstance.materialId});
        }
    }
    return objects;
}

void logRenderObjectSummary(Logger& logger, const SceneGeometry& geometry) {
    logger.info(String(runtime_config::kDiagnosticRenderObjectsCountPrefix) + std::to_string(renderObjectCount(geometry)) +
                runtime_config::kDiagnosticRenderObjectsSourceInstancesPrefix +
                std::to_string(static_cast<uint32>(geometry.instances.size())) +
                runtime_config::kDiagnosticRenderObjectsMaterialIdCountPrefix + std::to_string(sceneMaterialIdCount(geometry)));
}

InstanceDrawData drawDataFromRows(const InstanceTransformRows& rows, uint32 materialId) {
    InstanceDrawData data{};
    data.transform = rows;
    data.material[0] = static_cast<float32>(materialId % MaterialPresetCount);
    return data;
}

Vector<InstanceDrawData> makeInstanceDrawData(const Vector<SceneRenderObject>& renderObjects) {
    Vector<InstanceDrawData> instances;
    instances.reserve(renderObjects.size());
    for (const SceneRenderObject& object : renderObjects) {
        instances.push_back(drawDataFromRows(object.transform, object.materialId));
    }
    return instances;
}

void uploadRows(VkFns& f, VkDevice device, const GpuBuffer& buffer, const InstanceTransformRows* rows, size_t rowCount) {
    (void)f;
    (void)device;
    const VkDeviceSize uploadSize = static_cast<VkDeviceSize>(rowCount * sizeof(InstanceTransformRows));
    void* mapped = mapBuffer(buffer);
    std::memcpy(mapped, rows, static_cast<size_t>(uploadSize));
    unmapBuffer(buffer);
}

void uploadInstanceDrawData(VkFns& f, VkDevice device, const GpuBuffer& buffer, const Vector<InstanceDrawData>& instances) {
    (void)f;
    (void)device;
    const VkDeviceSize uploadSize = static_cast<VkDeviceSize>(instances.size() * sizeof(InstanceDrawData));
    void* mapped = mapBuffer(buffer);
    std::memcpy(mapped, instances.data(), static_cast<size_t>(uploadSize));
    unmapBuffer(buffer);
}

void uploadCameraRows(VkFns& f, VkDevice device, const GpuBuffer& buffer, const InstanceTransformRows& rows) {
    uploadRows(f, device, buffer, &rows, 1);
}

LightingUniform makeLightingUniform(const LightControls& light, const MaterialControls& material, RenderMode renderMode) {
    const float32 x = light.direction[0];
    const float32 y = light.direction[1];
    const float32 z = light.direction[2];
    const float32 length = std::sqrt(x * x + y * y + z * z);
    const float32 invLength = length > 0.0001f ? 1.0f / length : 1.0f;
    LightingUniform uniform{};
    uniform.direction[0] = x * invLength;
    uniform.direction[1] = y * invLength;
    uniform.direction[2] = z * invLength;
    uniform.direction[3] = 0.0f;
    uniform.params[0] = std::max(light.ambient, 0.0f);
    uniform.params[1] = std::max(light.diffuse, 0.0f);
    uniform.params[2] = renderModeCode(renderMode);
    uniform.params[3] = 0.0f;
    uniform.materialColor[0] = material.tint[0];
    uniform.materialColor[1] = material.tint[1];
    uniform.materialColor[2] = material.tint[2];
    uniform.materialColor[3] = material.textureMix;
    uniform.materialParams[0] = material.emissive;
    uniform.materialParams[1] = 0.0f;
    uniform.materialParams[2] = 0.0f;
    uniform.materialParams[3] = 0.0f;
    return uniform;
}

LightingUniform makeLightingUniform(const GpuRunOptions& options) {
    return makeLightingUniform(lightControlsFromOptions(options), materialControlsFromOptions(options),
                               renderModeFromString(options.renderMode));
}

LightingUniform makeLightingUniform(const GpuRunOptions& options, RenderMode renderMode) {
    return makeLightingUniform(lightControlsFromOptions(options), materialControlsFromOptions(options), renderMode);
}

void uploadLightingUniform(VkFns& f, VkDevice device, const GpuBuffer& buffer, const LightingUniform& lighting) {
    (void)f;
    (void)device;
    void* mapped = mapBuffer(buffer);
    std::memcpy(mapped, &lighting, sizeof(LightingUniform));
    unmapBuffer(buffer);
}

std::filesystem::path windowScreenshotPath(const GpuRunOptions& options, uint32 sequence) {
    std::ostringstream name;
    name << runtime_config::kDiagnosticScreenshotWindowCaptureFilePrefix << std::setw(3) << std::setfill('0') << sequence
         << runtime_config::kFileFormatScreenshotImageExtension;
    if (!options.frameDumpDir.empty())
        return options.frameDumpDir / name.str();
    if (!options.screenshot.empty() && options.screenshot.has_parent_path())
        return options.screenshot.parent_path() / name.str();
    return std::filesystem::current_path() / name.str();
}

std::filesystem::path metadataPathForImage(const std::filesystem::path& imagePath) {
    std::filesystem::path metadataPath = imagePath;
    metadataPath.replace_extension(runtime_config::kFileFormatScreenshotMetadataExtension);
    return metadataPath;
}

String jsonEscape(const String& value) {
    std::ostringstream out;
    for (char ch : value) {
        switch (ch) {
        case '\\':
            out << "\\\\";
            break;
        case '"':
            out << "\\\"";
            break;
        case '\n':
            out << "\\n";
            break;
        case '\r':
            out << "\\r";
            break;
        case '\t':
            out << "\\t";
            break;
        default:
            out << ch;
            break;
        }
    }
    return out.str();
}

void writeScreenshotMetadata(Logger& logger, const std::filesystem::path& imagePath, const char* captureKind, uint32 sequence,
                             const GpuRunOptions& options, StringView viewPreset, const CameraControls& camera, const LightControls& light,
                             const MaterialControls& material, RenderMode renderMode, float32 animationSeconds, VkExtent2D extent,
                             VkFormat format) {
    namespace contract = vksample::generated::render_graph;
    const std::filesystem::path metadataPath = metadataPathForImage(imagePath);
    if (metadataPath.has_parent_path())
        std::filesystem::create_directories(metadataPath.parent_path());
    std::ofstream out(metadataPath, std::ios::binary);
    out << std::fixed << std::setprecision(6);
    out << "{\n";
    out << "  \"captureKind\": \"" << jsonEscape(captureKind) << "\",\n";
    out << "  \"image\": \"" << jsonEscape(imagePath.string()) << "\",\n";
    out << "  \"scene\": \"" << jsonEscape(options.scene) << "\",\n";
    out << "  \"evidenceSchemaVersion\": 2,\n";
    out << "  \"width\": " << extent.width << ",\n";
    out << "  \"height\": " << extent.height << ",\n";
    out << "  \"renderMode\": \"" << renderModeName(renderMode) << "\",\n";
    out << "  \"viewPreset\": \"" << jsonEscape(String(viewPreset)) << "\",\n";
    out << "  \"animationTime\": " << animationSeconds << ",\n";
    out << "  \"animationSpeed\": " << options.animationSpeed << ",\n";
    out << "  \"clearColor\": [" << options.clearColor[0] << ", " << options.clearColor[1] << ", " << options.clearColor[2] << "],\n";
    out << "  \"camera\": {\n";
    out << "    \"distance\": " << camera.distance << ",\n";
    out << "    \"fovDegrees\": " << camera.fovDegrees << ",\n";
    out << "    \"yaw\": " << camera.orbitYaw << ",\n";
    out << "    \"pitch\": " << camera.orbitPitch << ",\n";
    out << "    \"paused\": " << (camera.paused ? "true" : "false") << "\n";
    out << "  },\n";
    out << "  \"light\": {\n";
    out << "    \"direction\": [" << light.direction[0] << ", " << light.direction[1] << ", " << light.direction[2] << "],\n";
    out << "    \"ambient\": " << light.ambient << ",\n";
    out << "    \"diffuse\": " << light.diffuse << "\n";
    out << "  },\n";
    out << "  \"material\": {\n";
    out << "    \"tint\": [" << material.tint[0] << ", " << material.tint[1] << ", " << material.tint[2] << "],\n";
    out << "    \"textureMix\": " << material.textureMix << ",\n";
    out << "    \"emissive\": " << material.emissive << ",\n";
    out << "    \"presetCount\": " << MaterialPresetCount << ",\n";
    out << "    \"textureSetCount\": " << TextureSetCount << ",\n";
    out << "    \"textureAtlasGrid\": [" << TextureAtlasColumns << ", " << TextureAtlasRows << "],\n";
    out << "    \"textureAtlasTileSize\": " << TextureAtlasTileSize << "\n";
    out << "  },\n";
    out << "  \"contracts\": {\n";
    out << "    \"shaderInterfaceVersion\": " << SceneShaderInterfaceVersion << ",\n";
    out << "    \"descriptorSet\": " << SceneShaderDescriptorSet << ",\n";
    out << "    \"descriptorBindings\": " << TextureDescriptorBindingCount << ",\n";
    out << "    \"vertexBindings\": " << ScenePipelineVertexBindingCount << ",\n";
    out << "    \"vertexAttributes\": " << ScenePipelineVertexAttributeCount << ",\n";
    const StringView frameGraphPass = frameGraphPassForFrameGraphMetadata();
    const StringView renderGraphPass = renderGraphPassForFrameGraphMetadata();
    out << "    \"frameGraphPass\": \"" << frameGraphPass << "\",\n";
    out << "    \"renderGraphPass\": \"" << jsonEscape(String(renderGraphPass)) << "\",\n";
    out << "    \"renderGraphMapped\": " << (renderGraphPass.empty() ? "false" : "true") << ",\n";
    out << "    \"pipelineVariant\": \"" << pipelineVariantMetadataName(pipelineVariantKindForRenderMode(renderMode)) << "\",\n";
    out << "    \"asyncScheduler\": {\n";
    out << "      \"pass\": \"" << asyncSchedulerDefaultPassForMetadata() << "\",\n";
    out << "      \"queue\": \"" << asyncSchedulerDefaultQueueForMetadata() << "\",\n";
    out << "      \"fallbackQueue\": \"" << asyncSchedulerDefaultFallbackQueueForMetadata() << "\",\n";
    out << "      \"asyncEnabledByDefault\": " << (asyncSchedulerEnabledByDefaultForMetadata() ? "true" : "false") << ",\n";
    out << "      \"mode\": \"" << asyncSchedulerDefaultModeForMetadata() << "\",\n";
    out << "      \"reason\": \"" << jsonEscape(String(asyncSchedulerDefaultReasonForMetadata())) << "\",\n";
    out << "      \"requiresDeviceTruthTable\": " << (contract::kBootstrapAsyncSchedulerRequiresDeviceTruthTable ? "true" : "false")
        << ",\n";
    out << "      \"requiresGpuTiming\": " << (contract::kBootstrapAsyncSchedulerRequiresGpuTiming ? "true" : "false") << ",\n";
    out << "      \"requiresCpuTiming\": " << (contract::kBootstrapAsyncSchedulerRequiresCpuTiming ? "true" : "false") << ",\n";
    out << "      \"regressionWindow\": \"" << contract::kBootstrapAsyncSchedulerRegressionWindow << "\"\n";
    out << "    }\n";
    out << "  }\n";
    out << "}\n";
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticScreenshotMetadataSidecarPrefix) + metadataPath.string(),
                 screenshotLogContext(runtime_config::kDiagnosticScreenshotMetadataWrittenEvent, captureKind, sequence, imagePath,
                                      renderModeName(renderMode), viewPreset, extent, format, false, true, false));
}

} // namespace

void runGpuTriangle(const GpuRunOptions& options, Logger& logger) {
    logger.info(runtime_config::kDiagnosticGpuStartupPath);
    logger.info(String(runtime_config::kDiagnosticSceneGeometryPrefix) + options.scene);
    const String initialViewPreset = effectiveViewPreset(options);
    WindowState windowState{&logger};
    windowState.scene = options.scene;
    windowState.viewPreset = initialViewPreset;
    windowState.camera = cameraControlsFromOptions(options);
    windowState.light = lightControlsFromOptions(options);
    windowState.material = materialControlsFromOptions(options);
    windowState.renderMode = renderModeFromString(options.renderMode);
    windowState.isolateInput = options.isolateInput;
    windowState.statsHudEnabled = options.statsHud;
    HINSTANCE instanceHandle = GetModuleHandleW(nullptr);
    const wchar_t* className = L"VulkanSampleGpuWindow";
    WNDCLASSW wc{};
    wc.lpfnWndProc = gpuWindowProc;
    wc.hInstance = instanceHandle;
    wc.lpszClassName = className;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    RegisterClassW(&wc);
    RECT rect{0, 0, options.width, options.height};
    AdjustWindowRect(&rect, WS_OVERLAPPEDWINDOW, FALSE);
    const std::wstring initialTitle = toWideAscii(runtime_config::kStatsHudDisabledTitle);
    HWND hwnd = CreateWindowExW(0, className, initialTitle.c_str(), WS_OVERLAPPEDWINDOW | WS_VISIBLE, CW_USEDEFAULT, CW_USEDEFAULT,
                                rect.right - rect.left, rect.bottom - rect.top, nullptr, nullptr, instanceHandle, &windowState);
    if (!hwnd)
        throw std::runtime_error(runtime_config::kDiagnosticErrorGpuWindowCreateFailed);
    if (options.statsHud) {
        windowState.statsHudBrush = CreateSolidBrush(statsHudBackgroundColor());
        if (!windowState.statsHudBrush) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorStatsHudBrushCreateFailed);
        }
        windowState.statsHudWindow = createStatsHudWindow(hwnd, instanceHandle);
        logger.info(runtime_config::kDiagnosticStatsHudOverlayCreated);
    }
    updateWindowTitle(hwnd, windowState);
    logger.info(String(runtime_config::kDiagnosticCameraControlsPrefix) + inputBindingSummary(runtime_config::kInputBindingCategoryCamera) +
                runtime_config::kDiagnosticControlsCloseSuffix);
    logger.info(String(runtime_config::kDiagnosticRenderModeControlsPrefix) +
                inputBindingSummary(runtime_config::kInputBindingCategoryRender));
    logger.info(String(runtime_config::kDiagnosticLightControlsPrefix) + inputBindingSummary(runtime_config::kInputBindingCategoryLight));
    logger.info(String(runtime_config::kDiagnosticAnimationControlsPrefix) +
                inputBindingSummary(runtime_config::kInputBindingCategoryAnimation));
    logger.info(String(runtime_config::kDiagnosticCaptureControlsPrefix) +
                inputBindingSummary(runtime_config::kInputBindingCategoryCapture));
    if (windowState.isolateInput) {
        logger.info(runtime_config::kDiagnosticManualInputIsolated);
    }
    logger.info(String(runtime_config::kDiagnosticStatsHudPrefix) +
                (options.statsHud ? runtime_config::kDiagnosticStatsHudEnabled : runtime_config::kDiagnosticStatsHudDisabled));
    logCameraControls(windowState, runtime_config::kDiagnosticInitialReason);
    logger.info(String(runtime_config::kDiagnosticCameraPresetInitialPrefix) + initialViewPreset);
    logger.info(String(runtime_config::kDiagnosticAnimationSpeedPrefix) + std::to_string(options.animationSpeed));
    logLightControls(windowState, runtime_config::kDiagnosticInitialReason);
    logMaterialControls(windowState, runtime_config::kDiagnosticInitialReason);
    logRenderMode(windowState, runtime_config::kDiagnosticInitialReason);

    VkFns f{};
    loadGlobal(f);
    Vector<const char*> instanceExtensions{VK_KHR_SURFACE_EXTENSION_NAME, VK_KHR_WIN32_SURFACE_EXTENSION_NAME};
    const bool debugUtilsAvailable = hasInstanceExtension(f, VK_EXT_DEBUG_UTILS_EXTENSION_NAME);
    if (debugUtilsAvailable)
        instanceExtensions.push_back(VK_EXT_DEBUG_UTILS_EXTENSION_NAME);
    const bool validationAvailable = options.validate && hasInstanceLayer(f, "VK_LAYER_KHRONOS_validation");
    Vector<const char*> instanceLayers;
    if (validationAvailable) {
        instanceLayers.push_back("VK_LAYER_KHRONOS_validation");
        logger.info(runtime_config::kDiagnosticValidationLayerEnabled);
    } else if (options.validate) {
        logger.warn(runtime_config::kDiagnosticValidationLayerUnavailable);
    }
    if (debugUtilsAvailable) {
        logger.info(runtime_config::kDiagnosticDebugUtilsExtensionEnabled);
    } else {
        logger.warn(runtime_config::kDiagnosticDebugUtilsExtensionUnavailable);
    }
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = runtime_config::kApplicationName;
    app.apiVersion = VK_API_VERSION_1_0;
    VkInstanceCreateInfo instanceInfo{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    instanceInfo.pApplicationInfo = &app;
    instanceInfo.enabledExtensionCount = static_cast<uint32>(instanceExtensions.size());
    instanceInfo.ppEnabledExtensionNames = instanceExtensions.data();
    instanceInfo.enabledLayerCount = static_cast<uint32>(instanceLayers.size());
    instanceInfo.ppEnabledLayerNames = instanceLayers.empty() ? nullptr : instanceLayers.data();
    VkInstance instance = VK_NULL_HANDLE;
    VK_CHECK(f.CreateInstance(&instanceInfo, nullptr, &instance));
    UniqueVkInstance instanceOwner(instance, VkInstanceDeleter{&f});
    loadInstance(f, instance, true);

    VkDebugUtilsMessengerEXT debugMessenger = VK_NULL_HANDLE;
    UniqueVkDebugUtilsMessenger debugMessengerOwner;
    if (debugUtilsAvailable && f.CreateDebugUtilsMessengerEXT) {
        VkDebugUtilsMessengerCreateInfoEXT debugInfo{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
        debugInfo.messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
        debugInfo.messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT |
                                VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
        debugInfo.pfnUserCallback = debugCallback;
        debugInfo.pUserData = &logger;
        VK_CHECK(f.CreateDebugUtilsMessengerEXT(instance, &debugInfo, nullptr, &debugMessenger));
        debugMessengerOwner = UniqueVkDebugUtilsMessenger(debugMessenger, VkDebugUtilsMessengerDeleter{&f, instance});
        logger.info(runtime_config::kDiagnosticDebugMessengerCreated);
    }
    logValidationStatus(logger, options.validate, validationAvailable, debugUtilsAvailable, static_cast<bool>(debugMessengerOwner));

    VkWin32SurfaceCreateInfoKHR surfaceInfo{VK_STRUCTURE_TYPE_WIN32_SURFACE_CREATE_INFO_KHR};
    surfaceInfo.hinstance = instanceHandle;
    surfaceInfo.hwnd = hwnd;
    VkSurfaceKHR surface = VK_NULL_HANDLE;
    VK_CHECK(f.CreateWin32SurfaceKHR(instance, &surfaceInfo, nullptr, &surface));
    UniqueVkSurface surfaceOwner(surface, VkSurfaceDeleter{&f, instance});

    uint32 gpuCount = 0;
    VK_CHECK(f.EnumeratePhysicalDevices(instance, &gpuCount, nullptr));
    if (gpuCount == 0)
        throw std::runtime_error(runtime_config::kDiagnosticErrorNoVulkanPhysicalDevices);
    Vector<VkPhysicalDevice> gpus(gpuCount);
    VK_CHECK(f.EnumeratePhysicalDevices(instance, &gpuCount, gpus.data()));
    VkPhysicalDevice gpu = gpus[0];
    VkPhysicalDeviceProperties props{};
    f.GetPhysicalDeviceProperties(gpu, &props);
    VkPhysicalDeviceMemoryProperties memoryProperties{};
    f.GetPhysicalDeviceMemoryProperties(gpu, &memoryProperties);
    uint32 queueFamily = findGraphicsPresentQueue(f, gpu, surface);
    const TimestampQuerySupport timestampSupport = timestampQuerySupport(f, gpu, queueFamily, props);
    logSelectedDevice(logger, f, gpu, props, queueFamily, true, timestampSupport);

    float32 priority = 1.0f;
    VkDeviceQueueCreateInfo queueInfo{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    queueInfo.queueFamilyIndex = queueFamily;
    queueInfo.queueCount = 1;
    queueInfo.pQueuePriorities = &priority;
    const char* swapchainExtension = VK_KHR_SWAPCHAIN_EXTENSION_NAME;
    VkDeviceCreateInfo deviceInfo{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
    deviceInfo.queueCreateInfoCount = 1;
    deviceInfo.pQueueCreateInfos = &queueInfo;
    deviceInfo.enabledExtensionCount = 1;
    deviceInfo.ppEnabledExtensionNames = &swapchainExtension;
    VkDevice device = VK_NULL_HANDLE;
    VK_CHECK(f.CreateDevice(gpu, &deviceInfo, nullptr, &device));
    UniqueVkDevice deviceOwner(device, VkDeviceDeleter{&f});
    loadDevice(f, device, true);
    configureGpuResourceDebugLabels(f, device, debugUtilsAvailable);
    VkQueue queue = VK_NULL_HANDLE;
    f.GetDeviceQueue(device, queueFamily, 0, &queue);
    GpuAllocator allocator = createGpuAllocator(f, instance, gpu, device);
    logger.info(runtime_config::kDiagnosticVmaAllocatorCreated);

    const SceneGeometry geometry = makeSceneGeometry(options.scene);
    const uint32 sceneTriangleCount = static_cast<uint32>((geometry.indices.size() / kIndicesPerTriangle) * renderObjectCount(geometry));
    logger.info(String(runtime_config::kDiagnosticMaterialSceneIdCountPrefix) + std::to_string(sceneMaterialIdCount(geometry)));
    logRenderObjectSummary(logger, geometry);
    logMaterialPresets(logger);
    TextureResource texture = createProceduralTexture(f, device, allocator, memoryProperties, queue, queueFamily);
    GpuBuffer vertexBuffer =
        createBuffer(f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(geometry.vertices.size() * sizeof(Vertex)),
                     VK_BUFFER_USAGE_VERTEX_BUFFER_BIT, geometry.vertices.data(), runtime_config::kSceneVertexBufferLabel);
    GpuBuffer indexBuffer =
        createBuffer(f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(geometry.indices.size() * sizeof(uint16)),
                     VK_BUFFER_USAGE_INDEX_BUFFER_BIT, geometry.indices.data(), runtime_config::kSceneIndexBufferLabel);
    const LightingUniform initialLighting = makeLightingUniform(windowState.light, windowState.material, windowState.renderMode);
    Vector<VisibleFrameGpuResources> frameGpuResources(VisibleFramesInFlight);
    for (uint32 frameSlot = 0; frameSlot < static_cast<uint32>(frameGpuResources.size()); ++frameSlot) {
        VisibleFrameGpuResources& resources = frameGpuResources[frameSlot];
        resources.cameraBuffer =
            createBuffer(f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(sizeof(InstanceTransformRows)),
                         VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT, nullptr,
                         String(runtime_config::kCameraUniformBufferFrameLabelPrefix) + std::to_string(frameSlot));
        resources.lightingBuffer = createBuffer(f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(sizeof(LightingUniform)),
                                                VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT, nullptr,
                                                String(runtime_config::kLightingUniformBufferFrameLabelPrefix) + std::to_string(frameSlot));
        resources.instanceBuffer = createBuffer(
            f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(renderObjectCount(geometry) * sizeof(InstanceDrawData)),
            VK_BUFFER_USAGE_VERTEX_BUFFER_BIT, nullptr,
            String(runtime_config::kInstanceTransformBufferFrameLabelPrefix) + std::to_string(frameSlot));
        uploadLightingUniform(f, device, resources.lightingBuffer, initialLighting);
        resources.descriptors = createTextureDescriptors(f, device, texture, resources.cameraBuffer, resources.lightingBuffer);
    }
    logger.info(runtime_config::kDiagnosticVertexBufferCreated);
    logger.info(runtime_config::kDiagnosticIndexBufferCreated);
    logger.event(
        LogSeverity::Info, LogCategory::AppLifecycle,
        String(runtime_config::kDiagnosticFrameResourceRingPrefix) + std::to_string(frameGpuResources.size()) +
            runtime_config::kDiagnosticFrameResourceCameraBuffersPrefix + std::to_string(frameGpuResources.size()) +
            runtime_config::kDiagnosticFrameResourceLightingBuffersPrefix + std::to_string(frameGpuResources.size()) +
            runtime_config::kDiagnosticFrameResourceInstanceBuffersPrefix + std::to_string(frameGpuResources.size()) +
            runtime_config::kDiagnosticFrameResourceDescriptorSetsPrefix + std::to_string(frameGpuResources.size()),
        frameResourceLogContext("resource-ring-created", static_cast<uint32>(frameGpuResources.size()), timestampSupport.supported, false));
    logger.info(String(runtime_config::kDiagnosticLightingDirectionPrefix) + std::to_string(initialLighting.direction[0]) +
                runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(initialLighting.direction[1]) +
                runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(initialLighting.direction[2]) +
                runtime_config::kDiagnosticLightingAmbientPrefix + std::to_string(initialLighting.params[0]) +
                runtime_config::kDiagnosticLightingDiffusePrefix + std::to_string(initialLighting.params[1]) +
                runtime_config::kDiagnosticLightingModePrefix + renderModeName(windowState.renderMode));
    if (geometry.rotates)
        logger.info(runtime_config::kDiagnosticSceneUsesRotatingInstanceTransforms);
    if (!geometry.instances.empty())
        logger.info(String(runtime_config::kDiagnosticSceneInstanceCountPrefix) + std::to_string(geometry.instances.size()));

    const bool wantsFinalScreenshot = !options.screenshot.empty();
    const Vector<ScriptedInputEvent> scriptedInputs = parseScriptedInputs(options.scriptedInputs);
    size_t nextScriptedInput = 0;
    const Vector<ScriptedResizeEvent> scriptedResizes = parseScriptedResizes(options.scriptedResizes);
    size_t nextScriptedResize = 0;
    LogEventContext scriptedContext;
    scriptedContext.input.enabled = true;
    scriptedContext.input.frame = 0;
    scriptedContext.input.key = "scheduled";
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticScriptedInputScheduledPrefix) + std::to_string(scriptedInputs.size()) +
                     runtime_config::kDiagnosticScriptedEventCountSuffix,
                 scriptedContext);
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticScriptedResizeScheduledPrefix) + std::to_string(scriptedResizes.size()) +
                     runtime_config::kDiagnosticScriptedEventCountSuffix,
                 scriptedContext);
    auto start = std::chrono::steady_clock::now();
    int rendered = 0;
    VkFormat lastReadbackFormat = VK_FORMAT_UNDEFINED;
    VkExtent2D lastReadbackExtent{};
    GpuBuffer lastReadback{};
    String lastReadbackViewPreset = initialViewPreset;
    CameraControls lastReadbackCamera{};
    LightControls lastReadbackLight{};
    MaterialControls lastReadbackMaterial = materialControlsFromOptions(options);
    RenderMode lastReadbackRenderMode = RenderMode::Lit;
    float32 lastReadbackAnimationSeconds = options.animationTimeSeconds;
    uint32 currentFrame = 0;

    while (!windowState.closeRequested) {
        MSG outerMsg{};
        while (PeekMessageW(&outerMsg, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&outerMsg);
            DispatchMessageW(&outerMsg);
        }
        if (windowState.closeRequested)
            break;
        if (windowState.minimized) {
            std::this_thread::sleep_for(std::chrono::milliseconds(50));
            continue;
        }

        VkSurfaceCapabilitiesKHR caps{};
        VK_CHECK(f.GetPhysicalDeviceSurfaceCapabilitiesKHR(gpu, surface, &caps));
        uint32 formatCount = 0;
        VK_CHECK(f.GetPhysicalDeviceSurfaceFormatsKHR(gpu, surface, &formatCount, nullptr));
        Vector<VkSurfaceFormatKHR> formats(formatCount);
        VK_CHECK(f.GetPhysicalDeviceSurfaceFormatsKHR(gpu, surface, &formatCount, formats.data()));
        uint32 presentModeCount = 0;
        VK_CHECK(f.GetPhysicalDeviceSurfacePresentModesKHR(gpu, surface, &presentModeCount, nullptr));
        Vector<VkPresentModeKHR> presentModes(presentModeCount);
        VK_CHECK(f.GetPhysicalDeviceSurfacePresentModesKHR(gpu, surface, &presentModeCount, presentModes.data()));
        VkSurfaceFormatKHR surfaceFormat = formats[0];
        for (const auto& candidate : formats) {
            if (candidate.format == VK_FORMAT_B8G8R8A8_UNORM && candidate.colorSpace == VK_COLOR_SPACE_SRGB_NONLINEAR_KHR)
                surfaceFormat = candidate;
        }
        VkExtent2D extent = caps.currentExtent;
        String extentSource = "surface-current";
        if (extent.width == std::numeric_limits<uint32>::max()) {
            RECT client{};
            GetClientRect(hwnd, &client);
            extent.width = std::clamp(static_cast<uint32>(std::max<LONG>(client.right - client.left, 1)), caps.minImageExtent.width,
                                      caps.maxImageExtent.width);
            extent.height = std::clamp(static_cast<uint32>(std::max<LONG>(client.bottom - client.top, 1)), caps.minImageExtent.height,
                                       caps.maxImageExtent.height);
            extentSource = "client-clamped";
        }
        if (extent.width == 0 || extent.height == 0) {
            windowState.minimized = true;
            continue;
        }
        const bool readbackSupported = (caps.supportedUsageFlags & VK_IMAGE_USAGE_TRANSFER_SRC_BIT) != 0;
        const bool framebufferHudSupported = (caps.supportedUsageFlags & VK_IMAGE_USAGE_TRANSFER_DST_BIT) != 0;
        if (wantsFinalScreenshot && !readbackSupported) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorSwapchainTransferSourceReadbackUnsupported);
        }
        if (options.statsHud && !framebufferHudSupported) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorSwapchainTransferDestinationHudUnsupported);
        }
        if (!readbackSupported)
            logger.warn(runtime_config::kDiagnosticScreenshotHotkeyReadbackDisabled);

        uint32 imageCount = std::max(caps.minImageCount + 1, 2u);
        String imageCountReason = "min-plus-one";
        if (caps.maxImageCount > 0 && imageCount > caps.maxImageCount) {
            imageCount = caps.maxImageCount;
            imageCountReason = "clamped-to-max";
        }
        const VkPresentModeKHR presentMode = VK_PRESENT_MODE_FIFO_KHR;
        logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                     String(runtime_config::kDiagnosticSwapchainCapabilitiesPrefix) + swapchainFormatName(surfaceFormat.format) +
                         runtime_config::kDiagnosticSwapchainCapabilitiesPresentModePrefix + presentModeName(presentMode) +
                         runtime_config::kDiagnosticSwapchainCapabilitiesImageCountPrefix + std::to_string(imageCount),
                     swapchainCapabilitiesLogContext(caps, formats, presentModes, surfaceFormat, presentMode, extentSource, imageCount,
                                                     imageCountReason, readbackSupported));
        logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                     String(runtime_config::kDiagnosticSwapchainCreatingResourcesPrefix) + std::to_string(extent.width) +
                         runtime_config::kDiagnosticDimensionSeparator + std::to_string(extent.height),
                     swapchainLogContext("create-requested", "surface-capabilities", extent, imageCount, surfaceFormat.format, presentMode,
                                         readbackSupported));
        VkSwapchainCreateInfoKHR swapInfo{VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR};
        swapInfo.surface = surface;
        swapInfo.minImageCount = imageCount;
        swapInfo.imageFormat = surfaceFormat.format;
        swapInfo.imageColorSpace = surfaceFormat.colorSpace;
        swapInfo.imageExtent = extent;
        swapInfo.imageArrayLayers = 1;
        swapInfo.imageUsage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT;
        if (readbackSupported)
            swapInfo.imageUsage |= VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
        if (options.statsHud)
            swapInfo.imageUsage |= VK_IMAGE_USAGE_TRANSFER_DST_BIT;
        swapInfo.imageSharingMode = VK_SHARING_MODE_EXCLUSIVE;
        swapInfo.preTransform = caps.currentTransform;
        swapInfo.compositeAlpha = VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR;
        swapInfo.presentMode = presentMode;
        swapInfo.clipped = VK_TRUE;
        VkSwapchainKHR swapchain = VK_NULL_HANDLE;
        VK_CHECK(f.CreateSwapchainKHR(device, &swapInfo, nullptr, &swapchain));
        UniqueVkSwapchain swapchainOwner(swapchain, VkSwapchainDeleter{&f, device});

        uint32 swapImageCount = 0;
        VK_CHECK(f.GetSwapchainImagesKHR(device, swapchain, &swapImageCount, nullptr));
        Vector<VkImage> images(swapImageCount);
        VK_CHECK(f.GetSwapchainImagesKHR(device, swapchain, &swapImageCount, images.data()));
        logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainCreated,
                     swapchainLogContext("created", "vkCreateSwapchainKHR", extent, swapImageCount, surfaceFormat.format, presentMode,
                                         readbackSupported));
        Vector<UniqueVkImageView> views;
        for (VkImage image : images) {
            VkImageViewCreateInfo viewInfo{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
            viewInfo.image = image;
            viewInfo.viewType = VK_IMAGE_VIEW_TYPE_2D;
            viewInfo.format = surfaceFormat.format;
            viewInfo.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
            viewInfo.subresourceRange.levelCount = 1;
            viewInfo.subresourceRange.layerCount = 1;
            VkImageView view = VK_NULL_HANDLE;
            VK_CHECK(f.CreateImageView(device, &viewInfo, nullptr, &view));
            views.emplace_back(view, VkImageViewDeleter{&f, device});
        }

        const VkFormat depthFormat = VK_FORMAT_D32_SFLOAT;
        GpuImage depthImage = createDepthImage(f, device, allocator, memoryProperties, depthFormat, extent);
        logger.info(runtime_config::kDiagnosticDepthImageCreated);

        const FrameGraphPassDesc frameGraphPass = makeSceneColorDepthFrameGraphPassDesc(surfaceFormat.format, VK_IMAGE_LAYOUT_UNDEFINED,
                                                                                        VK_IMAGE_LAYOUT_PRESENT_SRC_KHR, depthFormat);
        VkRenderPass renderPass = createFrameGraphRenderPass(f, device, frameGraphPass);
        UniqueVkRenderPass renderPassOwner(renderPass, VkRenderPassDeleter{&f, device});

        Vector<UniqueVkFramebuffer> framebuffers;
        for (const UniqueVkImageView& view : views) {
            VkImageView attachments[] = {view.get(), depthImage.viewHandle()};
            VkFramebufferCreateInfo fbInfo{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};
            fbInfo.renderPass = renderPass;
            fbInfo.attachmentCount = 2;
            fbInfo.pAttachments = attachments;
            fbInfo.width = extent.width;
            fbInfo.height = extent.height;
            fbInfo.layers = 1;
            VkFramebuffer framebuffer = VK_NULL_HANDLE;
            VK_CHECK(f.CreateFramebuffer(device, &fbInfo, nullptr, &framebuffer));
            framebuffers.emplace_back(framebuffer, VkFramebufferDeleter{&f, device});
        }

        PipelineVariantCache pipelineCache{};
        (void)getOrCreateScenePipeline(pipelineCache, logger, f, device, renderPass, extent, options.shaderDir,
                                       frameGpuResources[0].descriptors.layout.get(), frameGraphPass,
                                       pipelineVariantKindForRenderMode(windowState.renderMode));
        logger.info(runtime_config::kDiagnosticInitialGraphicsPipelineVariantCreated);
        logger.info(runtime_config::kDiagnosticGraphicsPipelineCreated);

        VkCommandPoolCreateInfo poolInfo{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
        poolInfo.flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;
        poolInfo.queueFamilyIndex = queueFamily;
        VkCommandPool pool = VK_NULL_HANDLE;
        VK_CHECK(f.CreateCommandPool(device, &poolInfo, nullptr, &pool));
        UniqueVkCommandPool poolOwner(pool, VkCommandPoolDeleter{&f, device});
        GpuBuffer readback{};
        if (readbackSupported) {
            readback =
                createReadbackBuffer(f, device, allocator, memoryProperties, static_cast<VkDeviceSize>(extent.width) * extent.height * 4,
                                     runtime_config::kSwapchainReadbackBufferLabel);
            logger.info(runtime_config::kDiagnosticReadbackBufferCreated);
        }
        GpuBuffer statsHudUpload{};
        if (options.statsHud) {
            statsHudUpload = createBuffer(f, device, allocator, memoryProperties,
                                          static_cast<VkDeviceSize>(runtime_config::kStatsHudOverlayWidth) *
                                              runtime_config::kStatsHudOverlayHeight * kColorChannels,
                                          VK_BUFFER_USAGE_TRANSFER_SRC_BIT, nullptr, runtime_config::kStatsHudOverlayUploadBufferLabel);
            logger.info(runtime_config::kDiagnosticStatsHudFramebufferUploadBufferCreated);
        }
        Vector<FrameSyncResources> syncFrames(VisibleFramesInFlight);
        Vector<VkCommandBuffer> commandBuffers(syncFrames.size());
        VkCommandBufferAllocateInfo allocInfo{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
        allocInfo.commandPool = pool;
        allocInfo.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
        allocInfo.commandBufferCount = static_cast<uint32>(commandBuffers.size());
        VK_CHECK(f.AllocateCommandBuffers(device, &allocInfo, commandBuffers.data()));
        VkSemaphoreCreateInfo semInfo{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
        VkFenceCreateInfo fenceInfo{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
        fenceInfo.flags = VK_FENCE_CREATE_SIGNALED_BIT;
        for (size_t frameIndex = 0; frameIndex < syncFrames.size(); ++frameIndex) {
            syncFrames[frameIndex].commandBuffer = commandBuffers[frameIndex];
            VkSemaphore imageAvailable = VK_NULL_HANDLE;
            VkSemaphore renderFinished = VK_NULL_HANDLE;
            VK_CHECK(f.CreateSemaphore(device, &semInfo, nullptr, &imageAvailable));
            VK_CHECK(f.CreateSemaphore(device, &semInfo, nullptr, &renderFinished));
            syncFrames[frameIndex].imageAvailable = UniqueVkSemaphore(imageAvailable, VkSemaphoreDeleter{&f, device});
            syncFrames[frameIndex].renderFinished = UniqueVkSemaphore(renderFinished, VkSemaphoreDeleter{&f, device});
            VkFence fence = VK_NULL_HANDLE;
            VK_CHECK(f.CreateFence(device, &fenceInfo, nullptr, &fence));
            syncFrames[frameIndex].inFlightFence = UniqueVkFence(fence, VkFenceDeleter{&f, device});
            if (timestampSupport.supported) {
                VkQueryPoolCreateInfo queryPoolInfo{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
                queryPoolInfo.queryType = VK_QUERY_TYPE_TIMESTAMP;
                queryPoolInfo.queryCount = 2;
                VkQueryPool queryPool = VK_NULL_HANDLE;
                VK_CHECK(f.CreateQueryPool(device, &queryPoolInfo, nullptr, &queryPool));
                syncFrames[frameIndex].timestampQueryPool = UniqueVkQueryPool(queryPool, VkQueryPoolDeleter{&f, device});
            }
        }
        logger.info(String(runtime_config::kDiagnosticSyncFramesInFlightPrefix) + std::to_string(syncFrames.size()));
        if (timestampSupport.supported) {
            logger.info(String(runtime_config::kDiagnosticTimestampQueryEnabledPrefix) + std::to_string(timestampSupport.validBits) +
                        runtime_config::kDiagnosticTimestampQueryPeriodPrefix + std::to_string(timestampSupport.periodNanoseconds) +
                        runtime_config::kDiagnosticTimestampQueryFrameSlotsPrefix + std::to_string(syncFrames.size()));
        } else {
            logger.warn(String(runtime_config::kDiagnosticTimestampQueryUnavailablePrefix) + std::to_string(timestampSupport.validBits) +
                        runtime_config::kDiagnosticTimestampQueryPeriodPrefix + std::to_string(timestampSupport.periodNanoseconds));
        }
        logGpuMemorySummary(logger, allocator, runtime_config::kDiagnosticMemoryReasonVisibleResourceReady);
        Vector<StatsHudSample> statsHudSamples;

        auto waitForOtherFrames = [&](uint32 activeFrame) {
            for (uint32 frameIndex = 0; frameIndex < static_cast<uint32>(syncFrames.size()); ++frameIndex) {
                if (frameIndex == activeFrame) {
                    continue;
                }
                VkFence fence = syncFrames[frameIndex].inFlightFence.get();
                VK_CHECK(f.WaitForFences(device, 1, &fence, VK_TRUE, UINT64_MAX));
            }
        };

        auto recordFrame = [&](FrameSyncResources& frame, VisibleFrameGpuResources& resources, GraphicsPipeline& activePipeline,
                               uint32 imageIndex, bool captureReadback, bool drawStatsHud) {
            VkCommandBuffer cmd = frame.commandBuffer;
            VK_CHECK(f.ResetCommandBuffer(cmd, 0));
            VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
            VK_CHECK(f.BeginCommandBuffer(cmd, &begin));
            if (timestampSupport.supported && frame.timestampQueryPool) {
                f.CmdResetQueryPool(cmd, frame.timestampQueryPool.get(), 0, 2);
                f.CmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, frame.timestampQueryPool.get(), 0);
            }
            VkClearValue clears[2]{};
            clears[0].color.float32[0] = options.clearColor[0];
            clears[0].color.float32[1] = options.clearColor[1];
            clears[0].color.float32[2] = options.clearColor[2];
            clears[0].color.float32[3] = 1.0f;
            clears[1].depthStencil.depth = 1.0f;
            VkRenderPassBeginInfo rp{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};
            rp.renderPass = renderPass;
            rp.framebuffer = framebuffers[imageIndex].get();
            rp.renderArea.extent = extent;
            rp.clearValueCount = 2;
            rp.pClearValues = clears;
            f.CmdBeginRenderPass(cmd, &rp, VK_SUBPASS_CONTENTS_INLINE);
            f.CmdBindPipeline(cmd, VK_PIPELINE_BIND_POINT_GRAPHICS, activePipeline.pipeline.get());
            f.CmdBindDescriptorSets(cmd, VK_PIPELINE_BIND_POINT_GRAPHICS, activePipeline.layout.get(), 0, 1, &resources.descriptors.set, 0,
                                    nullptr);
            VkBuffer vertexBuffers[] = {vertexBuffer.handle(), resources.instanceBuffer.handle()};
            VkDeviceSize vertexOffsets[] = {0, 0};
            f.CmdBindVertexBuffers(cmd, 0, 2, vertexBuffers, vertexOffsets);
            f.CmdBindIndexBuffer(cmd, indexBuffer.handle(), 0, VK_INDEX_TYPE_UINT16);
            f.CmdDrawIndexed(cmd, static_cast<uint32>(geometry.indices.size()), renderObjectCount(geometry), 0, 0, 0);
            f.CmdEndRenderPass(cmd);
            if (drawStatsHud) {
                copyStatsHudToSwapchainImage(f, cmd, images[imageIndex], statsHudUpload);
            }
            if (captureReadback) {
                VkImageMemoryBarrier toTransfer{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
                toTransfer.srcAccessMask = drawStatsHud ? VK_ACCESS_TRANSFER_WRITE_BIT : VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
                toTransfer.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
                toTransfer.oldLayout = drawStatsHud ? VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL : VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
                toTransfer.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
                toTransfer.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toTransfer.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toTransfer.image = images[imageIndex];
                toTransfer.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
                toTransfer.subresourceRange.levelCount = 1;
                toTransfer.subresourceRange.layerCount = 1;
                f.CmdPipelineBarrier(cmd, drawStatsHud ? VK_PIPELINE_STAGE_TRANSFER_BIT : VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,
                                     VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0, nullptr, 1, &toTransfer);

                VkBufferImageCopy copy{};
                copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
                copy.imageSubresource.layerCount = 1;
                copy.imageExtent = {extent.width, extent.height, 1};
                f.CmdCopyImageToBuffer(cmd, images[imageIndex], VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, readback.handle(), 1, &copy);

                VkImageMemoryBarrier toPresent{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
                toPresent.srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
                toPresent.dstAccessMask = 0;
                toPresent.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
                toPresent.newLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
                toPresent.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toPresent.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toPresent.image = images[imageIndex];
                toPresent.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
                toPresent.subresourceRange.levelCount = 1;
                toPresent.subresourceRange.layerCount = 1;
                f.CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, nullptr, 0, nullptr,
                                     1, &toPresent);
            } else if (drawStatsHud) {
                VkImageMemoryBarrier toPresent{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
                toPresent.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
                toPresent.dstAccessMask = 0;
                toPresent.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
                toPresent.newLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
                toPresent.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toPresent.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
                toPresent.image = images[imageIndex];
                toPresent.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
                toPresent.subresourceRange.levelCount = 1;
                toPresent.subresourceRange.layerCount = 1;
                f.CmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, nullptr, 0, nullptr,
                                     1, &toPresent);
            }
            if (timestampSupport.supported && frame.timestampQueryPool) {
                f.CmdWriteTimestamp(cmd, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, frame.timestampQueryPool.get(), 1);
                frame.timestampSubmitted = true;
                frame.timestampAvailable = false;
                frame.gpuFrameMs = 0.0f;
            }
            VK_CHECK(f.EndCommandBuffer(cmd));
        };

        bool recreate = false;
        auto previousFrameTime = std::chrono::steady_clock::now();
        float32 animationSeconds = options.animationTimeSeconds;
        logger.info(String(runtime_config::kDiagnosticAnimationInitialTimePrefix) + std::to_string(animationSeconds));
        while (!windowState.closeRequested && !recreate) {
            MSG frameMsg{};
            while (PeekMessageW(&frameMsg, nullptr, 0, 0, PM_REMOVE)) {
                TranslateMessage(&frameMsg);
                DispatchMessageW(&frameMsg);
            }
            if (windowState.closeRequested)
                break;
            if (windowState.minimized) {
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainRecreateWhileMinimized,
                             swapchainLogContext("recreate-requested", "minimized", extent, swapImageCount, surfaceFormat.format,
                                                 presentMode, readbackSupported, true, false, false, true));
                recreate = true;
                break;
            }
            while (nextScriptedInput < scriptedInputs.size() && scriptedInputs[nextScriptedInput].frame == rendered + 1) {
                applyScriptedInput(windowState, hwnd, scriptedInputs[nextScriptedInput]);
                ++nextScriptedInput;
            }
            while (nextScriptedResize < scriptedResizes.size() && scriptedResizes[nextScriptedResize].frame == rendered + 1) {
                applyScriptedResize(windowState, hwnd, scriptedResizes[nextScriptedResize]);
                ++nextScriptedResize;
            }
            if (windowState.framebufferResized) {
                windowState.framebufferResized = false;
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainRecreateAfterResize,
                             swapchainLogContext("recreate-requested", "resize", extent, swapImageCount, surfaceFormat.format, presentMode,
                                                 readbackSupported, false, false, false, true));
                recreate = true;
                break;
            }
            FrameSyncResources& frame = syncFrames[currentFrame];
            VkFence frameFence = frame.inFlightFence.get();
            VK_CHECK(f.WaitForFences(device, 1, &frameFence, VK_TRUE, UINT64_MAX));
            float32 completedGpuFrameMs = 0.0f;
            const bool completedGpuTimestampValid = readTimestampFrameMs(f, device, frame, timestampSupport, completedGpuFrameMs);
            frame.timestampAvailable = completedGpuTimestampValid;
            if (completedGpuTimestampValid) {
                frame.gpuFrameMs = completedGpuFrameMs;
            }
            uint32 imageIndex = 0;
            VkResult acquire =
                f.AcquireNextImageKHR(device, swapchain, UINT64_MAX, frame.imageAvailable.get(), VK_NULL_HANDLE, &imageIndex);
            if (acquire == VK_ERROR_OUT_OF_DATE_KHR) {
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainOutOfDateDuringAcquire,
                             swapchainLogContext("recreate-requested", "acquire-out-of-date", extent, swapImageCount, surfaceFormat.format,
                                                 presentMode, readbackSupported, false, true, false, true));
                recreate = true;
                break;
            }
            if (acquire != VK_SUCCESS && acquire != VK_SUBOPTIMAL_KHR) {
                throw std::runtime_error("vkAcquireNextImageKHR failed with VkResult " + std::to_string(acquire));
            }
            const auto now = std::chrono::steady_clock::now();
            const float32 frameSeconds = std::chrono::duration<float32>(now - previousFrameTime).count();
            previousFrameTime = now;
            if (!windowState.camera.paused) {
                animationSeconds += std::min(frameSeconds, runtime_config::kVisibleFrameClampSeconds) * options.animationSpeed;
            } else if (windowState.animationStepRequested) {
                animationSeconds += runtime_config::kPausedStepSeconds * options.animationSpeed;
                windowState.animationStepRequested = false;
                logger.info(runtime_config::kDiagnosticAnimationSteppedOneFrame);
            }
            const float32 angle = geometry.rotates ? animationSeconds * runtime_config::kRotationRadiansPerSecond : 0.0f;
            VisibleFrameGpuResources& frameResources = frameGpuResources[currentFrame];
            const LightingUniform frameLighting = makeLightingUniform(windowState.light, windowState.material, windowState.renderMode);
            uploadLightingUniform(f, device, frameResources.lightingBuffer, frameLighting);
            const InstanceTransformRows cameraRows = makeCameraRows(extent, windowState.camera);
            uploadCameraRows(f, device, frameResources.cameraBuffer, cameraRows);
            const Vector<SceneRenderObject> renderObjects = makeSceneRenderObjects(geometry, angle);
            const Vector<InstanceDrawData> instances = makeInstanceDrawData(renderObjects);
            uploadInstanceDrawData(f, device, frameResources.instanceBuffer, instances);
            const bool hotkeyScreenshotRequested = readbackSupported && windowState.screenshotRequested;
            const uint32 hotkeyScreenshotSequence = windowState.screenshotSequence;
            const bool captureReadback = readbackSupported && (wantsFinalScreenshot || hotkeyScreenshotRequested);
            if (captureReadback) {
                waitForOtherFrames(currentFrame);
            }
            GraphicsPipeline& activePipeline = getOrCreateScenePipeline(
                pipelineCache, logger, f, device, renderPass, extent, options.shaderDir, frameResources.descriptors.layout.get(),
                frameGraphPass, pipelineVariantKindForRenderMode(windowState.renderMode));
            const float32 hudCpuFrameMs = frameSeconds * kMillisecondsPerSecond;
            const float32 hudGpuFrameMs = completedGpuTimestampValid ? completedGpuFrameMs : 0.0f;
            StatsHudDerivedValues hudValues{};
            String hudText;
            if (options.statsHud) {
                appendStatsHudSample(statsHudSamples, hudCpuFrameMs, hudGpuFrameMs, completedGpuTimestampValid);
                hudValues = makeStatsHudDerivedValues(static_cast<uint32>(rendered + 1), sceneTriangleCount, hudCpuFrameMs, hudGpuFrameMs,
                                                      completedGpuTimestampValid, statsHudSamples);
                hudText = formatStatsHudText(options.statsHudProfile, hudValues);
            }
            if (options.statsHud) {
                uploadStatsHudBitmap(statsHudUpload, hudText, surfaceFormat.format);
            }
            VK_CHECK(f.ResetFences(device, 1, &frameFence));
            recordFrame(frame, frameResources, activePipeline, imageIndex, captureReadback, options.statsHud);
            VkPipelineStageFlags waitStage = VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
            VkSemaphore imageAvailable = frame.imageAvailable.get();
            VkSemaphore renderFinished = frame.renderFinished.get();
            VkCommandBuffer frameCommandBuffer = frame.commandBuffer;
            VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
            submit.waitSemaphoreCount = 1;
            submit.pWaitSemaphores = &imageAvailable;
            submit.pWaitDstStageMask = &waitStage;
            submit.commandBufferCount = 1;
            submit.pCommandBuffers = &frameCommandBuffer;
            submit.signalSemaphoreCount = 1;
            submit.pSignalSemaphores = &renderFinished;
            VK_CHECK(f.QueueSubmit(queue, 1, &submit, frameFence));
            VkPresentInfoKHR present{VK_STRUCTURE_TYPE_PRESENT_INFO_KHR};
            present.waitSemaphoreCount = 1;
            present.pWaitSemaphores = &renderFinished;
            present.swapchainCount = 1;
            present.pSwapchains = &swapchain;
            present.pImageIndices = &imageIndex;
            VkResult presentResult = f.QueuePresentKHR(queue, &present);
            if (presentResult == VK_ERROR_OUT_OF_DATE_KHR || presentResult == VK_SUBOPTIMAL_KHR || acquire == VK_SUBOPTIMAL_KHR) {
                const char* recreateReason = "acquire-suboptimal";
                if (presentResult == VK_ERROR_OUT_OF_DATE_KHR) {
                    recreateReason = "present-out-of-date";
                } else if (presentResult == VK_SUBOPTIMAL_KHR) {
                    recreateReason = "present-suboptimal";
                }
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainRecreateAfterPresent,
                             swapchainLogContext("recreate-requested", recreateReason, extent, swapImageCount, surfaceFormat.format,
                                                 presentMode, readbackSupported, false, presentResult == VK_ERROR_OUT_OF_DATE_KHR,
                                                 presentResult == VK_SUBOPTIMAL_KHR || acquire == VK_SUBOPTIMAL_KHR, true));
                recreate = true;
            } else if (presentResult != VK_SUCCESS) {
                throw std::runtime_error("vkQueuePresentKHR failed with VkResult " + std::to_string(presentResult));
            }
            ++rendered;
            if (options.statsHud && (rendered == 1 || rendered % runtime_config::kStatsHudSampleIntervalFrames == 0 || captureReadback)) {
                updateStatsHudTitle(hwnd, hudText);
                updateStatsHudOverlay(windowState.statsHudWindow, hudText);
                logStatsHud(logger, options.statsHudProfile, hudText, hudValues);
            }
            if (rendered <= 5 || rendered % 60 == 0) {
                LogEventContext context;
                context.frame.enabled = true;
                context.frame.index = FrameIndex(static_cast<uint32>(rendered));
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                             String(runtime_config::kDiagnosticPresentedFramePrefix) + std::to_string(rendered), context);
            }
            if (rendered <= 5 || rendered % 60 == 0 || captureReadback) {
                LogEventContext context;
                context.frame.enabled = true;
                context.frame.index = FrameIndex(static_cast<uint32>(rendered));
                context.frame.metricsEnabled = true;
                context.frame.frameSlot = currentFrame;
                context.frame.swapchainImageIndex = imageIndex;
                context.frame.cpuFrameMs = frameSeconds * kMillisecondsPerSecond;
                context.frame.gpuFrameMs = completedGpuTimestampValid ? completedGpuFrameMs : 0.0f;
                context.frame.animationSeconds = animationSeconds;
                context.frame.readback = captureReadback;
                context.frame.gpuTimestampValid = completedGpuTimestampValid;
                context.frameResource = frameResourceLogContext("active-frame", static_cast<uint32>(syncFrames.size()),
                                                                timestampSupport.supported, captureReadback, currentFrame, true)
                                            .frameResource;
                logger.event(LogSeverity::Info, LogCategory::RendererFrameMetrics,
                             String(runtime_config::kDiagnosticFrameMetricsPrefix) + std::to_string(rendered), context);
            }
            if (hotkeyScreenshotRequested) {
                VK_CHECK(f.WaitForFences(device, 1, &frameFence, VK_TRUE, UINT64_MAX));
                const std::filesystem::path path = windowScreenshotPath(options, hotkeyScreenshotSequence);
                writeReadbackPpm(f, device, readback, surfaceFormat.format, extent, path);
                writeScreenshotMetadata(logger, path, runtime_config::kDiagnosticScreenshotWindowHotkeyCaptureKind,
                                        hotkeyScreenshotSequence, options, windowState.viewPreset, windowState.camera, windowState.light,
                                        windowState.material, windowState.renderMode, animationSeconds, extent, surfaceFormat.format);
                LogEventContext context = screenshotLogContext(runtime_config::kDiagnosticScreenshotImageWrittenEvent,
                                                               runtime_config::kDiagnosticScreenshotWindowHotkeyCaptureKind,
                                                               hotkeyScreenshotSequence, path, renderModeName(windowState.renderMode),
                                                               windowState.viewPreset, extent, surfaceFormat.format, true, true, true);
                logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                             String(runtime_config::kDiagnosticScreenshotHotkeyCapturePrefix) + std::to_string(hotkeyScreenshotSequence) +
                                 runtime_config::kDiagnosticScreenshotHotkeyCaptureSeparator + path.string(),
                             context);
                windowState.screenshotRequested = false;
            }
            currentFrame = (currentFrame + 1) % static_cast<uint32>(syncFrames.size());
            if (options.holdSeconds > 0 && rendered >= std::max(options.frames, 1) &&
                std::chrono::steady_clock::now() - start > std::chrono::seconds(options.holdSeconds))
                break;
            if (options.holdSeconds == 0 && rendered >= std::max(options.frames, 1)) {
                std::this_thread::sleep_for(std::chrono::milliseconds(16));
            } else if (rendered >= options.frames && options.holdSeconds > 0) {
                std::this_thread::sleep_for(std::chrono::milliseconds(16));
            }
        }

        f.DeviceWaitIdle(device);
        if (wantsFinalScreenshot && rendered > 0) {
            lastReadback.reset();
            lastReadback = std::move(readback);
            readback = {};
            lastReadbackFormat = surfaceFormat.format;
            lastReadbackExtent = extent;
            lastReadbackViewPreset = windowState.viewPreset;
            lastReadbackCamera = windowState.camera;
            lastReadbackLight = windowState.light;
            lastReadbackMaterial = windowState.material;
            lastReadbackRenderMode = windowState.renderMode;
            lastReadbackAnimationSeconds = animationSeconds;
        }
        for (FrameSyncResources& frame : syncFrames) {
            frame.reset();
        }
        poolOwner.reset();
        pipelineCache.reset();
        statsHudUpload.reset();
        readback.reset();
        framebuffers.clear();
        renderPassOwner.reset();
        depthImage.reset();
        views.clear();
        swapchainOwner.reset();

        if (!recreate || (options.holdSeconds > 0 && rendered >= std::max(options.frames, 1) &&
                          std::chrono::steady_clock::now() - start > std::chrono::seconds(options.holdSeconds)))
            break;
        logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticSwapchainRecreatingResources,
                     swapchainLogContext("recreating", "recreate-loop", extent, swapImageCount, surfaceFormat.format, presentMode,
                                         readbackSupported, false, false, false, true));
    }

    f.DeviceWaitIdle(device);
    if (wantsFinalScreenshot && !lastReadback.empty()) {
        writeReadbackPpm(f, device, lastReadback, lastReadbackFormat, lastReadbackExtent, options.screenshot);
        writeScreenshotMetadata(logger, options.screenshot, runtime_config::kDiagnosticScreenshotWindowFinalCaptureKind, 0, options,
                                lastReadbackViewPreset, lastReadbackCamera, lastReadbackLight, lastReadbackMaterial, lastReadbackRenderMode,
                                lastReadbackAnimationSeconds, lastReadbackExtent, lastReadbackFormat);
        LogEventContext context = screenshotLogContext(runtime_config::kDiagnosticScreenshotImageWrittenEvent,
                                                       runtime_config::kDiagnosticScreenshotWindowFinalCaptureKind, 0, options.screenshot,
                                                       renderModeName(lastReadbackRenderMode), lastReadbackViewPreset, lastReadbackExtent,
                                                       lastReadbackFormat, true, true, false);
        logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                     String(runtime_config::kDiagnosticScreenshotReadbackPrefix) + options.screenshot.string(), context);
        lastReadback.reset();
    }
    logger.info(String(runtime_config::kDiagnosticRenderedFramesTotalPrefix) + std::to_string(rendered));
    for (VisibleFrameGpuResources& resources : frameGpuResources) {
        resources.reset();
    }
    indexBuffer.reset();
    vertexBuffer.reset();
    texture.reset();
    logGpuMemorySummary(logger, allocator, runtime_config::kDiagnosticMemoryReasonVisibleShutdown);
    allocator.reset();
    configureGpuResourceDebugLabels(f, VK_NULL_HANDLE, false);
    deviceOwner.reset();
    surfaceOwner.reset();
    debugMessengerOwner.reset();
    instanceOwner.reset();
    DestroyWindow(hwnd);
    if (windowState.statsHudBrush) {
        DeleteObject(windowState.statsHudBrush);
        windowState.statsHudBrush = nullptr;
    }
    if (f.loader)
        FreeLibrary(f.loader);
    LogEventContext shutdownContext;
    shutdownContext.lifecycle.enabled = true;
    shutdownContext.lifecycle.state = runtime_config::kDiagnosticLifecycleGpuWindowShutdownState;
    shutdownContext.lifecycle.liveResources = liveGpuResourceCount();
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticVisibleShutdownComplete, shutdownContext);
}

void runGpuOffscreen(const GpuRunOptions& options, Logger& logger) {
    logger.info(runtime_config::kDiagnosticHeadlessStartupPath);
    logger.info(String(runtime_config::kDiagnosticSceneGeometryPrefix) + options.scene);
    if (options.screenshot.empty()) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorHeadlessGpuRequiresScreenshot);
    }

    VkFns f{};
    loadGlobal(f);
    Vector<const char*> instanceExtensions;
    const bool debugUtilsAvailable = hasInstanceExtension(f, VK_EXT_DEBUG_UTILS_EXTENSION_NAME);
    if (debugUtilsAvailable)
        instanceExtensions.push_back(VK_EXT_DEBUG_UTILS_EXTENSION_NAME);
    const bool validationAvailable = options.validate && hasInstanceLayer(f, "VK_LAYER_KHRONOS_validation");
    Vector<const char*> instanceLayers;
    if (validationAvailable) {
        instanceLayers.push_back("VK_LAYER_KHRONOS_validation");
        logger.info(runtime_config::kDiagnosticValidationLayerEnabled);
    } else if (options.validate) {
        logger.warn(runtime_config::kDiagnosticValidationLayerUnavailable);
    }
    if (debugUtilsAvailable) {
        logger.info(runtime_config::kDiagnosticDebugUtilsExtensionEnabled);
    } else {
        logger.warn(runtime_config::kDiagnosticDebugUtilsExtensionUnavailable);
    }

    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = runtime_config::kApplicationName;
    app.apiVersion = VK_API_VERSION_1_0;
    VkInstanceCreateInfo instanceInfo{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    instanceInfo.pApplicationInfo = &app;
    instanceInfo.enabledExtensionCount = static_cast<uint32>(instanceExtensions.size());
    instanceInfo.ppEnabledExtensionNames = instanceExtensions.empty() ? nullptr : instanceExtensions.data();
    instanceInfo.enabledLayerCount = static_cast<uint32>(instanceLayers.size());
    instanceInfo.ppEnabledLayerNames = instanceLayers.empty() ? nullptr : instanceLayers.data();
    VkInstance rawInstance = VK_NULL_HANDLE;
    VK_CHECK(f.CreateInstance(&instanceInfo, nullptr, &rawInstance));
    UniqueVkInstance instance(rawInstance, VkInstanceDeleter{&f});
    loadInstance(f, instance.get(), false);

    UniqueVkDebugUtilsMessenger debugMessenger;
    if (debugUtilsAvailable && f.CreateDebugUtilsMessengerEXT) {
        VkDebugUtilsMessengerCreateInfoEXT debugInfo{VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT};
        debugInfo.messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_WARNING_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT;
        debugInfo.messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT |
                                VK_DEBUG_UTILS_MESSAGE_TYPE_PERFORMANCE_BIT_EXT;
        debugInfo.pfnUserCallback = debugCallback;
        debugInfo.pUserData = &logger;
        VkDebugUtilsMessengerEXT rawDebugMessenger = VK_NULL_HANDLE;
        VK_CHECK(f.CreateDebugUtilsMessengerEXT(instance.get(), &debugInfo, nullptr, &rawDebugMessenger));
        debugMessenger = UniqueVkDebugUtilsMessenger(rawDebugMessenger, VkDebugUtilsMessengerDeleter{&f, instance.get()});
        logger.info(runtime_config::kDiagnosticDebugMessengerCreated);
    }
    logValidationStatus(logger, options.validate, validationAvailable, debugUtilsAvailable, static_cast<bool>(debugMessenger));

    uint32 gpuCount = 0;
    VK_CHECK(f.EnumeratePhysicalDevices(instance.get(), &gpuCount, nullptr));
    if (gpuCount == 0)
        throw std::runtime_error(runtime_config::kDiagnosticErrorNoVulkanPhysicalDevices);
    Vector<VkPhysicalDevice> gpus(gpuCount);
    VK_CHECK(f.EnumeratePhysicalDevices(instance.get(), &gpuCount, gpus.data()));
    VkPhysicalDevice gpu = gpus[0];
    VkPhysicalDeviceProperties props{};
    f.GetPhysicalDeviceProperties(gpu, &props);
    VkPhysicalDeviceMemoryProperties memoryProperties{};
    f.GetPhysicalDeviceMemoryProperties(gpu, &memoryProperties);
    uint32 queueFamily = findGraphicsQueue(f, gpu);
    const TimestampQuerySupport timestampSupport = timestampQuerySupport(f, gpu, queueFamily, props);
    logSelectedDevice(logger, f, gpu, props, queueFamily, false, timestampSupport);

    float32 priority = 1.0f;
    VkDeviceQueueCreateInfo queueInfo{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    queueInfo.queueFamilyIndex = queueFamily;
    queueInfo.queueCount = 1;
    queueInfo.pQueuePriorities = &priority;
    VkDeviceCreateInfo deviceInfo{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
    deviceInfo.queueCreateInfoCount = 1;
    deviceInfo.pQueueCreateInfos = &queueInfo;
    VkDevice rawDevice = VK_NULL_HANDLE;
    VK_CHECK(f.CreateDevice(gpu, &deviceInfo, nullptr, &rawDevice));
    UniqueVkDevice device(rawDevice, VkDeviceDeleter{&f});
    loadDevice(f, device.get(), false);
    configureGpuResourceDebugLabels(f, device.get(), debugUtilsAvailable);
    VkQueue queue = VK_NULL_HANDLE;
    f.GetDeviceQueue(device.get(), queueFamily, 0, &queue);
    GpuAllocator allocator = createGpuAllocator(f, instance.get(), gpu, device.get());
    logger.info(runtime_config::kDiagnosticVmaAllocatorCreated);

    const VkExtent2D extent{static_cast<uint32>(options.width), static_cast<uint32>(options.height)};
    const VkFormat colorFormat = VK_FORMAT_R8G8B8A8_UNORM;
    const SceneGeometry geometry = makeSceneGeometry(options.scene);
    logger.info(String(runtime_config::kDiagnosticMaterialSceneIdCountPrefix) + std::to_string(sceneMaterialIdCount(geometry)));
    logRenderObjectSummary(logger, geometry);
    logMaterialPresets(logger);
    TextureResource texture = createProceduralTexture(f, device.get(), allocator, memoryProperties, queue, queueFamily);
    const CameraControls headlessCamera = cameraControlsFromOptions(options);
    const String headlessViewPreset = effectiveViewPreset(options);
    const MaterialControls headlessMaterial = materialControlsFromOptions(options);
    LogEventContext materialContext;
    materialContext.material.enabled = true;
    materialContext.material.reason = runtime_config::kDiagnosticInitialReason;
    materialContext.material.tintR = headlessMaterial.tint[0];
    materialContext.material.tintG = headlessMaterial.tint[1];
    materialContext.material.tintB = headlessMaterial.tint[2];
    materialContext.material.textureMix = headlessMaterial.textureMix;
    materialContext.material.emissive = headlessMaterial.emissive;
    logger.event(LogSeverity::Info, LogCategory::RendererMaterialState,
                 String(runtime_config::kDiagnosticMaterialPrefix) + runtime_config::kDiagnosticInitialReason +
                     runtime_config::kDiagnosticControlSummarySeparator + formatMaterialControls(headlessMaterial),
                 materialContext);
    GpuBuffer cameraBuffer =
        createBuffer(f, device.get(), allocator, memoryProperties, static_cast<VkDeviceSize>(sizeof(InstanceTransformRows)),
                     VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT, nullptr, runtime_config::kCameraUniformBufferLabel);
    GpuBuffer lightingBuffer =
        createBuffer(f, device.get(), allocator, memoryProperties, static_cast<VkDeviceSize>(sizeof(LightingUniform)),
                     VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT, nullptr, runtime_config::kLightingUniformBufferLabel);
    const LightingUniform lighting = makeLightingUniform(options);
    uploadLightingUniform(f, device.get(), lightingBuffer, lighting);
    TextureDescriptors descriptors = createTextureDescriptors(f, device.get(), texture, cameraBuffer, lightingBuffer);
    GpuBuffer vertexBuffer =
        createBuffer(f, device.get(), allocator, memoryProperties, static_cast<VkDeviceSize>(geometry.vertices.size() * sizeof(Vertex)),
                     VK_BUFFER_USAGE_VERTEX_BUFFER_BIT, geometry.vertices.data(), runtime_config::kSceneVertexBufferLabel);
    GpuBuffer indexBuffer =
        createBuffer(f, device.get(), allocator, memoryProperties, static_cast<VkDeviceSize>(geometry.indices.size() * sizeof(uint16)),
                     VK_BUFFER_USAGE_INDEX_BUFFER_BIT, geometry.indices.data(), runtime_config::kSceneIndexBufferLabel);
    GpuBuffer instanceBuffer = createBuffer(f, device.get(), allocator, memoryProperties,
                                            static_cast<VkDeviceSize>(renderObjectCount(geometry) * sizeof(InstanceDrawData)),
                                            VK_BUFFER_USAGE_VERTEX_BUFFER_BIT, nullptr, runtime_config::kInstanceTransformBufferLabel);
    GpuBuffer readback =
        createReadbackBuffer(f, device.get(), allocator, memoryProperties, static_cast<VkDeviceSize>(extent.width) * extent.height * 4,
                             runtime_config::kOffscreenReadbackBufferLabel);
    GpuImage colorImage = createOffscreenColorImage(f, device.get(), allocator, memoryProperties, colorFormat, extent);
    const VkFormat depthFormat = VK_FORMAT_D32_SFLOAT;
    GpuImage depthImage = createDepthImage(f, device.get(), allocator, memoryProperties, depthFormat, extent);
    logger.info(runtime_config::kDiagnosticVertexBufferCreated);
    logger.info(runtime_config::kDiagnosticIndexBufferCreated);
    logger.info(runtime_config::kDiagnosticInstanceTransformBufferCreated);
    logger.info(runtime_config::kDiagnosticCameraUniformBufferCreated);
    logger.info(String(runtime_config::kDiagnosticCameraPresetInitialPrefix) + headlessViewPreset +
                runtime_config::kDiagnosticControlSummarySeparator + formatCameraControls(headlessCamera));
    logger.info(runtime_config::kDiagnosticLightingUniformBufferCreated);
    logger.info(runtime_config::kDiagnosticTextureDescriptorSetCreated);
    logger.info(String(runtime_config::kDiagnosticLightingDirectionPrefix) + std::to_string(lighting.direction[0]) +
                runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(lighting.direction[1]) +
                runtime_config::kDiagnosticVectorComponentSeparator + std::to_string(lighting.direction[2]) +
                runtime_config::kDiagnosticLightingAmbientPrefix + std::to_string(lighting.params[0]) +
                runtime_config::kDiagnosticLightingDiffusePrefix + std::to_string(lighting.params[1]) +
                runtime_config::kDiagnosticLightingModePrefix + options.renderMode);
    if (geometry.rotates)
        logger.info(runtime_config::kDiagnosticSceneUsesRotatingInstanceTransforms);
    if (!geometry.instances.empty())
        logger.info(String(runtime_config::kDiagnosticSceneInstanceCountPrefix) + std::to_string(geometry.instances.size()));
    logger.info(String(runtime_config::kDiagnosticAnimationInitialTimePrefix) + std::to_string(options.animationTimeSeconds));
    logger.info(String(runtime_config::kDiagnosticAnimationSpeedPrefix) + std::to_string(options.animationSpeed));
    logger.info(String(runtime_config::kDiagnosticOffscreenImageCreatedPrefix) + std::to_string(extent.width) +
                runtime_config::kDiagnosticDimensionSeparator + std::to_string(extent.height));
    logger.info(runtime_config::kDiagnosticDepthImageCreated);
    logger.info(runtime_config::kDiagnosticReadbackBufferCreated);
    logGpuMemorySummary(logger, allocator, runtime_config::kDiagnosticMemoryReasonHeadlessResourceReady);

    const FrameGraphPassDesc frameGraphPass = makeSceneColorDepthFrameGraphPassDesc(colorFormat, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
                                                                                    VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, depthFormat);
    UniqueVkRenderPass renderPass(createFrameGraphRenderPass(f, device.get(), frameGraphPass), VkRenderPassDeleter{&f, device.get()});

    VkImageView attachments[] = {colorImage.viewHandle(), depthImage.viewHandle()};
    VkFramebufferCreateInfo fbInfo{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO};
    fbInfo.renderPass = renderPass.get();
    fbInfo.attachmentCount = 2;
    fbInfo.pAttachments = attachments;
    fbInfo.width = extent.width;
    fbInfo.height = extent.height;
    fbInfo.layers = 1;
    VkFramebuffer rawFramebuffer = VK_NULL_HANDLE;
    VK_CHECK(f.CreateFramebuffer(device.get(), &fbInfo, nullptr, &rawFramebuffer));
    UniqueVkFramebuffer framebuffer(rawFramebuffer, VkFramebufferDeleter{&f, device.get()});

    PipelineVariantCache pipelineCache{};
    GraphicsPipeline& pipeline = getOrCreateScenePipeline(pipelineCache, logger, f, device.get(), renderPass.get(), extent,
                                                          options.shaderDir, descriptors.layout.get(), frameGraphPass,
                                                          pipelineVariantKindForRenderMode(renderModeFromString(options.renderMode)));
    logger.info(runtime_config::kDiagnosticGraphicsPipelineCreated);

    VkCommandPoolCreateInfo poolInfo{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
    poolInfo.flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;
    poolInfo.queueFamilyIndex = queueFamily;
    VkCommandPool rawPool = VK_NULL_HANDLE;
    VK_CHECK(f.CreateCommandPool(device.get(), &poolInfo, nullptr, &rawPool));
    UniqueVkCommandPool pool(rawPool, VkCommandPoolDeleter{&f, device.get()});
    VkCommandBuffer commandBuffer = VK_NULL_HANDLE;
    VkCommandBufferAllocateInfo allocInfo{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    allocInfo.commandPool = pool.get();
    allocInfo.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
    allocInfo.commandBufferCount = 1;
    VK_CHECK(f.AllocateCommandBuffers(device.get(), &allocInfo, &commandBuffer));

    VkFenceCreateInfo fenceInfo{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VkFence rawFence = VK_NULL_HANDLE;
    VK_CHECK(f.CreateFence(device.get(), &fenceInfo, nullptr, &rawFence));
    UniqueVkFence fence(rawFence, VkFenceDeleter{&f, device.get()});

    const int totalFrames = std::max(options.frames, 1);
    const bool dumpFrameSequence = !options.frameDumpDir.empty();
    for (int frame = 0; frame < totalFrames; ++frame) {
        const bool finalFrame = frame + 1 == totalFrames;
        VK_CHECK(f.ResetCommandBuffer(commandBuffer, 0));
        VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        VK_CHECK(f.BeginCommandBuffer(commandBuffer, &begin));

        VkImageMemoryBarrier toColor{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        toColor.srcAccessMask = frame == 0 ? 0 : VK_ACCESS_TRANSFER_READ_BIT;
        toColor.dstAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
        toColor.oldLayout = frame == 0 ? VK_IMAGE_LAYOUT_UNDEFINED : VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        toColor.newLayout = VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;
        toColor.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toColor.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toColor.image = colorImage.handle();
        toColor.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        toColor.subresourceRange.levelCount = 1;
        toColor.subresourceRange.layerCount = 1;
        f.CmdPipelineBarrier(commandBuffer, frame == 0 ? VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT : VK_PIPELINE_STAGE_TRANSFER_BIT,
                             VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT, 0, 0, nullptr, 0, nullptr, 1, &toColor);

        VkClearValue clears[2]{};
        clears[0].color.float32[0] = options.clearColor[0];
        clears[0].color.float32[1] = options.clearColor[1];
        clears[0].color.float32[2] = options.clearColor[2];
        clears[0].color.float32[3] = 1.0f;
        clears[1].depthStencil.depth = 1.0f;
        VkRenderPassBeginInfo rp{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO};
        rp.renderPass = renderPass.get();
        rp.framebuffer = framebuffer.get();
        rp.renderArea.extent = extent;
        rp.clearValueCount = 2;
        rp.pClearValues = clears;
        f.CmdBeginRenderPass(commandBuffer, &rp, VK_SUBPASS_CONTENTS_INLINE);
        f.CmdBindPipeline(commandBuffer, VK_PIPELINE_BIND_POINT_GRAPHICS, pipeline.pipeline.get());
        f.CmdBindDescriptorSets(commandBuffer, VK_PIPELINE_BIND_POINT_GRAPHICS, pipeline.layout.get(), 0, 1, &descriptors.set, 0, nullptr);
        VkBuffer vertexBuffers[] = {vertexBuffer.handle(), instanceBuffer.handle()};
        VkDeviceSize vertexOffsets[] = {0, 0};
        f.CmdBindVertexBuffers(commandBuffer, 0, 2, vertexBuffers, vertexOffsets);
        f.CmdBindIndexBuffer(commandBuffer, indexBuffer.handle(), 0, VK_INDEX_TYPE_UINT16);
        const float32 frameAnimationSeconds =
            options.animationTimeSeconds +
            (static_cast<float32>(frame) * runtime_config::kHeadlessFrameStepSeconds * options.animationSpeed);
        const float32 angle =
            geometry.rotates
                ? runtime_config::kHeadlessBaseAngleRadians + (options.animationTimeSeconds * runtime_config::kRotationRadiansPerSecond) +
                      (static_cast<float32>(frame) * (runtime_config::kHeadlessFrameAngleStepRadians * options.animationSpeed))
                : 0.0f;
        const InstanceTransformRows cameraRows = makeCameraRows(extent, headlessCamera);
        uploadCameraRows(f, device.get(), cameraBuffer, cameraRows);
        const Vector<SceneRenderObject> renderObjects = makeSceneRenderObjects(geometry, angle);
        const Vector<InstanceDrawData> instances = makeInstanceDrawData(renderObjects);
        uploadInstanceDrawData(f, device.get(), instanceBuffer, instances);
        f.CmdDrawIndexed(commandBuffer, static_cast<uint32>(geometry.indices.size()), renderObjectCount(geometry), 0, 0, 0);
        f.CmdEndRenderPass(commandBuffer);

        VkImageMemoryBarrier toTransfer{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
        toTransfer.srcAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
        toTransfer.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
        toTransfer.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        toTransfer.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        toTransfer.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toTransfer.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
        toTransfer.image = colorImage.handle();
        toTransfer.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
        toTransfer.subresourceRange.levelCount = 1;
        toTransfer.subresourceRange.layerCount = 1;
        f.CmdPipelineBarrier(commandBuffer, VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, nullptr, 0,
                             nullptr, 1, &toTransfer);

        if (dumpFrameSequence || finalFrame) {
            VkBufferImageCopy copy{};
            copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
            copy.imageSubresource.layerCount = 1;
            copy.imageExtent = {extent.width, extent.height, 1};
            f.CmdCopyImageToBuffer(commandBuffer, colorImage.handle(), VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, readback.handle(), 1, &copy);
        }
        VK_CHECK(f.EndCommandBuffer(commandBuffer));

        VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
        submit.commandBufferCount = 1;
        submit.pCommandBuffers = &commandBuffer;
        VkFence rawFenceForSubmit = fence.get();
        VK_CHECK(f.ResetFences(device.get(), 1, &rawFenceForSubmit));
        VK_CHECK(f.QueueSubmit(queue, 1, &submit, fence.get()));
        VK_CHECK(f.WaitForFences(device.get(), 1, &rawFenceForSubmit, VK_TRUE, UINT64_MAX));
        logger.info(String(runtime_config::kDiagnosticOffscreenRenderSubmittedFramePrefix) + std::to_string(frame + 1));
        logger.info(String(runtime_config::kDiagnosticPresentedFramePrefix) + std::to_string(frame + 1));
        if (dumpFrameSequence) {
            std::ostringstream name;
            name << runtime_config::kDiagnosticScreenshotFrameDumpFilePrefix << std::setw(3) << std::setfill('0') << (frame + 1)
                 << runtime_config::kFileFormatScreenshotImageExtension;
            const std::filesystem::path framePath = options.frameDumpDir / name.str();
            writeReadbackPpm(f, device.get(), readback, colorFormat, extent, framePath);
            writeScreenshotMetadata(logger, framePath, runtime_config::kDiagnosticScreenshotHeadlessFrameCaptureKind,
                                    static_cast<uint32>(frame + 1), options, headlessViewPreset, headlessCamera,
                                    lightControlsFromOptions(options), headlessMaterial, renderModeFromString(options.renderMode),
                                    frameAnimationSeconds, extent, colorFormat);
            logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                         String(runtime_config::kDiagnosticScreenshotOffscreenFrameDumpPrefix) + std::to_string(frame + 1),
                         screenshotLogContext(runtime_config::kDiagnosticScreenshotImageWrittenEvent,
                                              runtime_config::kDiagnosticScreenshotHeadlessFrameCaptureKind, static_cast<uint32>(frame + 1),
                                              framePath, renderModeName(renderModeFromString(options.renderMode)), headlessViewPreset,
                                              extent, colorFormat, true, true, true));
        }
    }

    writeReadbackPpm(f, device.get(), readback, colorFormat, extent, options.screenshot);
    const float32 finalAnimationSeconds =
        options.animationTimeSeconds +
        (static_cast<float32>(std::max(totalFrames - 1, 0)) * runtime_config::kHeadlessFrameStepSeconds * options.animationSpeed);
    writeScreenshotMetadata(logger, options.screenshot, runtime_config::kDiagnosticScreenshotHeadlessFinalCaptureKind, 0, options,
                            headlessViewPreset, headlessCamera, lightControlsFromOptions(options), headlessMaterial,
                            renderModeFromString(options.renderMode), finalAnimationSeconds, extent, colorFormat);
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticScreenshotOffscreenReadbackPrefix) + options.screenshot.string(),
                 screenshotLogContext(runtime_config::kDiagnosticScreenshotImageWrittenEvent,
                                      runtime_config::kDiagnosticScreenshotHeadlessFinalCaptureKind, 0, options.screenshot,
                                      renderModeName(renderModeFromString(options.renderMode)), headlessViewPreset, extent, colorFormat,
                                      true, true, true));

    f.DeviceWaitIdle(device.get());
    fence.reset();
    pool.reset();
    pipeline.reset();
    framebuffer.reset();
    renderPass.reset();
    depthImage.reset();
    colorImage.reset();
    readback.reset();
    instanceBuffer.reset();
    indexBuffer.reset();
    vertexBuffer.reset();
    descriptors.reset();
    lightingBuffer.reset();
    cameraBuffer.reset();
    texture.reset();
    logGpuMemorySummary(logger, allocator, runtime_config::kDiagnosticMemoryReasonHeadlessShutdown);
    allocator.reset();
    configureGpuResourceDebugLabels(f, VK_NULL_HANDLE, false);
    device.reset();
    debugMessenger.reset();
    instance.reset();
    if (f.loader)
        FreeLibrary(f.loader);
    logger.info(runtime_config::kDiagnosticHeadlessOffscreenShutdownComplete);
}

} // namespace vksample
