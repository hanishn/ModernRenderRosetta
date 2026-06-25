# Screenshot Smoke Preflight Diff Semantic Policy Summary

Generated from `docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-index.json`. Do not hand-edit.

- Status: `pass`
- Citation: `docs/render-graph/screenshot-smoke-preflight-diff-semantic-policy-summary.json`
- Semantic key rows: `6`
- Required negative coverage rows: `4`
- Linked negative fixture rows: `4`
- Uncovered required rows: `0`
- Hash provenance rows: `3`
- Capture execution rows: `0`
- Renderer artifact write rows: `0`

## Gates

| Gate | Status | Source fields | Reason |
|---|---|---|---|
| `coverageComplete` | `True` | `counts.uncoveredRequiredRows`, `counts.negativeCoverageRequiredRows`, `counts.negativeFixtureCoverageRows` | 4 linked negative fixture row(s) cover 4 required row(s), with 0 uncovered required row(s). |
| `hashProvenanceComplete` | `True` | `counts.hashProvenanceRows`, `hashProvenanceRows` | 3 counted hash provenance row(s) and 3 materialized provenance row(s) are present. |
| `runtimeUnchanged` | `True` | `counts.runtimeBehaviorChanged` | Runtime behavior changed is `False` in the source index. |
| `captureExecutionBlocked` | `True` | `counts.captureExecutionRows` | 0 capture execution row(s) are enabled in the source index. |
| `rendererArtifactWritesBlocked` | `True` | `counts.rendererArtifactWriteRows` | 0 renderer artifact write row(s) are enabled in the source index. |
