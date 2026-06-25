#define VMA_IMPLEMENTATION
#ifdef _MSC_VER
#pragma warning(push, 0)
#endif
#include "vksample/VulkanRendererUtils.hpp"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "vksample/Log.hpp"
#include "vksample/RuntimeConfig.hpp"
#include "vksample/SceneGeometry.hpp"
#include "vksample/generated/RenderGraphContract.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace vksample {
namespace {

ResourceRegistry& gpuResourceRegistry() {
    static ResourceRegistry registry;
    return registry;
}

Vector<char> readFile(const std::filesystem::path& path) {
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file)
        throw std::runtime_error(String(runtime_config::kDiagnosticErrorFileOpenPrefix) + path.string());
    const auto size = file.tellg();
    Vector<char> data(static_cast<std::size_t>(size));
    file.seekg(0);
    file.read(data.data(), size);
    return data;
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

StringView pipelineVariantKindName(PipelineVariantKind kind) {
    namespace contract = vksample::generated::render_graph;
    return contract::pipelineVariantId(pipelineVariantHandle(kind));
}

const char* boolName(bool value) {
    return value ? "true" : "false";
}

const char* imageLayoutName(VkImageLayout layout) {
    switch (layout) {
    case VK_IMAGE_LAYOUT_UNDEFINED:
        return "undefined";
    case VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL:
        return "transfer-dst";
    case VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL:
        return "transfer-src";
    case VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL:
        return "color-attachment";
    case VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL:
        return "depth-stencil-attachment";
    case VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL:
        return "shader-read-only";
    case VK_IMAGE_LAYOUT_PRESENT_SRC_KHR:
        return "present-src";
    default:
        return "other";
    }
}

const char* formatName(VkFormat format) {
    switch (format) {
    case VK_FORMAT_R8G8B8A8_UNORM:
        return runtime_config::kDiagnosticFormatNameR8G8B8A8Unorm;
    default:
        return runtime_config::kDiagnosticFormatNameOther;
    }
}

vksample::generated::render_graph::FrameGraphPassHandle frameGraphPassHandle(FrameGraphPassKind kind) {
    namespace contract = vksample::generated::render_graph;
    switch (kind) {
    case FrameGraphPassKind::SceneColorDepth:
        return contract::FrameGraphPassHandle::SceneColorDepth;
    }
    return contract::FrameGraphPassHandle::Count;
}

StringView frameGraphPassKindName(FrameGraphPassKind kind) {
    namespace contract = vksample::generated::render_graph;
    return contract::frameGraphPassId(frameGraphPassHandle(kind));
}

StringView frameGraphRenderGraphPassName(FrameGraphPassKind kind) {
    namespace contract = vksample::generated::render_graph;
    return contract::renderGraphPassIdForFrameGraphPass(frameGraphPassHandle(kind));
}

String pipelineVariantKeySummary(const PipelineVariantKey& key) {
    return String(pipelineVariantKindName(key.kind)) + runtime_config::kDiagnosticPipelineVariantDescriptorBindingsPrefix +
           std::to_string(key.descriptorBindingCount) + runtime_config::kDiagnosticPipelineVariantVertexBindingsPrefix +
           std::to_string(key.vertexBindingCount) + runtime_config::kDiagnosticPipelineVariantVertexAttributesPrefix +
           std::to_string(key.vertexAttributeCount) + runtime_config::kDiagnosticPipelineVariantFrameGraphPrefix +
           String(frameGraphPassKindName(key.frameGraphKind)) + runtime_config::kDiagnosticPipelineVariantColorAttachmentsPrefix +
           std::to_string(key.colorAttachmentCount) + runtime_config::kDiagnosticPipelineVariantShaderInterfacePrefix +
           std::to_string(key.shaderInterfaceVersion) + runtime_config::kDiagnosticPipelineVariantDepthTestPrefix +
           boolName(key.depthTest) + runtime_config::kDiagnosticPipelineVariantDepthWritePrefix + boolName(key.depthWrite);
}

String sceneShaderInterfaceSummary(const SceneShaderInterfaceContract& contract) {
    return String(runtime_config::kDiagnosticShaderInterfaceVersionPrefix) + std::to_string(contract.version) +
           runtime_config::kDiagnosticShaderInterfaceDescriptorSetPrefix + std::to_string(contract.descriptorSet) +
           runtime_config::kDiagnosticShaderInterfaceDescriptorBindingsPrefix + std::to_string(contract.descriptorBindingCount) +
           runtime_config::kDiagnosticShaderInterfaceVertexBindingsPrefix + std::to_string(contract.vertexBindingCount) +
           runtime_config::kDiagnosticShaderInterfaceVertexAttributesPrefix + std::to_string(contract.vertexAttributeCount) +
           runtime_config::kDiagnosticShaderInterfacePositionPrefix + std::to_string(contract.positionLocation) +
           runtime_config::kDiagnosticShaderInterfaceNormalPrefix + std::to_string(contract.normalLocation) +
           runtime_config::kDiagnosticShaderInterfaceColorPrefix + std::to_string(contract.colorLocation) +
           runtime_config::kDiagnosticShaderInterfaceUvPrefix + std::to_string(contract.uvLocation) +
           runtime_config::kDiagnosticShaderInterfaceInstanceTransformPrefix + std::to_string(contract.instanceTransformLocation) +
           runtime_config::kDiagnosticShaderInterfaceInstanceMaterialPrefix + std::to_string(contract.instanceMaterialLocation);
}

LogEventContext sceneShaderInterfaceLogContext(const SceneShaderInterfaceContract& contract) {
    LogEventContext context;
    context.shaderInterface.enabled = true;
    context.shaderInterface.version = contract.version;
    context.shaderInterface.descriptorSet = contract.descriptorSet;
    context.shaderInterface.descriptorBindings = contract.descriptorBindingCount;
    context.shaderInterface.vertexBindings = contract.vertexBindingCount;
    context.shaderInterface.vertexAttributes = contract.vertexAttributeCount;
    context.shaderInterface.positionLocation = contract.positionLocation;
    context.shaderInterface.normalLocation = contract.normalLocation;
    context.shaderInterface.colorLocation = contract.colorLocation;
    context.shaderInterface.uvLocation = contract.uvLocation;
    context.shaderInterface.instanceTransformLocation = contract.instanceTransformLocation;
    context.shaderInterface.instanceMaterialLocation = contract.instanceMaterialLocation;
    return context;
}

LogEventContext pipelineCacheLogContext(StringView event, const PipelineVariantKey& key, const PipelineVariantCache& cache) {
    LogEventContext context;
    context.pipeline.enabled = true;
    context.pipeline.event = String(event);
    context.pipeline.variant = pipelineVariantKindName(key.kind);
    context.pipeline.frameGraphPass = frameGraphPassKindName(key.frameGraphKind);
    context.pipeline.renderGraphPass = frameGraphRenderGraphPassName(key.frameGraphKind);
    context.pipeline.renderGraphMapped = !context.pipeline.renderGraphPass.empty();
    context.pipeline.descriptorBindings = key.descriptorBindingCount;
    context.pipeline.vertexBindings = key.vertexBindingCount;
    context.pipeline.vertexAttributes = key.vertexAttributeCount;
    context.pipeline.colorAttachments = key.colorAttachmentCount;
    context.pipeline.shaderInterfaceVersion = key.shaderInterfaceVersion;
    context.pipeline.depthTest = key.depthTest;
    context.pipeline.depthWrite = key.depthWrite;
    context.pipeline.hits = cache.hits;
    context.pipeline.misses = cache.misses;
    context.pipeline.creates = cache.creates;
    return context;
}

String textureUploadPlanSummary(const TextureUploadPlan& plan, VkExtent3D extent, VkDeviceSize byteCount) {
    return String(runtime_config::kDiagnosticTextureUploadPlanFormatPrefix) + formatName(plan.format) +
           runtime_config::kDiagnosticTextureUploadPlanExtentPrefix + std::to_string(extent.width) +
           runtime_config::kDiagnosticTextureUploadExtentDimensionSeparator + std::to_string(extent.height) +
           runtime_config::kDiagnosticTextureUploadPlanBytesPrefix + std::to_string(static_cast<uint64>(byteCount)) +
           runtime_config::kDiagnosticTextureUploadPlanBytesPerTexelPrefix + std::to_string(plan.bytesPerTexel) +
           runtime_config::kDiagnosticTextureUploadPlanInitialLayoutPrefix + imageLayoutName(plan.initialLayout) +
           runtime_config::kDiagnosticTextureUploadPlanTransferLayoutPrefix + imageLayoutName(plan.transferLayout) +
           runtime_config::kDiagnosticTextureUploadPlanShaderLayoutPrefix + imageLayoutName(plan.shaderLayout) +
           runtime_config::kDiagnosticTextureUploadPlanWaitForUploadFencePrefix + boolName(plan.waitForUploadFence);
}

LogEventContext textureUploadLogContext(StringView event, const TextureUploadPlan& plan, VkExtent3D extent, VkDeviceSize byteCount,
                                        VkImageLayout oldLayout = VK_IMAGE_LAYOUT_UNDEFINED,
                                        VkImageLayout newLayout = VK_IMAGE_LAYOUT_UNDEFINED, bool includeTransition = false) {
    LogEventContext context;
    context.textureUpload.enabled = true;
    context.textureUpload.event = String(event);
    context.textureUpload.format = formatName(plan.format);
    context.textureUpload.width = extent.width;
    context.textureUpload.height = extent.height;
    context.textureUpload.bytes = static_cast<uint64>(byteCount);
    context.textureUpload.bytesPerTexel = plan.bytesPerTexel;
    context.textureUpload.initialLayout = imageLayoutName(plan.initialLayout);
    context.textureUpload.transferLayout = imageLayoutName(plan.transferLayout);
    context.textureUpload.shaderLayout = imageLayoutName(plan.shaderLayout);
    context.textureUpload.waitForUploadFence = plan.waitForUploadFence;
    if (includeTransition) {
        context.textureUpload.oldLayout = imageLayoutName(oldLayout);
        context.textureUpload.newLayout = imageLayoutName(newLayout);
    }
    return context;
}

String bufferUsageName(VkBufferUsageFlags usage) {
    Vector<String> names;
    if ((usage & VK_BUFFER_USAGE_TRANSFER_SRC_BIT) != 0)
        names.push_back("transfer-src");
    if ((usage & VK_BUFFER_USAGE_TRANSFER_DST_BIT) != 0)
        names.push_back("transfer-dst");
    if ((usage & VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT) != 0)
        names.push_back("uniform");
    if ((usage & VK_BUFFER_USAGE_VERTEX_BUFFER_BIT) != 0)
        names.push_back("vertex");
    if ((usage & VK_BUFFER_USAGE_INDEX_BUFFER_BIT) != 0)
        names.push_back("index");
    if (names.empty())
        return "other";
    String result = names.front();
    for (size_t i = 1; i < names.size(); ++i) {
        result += "|";
        result += names[i];
    }
    return result;
}

LogEventContext bufferUploadLogContext(StringView event, StringView name, VkBufferUsageFlags usage, VkDeviceSize bytes, bool initialData,
                                       bool staged, bool waitForFence) {
    LogEventContext context;
    context.bufferUpload.enabled = true;
    context.bufferUpload.event = String(event);
    context.bufferUpload.name = String(name);
    context.bufferUpload.usage = bufferUsageName(usage);
    context.bufferUpload.bytes = static_cast<uint64>(bytes);
    context.bufferUpload.initialData = initialData;
    context.bufferUpload.hostVisible = true;
    context.bufferUpload.hostCoherent = true;
    context.bufferUpload.staged = staged;
    context.bufferUpload.waitForFence = waitForFence;
    return context;
}

String frameGraphPassSummary(const FrameGraphPassDesc& desc) {
    return String(frameGraphPassKindName(desc.kind)) + runtime_config::kDiagnosticFrameGraphColorAttachmentsPrefix +
           std::to_string(desc.colorAttachmentCount) + runtime_config::kDiagnosticFrameGraphHasDepthPrefix +
           boolName(desc.renderPass.hasDepth) + runtime_config::kDiagnosticFrameGraphWritesDepthPrefix + boolName(desc.writesDepth) +
           runtime_config::kDiagnosticFrameGraphColorInitialPrefix + imageLayoutName(desc.renderPass.color.initialLayout) +
           runtime_config::kDiagnosticFrameGraphColorFinalPrefix + imageLayoutName(desc.renderPass.color.finalLayout) +
           runtime_config::kDiagnosticFrameGraphDepthFinalPrefix + imageLayoutName(desc.renderPass.depth.finalLayout);
}

LogEventContext frameGraphLogContext(const FrameGraphPassDesc& desc) {
    LogEventContext context;
    context.frameGraph.enabled = true;
    context.frameGraph.pass = frameGraphPassKindName(desc.kind);
    context.frameGraph.renderGraphPass = frameGraphRenderGraphPassName(desc.kind);
    context.frameGraph.renderGraphMapped = !context.frameGraph.renderGraphPass.empty();
    context.frameGraph.colorAttachments = desc.colorAttachmentCount;
    context.frameGraph.hasDepth = desc.renderPass.hasDepth;
    context.frameGraph.writesDepth = desc.writesDepth;
    context.frameGraph.colorInitialLayout = imageLayoutName(desc.renderPass.color.initialLayout);
    context.frameGraph.colorFinalLayout = imageLayoutName(desc.renderPass.color.finalLayout);
    context.frameGraph.depthFinalLayout = imageLayoutName(desc.renderPass.depth.finalLayout);
    return context;
}

} // namespace

