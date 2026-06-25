# VFX Sequence Schema Validation

Generated from `data/render-graph/vfx-sequence-schema-validation.json`. Do not hand-edit.

- Roadmap phase: `phase-8-vfx-sequencing`
- Runtime VFX behavior changed: `False`
- Sample sequences runtime authoritative: `False`
- Data-driven timing required: `True`
- Data-driven easing required: `True`

## Sample Sequences

| Sample | Duration | Track coverage | Runtime ready |
|---|---|---|---|
| `impact-spark-burst` | `1.25` | `particle-spawn, material-parameter, composition-state` | `False` |
| `shield-hit-ripple` | `1.5` | `material-parameter, transform-curve, composition-state` | `False` |
| `charged-beam-warmup` | `2.0` | `particle-spawn, material-parameter, transform-curve, simulation-impulse, composition-state` | `False` |

## Timing Rules

| Rule | Path | Failure | Runtime ready |
|---|---|---|---|
| `duration-positive` | `$.durationSeconds` | `reject` | `False` |
| `event-time-within-duration` | `$.tracks[].events[].timeSeconds` | `reject` | `False` |
| `stable-event-order` | `$.tracks[].events[]` | `reject` | `False` |
| `fixed-step-playback` | `$.playback.fixedStepSeconds` | `reject` | `False` |

## Easing Rules

| Easing | Category | Data-defined | WebGPU | Runtime ready |
|---|---|---|---|---|
| `linear` | `baseline` | `True` | `True` | `False` |
| `ease-in` | `curve` | `True` | `True` | `False` |
| `ease-out` | `curve` | `True` | `True` | `False` |
| `hold` | `step` | `True` | `True` | `False` |

## Composition Policies

| Policy | Blend | Sort | Depth | WebGPU | Runtime ready |
|---|---|---|---|---|---|
| `additive-depth-tested` | `additive` | `emitter-then-depth` | `test-no-write` | `True` | `False` |
| `alpha-soft-sorted` | `alpha` | `back-to-front` | `test-no-write` | `True` | `False` |
| `distortion-prepass` | `distortion` | `pre-transparent` | `sample-depth` | `True` | `False` |

## Backend Parity Rows

| Backend | Role | Output | Async fallback | Runtime ready |
|---|---|---|---|---|
| `vulkan` | `reference` | `vfx-sequence-schema-validation` | `single-queue deterministic playback validation` | `False` |
| `dx12` | `architecture-parity-validator` | `vfx-sequence-schema-validation` | `single-queue deterministic playback validation` | `False` |
| `webgpu` | `product-baseline` | `vfx-sequence-schema-validation` | `single-queue deterministic playback validation` | `False` |
