# QA Roadmap View

Generated from QA taxonomy, policy, and roadmap milestones. Do not hand-edit.

## Required Audit Trail

- logTrail
- reproCommand
- rootCause
- fix
- verificationRun

## Triage Fields

- Severity: blocker, critical, major, minor, info
- Priority: P0, P1, P2, P3
- Confidence: confirmed, likely, suspected, unknown
- Root cause status: confirmed, likely, suspected, unknown

## Acceptance Gates by Phase

- `phase-0` Roadmap Contract Foundation: `presentation-policy-inventory-check`, `quality-gate-inventory-family-audit`, `quality-gate-pass`, `roadmap-docs-fresh`, `roadmap-validate`
- `phase-1` Render Graph and Synchronization Core: `async-scheduler-validate`, `dual-path-parity`, `frame-graph-validate`, `graph-docs-fresh`, `measured-default-policy`, `single-queue-fallback`
- `phase-2` Resource and Binding Architecture: `binding-schema-validate`, `resource-lifetime-validate`
- `phase-3` Pipeline and Shader Architecture: `github-project-ready`, `pipeline-cache-hash-validate`, `pre-publish-verification`, `shader-contract-validate`, `source-scrub-audit`
- `phase-4` Commercial Visual Baseline: `visual-baseline-goldens`, `webgpu-parity`
- `phase-5` Content Pipeline Foundation: `asset-build-reproducible`, `asset-report-schema`
- `phase-6` Visibility and GPU Work Submission: `gpu-work-telemetry`, `visibility-correctness`
- `phase-7` Image Quality Pipeline: `image-quality-goldens`, `vrs-fallback-policy`
- `phase-8` VFX Sequencing: `sequence-schema-validate`, `vfx-requirements-approved`
- `phase-9` Developer Tools Platform: `tool-schema-validate`, `tool-screenshot-smoke`
- `phase-10` Cross-Backend Production Parity: `artifact-manifest-validate`, `backend-parity-suite`
- `phase-11` Performance, CI, and Release Hardening: `ci-matrix-pass`, `perf-budget-report`, `truth-table-schema`
- `phase-12` Rosetta Stone Curriculum: `curriculum-link-check`, `tutorial-build`
- `phase-13` Commercial Operations Loop: `compatibility-update-workflow`, `support-bundle-validate`

## QA Categories

- `roadmap.schema`: Schema
- `roadmap.mapping`: Cross-API mapping
- `render.frame_graph`: Frame graph
- `render.synchronization`: Synchronization
- `workflow.agent_contract`: Agent contract
- `workflow.ci`: CI/CD