ResourceId ResourceRegistry::registerResource(StringView type, StringView debugName) {
    const ResourceId id{nextId_++};
    records_.push_back(ResourceRecord{id, String(type), String(debugName), {}});
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = id;
        context.resource.name = String(debugName);
        context.resource.type = String(type);
        context.resource.event = runtime_config::kDiagnosticResourceEventRegistered;
        context.resource.liveResourcesAfter = static_cast<uint64>(records_.size());
        context.resource.liveResourcesAfterKnown = true;
        logger->event(LogSeverity::Info, LogCategory::RendererResourceLifecycle,
                      String(runtime_config::kDiagnosticResourceRegisteredPrefix) + String(debugName), context);
    }
    return id;
}

void VkInstanceDeleter::operator()(VkInstance instance) const noexcept {
    if (f && f->DestroyInstance && instance != VK_NULL_HANDLE) {
        f->DestroyInstance(instance, nullptr);
    }
}

void VkDeviceDeleter::operator()(VkDevice device) const noexcept {
    if (f && f->DestroyDevice && device != VK_NULL_HANDLE) {
        f->DestroyDevice(device, nullptr);
    }
}

void VkSurfaceDeleter::operator()(VkSurfaceKHR surface) const noexcept {
    if (f && f->DestroySurfaceKHR && instance != VK_NULL_HANDLE && surface != VK_NULL_HANDLE) {
        f->DestroySurfaceKHR(instance, surface, nullptr);
    }
}

void VkDebugUtilsMessengerDeleter::operator()(VkDebugUtilsMessengerEXT messenger) const noexcept {
    if (f && f->DestroyDebugUtilsMessengerEXT && instance != VK_NULL_HANDLE && messenger != VK_NULL_HANDLE) {
        f->DestroyDebugUtilsMessengerEXT(instance, messenger, nullptr);
    }
}

void VkFenceDeleter::operator()(VkFence fence) const noexcept {
    if (f && f->DestroyFence && device != VK_NULL_HANDLE && fence != VK_NULL_HANDLE) {
        f->DestroyFence(device, fence, nullptr);
    }
}

void VkCommandPoolDeleter::operator()(VkCommandPool pool) const noexcept {
    if (f && f->DestroyCommandPool && device != VK_NULL_HANDLE && pool != VK_NULL_HANDLE) {
        f->DestroyCommandPool(device, pool, nullptr);
    }
}

void VkSemaphoreDeleter::operator()(VkSemaphore semaphore) const noexcept {
    if (f && f->DestroySemaphore && device != VK_NULL_HANDLE && semaphore != VK_NULL_HANDLE) {
        f->DestroySemaphore(device, semaphore, nullptr);
    }
}

void VkSwapchainDeleter::operator()(VkSwapchainKHR swapchain) const noexcept {
    if (f && f->DestroySwapchainKHR && device != VK_NULL_HANDLE && swapchain != VK_NULL_HANDLE) {
        f->DestroySwapchainKHR(device, swapchain, nullptr);
    }
}

void VkImageViewDeleter::operator()(VkImageView view) const noexcept {
    if (f && f->DestroyImageView && device != VK_NULL_HANDLE && view != VK_NULL_HANDLE) {
        f->DestroyImageView(device, view, nullptr);
    }
}

void VkFramebufferDeleter::operator()(VkFramebuffer framebuffer) const noexcept {
    if (f && f->DestroyFramebuffer && device != VK_NULL_HANDLE && framebuffer != VK_NULL_HANDLE) {
        f->DestroyFramebuffer(device, framebuffer, nullptr);
    }
}

void VkRenderPassDeleter::operator()(VkRenderPass renderPass) const noexcept {
    if (f && f->DestroyRenderPass && device != VK_NULL_HANDLE && renderPass != VK_NULL_HANDLE) {
        f->DestroyRenderPass(device, renderPass, nullptr);
    }
}

void VkSamplerDeleter::operator()(VkSampler sampler) const noexcept {
    if (f && f->DestroySampler && device != VK_NULL_HANDLE && sampler != VK_NULL_HANDLE) {
        f->DestroySampler(device, sampler, nullptr);
    }
}

void VkDescriptorSetLayoutDeleter::operator()(VkDescriptorSetLayout layout) const noexcept {
    if (f && f->DestroyDescriptorSetLayout && device != VK_NULL_HANDLE && layout != VK_NULL_HANDLE) {
        f->DestroyDescriptorSetLayout(device, layout, nullptr);
    }
}

void VkDescriptorPoolDeleter::operator()(VkDescriptorPool pool) const noexcept {
    if (f && f->DestroyDescriptorPool && device != VK_NULL_HANDLE && pool != VK_NULL_HANDLE) {
        f->DestroyDescriptorPool(device, pool, nullptr);
    }
}

void VkPipelineLayoutDeleter::operator()(VkPipelineLayout layout) const noexcept {
    if (f && f->DestroyPipelineLayout && device != VK_NULL_HANDLE && layout != VK_NULL_HANDLE) {
        f->DestroyPipelineLayout(device, layout, nullptr);
    }
}

void VkPipelineDeleter::operator()(VkPipeline pipeline) const noexcept {
    if (f && f->DestroyPipeline && device != VK_NULL_HANDLE && pipeline != VK_NULL_HANDLE) {
        f->DestroyPipeline(device, pipeline, nullptr);
    }
}

void VkShaderModuleDeleter::operator()(VkShaderModule shader) const noexcept {
    if (f && f->DestroyShaderModule && device != VK_NULL_HANDLE && shader != VK_NULL_HANDLE) {
        f->DestroyShaderModule(device, shader, nullptr);
    }
}

void VkQueryPoolDeleter::operator()(VkQueryPool queryPool) const noexcept {
    if (f && f->DestroyQueryPool && device != VK_NULL_HANDLE && queryPool != VK_NULL_HANDLE) {
        f->DestroyQueryPool(device, queryPool, nullptr);
    }
}

void FrameSyncResources::reset() {
    timestampQueryPool.reset();
    inFlightFence.reset();
    renderFinished.reset();
    imageAvailable.reset();
    timestampSubmitted = false;
    timestampAvailable = false;
    gpuFrameMs = 0.0f;
    commandBuffer = VK_NULL_HANDLE;
}

void ResourceRegistry::labelVulkanObject(ResourceId id, StringView handleType, VkObjectType objectType, uint64 objectHandle) {
    auto it = std::find_if(records_.begin(), records_.end(), [id](const ResourceRecord& record) { return record.id == id; });
    if (it == records_.end()) {
        return;
    }
    it->vulkanHandleType = String(handleType);
    setDebugName(it->debugName, objectType, objectHandle);
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = it->id;
        context.resource.name = it->debugName;
        context.resource.type = it->type;
        context.vulkan.enabled = true;
        context.vulkan.handleType = String(handleType);
        logger->event(LogSeverity::Debug, LogCategory::RendererResourceLabel,
                      String(runtime_config::kDiagnosticResourceLabelAppliedPrefix) + it->debugName, context);
    }
}

void ResourceRegistry::unregisterResource(ResourceId id) {
    if (id.value() == 0) {
        return;
    }
    const auto found = std::find_if(records_.begin(), records_.end(), [id](const ResourceRecord& record) { return record.id == id; });
    if (found == records_.end()) {
        if (Logger* logger = activeLogger()) {
            LogEventContext context;
            context.resource.enabled = true;
            context.resource.id = id;
            context.resource.name = "unknown-resource";
            context.resource.type = "unknown";
            context.resource.event = runtime_config::kDiagnosticResourceEventUnregisterUnknown;
            context.resource.liveResourcesAfter = static_cast<uint64>(records_.size());
            context.resource.liveResourcesAfterKnown = true;
            logger->event(LogSeverity::Error, LogCategory::RendererResourceLifecycle,
                          String(runtime_config::kDiagnosticResourceUnregisterUnknownPrefix) + std::to_string(id.value()), context);
        }
        return;
    }
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = found->id;
        context.resource.name = found->debugName;
        context.resource.type = found->type;
        context.resource.event = runtime_config::kDiagnosticResourceEventUnregistered;
        context.resource.liveResourcesAfter = static_cast<uint64>(records_.size() - 1);
        context.resource.liveResourcesAfterKnown = true;
        if (!found->vulkanHandleType.empty()) {
            context.vulkan.enabled = true;
            context.vulkan.handleType = found->vulkanHandleType;
        }
        logger->event(LogSeverity::Info, LogCategory::RendererResourceLifecycle,
                      String(runtime_config::kDiagnosticResourceUnregisteredPrefix) + found->debugName, context);
    }
    const auto it = std::remove_if(records_.begin(), records_.end(), [id](const ResourceRecord& record) { return record.id == id; });
    records_.erase(it, records_.end());
}

uint64 ResourceRegistry::liveCount() const {
    return static_cast<uint64>(records_.size());
}

Vector<ResourceRecord> ResourceRegistry::liveResources() const {
    return records_;
}

void ResourceRegistry::setDebugName(StringView debugName, VkObjectType objectType, uint64 objectHandle) const {
    if (!labelsEnabled_ || !f_ || !f_->SetDebugUtilsObjectNameEXT || device_ == VK_NULL_HANDLE || objectHandle == 0) {
        return;
    }
    const String name(debugName);
    VkDebugUtilsObjectNameInfoEXT nameInfo{VK_STRUCTURE_TYPE_DEBUG_UTILS_OBJECT_NAME_INFO_EXT};
    nameInfo.objectType = objectType;
    nameInfo.objectHandle = objectHandle;
    nameInfo.pObjectName = name.c_str();
    (void)f_->SetDebugUtilsObjectNameEXT(device_, &nameInfo);
}

uint64 liveGpuResourceCount() {
    return gpuResourceRegistry().liveCount();
}

uint64 logGpuResourceSummary(Logger& logger, StringView state) {
    const Vector<ResourceRecord> liveResources = gpuResourceRegistry().liveResources();
    const uint64 liveCount = static_cast<uint64>(liveResources.size());

    LogEventContext summaryContext;
    summaryContext.lifecycle.enabled = true;
    summaryContext.lifecycle.state = String(state);
    summaryContext.lifecycle.liveResources = liveCount;
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticLiveResourcesPrefix) + std::to_string(liveCount), summaryContext);

    for (const ResourceRecord& record : liveResources) {
        LogEventContext leakContext;
        leakContext.resource.enabled = true;
        leakContext.resource.id = record.id;
        leakContext.resource.name = record.debugName;
        leakContext.resource.type = record.type;
        if (!record.vulkanHandleType.empty()) {
            leakContext.vulkan.enabled = true;
            leakContext.vulkan.handleType = record.vulkanHandleType;
        }
        logger.event(LogSeverity::Error, LogCategory::RendererResourceLeak,
                     String(runtime_config::kDiagnosticResourceStillLiveAtShutdownPrefix) + record.debugName, leakContext);
    }

    return liveCount;
}

