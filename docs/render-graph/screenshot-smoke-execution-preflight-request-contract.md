# Screenshot Smoke Execution Preflight Request Contract

Generated from `data/render-graph/screenshot-smoke-execution-preflight-request-contract.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Request field rows: `16`
- Allow-unknown rows: `3`
- Executable preflight rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

## Request Fields

| Field | Category | Unknown Allowed | Executable | Severity | Priority |
|---|---|---|---|---|---|
| `backend` | `selection` | `False` | `False` | `blocker` | `critical` |
| `viewport` | `selection` | `False` | `False` | `major` | `high` |
| `scenario` | `selection` | `False` | `False` | `major` | `high` |
| `mode` | `selection` | `False` | `False` | `major` | `high` |
| `outputRoot` | `artifact-path` | `False` | `False` | `critical` | `high` |
| `metadataPath` | `artifact-path` | `False` | `False` | `critical` | `high` |
| `logPath` | `artifact-path` | `False` | `False` | `major` | `high` |
| `reproCommandPath` | `artifact-path` | `False` | `False` | `critical` | `high` |
| `hashPath` | `artifact-path` | `False` | `False` | `critical` | `high` |
| `deviceIdentity` | `environment` | `True` | `False` | `critical` | `high` |
| `driverIdentity` | `environment` | `True` | `False` | `critical` | `high` |
| `runtimeVersion` | `environment` | `True` | `False` | `major` | `high` |
| `expectedArtifacts` | `artifact-contract` | `False` | `False` | `blocker` | `critical` |
| `failurePolicy` | `validation` | `False` | `False` | `critical` | `critical` |
| `captureTimeout` | `validation` | `False` | `False` | `major` | `high` |
| `validationCommand` | `validation` | `False` | `False` | `critical` | `critical` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `tool-schema-validate` | `pass` | Preflight request fields are schema-backed and generated from data. |
| `tool-screenshot-smoke` | `blocked` | Screenshot smoke execution remains blocked until a future runner consumes validated preflight requests. |
| `runtime-unchanged` | `pass` | This contract does not change renderer runtime, screenshot runtime, or artifact write behavior. |
| `execution-preflight` | `blocked` | Preflight requests are defined for validation only and cannot trigger capture execution in this slice. |
