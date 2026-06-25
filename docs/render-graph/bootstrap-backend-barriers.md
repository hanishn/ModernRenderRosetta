# Bootstrap Backend Barrier Plan

Generated from `data/render-graph` and the generated state trace. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source trace: `docs/render-graph/bootstrap-state-trace.json`

## vulkan

- Barrier model: VkImageMemoryBarrier2/VkBufferMemoryBarrier2
- Queue sync: queue family ownership plus timeline-style ordering

| Seq | Pass | Resource | Before | After | Backend Before | Backend After | Fallback |
|---|---|---|---|---|---|---|---|
| 0 | `scene-depth-prepass` | `depth` | `undefined` | `depth-write` | `VK_IMAGE_LAYOUT_UNDEFINED` | `VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL` | none |
| 1 | `scene-color-pass` | `depth` | `depth-write` | `depth-read` | `VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL` | `VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL` | none |
| 2 | `scene-color-pass` | `scene-color` | `undefined` | `color-attachment` | `VK_IMAGE_LAYOUT_UNDEFINED` | `VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL` | none |
| 3 | `stats-prepare` | `scene-color` | `color-attachment` | `sampled` | `VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL` | `VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL` | `graphics` |
| 4 | `stats-prepare` | `stats-buffer` | `undefined` | `storage-write` | `VK_IMAGE_LAYOUT_UNDEFINED` | `VK_ACCESS_2_SHADER_STORAGE_WRITE_BIT` | `graphics` |
| 6 | `present-composite` | `stats-buffer` | `storage-write` | `storage-read` | `VK_ACCESS_2_SHADER_STORAGE_WRITE_BIT` | `VK_ACCESS_2_SHADER_STORAGE_READ_BIT` | none |
| 7 | `present-composite` | `swapchain-color` | `undefined` | `present-write` | `VK_IMAGE_LAYOUT_UNDEFINED` | `VK_IMAGE_LAYOUT_PRESENT_SRC_KHR` | none |

## dx12

- Barrier model: D3D12 resource barriers
- Queue sync: command queue fences

| Seq | Pass | Resource | Before | After | Backend Before | Backend After | Fallback |
|---|---|---|---|---|---|---|---|
| 0 | `scene-depth-prepass` | `depth` | `undefined` | `depth-write` | `D3D12_RESOURCE_STATE_COMMON` | `D3D12_RESOURCE_STATE_DEPTH_WRITE` | none |
| 1 | `scene-color-pass` | `depth` | `depth-write` | `depth-read` | `D3D12_RESOURCE_STATE_DEPTH_WRITE` | `D3D12_RESOURCE_STATE_DEPTH_READ` | none |
| 2 | `scene-color-pass` | `scene-color` | `undefined` | `color-attachment` | `D3D12_RESOURCE_STATE_COMMON` | `D3D12_RESOURCE_STATE_RENDER_TARGET` | none |
| 3 | `stats-prepare` | `scene-color` | `color-attachment` | `sampled` | `D3D12_RESOURCE_STATE_RENDER_TARGET` | `D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE` | `graphics` |
| 4 | `stats-prepare` | `stats-buffer` | `undefined` | `storage-write` | `D3D12_RESOURCE_STATE_COMMON` | `D3D12_RESOURCE_STATE_UNORDERED_ACCESS` | `graphics` |
| 6 | `present-composite` | `stats-buffer` | `storage-write` | `storage-read` | `D3D12_RESOURCE_STATE_UNORDERED_ACCESS` | `D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE` | none |
| 7 | `present-composite` | `swapchain-color` | `undefined` | `present-write` | `D3D12_RESOURCE_STATE_COMMON` | `D3D12_RESOURCE_STATE_PRESENT` | none |

## webgpu

- Barrier model: implicit usage transitions from pass/resource usage declarations
- Queue sync: single exposed queue with validated command encoder ordering

| Seq | Pass | Resource | Before | After | Backend Before | Backend After | Fallback |
|---|---|---|---|---|---|---|---|
| 0 | `scene-depth-prepass` | `depth` | `undefined` | `depth-write` | `uninitialized` | `RENDER_ATTACHMENT` | none |
| 1 | `scene-color-pass` | `depth` | `depth-write` | `depth-read` | `RENDER_ATTACHMENT` | `TEXTURE_BINDING` | none |
| 2 | `scene-color-pass` | `scene-color` | `undefined` | `color-attachment` | `uninitialized` | `RENDER_ATTACHMENT` | none |
| 3 | `stats-prepare` | `scene-color` | `color-attachment` | `sampled` | `RENDER_ATTACHMENT` | `TEXTURE_BINDING` | `graphics` |
| 4 | `stats-prepare` | `stats-buffer` | `undefined` | `storage-write` | `uninitialized` | `STORAGE_BINDING write` | `graphics` |
| 6 | `present-composite` | `stats-buffer` | `storage-write` | `storage-read` | `STORAGE_BINDING write` | `STORAGE_BINDING read` | none |
| 7 | `present-composite` | `swapchain-color` | `undefined` | `present-write` | `uninitialized` | `current texture attachment` | none |
