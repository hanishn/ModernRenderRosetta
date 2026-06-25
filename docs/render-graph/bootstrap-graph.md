# Bootstrap Render Graph

Generated from `data/render-graph`. Do not hand-edit.

Architecture contract sample for explicit pass/resource dependencies before renderer behavior changes.

## Queues

| Queue | Kind | Fallback |
|---|---|---|
| `graphics` | `graphics` | none |
| `compute` | `compute` | `graphics` |

## Resources

| Resource | Kind | Format | Lifetime |
|---|---|---|---|
| `swapchain-color` | `texture` | `swapchain` | `external` |
| `scene-color` | `texture` | `rgba16f` | `graph` |
| `depth` | `texture` | `depth24-stencil8` | `graph` |
| `stats-buffer` | `buffer` | `structured-stats` | `graph` |

## Passes

| Pass | Queue | Reads | Writes | Dependencies | Gates |
|---|---|---|---|---|---|
| `scene-depth-prepass` Scene depth prepass | `graphics` | none | `depth:depth-write` | none | `render-graph-validate`, `resource-state-trace` |
| `scene-color-pass` Scene color pass | `graphics` | `depth:depth-read` | `scene-color:color-attachment` | `scene-depth-prepass` | `render-graph-validate`, `resource-state-trace`, `frame-graph-validate`, `dual-path-parity` |
| `stats-prepare` Stats prepare | `compute` | `scene-color:sampled` | `stats-buffer:storage-write` | `scene-color-pass` | `async-eligibility-declared`, `single-queue-fallback` |
| `present-composite` Present composite | `graphics` | `scene-color:sampled`, `stats-buffer:storage-read` | `swapchain-color:present-write` | `stats-prepare` | `present-path-validated`, `webgpu-parity` |

## Backend Mapping

| Backend | Status | Notes |
|---|---|---|
| `vulkan` | `supported` | Maps to synchronization2 barriers, dynamic rendering scopes, queue submissions, and timeline-style ordering. |
| `dx12` | `supported` | Maps to resource states, command queues, fences, and render target/depth scopes. |
| `webgpu` | `supported` | Maps to command encoders, render/compute passes, texture usages, and queue-constrained fallback. |
