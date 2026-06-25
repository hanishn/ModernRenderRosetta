#include "vksample/VulkanRendererUtils.hpp"
#include "vksample/Log.hpp"
#include "vksample/SceneGeometry.hpp"

#include <type_traits>

static_assert(!std::is_copy_constructible_v<vksample::GpuAllocator>);
static_assert(!std::is_copy_assignable_v<vksample::GpuAllocator>);
static_assert(std::is_move_constructible_v<vksample::GpuAllocator>);
static_assert(std::is_move_assignable_v<vksample::GpuAllocator>);

static_assert(!std::is_copy_constructible_v<vksample::GpuBuffer>);
static_assert(!std::is_copy_assignable_v<vksample::GpuBuffer>);
static_assert(std::is_move_constructible_v<vksample::GpuBuffer>);
static_assert(std::is_move_assignable_v<vksample::GpuBuffer>);

static_assert(!std::is_copy_constructible_v<vksample::GpuImage>);
static_assert(!std::is_copy_assignable_v<vksample::GpuImage>);
static_assert(std::is_move_constructible_v<vksample::GpuImage>);
static_assert(std::is_move_assignable_v<vksample::GpuImage>);
static_assert(std::is_default_constructible_v<vksample::GpuAllocator>);
static_assert(std::is_default_constructible_v<vksample::GpuBuffer>);
static_assert(std::is_default_constructible_v<vksample::GpuImage>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkFence>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkFence>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkFence>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkFence>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkFence>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkFence>);
static_assert(std::is_nothrow_move_constructible_v<vksample::UniqueVkFence>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkCommandPool>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkCommandPool>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkCommandPool>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkCommandPool>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkCommandPool>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkCommandPool>);
static_assert(std::is_nothrow_move_constructible_v<vksample::UniqueVkCommandPool>);

static_assert(!std::is_copy_constructible_v<vksample::OneTimeCommandSubmission>);
static_assert(!std::is_copy_assignable_v<vksample::OneTimeCommandSubmission>);
static_assert(std::is_move_constructible_v<vksample::OneTimeCommandSubmission>);
static_assert(std::is_move_assignable_v<vksample::OneTimeCommandSubmission>);
static_assert(std::is_default_constructible_v<vksample::OneTimeCommandSubmission>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkDevice>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkDevice>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkDevice>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkDevice>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkDevice>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkInstance>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkInstance>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkInstance>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkInstance>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkInstance>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkSurface>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkSurface>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkSurface>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkSurface>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkSurface>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkDebugUtilsMessenger>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkDebugUtilsMessenger>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkDebugUtilsMessenger>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkDebugUtilsMessenger>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkDebugUtilsMessenger>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkSwapchain>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkSwapchain>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkSwapchain>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkSwapchain>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkSwapchain>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkSwapchain>);
static_assert(std::is_nothrow_move_constructible_v<vksample::UniqueVkSwapchain>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkImageView>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkImageView>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkImageView>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkImageView>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkImageView>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkFramebuffer>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkFramebuffer>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkFramebuffer>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkFramebuffer>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkFramebuffer>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkSemaphore>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkSemaphore>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkSemaphore>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkSemaphore>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkSemaphore>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkSampler>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkSampler>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkSampler>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkSampler>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkSampler>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkSampler>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkDescriptorSetLayout>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkDescriptorSetLayout>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkDescriptorSetLayout>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkDescriptorSetLayout>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkDescriptorSetLayout>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkDescriptorSetLayout>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkDescriptorPool>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkDescriptorPool>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkDescriptorPool>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkDescriptorPool>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkDescriptorPool>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkDescriptorPool>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkRenderPass>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkRenderPass>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkRenderPass>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkRenderPass>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkRenderPass>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkPipelineLayout>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkPipelineLayout>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkPipelineLayout>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkPipelineLayout>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkPipelineLayout>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkPipelineLayout>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkPipeline>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkPipeline>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkPipeline>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkPipeline>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkPipeline>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkPipeline>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkShaderModule>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkShaderModule>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkShaderModule>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkShaderModule>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkShaderModule>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkShaderModule>);

