#pragma once

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <vulkan/vulkan_win32.h>

#define VMA_STATIC_VULKAN_FUNCTIONS 0
#define VMA_DYNAMIC_VULKAN_FUNCTIONS 1
#include <vk_mem_alloc.h>

#include <filesystem>
#include <utility>

#include "vksample/core/Diagnostics.hpp"
#include "vksample/core/Types.hpp"
#include "vksample/RuntimeConfig.hpp"
#include "vksample/generated/RenderGraphContract.hpp"

namespace vksample {

class Logger;

struct VkFns {
    HMODULE loader = nullptr;
    PFN_vkGetInstanceProcAddr GetInstanceProcAddr = nullptr;
    PFN_vkCreateInstance CreateInstance = nullptr;
    PFN_vkEnumerateInstanceLayerProperties EnumerateInstanceLayerProperties = nullptr;
    PFN_vkEnumerateInstanceExtensionProperties EnumerateInstanceExtensionProperties = nullptr;
    PFN_vkDestroyInstance DestroyInstance = nullptr;
    PFN_vkCreateDebugUtilsMessengerEXT CreateDebugUtilsMessengerEXT = nullptr;
    PFN_vkDestroyDebugUtilsMessengerEXT DestroyDebugUtilsMessengerEXT = nullptr;
    PFN_vkSetDebugUtilsObjectNameEXT SetDebugUtilsObjectNameEXT = nullptr;
    PFN_vkCreateWin32SurfaceKHR CreateWin32SurfaceKHR = nullptr;
    PFN_vkDestroySurfaceKHR DestroySurfaceKHR = nullptr;
    PFN_vkEnumeratePhysicalDevices EnumeratePhysicalDevices = nullptr;
    PFN_vkGetPhysicalDeviceProperties GetPhysicalDeviceProperties = nullptr;
    PFN_vkGetPhysicalDeviceFeatures GetPhysicalDeviceFeatures = nullptr;
    PFN_vkGetPhysicalDeviceMemoryProperties GetPhysicalDeviceMemoryProperties = nullptr;
    PFN_vkGetPhysicalDeviceQueueFamilyProperties GetPhysicalDeviceQueueFamilyProperties = nullptr;
    PFN_vkGetPhysicalDeviceSurfaceSupportKHR GetPhysicalDeviceSurfaceSupportKHR = nullptr;
    PFN_vkGetPhysicalDeviceSurfaceCapabilitiesKHR GetPhysicalDeviceSurfaceCapabilitiesKHR = nullptr;
    PFN_vkGetPhysicalDeviceSurfaceFormatsKHR GetPhysicalDeviceSurfaceFormatsKHR = nullptr;
    PFN_vkGetPhysicalDeviceSurfacePresentModesKHR GetPhysicalDeviceSurfacePresentModesKHR = nullptr;
    PFN_vkEnumerateDeviceExtensionProperties EnumerateDeviceExtensionProperties = nullptr;
    PFN_vkCreateDevice CreateDevice = nullptr;
    PFN_vkDestroyDevice DestroyDevice = nullptr;
    PFN_vkGetDeviceProcAddr GetDeviceProcAddr = nullptr;
    PFN_vkGetDeviceQueue GetDeviceQueue = nullptr;
    PFN_vkDeviceWaitIdle DeviceWaitIdle = nullptr;
    PFN_vkCreateSwapchainKHR CreateSwapchainKHR = nullptr;
    PFN_vkDestroySwapchainKHR DestroySwapchainKHR = nullptr;
    PFN_vkGetSwapchainImagesKHR GetSwapchainImagesKHR = nullptr;
    PFN_vkAcquireNextImageKHR AcquireNextImageKHR = nullptr;
    PFN_vkQueuePresentKHR QueuePresentKHR = nullptr;
    PFN_vkCreateImageView CreateImageView = nullptr;
    PFN_vkDestroyImageView DestroyImageView = nullptr;
    PFN_vkCreateRenderPass CreateRenderPass = nullptr;
    PFN_vkDestroyRenderPass DestroyRenderPass = nullptr;
    PFN_vkCreateFramebuffer CreateFramebuffer = nullptr;
    PFN_vkDestroyFramebuffer DestroyFramebuffer = nullptr;
    PFN_vkCreateShaderModule CreateShaderModule = nullptr;
    PFN_vkDestroyShaderModule DestroyShaderModule = nullptr;
    PFN_vkCreatePipelineLayout CreatePipelineLayout = nullptr;
    PFN_vkDestroyPipelineLayout DestroyPipelineLayout = nullptr;
    PFN_vkCreateGraphicsPipelines CreateGraphicsPipelines = nullptr;
    PFN_vkDestroyPipeline DestroyPipeline = nullptr;
    PFN_vkCreateCommandPool CreateCommandPool = nullptr;
    PFN_vkDestroyCommandPool DestroyCommandPool = nullptr;
    PFN_vkAllocateCommandBuffers AllocateCommandBuffers = nullptr;
    PFN_vkResetCommandBuffer ResetCommandBuffer = nullptr;
    PFN_vkCreateBuffer CreateBuffer = nullptr;
    PFN_vkDestroyBuffer DestroyBuffer = nullptr;
    PFN_vkGetBufferMemoryRequirements GetBufferMemoryRequirements = nullptr;
    PFN_vkCreateImage CreateImage = nullptr;
    PFN_vkDestroyImage DestroyImage = nullptr;
    PFN_vkGetImageMemoryRequirements GetImageMemoryRequirements = nullptr;
    PFN_vkBindImageMemory BindImageMemory = nullptr;
    PFN_vkAllocateMemory AllocateMemory = nullptr;
    PFN_vkFreeMemory FreeMemory = nullptr;
    PFN_vkBindBufferMemory BindBufferMemory = nullptr;
    PFN_vkMapMemory MapMemory = nullptr;
    PFN_vkUnmapMemory UnmapMemory = nullptr;
    PFN_vkFreeCommandBuffers FreeCommandBuffers = nullptr;
    PFN_vkBeginCommandBuffer BeginCommandBuffer = nullptr;
    PFN_vkEndCommandBuffer EndCommandBuffer = nullptr;
    PFN_vkCmdBeginRenderPass CmdBeginRenderPass = nullptr;
    PFN_vkCmdEndRenderPass CmdEndRenderPass = nullptr;
    PFN_vkCmdBindPipeline CmdBindPipeline = nullptr;
    PFN_vkCmdBindVertexBuffers CmdBindVertexBuffers = nullptr;
    PFN_vkCmdBindIndexBuffer CmdBindIndexBuffer = nullptr;
    PFN_vkCmdDraw CmdDraw = nullptr;
    PFN_vkCmdDrawIndexed CmdDrawIndexed = nullptr;
    PFN_vkCmdPipelineBarrier CmdPipelineBarrier = nullptr;
    PFN_vkCmdCopyImageToBuffer CmdCopyImageToBuffer = nullptr;
    PFN_vkCmdCopyBufferToImage CmdCopyBufferToImage = nullptr;
    PFN_vkCmdBindDescriptorSets CmdBindDescriptorSets = nullptr;
    PFN_vkCreateSampler CreateSampler = nullptr;
    PFN_vkDestroySampler DestroySampler = nullptr;
    PFN_vkCreateDescriptorSetLayout CreateDescriptorSetLayout = nullptr;
    PFN_vkDestroyDescriptorSetLayout DestroyDescriptorSetLayout = nullptr;
    PFN_vkCreateDescriptorPool CreateDescriptorPool = nullptr;
    PFN_vkDestroyDescriptorPool DestroyDescriptorPool = nullptr;
    PFN_vkAllocateDescriptorSets AllocateDescriptorSets = nullptr;
    PFN_vkUpdateDescriptorSets UpdateDescriptorSets = nullptr;
    PFN_vkCreateSemaphore CreateSemaphore = nullptr;
    PFN_vkDestroySemaphore DestroySemaphore = nullptr;
    PFN_vkCreateFence CreateFence = nullptr;
    PFN_vkDestroyFence DestroyFence = nullptr;
    PFN_vkWaitForFences WaitForFences = nullptr;
    PFN_vkResetFences ResetFences = nullptr;
    PFN_vkQueueSubmit QueueSubmit = nullptr;
    PFN_vkCreateQueryPool CreateQueryPool = nullptr;
    PFN_vkDestroyQueryPool DestroyQueryPool = nullptr;
    PFN_vkCmdResetQueryPool CmdResetQueryPool = nullptr;
    PFN_vkCmdWriteTimestamp CmdWriteTimestamp = nullptr;
    PFN_vkGetQueryPoolResults GetQueryPoolResults = nullptr;
};

void checkVk(VkResult result, const char* expression);

#define VK_CHECK(expr)                                                                                                                     \
    do {                                                                                                                                   \
        ::vksample::checkVk((expr), #expr);                                                                                                \
    } while (false)

void loadGlobal(VkFns& f);
void loadInstance(VkFns& f, VkInstance instance, bool requireSurface);
void loadDevice(VkFns& f, VkDevice device, bool requireSwapchain);
struct GpuAllocator;
struct GpuBuffer;
struct GpuImage;
struct TextureResource;

bool hasInstanceExtension(VkFns& f, const char* name);
bool hasInstanceLayer(VkFns& f, const char* name);
uint32 findGraphicsPresentQueue(VkFns& f, VkPhysicalDevice gpu, VkSurfaceKHR surface);
uint32 findGraphicsQueue(VkFns& f, VkPhysicalDevice gpu);
VkShaderModule createShader(VkFns& f, VkDevice device, const std::filesystem::path& path);
uint32 findMemoryType(const VkPhysicalDeviceMemoryProperties& memory, uint32 typeBits, VkMemoryPropertyFlags flags);
uint64 liveGpuResourceCount();
uint64 logGpuResourceSummary(Logger& logger, StringView state = runtime_config::kDiagnosticResourceSummaryDefaultState);
void logGpuMemorySummary(Logger& logger, const GpuAllocator& allocator, StringView reason);
void configureGpuResourceDebugLabels(VkFns& f, VkDevice device, bool enabled);

struct ResourceRecord {
    ResourceId id{};
    String type;
    String debugName;
    String vulkanHandleType;
};

template <typename Handle, typename Deleter> class UniqueVkHandle {
  public:
    UniqueVkHandle() = default;
    UniqueVkHandle(Handle handle, Deleter deleter) noexcept : handle_(handle), deleter_(std::move(deleter)) {}
    ~UniqueVkHandle() {
        reset();
    }

    UniqueVkHandle(const UniqueVkHandle&) = delete;
    UniqueVkHandle& operator=(const UniqueVkHandle&) = delete;

    UniqueVkHandle(UniqueVkHandle&& other) noexcept : handle_(other.release()), deleter_(std::move(other.deleter_)) {}

    UniqueVkHandle& operator=(UniqueVkHandle&& other) noexcept {
        if (this != &other) {
            reset();
            handle_ = other.release();
            deleter_ = std::move(other.deleter_);
        }
        return *this;
    }

    [[nodiscard]] Handle get() const noexcept {
        return handle_;
    }
    [[nodiscard]] explicit operator bool() const noexcept {
        return handle_ != VK_NULL_HANDLE;
    }
    [[nodiscard]] Deleter& deleter() noexcept {
        return deleter_;
    }
    [[nodiscard]] const Deleter& deleter() const noexcept {
        return deleter_;
    }

    void reset(Handle handle = VK_NULL_HANDLE) noexcept {
        if (handle_ != VK_NULL_HANDLE) {
            deleter_(handle_);
        }
        handle_ = handle;
    }

    [[nodiscard]] Handle release() noexcept {
        const Handle handle = handle_;
        handle_ = VK_NULL_HANDLE;
        return handle;
    }

  private:
    Handle handle_ = VK_NULL_HANDLE;
    Deleter deleter_{};
};

struct VkInstanceDeleter {
    VkFns* f = nullptr;
    void operator()(VkInstance instance) const noexcept;
};

struct VkDeviceDeleter {
    VkFns* f = nullptr;
    void operator()(VkDevice device) const noexcept;
};

struct VkSurfaceDeleter {
    VkFns* f = nullptr;
    VkInstance instance = VK_NULL_HANDLE;
    void operator()(VkSurfaceKHR surface) const noexcept;
};

struct VkDebugUtilsMessengerDeleter {
    VkFns* f = nullptr;
    VkInstance instance = VK_NULL_HANDLE;
    void operator()(VkDebugUtilsMessengerEXT messenger) const noexcept;
};

struct VkFenceDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkFence fence) const noexcept;
};

