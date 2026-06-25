# Modern Render Rosetta

Production-minded renderer architecture Rosetta Stone for Vulkan, Direct3D 12, WebGPU, and future backend variants.

This project creates a CMake/Visual Studio 2022 Vulkan sample, compiles HLSL shaders to SPIR-V with DXC, probes the local Vulkan loader at runtime, writes structured logs, and can verify both CPU fallback screenshots and real GPU swapchain readback screenshots.

## Build

```powershell
cmake --preset vs2022-debug
cmake --build --preset vs2022-debug
ctest --preset vs2022-debug --output-on-failure
```

## License

Modern Render Rosetta is licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).

## Run

```powershell
build\vs2022-debug\bin\Debug\vulkan_sample.exe --scene triangle --frames 3 --validate --log-file build\verify\app.log --screenshot build\verify\triangle.ppm
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify --scene triangle --frames 3 --require-screenshot
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-headless-triangle --scene triangle --frames 3 --headless-gpu --require-screenshot
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-headless-quad --scene quad --frames 5 --width 960 --height 640 --headless-gpu --require-screenshot
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-frame-diff-quad --scene quad --frames 5 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-textured-quad --scene textured-quad --frames 5 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-textured-cube --scene textured-cube --frames 6 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-textured-cubes --scene textured-cubes --frames 6 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-lighting --scene textured-cubes --frames 6 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff --light-dir=-0.25,0.92,0.30 --light-ambient 0.28 --light-diffuse 0.95
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-normal-mode --scene textured-cubes --frames 6 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff --render-mode normal
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-isometric-view --scene textured-cubes --frames 6 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff --view isometric --camera-distance 3.10 --camera-fov 38.00 --animation-time 1.25
python tools\verify_render.py --exe build\vs2022-debug\bin\Debug\vulkan_sample.exe --out build\verify-animation-speed --scene textured-cubes --frames 5 --width 960 --height 640 --headless-gpu --require-screenshot --require-frame-diff --view isometric --camera-distance 3.10 --camera-fov 38.00 --animation-time 0.50 --animation-speed 2.50
python tools\run_scenario.py tests\scenarios\windowed_interactive_controls.json --no-build
python tools\run_scenarios.py --no-build
python tools\run_scenarios.py --suite normal --no-build
python tools\run_scenarios.py --suite expected_failures --no-build --expect-failures --out-root build\scenario-failure-runs
```

## Notes

