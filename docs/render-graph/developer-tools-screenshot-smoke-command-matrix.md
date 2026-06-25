# Developer Tools Screenshot Smoke Command Matrix

Generated from `data/render-graph/developer-tools-screenshot-smoke-command-matrix.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Capture modes: `24`
- Command rows: `648`
- Executable rows: `0`
- Blocked rows: `648`
- Runtime behavior changed: `False`

## Capture Modes

| Mode | Category | Severity | Priority | Outputs |
|---|---|---|---|---|
| `color-screenshot` | `image` | `critical` | `critical` | `capture.png` |
| `depth-visualization` | `image` | `major` | `high` | `depth.png` |
| `normal-visualization` | `image` | `major` | `high` | `normals.png` |
| `motion-vector-visualization` | `image` | `major` | `high` | `motion-vectors.png` |
| `roughness-visualization` | `material` | `major` | `medium` | `roughness.png` |
| `metalness-visualization` | `material` | `major` | `medium` | `metalness.png` |
| `albedo-visualization` | `material` | `major` | `high` | `albedo.png` |
| `lighting-only` | `image` | `major` | `medium` | `lighting-only.png` |
| `wireframe-overlay` | `overlay` | `minor` | `medium` | `wireframe-overlay.png` |
| `overdraw-heatmap` | `overlay` | `major` | `medium` | `overdraw-heatmap.png` |
| `gpu-timing-overlay` | `performance` | `critical` | `critical` | `gpu-timing-overlay.png, gpu-timing.json` |
| `cpu-timing-overlay` | `performance` | `major` | `high` | `cpu-timing-overlay.png, cpu-timing.json` |
| `frame-stats-overlay` | `performance` | `major` | `high` | `frame-stats-overlay.png, frame-stats.json` |
| `resource-state-trace` | `trace` | `critical` | `high` | `resource-state-trace.json` |
| `render-graph-dump` | `dump` | `critical` | `high` | `render-graph.json` |
| `pipeline-state-dump` | `dump` | `critical` | `high` | `pipeline-state.json` |
| `descriptor-binding-dump` | `dump` | `critical` | `high` | `descriptor-bindings.json` |
| `gpu-capture-marker-plan` | `trace` | `major` | `medium` | `gpu-capture-marker-plan.json` |
| `shader-variant-dump` | `dump` | `major` | `medium` | `shader-variants.json` |
| `memory-budget-snapshot` | `performance` | `major` | `medium` | `memory-budget.json` |
| `texture-residency-snapshot` | `performance` | `major` | `medium` | `texture-residency.json` |
| `barrier-debug-view` | `trace` | `critical` | `high` | `barrier-debug-view.json` |
| `queue-timeline-view` | `trace` | `major` | `high` | `queue-timeline.json` |
| `material-id-visualization` | `material` | `major` | `medium` | `material-id.png` |

## Backend Summary

| Backend | Rows |
|---|---|
| `dx12` | `216` |
| `vulkan` | `216` |
| `webgpu` | `216` |

## Mode Summary

| Mode | Rows | Executable |
|---|---|---|
| `color-screenshot` | `27` | `0` |
| `depth-visualization` | `27` | `0` |
| `normal-visualization` | `27` | `0` |
| `motion-vector-visualization` | `27` | `0` |
| `roughness-visualization` | `27` | `0` |
| `metalness-visualization` | `27` | `0` |
| `albedo-visualization` | `27` | `0` |
| `lighting-only` | `27` | `0` |
| `wireframe-overlay` | `27` | `0` |
| `overdraw-heatmap` | `27` | `0` |
| `gpu-timing-overlay` | `27` | `0` |
| `cpu-timing-overlay` | `27` | `0` |
| `frame-stats-overlay` | `27` | `0` |
| `resource-state-trace` | `27` | `0` |
| `render-graph-dump` | `27` | `0` |
| `pipeline-state-dump` | `27` | `0` |
| `descriptor-binding-dump` | `27` | `0` |
| `gpu-capture-marker-plan` | `27` | `0` |
| `shader-variant-dump` | `27` | `0` |
| `memory-budget-snapshot` | `27` | `0` |
| `texture-residency-snapshot` | `27` | `0` |
| `barrier-debug-view` | `27` | `0` |
| `queue-timeline-view` | `27` | `0` |
| `material-id-visualization` | `27` | `0` |