struct VkCommandPoolDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkCommandPool pool) const noexcept;
};

struct VkSemaphoreDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkSemaphore semaphore) const noexcept;
};

struct VkSwapchainDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkSwapchainKHR swapchain) const noexcept;
};

struct VkImageViewDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkImageView view) const noexcept;
};

struct VkFramebufferDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkFramebuffer framebuffer) const noexcept;
};

struct VkRenderPassDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkRenderPass renderPass) const noexcept;
};

struct VkSamplerDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkSampler sampler) const noexcept;
};

struct VkDescriptorSetLayoutDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkDescriptorSetLayout layout) const noexcept;
};

struct VkDescriptorPoolDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkDescriptorPool pool) const noexcept;
};

struct VkPipelineLayoutDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkPipelineLayout layout) const noexcept;
};

struct VkPipelineDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkPipeline pipeline) const noexcept;
};

struct VkShaderModuleDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkShaderModule shader) const noexcept;
};

struct VkQueryPoolDeleter {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    void operator()(VkQueryPool queryPool) const noexcept;
};

using UniqueVkInstance = UniqueVkHandle<VkInstance, VkInstanceDeleter>;
using UniqueVkDevice = UniqueVkHandle<VkDevice, VkDeviceDeleter>;
using UniqueVkSurface = UniqueVkHandle<VkSurfaceKHR, VkSurfaceDeleter>;
using UniqueVkDebugUtilsMessenger = UniqueVkHandle<VkDebugUtilsMessengerEXT, VkDebugUtilsMessengerDeleter>;
using UniqueVkFence = UniqueVkHandle<VkFence, VkFenceDeleter>;
using UniqueVkCommandPool = UniqueVkHandle<VkCommandPool, VkCommandPoolDeleter>;
using UniqueVkSemaphore = UniqueVkHandle<VkSemaphore, VkSemaphoreDeleter>;
using UniqueVkSwapchain = UniqueVkHandle<VkSwapchainKHR, VkSwapchainDeleter>;
using UniqueVkImageView = UniqueVkHandle<VkImageView, VkImageViewDeleter>;
using UniqueVkFramebuffer = UniqueVkHandle<VkFramebuffer, VkFramebufferDeleter>;
using UniqueVkRenderPass = UniqueVkHandle<VkRenderPass, VkRenderPassDeleter>;
using UniqueVkSampler = UniqueVkHandle<VkSampler, VkSamplerDeleter>;
using UniqueVkDescriptorSetLayout = UniqueVkHandle<VkDescriptorSetLayout, VkDescriptorSetLayoutDeleter>;
using UniqueVkDescriptorPool = UniqueVkHandle<VkDescriptorPool, VkDescriptorPoolDeleter>;
using UniqueVkPipelineLayout = UniqueVkHandle<VkPipelineLayout, VkPipelineLayoutDeleter>;
using UniqueVkPipeline = UniqueVkHandle<VkPipeline, VkPipelineDeleter>;
using UniqueVkShaderModule = UniqueVkHandle<VkShaderModule, VkShaderModuleDeleter>;
using UniqueVkQueryPool = UniqueVkHandle<VkQueryPool, VkQueryPoolDeleter>;

