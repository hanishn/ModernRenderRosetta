# Agent Workflow Contract

Generated from roadmap policy and QA taxonomy. Do not hand-edit.

## Required Evidence

- logTrail
- reproCommand
- rootCause
- fix
- verificationRun

## Failure Taxonomy

- Severity: blocker, critical, major, minor, info
- Priority: P0, P1, P2, P3
- Confidence: confirmed, likely, suspected, unknown
- Root cause status: confirmed, likely, suspected, unknown

## Artifact Layout

- `reports`: `build/reports`
- `logs`: `build/logs`
- `screenshots`: `build/screenshots`
- `traces`: `build/traces`
- `generatedDocs`: `docs/roadmap`
- `reproManifests`: `build/qa`
- `triageBundles`: `build/triage`

## Categories

- `roadmap.schema`: Schema
- `roadmap.mapping`: Cross-API mapping
- `render.frame_graph`: Frame graph
- `render.synchronization`: Synchronization
- `workflow.agent_contract`: Agent contract
- `workflow.ci`: CI/CD
