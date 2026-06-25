# Screenshot Smoke Preflight Diff Semantic Policy Index

Generated from `docs/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json`. Do not hand-edit.

- Semantic key rows: `6`
- Required negative coverage rows: `4`
- Linked negative fixture rows: `4`
- Uncovered required rows: `0`
- Runtime behavior changed: `False`
- Capture execution rows: `0`
- Renderer artifact write rows: `0`
- Source contract id: `phase-9-screenshot-smoke-preflight-batch-result-diff-contract`
- Source data contract: `data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json`
- Source generated contract sha256: `b4a64f4f6a7bcd2368cd00625ae445266bb32de83e5742703cecefd20de18e59`
- Source data contract sha256: `942d9db1a6875c7d808767ad65df86ea5a6bb41c48daf8921c60479cd7b8af16`
- Source artifact manifest sha256: `55ccafd5b83c60a30b795554912a4f08d5289f792f07d5350253c36dfc92d5c1`
- Source diff rows: `1`
- Source negative fixture rows: `4`

## Hash Provenance

| Hash Field | Input | Purpose | Drift Risk | Owning Gate |
|---|---|---|---|---|
| `sourceContractSha256` | `docs/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json` | Protects the generated diff contract consumed by the compact semantic policy index. | Count-preserving generated diff contract edits can change policy meaning without changing summary totals. | `screenshotSmokePreflightDiffSemanticPolicyIndex` |
| `sourceDataContractSha256` | `data/render-graph/screenshot-smoke-preflight-batch-result-diff-contract.json` | Protects the human-authored source contract used to generate the screenshot smoke diff contract. | Source policy edits can alter semantic ownership or fixture requirements before generated counts change. | `screenshotSmokePreflightBatchResultDiffContract` |
| `sourceArtifactManifestSha256` | `docs/render-graph/screenshot-smoke-preflight-batch-result-artifact-manifest.json` | Protects the artifact manifest that identifies persisted preflight batch result evidence. | Artifact manifest drift can retarget evidence paths while preserving semantic policy row counts. | `screenshotSmokePreflightBatchResultArtifactManifest` |

| Key | Owner | Requires Negative Coverage | Negative Fixture | Rationale |
|---|---|---|---|---|
| `batch` | `qa` | `False` | `` | Batch identity anchors preflight results to the request batch being validated. |
| `status` | `qa` | `False` | `` | Overall command status determines whether dry-run evidence can be trusted as a pass or blocked result. |
| `validationStatus` | `qa` | `True` | `default-smoke-batch-result-validation-status-drift-negative-fixture` | Validation status records whether preflight request validation passed or intentionally failed. |
| `expectedError` | `qa` | `True` | `default-smoke-batch-result-expected-error-drift-negative-fixture` | Expected error text explains intentional negative dry-run outcomes. |
| `counts` | `qa` | `True` | `default-smoke-batch-result-counts-drift-negative-fixture` | Counts summarize passed and failed preflight request rows. |
| `rows` | `qa` | `True` | `default-smoke-batch-result-rows-drift-negative-fixture` | Rows preserve each request-level validation outcome in the batch. |
