# Visual Backend Parity Matrix

Generated from `data/render-graph/visual-backend-parity-matrix.json`. Do not hand-edit.

- Source inventory: `docs/render-graph/commercial-visual-baseline-inventory.json`
- Golden scenario manifest: `docs/render-graph/visual-golden-scenario-manifest.json`
- Runtime visual behavior changed: `False`
- Backend parity evidence required: `True`

## Backend Rows

| Backend | Role | Categories | Golden scenarios | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `materials, lighting, shadows, hdr-post, golden-tests` | `golden-materials-baseline, golden-lighting-baseline, golden-shadow-baseline, golden-hdr-post-baseline, golden-integrated-baseline` | `False` |
| `dx12` | `architecture-parity-validator` | `materials, lighting, shadows, hdr-post, golden-tests` | `golden-materials-baseline, golden-lighting-baseline, golden-shadow-baseline, golden-hdr-post-baseline, golden-integrated-baseline` | `False` |
| `webgpu` | `product-baseline` | `materials, lighting, shadows, hdr-post, golden-tests` | `golden-materials-baseline, golden-lighting-baseline, golden-shadow-baseline, golden-hdr-post-baseline, golden-integrated-baseline` | `False` |

## Category Parity Rows

| Category | Required backends | Runtime ready |
|---|---|---|
| `materials` | `vulkan, dx12, webgpu` | `False` |
| `lighting` | `vulkan, dx12, webgpu` | `False` |
| `shadows` | `vulkan, dx12, webgpu` | `False` |
| `hdr-post` | `vulkan, dx12, webgpu` | `False` |
| `golden-tests` | `vulkan, dx12, webgpu` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `webgpu-parity` | `planned` | Every backend row and category row requires Vulkan, D3D12, and WebGPU coverage. |
| `visual-baseline-goldens` | `planned` | Every planned golden scenario appears in every backend parity row. |
| `runtime-unchanged` | `pass` | This matrix does not change runtime rendering behavior. |
