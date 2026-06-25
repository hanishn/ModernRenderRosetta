# Renderer Lifetime Policy

Vulkan ownership is a first-class renderer contract. New owning Vulkan handles should not live as naked raw handles after creation; create into a temporary raw handle, immediately move it into a `UniqueVk*` owner, and let that owner define destruction order.

## Owning Handle Wrappers

Current owning Vulkan RAII aliases:

- `UniqueVkInstance`
- `UniqueVkDevice`
- `UniqueVkSurface`
- `UniqueVkDebugUtilsMessenger`
- `UniqueVkFence`
- `UniqueVkCommandPool`
- `UniqueVkSemaphore`
- `UniqueVkSwapchain`
- `UniqueVkImageView`
- `UniqueVkFramebuffer`
- `UniqueVkRenderPass`
- `UniqueVkSampler`
- `UniqueVkDescriptorSetLayout`
- `UniqueVkDescriptorPool`
- `UniqueVkPipelineLayout`
- `UniqueVkPipeline`
- `UniqueVkShaderModule`
- `UniqueVkQueryPool`

These aliases are defined in `include/vksample/VulkanRendererUtils.hpp`, destroyed through deleters in `src/VulkanRendererUtils.cpp`, and covered by non-copyable/movable static assertions in `tests/gpu_resource_contract.cpp`.

## Current Exceptions

The following raw handles are intentionally non-owning or externally owned:

- `VkQueue`: retrieved from the logical device; destroyed with the device.
- `VkCommandBuffer`: allocated from an owned command pool; freed with the command pool or explicit pool lifetime.
- `VkImage` swapchain images: owned by the swapchain.
- `VkDescriptorSet`: owned by the descriptor pool.
- `VkBuffer`, `VkImage`, `VkImageView` inside `GpuBuffer`, `GpuImage`, and `TextureResource`: owned by those resource wrappers, tracked through the GPU resource registry, and labelled where debug utils are available.
- Win32 `HWND`: owned by the window path and destroyed with `DestroyWindow`; this is outside Vulkan RAII policy.

## Enforcement

Run:

```powershell
python tools\check_lifetime_policy.py
```

The checker verifies that:

- every `UniqueVk*` alias in `VulkanRendererUtils.hpp` is listed here;
- every alias has compile-time contract coverage in `tests/gpu_resource_contract.cpp`;
- Vulkan destroy calls remain centralized in `src/VulkanRendererUtils.cpp`.

Scenario logs still provide the runtime source of truth for leaks: healthy runs must emit a `live-resource-summary` lifecycle event with `liveResources: 0`, and leak diagnostics must appear under `renderer.resource.leak`.
