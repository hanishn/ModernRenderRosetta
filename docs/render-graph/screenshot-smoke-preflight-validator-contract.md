# Screenshot Smoke Preflight Validator Contract

Generated from `data/render-graph/screenshot-smoke-preflight-validator-contract.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Validation rule rows: `8`
- Validator result rows: `12`
- Pass result rows: `4`
- Fail result rows: `8`
- Executable validator rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

## Validation Rules

| Rule | Expected Error | Severity | Priority | Executable |
|---|---|---|---|---|
| `backend-in-command-matrix` | `backend-not-in-command-matrix` | `blocker` | `critical` | `False` |
| `mode-in-command-matrix` | `mode-not-in-command-matrix` | `major` | `high` | `False` |
| `viewport-in-artifact-manifest` | `viewport-not-in-artifact-manifest` | `major` | `high` | `False` |
| `scenario-in-artifact-manifest` | `scenario-not-in-artifact-manifest` | `major` | `high` | `False` |
| `unknown-field-has-reason` | `unknown-field-requires-reason` | `critical` | `high` | `False` |
| `output-root-under-build` | `output-root-outside-build-tree` | `critical` | `high` | `False` |
| `expected-artifacts-non-empty` | `expected-artifacts-empty` | `blocker` | `critical` | `False` |
| `capture-timeout-data-defined` | `capture-timeout-not-data-defined` | `major` | `high` | `False` |

## Fixture Results

| Fixture | Expected Status | Expected Error | Executable |
|---|---|---|---|
| `valid-vulkan-color-smoke` | `pass` | `` | `False` |
| `valid-webgpu-metadata-dry-run` | `pass` | `` | `False` |
| `valid-dx12-timing-preflight` | `pass` | `` | `False` |
| `valid-unknown-device-with-reason` | `pass` | `` | `False` |
| `invalid-backend` | `fail` | `backend-not-in-command-matrix` | `False` |
| `invalid-mode` | `fail` | `mode-not-in-command-matrix` | `False` |
| `invalid-viewport` | `fail` | `viewport-not-in-artifact-manifest` | `False` |
| `invalid-scenario` | `fail` | `scenario-not-in-artifact-manifest` | `False` |
| `unknown-device-without-reason` | `fail` | `unknown-field-requires-reason` | `False` |
| `invalid-output-root` | `fail` | `output-root-outside-build-tree` | `False` |
| `missing-expected-artifacts` | `fail` | `expected-artifacts-empty` | `False` |
| `invalid-timeout-policy` | `fail` | `capture-timeout-not-data-defined` | `False` |