void logGpuMemorySummary(Logger& logger, const GpuAllocator& allocator, StringView reason) {
    if (allocator.empty()) {
        return;
    }

    VmaTotalStatistics stats{};
    vmaCalculateStatistics(allocator.handle(), &stats);
    VmaBudget budgets[VK_MAX_MEMORY_HEAPS]{};
    vmaGetHeapBudgets(allocator.handle(), budgets);
    uint64 heapUsageBytes = 0;
    uint64 heapBudgetBytes = 0;
    const uint32 heapCount = allocator.memoryHeapCount();
    for (uint32 index = 0; index < heapCount; ++index) {
        heapUsageBytes += static_cast<uint64>(budgets[index].usage);
        heapBudgetBytes += static_cast<uint64>(budgets[index].budget);
    }

    LogEventContext context;
    context.resource.enabled = true;
    context.resource.id = allocator.resourceId();
    context.resource.name = allocator.debugName();
    context.resource.type = runtime_config::kDiagnosticResourceTypeAllocator;
    context.memory.enabled = true;
    context.memory.event = String(reason);
    context.memory.allocationCount = static_cast<uint64>(stats.total.statistics.allocationCount);
    context.memory.blockCount = static_cast<uint64>(stats.total.statistics.blockCount);
    context.memory.allocationBytes = static_cast<uint64>(stats.total.statistics.allocationBytes);
    context.memory.blockBytes = static_cast<uint64>(stats.total.statistics.blockBytes);
    context.memory.budgetAvailable = heapCount > 0;
    context.memory.heapCount = heapCount;
    context.memory.heapUsageBytes = heapUsageBytes;
    context.memory.heapBudgetBytes = heapBudgetBytes;
    context.memory.heaps.reserve(heapCount);
    for (uint32 index = 0; index < heapCount; ++index) {
        LogMemoryHeapBudgetContext heap;
        heap.index = index;
        heap.allocationCount = static_cast<uint64>(budgets[index].statistics.allocationCount);
        heap.blockCount = static_cast<uint64>(budgets[index].statistics.blockCount);
        heap.allocationBytes = static_cast<uint64>(budgets[index].statistics.allocationBytes);
        heap.blockBytes = static_cast<uint64>(budgets[index].statistics.blockBytes);
        heap.usageBytes = static_cast<uint64>(budgets[index].usage);
        heap.budgetBytes = static_cast<uint64>(budgets[index].budget);
        context.memory.heaps.push_back(heap);
    }
    logger.event(LogSeverity::Info, LogCategory::RendererResourceMemory,
                 String(runtime_config::kDiagnosticGpuMemorySummaryPrefix) + String(reason), context);
}

LogEventContext oneTimeCommandLogContext(StringView event, StringView name, bool waitForFence = false, bool submitted = false,
                                         bool waited = false, uint32 queueFamily = 0, bool queueFamilyKnown = false) {
    LogEventContext context;
    context.oneTimeCommand.enabled = true;
    context.oneTimeCommand.event = String(event);
    context.oneTimeCommand.name = String(name);
    context.oneTimeCommand.queueFamily = queueFamily;
    context.oneTimeCommand.queueFamilyKnown = queueFamilyKnown;
    context.oneTimeCommand.waitForFence = waitForFence;
    context.oneTimeCommand.submitted = submitted;
    context.oneTimeCommand.waited = waited;
    return context;
}

OneTimeCommandSubmission::~OneTimeCommandSubmission() {
    reset();
}

OneTimeCommandSubmission::OneTimeCommandSubmission(OneTimeCommandSubmission&& other) noexcept
    : f(other.f), device(other.device), queue(other.queue), commandPool(std::move(other.commandPool)), fence(std::move(other.fence)),
      commandBuffer(other.commandBuffer), debugName(std::move(other.debugName)), recording(other.recording), submitted(other.submitted),
      waited(other.waited) {
    other.f = nullptr;
    other.device = VK_NULL_HANDLE;
    other.queue = VK_NULL_HANDLE;
    other.commandBuffer = VK_NULL_HANDLE;
    other.recording = false;
    other.submitted = false;
    other.waited = false;
}

OneTimeCommandSubmission& OneTimeCommandSubmission::operator=(OneTimeCommandSubmission&& other) noexcept {
    if (this != &other) {
        reset();
        f = other.f;
        device = other.device;
        queue = other.queue;
        commandPool = std::move(other.commandPool);
        fence = std::move(other.fence);
        commandBuffer = other.commandBuffer;
        debugName = std::move(other.debugName);
        recording = other.recording;
        submitted = other.submitted;
        waited = other.waited;
        other.f = nullptr;
        other.device = VK_NULL_HANDLE;
        other.queue = VK_NULL_HANDLE;
        other.commandBuffer = VK_NULL_HANDLE;
        other.recording = false;
        other.submitted = false;
        other.waited = false;
    }
    return *this;
}

void OneTimeCommandSubmission::reset() {
    if (commandBuffer != VK_NULL_HANDLE && commandPool.get() != VK_NULL_HANDLE && f && device != VK_NULL_HANDLE) {
        f->FreeCommandBuffers(device, commandPool.get(), 1, &commandBuffer);
    }
    commandBuffer = VK_NULL_HANDLE;
    fence.reset();
    commandPool.reset();
    if (!debugName.empty()) {
        if (Logger* logger = activeLogger()) {
            logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                          String(runtime_config::kDiagnosticOneTimeCommandResourcesReleasedPrefix) + debugName,
                          oneTimeCommandLogContext("resources-released", debugName, false, submitted, waited));
        }
    }
    f = nullptr;
    device = VK_NULL_HANDLE;
    queue = VK_NULL_HANDLE;
    debugName.clear();
    recording = false;
    submitted = false;
    waited = false;
}

OneTimeCommandSubmission beginOneTimeCommandSubmission(VkFns& f, VkDevice device, VkQueue queue, uint32 queueFamily, StringView debugName) {
    OneTimeCommandSubmission submission{};
    submission.f = &f;
    submission.device = device;
    submission.queue = queue;
    submission.debugName = String(debugName);

    VkCommandPoolCreateInfo poolInfo{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
    poolInfo.flags = VK_COMMAND_POOL_CREATE_TRANSIENT_BIT;
    poolInfo.queueFamilyIndex = queueFamily;
    VkCommandPool pool = VK_NULL_HANDLE;
    VK_CHECK(f.CreateCommandPool(device, &poolInfo, nullptr, &pool));
    submission.commandPool = UniqueVkCommandPool(pool, VkCommandPoolDeleter{&f, device});

    VkCommandBufferAllocateInfo commandInfo{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    commandInfo.commandPool = pool;
    commandInfo.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
    commandInfo.commandBufferCount = 1;
    VK_CHECK(f.AllocateCommandBuffers(device, &commandInfo, &submission.commandBuffer));

    VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    begin.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    VK_CHECK(f.BeginCommandBuffer(submission.commandBuffer, &begin));
    submission.recording = true;

    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticOneTimeCommandBeginPrefix) + submission.debugName +
                          runtime_config::kDiagnosticOneTimeCommandQueueFamilySeparator + std::to_string(queueFamily),
                      oneTimeCommandLogContext("begin", submission.debugName, false, false, false, queueFamily, true));
    }
    return submission;
}

void submitOneTimeCommandSubmission(OneTimeCommandSubmission& submission, bool waitForFence) {
    if (!waitForFence) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorOneTimeCommandRequiresFenceWaitBeforeCleanup);
    }
    if (!submission.f || submission.device == VK_NULL_HANDLE || submission.queue == VK_NULL_HANDLE ||
        submission.commandBuffer == VK_NULL_HANDLE) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorOneTimeCommandNotInitialized);
    }
    VK_CHECK(submission.f->EndCommandBuffer(submission.commandBuffer));
    submission.recording = false;

    VkFenceCreateInfo fenceInfo{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VkFence fence = VK_NULL_HANDLE;
    VK_CHECK(submission.f->CreateFence(submission.device, &fenceInfo, nullptr, &fence));
    submission.fence = UniqueVkFence(fence, VkFenceDeleter{submission.f, submission.device});

    VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
    submit.commandBufferCount = 1;
    submit.pCommandBuffers = &submission.commandBuffer;
    VK_CHECK(submission.f->QueueSubmit(submission.queue, 1, &submit, fence));
    submission.submitted = true;
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticOneTimeCommandSubmitPrefix) + submission.debugName +
                          runtime_config::kDiagnosticOneTimeCommandWaitForFenceSeparator + String(boolName(waitForFence)),
                      oneTimeCommandLogContext("submit", submission.debugName, waitForFence, submission.submitted, submission.waited));
    }

    VK_CHECK(submission.f->WaitForFences(submission.device, 1, &fence, VK_TRUE, UINT64_MAX));
    submission.waited = true;
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticOneTimeCommandCompletePrefix) + submission.debugName +
                          runtime_config::kDiagnosticOneTimeCommandWaitedTrueSuffix,
                      oneTimeCommandLogContext("complete", submission.debugName, waitForFence, submission.submitted, submission.waited));
    }
}

void configureGpuResourceDebugLabels(VkFns& f, VkDevice device, bool enabled) {
    ResourceRegistry& registry = gpuResourceRegistry();
    registry.f_ = &f;
    registry.device_ = device;
    registry.labelsEnabled_ = enabled;
}

void checkVk(VkResult result, const char* expression) {
    if (result != VK_SUCCESS) {
        throw std::runtime_error(String(expression) + runtime_config::kDiagnosticErrorVkResultFailureSeparator + std::to_string(result));
    }
}

void loadGlobal(VkFns& f) {
    f.loader = LoadLibraryA("vulkan-1.dll");
    if (!f.loader)
        throw std::runtime_error(runtime_config::kDiagnosticErrorVulkanLoaderNotFound);
    f.GetInstanceProcAddr = reinterpret_cast<PFN_vkGetInstanceProcAddr>(GetProcAddress(f.loader, "vkGetInstanceProcAddr"));
    if (!f.GetInstanceProcAddr)
        throw std::runtime_error(runtime_config::kDiagnosticErrorVkGetInstanceProcAddrNotFound);
    f.CreateInstance = reinterpret_cast<PFN_vkCreateInstance>(f.GetInstanceProcAddr(nullptr, "vkCreateInstance"));
    f.EnumerateInstanceLayerProperties =
        reinterpret_cast<PFN_vkEnumerateInstanceLayerProperties>(f.GetInstanceProcAddr(nullptr, "vkEnumerateInstanceLayerProperties"));
    f.EnumerateInstanceExtensionProperties = reinterpret_cast<PFN_vkEnumerateInstanceExtensionProperties>(
        f.GetInstanceProcAddr(nullptr, "vkEnumerateInstanceExtensionProperties"));
    if (!f.CreateInstance || !f.EnumerateInstanceLayerProperties || !f.EnumerateInstanceExtensionProperties)
        throw std::runtime_error(runtime_config::kDiagnosticErrorRequiredGlobalVulkanFunctionsMissing);
}

