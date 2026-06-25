---
id: qa-2026-06-20-workflow.finding_contract-synthetic-example
title: Synthetic QA diagnostic finding contract example
status: partial
severity: info
priority: P3
confidence: suspected
category: workflow.finding_contract
createdBy: graphics-developer
owner: nhanish
createdAt: 2026-06-20T00:00:00Z
updatedAt: 2026-06-20T00:00:00Z
example: true
symptom:
  summary: Synthetic example showing the required QA finding shape.
  impact: Demonstrates the diagnostic contract without representing a real product defect.
  confirmedSymptom:
    value: unknown
    reason: This is a synthetic contract example, not a reproduced runtime symptom.
rootCause:
  summary:
    value: unknown
    reason: Synthetic examples do not diagnose real root causes.
  status:
    value: unknown
    reason: No real diagnosis is in progress.
  evidence:
    value: unknown
    reason: Evidence demonstrates contract mechanics only.
  unknownReason: Root cause is intentionally unknown because this is not a real finding.
fix:
  proposedFix:
    value: unknown
    reason: No product fix is proposed for a synthetic example.
  implementedFix:
    value: unknown
    reason: No product fix is implemented for a synthetic example.
  noCodeOrConfigChangeRationale: This example requires no product code or configuration change.
verification:
  proposedVerification: Run `python tools/qa/validate_findings.py`.
  completedVerification:
    value: unknown
    reason: The checked-in example records the proposed verification; run artifacts are produced by the quality gate.
reproducibility:
  reproCommand: python tools/qa/validate_findings.py
  reproSteps: Run the validator from the repository root.
  expectedBehavior: Validator reports `status` as `pass`.
  actualBehavior:
    value: unknown
    reason: Actual behavior belongs to the current validation run manifest, not the static example.
  frequency:
    value: unknown
    reason: This is a synthetic example rather than a runtime behavior.
  determinism:
    value: unknown
    reason: Determinism is not measured for the synthetic example.
  requiredAssetsConfig: Repository checkout with the QA spec and this fixture file.
  lastReproducedAt:
    value: unknown
    reason: Static example does not claim a completed repro.
environment:
  os:
    value: unknown
    reason: Environment is captured per validation run.
  cpu:
    value: unknown
    reason: Environment is captured per validation run.
  gpu:
    value: unknown
    reason: Environment is captured per validation run.
  driver:
    value: unknown
    reason: Environment is captured per validation run.
  vulkanSdk:
    value: unknown
    reason: Environment is captured per validation run.
  compiler:
    value: unknown
    reason: Environment is captured per validation run.
  linker:
    value: unknown
    reason: Environment is captured per validation run.
  cmake:
    value: unknown
    reason: Environment is captured per validation run.
  ninja:
    value: unknown
    reason: Environment is captured per validation run.
  python:
    value: unknown
    reason: Environment is captured per validation run.
  shell:
    value: unknown
    reason: Environment is captured per validation run.
  rc:
    value: unknown
    reason: Environment is captured per validation run.
  mt:
    value: unknown
    reason: Environment is captured per validation run.
evidence:
  - id: synthetic-jsonl-log
    role: primary
    type: log
    format: jsonl
    path: tools/tests/fixtures/qa/synthetic-diagnostic-evidence.log
    sha256: "7f3982f765a68885639165274693b51ce00643dcd37bb7136355e0098dcccd3a"
    eventId: synthetic-ev-001
claimDiscipline:
  known:
    - This file is a synthetic QA finding example.
    - The evidence fixture is a checked-in JSONL log line.
  inferred:
    - Agents can use this shape as a starting pattern for real findings.
  unknown:
    - No real product symptom, root cause, or fix is claimed.
  doNotConclude:
    - Do not conclude that the Vulkan sample has this defect.
    - Do not use this example as evidence for runtime behavior.
links:
  - type: sprint
    id: sprint-1781965840581-52ey92
  - type: todo
    id: todo-1781965910049-nx3w69
audit:
  - timestampUtc: 2026-06-20T00:00:00Z
    actor: graphics-developer
    from: null
    to: partial
    reason: Created synthetic example to demonstrate the QA diagnostic finding contract.
    evidenceRef: synthetic-jsonl-log
---
# Synthetic QA Diagnostic Finding Contract Example

This is a checked-in example, not an operational defect. It exists so agents can see the required shape for a partial finding, including explicit unknowns, claim discipline, evidence references, and status audit history.
