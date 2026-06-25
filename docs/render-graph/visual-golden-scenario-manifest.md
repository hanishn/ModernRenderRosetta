# Visual Golden Scenario Manifest

Generated from `data/render-graph/visual-golden-scenario-manifest.json`. Do not hand-edit.

- Source inventory: `docs/render-graph/commercial-visual-baseline-inventory.json`
- Runtime visual behavior changed: `False`
- Tolerance metric: `rgba8-perceptual-delta`

## Golden Scenarios

| Scenario | Category | Scene | Output | Backends | Runtime ready |
|---|---|---|---|---|---|
| `golden-materials-baseline` | `materials` | `pbr-material-turntable` | `build/visual-goldens/materials-baseline.rgba8.png` | `vulkan, dx12, webgpu` | `False` |
| `golden-lighting-baseline` | `lighting` | `directional-punctual-lighting` | `build/visual-goldens/lighting-baseline.rgba8.png` | `vulkan, dx12, webgpu` | `False` |
| `golden-shadow-baseline` | `shadows` | `single-cascade-shadow-map` | `build/visual-goldens/shadow-baseline.rgba8.png` | `vulkan, dx12, webgpu` | `False` |
| `golden-hdr-post-baseline` | `hdr-post` | `hdr-tonemap-bloom-exposure` | `build/visual-goldens/hdr-post-baseline.rgba8.png` | `vulkan, dx12, webgpu` | `False` |
| `golden-integrated-baseline` | `golden-tests` | `integrated-commercial-baseline` | `build/visual-goldens/integrated-baseline.rgba8.png` | `vulkan, dx12, webgpu` | `False` |

## Backend Coverage

| Backend | Role | Required scenarios | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `5` | `False` |
| `dx12` | `architecture-parity-validator` | `5` | `False` |
| `webgpu` | `product-baseline` | `5` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `visual-baseline-goldens` | `planned` | Every Phase 4 visual category has a planned golden scenario row. |
| `webgpu-parity` | `planned` | Every golden scenario requires Vulkan, D3D12, and WebGPU backend coverage. |
| `runtime-unchanged` | `pass` | This manifest does not change runtime rendering behavior. |