static_assert(!std::is_copy_constructible_v<vksample::UniqueVkQueryPool>);
static_assert(!std::is_copy_assignable_v<vksample::UniqueVkQueryPool>);
static_assert(std::is_move_constructible_v<vksample::UniqueVkQueryPool>);
static_assert(std::is_move_assignable_v<vksample::UniqueVkQueryPool>);
static_assert(std::is_default_constructible_v<vksample::UniqueVkQueryPool>);
static_assert(std::is_nothrow_destructible_v<vksample::UniqueVkQueryPool>);

static_assert(vksample::VisibleFramesInFlight == 2);
static_assert(!std::is_copy_constructible_v<vksample::FrameSyncResources>);
static_assert(!std::is_copy_assignable_v<vksample::FrameSyncResources>);
static_assert(std::is_move_constructible_v<vksample::FrameSyncResources>);
static_assert(std::is_move_assignable_v<vksample::FrameSyncResources>);
static_assert(std::is_default_constructible_v<vksample::FrameSyncResources>);

static_assert(std::is_default_constructible_v<vksample::LogFilterContext>);
static_assert(std::is_default_constructible_v<vksample::LogMemoryHeapBudgetContext>);
static_assert(std::is_default_constructible_v<vksample::LogMemoryContext>);
static_assert(std::is_default_constructible_v<vksample::LogDeviceContext>);
static_assert(std::is_default_constructible_v<vksample::LogFrameContext>);
static_assert(std::is_default_constructible_v<vksample::LogScreenshotContext>);
static_assert(std::is_default_constructible_v<vksample::LogTextureUploadContext>);
static_assert(std::is_default_constructible_v<vksample::LogBufferUploadContext>);
static_assert(std::is_default_constructible_v<vksample::LogDescriptorContext>);
static_assert(std::is_default_constructible_v<vksample::LogOneTimeCommandContext>);
static_assert(std::is_default_constructible_v<vksample::LogShaderInterfaceContext>);
static_assert(std::is_default_constructible_v<vksample::LogFrameResourceContext>);
static_assert(std::is_default_constructible_v<vksample::LogSwapchainContext>);
static_assert(std::is_default_constructible_v<vksample::LogSwapchainCapabilitiesContext>);
static_assert(std::is_same_v<decltype(vksample::LogCategory::AppLifecycle), const vksample::StringView>);
static_assert(vksample::LogCategory::RendererValidationMessage == "renderer.validation.message");
static_assert(vksample::LogCategory::RendererResourceLeak == "renderer.resource.leak");
static_assert(vksample::MaterialPresetCount == 4);
static_assert(vksample::TextureAtlasColumns == 2);
static_assert(vksample::TextureAtlasRows == 2);
static_assert(vksample::TextureSetCount == vksample::MaterialPresetCount);
static_assert(vksample::TextureAtlasTileSize == 64);
static_assert(sizeof(vksample::InstanceTransformRows) == sizeof(vksample::float32) * 16);
static_assert(sizeof(vksample::InstanceDrawData) == sizeof(vksample::float32) * 20);
static_assert(std::is_trivially_copyable_v<vksample::InstanceDrawData>);
static_assert(std::is_trivially_copyable_v<vksample::SceneRenderObject>);

