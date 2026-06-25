# Bootstrap Async Measured Defaults

Generated from `data/render-graph/async-measured-defaults.json` and the generated async capability policy. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source defaults: `data/render-graph/async-measured-defaults.json`
- Source capability policy: `docs/render-graph/bootstrap-async-capability-policy.json`
- Default mode: `fallback`
- Async enabled by default: `False`
- Regression window: `future-ci-matrix`

## Evidence Required

| Evidence | Required |
|---|---|
| Device truth table | `True` |
| GPU timing | `True` |
| CPU timing | `True` |

## Backend Defaults

| Backend | Async capability | Measured default | Mode | Async default |
|---|---|---|---|---|
| `vulkan` | `device-dependent` | `fallback-until-device-truth-table-passes` | `fallback` | `False` |
| `dx12` | `device-dependent` | `fallback-until-device-truth-table-passes` | `fallback` | `False` |
| `webgpu` | `fallback-only` | `fallback-required` | `fallback` | `False` |

## Candidate Defaults

| Pass | Queue | Fallback | Mode | Async default | Reason |
|---|---|---|---|---|---|
| `stats-prepare` | `compute` | `graphics` | `fallback` | `False` | Stats preparation remains an async architecture candidate, not a default async runtime path, until measured evidence exists. |
