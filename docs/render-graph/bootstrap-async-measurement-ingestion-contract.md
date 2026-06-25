# Bootstrap Async Measurement Ingestion Contract

Generated from `data/render-graph/async-measurement-ingestion-contract.json`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source contract: `data/render-graph/async-measurement-ingestion-contract.json`
- Runtime writes enabled: `False`
- Writes truth-table rows: `False`
- Ingestion-ready rows: `0`
- Accepted measurement rows: `0`
- Truth-table patch-ready rows: `0`
- Async default allowed: `False`

## Future Paths

- Staged measurement root: `build/async-measurement-ingestion`
- Candidate truth-table patch: `build/async-measurement-ingestion/truth-table-patch.json`
- Ingestion report: `build/async-measurement-ingestion/ingestion-report.json`

## Validation Gates

- `manifest-schema-valid`
- `sample-schema-valid`
- `backend-coverage-valid`
- `device-identity-valid`
- `driver-version-valid`
- `queue-family-topology-valid`
- `gpu-timing-valid`
- `cpu-timing-valid`
- `regression-window-valid`
- `async-default-denied`
- `truth-table-write-denied`

## Backend Rows

| Backend | Manifest sample | Timing sample | Truth table required | Ingestion ready | Rows accepted | Patch ready | Async default |
|---|---|---|---|---|---|---|---|
| `dx12` | `True` | `True` | `True` | `False` | `False` | `False` | `False` |
| `vulkan` | `True` | `True` | `True` | `False` | `False` | `False` | `False` |
| `webgpu` | `True` | `True` | `True` | `False` | `False` | `False` | `False` |
