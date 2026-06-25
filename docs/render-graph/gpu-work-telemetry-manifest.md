# GPU Work Telemetry Manifest

Generated from `data/render-graph/gpu-work-telemetry-manifest.json`. Do not hand-edit.

- Runtime telemetry behavior changed: `False`
- Telemetry rows are runtime authoritative: `False`
- Metric rows: `5`

## Telemetry Metric Rows

| Row | Inventory row | Metric | Scope | Fallback | Runtime ready |
|---|---|---|---|---|---|
| `cpu-cull-time-metric` | `cpu-cull-time` | `cpuVisibilityMilliseconds` | `frame` | `emit-unknown-with-reason` | `False` |
| `gpu-pass-time-metric` | `gpu-pass-time` | `gpuPassMilliseconds` | `render-pass` | `emit-unknown-with-reason` | `False` |
| `draw-count-metric` | `draw-count` | `submittedDrawCount` | `render-pass` | `emit-zero-with-blocked-status` | `False` |
| `visible-instance-count-metric` | `visible-instance-count` | `visibleInstanceCount` | `frame` | `emit-unknown-with-reason` | `False` |
| `culled-instance-count-metric` | `culled-instance-count` | `culledInstanceCount` | `frame` | `emit-unknown-with-reason` | `False` |

## Backend Telemetry Rows

| Backend | Timestamp source | Fallback | Runtime ready |
|---|---|---|---|
| `vulkan` | `vkCmdWriteTimestamp` | `cpu-frame-timing-plus-unknown-gpu-time` | `False` |
| `dx12` | `D3D12_QUERY_TYPE_TIMESTAMP` | `cpu-frame-timing-plus-unknown-gpu-time` | `False` |
| `webgpu` | `timestamp-query-when-available` | `cpu-frame-timing-plus-unknown-gpu-time` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `gpu-work-telemetry` | `planned` | Telemetry metric rows cover every Phase 6 inventory telemetry row, but are not runtime-authoritative yet. |
| `runtime-unchanged` | `pass` | This telemetry manifest does not change runtime timing, stats, or submission behavior. |
