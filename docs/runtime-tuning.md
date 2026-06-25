# Runtime Tuning Data

> Last updated: 2026-06-20
> Author: Graphics Developer

## Overview

Runtime-facing render defaults, validation ranges, view presets, animation timing, lighting controls, material limits, material presets, texture atlas settings, and scene geometry are defined in focused JSON files under `data/runtime/`.

Those split JSON files are the editable source of truth for human-tweakable values. `data/runtime-tuning.json` is assembled from them for compatibility. C++ consumes generated constants from `vksample/RuntimeConfig.hpp`, HLSL consumes generated shader helpers from `RuntimeMaterialConfig.hlsl`, and Python scenario validation reads the assembled JSON directly.

## Key Files

- `data/runtime/manifest.json` - assembly manifest listing focused runtime tuning parts and their owned keys.
- `data/runtime/modes-and-defaults.json` - scenes, render modes, view presets, app/GPU defaults, lighting defaults, and clear color.
- `data/runtime/materials.json` - material defaults, material presets, and texture atlas settings.
- `data/runtime/scene-geometry.json` - scene vertex/index/instance content.
- `data/runtime/controls-and-limits.json` - camera, animation, and validation limit controls.
- `data/runtime/input-bindings.json` - visible-window input bindings and scripted input aliases.
- `data/runtime/command-line.json` - app command-line usage text with generated enum placeholder expansion.
- `data/runtime/command-line-options.json` - registered CLI options used by the app, verifier, and scenario runner.
- `data/runtime/scenario-render-options.json` - scenario `render` keys, type rules, and verifier forwarding options.
- `data/runtime-tuning.json` - assembled runtime defaults, limits, modes, presets, and scene content used by existing tools.
- `schemas/runtime-tuning.schema.json` - JSON Schema for the runtime tuning file.
- `schemas/runtime-tuning-manifest.schema.json` - JSON Schema for the split-file assembly manifest.
- `tools/assemble_runtime_tuning.py` - assembles split runtime tuning files and checks aggregate drift.
- `tools/generate_runtime_config.py` - validates runtime tuning and generates the C++ header plus HLSL material include.
- `tools/check_magic_numbers.py` - scans data-driven source surfaces for hardcoded numeric literals.
- `tools/magic-number-policy.json` - data file listing scanned source paths and audited structural numeric exceptions.
- `build/generated/include/vksample/RuntimeConfig.hpp` - generated C++ constants and scene geometry arrays used by the app build.
- `build/generated/shaders/RuntimeMaterialConfig.hlsl` - generated material preset and atlas helpers used by fragment shaders.
- `tools/run_scenario.py` - reads runtime tuning for scenario scene/render/view enums.

## Update Flow

1. Edit the focused source files under `data/runtime/`.
2. Keep `schemas/runtime-tuning.schema.json` aligned if the assembled data shape changes.
3. Keep `schemas/runtime-tuning-manifest.schema.json` aligned if the assembly manifest shape changes.
4. Run `python tools\assemble_runtime_tuning.py`.
5. Run `python tools\assemble_runtime_tuning.py --check`.
6. Run `python tools\generate_runtime_config.py`.
7. Run `python tools\write_scenario_schema.py` if allowed scenario enum output changed.
8. Run `python tools\generate_runtime_config.py --check`.
9. Run `python tools\check_magic_numbers.py`.
10. Run `python tools\check_cli_options.py`.
11. Run the normal build/test/quality gate.

## Rule

Do not introduce new human-tweakable defaults, limits, modes, presets, material values, atlas dimensions, scene vertices, scene indices, scene instances, input bindings, scripted input aliases, command-line option names, command-line usage text, scenario render keys, or tuning steps directly in C++, HLSL, or Python. Add them to runtime tuning data first, then flow them into code through generated or validated access.

Numeric literals in data-driven source surfaces must either come from generated runtime data or be covered by an audited structural exception in `tools/magic-number-policy.json`. New exceptions require a narrow path, a narrow regex, and a reason.