struct OneTimeCommandSubmission {
    VkFns* f = nullptr;
    VkDevice device = VK_NULL_HANDLE;
    VkQueue queue = VK_NULL_HANDLE;
    UniqueVkCommandPool commandPool;
    UniqueVkFence fence;
    VkCommandBuffer commandBuffer = VK_NULL_HANDLE;
    String debugName;
    bool recording = false;
    bool submitted = false;
    bool waited = false;

    OneTimeCommandSubmission() = default;
    ~OneTimeCommandSubmission();

    OneTimeCommandSubmission(const OneTimeCommandSubmission&) = delete;
    OneTimeCommandSubmission& operator=(const OneTimeCommandSubmission&) = delete;
    OneTimeCommandSubmission(OneTimeCommandSubmission&& other) noexcept;
    OneTimeCommandSubmission& operator=(OneTimeCommandSubmission&& other) noexcept;

    void reset();
};

OneTimeCommandSubmission beginOneTimeCommandSubmission(VkFns& f, VkDevice device, VkQueue queue, uint32 queueFamily, StringView debugName);

void submitOneTimeCommandSubmission(OneTimeCommandSubmission& submission, bool waitForFence);

inline constexpr uint32 VisibleFramesInFlight = 2;

struct FrameSyncResources {
    VkCommandBuffer commandBuffer = VK_NULL_HANDLE;
    UniqueVkSemaphore imageAvailable;
    UniqueVkSemaphore renderFinished;
    UniqueVkFence inFlightFence;
    UniqueVkQueryPool timestampQueryPool;
    bool timestampSubmitted = false;
    bool timestampAvailable = false;
    float32 gpuFrameMs = 0.0f;

