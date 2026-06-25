# Visibility Correctness Fixtures

Generated from `data/render-graph/visibility-correctness-fixtures.json`. Do not hand-edit.

- Runtime visibility behavior changed: `False`
- Fixtures are runtime authoritative: `False`
- Fixture rows: `5`

## Fixture Rows

| Fixture | Category | Scenario | Visible | Culled | Runtime ready |
|---|---|---|---|---|---|
| `frustum-basic-visible-hidden` | `camera-frustum-culling` | `static-camera-mixed-bounds` | `3` | `2` | `False` |
| `bounds-transform-validation` | `mesh-bounds-validation` | `scaled-rotated-bounds` | `4` | `1` | `False` |
| `material-bucket-fixture` | `material-visibility-buckets` | `opaque-and-alpha-cutout` | `5` | `0` | `False` |
| `instance-transform-cull-fixture` | `instance-transform-culling` | `animated-static-instance-mix` | `2` | `3` | `False` |
| `lod-selection-fixture` | `lod-selection-policy` | `screen-error-thresholds` | `3` | `1` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `visibility-fixture-report` | `False` |
| `dx12` | `architecture-parity-validator` | `visibility-fixture-report` | `False` |
| `webgpu` | `product-baseline` | `visibility-fixture-report` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `visibility-correctness` | `planned` | Fixture rows cover every Phase 6 visibility category, but are not runtime-authoritative yet. |
| `runtime-unchanged` | `pass` | This fixture manifest does not change runtime visibility behavior. |
