# Bootstrap Async Backend Activation Matrix

Generated from backend plan adapters and async scheduler activation preflight. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_for_backend_activation`
- Global activation allowed: `False`
- Source backend adapters: `docs/render-graph/bootstrap-async-backend-plan-adapters.json`
- Source activation preflight: `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json`

## Backend Rows

| Backend | Adapter | Pass | Requested | Execution | Fallback | Adapter mode | Activation | Effective mode | Effective async | Denial reasons |
|---|---|---|---|---|---|---|---|---|---|---|
| `vulkan` | `vulkan-single-queue-fallback` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `denied` | `fallback` | `False` | 6 |
| `dx12` | `dx12-direct-queue-fallback` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `denied` | `fallback` | `False` | 6 |
| `webgpu` | `webgpu-single-queue-fallback` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `denied` | `fallback` | `False` | 6 |
