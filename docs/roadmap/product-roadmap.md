# Product Roadmap View

Generated from `data/roadmap`. Do not hand-edit.

## Product Position

- Renderer identity: `hybrid-production-first`
- Shipping baseline: `shipping-product-baseline`
- Architecture validator: `production-parity-validator`

## Commercial Guardrails

- Repo roadmap data is canonical; Clairvoyance tracking is pointer/status only.
- WebGPU parity-first gates the main commercial roadmap.
- No R&D-only features in normal roadmap phases.
- Every user-facing or human-tweakable value that can be data-driven must be data-driven.
- No hardcoded user-facing/tweakable magic numbers or strings in code.
- Generated docs must be committed and freshness-checked.
- Cross-API mappings fail validation unless explicit or strictly marked unsupported.

## Platform Targets

- `tier-1` `windows-native`: Vulkan, DX12
- `tier-1` `macos-native`: WebGPU
- `tier-1` `browser`: WebGPU
- `tier-2` `ios`: WebGPU

## Phase Outcomes

### 0. Roadmap Contract Foundation

Establish canonical repo-local roadmap data, generated docs, validation, quality gate integration, and agent-readable workflow policy.

- Readiness: `core`
- Milestones: 2

### 1. Render Graph and Synchronization Core

Build a strict dynamic frame graph, queue model, barrier model, async compute scheduler, dual-path parity gates, and generated graph documentation.

- Readiness: `core`
- Milestones: 2

### 2. Resource and Binding Architecture

Buffers, textures, memory allocation, uploads, resource lifetime, descriptors/bind groups, bindless-style paths, and WebGPU-compatible fallback.

- Readiness: `core`
- Milestones: 1

### 3. Pipeline and Shader Architecture

Data-driven pipeline descriptions, shader-interface contracts, HLSL/WGSL targets, reflection expectations, variants, caches, and compatibility hashes.

- Readiness: `core`
- Milestones: 2

### 4. Commercial Visual Baseline

Shipping-grade broad-hardware visual baseline: materials, textures, lights, shadows, HDR, tonemapping, and post stack basics.

- Readiness: `broad`
- Milestones: 1

### 5. Content Pipeline Foundation

glTF-first import, processed runtime assets, manifests, hashes, validation, animation basics, and asset build reports.

- Readiness: `core`
- Milestones: 1

### 6. Visibility and GPU Work Submission

Visibility, GPU culling, indirect draws, batching, draw sorting, async opportunities, and performance telemetry.

- Readiness: `broad`
- Milestones: 1

### 7. Image Quality Pipeline

Bloom, color grading, temporal history where commercially viable, exposure, VRS policy, UI composition, and image quality testing.

- Readiness: `broad`
- Milestones: 1

### 8. VFX Sequencing

Commercial VFX sequencing requirements are reserved for deeper nhanish input; initial roadmap covers data-driven sequencing, simulation hooks, transparency, and async opportunities.

- Readiness: `broad`
- Milestones: 1

### 9. Developer Tools Platform

Web and native tooling for inspection, frame graph views, capture launchers, asset reports, scenario authoring, and generated inspectors.

- Readiness: `core`
- Milestones: 1

### 10. Cross-Backend Production Parity

Shared test suite, backend parity, tolerance profiles, artifact manifests, platform gates, and Rosetta validation.

- Readiness: `core`
- Milestones: 1

### 11. Performance, CI, and Release Hardening

Performance budgets, CI matrix, artifact packaging, regression tracking, capability truth tables, and reproducible builds.

- Readiness: `core`
- Milestones: 1

### 12. Rosetta Stone Curriculum

Polished generated learning path, staged examples, API mapping lessons, architecture explanations, and tutorial packaging.

- Readiness: `broad`
- Milestones: 1

### 13. Commercial Operations Loop

Telemetry, compatibility truth tables, support bundles, regression intake, upgrade/migration policy, and maintenance workflow.

- Readiness: `core`
- Milestones: 1
