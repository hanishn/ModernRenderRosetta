# Resource Binding Schema Foundation

Generated from `data/render-graph/resource-binding-schema-foundation.json`. Do not hand-edit.

- Source inventory: `docs/render-graph/resource-binding-architecture-inventory.json`
- Runtime binding behavior changed: `False`
- Unbounded bindless allowed: `False`
- WebGPU-compatible layouts required: `True`
- Runtime-ready backends: `0`

## Resource Lifetimes

| Lifetime | Ownership | Upload | Retirement | CPU visible |
|---|---|---|---|---|
| `frame-transient` | `frame-graph` | `per-frame` | `frame-complete` | `False` |
| `streamed-runtime` | `asset-system` | `staging-upload` | `reference-counted` | `False` |
| `persistent-runtime` | `renderer` | `startup-or-reload` | `explicit-destroy` | `False` |
| `readback-diagnostic` | `tools` | `gpu-readback` | `report-complete` | `True` |

## Binding Layout Rows

| Set | Group | Layout | Class | Lifetime | Array | Limit |
|---|---|---|---|---|---|---|
| `frame` | `0` | `frame-uniforms` | `uniform-buffers` | `frame-transient` | `single` | `small-uniform-table` |
| `material` | `1` | `material-textures` | `sampled-textures` | `streamed-runtime` | `bounded-array` | `material-texture-table` |
| `material` | `1` | `material-samplers` | `samplers` | `persistent-runtime` | `bounded-array` | `material-sampler-table` |
| `material` | `1` | `material-uniforms` | `uniform-buffers` | `streamed-runtime` | `single` | `small-uniform-table` |
| `scene-data` | `2` | `scene-storage` | `storage-buffers` | `persistent-runtime` | `bounded-array` | `storage-buffer-table` |

## Backend Limit Classes

| Limit class | WebGPU baseline | Generated limit | Description |
|---|---|---|---|
| `small-uniform-table` | `True` | `True` | Small uniform buffer table suitable for WebGPU bind groups and Vulkan/D3D12 descriptor tables. |
| `material-texture-table` | `True` | `True` | Bounded material texture table; never treated as unbounded bindless. |
| `material-sampler-table` | `True` | `True` | Bounded sampler table compatible with WebGPU sampler binding limits. |
| `storage-buffer-table` | `True` | `True` | Bounded storage buffer table for compute and scene data. |