- Build outputs stay under `build/`.
- Shader outputs are generated from `shaders/*.hlsl` with a SPIR-V-capable `dxc.exe`. The Windows SDK `dxc.exe` may not include SPIR-V codegen; CMake rejects that build and prefers the existing Cauldron DXC reference.
- The executable receives the generated shader output directory from CMake at build time; it no longer depends on the launch working directory. `--shader-dir` is available for diagnostics/overrides.
- The executable dynamically probes `vulkan-1.dll`.
- Human-tweakable runtime values are data-driven. Defaults, exposed render modes, view presets, camera limits/steps, lighting/material limits, material presets, texture atlas settings, scene geometry, input bindings, command-line options/usage text, scenario render keys, and animation tuning live in focused source files under `data/runtime/`. `data/runtime-tuning.json` is the assembled compatibility artifact used by existing tools. Run `python tools\assemble_runtime_tuning.py` after editing split files, then `python tools\generate_runtime_config.py`; CMake and the quality gate check assembly drift and regenerate C++/HLSL config before build checks. Run `python tools\check_magic_numbers.py` to fail hardcoded numeric literals in data-driven source surfaces unless an audited policy rule in `tools/magic-number-policy.json` explains the structural exception, and `python tools\check_cli_options.py` to fail unregistered CLI flags in app/verifier/scenario plumbing.
- `vulkaninfo.exe` is useful for deeper environment checks but is not required by the app.
- GPU scene geometry now uses host-visible Vulkan vertex and index buffers with positions, normals, colors, and UVs. The triangle and quad scenes share the same pipeline vertex input contract.
- The `quad` GPU scene uses per-frame CPU-authored instance transform rows to rotate while rendering.
- The `textured-quad` GPU scene uses descriptor-bound sampled image and sampler resources fed by a procedural 2x2 texture atlas upload.
- The `textured-cube` GPU scene uses 3D positions, descriptor-backed texture sampling, CPU-authored model rows, camera uniform rows, and a depth attachment.
- The `textured-cubes` GPU scene draws five depth-tested cubes with per-object CPU model rows streamed through an instance-rate transform vertex buffer.
- Scene instances are converted into explicit CPU-side render objects before instance draw data is uploaded. Logs report render object count, source scene-instance count, and material ID coverage.
- The fragment shader applies a descriptor-backed ambient plus directional lighting term from transformed vertex normals so cube rotation and depth read more clearly.
- Scene transforms are built on the CPU as camera view-projection rows plus per-object model rows; the camera rows live in a descriptor-backed uniform buffer.
- Lighting uses a descriptor-backed uniform buffer at binding 3; `--light-dir x,y,z`, `--light-ambient N`, and `--light-diffuse N` override the defaults.
- `--render-mode lit|albedo|normal|uv` selects the fragment output for lighting, texture/color inspection, transformed-normal inspection, or UV inspection.
- `--clear-color r,g,b` sets the visible/headless GPU render-pass color clear. Channels must be in `0..1`, and startup logs emit the chosen value for scenario evidence.
- `--material-tint r,g,b`, `--material-texture-mix N`, and `--material-emissive N` control the material v2 shader factors. Lit and albedo modes combine vertex color, the procedural texture, tint, and emissive contribution; normal/UV modes remain pure inspection views.
- `textured-cubes` assigns per-instance material IDs into the instance-rate vertex stream. The shader selects material presets and procedural atlas tiles generated from `data/runtime-tuning.json`, then multiplies them by the global material controls, so multi-object scenes exercise material and texture variation without changing descriptor layout.
- Procedural texture uploads flow through a typed `TextureUploadPlan` with fixed format, bytes-per-texel, layout transitions, pipeline stages, access masks, and fence-wait policy. Logs emit the upload plan, staging buffer readiness, layout transitions, buffer-to-image copy, queue submit/fence wait, and transient cleanup.
- Scene vertex/index buffers currently upload initial data through host-visible, host-coherent VMA buffers. Those copies emit structured `context.bufferUpload` diagnostics with buffer name, usage, byte count, memory visibility/coherency, and explicit `staged=false` evidence so a later device-local staging migration has a crisp behavioral contract to change.
- Transient GPU command work uses a move-only `OneTimeCommandSubmission` helper that owns the temporary command pool, command buffer, and fence. Texture upload records through this helper and logs begin, submit, completion, and resource release diagnostics.
- `--view front|right|top|isometric|custom` selects the initial camera orbit for windowed and headless GPU renders. Available presets are defined in `data/runtime-tuning.json`.
- `--camera-distance N`, `--camera-fov N`, `--camera-yaw RADIANS`, and `--camera-pitch RADIANS` set the initial camera lens/orbit for windowed and headless GPU renders. Accepted ranges are defined in `data/runtime-tuning.json`; providing yaw or pitch marks the effective view as `custom`.
- `--animation-time SECONDS` sets the initial animation phase for windowed and headless GPU renders.
- `--animation-speed N` multiplies runtime/headless animation progression. Accepted range and frame-step timing are defined in `data/runtime-tuning.json`.
- The vertex shader consumes normals at location 1, per-instance model rows at locations 4-7, and camera rows from descriptor binding 2, letting single-object scenes and `textured-cubes` share the same instanced draw path.
- The texture descriptor set model is explicit in `VulkanRendererUtils`: set 0 binds scene texture at 0, scene sampler at 1, camera uniform at 2, and lighting uniform at 3. Layout creation, pool sizing, descriptor writes, tests, and diagnostics all derive from that contract.
- The visible `--gpu` window supports inspection controls defined in `data/runtime/input-bindings.json`, including render modes, camera orbit/lens controls, light controls, animation pause/step, reset, and screenshot capture. Esc closes the window. The window title mirrors the live scene, render mode, animation state, camera, and light values after each control change.
- Automated GPU verification uses `--headless-gpu`, which renders into an offscreen Vulkan image and reads that image back without creating a visible window.
- Headless GPU mode submits one real GPU render per requested frame. Animated scenes update instance transform rows per frame and copy the final rendered frame to the readback buffer.
- `--frame-dump-dir` can dump every headless frame as `frame_001.ppm`, `frame_002.ppm`, etc. The verifier's `--require-frame-diff` mode compares the first and final dumps to catch stale animation/readback behavior.
- GPU screenshots and frame dumps write a same-basename `.json` sidecar with scene, render mode, view, camera, light, material preset/atlas evidence, animation time, and dimensions.
- Screenshot request, metadata, frame dump, hotkey, visible final, and headless final writes emit structured `context.screenshot` diagnostics with capture kind, image path, metadata path, format, dimensions, readback byte count, and fence-wait policy.
- The GPU path logs the process ID, log path, screenshot path, validation-layer availability, and debug-utils availability.
- Vulkan validation diagnostics emit structured JSONL under `renderer.validation.status` with `{requested, enabled, debugUtilsAvailable, debugMessengerCreated, layerName}`. Validation callback traffic emits `renderer.validation.message` with message severity/type/id details; healthy scenarios assert that no callback messages are present.
- The swapchain path handles resize, minimize/restore, `VK_ERROR_OUT_OF_DATE_KHR`, and `VK_SUBOPTIMAL_KHR` by rebuilding swapchain-dependent resources.
- Shared Vulkan loader/resource/texture/descriptor/depth/render-pass/pipeline helpers live in `VulkanRendererUtils`, while scene vertex/index/UV data lives in `SceneGeometry`; `GpuTriangle.cpp` now owns the windowed/offscreen render flow.
- Render pass creation now flows through typed `FrameGraphPassDesc`, `RenderPassDesc`, and `RenderAttachmentDesc` builders before touching `vkCreateRenderPass`; the existing single-color and color-depth helper names remain as stable convenience APIs. The current scene pass is `scene-color-depth`, requires one color attachment, writes depth, and logs its color/depth layouts before render pass creation.
- Texture upload diagnostics keep the existing readable milestones and add structured `context.textureUpload` fields for upload event, format, extent, byte count, bytes per texel, layout plan, transition layouts when applicable, and fence-wait policy.
- Descriptor diagnostics keep the stable descriptor model message and add structured `context.descriptor` fields for descriptor event, set index, binding count, role-specific binding indexes, pool size count, max sets, and write count.
- One-time command submission diagnostics keep the existing begin/submit/complete/release milestones and add structured `context.oneTimeCommand` fields for event, debug name, queue family when known, fence-wait policy, submitted state, and waited state.
- Scene graphics pipeline creation now flows through a typed `PipelineVariantKey` and `PipelineVariantCache`. Lit rendering uses `scene-color-depth`; shader inspection render modes use `scene-inspection-color-depth`. The key includes descriptor count, vertex binding/attribute count, frame graph pass kind, color attachment count, shader interface version, and depth test/write policy; logs emit the selected variant and cache miss/create/hit diagnostics with cumulative hit/miss/create counters. Those logs include structured `context.pipeline` fields for selection and cache events so scenarios and agents can filter by event, variant, shader interface version, and cache counters without parsing message text. The visible path resolves the active variant per frame, so scripted runtime render-mode changes switch from the lit pipeline variant to the inspection variant without rebuilding swapchain resources.
- The shader interface contract is explicit as `SceneShaderInterfaceVersion = 2`: descriptor set 0 has four bindings, vertex input has two bindings and nine attributes, and instance material ID is location 8. Scenario logs require `GPU shader interface contract: ...` with structured `context.shaderInterface` fields so descriptor/shader drift fails visibly.
- Visible rendering uses a two-frame `FrameSyncResources` ring with per-frame command buffer, image-available semaphore, render-finished semaphore, in-flight fence, and optional timestamp query pool. Each visible frame slot also owns its camera uniform buffer, lighting uniform buffer, instance draw-data buffer, and descriptor set. Frame resource inventory and active-frame metrics emit structured `context.frameResource` diagnostics. Screenshot readback waits other submitted frames before touching the shared readback buffer.
- Visible swapchain creation and recreation decisions emit structured `context.swapchain` diagnostics, including selected extent, image count, format, present mode, readback support, recreate reason, and out-of-date/suboptimal/minimized flags.
- VMA-backed resources are tracked through the GPU resource registry, labelled with Vulkan debug object names when available, and summarized in JSONL logs at shutdown. Register/unregister lifecycle events include structured resource `event` and post-action `liveResourcesAfter` fields. Major scene buffers use stable semantic names such as `camera-uniform-buffer`, `lighting-uniform-buffer`, `scene-vertex-buffer`, `scene-index-buffer`, `instance-transform-buffer`, and readback-specific names. Healthy runs emit a `live-resource-summary` lifecycle event with `liveResources: 0`; leaks emit `renderer.resource.leak` errors with resource id, name, type, and Vulkan handle type when known.
- Raw Vulkan handles that are not VMA-backed should move behind typed `UniqueVkHandle` aliases as paths are touched. The headless offscreen path, visible swapchain path, transient texture upload path, descriptor resources, shader modules, samplers, and graphics pipelines own instance, device, debug messenger, surface, swapchain, image view, render pass, framebuffer, command pool, semaphore, fence, descriptor set layout, descriptor pool, sampler, shader module, pipeline layout, and pipeline handles through non-copyable movable RAII wrappers. Swapchain images and descriptor sets remain raw non-owning handles from Vulkan-owned storage.
- JSON scenarios in `tests/scenarios/` can drive `tools/run_scenario.py`. Windowed scenarios run the app with `--isolate-input` so real keyboard messages cannot corrupt deterministic playback. They may include `inputs` entries such as `{"frame": 15, "key": "P"}`, which the runner forwards as deterministic `--scripted-input FRAME:KEY` app arguments, or `{"frame": 8, "resize": "800x540"}`, which the runner forwards as `--scripted-resize FRAME:WIDTHxHEIGHT` to stress `WM_SIZE` and swapchain recreation. Supported scripted keys are `1`-`4`, `7`-`0`, `F1`-`F4`, `I/J/K/L/U/O`, arrow names (`Left`, `Right`, `Up`, `Down`), `+`, `-`, `[`, `]`, `Space`, `N`, `R`, and `P`.
- C++ formatting policy is captured in `.clang-format`. Run `python tools\check_format.py` for a non-destructive formatting check; if `clang-format` is not discovered the script reports `skipped` with setup guidance and `toolDiscovery` candidates. Use `--clang-format PATH` for an explicit executable and `--require-tool` to promote missing tooling to a failure.
- Static-analysis policy is captured in `.clang-tidy`. Run `python tools\configure_compile_database.py` to configure the `ninja-debug-compile-db` preset and emit `build/ninja-debug-compile-db/compile_commands.json`, then run `python tools\check_static_analysis.py --preset ninja-debug-compile-db`. Missing `ninja`, `clang-tidy`, or `compile_commands.json` reports `skipped` with setup guidance and discovery candidates by default. Use `--cmake PATH`, `--ninja PATH`, `--cxx-compiler PATH`, `--rc PATH`, `--mt PATH`, or `--clang-tidy PATH` when tools are installed outside discovered locations; `--require-tool` and `--require-compile-commands` promote those gaps to failures once the local toolchain supports them.
- Vulkan ownership policy lives in `docs/renderer-lifetime-policy.md`. Run `python tools\check_lifetime_policy.py` to verify documented `UniqueVk*` aliases, contract-test coverage, and centralized Vulkan destroy calls.
- Renderer feature-readiness policy lives in `docs/feature-readiness.md`. Use it before adding larger rendering features; `python tools\quality_gate.py` is the required readiness gate.
- Quality-gate command policy is data-driven and documented in `docs/qa/quality-gate-command-architecture.md`. Add or change quality-gate commands through schema-backed inventory data, not Python literals in `tools/quality_gate.py`.
- QA diagnostic contract specs live under `docs/qa/spec/`; one finding lives per Markdown file under `docs/qa/findings/`. Run `python tools\qa\generate_qa_contract.py` to regenerate JSON Schema, Markdown docs, and the finding template, `python tools\qa\generate_qa_contract.py --check` to fail if generated QA contract outputs drift, and `python tools\qa\validate_findings.py` to validate finding structure, taxonomy/roster fields, evidence paths, and SHA-256 hashes.
- The generated scenario schema reference lives at `docs/scenario-schema.md`. Update it with `python tools\write_scenario_schema.py` whenever `tools/run_scenario.py` validation constants change, and check it with `python tools\write_scenario_schema.py --check`; tests and the quality gate fail if the checked-in reference drifts.
- Runtime tuning documentation lives at `docs/runtime-tuning.md`. The quality gate checks generated runtime config drift before building.
- `tools/run_scenarios.py` runs scenarios as a batch, builds once unless `--no-build` is set, preserves each scenario's existing report/log/screenshot artifacts, and writes aggregate `scenario-batch-report.json` and `scenario-batch-report.md` files under `build/scenario-runs/`. Batch runs take an exclusive `.scenario-batch.lock` in the output root with PID, argv, creation time, age, and process-liveness diagnostics. Run batches sequentially when sharing the default root, pass distinct `--out-root` values for parallel verification, or use `--force-unlock` only after confirming an interrupted run left a stale lock.
- Batch reports validate per-scenario artifact isolation: scenario logs, reports, screenshots, metadata images, and generated diffs must stay under that scenario's own output directory. Escaped artifact paths fail the aggregate report even if the scenario's own expectations passed.
- Scenario reports include a **Provenance** section with runner, Python/platform, preset, executable path/existence, shader directory when reported by the verifier, output directory, and a stable verifier command hash.
- Named suite manifests live under `tests/scenarios/suites/`. Use `tools/run_scenarios.py --suite normal` for the standard healthy validation pass and `tools/run_scenarios.py --suite expected_failures --expect-failures --out-root build/scenario-failure-runs` for diagnostic fixtures. Batch reports include suite name, description, manifest path, and visual artifact gallery entries.
- `python tools\check_report_contract.py` validates generated scenario and batch reports after a batch run. It requires provenance, render evidence when screenshots exist, log contract, evidence index, visual gallery, and positive structured context counts for adapter, memory, screenshot, and visible swapchain evidence.
- Expected-failure fixtures live under `tests/scenarios/failures/` so the normal batch stays green. The `expected_failures` suite marks those scenarios as expected failures; the aggregate report passes only when those scenarios fail with diagnostic errors and per-scenario reports. Current fixtures cover invalid schema, unsupported `renderMode`, missing shader assets, intentionally missing runtime expectations, and visual baseline mismatch.
- Scenario `render.baseline` can point at a repository-relative binary PPM baseline. The verifier compares the final screenshot against it, writes same-run `*.png` previews plus `*_baseline_diff.ppm`/`*_baseline_diff.png` diff images, and reports `baselineStats` with dimensions, changed-byte ratio, mean byte delta, and diff paths. Use `baselineMaxChangedByteRatio` and `baselineMaxMeanByteDelta` for tolerance. Screenshot metadata sidecars now include `evidenceSchemaVersion` and a `contracts` block with shader interface, descriptor, vertex input, frame graph, and pipeline variant evidence; scenario Markdown reports surface this block under Render Evidence.
- Checked-in headless `textured-cubes` baselines cover `normal`, `albedo`, and `uv` render modes from the deterministic isometric camera. The normal suite runs all three so material/texture output and shader inspection modes get visual regression coverage.
- `tests/scenarios/failures/visual_baseline_mismatch.json` intentionally compares a valid render against a wrong same-size baseline, proving visual regressions produce metric-driven diagnostics while logs and cleanup remain healthy.

