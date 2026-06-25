# Asset Build Report Schema Foundation

Generated from `data/render-graph/asset-build-report-schema-foundation.json`. Do not hand-edit.

- Source inventory: `docs/render-graph/content-pipeline-foundation-inventory.json`
- Reproducible build manifest: `docs/render-graph/reproducible-asset-build-manifest.json`
- Runtime asset loading behavior changed: `False`

## Report Fields

| Field | Type | Required | Runtime ready |
|---|---|---|---|
| `assetId` | `string` | `True` | `False` |
| `sourcePath` | `path` | `True` | `False` |
| `derivedPath` | `path` | `True` | `False` |
| `toolInput` | `string` | `True` | `False` |
| `toolVersion` | `string` | `True` | `False` |
| `sourceHash` | `sha256` | `True` | `False` |
| `artifactHash` | `sha256` | `True` | `False` |
| `warnings` | `array-string` | `True` | `False` |

## Report Rows

| Derived | Build row | Report path | Required fields | Runtime ready |
|---|---|---|---|---|
| `runtime-scene-manifest` | `build-runtime-scene-manifest` | `build/asset-reports/runtime-scene-manifest.json` | `assetId, sourcePath, derivedPath, toolInput, toolVersion, sourceHash, artifactHash, warnings` | `False` |
| `runtime-mesh-buffer` | `build-runtime-mesh-buffer` | `build/asset-reports/runtime-mesh-buffer.json` | `assetId, sourcePath, derivedPath, toolInput, toolVersion, sourceHash, artifactHash, warnings` | `False` |
| `runtime-texture-package` | `build-runtime-texture-package` | `build/asset-reports/runtime-texture-package.json` | `assetId, sourcePath, derivedPath, toolInput, toolVersion, sourceHash, artifactHash, warnings` | `False` |
| `runtime-material-package` | `build-runtime-material-package` | `build/asset-reports/runtime-material-package.json` | `assetId, sourcePath, derivedPath, toolInput, toolVersion, sourceHash, artifactHash, warnings` | `False` |
| `runtime-animation-package` | `build-runtime-animation-package` | `build/asset-reports/runtime-animation-package.json` | `assetId, sourcePath, derivedPath, toolInput, toolVersion, sourceHash, artifactHash, warnings` | `False` |

## Backend Report Rows

| Backend | Consumer | Required report rows | Runtime ready |
|---|---|---|---|
| `vulkan` | `asset-report-validator` | `5` | `False` |
| `dx12` | `asset-report-validator` | `5` | `False` |
| `webgpu` | `asset-report-validator` | `5` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `asset-report-schema` | `planned` | Every derived asset category and build row has a report schema row. |
| `asset-build-reproducible` | `planned` | Every report row links to a reproducible build row and artifact hash row. |
| `runtime-unchanged` | `pass` | This schema foundation does not change runtime asset loading behavior. |
