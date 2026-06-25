# Bootstrap Queue Schedule

Generated from `data/render-graph`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source: `data/render-graph/bootstrap-graph.json`
- Async requires explicit queue: `True`
- Fallback required for compute: `True`
- WebGPU may collapse to fallback: `True`

## Entries

| Slot | Pass | Queue | Kind | Dependencies | Async | Fallback | Gates |
|---|---|---|---|---|---|---|---|
| 0 | `scene-depth-prepass` | `graphics` | `graphics` | none | no | none | `render-graph-validate`, `resource-state-trace` |
| 1 | `scene-color-pass` | `graphics` | `graphics` | `scene-depth-prepass` | no | none | `render-graph-validate`, `resource-state-trace`, `frame-graph-validate`, `dual-path-parity` |
| 2 | `stats-prepare` | `compute` | `compute` | `scene-color-pass` | yes | `graphics` | `async-eligibility-declared`, `single-queue-fallback` |
| 3 | `present-composite` | `graphics` | `graphics` | `stats-prepare` | no | none | `present-path-validated`, `webgpu-parity` |
