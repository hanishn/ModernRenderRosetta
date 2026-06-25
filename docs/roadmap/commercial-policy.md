# Commercial Feature Policy

Generated from `data/roadmap/policy.json`. Do not hand-edit.

## Hard Rules

- Repo roadmap data is canonical; Clairvoyance tracking is pointer/status only.
- WebGPU parity-first gates the main commercial roadmap.
- No R&D-only features in normal roadmap phases.
- Every user-facing or human-tweakable value that can be data-driven must be data-driven.
- No hardcoded user-facing/tweakable magic numbers or strings in code.
- Generated docs must be committed and freshness-checked.
- Cross-API mappings fail validation unless explicit or strictly marked unsupported.

## Readiness Tiers

- `core`
- `broad`
- `optional`
- `experimental`
- `rejected`

## Rejected Features

### Ray Tracing

- ID: `ray-tracing`
- Readiness: `rejected`
- Reason: Not commercially interesting for this broad WebGPU-first roadmap.
- Review policy: `volatile-trigger`
- Review trigger: Revisit only if WebGPU and broadly adopted commercial hardware support materially change.

### Mesh Shaders

- ID: `mesh-shaders`
- Readiness: `rejected`
- Reason: Not broad enough across the WebGPU-first shipping path.
- Review policy: `volatile-trigger`
- Review trigger: Revisit only if WebGPU and broadly adopted commercial hardware support materially change.

### Metal Backend

- ID: `metal-backend`
- Readiness: `rejected`
- Reason: Out of scope unless a future commercial requirement justifies another backend column.
- Review policy: `commercial-requirement-only`
- Review trigger: Reopen only for a concrete product/platform requirement.

### MoltenVK

- ID: `moltenvk`
- Readiness: `rejected`
- Reason: Out of scope unless a future commercial requirement justifies Vulkan translation on Apple platforms.
- Review policy: `commercial-requirement-only`
- Review trigger: Reopen only for a concrete product/platform requirement.

## Platform Tiers

- `tier-1` `windows-native`: Vulkan, DX12
- `tier-1` `macos-native`: WebGPU
- `tier-1` `browser`: WebGPU
- `tier-2` `ios`: WebGPU
