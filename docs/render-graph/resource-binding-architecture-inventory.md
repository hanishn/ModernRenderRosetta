# Resource Binding Architecture Inventory

Generated from `data/render-graph/resource-binding-architecture-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-2-resource-binding-architecture`
- Roadmap feature: `feature-bindless-bounded-fallback`
- Runtime binding behavior changed: `False`
- Bounded fallback required: `True`
- Unbounded bindless allowed: `False`
- WebGPU product baseline required: `True`

## Binding Classes

| Class | Resource | Visibility | Intent | Fallback |
|---|---|---|---|---|
| `sampled-textures` | `texture` | `fragment, compute` | `many-resource-indexing` | `bounded-array` |
| `samplers` | `sampler` | `fragment, compute` | `stable-sampler-table` | `bounded-array` |
| `uniform-buffers` | `buffer` | `vertex, fragment, compute` | `frame-and-material-constants` | `explicit-binding` |
| `storage-buffers` | `buffer` | `compute` | `structured-data-indexing` | `bounded-array` |

## Backend Rows

| Backend | Binding model | Primary mechanism | Fallback | WebGPU compatible | Runtime ready |
|---|---|---|---|---|---|
| `vulkan` | `descriptor-sets` | `descriptor-indexing-with-bounded-arrays` | `fixed-size-descriptor-arrays` | `True` | `False` |
| `dx12` | `descriptor-heaps-root-signatures` | `shader-visible-descriptor-heaps-with-root-signature-contract` | `bounded-descriptor-tables` | `True` | `False` |
| `webgpu` | `bind-groups` | `bind-group-layouts-with-bounded-arrays` | `explicit-bind-groups-and-bounded-arrays` | `True` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `binding-schema-validate` | `planned` | This inventory defines the first shared schema-backed binding contract for Phase 2. |
| `webgpu-fallback-path` | `planned` | Every backend row requires bounded fallback and WebGPU-compatible layout policy. |
| `runtime-unchanged` | `pass` | This slice does not change runtime binding behavior. |