    FrameSyncResources() = default;
    FrameSyncResources(const FrameSyncResources&) = delete;
    FrameSyncResources& operator=(const FrameSyncResources&) = delete;
    FrameSyncResources(FrameSyncResources&&) noexcept = default;
    FrameSyncResources& operator=(FrameSyncResources&&) noexcept = default;

    void reset();
};

class ResourceRegistry {
  public:
    ResourceId registerResource(StringView type, StringView debugName);
    void labelVulkanObject(ResourceId id, StringView handleType, VkObjectType objectType, uint64 objectHandle);
    void unregisterResource(ResourceId id);
    [[nodiscard]] uint64 liveCount() const;
    [[nodiscard]] Vector<ResourceRecord> liveResources() const;

  private:
    uint64 nextId_ = 1;
    Vector<ResourceRecord> records_;
    VkFns* f_ = nullptr;
    VkDevice device_ = VK_NULL_HANDLE;
    bool labelsEnabled_ = false;

    void setDebugName(StringView debugName, VkObjectType objectType, uint64 objectHandle) const;
    friend void configureGpuResourceDebugLabels(VkFns& f, VkDevice device, bool enabled);
};

struct GpuBuffer {
    GpuBuffer() = default;
    ~GpuBuffer();

    GpuBuffer(const GpuBuffer&) = delete;
    GpuBuffer& operator=(const GpuBuffer&) = delete;
    GpuBuffer(GpuBuffer&& other) noexcept;
    GpuBuffer& operator=(GpuBuffer&& other) noexcept;

    [[nodiscard]] VkBuffer handle() const;
    [[nodiscard]] VkDeviceSize byteSize() const noexcept {
        return size_;
    }
    [[nodiscard]] bool empty() const noexcept {
        return buffer_ == VK_NULL_HANDLE;
    }
    [[nodiscard]] ResourceId resourceId() const noexcept {
        return resourceId_;
    }
    [[nodiscard]] const String& debugName() const noexcept {
        return debugName_;
    }

    void reset();

  private:
    friend GpuBuffer createBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                  const VkPhysicalDeviceMemoryProperties& memoryProperties, VkDeviceSize size, VkBufferUsageFlags usage,
                                  const void* initialData, StringView debugName);
    friend void* mapBuffer(const GpuBuffer& buffer);
    friend void unmapBuffer(const GpuBuffer& buffer);

    VkBuffer buffer_ = VK_NULL_HANDLE;
    VmaAllocator allocator_ = VK_NULL_HANDLE;
    VmaAllocation allocation_ = VK_NULL_HANDLE;
    VkDeviceSize size_ = 0;
    ResourceId resourceId_{};
    String debugName_;
};

struct GpuAllocator {
    GpuAllocator() = default;
    ~GpuAllocator();

    GpuAllocator(const GpuAllocator&) = delete;
    GpuAllocator& operator=(const GpuAllocator&) = delete;
    GpuAllocator(GpuAllocator&& other) noexcept;
    GpuAllocator& operator=(GpuAllocator&& other) noexcept;

    [[nodiscard]] VmaAllocator handle() const;
    [[nodiscard]] bool empty() const noexcept {
        return allocator_ == VK_NULL_HANDLE;
    }
    [[nodiscard]] ResourceId resourceId() const noexcept {
        return resourceId_;
    }
    [[nodiscard]] const String& debugName() const noexcept {
        return debugName_;
    }
    [[nodiscard]] uint32 memoryHeapCount() const noexcept {
        return memoryHeapCount_;
    }

    void reset();

  private:
    friend GpuAllocator createGpuAllocator(VkFns& f, VkInstance instance, VkPhysicalDevice gpu, VkDevice device);
    friend GpuBuffer createBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                  const VkPhysicalDeviceMemoryProperties& memoryProperties, VkDeviceSize size, VkBufferUsageFlags usage,
                                  const void* initialData, StringView debugName);
    friend GpuImage createOffscreenColorImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                              const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent);
    friend GpuImage createDepthImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                     const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent);
    friend TextureResource createProceduralTexture(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                                   const VkPhysicalDeviceMemoryProperties& memoryProperties, VkQueue queue,
                                                   uint32 queueFamily);

    VmaAllocator allocator_ = VK_NULL_HANDLE;
    ResourceId resourceId_{};
    String debugName_;
    uint32 memoryHeapCount_ = 0;
};

GpuAllocator createGpuAllocator(VkFns& f, VkInstance instance, VkPhysicalDevice gpu, VkDevice device);

GpuBuffer createBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                       VkDeviceSize size, VkBufferUsageFlags usage, const void* initialData = nullptr,
                       StringView debugName = runtime_config::kDefaultGpuBufferLabel);
