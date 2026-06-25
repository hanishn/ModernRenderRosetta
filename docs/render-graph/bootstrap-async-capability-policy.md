# Bootstrap Async Capability Policy

Generated from `data/render-graph/async-capability-policy.json` and the generated queue schedule. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source policy: `data/render-graph/async-capability-policy.json`
- Source schedule: `docs/render-graph/bootstrap-queue-schedule.json`
- Default mode: `fallback-until-measured`
- Truth table required: `True`
- Measurement required before async default: `True`

## Backend Policy

| Backend | Queue model | Async capability | Fallback | Measured default | Notes |
|---|---|---|---|---|---|
| `vulkan` | `explicit-multi-queue` | `device-dependent` | `graphics-queue` | `fallback-until-device-truth-table-passes` | Use compute queues only when device truth-table evidence and measured overlap justify the async path. |
| `dx12` | `explicit-multi-queue` | `device-dependent` | `graphics-queue` | `fallback-until-device-truth-table-passes` | Use compute command queues only when adapter truth-table evidence and measured overlap justify the async path. |
| `webgpu` | `single-queue-constrained` | `fallback-only` | `graphics-queue` | `fallback-required` | WebGPU shipping baseline may collapse async candidates to ordered fallback execution without changing graph architecture. |

## Async Candidates

| Pass | Queue | Fallback | Acceptance gates | Covered required gates |
|---|---|---|---|---|
| `stats-prepare` | `compute` | `graphics` | `async-eligibility-declared`, `single-queue-fallback` | `async-eligibility-declared`=yes, `single-queue-fallback`=yes |
