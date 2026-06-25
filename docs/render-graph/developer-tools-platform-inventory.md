# Developer Tools Platform Inventory

Generated from `data/render-graph/developer-tools-platform-inventory.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Tool runtime behavior changed: `False`
- Data-driven tool definitions required: `True`
- Schema-backed workflows required: `True`
- Repro commands required: `True`
- Screenshot smoke required: `True`

## Tools

| Tool | Category | Gate | Human tweakable | Runtime ready |
|---|---|---|---|---|
| `schema-validator` | `schema` | `tool-schema-validate` | `True` | `False` |
| `scenario-runner` | `repro` | `tool-schema-validate` | `True` | `False` |
| `quality-gate` | `orchestration` | `tool-schema-validate` | `True` | `False` |
| `screenshot-smoke` | `screenshot` | `tool-screenshot-smoke` | `True` | `False` |
| `artifact-manifest` | `artifact` | `tool-schema-validate` | `True` | `False` |

## Workflows

| Workflow | Category | Repro required | Screenshot smoke | Runtime ready |
|---|---|---|---|---|
| `agent-sprint-audit` | `agent-audit` | `True` | `False` | `False` |
| `local-dev-loop` | `local-dev` | `True` | `False` | `False` |
| `cross-backend-parity-loop` | `backend-parity` | `True` | `False` | `False` |
| `screenshot-inspection-loop` | `visual-inspection` | `True` | `True` | `False` |

## Artifacts

| Artifact | Path | Schema backed | Human review | Runtime authoritative |
|---|---|---|---|---|
| `tool-source-data` | `data/render-graph/developer-tools-platform-inventory.json` | `True` | `True` | `False` |
| `tool-source-schema` | `schemas/render-graph/developer-tools-platform-inventory-source.schema.json` | `True` | `True` | `False` |
| `tool-output-schema` | `schemas/render-graph/developer-tools-platform-inventory.schema.json` | `True` | `True` | `False` |
| `tool-generated-json` | `docs/render-graph/developer-tools-platform-inventory.json` | `True` | `True` | `False` |
| `tool-generated-markdown` | `docs/render-graph/developer-tools-platform-inventory.md` | `True` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Screenshot policy | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `tool-contract-evidence` | `capture-smoke-from-configured-scenarios` | `False` |
| `dx12` | `architecture-parity-validator` | `tool-contract-evidence` | `capture-smoke-from-configured-scenarios` | `False` |
| `webgpu` | `product-baseline` | `tool-contract-evidence` | `capture-smoke-from-configured-scenarios` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `tool-schema-validate` | `planned` | Initial developer tools platform inventory is represented as schema-backed data for review before runtime/tool behavior changes. |
| `tool-screenshot-smoke` | `planned` | Screenshot smoke is captured as a required workflow contract but no screenshot runtime implementation is claimed in this slice. |
| `runtime-unchanged` | `pass` | This inventory foundation does not change runtime or developer-tool execution behavior. |
