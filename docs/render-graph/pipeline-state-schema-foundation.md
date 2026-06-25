# Pipeline State Schema Foundation

Generated from `data/render-graph/pipeline-state-schema-foundation.json`. Do not hand-edit.

- Runtime pipeline behavior changed: `False`
- Runtime header change allowed: `False`
- Source inventory: `docs/render-graph/pipeline-shader-architecture-inventory.json`
- Pipeline cache hash foundation: `docs/render-graph/pipeline-cache-hash-foundation.json`

## State Families

| Family | Class | Hash input | Category | Runtime ready |
|---|---|---|---|---|
| `render-target-format` | `graphics` | `render-target-format` | `render-target` | `False` |
| `depth-state` | `graphics` | `depth-state` | `depth` | `False` |
| `raster-state` | `graphics` | `raster-state` | `raster` | `False` |
| `blend-state` | `graphics` | `render-target-format` | `blend` | `False` |
| `multisample-state` | `graphics` | `raster-state` | `multisample` | `False` |
| `primitive-topology` | `graphics` | `raster-state` | `primitive` | `False` |
| `workgroup-layout` | `compute` | `workgroup-layout` | `workgroup` | `False` |

## State Rows

| Row | Family | Value | Stable | WebGPU compatible |
|---|---|---|---|---|
| `swapchain-color-srgb` | `render-target-format` | `rgba8-srgb` | `True` | `True` |
| `depth-less-equal-write` | `depth-state` | `less-equal-write-enabled` | `True` | `True` |
| `backface-cull-solid` | `raster-state` | `triangle-list-backface-cull-solid-fill` | `True` | `True` |
| `alpha-blend-disabled` | `blend-state` | `blend-disabled-write-all` | `True` | `True` |
| `single-sample` | `multisample-state` | `sample-count-1` | `True` | `True` |
| `triangle-list` | `primitive-topology` | `triangle-list` | `True` | `True` |
| `workgroup-8x8x1` | `workgroup-layout` | `8x8x1` | `True` | `True` |

## Variant State Rows

| Variant | Class | State families | Runtime ready |
|---|---|---|---|
| `scene-lit` | `graphics` | `render-target-format, depth-state, raster-state, blend-state, multisample-state, primitive-topology` | `False` |
| `fullscreen-post` | `graphics` | `render-target-format, depth-state, raster-state, blend-state, multisample-state, primitive-topology` | `False` |
| `compute-dispatch` | `compute` | `workgroup-layout` | `False` |

## Backend State Rows

| Backend | State object | Layout source | Runtime ready |
|---|---|---|---|
| `vulkan` | `VkGraphicsPipelineCreateInfo-or-VkComputePipelineCreateInfo` | `VkPipelineLayout-from-resource-binding-contract` | `False` |
| `dx12` | `D3D12_GRAPHICS_PIPELINE_STATE_DESC-or-D3D12_COMPUTE_PIPELINE_STATE_DESC` | `root-signature-from-resource-binding-contract` | `False` |
| `webgpu` | `GPURenderPipelineDescriptor-or-GPUComputePipelineDescriptor` | `pipeline-layout-from-bind-group-layout-contract` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `pipeline-state-schema-validate` | `planned` | Pipeline state families and rows are declared from data for graphics and compute pipelines. |
| `pipeline-cache-hash-linkage` | `planned` | Pipeline state families link to cache-hash input rows before runtime pipeline state work. |
| `runtime-unchanged` | `pass` | This foundation does not change runtime pipeline or shader behavior. |
