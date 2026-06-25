# Resource Binding Layout Budgets

Generated from `data/render-graph/resource-binding-layout-budgets.json`. Do not hand-edit.

- Source foundation: `docs/render-graph/resource-binding-schema-foundation.json`
- Runtime binding behavior changed: `False`
- Runtime implementation ready: `False`
- WebGPU baseline required: `True`
- Over-budget rows: `0`

## Layout Budgets

| Layout | Set | Class | Limit class | Declared | WebGPU baseline | Fits |
|---|---|---|---|---|---|---|
| `frame-uniforms` | `frame` | `uniform-buffers` | `small-uniform-table` | `1` | `8` | `True` |
| `material-textures` | `material` | `sampled-textures` | `material-texture-table` | `8` | `16` | `True` |
| `material-samplers` | `material` | `samplers` | `material-sampler-table` | `4` | `8` | `True` |
| `material-uniforms` | `material` | `uniform-buffers` | `small-uniform-table` | `1` | `8` | `True` |
| `scene-storage` | `scene-data` | `storage-buffers` | `storage-buffer-table` | `4` | `8` | `True` |

## Backend Budgets

| Backend | Runtime ready | Limit classes |
|---|---|---|
| `vulkan` | `False` | `small-uniform-table=12, material-texture-table=64, material-sampler-table=16, storage-buffer-table=24` |
| `dx12` | `False` | `small-uniform-table=12, material-texture-table=64, material-sampler-table=16, storage-buffer-table=24` |
| `webgpu` | `False` | `small-uniform-table=8, material-texture-table=16, material-sampler-table=8, storage-buffer-table=8` |
