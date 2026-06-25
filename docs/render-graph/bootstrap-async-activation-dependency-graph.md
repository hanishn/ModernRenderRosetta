# Bootstrap Async Activation Dependency Graph

Generated from the async activation transition checklist. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_until_measured_opt_in`
- Transition: `denied-fallback-to-measured-opt-in`
- Source checklist: `docs/render-graph/bootstrap-async-activation-transition-checklist.json`
- Nodes: 31
- Edges: 48

## Nodes

| Node | Kind | Surface | Owner | Current | Target |
|---|---|---|---|---|---|
| `readiness-summary` | `artifact` | `docs/render-graph/bootstrap-async-readiness-summary.json` | `generated-doc` | `blocked` | measured opt-in predecessor satisfied |
| `activation-preflight` | `artifact` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `generated-doc` | `denied` | measured opt-in predecessor satisfied |
| `backend-plan-adapters` | `artifact` | `docs/render-graph/bootstrap-async-backend-plan-adapters.json` | `generated-doc` | `fallback-only` | measured opt-in predecessor satisfied |
| `backend-activation-matrix` | `artifact` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `generated-doc` | `fallback-only` | measured opt-in predecessor satisfied |
| `truth-table` | `artifact` | `data/render-graph/async-device-truth-table.json` | `data` | `missing-measurement` | measured opt-in predecessor satisfied |
| `timing-samples` | `artifact` | `tests/fixtures/render-graph/async-timing-samples.json` | `data` | `blocked` | measured opt-in predecessor satisfied |
| `ingestion-contract` | `artifact` | `docs/render-graph/bootstrap-async-measurement-ingestion-contract.json` | `generated-doc` | `denied` | measured opt-in predecessor satisfied |
| `runtime-header` | `artifact` | `include/vksample/generated/RenderGraphContract.hpp` | `runtime` | `fallback-only` | measured opt-in predecessor satisfied |
| `runtime-scheduler` | `artifact` | `include/vksample/VulkanRendererUtils.hpp` | `runtime` | `fallback-only` | measured opt-in predecessor satisfied |
| `scenario-expectations` | `artifact` | `tests/scenarios/headless_textured_cubes.json` | `scenario` | `fallback-only` | measured opt-in predecessor satisfied |
| `scenario-validator` | `gate` | `tools/run_scenario.py` | `scenario` | `blocked` | measured opt-in predecessor satisfied |
| `activation-invariant-report` | `artifact` | `build/qa/async-activation-invariant-report.json` | `qa-report` | `denied` | measured opt-in predecessor satisfied |
| `transition-checklist` | `artifact` | `docs/render-graph/bootstrap-async-activation-transition-checklist.json` | `qa-report` | `blocked` | measured opt-in predecessor satisfied |
| `checklist:activation-preflight-global-allowed` | `checklist-item` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `generated-doc` | `denied` | true after measured readiness, write approval, and async defaults are proven |
| `checklist:activation-preflight-global-decision` | `checklist-item` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `generated-doc` | `denied` | allowed only after all backend activation rows opt in from measured evidence |
| `checklist:activation-preflight-backend-allowed` | `checklist-item` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `generated-doc` | `denied` | true only for measured backend rows that satisfy every denial reason |
| `checklist:activation-preflight-denial-reasons` | `checklist-item` | `docs/render-graph/bootstrap-async-scheduler-activation-preflight.json` | `generated-doc` | `blocked` | empty only when every readiness blocker is removed by measured data |
| `checklist:backend-matrix-global-allowed` | `checklist-item` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `generated-doc` | `denied` | true only after activation preflight allows all opted-in backend rows |
| `checklist:backend-matrix-effective-mode` | `checklist-item` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `generated-doc` | `fallback-only` | async only for measured opt-in backend rows |
| `checklist:backend-matrix-effective-async` | `checklist-item` | `docs/render-graph/bootstrap-async-backend-activation-matrix.json` | `generated-doc` | `denied` | true only for measured opt-in backend rows |
| `checklist:truth-table-measured-devices` | `checklist-item` | `data/render-graph/async-device-truth-table.json` | `data` | `missing-measurement` | backend-specific rows with identity, driver, topology, GPU timing, CPU timing, and regression window evidence |
| `checklist:timing-sample-fixture` | `checklist-item` | `tests/fixtures/render-graph/async-timing-samples.json` | `data` | `blocked` | authoritative measured sample rows approved for truth-table ingestion |
| `checklist:ingestion-write-guard` | `checklist-item` | `docs/render-graph/bootstrap-async-measurement-ingestion-contract.json` | `generated-doc` | `denied` | accepted only with reviewed measured evidence and explicit truth-table mutation approval |
| `checklist:runtime-header-preflight` | `checklist-item` | `include/vksample/generated/RenderGraphContract.hpp` | `runtime` | `denied` | true only after regenerated activation preflight allows measured opt-in |
| `checklist:runtime-header-effective-async` | `checklist-item` | `include/vksample/generated/RenderGraphContract.hpp` | `runtime` | `fallback-only` | true only for backend rows with measured opt-in |
| `checklist:runtime-scheduler-entry` | `checklist-item` | `include/vksample/VulkanRendererUtils.hpp` | `runtime` | `fallback-only` | computed true only when generated default and activation preflight both allow it |
| `checklist:scenario-plan-activation` | `checklist-item` | `tests/scenarios/headless_textured_cubes.json` | `scenario` | `denied` | true only in measured opt-in scenario expectations |
| `checklist:scenario-backend-effective-async` | `checklist-item` | `tests/scenarios/headless_textured_cubes.json` | `scenario` | `fallback-only` | true only for backend rows whose runtime logs prove measured opt-in |
| `checklist:scenario-validators` | `checklist-item` | `tools/run_scenario.py` | `scenario` | `blocked` | validators accept opt-in only after generated contract fields change coherently |
| `checklist:activation-invariant` | `checklist-item` | `build/qa/async-activation-invariant-report.json` | `qa-report` | `denied` | measured opt-in invariant with matching scenario/doc/runtime evidence |
| `checklist:transition-checklist-quality-gate` | `checklist-item` | `docs/render-graph/bootstrap-async-activation-transition-checklist.json` | `qa-report` | `blocked` | only checklist items backed by regenerated contracts may move toward measured opt-in |

## Edges

| From | To | Relation | Required | Verification |
|---|---|---|---|---|
| `readiness-summary` | `checklist:activation-preflight-global-allowed` | `proves` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight` | `checklist:activation-preflight-global-allowed` | `guards` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `readiness-summary` | `checklist:activation-preflight-global-decision` | `proves` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight` | `checklist:activation-preflight-global-decision` | `guards` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `readiness-summary` | `checklist:activation-preflight-backend-allowed` | `proves` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight` | `checklist:activation-preflight-backend-allowed` | `guards` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `readiness-summary` | `checklist:activation-preflight-denial-reasons` | `proves` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight` | `checklist:activation-preflight-denial-reasons` | `guards` | `True` | `python tools/render_graph/generate_async_scheduler_activation_preflight.py --check` |
| `activation-preflight` | `checklist:backend-matrix-global-allowed` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-plan-adapters` | `checklist:backend-matrix-global-allowed` | `proves` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-activation-matrix` | `checklist:backend-matrix-global-allowed` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `activation-preflight` | `checklist:backend-matrix-effective-mode` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-plan-adapters` | `checklist:backend-matrix-effective-mode` | `proves` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-activation-matrix` | `checklist:backend-matrix-effective-mode` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `activation-preflight` | `checklist:backend-matrix-effective-async` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-plan-adapters` | `checklist:backend-matrix-effective-async` | `proves` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `backend-activation-matrix` | `checklist:backend-matrix-effective-async` | `guards` | `True` | `python tools/render_graph/generate_async_backend_activation_matrix.py --check` |
| `truth-table` | `checklist:truth-table-measured-devices` | `unblocks` | `True` | `python tools/render_graph/generate_async_device_truth_table.py --check` |
| `timing-samples` | `checklist:truth-table-measured-devices` | `unblocks` | `True` | `python tools/render_graph/generate_async_device_truth_table.py --check` |
| `ingestion-contract` | `checklist:truth-table-measured-devices` | `guards` | `True` | `python tools/render_graph/generate_async_device_truth_table.py --check` |
| `timing-samples` | `checklist:timing-sample-fixture` | `unblocks` | `True` | `python tools/render_graph/validate_async_timing_samples.py` |
| `ingestion-contract` | `checklist:timing-sample-fixture` | `guards` | `True` | `python tools/render_graph/validate_async_timing_samples.py` |
| `truth-table` | `checklist:ingestion-write-guard` | `unblocks` | `True` | `python tools/render_graph/generate_async_measurement_ingestion_contract.py --check` |
| `timing-samples` | `checklist:ingestion-write-guard` | `unblocks` | `True` | `python tools/render_graph/generate_async_measurement_ingestion_contract.py --check` |
| `ingestion-contract` | `checklist:ingestion-write-guard` | `guards` | `True` | `python tools/render_graph/generate_async_measurement_ingestion_contract.py --check` |
| `activation-preflight` | `checklist:runtime-header-preflight` | `guards` | `True` | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `runtime-header` | `checklist:runtime-header-preflight` | `regenerates` | `True` | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `backend-activation-matrix` | `checklist:runtime-header-effective-async` | `guards` | `True` | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `runtime-header` | `checklist:runtime-header-effective-async` | `regenerates` | `True` | `python tools/render_graph/generate_runtime_contract_header.py --check` |
| `activation-preflight` | `checklist:runtime-scheduler-entry` | `guards` | `True` | `python -m unittest tools.tests.test_render_graph_contract` |
| `runtime-header` | `checklist:runtime-scheduler-entry` | `regenerates` | `True` | `python -m unittest tools.tests.test_render_graph_contract` |
| `runtime-scheduler` | `checklist:runtime-scheduler-entry` | `guards` | `True` | `python -m unittest tools.tests.test_render_graph_contract` |
| `runtime-header` | `checklist:scenario-plan-activation` | `regenerates` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `runtime-scheduler` | `checklist:scenario-plan-activation` | `guards` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-expectations` | `checklist:scenario-plan-activation` | `proves` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-validator` | `checklist:scenario-plan-activation` | `validates` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `backend-activation-matrix` | `checklist:scenario-backend-effective-async` | `guards` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `runtime-header` | `checklist:scenario-backend-effective-async` | `regenerates` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-expectations` | `checklist:scenario-backend-effective-async` | `proves` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `scenario-validator` | `checklist:scenario-backend-effective-async` | `validates` | `True` | `python tools/run_scenarios.py --suite normal --validate-only` |
| `transition-checklist` | `checklist:scenario-validators` | `guards` | `True` | `python -m unittest tools.tests.test_run_scenario` |
| `scenario-validator` | `checklist:scenario-validators` | `validates` | `True` | `python -m unittest tools.tests.test_run_scenario` |
| `activation-preflight` | `checklist:activation-invariant` | `guards` | `True` | `python tools/render_graph/check_async_activation_invariants.py` |
| `backend-activation-matrix` | `checklist:activation-invariant` | `guards` | `True` | `python tools/render_graph/check_async_activation_invariants.py` |
| `scenario-expectations` | `checklist:activation-invariant` | `proves` | `True` | `python tools/render_graph/check_async_activation_invariants.py` |
| `activation-invariant-report` | `checklist:activation-invariant` | `validates` | `True` | `python tools/render_graph/check_async_activation_invariants.py` |
| `transition-checklist` | `checklist:transition-checklist-quality-gate` | `guards` | `True` | `python tools/render_graph/generate_async_activation_transition_checklist.py --check` |
| `activation-invariant-report` | `checklist:transition-checklist-quality-gate` | `validates` | `True` | `python tools/render_graph/generate_async_activation_transition_checklist.py --check` |
