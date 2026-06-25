# Bootstrap Async Readiness Summary

Generated from async render-graph contracts and fixtures. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Status: `blocked_for_async_enablement`

## Gates

| Gate | Status | Reason |
|---|---|---|
| `schedulerFallback` | `pass` | Async scheduler default remains fallback and backend adapters execute on graphics. |
| `truthTableEvidence` | `pass` | No measured device rows exist, so async defaults are blocked. |
| `identityCapture` | `pass` | Device identity capture remains dry-run with no output rows. |
| `timingCapture` | `pass` | Timing capture remains dry-run with no measurement or output rows. |
| `timingSamples` | `pass` | Timing sample fixture rows exist for all backends but are not output-ready. |
| `exportContract` | `pass` | Runtime writes, measurement execution, truth-table writes, and async defaults are disabled. |
| `manifestFixture` | `pass` | Manifest fixture is dry-run and not output-ready. |
| `measurementIngestion` | `pass` | Measurement ingestion is dry-run with no accepted rows or truth-table patch output. |
| `ingestionArtifactManifest` | `pass` | Ingestion artifact manifest shares one source truth-table hash and denies truth-table mutation. |
| `writeGuard` | `pass` | Generated write guard denies all backend write requests. |

## Backend Rows

| Backend | Mode | Queue | Measured devices | Identity row | Timing measurement | Timing row | Sample output | Manifest output | Ingestion manifest | Manifest artifacts | Manifest mutation | Write guard | Async default |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `dx12` | `fallback` | `graphics` | 0 | False | False | False | False | False | True | 2 | False | False | False |
| `vulkan` | `fallback` | `graphics` | 0 | False | False | False | False | False | True | 2 | False | False | False |
| `webgpu` | `fallback` | `graphics` | 0 | False | False | False | False | False | True | 2 | False | False | False |

## Sources

- `docs/render-graph/bootstrap-async-measured-defaults.json`
- `docs/render-graph/bootstrap-async-backend-plan-adapters.json`
- `docs/render-graph/bootstrap-async-device-truth-table.json`
- `docs/render-graph/bootstrap-async-device-identity-capture.json`
- `docs/render-graph/bootstrap-async-timing-evidence-capture.json`
- `docs/render-graph/bootstrap-async-measurement-ingestion-contract.json`
- `build/async-measurement-ingestion/artifact-manifest.json`
- `tests/fixtures/render-graph/async-timing-samples.json`
- `data/render-graph/async-timing-sample-export-contract.json`
- `tests/fixtures/render-graph/async-timing-sample-manifest.json`
