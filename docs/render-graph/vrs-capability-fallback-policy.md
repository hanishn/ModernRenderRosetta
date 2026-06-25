# VRS Capability Fallback Policy

Generated from `data/render-graph/vrs-capability-fallback-policy.json`. Do not hand-edit.

- Roadmap feature: `feature-vrs`
- Runtime image-quality behavior changed: `False`
- Runtime VRS behavior changed: `False`
- VRS optional feature flag required: `True`
- Visual correctness without VRS required: `True`
- Research-only features allowed: `False`

## Capability Rows

| Capability | Purpose | VRS required for correctness | Fallback | Runtime ready |
|---|---|---|---|---|
| `vrs-feature-flag` | `single-runtime-toggle` | `False` | `disable-vrs-use-full-rate-shading` | `False` |
| `full-rate-correctness-baseline` | `reference-image-quality-path` | `False` | `already-full-rate` | `False` |
| `shading-rate-selection-policy` | `data-driven-rate-selection` | `False` | `all-draws-full-rate` | `False` |
| `per-pass-vrs-eligibility` | `protect-sensitive-passes` | `False` | `mark-all-passes-ineligible` | `False` |
| `device-capability-truth-row` | `driver-validated-availability` | `False` | `unknown-capability-disables-vrs` | `False` |

## Visual Correctness Rows

| Row | Protected content | VRS-disabled baseline | VRS required | Runtime ready |
|---|---|---|---|---|
| `opaque-geometry-full-rate` | `opaque-geometry-edges` | `True` | `False` | `False` |
| `alpha-tested-content-full-rate` | `alpha-cutout-foliage-and-fences` | `True` | `False` | `False` |
| `ui-and-text-full-rate` | `ui-text-and-hud` | `True` | `False` | `False` |
| `velocity-and-depth-sensitive-full-rate` | `motion-vectors-depth-and-thin-geometry` | `True` | `False` | `False` |
| `post-processing-baseline-parity` | `taa-bloom-tone-map-and-upscale-inputs` | `True` | `False` | `False` |

## Backend Capability Rows

| Backend | Capability source | Product policy | Fallback | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `VK_KHR_fragment_shading_rate when measured available` | `optional-enable-only-after-device-truth-row` | `full-rate-shading` | `False` |
| `dx12` | `D3D12 variable shading rate tier when measured available` | `architecture-parity-only-until-product-path-needs-it` | `full-rate-shading` | `False` |
| `webgpu` | `no-core-vrs-baseline` | `product-baseline-must-ship-without-vrs` | `full-rate-shading` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `capability-policy` | `planned` | VRS capability is represented as an optional flag with backend fallback obligations. |
| `visual-correctness-without-vrs` | `planned` | Every visual correctness row requires a VRS-disabled full-rate baseline. |
| `runtime-unchanged` | `pass` | This policy inventory does not change runtime image-quality or VRS behavior. |
