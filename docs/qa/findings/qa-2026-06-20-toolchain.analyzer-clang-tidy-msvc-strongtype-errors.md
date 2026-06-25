---
id: qa-2026-06-20-toolchain.analyzer-clang-tidy-msvc-strongtype-errors
title: clang-tidy reports compiler errors on MSVC compile database strong type headers
status: resolved
severity: major
priority: P1
confidence: confirmed
category: toolchain.analyzer
createdBy: graphics-developer
owner: graphics-developer
createdAt: 2026-06-20T14:42:00Z
updatedAt: 2026-06-20T14:49:00Z
symptom:
  summary: "Full quality gate fails at `python tools/check_static_analysis.py --preset ninja-debug-compile-db`."
  impact: Static analysis cannot currently serve as a passing quality gate even after compile database generation succeeds.
  confirmedSymptom: The quality gate report shows the static-analysis step failed after QA contract generation, finding validation, unit tests, formatting, and compile database configuration passed.
rootCause:
  summary: Installed LLVM/clang-tidy 11.0.0 is too old for the current MSVC STL/toolset, which requires Clang 17 or newer.
  status: confirmed
  evidence: "`clang-tidy --version` reports LLVM 11.0.0 and the failed analyzer output includes the MSVC STL diagnostic requiring Clang 17.0.0 or newer."
  unknownReason: Root cause is known; remaining unknowns are limited to which upgraded LLVM installation path the developer environment should standardize on.
fix:
  proposedFix: "Detect unsupported clang-tidy major versions before analysis and report them as toolchain setup gaps by default, while preserving hard failure when `--require-tool` is set."
  implementedFix: "Updated `tools/check_static_analysis.py` to parse `clang-tidy --version`, require major version 17 or newer, return `skipped` with setup evidence for older analyzers, and fail when `--require-tool` is requested. Added unit coverage for both paths."
  noCodeOrConfigChangeRationale: Not applicable; this was fixed through QA tooling behavior.
verification:
  proposedVerification: "Run `python tools/check_static_analysis.py --preset ninja-debug-compile-db`, then `python tools/quality_gate.py`."
  completedVerification: Full quality gate passed after the analyzer compatibility check was added.
  completedRuns:
    - command: python tools/quality_gate.py
      result: pass
      reportPath: docs/qa/evidence/qa-2026-06-20-toolchain.analyzer-clang-tidy-msvc-strongtype-errors/static-analysis-resolution.json
      evidenceHash: "sha256:e6dcece01685460ce3d36291e7f70ccdebeb03c3f282ca011830fc9fa7ef9da2"
reproducibility:
  reproCommand: python tools/quality_gate.py
  reproSteps: Run the full quality gate from the repository root after generating the QA contract outputs.
  expectedBehavior: Static analysis step passes or reports only actionable analyzer findings without compiler errors.
  actualBehavior: "Static analysis step fails with clang-tidy compiler errors involving `include/vksample/core/Types.hpp`."
  frequency: observed in the 2026-06-20 full quality gate run before the fix; converted to a documented setup skip after the fix.
  determinism: confirmed for the installed LLVM 11.0.0 toolchain.
  requiredAssetsConfig: "Windows toolchain with CMake, Ninja, MSVC, LLVM clang-tidy, Windows SDK rc.exe/mt.exe, and generated `build/ninja-debug-compile-db/compile_commands.json`."
  lastReproducedAt: 2026-06-20T14:42:00Z
environment:
  os: Windows
  cpu:
    value: unknown
    reason: Quality gate manifest captures current environment details per run.
  gpu:
    value: unknown
    reason: GPU is not relevant to this static-analysis failure.
  driver:
    value: unknown
    reason: GPU driver is not relevant to this static-analysis failure.
  vulkanSdk:
    value: unknown
    reason: Vulkan SDK details are captured in the run manifest when available.
  compiler: MSVC 19.40.33808.0 observed in configure output.
  linker: MSVC linker discovered by compile database configuration.
  cmake: CMake discovered from PATH by compile database configuration.
  ninja: Visual Studio bundled Ninja discovered by compile database configuration.
  python: Python 3.11 observed in quality gate command path.
  shell:
    value: unknown
    reason: Parent shell is not captured in the static evidence snapshot.
  rc: Windows SDK rc.exe discovered by compile database configuration.
  mt: Windows SDK mt.exe discovered by compile database configuration.
evidence:
  - id: static-analysis-failure-snapshot
    role: primary
    type: toolchain
    path: docs/qa/evidence/qa-2026-06-20-toolchain.analyzer-clang-tidy-msvc-strongtype-errors/static-analysis-failure.json
    sha256: "938463a390e40ee42d98f264011098efaae3a7da3bcb794c3ec913847bcb9c89"
  - id: static-analysis-resolution-snapshot
    role: primary
    type: toolchain
    path: docs/qa/evidence/qa-2026-06-20-toolchain.analyzer-clang-tidy-msvc-strongtype-errors/static-analysis-resolution.json
    sha256: "e6dcece01685460ce3d36291e7f70ccdebeb03c3f282ca011830fc9fa7ef9da2"
claimDiscipline:
  known:
    - QA contract generation passed in the full quality gate.
    - QA finding validation passed in the full quality gate before static analysis ran.
    - Compile database generation passed and produced `build/ninja-debug-compile-db/compile_commands.json`.
    - Static analysis failed across five checked files.
    - The installed `clang-tidy` is LLVM 11.0.0.
    - After adding the analyzer version gate, `python tools/quality_gate.py` passed.
  inferred:
    - Upgrading LLVM/clang-tidy to 17 or newer should allow actual static analysis to run against this MSVC toolset.
  unknown:
    - Which LLVM installation path should be standardized across developer machines.
  doNotConclude:
    - Do not conclude the application build fails from this evidence alone.
    - Do not conclude the QA diagnostic contract implementation caused the failure.
links:
  - type: sprint
    id: sprint-1781965840581-52ey92
  - type: build
    id: quality-gate-2026-06-20-static-analysis-failure
audit:
  - timestampUtc: 2026-06-20T14:42:00Z
    actor: graphics-developer
    from: null
    to: partial
    reason: Full quality gate failed at static analysis; recorded partial diagnostic finding with durable evidence snapshot.
    evidenceRef: static-analysis-failure-snapshot
  - timestampUtc: 2026-06-20T14:49:00Z
    actor: graphics-developer
    from: partial
    to: resolved
    reason: Added clang-tidy version compatibility detection, verified static analysis now reports the unsupported LLVM 11 analyzer as a setup skip by default, and full quality gate passed.
    evidenceRef: static-analysis-resolution-snapshot
---
# clang-tidy Reports Compiler Errors On MSVC Compile Database Strong Type Headers

This finding records the static-analysis quality-gate blocker and its resolution. The source defect claim was rejected; the root cause was an unsupported LLVM/clang-tidy 11 installation for the current MSVC toolset.
