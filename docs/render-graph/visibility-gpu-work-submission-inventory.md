# Visibility and GPU Work Submission Inventory

Generated from `data/render-graph/visibility-gpu-work-submission-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-6-visibility-gpu-work-submission`
- Runtime visibility behavior changed: `False`
- Runtime submission behavior changed: `False`
- GPU work telemetry required: `True`

## Visibility Categories

| Category | Source | Evidence | WebGPU compatible | Runtime ready |
|---|---|---|---|---|
| `camera-frustum-culling` | `view-projection-bounds` | `visible-and-hidden-object-fixtures` | `True` | `False` |
| `mesh-bounds-validation` | `asset-build-bounds` | `bounds-hash-and-transform-fixtures` | `True` | `False` |
| `material-visibility-buckets` | `material-pass-flags` | `opaque-alpha-cutout-bucket-fixtures` | `True` | `False` |
| `instance-transform-culling` | `instance-world-transforms` | `animated-and-static-instance-fixtures` | `True` | `False` |
| `lod-selection-policy` | `camera-distance-and-screen-error` | `deterministic-lod-threshold-fixtures` | `True` | `False` |

## Submission Work Items

| Work item | Visibility category | Output | Telemetry | Runtime ready |
|---|---|---|---|---|
| `draw-batch-building` | `material-visibility-buckets` | `draw-batch-list` | `True` | `False` |
| `visible-instance-compaction` | `instance-transform-culling` | `visible-instance-list` | `True` | `False` |
| `per-pass-draw-counts` | `camera-frustum-culling` | `pass-draw-count-table` | `True` | `False` |
| `gpu-work-budget-rows` | `lod-selection-policy` | `gpu-work-budget-report` | `True` | `False` |
| `asset-bounds-upload-plan` | `mesh-bounds-validation` | `bounds-resource-upload-plan` | `True` | `False` |

## Telemetry Rows

| Row | Metric | Scope | Runtime ready |
|---|---|---|---|
| `cpu-cull-time` | `cpuVisibilityMilliseconds` | `frame` | `False` |
| `gpu-pass-time` | `gpuPassMilliseconds` | `render-pass` | `False` |
| `draw-count` | `submittedDrawCount` | `render-pass` | `False` |
| `visible-instance-count` | `visibleInstanceCount` | `frame` | `False` |
| `culled-instance-count` | `culledInstanceCount` | `frame` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `visibility-and-gpu-work-report` | `False` |
| `dx12` | `architecture-parity-validator` | `visibility-and-gpu-work-report` | `False` |
| `webgpu` | `product-baseline` | `visibility-and-gpu-work-report` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `visibility-correctness` | `planned` | Visibility categories require deterministic correctness fixtures before runtime culling changes. |
| `gpu-work-telemetry` | `planned` | Submission work items require telemetry rows before runtime submission changes. |
| `runtime-unchanged` | `pass` | This inventory does not change runtime visibility or GPU submission behavior. |