void loadInstance(VkFns& f, VkInstance instance, bool requireSurface) {
#define LOAD_I(name)                                                                                                                       \
    f.name = reinterpret_cast<PFN_vk##name>(f.GetInstanceProcAddr(instance, "vk" #name));                                                  \
    if (!f.name)                                                                                                                           \
    throw std::runtime_error(String(runtime_config::kDiagnosticErrorMissingVulkanFunctionPrefix) + #name)
    LOAD_I(DestroyInstance);
    LOAD_I(EnumeratePhysicalDevices);
    LOAD_I(GetPhysicalDeviceProperties);
    LOAD_I(GetPhysicalDeviceFeatures);
    LOAD_I(GetPhysicalDeviceMemoryProperties);
    LOAD_I(GetPhysicalDeviceQueueFamilyProperties);
    if (requireSurface) {
        LOAD_I(CreateWin32SurfaceKHR);
        LOAD_I(DestroySurfaceKHR);
        LOAD_I(GetPhysicalDeviceSurfaceSupportKHR);
        LOAD_I(GetPhysicalDeviceSurfaceCapabilitiesKHR);
        LOAD_I(GetPhysicalDeviceSurfaceFormatsKHR);
        LOAD_I(GetPhysicalDeviceSurfacePresentModesKHR);
    }
    LOAD_I(EnumerateDeviceExtensionProperties);
    LOAD_I(CreateDevice);
    LOAD_I(GetDeviceProcAddr);
    f.CreateDebugUtilsMessengerEXT =
        reinterpret_cast<PFN_vkCreateDebugUtilsMessengerEXT>(f.GetInstanceProcAddr(instance, "vkCreateDebugUtilsMessengerEXT"));
    f.DestroyDebugUtilsMessengerEXT =
        reinterpret_cast<PFN_vkDestroyDebugUtilsMessengerEXT>(f.GetInstanceProcAddr(instance, "vkDestroyDebugUtilsMessengerEXT"));
#undef LOAD_I
}

void loadDevice(VkFns& f, VkDevice device, bool requireSwapchain) {
#define LOAD_D(name)                                                                                                                       \
    f.name = reinterpret_cast<PFN_vk##name>(f.GetDeviceProcAddr(device, "vk" #name));                                                      \
    if (!f.name)                                                                                                                           \
    throw std::runtime_error(String(runtime_config::kDiagnosticErrorMissingVulkanFunctionPrefix) + #name)
    LOAD_D(DestroyDevice);
    LOAD_D(GetDeviceQueue);
    LOAD_D(DeviceWaitIdle);
    f.SetDebugUtilsObjectNameEXT =
        reinterpret_cast<PFN_vkSetDebugUtilsObjectNameEXT>(f.GetDeviceProcAddr(device, "vkSetDebugUtilsObjectNameEXT"));
    if (requireSwapchain) {
        LOAD_D(CreateSwapchainKHR);
        LOAD_D(DestroySwapchainKHR);
        LOAD_D(GetSwapchainImagesKHR);
        LOAD_D(AcquireNextImageKHR);
        LOAD_D(QueuePresentKHR);
    }
    LOAD_D(CreateImageView);
    LOAD_D(DestroyImageView);
    LOAD_D(CreateRenderPass);
    LOAD_D(DestroyRenderPass);
    LOAD_D(CreateFramebuffer);
    LOAD_D(DestroyFramebuffer);
    LOAD_D(CreateShaderModule);
    LOAD_D(DestroyShaderModule);
    LOAD_D(CreatePipelineLayout);
    LOAD_D(DestroyPipelineLayout);
    LOAD_D(CreateGraphicsPipelines);
    LOAD_D(DestroyPipeline);
    LOAD_D(CreateCommandPool);
    LOAD_D(DestroyCommandPool);
    LOAD_D(AllocateCommandBuffers);
    LOAD_D(ResetCommandBuffer);
    LOAD_D(BeginCommandBuffer);
    LOAD_D(EndCommandBuffer);
    LOAD_D(CmdBeginRenderPass);
    LOAD_D(CmdEndRenderPass);
    LOAD_D(CmdBindPipeline);
    LOAD_D(CmdBindVertexBuffers);
    LOAD_D(CmdBindIndexBuffer);
    LOAD_D(CmdDraw);
    LOAD_D(CmdDrawIndexed);
    LOAD_D(CmdBindDescriptorSets);
    LOAD_D(CreateSemaphore);
    LOAD_D(DestroySemaphore);
    LOAD_D(CreateFence);
    LOAD_D(DestroyFence);
    LOAD_D(WaitForFences);
    LOAD_D(ResetFences);
    LOAD_D(QueueSubmit);
    LOAD_D(CreateQueryPool);
    LOAD_D(DestroyQueryPool);
    LOAD_D(CmdResetQueryPool);
    LOAD_D(CmdWriteTimestamp);
    LOAD_D(GetQueryPoolResults);
    LOAD_D(CreateBuffer);
    LOAD_D(DestroyBuffer);
    LOAD_D(GetBufferMemoryRequirements);
    LOAD_D(AllocateMemory);
    LOAD_D(FreeMemory);
    LOAD_D(BindBufferMemory);
    LOAD_D(CreateImage);
    LOAD_D(DestroyImage);
    LOAD_D(GetImageMemoryRequirements);
    LOAD_D(BindImageMemory);
    LOAD_D(MapMemory);
    LOAD_D(UnmapMemory);
    LOAD_D(FreeCommandBuffers);
    LOAD_D(CmdPipelineBarrier);
    LOAD_D(CmdCopyImageToBuffer);
    LOAD_D(CmdCopyBufferToImage);
    LOAD_D(CreateSampler);
    LOAD_D(DestroySampler);
    LOAD_D(CreateDescriptorSetLayout);
    LOAD_D(DestroyDescriptorSetLayout);
    LOAD_D(CreateDescriptorPool);
    LOAD_D(DestroyDescriptorPool);
    LOAD_D(AllocateDescriptorSets);
    LOAD_D(UpdateDescriptorSets);
#undef LOAD_D
}

bool hasInstanceExtension(VkFns& f, const char* name) {
    uint32 count = 0;
    VK_CHECK(f.EnumerateInstanceExtensionProperties(nullptr, &count, nullptr));
    Vector<VkExtensionProperties> extensions(count);
    VK_CHECK(f.EnumerateInstanceExtensionProperties(nullptr, &count, extensions.data()));
    return std::any_of(extensions.begin(), extensions.end(),
                       [&](const auto& extension) { return String(extension.extensionName) == name; });
}

bool hasInstanceLayer(VkFns& f, const char* name) {
    uint32 count = 0;
    VK_CHECK(f.EnumerateInstanceLayerProperties(&count, nullptr));
    Vector<VkLayerProperties> layers(count);
    VK_CHECK(f.EnumerateInstanceLayerProperties(&count, layers.data()));
    return std::any_of(layers.begin(), layers.end(), [&](const auto& layer) { return String(layer.layerName) == name; });
}

uint32 findGraphicsPresentQueue(VkFns& f, VkPhysicalDevice gpu, VkSurfaceKHR surface) {
    uint32 count = 0;
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, nullptr);
    Vector<VkQueueFamilyProperties> families(count);
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, families.data());
    for (uint32 i = 0; i < count; ++i) {
        VkBool32 present = VK_FALSE;
        f.GetPhysicalDeviceSurfaceSupportKHR(gpu, i, surface, &present);
        if ((families[i].queueFlags & VK_QUEUE_GRAPHICS_BIT) && present)
            return i;
    }
    throw std::runtime_error(runtime_config::kDiagnosticErrorNoGraphicsPresentQueueFamily);
}

uint32 findGraphicsQueue(VkFns& f, VkPhysicalDevice gpu) {
    uint32 count = 0;
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, nullptr);
    Vector<VkQueueFamilyProperties> families(count);
    f.GetPhysicalDeviceQueueFamilyProperties(gpu, &count, families.data());
    for (uint32 i = 0; i < count; ++i) {
        if (families[i].queueFlags & VK_QUEUE_GRAPHICS_BIT)
            return i;
    }
    throw std::runtime_error(runtime_config::kDiagnosticErrorNoGraphicsQueueFamily);
}

VkShaderModule createShader(VkFns& f, VkDevice device, const std::filesystem::path& path) {
    auto bytes = readFile(path);
    VkShaderModuleCreateInfo info{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
    info.codeSize = bytes.size();
    info.pCode = reinterpret_cast<const uint32*>(bytes.data());
    VkShaderModule module = VK_NULL_HANDLE;
    VK_CHECK(f.CreateShaderModule(device, &info, nullptr, &module));
    return module;
}

uint32 findMemoryType(const VkPhysicalDeviceMemoryProperties& memory, uint32 typeBits, VkMemoryPropertyFlags flags) {
    for (uint32 i = 0; i < memory.memoryTypeCount; ++i) {
        if ((typeBits & (1u << i)) && (memory.memoryTypes[i].propertyFlags & flags) == flags)
            return i;
    }
    throw std::runtime_error(runtime_config::kDiagnosticErrorNoCompatibleVulkanMemoryType);
}

GpuBuffer::~GpuBuffer() {
    reset();
}

GpuBuffer::GpuBuffer(GpuBuffer&& other) noexcept
    : buffer_(other.buffer_), allocator_(other.allocator_), allocation_(other.allocation_), size_(other.size_),
      resourceId_(other.resourceId_), debugName_(std::move(other.debugName_)) {
    other.buffer_ = VK_NULL_HANDLE;
    other.allocator_ = VK_NULL_HANDLE;
    other.allocation_ = VK_NULL_HANDLE;
    other.size_ = 0;
    other.resourceId_ = ResourceId{};
    other.debugName_.clear();
}

GpuBuffer& GpuBuffer::operator=(GpuBuffer&& other) noexcept {
    if (this != &other) {
        reset();
        buffer_ = other.buffer_;
        allocator_ = other.allocator_;
        allocation_ = other.allocation_;
        size_ = other.size_;
        resourceId_ = other.resourceId_;
        debugName_ = std::move(other.debugName_);
        other.buffer_ = VK_NULL_HANDLE;
        other.allocator_ = VK_NULL_HANDLE;
        other.allocation_ = VK_NULL_HANDLE;
        other.size_ = 0;
        other.resourceId_ = ResourceId{};
        other.debugName_.clear();
    }
    return *this;
}

VkBuffer GpuBuffer::handle() const {
    VKSAMPLE_ASSERT(buffer_ != VK_NULL_HANDLE);
    return buffer_;
}

void GpuBuffer::reset() {
    if (buffer_ && allocation_)
        vmaDestroyBuffer(allocator_, buffer_, allocation_);
    gpuResourceRegistry().unregisterResource(resourceId_);
    buffer_ = VK_NULL_HANDLE;
    allocation_ = VK_NULL_HANDLE;
    allocator_ = VK_NULL_HANDLE;
    size_ = 0;
    resourceId_ = ResourceId{};
    debugName_.clear();
}

GpuAllocator::~GpuAllocator() {
    reset();
}

GpuAllocator::GpuAllocator(GpuAllocator&& other) noexcept
    : allocator_(other.allocator_), resourceId_(other.resourceId_), debugName_(std::move(other.debugName_)),
      memoryHeapCount_(other.memoryHeapCount_) {
    other.allocator_ = VK_NULL_HANDLE;
    other.resourceId_ = ResourceId{};
    other.debugName_.clear();
    other.memoryHeapCount_ = 0;
}

GpuAllocator& GpuAllocator::operator=(GpuAllocator&& other) noexcept {
    if (this != &other) {
        reset();
        allocator_ = other.allocator_;
        resourceId_ = other.resourceId_;
        debugName_ = std::move(other.debugName_);
        memoryHeapCount_ = other.memoryHeapCount_;
        other.allocator_ = VK_NULL_HANDLE;
        other.resourceId_ = ResourceId{};
        other.debugName_.clear();
        other.memoryHeapCount_ = 0;
    }
    return *this;
}

VmaAllocator GpuAllocator::handle() const {
    VKSAMPLE_ASSERT(allocator_ != VK_NULL_HANDLE);
    return allocator_;
}

void GpuAllocator::reset() {
    if (allocator_)
        vmaDestroyAllocator(allocator_);
    gpuResourceRegistry().unregisterResource(resourceId_);
    allocator_ = VK_NULL_HANDLE;
    resourceId_ = ResourceId{};
    debugName_.clear();
    memoryHeapCount_ = 0;
}

GpuAllocator createGpuAllocator(VkFns& f, VkInstance instance, VkPhysicalDevice gpu, VkDevice device) {
    VmaVulkanFunctions vulkanFunctions{};
    vulkanFunctions.vkGetInstanceProcAddr = f.GetInstanceProcAddr;
    vulkanFunctions.vkGetDeviceProcAddr = f.GetDeviceProcAddr;

    VmaAllocatorCreateInfo createInfo{};
    createInfo.instance = instance;
    createInfo.physicalDevice = gpu;
    createInfo.device = device;
    createInfo.vulkanApiVersion = VK_API_VERSION_1_0;
    createInfo.pVulkanFunctions = &vulkanFunctions;

    GpuAllocator allocator{};
    VK_CHECK(vmaCreateAllocator(&createInfo, &allocator.allocator_));
    VkPhysicalDeviceMemoryProperties memoryProperties{};
    f.GetPhysicalDeviceMemoryProperties(gpu, &memoryProperties);
    allocator.memoryHeapCount_ = memoryProperties.memoryHeapCount;
    allocator.resourceId_ = gpuResourceRegistry().registerResource("allocator", runtime_config::kVmaAllocatorLabel);
    allocator.debugName_ = runtime_config::kVmaAllocatorLabel;
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = allocator.resourceId_;
        context.resource.name = allocator.debugName_;
        context.resource.type = runtime_config::kDiagnosticResourceTypeAllocator;
        logger->event(LogSeverity::Info, LogCategory::RendererResourceMemory, runtime_config::kDiagnosticGpuAllocatorCreated, context);
        logGpuMemorySummary(*logger, allocator, runtime_config::kDiagnosticMemoryReasonAllocatorCreated);
    }
    return allocator;
}

