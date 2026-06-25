# Quality Gate Schema Ref Subset

This project uses a deliberately small `$ref` subset for quality gate artifact contract validation. The implementation lives in `tools/check_report_contract.py` and is not a general JSON Schema resolver.

## Scope

The subset applies to these artifact schemas:

- `schemas/qa/quality-gate-report.schema.json`
- `schemas/qa/quality-gate-run-manifest.schema.json`
- `schemas/qa/quality-gate-inventory-family-audit.schema.json`

Other schemas in the repository may use richer JSON Schema patterns owned by their own validators. Do not infer support in `check_report_contract.py` from those schemas.

Quality-gate command policy lives in schema-backed inventory data. See `docs/qa/quality-gate-command-architecture.md` for the command inventory sources and audit contract.

## Supported refs

- local refs in the same schema, using JSON pointer fragments such as `#/$defs/name`;
- sibling schema refs by file name, such as `quality-gate-contract-evidence.schema.json`;
- sibling schema refs with JSON pointer fragments, such as `quality-gate-contract-evidence.schema.json#/properties/phase9PolicyDigest`.

## Rejected refs

- remote refs, including `http://`, `https://`, and other URI schemes;
- absolute paths;
- parent-directory traversal with `..`;
- nested relative paths such as `../shared/schema.json` or `shared/schema.json`;
- empty refs;
- fragments that are not JSON pointers;
- refs that resolve to a non-object schema target.

## Repro Command

```powershell
python tools\check_report_contract.py --check-schema-refs
```

The command reports the checked schema list, every discovered `$ref`, the documentation path, and any resolver-surface violations.