## JSONL Logging Contract

Every log line is a JSON object with `time`, `thread`, `severity`, `category`, `message`, and optional `context`. Scenario reports validate this envelope and the known context blocks before expectation checks are considered trustworthy.

Known log categories are centralized as `vksample::LogCategory` constants and mirrored in the generated scenario schema reference. Scenario log contract validation rejects unknown categories so taxonomy drift fails in automation instead of quietly becoming folklore.

Known `context` blocks:

- `logFilter`: `{include, exclude, minSeverity}` for startup evidence of active runtime log filtering.
- `resource`: `{id, name, type}` for tracked GPU resource lifecycle and memory events; registry lifecycle events also include `{event, liveResourcesAfter}` where event is `registered`, `unregistered`, or `unregister-unknown`.
- `frame`: `{index}` for presented/submitted frame evidence; visible frame metrics add `{frameSlot, swapchainImageIndex, cpuFrameMs, gpuFrameMs, animationSeconds, readback, gpuTimestampValid}` under `renderer.frame.metrics`.
- `frameResource`: `{event, frameSlotKnown, slots, cameraBuffers, lightingBuffers, instanceBuffers, descriptorSets, commandBuffers, imageAvailableSemaphores, renderFinishedSemaphores, inFlightFences, timestampQueryPools, timestampSupported, readback}` for visible frame resource ring and active-frame diagnostics; active-frame events also include `frameSlot`.
- `swapchain`: `{event, reason, width, height, imageCount, format, presentMode, readbackSupported, minimized, outOfDate, suboptimal, recreate}` for visible swapchain create, created, recreate-requested, and recreating diagnostics.
- `swapchainCapabilities`: `{event, minImageCount, maxImageCount, currentExtent, minExtent, maxExtent, transferSrcSupported, formats, presentModes, selectedFormat, selectedPresentMode, extentSource, imageCountReason, selectedImageCount}` for visible surface capability snapshots and swapchain selection rationale.
- `vulkan`: `{handleType}` for Vulkan object diagnostics.
- `validation`: `{requested, enabled, debugUtilsAvailable, debugMessengerCreated, layerName}` for startup status, with optional `{messageSeverity, messageType, messageId}` on validation callback messages.
- `device`: `{event, name, type, vendorId, deviceId, apiVersion, driverVersion, queueFamily, queueCount, graphics, present, timestampSupported, timestampValidBits, timestampPeriodNanoseconds, geometryShader, samplerAnisotropy, fillModeNonSolid}` for selected Vulkan adapter and queue diagnostics.
- `memory`: `{event, allocationCount, blockCount, allocationBytes, blockBytes, budgetAvailable, heapCount, heapUsageBytes, heapBudgetBytes, heaps}` for VMA allocator telemetry, aggregate heap budget snapshots, and per-heap budget rows.
- `input`: `{frame, key}` for deterministic scripted input scheduling/firing.
- `render`: `{reason, mode, viewPreset}` for render-mode changes.
- `camera`: `{viewPreset, distance, fovDegrees, yaw, pitch, paused}` for camera state.
- `light`: `{reason, direction, ambient, diffuse}` for lighting controls.
- `material`: `{reason, tint, textureMix, emissive}` for material factor state; named preset diagnostics (`reason=preset-N`) also include `{textureSetIndex, textureAtlasTile, textureAtlasGrid}`.
- `animation`: `{state, paused, stepRequested}` for pause/step controls.
- `screenshot`: `{event, captureKind, sequence, path, metadataPath, renderMode, viewPreset, width, height, format, readbackBytes, readback, metadata, waitForFence}` for capture requests, metadata sidecars, frame dumps, and visible/headless image writes.
- `lifecycle`: `{state, liveResources}` for shutdown and leak checks.
- `pipeline`: `{event, variant, frameGraphPass, descriptorBindings, vertexBindings, vertexAttributes, colorAttachments, shaderInterfaceVersion, depthTest, depthWrite, hits, misses, creates}` for pipeline variant cache diagnostics.
- `frameGraph`: `{pass, colorAttachments, hasDepth, writesDepth, colorInitialLayout, colorFinalLayout, depthFinalLayout}` for render-pass/frame-graph diagnostics.
- `textureUpload`: `{event, format, extent, bytes, bytesPerTexel, initialLayout, transferLayout, shaderLayout, waitForUploadFence}` for texture upload plan/copy/submit/release diagnostics; transition events also include `{oldLayout, newLayout}`.
- `bufferUpload`: `{event, name, usage, bytes, initialData, hostVisible, hostCoherent, staged, waitForFence}` for GPU buffer initial-data copy diagnostics.
- `descriptor`: `{event, set, bindingCount, sceneTextureBinding, sceneSamplerBinding, cameraUniformBinding, lightingUniformBinding, poolSizeCount, maxSets, writeCount}` for descriptor model/layout/pool/allocation/write diagnostics.
- `oneTimeCommand`: `{event, name, queueFamilyKnown, waitForFence, submitted, waited}` for transient command submission lifecycle diagnostics; begin events also include `queueFamily`.
- `shaderInterface`: `{version, descriptorSet, descriptorBindings, vertexBindings, vertexAttributes, positionLocation, normalLocation, colorLocation, uvLocation, instanceTransformLocation, instanceMaterialLocation}` for scene shader/descriptor/vertex-input contract diagnostics.