GpuBuffer createBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                       VkDeviceSize size, VkBufferUsageFlags usage, const void* initialData, StringView debugName) {
    (void)f;
    (void)device;
    (void)memoryProperties;
    GpuBuffer resource{};
    resource.size_ = size;
    resource.allocator_ = allocator.handle();
    resource.resourceId_ = gpuResourceRegistry().registerResource("buffer", debugName);
    resource.debugName_ = String(debugName);
    VkBufferCreateInfo bufferInfo{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    bufferInfo.size = size;
    bufferInfo.usage = usage;
    bufferInfo.sharingMode = VK_SHARING_MODE_EXCLUSIVE;

    VmaAllocationCreateInfo allocationInfo{};
    allocationInfo.usage = VMA_MEMORY_USAGE_AUTO;
    allocationInfo.requiredFlags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    allocationInfo.flags = VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT;

    VK_CHECK(vmaCreateBuffer(allocator.handle(), &bufferInfo, &allocationInfo, &resource.buffer_, &resource.allocation_, nullptr));
    gpuResourceRegistry().labelVulkanObject(resource.resourceId_, "VkBuffer", VK_OBJECT_TYPE_BUFFER,
                                            reinterpret_cast<uint64>(resource.buffer_));
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = resource.resourceId_;
        context.resource.name = resource.debugName_;
        context.resource.type = "buffer";
        context.vulkan.enabled = true;
        context.vulkan.handleType = "VkBuffer";
        logger->event(LogSeverity::Info, LogCategory::RendererResourceMemory,
                      String(runtime_config::kDiagnosticGpuBufferAllocatedPrefix) + resource.debugName_, context);
    }
    if (initialData && size > 0) {
        void* mapped = mapBuffer(resource);
        std::memcpy(mapped, initialData, static_cast<size_t>(size));
        unmapBuffer(resource);
        if (Logger* logger = activeLogger()) {
            logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                          String(runtime_config::kDiagnosticBufferUploadInitialDataCopiedPrefix) + resource.debugName_ +
                              runtime_config::kDiagnosticBufferUploadBytesSeparator + std::to_string(static_cast<uint64>(size)),
                          bufferUploadLogContext("initial-data-copied", resource.debugName_, usage, size, true, false, false));
        }
    }
    return resource;
}

GpuBuffer createReadbackBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                               VkDeviceSize size, StringView debugName) {
    return createBuffer(f, device, allocator, memoryProperties, size, VK_BUFFER_USAGE_TRANSFER_DST_BIT, nullptr, debugName);
}

void* mapBuffer(const GpuBuffer& buffer) {
    void* mapped = nullptr;
    VK_CHECK(vmaMapMemory(buffer.allocator_, buffer.allocation_, &mapped));
    return mapped;
}

void unmapBuffer(const GpuBuffer& buffer) {
    vmaUnmapMemory(buffer.allocator_, buffer.allocation_);
}

GpuImage::~GpuImage() {
    reset();
}

GpuImage::GpuImage(GpuImage&& other) noexcept
    : f_(other.f_), device_(other.device_), image_(other.image_), allocator_(other.allocator_), allocation_(other.allocation_),
      view_(other.view_), resourceId_(other.resourceId_), debugName_(std::move(other.debugName_)) {
    other.f_ = nullptr;
    other.device_ = VK_NULL_HANDLE;
    other.image_ = VK_NULL_HANDLE;
    other.allocator_ = VK_NULL_HANDLE;
    other.allocation_ = VK_NULL_HANDLE;
    other.view_ = VK_NULL_HANDLE;
    other.resourceId_ = ResourceId{};
    other.debugName_.clear();
}

GpuImage& GpuImage::operator=(GpuImage&& other) noexcept {
    if (this != &other) {
        reset();
        f_ = other.f_;
        device_ = other.device_;
        image_ = other.image_;
        allocator_ = other.allocator_;
        allocation_ = other.allocation_;
        view_ = other.view_;
        resourceId_ = other.resourceId_;
        debugName_ = std::move(other.debugName_);
        other.f_ = nullptr;
        other.device_ = VK_NULL_HANDLE;
        other.image_ = VK_NULL_HANDLE;
        other.allocator_ = VK_NULL_HANDLE;
        other.allocation_ = VK_NULL_HANDLE;
        other.view_ = VK_NULL_HANDLE;
        other.resourceId_ = ResourceId{};
        other.debugName_.clear();
    }
    return *this;
}

VkImage GpuImage::handle() const {
    VKSAMPLE_ASSERT(image_ != VK_NULL_HANDLE);
    return image_;
}

VkImageView GpuImage::viewHandle() const {
    VKSAMPLE_ASSERT(view_ != VK_NULL_HANDLE);
    return view_;
}

void GpuImage::reset() {
    if (view_) {
        VKSAMPLE_ASSERT(f_ != nullptr);
        VKSAMPLE_ASSERT(device_ != VK_NULL_HANDLE);
        f_->DestroyImageView(device_, view_, nullptr);
    }
    if (image_ && allocation_)
        vmaDestroyImage(allocator_, image_, allocation_);
    gpuResourceRegistry().unregisterResource(resourceId_);
    f_ = nullptr;
    device_ = VK_NULL_HANDLE;
    view_ = VK_NULL_HANDLE;
    image_ = VK_NULL_HANDLE;
    allocation_ = VK_NULL_HANDLE;
    allocator_ = VK_NULL_HANDLE;
    resourceId_ = ResourceId{};
    debugName_.clear();
}

