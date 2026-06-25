# Commercial Visual Baseline Inventory

Generated from `data/render-graph/commercial-visual-baseline-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-4-commercial-visual-baseline`
- Runtime visual behavior changed: `False`
- WebGPU product baseline required: `True`
- Research-only features allowed: `False`

## Feature Groups

| Feature | Category | Baseline | Broad hardware | WebGPU compatible | Runtime ready |
|---|---|---|---|---|---|
| `pbr-materials` | `material` | `metallic-roughness` | `True` | `True` | `False` |
| `texture-sampling` | `material` | `albedo-normal-roughness-metallic` | `True` | `True` | `False` |
| `direct-lighting` | `lighting` | `directional-and-punctual` | `True` | `True` | `False` |
| `shadow-baseline` | `shadow` | `single-cascade-shadow-map` | `True` | `True` | `False` |
| `hdr-tonemapping` | `post` | `hdr-linear-lighting-with-tonemap` | `True` | `True` | `False` |
| `post-stack-basics` | `post` | `bloom-exposure-color-grade` | `True` | `True` | `False` |

## Visual Categories

| Category | Feature groups | Golden required | WebGPU parity required |
|---|---|---|---|
| `materials` | `pbr-materials, texture-sampling` | `True` | `True` |
| `lighting` | `direct-lighting` | `True` | `True` |
| `shadows` | `shadow-baseline` | `True` | `True` |
| `hdr-post` | `hdr-tonemapping, post-stack-basics` | `True` | `True` |
| `golden-tests` | `pbr-materials, direct-lighting, shadow-baseline, hdr-tonemapping` | `True` | `True` |

## Backend Parity Rows

| Backend | Role | Output | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `visual-golden-baseline` | `False` |
| `dx12` | `architecture-parity-validator` | `visual-golden-baseline` | `False` |
| `webgpu` | `product-baseline` | `visual-golden-baseline` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `visual-baseline-goldens` | `planned` | Visual categories declare golden-test requirements before runtime visual implementation. |
| `webgpu-parity` | `planned` | Backend rows declare Vulkan, D3D12, and WebGPU visual parity responsibilities. |
| `runtime-unchanged` | `pass` | This inventory does not change runtime rendering behavior. |
