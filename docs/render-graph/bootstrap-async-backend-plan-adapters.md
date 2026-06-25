# Bootstrap Async Backend Plan Adapters

Generated from `data/render-graph/async-backend-plan-adapters.json`, async capability policy, and measured defaults. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source adapters: `data/render-graph/async-backend-plan-adapters.json`
- Source capability policy: `docs/render-graph/bootstrap-async-capability-policy.json`
- Source measured defaults: `docs/render-graph/bootstrap-async-measured-defaults.json`
- Shared plan required: `True`
- Backend async execution enabled: `False`

## Backend Adapters

| Backend | Adapter | Async capability | Requested | Execution | Fallback | Async | Compatible |
|---|---|---|---|---|---|---|---|
| `vulkan` | `vulkan-single-queue-fallback` | `device-dependent` | `compute` | `graphics` | `graphics` | `False` | `True` |
| `dx12` | `dx12-direct-queue-fallback` | `device-dependent` | `compute` | `graphics` | `graphics` | `False` | `True` |
| `webgpu` | `webgpu-single-queue-fallback` | `fallback-only` | `compute` | `graphics` | `graphics` | `False` | `True` |

## Candidate Plans

| Backend | Pass | Requested | Execution | Fallback | Mode | Async |
|---|---|---|---|---|---|---|
| `vulkan` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `False` |
| `dx12` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `False` |
| `webgpu` | `stats-prepare` | `compute` | `graphics` | `graphics` | `fallback` | `False` |
