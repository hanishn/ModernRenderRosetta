# Image Quality Golden Inventory

Generated from `data/render-graph/image-quality-golden-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-7-image-quality-pipeline`
- Runtime image-quality behavior changed: `False`
- Runtime VRS behavior changed: `False`
- Data-driven tolerance policy required: `True`
- VRS fallback policy required: `True`

## Tweakable Controls

| Control | Category | Type | Default | Runtime ready |
|---|---|---|---|---|
| `auto-exposure-range` | `exposure` | `float-range` | `0.25..4.0` | `False` |
| `bloom-threshold-strength` | `bloom` | `float-pair` | `1.0,0.35` | `False` |
| `color-grade-lut-size` | `color-grading` | `integer` | `32` | `False` |
| `ui-composition-alpha-policy` | `ui-composition` | `enum` | `premultiplied-linear` | `False` |
| `temporal-history-blend-limit` | `temporal-history` | `float` | `0.90` | `False` |

## Tolerance Profiles

| Profile | Metric | Categories | Mean | Pixel | Ratio | Runtime ready |
|---|---|---|---|---|---|---|
| `hdr-post-rgba8-perceptual` | `rgba8-perceptual-delta` | `bloom, color-grading, exposure` | `1.25` | `7` | `0.0005` | `False` |
| `ui-composition-exact-alpha` | `rgba8-alpha-edge-delta` | `ui-composition` | `0.25` | `2` | `0.0001` | `False` |
| `temporal-history-stability` | `frame-history-ssim` | `temporal-history` | `0.05` | `4` | `0.001` | `False` |

## Golden Categories

| Category | Scenario | Tolerance | VRS-disabled | Full rate | Deterministic | Runtime ready |
|---|---|---|---|---|---|---|
| `bloom` | `hdr-emissive-bloom-threshold` | `hdr-post-rgba8-perceptual` | `True` | `True` | `True` | `False` |
| `color-grading` | `neutral-to-warm-lut-grade` | `hdr-post-rgba8-perceptual` | `True` | `True` | `True` | `False` |
| `exposure` | `auto-exposure-high-low-luminance` | `hdr-post-rgba8-perceptual` | `True` | `True` | `True` | `False` |
| `temporal-history` | `camera-pan-history-stability` | `temporal-history-stability` | `True` | `True` | `True` | `False` |
| `ui-composition` | `linear-ui-overlay-text-edges` | `ui-composition-exact-alpha` | `True` | `True` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | VRS fallback | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `image-quality-golden-baseline` | `run full-rate shading with identical post-stack configuration` | `False` |
| `dx12` | `architecture-parity-validator` | `image-quality-golden-baseline` | `run full-rate shading with identical post-stack configuration` | `False` |
| `webgpu` | `product-baseline` | `image-quality-golden-baseline` | `run full-rate shading because VRS is not a WebGPU product baseline requirement` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `image-quality-goldens` | `planned` | Every Phase 7 image-quality category has a deterministic golden row and data-driven tolerance profile. |
| `vrs-fallback-policy` | `planned` | Every golden category requires a VRS-disabled full-rate baseline and every backend declares fallback behavior. |
| `runtime-unchanged` | `pass` | This inventory does not change runtime image-quality or VRS behavior. |
