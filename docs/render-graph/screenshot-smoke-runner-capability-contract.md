# Screenshot Smoke Runner Capability Contract

Generated from `data/render-graph/screenshot-smoke-runner-capability-contract.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Capability rows: `12`
- Implemented execution capabilities: `0`
- Executable rows: `0`
- Artifact write capabilities enabled: `0`
- Runtime behavior changed: `False`

## Capabilities

| Capability | Category | Implemented | Executable | Severity | Priority |
|---|---|---|---|---|---|
| `capture-execution` | `execution` | `False` | `False` | `blocker` | `critical` |
| `backend-selection` | `selection` | `False` | `False` | `critical` | `high` |
| `viewport-selection` | `selection` | `False` | `False` | `major` | `high` |
| `scenario-selection` | `selection` | `False` | `False` | `major` | `high` |
| `mode-selection` | `selection` | `False` | `False` | `major` | `high` |
| `artifact-hash` | `artifact` | `False` | `False` | `critical` | `high` |
| `metadata-write` | `artifact` | `False` | `False` | `critical` | `high` |
| `log-write` | `artifact` | `False` | `False` | `major` | `high` |
| `output-path-resolution` | `artifact` | `False` | `False` | `major` | `high` |
| `runner-config-validation` | `validation` | `False` | `False` | `critical` | `critical` |
| `non-executing-dry-run` | `preview` | `True` | `False` | `info` | `high` |
| `failure-reporting` | `validation` | `False` | `False` | `critical` | `high` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `tool-schema-validate` | `pass` | Runner capability definitions are schema-backed and generated from data. |
| `tool-screenshot-smoke` | `blocked` | Screenshot smoke runner execution remains blocked until capture and artifact write capabilities are implemented. |
| `runtime-unchanged` | `pass` | This contract does not change renderer runtime, screenshot runtime, or artifact write behavior. |
| `capture-execution` | `blocked` | Capture execution requires a future explicit gate and real artifact validation. |
