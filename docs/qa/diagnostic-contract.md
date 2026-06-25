# QA Diagnostic Contract

Generated from `docs/qa/spec/*.yml`. Do not hand-edit generated sections.

## Diagnostic Bar

- logTrail
- reproCommand
- rootCause
- fix
- verificationRun

## Severity

- `blocker`: Impact if true: blocks development, release, or trustworthy QA until resolved.
- `critical`: Impact if true: causes crash, hang, data loss, device loss, or severe user-visible breakage.
- `major`: Impact if true: materially degrades correctness, reproducibility, rendering, performance, or workflow confidence.
- `minor`: Impact if true: limited defect or workflow gap with contained impact.
- `info`: Impact if true: informational finding that does not currently imply a defect.

## Priority

- `P0`: Act immediately; stop-the-line or prerequisite for trustworthy work.
- `P1`: Act in the current sprint or before dependent work proceeds.
- `P2`: Schedule after higher-priority work; important but not immediately blocking.
- `P3`: Backlog or opportunistic follow-up.

## Confidence

- `confirmed`: Requires successful repro command plus matching log/evidence trail. Root cause may remain unknown only when the symptom is explicitly the confirmed claim.
- `likely`: One strong evidence source or multiple independent weaker signals point to the same conclusion; missing evidence must be named.
- `suspected`: Plausible concern with incomplete evidence; doNotConclude is required.
- `unknown`: Claim state is not established; doNotConclude and missing evidence reason are required.

## Status

- `new`: Reported but not triaged.
- `triaged`: Reviewed and categorized.
- `diagnosing`: Evidence gathering is active.
- `partial`: Incomplete diagnosis with explicit audit trail and next step.
- `blocked`: Waiting on dependency, decision, environment, or human repro.
- `fix_ready`: Root cause and proposed fix are ready for implementation, or implemented fix is ready for verification.
- `verifying`: Verification is in progress.
- `resolved`: Evidence-gated resolution. Requires primary evidence and completed verification.
- `closed`: Human-accepted closure after resolution.
- `reopened`: Previously resolved or closed finding has new evidence requiring work.

## Categories

- `crash.process_exit`: Process exits unexpectedly, aborts, or terminates from an unhandled error.
- `crash.exception`: Unhandled exception, assertion, panic, or fatal error path.
- `crash.device_lost`: GPU/device lost failures or equivalent graphics device removal.
- `hang.startup`: Application or tool hangs during startup.
- `hang.shutdown`: Application or tool hangs during shutdown.
- `hang.frame_loop`: Application stops making frame progress.
- `hang.tool`: Build, test, or analysis tool hangs.
- `render.frame_capture`: Screenshot, frame capture, or presented image correctness.
- `render.swapchain`: Swapchain creation, resize, present, or synchronization behavior.
- `render.shader`: Shader compile, reflection, binding, or runtime shader behavior.
- `render.resource`: Texture, buffer, descriptor, memory, or lifetime issue.
- `render.validation`: Graphics API validation-layer finding.
- `input.keyboard`: Keyboard handling.
- `input.mouse`: Mouse or pointer handling.
- `input.gamepad`: Gamepad/controller handling.
- `input.focus`: Window focus or capture behavior.
- `audio.playback`: Playback correctness.
- `audio.latency`: Latency, underrun, or sync issue.
- `audio.device`: Audio device selection or failure.
- `physics.simulation`: Physics simulation correctness.
- `physics.collision`: Collision or overlap behavior.
- `physics.determinism`: Physics determinism or replay stability.
- `performance.frame_time`: Frame time, FPS, pacing, or stutter.
- `performance.memory`: CPU/GPU memory usage or leak.
- `performance.startup`: Startup/load time performance.
- `performance.asset_load`: Asset load or streaming performance.
- `toolchain.compiler`: Compiler, linker, SDK, or build generator issue.
- `toolchain.resource_tools`: Windows resource compiler, manifest tool, or related setup.
- `toolchain.analyzer`: Static analysis, formatting, lint, or scan tooling.
- `toolchain.environment`: Shell, PATH, installed tool discovery, or machine setup drift.
- `test.false_positive`: Tests pass while behavior is broken.
- `test.false_negative`: Tests fail without a real product defect.
- `test.coverage_gap`: Missing test coverage for a meaningful behavior.
- `test.flaky`: Intermittent test result.
- `repro.command`: Missing, incomplete, or unreliable repro command.
- `repro.environment`: Machine/environment-specific repro issue.
- `repro.determinism`: Non-deterministic or frequency-sensitive repro.
- `repro.assets`: Required assets/config for repro are missing or unclear.
- `logging.missing_event`: Missing structured diagnostic event.
- `logging.weak_signal`: Insufficient log detail to support a claim.
- `logging.schema`: Diagnostic event schema or parsing issue.
- `logging.correlation`: Run/session/finding correlation issue.
- `workflow.finding_contract`: Finding schema, lifecycle, or audit contract issue.
- `workflow.quality_gate`: Quality gate orchestration or reporting issue.
- `workflow.ownership`: Owner, createdBy, roster, or handoff issue.
- `workflow.documentation`: Workflow documentation issue.
- `scenario.report_contract`: Scenario JSON/Markdown report contract issue.
- `scenario.batch`: Scenario batch orchestration or summary issue.
- `scenario.artifact`: Scenario artifact creation, indexing, or retention issue.
- `build.configure`: CMake configure or preset issue.
- `build.compile`: Compilation issue.
- `build.link`: Link issue.
- `build.package`: Packaging, deployment, or generated output issue.
- `platform.windows`: Windows-specific behavior.
- `platform.linux`: Linux-specific behavior.
- `platform.driver`: GPU/driver/vendor-specific behavior.
- `platform.filesystem`: Path, permissions, or filesystem behavior.

## Roster

- `nhanish` (human): Nhanish
- `graphics-developer` (staff): Graphics Developer
- `unassigned` (placeholder): Unassigned
- `needs_human` (placeholder): Needs Human

## Partial Diagnosis

Partial findings are allowed only with attempted work, evidence found, evidence missing, incomplete reason, next concrete step, and owner.
Required-but-unknown fields must use `unknown` with a reason.
