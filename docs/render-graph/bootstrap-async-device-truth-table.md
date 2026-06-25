# Bootstrap Async Device Truth Table

Generated from `data/render-graph/async-device-truth-table.json` and async backend policy artifacts. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source truth table: `data/render-graph/async-device-truth-table.json`
- Measured device count: `0`
- Async default allowed: `False`
- Unknown device mode: `fallback`

## Required Evidence

| Evidence |
|---|
| `device-identity` |
| `driver-version` |
| `queue-family-topology` |
| `gpu-timing` |
| `cpu-timing` |
| `regression-window` |

## Backend Rows

| Backend | Async capability | Adapter | Truth table | Measured devices | Unknown device mode | Async default | Fallback compatible |
|---|---|---|---|---|---|---|---|
| `vulkan` | `device-dependent` | `vulkan-single-queue-fallback` | `True` | `0` | `fallback` | `False` | `True` |
| `dx12` | `device-dependent` | `dx12-direct-queue-fallback` | `True` | `0` | `fallback` | `False` | `True` |
| `webgpu` | `fallback-only` | `webgpu-single-queue-fallback` | `True` | `0` | `fallback` | `False` | `True` |
