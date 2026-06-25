# Render Graph Contract

Generated from `data/render-graph`. Do not hand-edit.

## Contract Rules

- Graphs declare queues, resources, passes, dependencies, and backend mappings in data.
- Every pass writes at least one resource and declares acceptance gates.
- Pass dependencies must be acyclic and must reference exported passes.
- Resource accesses must reference declared resources and known usage modes.
- Compute queues must declare a fallback when broad WebGPU or hardware support may collapse execution to graphics.
- Vulkan, DX12, and WebGPU mappings are required for every graph.

## Graphs

| Graph | Passes | Resources | Queues | Source |
|---|---|---|---|---|
| `bootstrap-render-graph` Bootstrap Render Graph | 4 | 4 | 2 | `data/render-graph/bootstrap-graph.json` |