static_assert(!std::is_copy_constructible_v<vksample::TextureResource>);
static_assert(!std::is_copy_assignable_v<vksample::TextureResource>);
static_assert(std::is_move_constructible_v<vksample::TextureResource>);
static_assert(std::is_move_assignable_v<vksample::TextureResource>);
static_assert(vksample::TextureUploadBytesPerTexel == 4);
static_assert(vksample::makeTextureUploadPlan().format == VK_FORMAT_R8G8B8A8_UNORM);
static_assert(vksample::makeTextureUploadPlan().bytesPerTexel == vksample::TextureUploadBytesPerTexel);
static_assert(vksample::makeTextureUploadPlan().initialLayout == VK_IMAGE_LAYOUT_UNDEFINED);
static_assert(vksample::makeTextureUploadPlan().transferLayout == VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);
static_assert(vksample::makeTextureUploadPlan().shaderLayout == VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
static_assert(vksample::makeTextureUploadPlan().initialStage == VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT);
static_assert(vksample::makeTextureUploadPlan().transferStage == VK_PIPELINE_STAGE_TRANSFER_BIT);
static_assert(vksample::makeTextureUploadPlan().shaderStage == VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
static_assert(vksample::makeTextureUploadPlan().transferWriteAccess == VK_ACCESS_TRANSFER_WRITE_BIT);
static_assert(vksample::makeTextureUploadPlan().shaderReadAccess == VK_ACCESS_SHADER_READ_BIT);
static_assert(vksample::makeTextureUploadPlan().waitForUploadFence);
static_assert(std::is_trivially_copyable_v<vksample::TextureUploadPlan>);

static_assert(std::is_enum_v<vksample::TextureDescriptorBinding>);
static_assert(std::is_same_v<std::underlying_type_t<vksample::TextureDescriptorBinding>, vksample::uint32>);
static_assert(vksample::TextureDescriptorSetIndex == 0);
static_assert(vksample::TextureDescriptorSetIndex == vksample::generated::render_graph::kTextureDescriptorSetIndex);
static_assert(vksample::TextureDescriptorBindingCount == 4);
static_assert(vksample::TextureDescriptorBindingCount == vksample::generated::render_graph::kTextureDescriptorBindingCount);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::SceneTexture) == 0);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::SceneTexture) ==
              vksample::generated::render_graph::kTextureDescriptorSceneTextureBinding);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::SceneSampler) == 1);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::SceneSampler) ==
              vksample::generated::render_graph::kTextureDescriptorSceneSamplerBinding);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::CameraUniform) == 2);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::CameraUniform) ==
              vksample::generated::render_graph::kTextureDescriptorCameraUniformBinding);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::LightingUniform) == 3);
static_assert(vksample::descriptorBindingIndex(vksample::TextureDescriptorBinding::LightingUniform) ==
              vksample::generated::render_graph::kTextureDescriptorLightingUniformBinding);
static_assert(vksample::textureDescriptorType(vksample::generated::render_graph::TextureDescriptorTypeHandle::SampledImage) ==
              VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE);
static_assert(vksample::textureDescriptorType(vksample::generated::render_graph::TextureDescriptorTypeHandle::Sampler) ==
              VK_DESCRIPTOR_TYPE_SAMPLER);
static_assert(vksample::textureDescriptorType(vksample::generated::render_graph::TextureDescriptorTypeHandle::UniformBuffer) ==
              VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER);
static_assert(vksample::textureDescriptorStageFlags(vksample::generated::render_graph::kShaderStageVertexBit) ==
              VK_SHADER_STAGE_VERTEX_BIT);
static_assert(vksample::textureDescriptorStageFlags(vksample::generated::render_graph::kShaderStageFragmentBit) ==
              VK_SHADER_STAGE_FRAGMENT_BIT);
static_assert(vksample::textureDescriptorSetModel().bindings[0].descriptorType == VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE);
static_assert(vksample::textureDescriptorSetModel().bindings[1].descriptorType == VK_DESCRIPTOR_TYPE_SAMPLER);
static_assert(vksample::textureDescriptorSetModel().bindings[2].descriptorCount ==
              vksample::generated::render_graph::kTextureDescriptorCameraUniformDescriptorCount);
static_assert(vksample::textureDescriptorSetModel().bindings[2].stageFlags == VK_SHADER_STAGE_VERTEX_BIT);
static_assert(vksample::textureDescriptorSetModel().bindings[3].stageFlags == VK_SHADER_STAGE_FRAGMENT_BIT);
static_assert(std::is_trivially_copyable_v<vksample::TextureDescriptorBindingDesc>);
static_assert(std::is_trivially_copyable_v<vksample::TextureDescriptorSetModel>);

static_assert(!std::is_copy_constructible_v<vksample::TextureDescriptors>);
static_assert(!std::is_copy_assignable_v<vksample::TextureDescriptors>);
static_assert(std::is_move_constructible_v<vksample::TextureDescriptors>);
static_assert(std::is_move_assignable_v<vksample::TextureDescriptors>);