GpuBuffer createReadbackBuffer(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                               VkDeviceSize size, StringView debugName = runtime_config::kDefaultReadbackBufferLabel);
void* mapBuffer(const GpuBuffer& buffer);
void unmapBuffer(const GpuBuffer& buffer);

struct GpuImage {
    GpuImage() = default;
    ~GpuImage();

    GpuImage(const GpuImage&) = delete;
    GpuImage& operator=(const GpuImage&) = delete;
    GpuImage(GpuImage&& other) noexcept;
    GpuImage& operator=(GpuImage&& other) noexcept;

    [[nodiscard]] VkImage handle() const;
    [[nodiscard]] VkImageView viewHandle() const;
    [[nodiscard]] bool empty() const noexcept {
        return image_ == VK_NULL_HANDLE;
    }
    [[nodiscard]] ResourceId resourceId() const noexcept {
        return resourceId_;
    }
    [[nodiscard]] const String& debugName() const noexcept {
        return debugName_;
    }

    void reset();

  private:
    friend GpuImage createOffscreenColorImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                              const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent);
    friend GpuImage createDepthImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                     const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent);
    friend TextureResource createProceduralTexture(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                                   const VkPhysicalDeviceMemoryProperties& memoryProperties, VkQueue queue,
                                                   uint32 queueFamily);

    VkFns* f_ = nullptr;
    VkDevice device_ = VK_NULL_HANDLE;
    VkImage image_ = VK_NULL_HANDLE;
    VmaAllocator allocator_ = VK_NULL_HANDLE;
    VmaAllocation allocation_ = VK_NULL_HANDLE;
    VkImageView view_ = VK_NULL_HANDLE;
    ResourceId resourceId_{};
    String debugName_;
};

GpuImage createOffscreenColorImage(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                   const VkPhysicalDeviceMemoryProperties& memoryProperties, VkFormat format, VkExtent2D extent);

GpuImage createDepthImage(VkFns& f, VkDevice device, GpuAllocator& allocator, const VkPhysicalDeviceMemoryProperties& memoryProperties,
                          VkFormat format, VkExtent2D extent);

struct TextureResource {
    GpuImage image;
    UniqueVkSampler sampler;

    TextureResource() = default;
    TextureResource(const TextureResource&) = delete;
    TextureResource& operator=(const TextureResource&) = delete;
    TextureResource(TextureResource&&) noexcept = default;
    TextureResource& operator=(TextureResource&&) noexcept = default;

    void reset();
};

inline constexpr uint32 TextureUploadBytesPerTexel = 4;

struct TextureUploadPlan {
    VkFormat format = VK_FORMAT_R8G8B8A8_UNORM;
    uint32 bytesPerTexel = TextureUploadBytesPerTexel;
    VkImageLayout initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VkImageLayout transferLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    VkImageLayout shaderLayout = VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
    VkPipelineStageFlags initialStage = VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT;
    VkPipelineStageFlags transferStage = VK_PIPELINE_STAGE_TRANSFER_BIT;
    VkPipelineStageFlags shaderStage = VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT;
    VkAccessFlags transferWriteAccess = VK_ACCESS_TRANSFER_WRITE_BIT;
    VkAccessFlags shaderReadAccess = VK_ACCESS_SHADER_READ_BIT;
    bool waitForUploadFence = true;
};

constexpr TextureUploadPlan makeTextureUploadPlan() {
    return TextureUploadPlan{};
}

TextureResource createProceduralTexture(VkFns& f, VkDevice device, GpuAllocator& allocator,
                                        const VkPhysicalDeviceMemoryProperties& memoryProperties, VkQueue queue, uint32 queueFamily);

enum class TextureDescriptorBinding : uint32 {
    SceneTexture = generated::render_graph::kTextureDescriptorSceneTextureBinding,
    SceneSampler = generated::render_graph::kTextureDescriptorSceneSamplerBinding,
    CameraUniform = generated::render_graph::kTextureDescriptorCameraUniformBinding,
    LightingUniform = generated::render_graph::kTextureDescriptorLightingUniformBinding,
};

inline constexpr uint32 TextureDescriptorSetIndex = static_cast<uint32>(generated::render_graph::kTextureDescriptorSetIndex);
inline constexpr uint32 TextureDescriptorBindingCount = static_cast<uint32>(generated::render_graph::kTextureDescriptorBindingCount);

struct TextureDescriptorBindingDesc {
    TextureDescriptorBinding binding = TextureDescriptorBinding::SceneTexture;
    VkDescriptorType descriptorType = VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
    uint32 descriptorCount = 1;
    VkShaderStageFlags stageFlags = VK_SHADER_STAGE_FRAGMENT_BIT;
};

struct TextureDescriptorSetModel {
    Array<TextureDescriptorBindingDesc, TextureDescriptorBindingCount> bindings;
};

constexpr VkDescriptorType textureDescriptorType(generated::render_graph::TextureDescriptorTypeHandle type) {
    switch (type) {
    case generated::render_graph::TextureDescriptorTypeHandle::SampledImage:
        return VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE;
    case generated::render_graph::TextureDescriptorTypeHandle::Sampler:
        return VK_DESCRIPTOR_TYPE_SAMPLER;
    case generated::render_graph::TextureDescriptorTypeHandle::UniformBuffer:
        return VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER;
    case generated::render_graph::TextureDescriptorTypeHandle::Count:
        break;
    }
    return VK_DESCRIPTOR_TYPE_MAX_ENUM;
}

