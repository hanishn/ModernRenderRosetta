# Bootstrap Resource State Trace

Generated from `data/render-graph` and `docs/render-graph/bootstrap-state-trace.json`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Initial state: `undefined`
- Event count: 8

## Events

| Seq | Pass | Queue | Resource | Access | Before | After | Transition | Fallback |
|---|---|---|---|---|---|---|---|---|
| 0 | `scene-depth-prepass` | `graphics` | `depth` | `write` | `undefined` | `depth-write` | yes | none |
| 1 | `scene-color-pass` | `graphics` | `depth` | `read` | `depth-write` | `depth-read` | yes | none |
| 2 | `scene-color-pass` | `graphics` | `scene-color` | `write` | `undefined` | `color-attachment` | yes | none |
| 3 | `stats-prepare` | `compute` | `scene-color` | `read` | `color-attachment` | `sampled` | yes | `graphics` |
| 4 | `stats-prepare` | `compute` | `stats-buffer` | `write` | `undefined` | `storage-write` | yes | `graphics` |
| 5 | `present-composite` | `graphics` | `scene-color` | `read` | `sampled` | `sampled` | no | none |
| 6 | `present-composite` | `graphics` | `stats-buffer` | `read` | `storage-write` | `storage-read` | yes | none |
| 7 | `present-composite` | `graphics` | `swapchain-color` | `write` | `undefined` | `present-write` | yes | none |

## Final States

| Resource | State |
|---|---|
| `swapchain-color` | `present-write` |
| `scene-color` | `sampled` |
| `depth` | `depth-read` |
| `stats-buffer` | `storage-read` |