static_assert(std::is_enum_v<vksample::RenderAttachmentRole>);
static_assert(std::is_same_v<std::underlying_type_t<vksample::RenderAttachmentRole>, vksample::uint32>);
static_assert(std::is_trivially_copyable_v<vksample::RenderAttachmentDesc>);
static_assert(std::is_trivially_copyable_v<vksample::RenderPassDesc>);
static_assert(std::is_default_constructible_v<vksample::RenderAttachmentDesc>);
static_assert(std::is_default_constructible_v<vksample::RenderPassDesc>);
static_assert(std::is_enum_v<vksample::FrameGraphPassKind>);
static_assert(std::is_same_v<std::underlying_type_t<vksample::FrameGraphPassKind>, vksample::uint32>);
static_assert(std::is_trivially_copyable_v<vksample::FrameGraphPassDesc>);
static_assert(std::is_default_constructible_v<vksample::FrameGraphPassDesc>);
static_assert(vksample::FrameGraphPassDesc{}.kind == vksample::FrameGraphPassKind::SceneColorDepth);
static_assert(vksample::FrameGraphPassDesc{}.colorAttachmentCount == 1);
static_assert(vksample::FrameGraphPassDesc{}.writesDepth);
static_assert(vksample::SceneShaderInterfaceVersion == 2);
static_assert(vksample::SceneShaderInterfaceVersion == vksample::generated::render_graph::kSceneShaderInterfaceVersion);
static_assert(vksample::SceneShaderDescriptorSet == 0);
static_assert(vksample::SceneShaderDescriptorSet == vksample::generated::render_graph::kSceneShaderDescriptorSet);
static_assert(vksample::SceneShaderDescriptorBindingCount == vksample::generated::render_graph::kSceneShaderDescriptorBindingCount);
static_assert(vksample::SceneShaderDescriptorBindingCount == vksample::TextureDescriptorBindingCount);
static_assert(vksample::SceneShaderVertexBindingCount == vksample::generated::render_graph::kSceneShaderVertexBindingCount);
static_assert(vksample::SceneShaderVertexAttributeCount == vksample::generated::render_graph::kSceneShaderVertexAttributeCount);
static_assert(vksample::SceneShaderVertexPositionLocation == 0);
static_assert(vksample::SceneShaderVertexNormalLocation == 1);
static_assert(vksample::SceneShaderVertexColorLocation == 2);
static_assert(vksample::SceneShaderVertexUvLocation == 3);
static_assert(vksample::SceneShaderInstanceTransformLocation == 4);
static_assert(vksample::SceneShaderInstanceMaterialLocation == 8);
static_assert(vksample::sceneShaderInterfaceContract().version == vksample::SceneShaderInterfaceVersion);
static_assert(vksample::sceneShaderInterfaceContract().descriptorSet == vksample::SceneShaderDescriptorSet);
static_assert(vksample::sceneShaderInterfaceContract().descriptorBindingCount == vksample::TextureDescriptorBindingCount);
static_assert(vksample::sceneShaderInterfaceContract().vertexBindingCount == vksample::ScenePipelineVertexBindingCount);
static_assert(vksample::sceneShaderInterfaceContract().vertexAttributeCount == vksample::ScenePipelineVertexAttributeCount);
static_assert(std::is_trivially_copyable_v<vksample::SceneShaderInterfaceContract>);
static_assert(std::is_trivially_copyable_v<vksample::AsyncSchedulerPlanEntry>);
static_assert(std::is_trivially_copyable_v<vksample::AsyncSchedulerPlan>);
static_assert(vksample::makeAsyncSchedulerPlanEntry(vksample::generated::render_graph::PassHandle::StatsPrepare).pass ==
              vksample::generated::render_graph::PassHandle::StatsPrepare);
static_assert(vksample::makeAsyncSchedulerPlanEntry(vksample::generated::render_graph::PassHandle::StatsPrepare).requestedQueue ==
              vksample::generated::render_graph::QueueHandle::Compute);
static_assert(vksample::makeAsyncSchedulerPlanEntry(vksample::generated::render_graph::PassHandle::StatsPrepare).executionQueue ==
              vksample::generated::render_graph::QueueHandle::Graphics);
static_assert(vksample::makeAsyncSchedulerPlanEntry(vksample::generated::render_graph::PassHandle::StatsPrepare).asyncCandidate);
static_assert(!vksample::makeAsyncSchedulerPlanEntry(vksample::generated::render_graph::PassHandle::StatsPrepare).asyncEnabled);
static_assert(vksample::makeBootstrapAsyncSchedulerPlan().entryCount ==
              vksample::generated::render_graph::kBootstrapAsyncSchedulerDefaultEntryCount);
