# Bootstrap Frame Graph Parity Inventory

Generated from `data/render-graph`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Mapping count: 1

## Runtime Mappings

| Frame graph pass | Render graph pass | Required gates | Gate coverage | Render graph gates |
|---|---|---|---|---|
| `scene-color-depth` | `scene-color-pass` | `dual-path-parity`, `frame-graph-validate` | `dual-path-parity`=yes, `frame-graph-validate`=yes | `render-graph-validate`, `resource-state-trace`, `frame-graph-validate`, `dual-path-parity` |

## Phase 1 Gate Inventory

- `frame-graph-validate`: mapped runtime frame graph passes must be declared in graph data.
- `graph-docs-fresh`: this parity inventory is generated and checked by the quality gate.
- `dual-path-parity`: mapped render graph passes must explicitly carry the parity gate.
