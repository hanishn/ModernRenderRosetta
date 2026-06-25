# VRS Disabled Visual Correctness Fixtures

Generated from `data/render-graph/vrs-disabled-visual-correctness-fixtures.json`. Do not hand-edit.

- Source policy: `docs/render-graph/vrs-capability-fallback-policy.json`
- Runtime image-quality behavior changed: `False`
- Runtime VRS behavior changed: `False`
- Fixtures are runtime authoritative: `False`
- VRS-disabled baseline required: `True`

## Fixture Rows

| Fixture | Policy row | Scenario | VRS disabled | Full rate | Deterministic | Runtime ready |
|---|---|---|---|---|---|---|
| `opaque-geometry-edge-baseline` | `opaque-geometry-full-rate` | `opaque-thin-edge-geometry` | `True` | `True` | `True` | `False` |
| `alpha-tested-cutout-baseline` | `alpha-tested-content-full-rate` | `alpha-cutout-foliage-and-fence` | `True` | `True` | `True` | `False` |
| `ui-text-hud-baseline` | `ui-and-text-full-rate` | `high-contrast-ui-text-hud` | `True` | `True` | `True` | `False` |
| `velocity-depth-sensitive-baseline` | `velocity-and-depth-sensitive-full-rate` | `thin-moving-depth-geometry` | `True` | `True` | `True` | `False` |
| `post-processing-parity-baseline` | `post-processing-baseline-parity` | `taa-bloom-tonemap-upscale-inputs` | `True` | `True` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Fallback | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `vrs-disabled-visual-baseline-report` | `full-rate-shading` | `False` |
| `dx12` | `architecture-parity-validator` | `vrs-disabled-visual-baseline-report` | `full-rate-shading` | `False` |
| `webgpu` | `product-baseline` | `vrs-disabled-visual-baseline-report` | `full-rate-shading` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `visual-correctness-without-vrs` | `planned` | Fixture rows cover every VRS policy visual-correctness row with VRS disabled and full-rate shading. |
| `runtime-unchanged` | `pass` | This fixture manifest does not change runtime image-quality or VRS behavior. |