GpuImage createOffscreenColorImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                   const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent) {
    (void)memoryProperties;
    GpuImage color{};
    color.f_ = &f;
    color.device_ = device;
    color.allocator_ = allocator.handle();
    color.resourceId_ = gpuResourceRegistry().registerResource("image", runtime_config::kOffscreenColorImageLabel);
    color.debugName_ = runtime_config::kOffscreenColorImageLabel;
    VkImageCreateInfo imageInfo{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    imageInfo.imageType = VK_IMAGE_TYPE_2D;
    imageInfo.format = format;
    imageInfo.extent = {extent.width, extent.height, 1};
    imageInfo.mipLevels = 1;
    imageInfo.arrayLayers = 1;
    imageInfo.samples = VK_SAMPLE_COUNT_1_BIT;
    imageInfo.tiling = VK_IMAGE_TILING_OPTIMAL;
    imageInfo.usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
    imageInfo.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    imageInfo.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VmaAllocationCreateInfo allocationInfo{};
    allocationInfo.usage = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
    allocationInfo.requiredFlags = VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT;
    VK_CHECK(vmaCreateImage(allocator.handle(), &imageInfo, &allocationInfo, &color.image_, &color.allocation_, nullptr));
    gpuResourceRegistry().labelVulkanObject(color.resourceId_, "VkImage", VK_OBJECT_TYPE_IMAGE, reinterpret_cast<uint64>(color.image_));

    VkImageViewCreateInfo viewInfo{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
    viewInfo.image = color.handle();
    viewInfo.viewType = VK_IMAGE_VIEW_TYPE_2D;
    viewInfo.format = format;
    viewInfo.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    viewInfo.subresourceRange.levelCount = 1;
    viewInfo.subresourceRange.layerCount = 1;
    VK_CHECK(f.CreateImageView(device, &viewInfo, nullptr, &color.view_));
    gpuResourceRegistry().labelVulkanObject(color.resourceId_, "VkImageView", VK_OBJECT_TYPE_IMAGE_VIEW,
                                            reinterpret_cast<uint64>(color.view_));
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = color.resourceId_;
        context.resource.name = color.debugName_;
        context.resource.type = "image";
        context.vulkan.enabled = true;
        context.vulkan.handleType = "VkImage";
        logger->event(LogSeverity::Info, LogCategory::RendererResourceMemory,
                      String(runtime_config::kDiagnosticGpuImageAllocatedPrefix) + color.debugName_, context);
    }
    return color;
}

GpuImage createDepthImage(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                          VkFormat format, VkExtent2D extent) {
    (void)memoryProperties;
    GpuImage depth{};
    depth.f_ = &f;
    depth.device_ = device;
    depth.allocator_ = allocator.handle();
    depth.resourceId_ = gpuResourceRegistry().registerResource("image", runtime_config::kDepthImageResourceLabel);
    depth.debugName_ = runtime_config::kDepthImageResourceLabel;
    VkImageCreateInfo imageInfo{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    imageInfo.imageType = VK_IMAGE_TYPE_2D;
    imageInfo.format = format;
    imageInfo.extent = {extent.width, extent.height, 1};
    imageInfo.mipLevels = 1;
    imageInfo.arrayLayers = 1;
    imageInfo.samples = VK_SAMPLE_COUNT_1_BIT;
    imageInfo.tiling = VK_IMAGE_TILING_OPTIMAL;
    imageInfo.usage = VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT;
    imageInfo.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    imageInfo.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VmaAllocationCreateInfo allocationInfo{};
    allocationInfo.usage = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
    allocationInfo.requiredFlags = VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT;
    VK_CHECK(vmaCreateImage(allocator.handle(), &imageInfo, &allocationInfo, &depth.image_, &depth.allocation_, nullptr));
    gpuResourceRegistry().labelVulkanObject(depth.resourceId_, "VkImage", VK_OBJECT_TYPE_IMAGE, reinterpret_cast<uint64>(depth.image_));

    VkImageViewCreateInfo viewInfo{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
    viewInfo.image = depth.handle();
    viewInfo.viewType = VK_IMAGE_VIEW_TYPE_2D;
    viewInfo.format = format;
    viewInfo.subresourceRange.aspectMask = VK_IMAGE_ASPECT_DEPTH_BIT;
    viewInfo.subresourceRange.levelCount = 1;
    viewInfo.subresourceRange.layerCount = 1;
    VK_CHECK(f.CreateImageView(device, &viewInfo, nullptr, &depth.view_));
    gpuResourceRegistry().labelVulkanObject(depth.resourceId_, "VkImageView", VK_OBJECT_TYPE_IMAGE_VIEW,
                                            reinterpret_cast<uint64>(depth.view_));
    if (Logger* logger = activeLogger()) {
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = depth.resourceId_;
        context.resource.name = depth.debugName_;
        context.resource.type = "image";
        context.vulkan.enabled = true;
        context.vulkan.handleType = "VkImage";
        logger->event(LogSeverity::Info, LogCategory::RendererResourceMemory,
                      String(runtime_config::kDiagnosticGpuImageAllocatedPrefix) + depth.debugName_, context);
    }
    return depth;
}

void TextureResource::reset() {
    sampler.reset();
    image.reset();
}

TextureResource createProceduralTexture(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                        const VkPhysicalDeviceMemoryProperties& memoryProperties, VkQueue queue, uint32 queueFamily) {
    constexpr uint32 textureWidth = TextureAtlasTileSize * TextureAtlasColumns;
    constexpr uint32 textureHeight = TextureAtlasTileSize * TextureAtlasRows;
    constexpr TextureUploadPlan uploadPlan = makeTextureUploadPlan();
    constexpr VkExtent3D textureExtent{textureWidth, textureHeight, 1};
    const VkDeviceSize uploadBytes = static_cast<VkDeviceSize>(textureWidth) * textureHeight * uploadPlan.bytesPerTexel;
    Vector<uint8> pixels(static_cast<size_t>(uploadBytes));
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadPlanPrefix) +
                          textureUploadPlanSummary(uploadPlan, textureExtent, uploadBytes),
                      textureUploadLogContext("plan", uploadPlan, textureExtent, uploadBytes));
    }
    for (uint32 y = 0; y < textureHeight; ++y) {
        for (uint32 x = 0; x < textureWidth; ++x) {
            const uint32 tileX = x / TextureAtlasTileSize;
            const uint32 tileY = y / TextureAtlasTileSize;
            const uint32 localX = x % TextureAtlasTileSize;
            const uint32 localY = y % TextureAtlasTileSize;
            const uint32 textureSetIndex = tileY * TextureAtlasColumns + tileX;
            const size_t offset = (static_cast<size_t>(y) * textureWidth + x) * 4;
            uint8 r = 255;
            uint8 g = 246;
            uint8 b = 80;
            if (textureSetIndex == 0) {
                const bool checker = ((localX / 8) + (localY / 8)) % 2 == 0;
                r = checker ? 255 : 40;
                g = checker ? 246 : 120;
                b = checker ? 80 : 255;
            } else if (textureSetIndex == 1) {
                const bool stripe = (localX / 6) % 2 == 0;
                r = stripe ? 230 : 92;
                g = stripe ? 92 : 42;
                b = stripe ? 58 : 34;
            } else if (textureSetIndex == 2) {
                const bool diagonal = ((localX + localY) / 10) % 2 == 0;
                r = diagonal ? 58 : 12;
                g = diagonal ? 214 : 92;
                b = diagonal ? 235 : 180;
            } else {
                const uint32 dx = localX > 31 ? localX - 31 : 31 - localX;
                const uint32 dy = localY > 31 ? localY - 31 : 31 - localY;
                const bool ring = ((dx + dy) / 7) % 2 == 0;
                r = ring ? 250 : 115;
                g = ring ? 214 : 92;
                b = ring ? 72 : 148;
            }
            pixels[offset + 0] = r;
            pixels[offset + 1] = g;
            pixels[offset + 2] = b;
            pixels[offset + 3] = 255;
        }
    }

    GpuBuffer staging = createBuffer(f, device, allocator, memoryProperties, uploadBytes, VK_BUFFER_USAGE_TRANSFER_SRC_BIT, pixels.data(),
                                     runtime_config::kProceduralTextureStagingBufferLabel);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadStagingReadyPrefix) + std::to_string(static_cast<uint64>(uploadBytes)),
                      textureUploadLogContext("staging-ready", uploadPlan, textureExtent, uploadBytes));
    }

    TextureResource texture{};
    texture.image.f_ = &f;
    texture.image.device_ = device;
    texture.image.allocator_ = allocator.handle();
    texture.image.resourceId_ = gpuResourceRegistry().registerResource("image", runtime_config::kProceduralTextureImageLabel);
    texture.image.debugName_ = runtime_config::kProceduralTextureImageLabel;
    VkImageCreateInfo imageInfo{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};
    imageInfo.imageType = VK_IMAGE_TYPE_2D;
    imageInfo.format = uploadPlan.format;
    imageInfo.extent = textureExtent;
    imageInfo.mipLevels = 1;
    imageInfo.arrayLayers = 1;
    imageInfo.samples = VK_SAMPLE_COUNT_1_BIT;
    imageInfo.tiling = VK_IMAGE_TILING_OPTIMAL;
    imageInfo.usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_SAMPLED_BIT;
    imageInfo.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
    imageInfo.initialLayout = uploadPlan.initialLayout;
    VmaAllocationCreateInfo allocationInfo{};
    allocationInfo.usage = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
    allocationInfo.requiredFlags = VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT;
    VK_CHECK(vmaCreateImage(allocator.handle(), &imageInfo, &allocationInfo, &texture.image.image_, &texture.image.allocation_, nullptr));
    gpuResourceRegistry().labelVulkanObject(texture.image.resourceId_, "VkImage", VK_OBJECT_TYPE_IMAGE,
                                            reinterpret_cast<uint64>(texture.image.image_));

    OneTimeCommandSubmission uploadCommands = beginOneTimeCommandSubmission(f, device, queue, queueFamily, "texture-upload");
    VkCommandBuffer commandBuffer = uploadCommands.commandBuffer;

    VkImageMemoryBarrier toTransfer{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    toTransfer.dstAccessMask = uploadPlan.transferWriteAccess;
    toTransfer.oldLayout = uploadPlan.initialLayout;
    toTransfer.newLayout = uploadPlan.transferLayout;
    toTransfer.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toTransfer.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toTransfer.image = texture.image.handle();
    toTransfer.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    toTransfer.subresourceRange.levelCount = 1;
    toTransfer.subresourceRange.layerCount = 1;
    f.CmdPipelineBarrier(commandBuffer, uploadPlan.initialStage, uploadPlan.transferStage, 0, 0, nullptr, 0, nullptr, 1, &toTransfer);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadTransitionPrefix) + imageLayoutName(uploadPlan.initialLayout) +
                          runtime_config::kDiagnosticTextureUploadTransitionSeparator + imageLayoutName(uploadPlan.transferLayout),
                      textureUploadLogContext("transition-to-transfer", uploadPlan, textureExtent, uploadBytes, uploadPlan.initialLayout,
                                              uploadPlan.transferLayout, true));
    }

    VkBufferImageCopy copy{};
    copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    copy.imageSubresource.layerCount = 1;
    copy.imageExtent = textureExtent;
    f.CmdCopyBufferToImage(commandBuffer, staging.handle(), texture.image.handle(), uploadPlan.transferLayout, 1, &copy);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadCopyPrefix) + std::to_string(static_cast<uint64>(uploadBytes)) +
                          runtime_config::kDiagnosticTextureUploadCopyExtentSeparator + std::to_string(textureWidth) +
                          runtime_config::kDiagnosticTextureUploadExtentDimensionSeparator + std::to_string(textureHeight),
                      textureUploadLogContext("copy-buffer-to-image", uploadPlan, textureExtent, uploadBytes));
    }

    VkImageMemoryBarrier toShader{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    toShader.srcAccessMask = uploadPlan.transferWriteAccess;
    toShader.dstAccessMask = uploadPlan.shaderReadAccess;
    toShader.oldLayout = uploadPlan.transferLayout;
    toShader.newLayout = uploadPlan.shaderLayout;
    toShader.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toShader.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
    toShader.image = texture.image.handle();
    toShader.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    toShader.subresourceRange.levelCount = 1;
    toShader.subresourceRange.layerCount = 1;
    f.CmdPipelineBarrier(commandBuffer, uploadPlan.transferStage, uploadPlan.shaderStage, 0, 0, nullptr, 0, nullptr, 1, &toShader);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadTransitionPrefix) + imageLayoutName(uploadPlan.transferLayout) +
                          runtime_config::kDiagnosticTextureUploadTransitionSeparator + imageLayoutName(uploadPlan.shaderLayout),
                      textureUploadLogContext("transition-to-shader", uploadPlan, textureExtent, uploadBytes, uploadPlan.transferLayout,
                                              uploadPlan.shaderLayout, true));
    }

    submitOneTimeCommandSubmission(uploadCommands, uploadPlan.waitForUploadFence);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticTextureUploadSubmittedPrefix) + boolName(uploadPlan.waitForUploadFence),
                      textureUploadLogContext("submitted", uploadPlan, textureExtent, uploadBytes));
    }
    uploadCommands.reset();
    staging.reset();
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticTextureUploadTransientResourcesReleased,
                      textureUploadLogContext("transient-resources-released", uploadPlan, textureExtent, uploadBytes));
    }

    VkImageViewCreateInfo viewInfo{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};
    viewInfo.image = texture.image.handle();
    viewInfo.viewType = VK_IMAGE_VIEW_TYPE_2D;
    viewInfo.format = uploadPlan.format;
    viewInfo.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    viewInfo.subresourceRange.levelCount = 1;
    viewInfo.subresourceRange.layerCount = 1;
    VK_CHECK(f.CreateImageView(device, &viewInfo, nullptr, &texture.image.view_));
    gpuResourceRegistry().labelVulkanObject(texture.image.resourceId_, "VkImageView", VK_OBJECT_TYPE_IMAGE_VIEW,
                                            reinterpret_cast<uint64>(texture.image.view_));
    if (Logger* logger = activeLogger()) {
        logger->info(String(runtime_config::kDiagnosticTextureSetProceduralAtlasPrefix) + std::to_string(TextureSetCount) +
                     runtime_config::kDiagnosticTextureSetTexturesGridPrefix + std::to_string(TextureAtlasColumns) +
                     runtime_config::kDiagnosticTextureUploadExtentDimensionSeparator + std::to_string(TextureAtlasRows) +
                     runtime_config::kDiagnosticTextureSetTilePrefix + std::to_string(TextureAtlasTileSize) +
                     runtime_config::kDiagnosticTextureUploadExtentDimensionSeparator + std::to_string(TextureAtlasTileSize));
        LogEventContext context;
        context.resource.enabled = true;
        context.resource.id = texture.image.resourceId_;
        context.resource.name = texture.image.debugName_;
        context.resource.type = "image";
        context.vulkan.enabled = true;
        context.vulkan.handleType = "VkImage";
        logger->event(LogSeverity::Info, LogCategory::RendererResourceMemory,
                      String(runtime_config::kDiagnosticGpuImageAllocatedPrefix) + texture.image.debugName_, context);
    }

    VkSamplerCreateInfo samplerInfo{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
    samplerInfo.magFilter = VK_FILTER_LINEAR;
    samplerInfo.minFilter = VK_FILTER_LINEAR;
    samplerInfo.mipmapMode = VK_SAMPLER_MIPMAP_MODE_NEAREST;
    samplerInfo.addressModeU = VK_SAMPLER_ADDRESS_MODE_REPEAT;
    samplerInfo.addressModeV = VK_SAMPLER_ADDRESS_MODE_REPEAT;
    samplerInfo.addressModeW = VK_SAMPLER_ADDRESS_MODE_REPEAT;
    samplerInfo.maxLod = 1.0f;
    VkSampler rawSampler = VK_NULL_HANDLE;
    VK_CHECK(f.CreateSampler(device, &samplerInfo, nullptr, &rawSampler));
    texture.sampler = UniqueVkSampler(rawSampler, VkSamplerDeleter{&f, device});
    return texture;
}

void TextureDescriptors::reset() {
    pool.reset();
    layout.reset();
    set = VK_NULL_HANDLE;
}

Array<VkDescriptorSetLayoutBinding, TextureDescriptorBindingCount> makeTextureDescriptorLayoutBindings() {
    const TextureDescriptorSetModel model = textureDescriptorSetModel();
    Array<VkDescriptorSetLayoutBinding, TextureDescriptorBindingCount> bindings{};
    for (size_t index = 0; index < model.bindings.size(); ++index) {
        const TextureDescriptorBindingDesc& desc = model.bindings[index];
        bindings[index].binding = descriptorBindingIndex(desc.binding);
        bindings[index].descriptorType = desc.descriptorType;
        bindings[index].descriptorCount = desc.descriptorCount;
        bindings[index].stageFlags = desc.stageFlags;
    }
    return bindings;
}

Array<VkDescriptorPoolSize, 3> makeTextureDescriptorPoolSizes() {
    const TextureDescriptorSetModel model = textureDescriptorSetModel();
    Array<VkDescriptorPoolSize, 3> poolSizes{};
    uint32 used = 0;
    for (const TextureDescriptorBindingDesc& binding : model.bindings) {
        bool merged = false;
        for (uint32 index = 0; index < used; ++index) {
            if (poolSizes[index].type == binding.descriptorType) {
                poolSizes[index].descriptorCount += binding.descriptorCount;
                merged = true;
                break;
            }
        }
        if (!merged) {
            poolSizes[used].type = binding.descriptorType;
            poolSizes[used].descriptorCount = binding.descriptorCount;
            ++used;
        }
    }
    return poolSizes;
}

LogEventContext textureDescriptorLogContext(StringView event, uint32 poolSizeCount = 0, uint32 maxSets = 0, uint32 writeCount = 0) {
    LogEventContext context;
    context.descriptor.enabled = true;
    context.descriptor.event = String(event);
    context.descriptor.set = TextureDescriptorSetIndex;
    context.descriptor.bindingCount = TextureDescriptorBindingCount;
    context.descriptor.sceneTextureBinding = descriptorBindingIndex(TextureDescriptorBinding::SceneTexture);
    context.descriptor.sceneSamplerBinding = descriptorBindingIndex(TextureDescriptorBinding::SceneSampler);
    context.descriptor.cameraUniformBinding = descriptorBindingIndex(TextureDescriptorBinding::CameraUniform);
    context.descriptor.lightingUniformBinding = descriptorBindingIndex(TextureDescriptorBinding::LightingUniform);
    context.descriptor.poolSizeCount = poolSizeCount;
    context.descriptor.maxSets = maxSets;
    context.descriptor.writeCount = writeCount;
    return context;
}