constexpr VkShaderStageFlags textureDescriptorStageFlags(uint32 stages) {
    VkShaderStageFlags flags = 0;
    if ((stages & generated::render_graph::kShaderStageVertexBit) != 0) {
        flags |= VK_SHADER_STAGE_VERTEX_BIT;
    }
    if ((stages & generated::render_graph::kShaderStageFragmentBit) != 0) {
        flags |= VK_SHADER_STAGE_FRAGMENT_BIT;
    }
    return flags;
}

constexpr uint32 descriptorBindingIndex(TextureDescriptorBinding binding) {
    switch (binding) {
    case TextureDescriptorBinding::SceneTexture:
        return static_cast<uint32>(generated::render_graph::kTextureDescriptorSceneTextureBinding);
    case TextureDescriptorBinding::SceneSampler:
        return static_cast<uint32>(generated::render_graph::kTextureDescriptorSceneSamplerBinding);
    case TextureDescriptorBinding::CameraUniform:
        return static_cast<uint32>(generated::render_graph::kTextureDescriptorCameraUniformBinding);
    case TextureDescriptorBinding::LightingUniform:
        return static_cast<uint32>(generated::render_graph::kTextureDescriptorLightingUniformBinding);
    }
    return TextureDescriptorBindingCount;
}

constexpr TextureDescriptorSetModel textureDescriptorSetModel() {
    return TextureDescriptorSetModel{{
        TextureDescriptorBindingDesc{TextureDescriptorBinding::SceneTexture,
                                     textureDescriptorType(generated::render_graph::kTextureDescriptorSceneTextureType),
                                     generated::render_graph::kTextureDescriptorSceneTextureDescriptorCount,
                                     textureDescriptorStageFlags(generated::render_graph::kTextureDescriptorSceneTextureStages)},
        TextureDescriptorBindingDesc{TextureDescriptorBinding::SceneSampler,
                                     textureDescriptorType(generated::render_graph::kTextureDescriptorSceneSamplerType),
                                     generated::render_graph::kTextureDescriptorSceneSamplerDescriptorCount,
                                     textureDescriptorStageFlags(generated::render_graph::kTextureDescriptorSceneSamplerStages)},
        TextureDescriptorBindingDesc{TextureDescriptorBinding::CameraUniform,
                                     textureDescriptorType(generated::render_graph::kTextureDescriptorCameraUniformType),
                                     generated::render_graph::kTextureDescriptorCameraUniformDescriptorCount,
                                     textureDescriptorStageFlags(generated::render_graph::kTextureDescriptorCameraUniformStages)},
        TextureDescriptorBindingDesc{TextureDescriptorBinding::LightingUniform,
                                     textureDescriptorType(generated::render_graph::kTextureDescriptorLightingUniformType),
                                     generated::render_graph::kTextureDescriptorLightingUniformDescriptorCount,
                                     textureDescriptorStageFlags(generated::render_graph::kTextureDescriptorLightingUniformStages)},
    }};
}

struct TextureDescriptors {
    UniqueVkDescriptorSetLayout layout;
    UniqueVkDescriptorPool pool;
    VkDescriptorSet set = VK_NULL_HANDLE;

    TextureDescriptors() = default;
    TextureDescriptors(const TextureDescriptors&) = delete;
    TextureDescriptors& operator=(const TextureDescriptors&) = delete;
    TextureDescriptors(TextureDescriptors&&) noexcept = default;
    TextureDescriptors& operator=(TextureDescriptors&&) noexcept = default;

    void reset();
};

TextureDescriptors createTextureDescriptors(VkFns& f, VkDevice device, const TextureResource& texture, const GpuBuffer& cameraBuffer,
                                            const GpuBuffer& lightingBuffer);

enum class RenderAttachmentRole : uint32 { Color = 0, Depth = 1 };

struct RenderAttachmentDesc {
    RenderAttachmentRole role = RenderAttachmentRole::Color;
    VkFormat format = VK_FORMAT_UNDEFINED;
    VkImageLayout initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VkImageLayout finalLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VkImageLayout referenceLayout = VK_IMAGE_LAYOUT_UNDEFINED;
    VkAttachmentLoadOp loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR;
    VkAttachmentStoreOp storeOp = VK_ATTACHMENT_STORE_OP_STORE;
};

struct RenderPassDesc {
    RenderAttachmentDesc color;
    bool hasDepth = false;
    RenderAttachmentDesc depth;
};

enum class FrameGraphPassKind : uint32 {
    SceneColorDepth = 0,
};

struct FrameGraphPassDesc {
    FrameGraphPassKind kind = FrameGraphPassKind::SceneColorDepth;
    RenderPassDesc renderPass;
    uint32 colorAttachmentCount = 1;
    bool writesDepth = true;
};

inline constexpr uint32 SceneShaderInterfaceVersion = static_cast<uint32>(generated::render_graph::kSceneShaderInterfaceVersion);
inline constexpr uint32 SceneShaderDescriptorSet = static_cast<uint32>(generated::render_graph::kSceneShaderDescriptorSet);
inline constexpr uint32 SceneShaderDescriptorBindingCount =
    static_cast<uint32>(generated::render_graph::kSceneShaderDescriptorBindingCount);
inline constexpr uint32 SceneShaderVertexBindingCount = static_cast<uint32>(generated::render_graph::kSceneShaderVertexBindingCount);
inline constexpr uint32 SceneShaderVertexAttributeCount = static_cast<uint32>(generated::render_graph::kSceneShaderVertexAttributeCount);
inline constexpr uint32 SceneShaderVertexPositionLocation =
    static_cast<uint32>(generated::render_graph::kSceneShaderVertexPositionLocation);
