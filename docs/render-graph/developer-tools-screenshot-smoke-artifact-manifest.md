# Developer Tools Screenshot Smoke Artifact Manifest

Generated from `data/render-graph/developer-tools-screenshot-smoke-artifact-manifest.json`. Do not hand-edit.

- Roadmap phase: `phase-9-developer-tools-platform`
- Screenshot runtime behavior changed: `False`
- Data-driven capture definitions required: `True`
- Metadata required: `True`
- Repro commands required: `True`
- Backend viewport matrix required: `True`
- Subjective quality claims allowed: `False`

## Capture Artifacts

| Artifact | Path pattern | Metadata field | Schema backed | Runtime authoritative |
|---|---|---|---|---|
| `scenario-id` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/scenario-id.txt` | `scenarioId` | `True` | `False` |
| `backend` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/backend.txt` | `backend` | `True` | `False` |
| `viewport` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/viewport.txt` | `viewport` | `True` | `False` |
| `capture-path` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/capture.png` | `capturePath` | `True` | `False` |
| `metadata-path` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/metadata.json` | `metadataPath` | `True` | `False` |
| `repro-command` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/repro-command.txt` | `reproCommand` | `True` | `False` |
| `hash` | `build/screenshot-smoke/{backend}/{viewport}/{scenario}/hash.txt` | `hash` | `True` | `False` |

## Metadata

| Field | Type | Required | Freshness critical |
|---|---|---|---|
| `timestamp` | `iso-8601` | `True` | `True` |
| `scenarioId` | `string` | `True` | `True` |
| `backend` | `enum` | `True` | `True` |
| `viewport` | `enum` | `True` | `True` |
| `capturePath` | `path` | `True` | `True` |
| `metadataPath` | `path` | `True` | `True` |
| `reproCommand` | `command` | `True` | `True` |
| `hash` | `sha256` | `True` | `True` |
| `driverIdentity` | `string` | `True` | `True` |

## Viewports

| Viewport | Size | Role | Human tweakable |
|---|---|---|---|
| `desktop-1080p` | `1920x1080` | `desktop-baseline` | `True` |
| `mobile-portrait` | `390x844` | `browser-mobile-baseline` | `True` |
| `wide-desktop` | `2560x1440` | `wide-desktop-baseline` | `True` |

## Backends

| Backend | Role | Output | Runtime ready |
|---|---|---|---|
| `vulkan` | `reference` | `screenshot-smoke-artifact` | `False` |
| `dx12` | `architecture-parity-validator` | `screenshot-smoke-artifact` | `False` |
| `webgpu` | `product-baseline` | `screenshot-smoke-artifact` | `False` |

## Scenarios

| Scenario | Category | Runtime ready | Repro template |
|---|---|---|---|
| `visible-textured-cubes-smoke` | `visual-smoke` | `False` | `python tools/run_scenarios.py --scenario visible-textured-cubes-smoke --backend {backend} --viewport {viewport} --capture-screenshot` |
| `visible-swapchain-recreate-stress` | `stability-smoke` | `False` | `python tools/run_scenarios.py --scenario visible-swapchain-recreate-stress --backend {backend} --viewport {viewport} --capture-screenshot` |
| `windowed-interactive-controls` | `interaction-smoke` | `False` | `python tools/run_scenarios.py --scenario windowed-interactive-controls --backend {backend} --viewport {viewport} --capture-screenshot` |

## Freshness

| Check | Failure mode | Evidence |
|---|---|---|
| `source-data-hash` | `fail` | Capture metadata must record the hash of the scenario source definition. |
| `tool-version-hash` | `fail` | Capture metadata must record the hash or version of the screenshot smoke tool. |
| `driver-identity` | `fail` | Capture metadata must record device and driver identity because drivers lie. |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `tool-schema-validate` | `planned` | Screenshot smoke artifacts are represented as schema-backed source data and generated docs. |
| `tool-screenshot-smoke` | `planned` | Screenshot smoke is defined as an artifact manifest contract; no capture runtime is claimed. |
| `runtime-unchanged` | `pass` | This manifest does not change renderer, scenario, or screenshot runtime behavior. |
