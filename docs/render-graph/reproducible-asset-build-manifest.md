# Reproducible Asset Build Manifest

Generated from `data/render-graph/reproducible-asset-build-manifest.json`. Do not hand-edit.

- Source inventory: `docs/render-graph/content-pipeline-foundation-inventory.json`
- Runtime asset loading behavior changed: `False`
- Deterministic tool inputs required: `True`

## Tool Inputs

| Tool input | Tool | Version policy | Deterministic | Runtime ready |
|---|---|---|---|---|
| `gltf-importer` | `asset_tool_gltf_import` | `pinned-semver` | `True` | `False` |
| `mesh-packer` | `asset_tool_mesh_pack` | `pinned-semver` | `True` | `False` |
| `texture-packer` | `asset_tool_texture_pack` | `pinned-semver` | `True` | `False` |
| `material-packer` | `asset_tool_material_pack` | `pinned-semver` | `True` | `False` |
| `animation-packer` | `asset_tool_animation_pack` | `pinned-semver` | `True` | `False` |

## Build Rows

| Build | Source | Derived | Tool input | Output | Runtime ready |
|---|---|---|---|---|---|
| `build-runtime-scene-manifest` | `gltf-scene` | `runtime-scene-manifest` | `gltf-importer` | `build/assets/runtime-scene-manifest.json` | `False` |
| `build-runtime-mesh-buffer` | `mesh-geometry` | `runtime-mesh-buffer` | `mesh-packer` | `build/assets/runtime-mesh-buffer.bin` | `False` |
| `build-runtime-texture-package` | `texture-image` | `runtime-texture-package` | `texture-packer` | `build/assets/runtime-texture-package.ktx2` | `False` |
| `build-runtime-material-package` | `material-description` | `runtime-material-package` | `material-packer` | `build/assets/runtime-material-package.json` | `False` |
| `build-runtime-animation-package` | `animation-clip` | `runtime-animation-package` | `animation-packer` | `build/assets/runtime-animation-package.bin` | `False` |

## Artifact Hash Rows

| Derived | Algorithm | Hash input | Report | Runtime ready |
|---|---|---|---|---|
| `runtime-scene-manifest` | `sha256` | `source-bytes-tool-version-build-options` | `build/asset-reports/runtime-scene-manifest.json` | `False` |
| `runtime-mesh-buffer` | `sha256` | `source-bytes-tool-version-build-options` | `build/asset-reports/runtime-mesh-buffer.json` | `False` |
| `runtime-texture-package` | `sha256` | `source-bytes-tool-version-build-options` | `build/asset-reports/runtime-texture-package.json` | `False` |
| `runtime-material-package` | `sha256` | `source-bytes-tool-version-build-options` | `build/asset-reports/runtime-material-package.json` | `False` |
| `runtime-animation-package` | `sha256` | `source-bytes-tool-version-build-options` | `build/asset-reports/runtime-animation-package.json` | `False` |

## Validation Gates

| Gate | Status | Evidence |
|---|---|---|
| `asset-build-reproducible` | `planned` | Every derived asset category has a deterministic source-to-derived build row. |
| `asset-report-schema` | `planned` | Every derived asset category has an artifact hash row and report output path. |
| `runtime-unchanged` | `pass` | This manifest does not change runtime asset loading behavior. |
