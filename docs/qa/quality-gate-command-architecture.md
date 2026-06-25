# Quality Gate Command Architecture

The quality gate command surface is data-driven. Human-tweakable command policy belongs in schema-backed data files, not in Python literals.

## Command Sources

Four data-backed sources project the normal quality-gate command steps:

| Source | Schema | Purpose |
| --- | --- | --- |
| `data/qa/quality-gate-core-command-inventory.json` | `schemas/qa/quality-gate-core-command-inventory.schema.json` | Runtime prep, roadmap checks, QA checks, toolchain checks, build/test/scenario runs, and post-contract log scans. |
| `data/qa/quality-gate-render-graph-command-inventory.json` | `schemas/qa/quality-gate-render-graph-command-inventory.schema.json` | Render-graph generated-contract checks and phase/feature acceptance checks. |
| `data/qa/quality-gate-screenshot-smoke-command-inventory.json` | `schemas/qa/quality-gate-screenshot-smoke-command-inventory.schema.json` | Screenshot smoke preflight fixture/request/batch/dry-run commands. |
| `data/qa/quality-gate-contract-step-requirements.json` | `schemas/qa/quality-gate-contract-step-requirements.schema.json` | Quality-gate contract evidence, fixture health, schema command parity, and report-contract checks. |

The Python quality-gate implementation may resolve machine-local execution context such as `{python}` and `{preset}`. It must not become the source of truth for command policy.

## Policy Sources

The quality-gate report surface also has schema-backed policy data:

| Source | Schema | Purpose |
| --- | --- | --- |
| `data/qa/quality-gate-report-policy.json` | `schemas/qa/quality-gate-report-policy.schema.json` | Report artifact path templates and Markdown labels/section headings used by the generated quality-gate report. |

## Invariants

- Add, remove, reorder, or retarget quality-gate commands through the inventory data files.
- Add, remove, rename, or retarget report artifacts and report labels through report policy data.
- Keep each inventory row schema-backed and give it a stable `id`, `order`, command projection, and purpose.
- Preserve expected-return-code policy in data rows, including explanatory notes for non-zero pass conditions.
- Keep `tools/quality_gate.py` responsible for loading, projection, execution, report writing, and runtime checks.
- Keep the in-process `batch-locks` check as executable logic until it has a command-equivalent contract.
- Do not add new quality-gate command literals to `quality_steps()`.

## Audit Surface

`tools/generate_quality_gate_inventory_audit.py` generates `build/qa/quality-gate-inventory-family-audit.json`.

The audit records:

- every inventory source and schema path;
- every audited policy source and schema path;
- row count, required row count, projected step count, and stage counts;
- live quality-gate total steps, command steps, and non-inventory check steps.

The normal quality-gate report references this audit through `artifacts.inventoryAudit`, and the run manifest lists and hashes it as a first-class artifact.

Current expected projection:

- inventory sources: 4
- audited policy sources: 1
- inventory-projected command steps: 130
- live quality-gate steps: 131
- non-inventory runtime checks: 1 (`batch-locks`)

## Repro Commands

```powershell
python tools\generate_quality_gate_inventory_audit.py --check
python tools\quality_gate.py --dry-run
python tools\check_report_contract.py
```

If command policy changes, update the relevant inventory data file and run the full quality gate. If a change requires touching `tools/quality_gate.py`, the change should be projection/execution/reporting behavior, not a hidden command-policy edit.