Scenario reports include a **Log Contract** section with event count, context counts, and schema errors. They also include an **Evidence Index** section with compact first-sample pointers for each structured context block, including event number, category, message, and the context slice. Scenario `expectations.events[].context` should assert the narrow context fields that prove behavior, while the contract validator catches malformed log shape globally.

Runtime log filters accept category lists through `--log-include`, `--log-exclude`, and `--log-min-severity`; `.*` suffixes match a category hierarchy such as `renderer.resource.*`. Scenario negative expectations can assert an allowlist (`noCategoryOutside`), explicit forbidden category patterns (`noCategoryMatching`), and strict validation silence (`noValidationMessages`) so filter and validation regressions fail on structured log evidence rather than return-code folklore.

## Real Vulkan GPU Path

Use `--gpu` to run the real Vulkan Win32 surface/swapchain/pipeline path:

```powershell
build\vs2022-debug\bin\Debug\vulkan_sample.exe --gpu --scene triangle --frames 3 --validate --width 960 --height 640 --hold-seconds 0 --log-file build\run-gpu\app.log --screenshot build\run-gpu\triangle.ppm
```

`--hold-seconds 0` keeps the window open until manually closed. Positive values close the window after that many seconds.
When `--gpu --screenshot` is used, the app copies the rendered swapchain image into a Vulkan staging buffer and writes the mapped GPU readback as a binary PPM.
The window can be resized or minimized while running; the app logs swapchain recreation events and writes the final readback from the most recent rendered extent.
The visible window logs the initial camera state and every camera/control change, and the title bar shows the current scene, render mode, running/paused animation state, camera distance/FOV/orbit, and ambient/diffuse light values. Use `F1`-`F4` for repeatable front/right/top/isometric captures, press Space to pause, `N` to advance one fixed animation frame, and `P` to write `window_capture_###.ppm` to `--frame-dump-dir` when set, otherwise beside `--screenshot`, otherwise in the launch working directory.

The CPU preview path remains available with `--show-window` and is useful when diagnosing app-shell behavior separately from Vulkan setup.

## Headless GPU Path

Use `--headless-gpu` for deterministic automated rendering without a visible window:

```powershell
build\vs2022-debug\bin\Debug\vulkan_sample.exe --headless-gpu --scene quad --frames 5 --validate --width 960 --height 640 --log-file build\headless-quad\app.log --screenshot build\headless-quad\quad.ppm
```

Use `--scene textured-quad` to exercise the descriptor-backed sampled texture path, `--scene textured-cube` to exercise textured 3D rendering with depth, or `--scene textured-cubes` to exercise repeated depth-tested cube draws.

CTest runs multi-frame headless GPU triangle, quad, textured-quad, textured-cube, and textured-cubes checks from the build directory, plus a cwd-regression check to catch shader path regressions.
