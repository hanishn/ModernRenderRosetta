# Screenshot Smoke Preflight Request Batch Contract

Generated from `data/render-graph/screenshot-smoke-preflight-request-batch-contract.json`. Do not hand-edit.

- Batch rows: `1`
- Request rows referenced: `2`
- Positive batch rows: `0`
- Negative batch rows: `1`
- Executable batch rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

| Row | Path | Validation Status | Expected Error | Command |
|---|---|---|---|---|
| `default-smoke-batch` | `data/render-graph/screenshot-smoke-preflight-request-batches/default-smoke-batch.json` | `fail` | `batch-contained-request-validation-failures` | `python tools/screenshot_smoke.py --preflight-validate --batch data/render-graph/screenshot-smoke-preflight-request-batches/default-smoke-batch.json` |
