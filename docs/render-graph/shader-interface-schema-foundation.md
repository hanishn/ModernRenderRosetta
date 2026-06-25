# Shader Interface Schema Foundation

Generated from `data/render-graph/shader-interface-schema-foundation.json`. Do not hand-edit.

- Runtime pipeline behavior changed: `False`
- Runtime header change allowed: `False`
- Resource binding contract: `docs/render-graph/resource-binding-contract-surface.json`

## Shader Interfaces

| Interface | Variant | Version | Descriptor bindings | Vertex attributes | Runtime ready |
|---|---|---|---|---|---|
| `scene-lit-interface` | `scene-lit` | `2` | `4` | `9` | `False` |

## Descriptor Bindings

| Name | Binding | Layout | Type | Stages | WebGPU compatible |
|---|---|---|---|---|---|
| `sceneTexture` | `0` | `material-textures` | `sampled-image` | `fragment` | `True` |
| `sceneSampler` | `1` | `material-samplers` | `sampler` | `fragment` | `True` |
| `cameraUniform` | `2` | `frame-uniforms` | `uniform-buffer` | `vertex` | `True` |
| `lightingUniform` | `3` | `material-uniforms` | `uniform-buffer` | `fragment` | `True` |

## Vertex Inputs

| Name | Location | Binding | Format | Rate | WebGPU compatible |
|---|---|---|---|---|---|
| `position` | `0` | `0` | `vec3-f32` | `vertex` | `True` |
| `normal` | `1` | `0` | `vec3-f32` | `vertex` | `True` |
| `color` | `2` | `0` | `vec4-f32` | `vertex` | `True` |
| `uv` | `3` | `0` | `vec2-f32` | `vertex` | `True` |
| `instanceTransform0` | `4` | `1` | `vec4-f32` | `instance` | `True` |
| `instanceTransform1` | `5` | `1` | `vec4-f32` | `instance` | `True` |
| `instanceTransform2` | `6` | `1` | `vec4-f32` | `instance` | `True` |
| `instanceTransform3` | `7` | `1` | `vec4-f32` | `instance` | `True` |
| `instanceMaterial` | `8` | `1` | `u32` | `instance` | `True` |

## Backend Reflection

| Backend | Source | Descriptor validation | Vertex validation | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `spirv-reflection` | `True` | `True` | `False` |
| `dx12` | `dxil-reflection` | `True` | `True` | `False` |
| `webgpu` | `wgsl-interface-validation` | `True` | `True` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `shader-contract-validate` | `planned` | Shader interface rows, descriptor bindings, vertex inputs, and backend reflection requirements are declared from data. |
| `resource-binding-linkage` | `planned` | Descriptor bindings reference Phase 2 resource binding layout rows. |
| `runtime-unchanged` | `pass` | This schema foundation does not change runtime pipeline or shader behavior. |
