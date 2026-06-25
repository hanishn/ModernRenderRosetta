# Pipeline Cache Hash Foundation

Generated from `data/render-graph/pipeline-cache-hash-foundation.json`. Do not hand-edit.

- Runtime pipeline cache behavior changed: `False`
- Runtime header change allowed: `False`
- Source inventory: `docs/render-graph/pipeline-shader-architecture-inventory.json`
- Shader interface foundation: `docs/render-graph/shader-interface-schema-foundation.json`

## Hash Inputs

| Input | Category | Required for | Source | Stable | WebGPU compatible |
|---|---|---|---|---|---|
| `shader-bytecode` | `shader` | `graphics, compute` | `compiled-target-by-backend` | `True` | `True` |
| `shader-interface` | `shader-interface` | `graphics, compute` | `shader-interface-schema-foundation` | `True` | `True` |
| `resource-binding-layout` | `binding-layout` | `graphics, compute` | `resource-binding-contract-surface` | `True` | `True` |
| `render-target-format` | `render-state` | `graphics` | `pipeline-render-state` | `True` | `True` |
| `depth-state` | `render-state` | `graphics` | `pipeline-depth-state` | `True` | `True` |
| `raster-state` | `render-state` | `graphics` | `pipeline-raster-state` | `True` | `True` |
| `workgroup-layout` | `compute-state` | `compute` | `compute-dispatch-layout` | `True` | `True` |

## Variant Hash Rows

| Variant | Class | Hash inputs | Runtime cache ready |
|---|---|---|---|
| `scene-lit` | `graphics` | `shader-bytecode, shader-interface, resource-binding-layout, render-target-format, depth-state, raster-state` | `False` |
| `fullscreen-post` | `graphics` | `shader-bytecode, shader-interface, resource-binding-layout, render-target-format, depth-state, raster-state` | `False` |
| `compute-dispatch` | `compute` | `shader-bytecode, shader-interface, resource-binding-layout, workgroup-layout` | `False` |

## Backend Hash Rows

| Backend | Cache artifact | Runtime cache ready |
|---|---|---|
| `vulkan` | `VkPipelineCache-compatible-key` | `False` |
| `dx12` | `D3D12-pso-stream-compatible-key` | `False` |
| `webgpu` | `pipeline-descriptor-contract-key` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `pipeline-cache-hash-validate` | `planned` | Variant families and backend rows declare stable cache-hash inputs before runtime pipeline cache work. |
| `shader-interface-linkage` | `planned` | Hash inputs link shader bytecode, shader interface rows, and resource binding layout data into a portable key contract. |
| `runtime-unchanged` | `pass` | This foundation does not change runtime pipeline cache behavior. |
