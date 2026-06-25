# Content Pipeline Foundation Inventory

Generated from `data/render-graph/content-pipeline-foundation-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-5-content-pipeline-foundation`
- Runtime asset loading behavior changed: `False`
- Reproducible asset build required: `True`
- Asset report schema required: `True`

## Source Asset Categories

| Category | Source format | Required metadata | WebGPU compatible | Runtime ready |
|---|---|---|---|---|
| `gltf-scene` | `gltf-2.0` | `scene-graph, node-transforms, asset-units` | `True` | `False` |
| `mesh-geometry` | `gltf-primitive` | `positions, normals, tangents, uv0, indices` | `True` | `False` |
| `texture-image` | `png-or-ktx2` | `dimensions, format, color-space, mip-policy` | `True` | `False` |
| `material-description` | `gltf-pbr-material` | `base-color, metallic-roughness, normal, occlusion` | `True` | `False` |
| `animation-clip` | `gltf-animation` | `channels, samplers, duration, target-paths` | `True` | `False` |

## Derived Asset Categories

| Category | Derived format | Sources | Hash | Report | Runtime ready |
|---|---|---|---|---|---|
| `runtime-scene-manifest` | `json-manifest` | `gltf-scene` | `True` | `True` | `False` |
| `runtime-mesh-buffer` | `packed-vertex-index-buffer` | `mesh-geometry` | `True` | `True` | `False` |
| `runtime-texture-package` | `gpu-texture-package` | `texture-image` | `True` | `True` | `False` |
| `runtime-material-package` | `material-parameter-package` | `material-description` | `True` | `True` | `False` |
| `runtime-animation-package` | `animation-sampler-package` | `animation-clip` | `True` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `runtime-asset-manifest` | `False` |
| `dx12` | `architecture-parity-validator` | `runtime-asset-manifest` | `False` |
| `webgpu` | `product-baseline` | `runtime-asset-manifest` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `asset-build-reproducible` | `planned` | Source and derived asset categories require deterministic artifact hashes before runtime loading changes. |
| `asset-report-schema` | `planned` | Derived asset categories require generated build reports before runtime loading changes. |
| `runtime-unchanged` | `pass` | This inventory does not change runtime asset loading behavior. |
