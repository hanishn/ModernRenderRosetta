# Bootstrap Async Activation Transition Checklist

Generated from async activation preflight and backend activation matrix. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_until_measured_opt_in`
- Transition: `denied-fallback-to-measured-opt-in`
- Source activation preflight: `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json`
- Source backend activation matrix: `docs/render-graph/bootstrap-async-backend-activation-matrix.json`

## Activation Preflight

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `activation-preflight-global-allowed` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `globalDecision.asyncSchedulerActivationAllowed` | `generated-doc` | false | true after measured readiness, write approval, and async defaults are proven | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight-global-decision` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `globalDecision.decision` | `generated-doc` | denied | allowed only after all backend activation rows opt in from measured evidence | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight-backend-allowed` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `backendRows[].asyncSchedulerActivationAllowed` | `generated-doc` | false for dx12, vulkan, webgpu | true only for measured backend rows that satisfy every denial reason | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight-denial-reasons` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `backendRows[].denialReasons` | `generated-doc` | non-empty denial reasons for every backend | empty only when every readiness blocker is removed by measured data | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |

## Backend Activation Matrix

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `backend-matrix-global-allowed` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `globalActivationAllowed` | `generated-doc` | false | true only after activation preflight allows all opted-in backend rows | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-matrix-effective-mode` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `backendRows[].effectiveSchedulerMode` | `generated-doc` | fallback for every backend row | async only for measured opt-in backend rows | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-matrix-effective-async` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `backendRows[].effectiveAsyncEnabled` | `generated-doc` | false for every backend row | true only for measured opt-in backend rows | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |

## Measurement Data

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `truth-table-measured-devices` | `data/render-graph/async-device-truth-table.json` | `measuredDevices` | `data` | zero canonical measured device rows | backend-specific rows with identity, driver, topology, GPU timing, CPU timing, and regression window evidence | `python tools/render_graph/generate_async_device_truth_table.py --check` |
| `timing-sample-fixture` | `tests/fixtures/render-graph/async-timing-samples.json` | `samples[]` | `data` | dry-run samples only; no measurement output ready | authoritative measured sample rows approved for truth-table ingestion | `python tools/render_graph/validate_async_timing_samples.py` |
| `ingestion-write-guard` | `docs/render-graph/bootstrap-async-measurement-ingestion-contract.json` | `writeDecision` | `generated-doc` | denied | accepted only with reviewed measured evidence and explicit truth-table mutation approval | `python tools/render_graph/generate_async_measurement_ingestion_contract.py --check` |

## Runtime Surface

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `runtime-header-preflight` | `include/vksample/generated/RenderGraphContract.hpp` | `kBootstrapAsyncSchedulerActivationAllowed` | `runtime` | false | true only after regenerated activation preflight allows measured opt-in | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `runtime-header-effective-async` | `include/vksample/generated/RenderGraphContract.hpp` | `kBootstrapAsyncBackendActivationMatrixEffectiveAsyncEnabled` | `runtime` | false for every backend row | true only for backend rows with measured opt-in | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `runtime-scheduler-entry` | `include/vksample/VulkanRendererUtils.hpp` | `AsyncSchedulerPlanEntry.asyncEnabled` | `runtime` | computed false because activation preflight is denied | computed true only when generated default and activation preflight both allow it | `python -m unittest tools.tests.test_render_graph_contract` |

## Scenario Evidence

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `scenario-plan-activation` | `tests/scenarios/headless_textured_cubes.json` | `asyncSchedulerPlanActivationAllowed` | `scenario` | false | true only in measured opt-in scenario expectations | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-backend-effective-async` | `tests/scenarios/headless_textured_cubes.json` | `asyncBackendActivationMatrixEffectiveAsyncEnabled` | `scenario` | false for every backend row | true only for backend rows whose runtime logs prove measured opt-in | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-validators` | `tools/run_scenario.py` | `validate_async_scheduler_activation_preflight_log_evidence and validate_async_backend_activation_matrix_log_evidence` | `scenario` | validators reject activation-allowed and effective-async claims | validators accept opt-in only after generated contract fields change coherently | `python -m unittest tools.tests.test_run_scenario` |

## QA Report

| Item | Surface | Field | Owner | Current | Target | Verification |
|---|---|---|---|---|---|---|
| `activation-invariant` | `build/qa/async-activation-invariant-report.json` | `invariant` | `qa-report` | activationAllowed=false, activationDecision=denied, effectiveSchedulerMode=fallback | measured opt-in invariant with matching scenario/doc/runtime evidence | `python tools/render_graph/check_async_activation_invariants.py` |
| `transition-checklist-quality-gate` | `docs/render-graph/bootstrap-async-activation-transition-checklist.json` | `sections[].items[]` | `qa-report` | all transition items are blocked, denied, missing-measurement, or fallback-only | only checklist items backed by regenerated contracts may move toward measured opt-in | `python tools/render_graph/generate_async_activation_transition_checklist.py --check` |