void logTextureDescriptorModel() {
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticDescriptorModelPrefix) + std::to_string(TextureDescriptorBindingCount),
                      textureDescriptorLogContext(runtime_config::kDiagnosticDescriptorEventModel));
    }
}

TextureDescriptors createTextureDescriptors(VkFns& f, VkDevice device, const TextureResource& texture, const GpuBuffer& cameraBuffer,
                                            const GpuBuffer& lightingBuffer) {
    TextureDescriptors descriptors{};
    logTextureDescriptorModel();
    const Array<VkDescriptorSetLayoutBinding, TextureDescriptorBindingCount> bindings = makeTextureDescriptorLayoutBindings();

    VkDescriptorSetLayoutCreateInfo layoutInfo{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
    layoutInfo.bindingCount = static_cast<uint32>(bindings.size());
    layoutInfo.pBindings = bindings.data();
    VkDescriptorSetLayout rawLayout = VK_NULL_HANDLE;
    VK_CHECK(f.CreateDescriptorSetLayout(device, &layoutInfo, nullptr, &rawLayout));
    descriptors.layout = UniqueVkDescriptorSetLayout(rawLayout, VkDescriptorSetLayoutDeleter{&f, device});
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticDescriptorLayoutCreatedPrefix) + std::to_string(TextureDescriptorBindingCount),
                      textureDescriptorLogContext(runtime_config::kDiagnosticDescriptorEventLayoutCreated));
    }

    const Array<VkDescriptorPoolSize, 3> poolSizes = makeTextureDescriptorPoolSizes();
    VkDescriptorPoolCreateInfo poolInfo{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
    poolInfo.maxSets = 1;
    poolInfo.poolSizeCount = static_cast<uint32>(poolSizes.size());
    poolInfo.pPoolSizes = poolSizes.data();
    VkDescriptorPool rawPool = VK_NULL_HANDLE;
    VK_CHECK(f.CreateDescriptorPool(device, &poolInfo, nullptr, &rawPool));
    descriptors.pool = UniqueVkDescriptorPool(rawPool, VkDescriptorPoolDeleter{&f, device});
    if (Logger* logger = activeLogger()) {
        logger->event(
            LogSeverity::Info, LogCategory::AppLifecycle,
            String(runtime_config::kDiagnosticDescriptorPoolCreatedPrefix) + std::to_string(poolInfo.poolSizeCount),
            textureDescriptorLogContext(runtime_config::kDiagnosticDescriptorEventPoolCreated, poolInfo.poolSizeCount, poolInfo.maxSets));
    }

    VkDescriptorSetAllocateInfo allocateInfo{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
    VkDescriptorSetLayout descriptorLayout = descriptors.layout.get();
    allocateInfo.descriptorPool = descriptors.pool.get();
    allocateInfo.descriptorSetCount = 1;
    allocateInfo.pSetLayouts = &descriptorLayout;
    VK_CHECK(f.AllocateDescriptorSets(device, &allocateInfo, &descriptors.set));
    if (Logger* logger = activeLogger()) {
        logger->event(
            LogSeverity::Info, LogCategory::AppLifecycle, runtime_config::kDiagnosticDescriptorSetAllocated,
            textureDescriptorLogContext(runtime_config::kDiagnosticDescriptorEventSetAllocated, poolInfo.poolSizeCount, poolInfo.maxSets));
    }

    VkDescriptorImageInfo imageInfo{};
    imageInfo.imageView = texture.image.viewHandle();
    imageInfo.imageLayout = VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
    VkDescriptorImageInfo samplerInfo{};
    samplerInfo.sampler = texture.sampler.get();
    VkDescriptorBufferInfo cameraInfo{};
    cameraInfo.buffer = cameraBuffer.handle();
    cameraInfo.offset = 0;
    cameraInfo.range = cameraBuffer.byteSize();
    VkDescriptorBufferInfo lightingInfo{};
    lightingInfo.buffer = lightingBuffer.handle();
    lightingInfo.offset = 0;
    lightingInfo.range = lightingBuffer.byteSize();
    Array<VkWriteDescriptorSet, TextureDescriptorBindingCount> writes{};
    const TextureDescriptorSetModel descriptorModel = textureDescriptorSetModel();
    const auto bindTextureDescriptorWrite = [&](TextureDescriptorBinding binding) -> VkWriteDescriptorSet& {
        const uint32 index = descriptorBindingIndex(binding);
        const TextureDescriptorBindingDesc& desc = descriptorModel.bindings[index];
        VkWriteDescriptorSet& write = writes[index];
        write.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;
        write.dstSet = descriptors.set;
        write.dstBinding = descriptorBindingIndex(desc.binding);
        write.descriptorCount = desc.descriptorCount;
        write.descriptorType = desc.descriptorType;
        return write;
    };
    bindTextureDescriptorWrite(TextureDescriptorBinding::SceneTexture).pImageInfo = &imageInfo;
    bindTextureDescriptorWrite(TextureDescriptorBinding::SceneSampler).pImageInfo = &samplerInfo;
    bindTextureDescriptorWrite(TextureDescriptorBinding::CameraUniform).pBufferInfo = &cameraInfo;
    bindTextureDescriptorWrite(TextureDescriptorBinding::LightingUniform).pBufferInfo = &lightingInfo;
    f.UpdateDescriptorSets(device, static_cast<uint32>(writes.size()), writes.data(), 0, nullptr);
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticDescriptorSetWroteBindingsPrefix) + std::to_string(writes.size()),
                      textureDescriptorLogContext(runtime_config::kDiagnosticDescriptorEventWritesUpdated, poolInfo.poolSizeCount,
                                                  poolInfo.maxSets, static_cast<uint32>(writes.size())));
    }
    return descriptors;
}

RenderPassDesc makeSingleColorRenderPassDesc(VkFormat format, VkImageLayout initialLayout, VkImageLayout finalLayout) {
    RenderPassDesc desc{};
    desc.color.role = RenderAttachmentRole::Color;
    desc.color.format = format;
    desc.color.initialLayout = initialLayout;
    desc.color.finalLayout = finalLayout;
    desc.color.referenceLayout = VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;
    desc.color.loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR;
    desc.color.storeOp = VK_ATTACHMENT_STORE_OP_STORE;
    desc.hasDepth = false;
    return desc;
}

RenderPassDesc makeColorDepthRenderPassDesc(VkFormat colorFormat, VkImageLayout colorInitialLayout, VkImageLayout colorFinalLayout,
                                            VkFormat depthFormat) {
    RenderPassDesc desc = makeSingleColorRenderPassDesc(colorFormat, colorInitialLayout, colorFinalLayout);
    desc.hasDepth = true;
    desc.depth.role = RenderAttachmentRole::Depth;
    desc.depth.format = depthFormat;
    desc.depth.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    desc.depth.finalLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
    desc.depth.referenceLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
    desc.depth.loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR;
    desc.depth.storeOp = VK_ATTACHMENT_STORE_OP_DONT_CARE;
    return desc;
}

FrameGraphPassDesc makeSceneColorDepthFrameGraphPassDesc(VkFormat colorFormat, VkImageLayout colorInitialLayout,
                                                         VkImageLayout colorFinalLayout, VkFormat depthFormat) {
    FrameGraphPassDesc desc{};
    desc.kind = FrameGraphPassKind::SceneColorDepth;
    desc.renderPass = makeColorDepthRenderPassDesc(colorFormat, colorInitialLayout, colorFinalLayout, depthFormat);
    desc.colorAttachmentCount = 1;
    desc.writesDepth = true;
    return desc;
}

VkRenderPass createRenderPass(VkFns& f, VkDevice device, const RenderPassDesc& desc) {
    if (desc.color.role != RenderAttachmentRole::Color) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorRenderPassColorAttachmentRoleInvalid);
    }
    if (desc.color.format == VK_FORMAT_UNDEFINED) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorRenderPassColorAttachmentFormatUndefined);
    }
    if (desc.hasDepth && desc.depth.role != RenderAttachmentRole::Depth) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorRenderPassDepthAttachmentRoleInvalid);
    }
    if (desc.hasDepth && desc.depth.format == VK_FORMAT_UNDEFINED) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorRenderPassDepthAttachmentFormatUndefined);
    }

    Array<VkAttachmentDescription, 2> attachments{};
    attachments[0].format = desc.color.format;
    attachments[0].samples = VK_SAMPLE_COUNT_1_BIT;
    attachments[0].loadOp = desc.color.loadOp;
    attachments[0].storeOp = desc.color.storeOp;
    attachments[0].stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE;
    attachments[0].stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE;
    attachments[0].initialLayout = desc.color.initialLayout;
    attachments[0].finalLayout = desc.color.finalLayout;

    uint32 attachmentCount = 1;
    VkAttachmentReference depthRef{1, VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    if (desc.hasDepth) {
        attachments[1].format = desc.depth.format;
        attachments[1].samples = VK_SAMPLE_COUNT_1_BIT;
        attachments[1].loadOp = desc.depth.loadOp;
        attachments[1].storeOp = desc.depth.storeOp;
        attachments[1].stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE;
        attachments[1].stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE;
        attachments[1].initialLayout = desc.depth.initialLayout;
        attachments[1].finalLayout = desc.depth.finalLayout;
        depthRef.layout = desc.depth.referenceLayout;
        attachmentCount = 2;
    }

    VkAttachmentReference colorRef{0, desc.color.referenceLayout};
    VkSubpassDescription subpass{};
    subpass.pipelineBindPoint = VK_PIPELINE_BIND_POINT_GRAPHICS;
    subpass.colorAttachmentCount = 1;
    subpass.pColorAttachments = &colorRef;
    subpass.pDepthStencilAttachment = desc.hasDepth ? &depthRef : nullptr;

    VkRenderPassCreateInfo renderPassInfo{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO};
    renderPassInfo.attachmentCount = attachmentCount;
    renderPassInfo.pAttachments = attachments.data();
    renderPassInfo.subpassCount = 1;
    renderPassInfo.pSubpasses = &subpass;
    VkRenderPass renderPass = VK_NULL_HANDLE;
    VK_CHECK(f.CreateRenderPass(device, &renderPassInfo, nullptr, &renderPass));
    return renderPass;
}

VkRenderPass createFrameGraphRenderPass(VkFns& f, VkDevice device, const FrameGraphPassDesc& desc) {
    if (desc.kind != FrameGraphPassKind::SceneColorDepth) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorUnsupportedFrameGraphPassKind);
    }
    if (desc.colorAttachmentCount != 1) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorSceneFrameGraphPassColorAttachmentCount);
    }
    if (!desc.renderPass.hasDepth || !desc.writesDepth) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorSceneFrameGraphPassWritesDepth);
    }
    if (Logger* logger = activeLogger()) {
        logger->event(LogSeverity::Info, LogCategory::AppLifecycle,
                      String(runtime_config::kDiagnosticFrameGraphPassPrefix) + frameGraphPassSummary(desc), frameGraphLogContext(desc));
    }
    return createRenderPass(f, device, desc.renderPass);
}

VkRenderPass createSingleColorRenderPass(VkFns& f, VkDevice device, VkFormat format, VkImageLayout initialLayout,
                                         VkImageLayout finalLayout) {
    const RenderPassDesc desc = makeSingleColorRenderPassDesc(format, initialLayout, finalLayout);
    return createRenderPass(f, device, desc);
}

VkRenderPass createColorDepthRenderPass(VkFns& f, VkDevice device, VkFormat colorFormat, VkImageLayout colorInitialLayout,
                                        VkImageLayout colorFinalLayout, VkFormat depthFormat) {
    const FrameGraphPassDesc desc = makeSceneColorDepthFrameGraphPassDesc(colorFormat, colorInitialLayout, colorFinalLayout, depthFormat);
    return createFrameGraphRenderPass(f, device, desc);
}

void GraphicsPipeline::reset() {
    pipeline.reset();
    layout.reset();
}

void PipelineVariantCache::reset() {
    for (GraphicsPipeline& pipeline : pipelines) {
        pipeline.reset();
    }
    keys = {};
    created = {};
    hits = 0;
    misses = 0;
    creates = 0;
}