inline constexpr uint32 SceneShaderVertexNormalLocation = static_cast<uint32>(generated::render_graph::kSceneShaderVertexNormalLocation);
inline constexpr uint32 SceneShaderVertexColorLocation = static_cast<uint32>(generated::render_graph::kSceneShaderVertexColorLocation);
inline constexpr uint32 SceneShaderVertexUvLocation = static_cast<uint32>(generated::render_graph::kSceneShaderVertexUvLocation);
inline constexpr uint32 SceneShaderInstanceTransformLocation =
    static_cast<uint32>(generated::render_graph::kSceneShaderInstanceTransformLocation);
inline constexpr uint32 SceneShaderInstanceMaterialLocation =
    static_cast<uint32>(generated::render_graph::kSceneShaderInstanceMaterialLocation);

struct SceneShaderInterfaceContract {
    uint32 version = SceneShaderInterfaceVersion;
    uint32 descriptorSet = SceneShaderDescriptorSet;
    uint32 descriptorBindingCount = SceneShaderDescriptorBindingCount;
    uint32 vertexBindingCount = SceneShaderVertexBindingCount;
    uint32 vertexAttributeCount = SceneShaderVertexAttributeCount;
    uint32 positionLocation = SceneShaderVertexPositionLocation;
    uint32 normalLocation = SceneShaderVertexNormalLocation;
    uint32 colorLocation = SceneShaderVertexColorLocation;
    uint32 uvLocation = SceneShaderVertexUvLocation;
    uint32 instanceTransformLocation = SceneShaderInstanceTransformLocation;
    uint32 instanceMaterialLocation = SceneShaderInstanceMaterialLocation;
};

constexpr SceneShaderInterfaceContract sceneShaderInterfaceContract() {
    return SceneShaderInterfaceContract{};
}

struct AsyncSchedulerPlanEntry {
    generated::render_graph::PassHandle pass = generated::render_graph::PassHandle::Count;
    generated::render_graph::QueueHandle requestedQueue = generated::render_graph::QueueHandle::Count;
    generated::render_graph::QueueHandle executionQueue = generated::render_graph::QueueHandle::Count;
    bool activationPreflightAllowed = false;
    const char* activationPreflightDecision = nullptr;
    const char* activationPreflightReason = nullptr;
    bool asyncCandidate = false;
    bool asyncEnabled = false;
};

struct AsyncSchedulerPlan {
    Array<AsyncSchedulerPlanEntry, generated::render_graph::kBootstrapAsyncSchedulerDefaultEntryCount> entries{};
    uint32 entryCount = generated::render_graph::kBootstrapAsyncSchedulerDefaultEntryCount;
    bool anyAsyncEnabled = false;
    bool singleQueueFallback = true;
};

constexpr AsyncSchedulerPlanEntry makeAsyncSchedulerPlanEntry(generated::render_graph::PassHandle pass) {
    namespace contract = generated::render_graph;
    const contract::AsyncSchedulerDefaultEntry defaultEntry = contract::asyncSchedulerDefaultEntryForPass(pass);
    AsyncSchedulerPlanEntry entry{};
    entry.pass = defaultEntry.pass;
    entry.requestedQueue = defaultEntry.queue;
    entry.activationPreflightAllowed = contract::kBootstrapAsyncSchedulerActivationAllowed;
    entry.activationPreflightDecision = contract::kBootstrapAsyncSchedulerActivationDecision;
    entry.activationPreflightReason = contract::kBootstrapAsyncSchedulerActivationReason;
    entry.asyncCandidate = contract::isAsyncCandidate(defaultEntry.pass);
    entry.asyncEnabled = defaultEntry.asyncEnabledByDefault && entry.activationPreflightAllowed;
    entry.executionQueue = entry.asyncEnabled ? defaultEntry.queue : defaultEntry.fallbackQueue;
    return entry;
}

constexpr AsyncSchedulerPlan makeBootstrapAsyncSchedulerPlan() {
    namespace contract = generated::render_graph;
    AsyncSchedulerPlan plan{};
    plan.anyAsyncEnabled = false;
    plan.singleQueueFallback = true;
    for (int index = 0; index < contract::kBootstrapAsyncSchedulerDefaultEntryCount; ++index) {
        const contract::AsyncSchedulerDefaultEntry defaultEntry = contract::asyncSchedulerDefaultEntryAt(index);
        const AsyncSchedulerPlanEntry entry = makeAsyncSchedulerPlanEntry(defaultEntry.pass);
        plan.entries[static_cast<size_t>(index)] = entry;
        plan.anyAsyncEnabled = plan.anyAsyncEnabled || entry.asyncEnabled;
        plan.singleQueueFallback = plan.singleQueueFallback && !entry.asyncEnabled && entry.executionQueue == defaultEntry.fallbackQueue;
    }
    return plan;
}

RenderPassDesc makeSingleColorRenderPassDesc(VkFormat format, VkImageLayout initialLayout, VkImageLayout finalLayout);

RenderPassDesc makeColorDepthRenderPassDesc(VkFormat colorFormat, VkImageLayout colorInitialLayout, VkImageLayout colorFinalLayout,
                                            VkFormat depthFormat);

FrameGraphPassDesc makeSceneColorDepthFrameGraphPassDesc(VkFormat colorFormat, VkImageLayout colorInitialLayout,
                                                         VkImageLayout colorFinalLayout, VkFormat depthFormat);

VkRenderPass createRenderPass(VkFns& f, VkDevice device, const RenderPassDesc& desc);

VkRenderPass createFrameGraphRenderPass(VkFns& f, VkDevice device, const FrameGraphPassDesc& desc);

