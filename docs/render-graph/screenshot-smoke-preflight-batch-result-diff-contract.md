# Screenshot Smoke Preflight Batch Result Diff Contract

Generated from `data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json`. Do not hand-edit.

- Diff rows: `1`
- Semantic difference rows: `0`
- Accepted difference rows: `0`
- Capture execution rows: `0`
- Renderer artifact write rows: `0`
- Runtime behavior changed: `False`
- Negative fixture rows: `4`
- Negative fixture semantic difference rows: `4`
- Rejected negative fixture rows: `4`
- Semantic key rows: `6`
- Negative fixture coverage rows: `4`

## Semantic Policy

| Semantic Key | Required Negative Fixture |
|---|---|
| `batch` | `` |
| `status` | `` |
| `validationStatus` | `default-smoke-batch-result-validation-status-drift-negative-fixture` |
| `expectedError` | `default-smoke-batch-result-expected-error-drift-negative-fixture` |
| `counts` | `default-smoke-batch-result-counts-drift-negative-fixture` |
| `rows` | `default-smoke-batch-result-rows-drift-negative-fixture` |

| Row | Baseline | Candidate | Semantic Differences | Command |
|---|---|---|---|---|
| `default-smoke-batch-result-self-diff` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `0` | `python tools/render_graph/generate_screenshot_smoke_preflight_batch_result_diff_contract.py --check` |

## Negative Fixtures

| Row | Baseline | Candidate | Semantic Differences | Rejection Reason |
|---|---|---|---|---|
| `default-smoke-batch-result-validation-status-drift-negative-fixture` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result-validation-status-drift.json` | `1` | `semantic-drift-not-accepted` |
| `default-smoke-batch-result-expected-error-drift-negative-fixture` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result-expected-error-drift.json` | `1` | `semantic-drift-not-accepted` |
| `default-smoke-batch-result-counts-drift-negative-fixture` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result-counts-drift.json` | `1` | `semantic-drift-not-accepted` |
| `default-smoke-batch-result-rows-drift-negative-fixture` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result.json` | `data/render-graph/screenshot-smoke-preflight-batch-results/default-smoke-batch-result-rows-drift.json` | `1` | `semantic-drift-not-accepted` |
