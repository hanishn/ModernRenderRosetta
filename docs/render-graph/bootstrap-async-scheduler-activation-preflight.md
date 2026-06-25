# Bootstrap Async Scheduler Activation Preflight

Generated from async readiness summary. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_for_async_activation`
- Global decision: `denied`
- Async scheduler activation allowed: `False`

## Backend Rows

| Backend | Readiness | Mode | Queue | Manifest provenance | Write guard | Async default | Activation | Decision | Denial reasons |
|---|---|---|---|---|---|---|---|---|---|
| `dx12` | `blocked_for_async_enablement` | `fallback` | `graphics` | True | False | False | False | `denied` | `readiness-summary-blocked`, `scheduler-mode-not-async`, `execution-queue-not-compute`, `no-measured-device-rows`, `write-guard-denied`, `async-default-not-allowed` |
| `vulkan` | `blocked_for_async_enablement` | `fallback` | `graphics` | True | False | False | False | `denied` | `readiness-summary-blocked`, `scheduler-mode-not-async`, `execution-queue-not-compute`, `no-measured-device-rows`, `write-guard-denied`, `async-default-not-allowed` |
| `webgpu` | `blocked_for_async_enablement` | `fallback` | `graphics` | True | False | False | False | `denied` | `readiness-summary-blocked`, `scheduler-mode-not-async`, `execution-queue-not-compute`, `no-measured-device-rows`, `write-guard-denied`, `async-default-not-allowed` |
