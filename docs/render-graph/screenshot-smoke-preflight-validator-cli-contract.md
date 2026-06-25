# Screenshot Smoke Preflight Validator CLI Contract

Generated from `data/render-graph/screenshot-smoke-preflight-validator-cli-contract.json`. Do not hand-edit.

- CLI rows: `4`
- Positive CLI rows: `2`
- Negative CLI rows: `2`
- Executable CLI rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

| Row | Fixture | Validation Status | Expected Error | Command |
|---|---|---|---|---|
| `valid-vulkan-color-smoke-dry-run` | `valid-vulkan-color-smoke` | `pass` | `` | `python tools/screenshot_smoke.py --preflight-validate --fixture valid-vulkan-color-smoke` |
| `valid-webgpu-metadata-dry-run` | `valid-webgpu-metadata-dry-run` | `pass` | `` | `python tools/screenshot_smoke.py --preflight-validate --fixture valid-webgpu-metadata-dry-run` |
| `invalid-backend-dry-run` | `invalid-backend` | `fail` | `backend-not-in-command-matrix` | `python tools/screenshot_smoke.py --preflight-validate --fixture invalid-backend` |
| `unknown-device-without-reason-dry-run` | `unknown-device-without-reason` | `fail` | `unknown-field-requires-reason` | `python tools/screenshot_smoke.py --preflight-validate --fixture unknown-device-without-reason` |
