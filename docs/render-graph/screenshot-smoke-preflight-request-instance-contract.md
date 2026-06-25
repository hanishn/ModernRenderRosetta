# Screenshot Smoke Preflight Request Instance Contract

Generated from `data/render-graph/screenshot-smoke-preflight-request-instance-contract.json`. Do not hand-edit.

- Request rows: `2`
- Positive request rows: `1`
- Negative request rows: `1`
- Executable request rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

| Row | Path | Validation Status | Expected Error | Command |
|---|---|---|---|---|
| `valid-vulkan-color-smoke-request` | `data/render-graph/screenshot-smoke-preflight-requests/valid-vulkan-color-smoke.json` | `pass` | `` | `python tools/screenshot_smoke.py --preflight-validate --request data/render-graph/screenshot-smoke-preflight-requests/valid-vulkan-color-smoke.json` |
| `invalid-backend-request` | `data/render-graph/screenshot-smoke-preflight-requests/invalid-backend.json` | `fail` | `backend-not-in-command-matrix` | `python tools/screenshot_smoke.py --preflight-validate --request data/render-graph/screenshot-smoke-preflight-requests/invalid-backend.json` |