GraphicsPipeline createScenePipeline(VkFns& f, VkDevice device, VkRenderPass renderPass, VkExtent2D extent,
                                     const std::filesystem::path& shaderDir, VkDescriptorSetLayout descriptorSetLayout,
                                     const PipelineVariantKey& key) {
    UniqueVkShaderModule vert(createShader(f, device, shaderDir / runtime_config::kFileFormatSceneVertexShaderFile),
                              VkShaderModuleDeleter{&f, device});
    UniqueVkShaderModule frag;
    GraphicsPipeline result{};
    try {
        frag = UniqueVkShaderModule(createShader(f, device, shaderDir / runtime_config::kFileFormatSceneFragmentShaderFile),
                                    VkShaderModuleDeleter{&f, device});
        VkPipelineShaderStageCreateInfo stages[2]{};
        stages[0].sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        stages[0].stage = VK_SHADER_STAGE_VERTEX_BIT;
        stages[0].module = vert.get();
        stages[0].pName = "main";
        stages[1].sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        stages[1].stage = VK_SHADER_STAGE_FRAGMENT_BIT;
        stages[1].module = frag.get();
        stages[1].pName = "main";

        Array<VkVertexInputBindingDescription, ScenePipelineVertexBindingCount> vertexBindings{};
        vertexBindings[0].binding = 0;
        vertexBindings[0].stride = sizeof(Vertex);
        vertexBindings[0].inputRate = VK_VERTEX_INPUT_RATE_VERTEX;
        vertexBindings[1].binding = 1;
        vertexBindings[1].stride = sizeof(InstanceDrawData);
        vertexBindings[1].inputRate = VK_VERTEX_INPUT_RATE_INSTANCE;
        Array<VkVertexInputAttributeDescription, ScenePipelineVertexAttributeCount> vertexAttributes{};
        vertexAttributes[0].location = 0;
        vertexAttributes[0].binding = 0;
        vertexAttributes[0].format = VK_FORMAT_R32G32B32_SFLOAT;
        vertexAttributes[0].offset = offsetof(Vertex, position);
        vertexAttributes[1].location = 1;
        vertexAttributes[1].binding = 0;
        vertexAttributes[1].format = VK_FORMAT_R32G32B32_SFLOAT;
        vertexAttributes[1].offset = offsetof(Vertex, normal);
        vertexAttributes[2].location = 2;
        vertexAttributes[2].binding = 0;
        vertexAttributes[2].format = VK_FORMAT_R32G32B32_SFLOAT;
        vertexAttributes[2].offset = offsetof(Vertex, color);
        vertexAttributes[3].location = 3;
        vertexAttributes[3].binding = 0;
        vertexAttributes[3].format = VK_FORMAT_R32G32_SFLOAT;
        vertexAttributes[3].offset = offsetof(Vertex, uv);
        for (uint32 row = 0; row < 4; ++row) {
            vertexAttributes[4 + row].location = 4 + row;
            vertexAttributes[4 + row].binding = 1;
            vertexAttributes[4 + row].format = VK_FORMAT_R32G32B32A32_SFLOAT;
            vertexAttributes[4 + row].offset = offsetof(InstanceDrawData, transform) + sizeof(float32) * 4 * row;
        }
        vertexAttributes[8].location = 8;
        vertexAttributes[8].binding = 1;
        vertexAttributes[8].format = VK_FORMAT_R32_SFLOAT;
        vertexAttributes[8].offset = offsetof(InstanceDrawData, material);
        VkPipelineVertexInputStateCreateInfo vertexInput{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
        vertexInput.vertexBindingDescriptionCount = static_cast<uint32>(vertexBindings.size());
        vertexInput.pVertexBindingDescriptions = vertexBindings.data();
        vertexInput.vertexAttributeDescriptionCount = static_cast<uint32>(vertexAttributes.size());
        vertexInput.pVertexAttributeDescriptions = vertexAttributes.data();
        VkPipelineInputAssemblyStateCreateInfo inputAssembly{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO};
        inputAssembly.topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
        VkViewport viewport{0, 0, static_cast<float32>(extent.width), static_cast<float32>(extent.height), 0, 1};
        VkRect2D scissor{{0, 0}, extent};
        VkPipelineViewportStateCreateInfo viewportState{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};
        viewportState.viewportCount = 1;
        viewportState.pViewports = &viewport;
        viewportState.scissorCount = 1;
        viewportState.pScissors = &scissor;
        VkPipelineRasterizationStateCreateInfo raster{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};
        raster.polygonMode = VK_POLYGON_MODE_FILL;
        raster.cullMode = VK_CULL_MODE_NONE;
        raster.frontFace = VK_FRONT_FACE_COUNTER_CLOCKWISE;
        raster.lineWidth = 1.0f;
        VkPipelineMultisampleStateCreateInfo msaa{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO};
        msaa.rasterizationSamples = VK_SAMPLE_COUNT_1_BIT;
        VkPipelineColorBlendAttachmentState blendAttachment{};
        blendAttachment.colorWriteMask =
            VK_COLOR_COMPONENT_R_BIT | VK_COLOR_COMPONENT_G_BIT | VK_COLOR_COMPONENT_B_BIT | VK_COLOR_COMPONENT_A_BIT;
        VkPipelineColorBlendStateCreateInfo blend{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO};
        blend.attachmentCount = 1;
        blend.pAttachments = &blendAttachment;
        VkPipelineDepthStencilStateCreateInfo depth{VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO};
        depth.depthTestEnable = key.depthTest ? VK_TRUE : VK_FALSE;
        depth.depthWriteEnable = key.depthWrite ? VK_TRUE : VK_FALSE;
        depth.depthCompareOp = VK_COMPARE_OP_LESS;
        VkPipelineLayoutCreateInfo layoutInfo{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
        layoutInfo.setLayoutCount = 1;
        layoutInfo.pSetLayouts = &descriptorSetLayout;
        VkPipelineLayout rawLayout = VK_NULL_HANDLE;
        VK_CHECK(f.CreatePipelineLayout(device, &layoutInfo, nullptr, &rawLayout));
        result.layout = UniqueVkPipelineLayout(rawLayout, VkPipelineLayoutDeleter{&f, device});
        VkGraphicsPipelineCreateInfo pipelineInfo{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO};
        pipelineInfo.stageCount = 2;
        pipelineInfo.pStages = stages;
        pipelineInfo.pVertexInputState = &vertexInput;
        pipelineInfo.pInputAssemblyState = &inputAssembly;
        pipelineInfo.pViewportState = &viewportState;
        pipelineInfo.pRasterizationState = &raster;
        pipelineInfo.pMultisampleState = &msaa;
        pipelineInfo.pDepthStencilState = &depth;
        pipelineInfo.pColorBlendState = &blend;
        pipelineInfo.layout = result.layout.get();
        pipelineInfo.renderPass = renderPass;
        VkPipeline rawPipeline = VK_NULL_HANDLE;
        VK_CHECK(f.CreateGraphicsPipelines(device, VK_NULL_HANDLE, 1, &pipelineInfo, nullptr, &rawPipeline));
        result.pipeline = UniqueVkPipeline(rawPipeline, VkPipelineDeleter{&f, device});
    } catch (...) {
        result.reset();
        throw;
    }
    return result;
}

GraphicsPipeline& getOrCreateScenePipeline(PipelineVariantCache& cache, Logger& logger, VkFns& f, VkDevice device, VkRenderPass renderPass,
                                           VkExtent2D extent, const std::filesystem::path& shaderDir,
                                           VkDescriptorSetLayout descriptorSetLayout, const FrameGraphPassDesc& frameGraphPass,
                                           PipelineVariantKind variantKind) {
    const PipelineVariantKey key = makeScenePipelineVariantKey(frameGraphPass, variantKind);
    const size_t cacheIndex = static_cast<size_t>(variantKind);
    if (cacheIndex >= cache.pipelines.size()) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorPipelineVariantCacheIndexOutOfRange);
    }
    if (key.frameGraphKind != frameGraphPass.kind || key.colorAttachmentCount != frameGraphPass.colorAttachmentCount) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorPipelineVariantKeyFrameGraphMismatch);
    }
    if (key.shaderInterfaceVersion != sceneShaderInterfaceContract().version) {
        throw std::runtime_error(runtime_config::kDiagnosticErrorPipelineVariantKeyShaderInterfaceMismatch);
    }
    if (cache.created[cacheIndex]) {
        if (cache.keys[cacheIndex] != key) {
            throw std::runtime_error(runtime_config::kDiagnosticErrorPipelineVariantCacheKeyMismatch);
        }
        ++cache.hits;
        logger.event(LogSeverity::Debug, LogCategory::AppLifecycle,
                     String(runtime_config::kDiagnosticPipelineVariantCacheHitPrefix) + pipelineVariantKeySummary(key) +
                         runtime_config::kDiagnosticPipelineCacheHitsSeparator + std::to_string(cache.hits) +
                         runtime_config::kDiagnosticPipelineCacheMissesSeparator + std::to_string(cache.misses) +
                         runtime_config::kDiagnosticPipelineCacheCreatesSeparator + std::to_string(cache.creates),
                     pipelineCacheLogContext("hit", key, cache));
        return cache.pipelines[cacheIndex];
    }

    ++cache.misses;
    const SceneShaderInterfaceContract shaderInterface = sceneShaderInterfaceContract();
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticShaderInterfaceContractPrefix) + sceneShaderInterfaceSummary(shaderInterface),
                 sceneShaderInterfaceLogContext(shaderInterface));
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticPipelineVariantPrefix) + pipelineVariantKeySummary(key),
                 pipelineCacheLogContext(runtime_config::kDiagnosticPipelineEventSelected, key, cache));
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticPipelineVariantCacheMissPrefix) + pipelineVariantKeySummary(key) +
                     runtime_config::kDiagnosticPipelineCacheHitsSeparator + std::to_string(cache.hits) +
                     runtime_config::kDiagnosticPipelineCacheMissesSeparator + std::to_string(cache.misses) +
                     runtime_config::kDiagnosticPipelineCacheCreatesSeparator + std::to_string(cache.creates),
                 pipelineCacheLogContext("miss", key, cache));
    cache.pipelines[cacheIndex] = createScenePipeline(f, device, renderPass, extent, shaderDir, descriptorSetLayout, key);
    cache.keys[cacheIndex] = key;
    cache.created[cacheIndex] = true;
    ++cache.creates;
    logger.event(LogSeverity::Info, LogCategory::AppLifecycle,
                 String(runtime_config::kDiagnosticPipelineVariantCacheCreatedPrefix) + pipelineVariantKeySummary(cache.keys[cacheIndex]) +
                     runtime_config::kDiagnosticPipelineCacheHitsSeparator + std::to_string(cache.hits) +
                     runtime_config::kDiagnosticPipelineCacheMissesSeparator + std::to_string(cache.misses) +
                     runtime_config::kDiagnosticPipelineCacheCreatesSeparator + std::to_string(cache.creates),
                 pipelineCacheLogContext("created", cache.keys[cacheIndex], cache));
    return cache.pipelines[cacheIndex];
}

void writeReadbackPpm(VkFns& f, VkDevice device, const GpuBuffer& readback, VkFormat format, VkExtent2D extent,
                      const std::filesystem::path& path) {
    (void)f;
    (void)device;
    void* mapped = mapBuffer(readback);
    const auto* pixels = static_cast<const uint8*>(mapped);

    if (path.has_parent_path())
        std::filesystem::create_directories(path.parent_path());
    std::ofstream file(path, std::ios::binary);
    if (!file) {
        unmapBuffer(readback);
        throw std::runtime_error(runtime_config::kDiagnosticErrorGpuScreenshotOutputOpenFailed);
    }
    file << runtime_config::kFileFormatPpmMagicHeader << extent.width << runtime_config::kFileFormatPpmDimensionSeparator << extent.height
         << runtime_config::kFileFormatPpmMaxValueSuffix;
    Array<uint8, 3> rgb{};
    for (uint32 y = 0; y < extent.height; ++y) {
        for (uint32 x = 0; x < extent.width; ++x) {
            const auto* px = pixels + (static_cast<size_t>(y) * extent.width + x) * 4;
            if (format == VK_FORMAT_B8G8R8A8_UNORM || format == VK_FORMAT_B8G8R8A8_SRGB) {
                rgb = {px[2], px[1], px[0]};
            } else {
                rgb = {px[0], px[1], px[2]};
            }
            file.write(reinterpret_cast<const char*>(rgb.data()), rgb.size());
        }
    }
    unmapBuffer(readback);
}

} // namespace vksample
