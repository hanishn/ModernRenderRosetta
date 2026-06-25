# Image Quality VRS Fallback Policy Matrix

Generated from `data/render-graph/image-quality-vrs-fallback-policy-matrix.json`. Do not hand-edit.

- Roadmap phase: `phase-7-image-quality-pipeline`
- Runtime image-quality behavior changed: `False`
- Runtime VRS behavior changed: `False`
- VRS required for correctness allowed: `False`
- WebGPU full-rate baseline required: `True`

## Category Fallback Rows

| Category | VRS eligible | Required for correctness | Fallback | WebGPU baseline | Runtime ready |
|---|---|---|---|---|---|
| `bloom` | `True` | `False` | `full-rate-post-stack` | `full-rate` | `False` |
| `color-grading` | `False` | `False` | `full-rate-color-grade` | `full-rate` | `False` |
| `exposure` | `False` | `False` | `full-rate-exposure` | `full-rate` | `False` |
| `temporal-history` | `False` | `False` | `full-rate-history` | `full-rate` | `False` |
| `ui-composition` | `False` | `False` | `full-rate-ui` | `full-rate` | `False` |

## Backend Capability Rows

| Backend | Supports VRS | Default | Fallback | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `True` | `disabled-until-measured` | `full-rate image-quality pipeline` | `False` |
| `dx12` | `True` | `disabled-until-measured` | `full-rate image-quality pipeline` | `False` |
| `webgpu` | `False` | `full-rate` | `full-rate image-quality pipeline` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `vrs-fallback-policy` | `planned` | Every Phase 7 image-quality golden category has a full-rate fallback and VRS is never required for correctness. |
| `webgpu-full-rate-baseline` | `planned` | WebGPU remains a full-rate product baseline for Phase 7 image-quality correctness. |
| `runtime-unchanged` | `pass` | This matrix does not change runtime image-quality or VRS behavior. |
