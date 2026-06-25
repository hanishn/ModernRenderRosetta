# Bootstrap Async Timing Evidence Capture

Generated from `data/render-graph/async-timing-evidence-capture.json`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source capture plan: `data/render-graph/async-timing-evidence-capture.json`
- Source truth table: `data/render-graph/async-device-truth-table.json`
- Source identity capture: `data/render-graph/async-device-identity-capture.json`
- Dry run only: `True`
- Measurement execution enabled: `False`
- Writes truth-table rows: `False`
- Measurement output ready count: `0`
- Output row ready count: `0`
- Async default allowed: `False`

## Evidence

| Kind | Evidence |
|---|---|
| Prerequisite | `device-identity` |
| Prerequisite | `driver-version` |
| Prerequisite | `queue-family-topology` |
| Planned timing | `gpu-timing` |
| Planned timing | `cpu-timing` |
| Planned timing | `regression-window` |

## Backend Capture Rows

| Backend | Mode | GPU timing source | CPU timing source | Regression source | Measurement ready | Row ready | Async default |
|---|---|---|---|---|---|---|---|
| `vulkan` | `dry-run` | `VkQueryPool timestamp queries` | `host monotonic frame phase timer` | `quality gate scenario timing history` | `False` | `False` | `False` |
| `dx12` | `dry-run` | `D3D12 timestamp query heap` | `host monotonic frame phase timer` | `quality gate scenario timing history` | `False` | `False` | `False` |
| `webgpu` | `dry-run` | `WebGPU timestamp query when available` | `browser performance timeline` | `browser scenario timing history` | `False` | `False` | `False` |