VkRenderPass createSingleColorRenderPass(VkFns& f, VkDevice device, VkFormat format, VkImageLayout initialLayout,
                                         VkImageLayout finalLayout);

VkRenderPass createColorDepthRenderPass(VkFns& f, VkDevice device, VkFormat colorFormat, VkImageLayout colorInitialLayout,
                                        VkImageLayout colorFinalLayout, VkFormat depthFormat);

struct GraphicsPipeline {
    UniqueVkPipelineLayout layout;
    UniqueVkPipeline pipeline;

    GraphicsPipeline() = default;
    GraphicsPipeline(const GraphicsPipeline&) = delete;
    GraphicsPipeline& operator=(const GraphicsPipeline&) = delete;
    GraphicsPipeline(GraphicsPipeline&&) noexcept = default;
    GraphicsPipeline& operator=(GraphicsPipeline&&) noexcept = default;

    void reset();
};

enum class PipelineVariantKind : uint32 {
    SceneColorDepth = 0,
    SceneInspectionColorDepth = 1,
};

inline constexpr uint32 ScenePipelineVertexBindingCount = SceneShaderVertexBindingCount;
inline constexpr uint32 ScenePipelineVertexAttributeCount = SceneShaderVertexAttributeCount;
inline constexpr bool ScenePipelineDepthTestEnabled = generated::render_graph::kScenePipelineDepthTestEnabled;
inline constexpr bool ScenePipelineDepthWriteEnabled = generated::render_graph::kScenePipelineDepthWriteEnabled;

struct PipelineVariantKey {
    PipelineVariantKind kind = PipelineVariantKind::SceneColorDepth;
    uint32 descriptorBindingCount = SceneShaderDescriptorBindingCount;
    uint32 vertexBindingCount = ScenePipelineVertexBindingCount;
    uint32 vertexAttributeCount = ScenePipelineVertexAttributeCount;
    FrameGraphPassKind frameGraphKind = FrameGraphPassKind::SceneColorDepth;
    uint32 colorAttachmentCount = 1;
    uint32 shaderInterfaceVersion = SceneShaderInterfaceVersion;
    bool depthTest = ScenePipelineDepthTestEnabled;
    bool depthWrite = ScenePipelineDepthWriteEnabled;
};

constexpr PipelineVariantKey makeScenePipelineVariantKey(const FrameGraphPassDesc& frameGraphPass = FrameGraphPassDesc{},
                                                         PipelineVariantKind kind = PipelineVariantKind::SceneColorDepth) {
    PipelineVariantKey key{};
    key.kind = kind;
    key.descriptorBindingCount = sceneShaderInterfaceContract().descriptorBindingCount;
    key.vertexBindingCount = sceneShaderInterfaceContract().vertexBindingCount;
    key.vertexAttributeCount = sceneShaderInterfaceContract().vertexAttributeCount;
    key.frameGraphKind = frameGraphPass.kind;
    key.colorAttachmentCount = frameGraphPass.colorAttachmentCount;
    key.shaderInterfaceVersion = sceneShaderInterfaceContract().version;
    key.depthTest = ScenePipelineDepthTestEnabled;
    key.depthWrite = frameGraphPass.writesDepth && ScenePipelineDepthWriteEnabled;
    return key;
}

constexpr bool operator==(const PipelineVariantKey& lhs, const PipelineVariantKey& rhs) {
    return lhs.kind == rhs.kind && lhs.descriptorBindingCount == rhs.descriptorBindingCount &&
           lhs.vertexBindingCount == rhs.vertexBindingCount && lhs.vertexAttributeCount == rhs.vertexAttributeCount &&
           lhs.frameGraphKind == rhs.frameGraphKind && lhs.colorAttachmentCount == rhs.colorAttachmentCount &&
           lhs.shaderInterfaceVersion == rhs.shaderInterfaceVersion && lhs.depthTest == rhs.depthTest && lhs.depthWrite == rhs.depthWrite;
}

constexpr bool operator!=(const PipelineVariantKey& lhs, const PipelineVariantKey& rhs) {
    return !(lhs == rhs);
}

struct PipelineVariantCache {
    Array<GraphicsPipeline, 2> pipelines;
    Array<PipelineVariantKey, 2> keys{};
    Array<bool, 2> created{};
    uint32 hits = 0;
    uint32 misses = 0;
    uint32 creates = 0;

    PipelineVariantCache() = default;
    PipelineVariantCache(const PipelineVariantCache&) = delete;
    PipelineVariantCache& operator=(const PipelineVariantCache&) = delete;
    PipelineVariantCache(PipelineVariantCache&&) noexcept = default;
    PipelineVariantCache& operator=(PipelineVariantCache&&) noexcept = default;

    void reset();
};

GraphicsPipeline createScenePipeline(VkFns& f, VkDevice device, VkRenderPass renderPass, VkExtent2D extent,
                                     const std::filesystem::path& shaderDir, VkDescriptorSetLayout descriptorSetLayout,
                                     const PipelineVariantKey& key);

GraphicsPipeline& getOrCreateScenePipeline(PipelineVariantCache& cache, Logger& logger, VkFns& f, VkDevice device, VkRenderPass renderPass,
                                           VkExtent2D extent, const std::filesystem::path& shaderDir,
                                           VkDescriptorSetLayout descriptorSetLayout, const FrameGraphPassDesc& frameGraphPass,
                                           PipelineVariantKind variantKind);

void writeReadbackPpm(VkFns& f, VkDevice device, const GpuBuffer& readback, VkFormat format, VkExtent2D extent,
                      const std::filesystem::path& path);

} // namespace vksample
