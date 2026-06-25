# Renderer Feature Readiness

This project is ready for renderer feature work only when the quality gate is green and the new feature has gone through the full diagnostic loop.

## One-Command Gate

Run:

```powershell
python tools\quality_gate.py
```

The gate must pass before feature work is considered ready for review. It runs:

- generated scenario schema drift check;
- Python unit tests;
- formatting policy check;
- compile database readiness check for the `ninja-debug-compile-db` tooling preset;
- static-analysis baseline check;
- Vulkan lifetime policy check;
- CMake build;
- CTest;
- normal scenario suite;
- expected-failure scenario suite;
- default scenario batch;
- scenario report contract check;
- negative log scan;
- unknown log-category scan;
- stale scenario-lock check.

The gate writes:

- `build/quality-gate/quality-gate-report.json`
- `build/quality-gate/quality-gate-report.md`

Inspect the Markdown report before claiming readiness.

## Toolchain Checks

Formatting and static analysis are part of the quality gate even when local tools are not installed yet. A missing tool reports `skipped` with setup guidance; use the `--require-*` switches to make those gaps hard failures once the machine is ready.

```powershell
python tools\check_format.py --require-tool
python tools\configure_compile_database.py --require-tool
python tools\check_static_analysis.py --preset ninja-debug-compile-db --require-tool --require-compile-commands
```

The Visual Studio preset remains the build/run preset. The `ninja-debug-compile-db` preset exists only to generate `compile_commands.json` for `clang-tidy` and editor tooling.

Tool discovery checks explicit paths, `PATH`, and bounded known Windows LLVM/Visual Studio locations. If a tool is installed somewhere else, pass it directly:

```powershell
python tools\check_format.py --clang-format C:\Path\To\clang-format.exe
python tools\configure_compile_database.py --ninja C:\Path\To\ninja.exe --cxx-compiler C:\Path\To\clang-cl.exe --rc C:\Path\To\rc.exe --mt C:\Path\To\mt.exe
python tools\check_static_analysis.py --clang-tidy C:\Path\To\clang-tidy.exe --preset ninja-debug-compile-db
```

## Feature Loop

For each renderer feature:

1. Update feature description/docs.
2. Add or update a scenario under `tests/scenarios/`.
3. Add structured log evidence for the behavior.
4. Add screenshot, metadata, baseline, or report assertions when the feature affects rendering.
5. Update implementation.
6. Build and run targeted scenarios.
7. Run `python tools\quality_gate.py`.
8. Inspect logs, reports, and screenshots in the form users will consume.

Return codes are not sufficient evidence. JSONL logs, scenario reports, screenshots, and metadata are the source of truth.

## Scenario Rules

- Keep healthy scenarios in `tests/scenarios/`.
- Put intentional failures under `tests/scenarios/failures/`.
- Add healthy scenarios to `tests/scenarios/suites/normal.json` when they should run every gate.
- Add diagnostic failures to `tests/scenarios/suites/expected_failures.json`.
- Use `expectations.events[].context` for narrow proof of behavior.
- Use `expectations.negative.noValidationMessages: true` for healthy scenarios.
- Use `expectations.negative.noSeverityAtOrAbove: ["Error"]` unless an expected-failure fixture deliberately needs errors.
- Use `render.baseline`, `baselineMaxChangedByteRatio`, and `baselineMaxMeanByteDelta` for visual regressions.

Update and check the scenario schema reference after changing validation constants:

```powershell
python tools\write_scenario_schema.py
python tools\write_scenario_schema.py --check
```

## Logging Rules

- Use `vksample::LogCategory` constants for C++ log categories.
- Add new categories to `KNOWN_LOG_CATEGORIES` in `tools/run_scenario.py`.
- Add new context blocks to `ALLOWED_LOG_CONTEXT_KEYS` and validate their fields.
- Update `docs/scenario-schema.md` through the generator.
- Healthy runs must not emit `renderer.validation.message`.
- Healthy shutdown must emit `live-resource-summary` with `liveResources: 0`.
- Resource leaks must appear under `renderer.resource.leak`.

## Lifetime And Memory Rules

- Owning Vulkan handles should use `UniqueVk*` aliases from `VulkanRendererUtils.hpp`.
- Raw handle exceptions must be listed in `docs/renderer-lifetime-policy.md`.
- `python tools\check_lifetime_policy.py` must pass.
- GPU memory snapshots should include aggregate and per-heap VMA budget evidence.
- The golden reports must keep positive device, memory, screenshot, and visible swapchain context counts.

## Definition Of Done

A renderer feature is ready for review when:

- the changed behavior is documented;
- tests or scenarios assert the behavior;
- logs expose enough structured evidence to diagnose failure;
- screenshots or baselines cover visual output when relevant;
- `python tools\quality_gate.py` passes;
- the quality gate Markdown report has been inspected;
- no healthy run emits errors, validation messages, resource leaks, or stale locks.

Do not move to larger feature work by arguing from process return codes. That path has a rich history and none of it is flattering.
