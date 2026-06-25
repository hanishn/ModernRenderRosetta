# Asset Build Report Instance Contract

Generated from `data/render-graph/asset-build-report-instance-contract.json`. Do not hand-edit.

- Schema foundation: `docs/render-graph/asset-build-report-schema-foundation.json`
- Reproducible build manifest: `docs/render-graph/reproducible-asset-build-manifest.json`
- Asset build report schema: `schemas/render-graph/asset-build-report.schema.json`
- Runtime asset loading behavior changed: `False`

## Sample Reports

| Derived | Build row | Report path | Tool input | Derived path | Runtime ready |
|---|---|---|---|---|---|
| `runtime-scene-manifest` | `build-runtime-scene-manifest` | `build/asset-reports/runtime-scene-manifest.json` | `gltf-importer` | `build/assets/runtime-scene-manifest.json` | `False` |
| `runtime-mesh-buffer` | `build-runtime-mesh-buffer` | `build/asset-reports/runtime-mesh-buffer.json` | `mesh-packer` | `build/assets/runtime-mesh-buffer.bin` | `False` |
| `runtime-texture-package` | `build-runtime-texture-package` | `build/asset-reports/runtime-texture-package.json` | `texture-packer` | `build/assets/runtime-texture-package.ktx2` | `False` |
| `runtime-material-package` | `build-runtime-material-package` | `build/asset-reports/runtime-material-package.json` | `material-packer` | `build/assets/runtime-material-package.json` | `False` |
| `runtime-animation-package` | `build-runtime-animation-package` | `build/asset-reports/runtime-animation-package.json` | `animation-packer` | `build/assets/runtime-animation-package.bin` | `False` |

## Invalid Cases

| Case | Expected error | Status |
|---|---|---|
| `missing-required-field` | missing required field assetId | `pass` |
| `bad-source-hash` | sourceHash must be lowercase sha256 | `pass` |
| `bad-artifact-hash` | artifactHash must be lowercase sha256 | `pass` |
| `unknown-tool-input` | toolInput references unknown tool input | `pass` |
| `wrong-derived-path` | derivedPath must match build outputPath | `pass` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `asset-report-schema` | `planned` | Sample reports validate against the generated report field contract. |
| `asset-build-reproducible` | `planned` | Each sample report links to a reproducible build row and artifact hash row. |
| `runtime-unchanged` | `pass` | This instance contract does not change runtime asset loading behavior. |
