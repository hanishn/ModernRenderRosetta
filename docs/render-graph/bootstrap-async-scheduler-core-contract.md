# Bootstrap Async Scheduler Core Contract

Generated from `data/render-graph/async-scheduler-core-contract.json` and async scheduler evidence. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_for_async_activation`
- Source contract: `data/render-graph/async-scheduler-core-contract.json`
- Runtime activation default: `denied`
- Unknown device mode: `fallback`
- Backend async execution enabled: `False`

## Scheduler Stages

| Stage | Owner | Required artifact | Artifact present | Activation blocker |
|---|---|---|---|---|
| `declare-candidates` | `frame-graph` | `docs/render-graph/bootstrap-async-capability-policy.json` | True | `candidate-policy-required` |
| `resolve-backend-adapter` | `backend-adapter` | `docs/render-graph/bootstrap-async-backend-plan-adapters.json` | True | `backend-adapter-required` |
| `apply-measured-defaults` | `scheduler` | `docs/render-graph/bootstrap-async-measured-defaults.json` | True | `measured-defaults-required` |
| `verify-device-truth-table` | `qa` | `docs/render-graph/bootstrap-async-device-truth-table.json` | True | `truth-table-required` |
| `run-activation-preflight` | `qa` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | True | `activation-preflight-required` |

## Backend Rows

| Backend | Queue model | Fallback queue | Adapter queue | Preflight queue | Async queue | Readiness | Runtime activation | Async default | Decision |
|---|---|---|---|---|---|---|---|---|---|
| `dx12` | `direct-queue-submit-with-compute-candidate-fallback` | `graphics` | `graphics` | `graphics` | `compute` | `blocked_for_async_enablement` | False | False | `denied` |
| `vulkan` | `graphics-submit-with-compute-candidate-fallback` | `graphics` | `graphics` | `graphics` | `compute` | `blocked_for_async_enablement` | False | False | `denied` |
| `webgpu` | `single-queue-ordered-fallback` | `graphics` | `graphics` | `graphics` | `compute` | `blocked_for_async_enablement` | False | False | `denied` |

## Async Candidates

| Pass | Requested queue | Fallback queue | Acceptance gates | Covered required gates |
|---|---|---|---|---|
| `stats-prepare` | `compute` | `graphics` | `async-eligibility-declared`, `single-queue-fallback` | `async-eligibility-declared`=yes, `single-queue-fallback`=yes |

## Sources

- `docs/render-graph/bootstrap-async-capability-policy.json`
- `docs/render-graph/bootstrap-async-backend-plan-adapters.json`
- `docs/render-graph/bootstrap-async-measured-defaults.json`
- `docs/render-graph/bootstrap-async-device-truth-table.json`
- `docs/render-graph/bootstrap-async-readiness-summary.json`
- `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json`