static_assert(!vksample::makeBootstrapAsyncSchedulerPlan().anyAsyncEnabled);
static_assert(vksample::makeBootstrapAsyncSchedulerPlan().singleQueueFallback);
static_assert(vksample::makeBootstrapAsyncSchedulerPlan().entries[0].executionQueue ==
              vksample::generated::render_graph::QueueHandle::Graphics);

static_assert(!std::is_copy_constructible_v<vksample::GraphicsPipeline>);
static_assert(!std::is_copy_assignable_v<vksample::GraphicsPipeline>);
static_assert(std::is_move_constructible_v<vksample::GraphicsPipeline>);
static_assert(std::is_move_assignable_v<vksample::GraphicsPipeline>);

static_assert(std::is_enum_v<vksample::PipelineVariantKind>);
static_assert(std::is_same_v<std::underlying_type_t<vksample::PipelineVariantKind>, vksample::uint32>);
static_assert(vksample::PipelineVariantKind::SceneColorDepth != vksample::PipelineVariantKind::SceneInspectionColorDepth);
static_assert(vksample::ScenePipelineVertexBindingCount == 2);
static_assert(vksample::ScenePipelineVertexAttributeCount == 9);
static_assert(vksample::ScenePipelineVertexBindingCount == vksample::generated::render_graph::kSceneShaderVertexBindingCount);
static_assert(vksample::ScenePipelineVertexAttributeCount == vksample::generated::render_graph::kSceneShaderVertexAttributeCount);
static_assert(vksample::ScenePipelineDepthTestEnabled);
static_assert(vksample::ScenePipelineDepthWriteEnabled);
static_assert(vksample::ScenePipelineDepthTestEnabled == vksample::generated::render_graph::kScenePipelineDepthTestEnabled);
static_assert(vksample::ScenePipelineDepthWriteEnabled == vksample::generated::render_graph::kScenePipelineDepthWriteEnabled);
static_assert(vksample::makeScenePipelineVariantKey().kind == vksample::PipelineVariantKind::SceneColorDepth);
static_assert(
    vksample::makeScenePipelineVariantKey(vksample::FrameGraphPassDesc{}, vksample::PipelineVariantKind::SceneInspectionColorDepth).kind ==
    vksample::PipelineVariantKind::SceneInspectionColorDepth);
static_assert(vksample::makeScenePipelineVariantKey().descriptorBindingCount == vksample::TextureDescriptorBindingCount);
static_assert(vksample::makeScenePipelineVariantKey().vertexBindingCount == vksample::ScenePipelineVertexBindingCount);
static_assert(vksample::makeScenePipelineVariantKey().vertexAttributeCount == vksample::ScenePipelineVertexAttributeCount);
static_assert(vksample::makeScenePipelineVariantKey().frameGraphKind == vksample::FrameGraphPassKind::SceneColorDepth);
static_assert(vksample::makeScenePipelineVariantKey().colorAttachmentCount == 1);
static_assert(vksample::makeScenePipelineVariantKey().shaderInterfaceVersion == vksample::SceneShaderInterfaceVersion);
static_assert(vksample::makeScenePipelineVariantKey().depthTest == vksample::ScenePipelineDepthTestEnabled);
static_assert(vksample::makeScenePipelineVariantKey().depthWrite == vksample::ScenePipelineDepthWriteEnabled);
static_assert(std::is_trivially_copyable_v<vksample::PipelineVariantKey>);

static_assert(!std::is_copy_constructible_v<vksample::PipelineVariantCache>);
static_assert(!std::is_copy_assignable_v<vksample::PipelineVariantCache>);
static_assert(std::is_move_constructible_v<vksample::PipelineVariantCache>);
static_assert(std::is_move_assignable_v<vksample::PipelineVariantCache>);
static_assert(std::is_default_constructible_v<vksample::PipelineVariantCache>);

int checkGpuResourceContracts() {
    vksample::PipelineVariantCache cache{};
    if (cache.hits != 0 || cache.misses != 0 || cache.creates != 0) {
        return 1;
    }
    return 0;
}
