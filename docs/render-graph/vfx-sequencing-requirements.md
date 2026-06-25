# VFX Sequencing Requirements

Generated from `data/render-graph/vfx-sequencing-requirements.json`. Do not hand-edit.

- Roadmap phase: `phase-8-vfx-sequencing`
- Runtime VFX behavior changed: `False`
- Data-driven sequence schema required: `True`
- Deterministic playback required: `True`
- Transparent composition policy required: `True`
- Backend-neutral execution required: `True`

## Requirements

| Requirement | Category | Gate | Human tweakable | Runtime ready |
|---|---|---|---|---|
| `timeline-authoring-model` | `authoring` | `vfx-requirements-approved` | `True` | `False` |
| `event-track-schema` | `sequence-schema` | `sequence-schema-validate` | `True` | `False` |
| `deterministic-playback` | `playback` | `sequence-schema-validate` | `True` | `False` |
| `transparent-composition-policy` | `composition` | `vfx-requirements-approved` | `True` | `False` |
| `simulation-hook-contract` | `simulation` | `sequence-schema-validate` | `True` | `False` |

## Sequence Schema Fields

| Field | Path | Type | Required | Human tweakable | Runtime ready |
|---|---|---|---|---|---|
| `sequence-id` | `$.id` | `string` | `True` | `True` | `False` |
| `duration-seconds` | `$.durationSeconds` | `float-seconds` | `True` | `True` | `False` |
| `track-list` | `$.tracks[]` | `array` | `True` | `True` | `False` |
| `event-list` | `$.tracks[].events[]` | `array` | `True` | `True` | `False` |
| `easing-policy` | `$.tracks[].events[].easing` | `enum` | `True` | `True` | `False` |
| `spawn-policy` | `$.tracks[].events[].spawnPolicy` | `object` | `True` | `True` | `False` |
| `blend-policy` | `$.tracks[].composition.blendMode` | `enum` | `True` | `True` | `False` |
| `backend-policy` | `$.backendPolicy` | `object` | `True` | `True` | `False` |

## Track Types

| Track | Category | Deterministic | Runtime ready |
|---|---|---|---|
| `particle-spawn` | `spawn` | `True` | `False` |
| `material-parameter` | `material` | `True` | `False` |
| `transform-curve` | `transform` | `True` | `False` |
| `simulation-impulse` | `simulation` | `True` | `False` |
| `composition-state` | `composition` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Async policy | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `deterministic-vfx-sequence-evidence` | `disabled-until-measured` | `False` |
| `dx12` | `architecture-parity-validator` | `deterministic-vfx-sequence-evidence` | `disabled-until-measured` | `False` |
| `webgpu` | `product-baseline` | `deterministic-vfx-sequence-evidence` | `full-rate-single-queue-baseline` | `False` |

## Readiness Gates

| Gate | Status | Evidence |
|---|---|---|
| `vfx-requirements-approved` | `planned` | Initial VFX sequencing requirements are captured as data for nhanish review and later expansion. |
| `sequence-schema-validate` | `planned` | Sequence schema fields, track types, timing, easing, composition, and backend policy are represented as schema-backed data. |
| `runtime-unchanged` | `pass` | This requirements foundation does not change runtime VFX behavior. |
