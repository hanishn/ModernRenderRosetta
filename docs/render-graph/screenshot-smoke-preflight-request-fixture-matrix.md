# Screenshot Smoke Preflight Request Fixture Matrix

Generated from `data/render-graph/screenshot-smoke-preflight-request-fixture-matrix.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Fixture rows: `12`
- Positive fixture rows: `4`
- Negative fixture rows: `8`
- Executable fixture rows: `0`
- Artifact write rows enabled: `0`
- Runtime behavior changed: `False`

## Fixtures

| Fixture | Kind | Backend | Viewport | Scenario | Mode | Expected Error | Executable |
|---|---|---|---|---|---|---|---|
| `valid-vulkan-color-smoke` | `positive` | `vulkan` | `desktop-1080p` | `triangle-baseline` | `color-screenshot` | `` | `False` |
| `valid-webgpu-metadata-dry-run` | `positive` | `webgpu` | `browser-720p` | `triangle-baseline` | `metadata-only` | `` | `False` |
| `valid-dx12-timing-preflight` | `positive` | `dx12` | `desktop-1080p` | `stats-overlay` | `timing-metadata` | `` | `False` |
| `valid-unknown-device-with-reason` | `positive` | `vulkan` | `desktop-720p` | `triangle-baseline` | `metadata-only` | `` | `False` |
| `invalid-backend` | `negative` | `metal` | `desktop-1080p` | `triangle-baseline` | `color-screenshot` | `backend-not-in-command-matrix` | `False` |
| `invalid-mode` | `negative` | `vulkan` | `desktop-1080p` | `triangle-baseline` | `shader-toy-experiment` | `mode-not-in-command-matrix` | `False` |
| `invalid-viewport` | `negative` | `webgpu` | `cinema-8k` | `triangle-baseline` | `metadata-only` | `viewport-not-in-artifact-manifest` | `False` |
| `invalid-scenario` | `negative` | `dx12` | `desktop-1080p` | `path-traced-showpiece` | `timing-metadata` | `scenario-not-in-artifact-manifest` | `False` |
| `unknown-device-without-reason` | `negative` | `vulkan` | `desktop-720p` | `triangle-baseline` | `metadata-only` | `unknown-field-requires-reason` | `False` |
| `invalid-output-root` | `negative` | `vulkan` | `desktop-1080p` | `triangle-baseline` | `color-screenshot` | `output-root-outside-build-tree` | `False` |
| `missing-expected-artifacts` | `negative` | `webgpu` | `browser-720p` | `triangle-baseline` | `metadata-only` | `expected-artifacts-empty` | `False` |
| `invalid-timeout-policy` | `negative` | `dx12` | `desktop-1080p` | `stats-overlay` | `timing-metadata` | `capture-timeout-not-data-defined` | `False` |
