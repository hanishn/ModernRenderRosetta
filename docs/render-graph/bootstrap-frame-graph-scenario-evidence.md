# Bootstrap Frame Graph Scenario Evidence

Generated from `docs/render-graph/bootstrap-frame-graph-parity.json` and `tests/scenarios/suites/normal.json`. Do not hand-edit.

- Status: `pass`
- Suite: `tests/scenarios/suites/normal.json`
- Parity inventory: `docs/render-graph/bootstrap-frame-graph-parity.json`
- Scenario count: 11

## Evidence

| Frame graph pass | Render graph pass | Frame graph event sources | Pipeline event sources | Artifact contract sources |
|---|---|---|---|---|
| `scene-color-depth` | `scene-color-pass` | 5 | 3 | 9 |

## Sources

### `scene-color-depth` -> `scene-color-pass`

- Frame graph events: `tests/scenarios/headless_textured_cubes.json`, `tests/scenarios/headless_textured_cubes_albedo_baseline.json`, `tests/scenarios/headless_textured_cubes_uv_baseline.json`, `tests/scenarios/visible_swapchain_recreate_stress.json`, `tests/scenarios/visible_textured_cubes_smoke.json`
- Pipeline events: `tests/scenarios/headless_textured_cubes.json`, `tests/scenarios/visible_textured_cubes_smoke.json`, `tests/scenarios/windowed_interactive_controls.json`
- Artifact contracts: `tests/scenarios/headless_animation_speed.json`, `tests/scenarios/headless_clear_color_pilot.json`, `tests/scenarios/headless_custom_camera.json`, `tests/scenarios/headless_textured_cubes.json`, `tests/scenarios/headless_textured_cubes_albedo_baseline.json`, `tests/scenarios/headless_textured_cubes_uv_baseline.json`, `tests/scenarios/visible_swapchain_recreate_stress.json`, `tests/scenarios/visible_textured_cubes_smoke.json`, `tests/scenarios/windowed_interactive_controls.json`
