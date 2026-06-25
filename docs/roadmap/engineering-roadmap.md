# Engineering Roadmap View

Generated from phase and feature graph data. Do not hand-edit.

## Feature Dependency Graph

| Feature | Phase | Readiness | Dependencies | Acceptance gates |
|---|---|---|---|---|
| `feature-data-driven-everything` Data-driven everything | 0. Roadmap Contract Foundation | `core` | none | `magic-number-policy-expansion`, `schema-backed-config` |
| `feature-qa-report-presentation-policy-inventory` QA report presentation policy inventory enforcement | 0. Roadmap Contract Foundation | `core` | feature-data-driven-everything | `presentation-policy-inventory-check`, `quality-gate-inventory-family-audit`, `quality-gate-pass` |
| `feature-frame-graph` Dynamic frame graph | 1. Render Graph and Synchronization Core | `core` | feature-data-driven-everything | `frame-graph-validate`, `graph-docs-fresh` |
| `feature-async-compute` Async compute architecture | 1. Render Graph and Synchronization Core | `core` | feature-frame-graph | `async-scheduler-validate`, `measured-default-policy` |
| `feature-bindless-bounded-fallback` Descriptor indexing and bounded fallback | 2. Resource and Binding Architecture | `broad` | feature-async-compute | `binding-schema-validate`, `webgpu-fallback-path` |
| `feature-vrs` Variable rate shading | 7. Image Quality Pipeline | `optional` | feature-frame-graph | `capability-policy`, `visual-correctness-without-vrs` |

## Phase Ownership

- `phase-0`: owners=graphics-developer, tools-engineer; reviewers=nhanish, docs-engineer; qa=qa-lead
- `phase-1`: owners=graphics-developer; reviewers=nhanish, tools-engineer; qa=qa-lead
- `phase-2`: owners=graphics-developer; reviewers=nhanish, tools-engineer; qa=qa-lead
- `phase-3`: owners=graphics-developer, tools-engineer; reviewers=nhanish, docs-engineer; qa=qa-lead
- `phase-4`: owners=graphics-developer; reviewers=nhanish, qa-lead; qa=qa-lead
- `phase-5`: owners=tools-engineer, graphics-developer; reviewers=nhanish, docs-engineer; qa=qa-lead
- `phase-6`: owners=graphics-developer; reviewers=nhanish, qa-lead; qa=qa-lead
- `phase-7`: owners=graphics-developer; reviewers=nhanish, qa-lead; qa=qa-lead
- `phase-8`: owners=nhanish, graphics-developer; reviewers=qa-lead, tools-engineer; qa=qa-lead
- `phase-9`: owners=tools-engineer, graphics-developer; reviewers=nhanish, docs-engineer; qa=qa-lead
- `phase-10`: owners=graphics-developer, qa-lead; reviewers=nhanish, tools-engineer; qa=qa-lead
- `phase-11`: owners=tools-engineer, qa-lead; reviewers=nhanish, graphics-developer; qa=qa-lead
- `phase-12`: owners=docs-engineer, graphics-developer; reviewers=nhanish, qa-lead; qa=qa-lead
- `phase-13`: owners=qa-lead, tools-engineer; reviewers=nhanish, graphics-developer; qa=qa-lead
