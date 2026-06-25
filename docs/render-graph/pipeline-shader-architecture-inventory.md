# Pipeline Shader Architecture Inventory

Generated from `data/render-graph/pipeline-shader-architecture-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-3-pipeline-shader-architecture`
- Runtime pipeline behavior changed: `False`
- Shader interface reflection required: `True`
- Pipeline cache hash required: `True`
- WebGPU product baseline required: `True`

## Pipeline Classes

| Class | Stages | Binding contract | Cache hash inputs | WebGPU compatible |
|---|---|---|---|---|
| `graphics` | `vertex, fragment` | `resource-binding-contract-surface` | `shader-bytecode, shader-interface, render-target-format, depth-state, raster-state` | `True` |
| `compute` | `compute` | `resource-binding-contract-surface` | `shader-bytecode, shader-interface, workgroup-layout` | `True` |

## Variant Families

| Variant | Class | Cache hash policy | Runtime ready |
|---|---|---|---|
| `scene-lit` | `graphics` | `stable-contract-hash` | `False` |
| `fullscreen-post` | `graphics` | `stable-contract-hash` | `False` |
| `compute-dispatch` | `compute` | `stable-contract-hash` | `False` |

## Backend Rows

| Backend | Inputs | Targets | Pipeline object | Layout contract | Cache | Runtime ready |
|---|---|---|---|---|---|---|
| `vulkan` | `hlsl` | `spirv` | `VkPipeline` | `VkPipelineLayout-from-resource-binding-contract` | `pipeline-cache-with-contract-hash` | `False` |
| `dx12` | `hlsl` | `dxil` | `ID3D12PipelineState` | `root-signature-from-resource-binding-contract` | `pso-stream-cache-with-contract-hash` | `False` |
| `webgpu` | `wgsl` | `wgsl` | `GPURenderPipeline-or-GPUComputePipeline` | `pipeline-layout-from-bind-group-layout-contract` | `pipeline-descriptor-contract-hash` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `shader-contract-validate` | `planned` | Shader stages, reflection sources, backend targets, and binding contract references are declared from data. |
| `pipeline-cache-hash-validate` | `planned` | Pipeline classes and variant families declare stable cache-hash inputs before runtime cache work. |
| `runtime-unchanged` | `pass` | This inventory does not change runtime pipeline or shader behavior. |
