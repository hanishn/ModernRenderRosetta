# Roadmap Summary

Generated from `data/roadmap`. Do not hand-edit.

## Backend Roles

- Vulkan: explicit-api-reference
- WebGPU: shipping-product-baseline
- DirectX 12: production-parity-validator

## Phases

### 0. Roadmap Contract Foundation

Establish canonical repo-local roadmap data, generated docs, validation, quality gate integration, and agent-readable workflow policy.

- Readiness: `core`
- Owners: graphics-developer, tools-engineer
- Reviewers: nhanish, docs-engineer
- QA owners: qa-lead

Milestones:
- `phase-0-roadmap-contract-slice-1`: Roadmap contract slice 1 (`roadmap-validate`, `roadmap-docs-fresh`, `quality-gate-pass`)
- `phase-0-qa-report-presentation-policy-inventory`: QA report presentation policy inventory (`presentation-policy-inventory-check`, `quality-gate-inventory-family-audit`, `quality-gate-pass`)

### 1. Render Graph and Synchronization Core

Build a strict dynamic frame graph, queue model, barrier model, async compute scheduler, dual-path parity gates, and generated graph documentation.

- Readiness: `core`
- Owners: graphics-developer
- Reviewers: nhanish, tools-engineer
- QA owners: qa-lead

Milestones:
- `phase-1-frame-graph-foundation`: Dynamic frame graph foundation (`frame-graph-validate`, `graph-docs-fresh`, `dual-path-parity`)
- `phase-1-async-compute-core`: Core async compute scheduler (`async-scheduler-validate`, `single-queue-fallback`, `measured-default-policy`)

### 2. Resource and Binding Architecture

Buffers, textures, memory allocation, uploads, resource lifetime, descriptors/bind groups, bindless-style paths, and WebGPU-compatible fallback.

- Readiness: `core`
- Owners: graphics-developer
- Reviewers: nhanish, tools-engineer
- QA owners: qa-lead

Milestones:
- `phase-2-resource-binding-architecture`: Resource and binding architecture (`resource-lifetime-validate`, `binding-schema-validate`)

### 3. Pipeline and Shader Architecture

Data-driven pipeline descriptions, shader-interface contracts, HLSL/WGSL targets, reflection expectations, variants, caches, and compatibility hashes.

- Readiness: `core`
- Owners: graphics-developer, tools-engineer
- Reviewers: nhanish, docs-engineer
- QA owners: qa-lead

Milestones:
- `phase-3-pipeline-shader-architecture`: Pipeline and shader architecture (`shader-contract-validate`, `pipeline-cache-hash-validate`)
- `phase-3-code-scrub-github-project`: Code scrub and GitHub project setup (`source-scrub-audit`, `github-project-ready`, `pre-publish-verification`)

### 4. Commercial Visual Baseline

Shipping-grade broad-hardware visual baseline: materials, textures, lights, shadows, HDR, tonemapping, and post stack basics.

- Readiness: `broad`
- Owners: graphics-developer
- Reviewers: nhanish, qa-lead
- QA owners: qa-lead

Milestones:
- `phase-4-commercial-visual-baseline`: Commercial visual baseline (`visual-baseline-goldens`, `webgpu-parity`)

### 5. Content Pipeline Foundation

glTF-first import, processed runtime assets, manifests, hashes, validation, animation basics, and asset build reports.

- Readiness: `core`
- Owners: tools-engineer, graphics-developer
- Reviewers: nhanish, docs-engineer
- QA owners: qa-lead

Milestones:
- `phase-5-content-pipeline-foundation`: Content pipeline foundation (`asset-build-reproducible`, `asset-report-schema`)

### 6. Visibility and GPU Work Submission

Visibility, GPU culling, indirect draws, batching, draw sorting, async opportunities, and performance telemetry.

- Readiness: `broad`
- Owners: graphics-developer
- Reviewers: nhanish, qa-lead
- QA owners: qa-lead

Milestones:
- `phase-6-visibility-gpu-work-submission`: Visibility and GPU work submission (`visibility-correctness`, `gpu-work-telemetry`)

### 7. Image Quality Pipeline

Bloom, color grading, temporal history where commercially viable, exposure, VRS policy, UI composition, and image quality testing.

- Readiness: `broad`
- Owners: graphics-developer
- Reviewers: nhanish, qa-lead
- QA owners: qa-lead

Milestones:
- `phase-7-image-quality-pipeline`: Image quality pipeline (`image-quality-goldens`, `vrs-fallback-policy`)

### 8. VFX Sequencing

Commercial VFX sequencing requirements are reserved for deeper nhanish input; initial roadmap covers data-driven sequencing, simulation hooks, transparency, and async opportunities.

- Readiness: `broad`
- Owners: nhanish, graphics-developer
- Reviewers: qa-lead, tools-engineer
- QA owners: qa-lead

Milestones:
- `phase-8-vfx-sequencing`: VFX sequencing (`vfx-requirements-approved`, `sequence-schema-validate`)

### 9. Developer Tools Platform

Web and native tooling for inspection, frame graph views, capture launchers, asset reports, scenario authoring, and generated inspectors.

- Readiness: `core`
- Owners: tools-engineer, graphics-developer
- Reviewers: nhanish, docs-engineer
- QA owners: qa-lead

Milestones:
- `phase-9-developer-tools-platform`: Developer tools platform (`tool-schema-validate`, `tool-screenshot-smoke`)

### 10. Cross-Backend Production Parity

Shared test suite, backend parity, tolerance profiles, artifact manifests, platform gates, and Rosetta validation.

- Readiness: `core`
- Owners: graphics-developer, qa-lead
- Reviewers: nhanish, tools-engineer
- QA owners: qa-lead

Milestones:
- `phase-10-cross-backend-production-parity`: Cross-backend production parity (`backend-parity-suite`, `artifact-manifest-validate`)

### 11. Performance, CI, and Release Hardening

Performance budgets, CI matrix, artifact packaging, regression tracking, capability truth tables, and reproducible builds.

- Readiness: `core`
- Owners: tools-engineer, qa-lead
- Reviewers: nhanish, graphics-developer
- QA owners: qa-lead

Milestones:
- `phase-11-performance-ci-release-hardening`: Performance, CI, and release hardening (`ci-matrix-pass`, `perf-budget-report`, `truth-table-schema`)

### 12. Rosetta Stone Curriculum

Polished generated learning path, staged examples, API mapping lessons, architecture explanations, and tutorial packaging.

- Readiness: `broad`
- Owners: docs-engineer, graphics-developer
- Reviewers: nhanish, qa-lead
- QA owners: qa-lead

Milestones:
- `phase-12-rosetta-stone-curriculum`: Rosetta Stone curriculum (`tutorial-build`, `curriculum-link-check`)

### 13. Commercial Operations Loop

Telemetry, compatibility truth tables, support bundles, regression intake, upgrade/migration policy, and maintenance workflow.

- Readiness: `core`
- Owners: qa-lead, tools-engineer
- Reviewers: nhanish, graphics-developer
- QA owners: qa-lead

Milestones:
- `phase-13-commercial-operations-loop`: Commercial operations loop (`support-bundle-validate`, `compatibility-update-workflow`)
