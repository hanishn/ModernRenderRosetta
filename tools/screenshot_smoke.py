#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.render_graph.generate_developer_tools_screenshot_smoke_command_matrix import load_valid_report
    from tools.render_graph.render_graph_common import ROOT, load_json, repo_relative
else:
    from .render_graph.generate_developer_tools_screenshot_smoke_command_matrix import load_valid_report
    from .render_graph.render_graph_common import ROOT, load_json, repo_relative


VALIDATOR_CONTRACT = ROOT / "docs" / "render-graph" / "screenshot-smoke-preflight-validator-contract.json"


def filtered_rows(report: dict, backend: str | None, viewport: str | None, scenario: str | None, mode: str | None) -> list[dict]:
    rows = report["commandRows"]
    if backend:
        rows = [row for row in rows if row["backend"] == backend]
    if viewport:
        rows = [row for row in rows if row["viewport"] == viewport]
    if scenario:
        rows = [row for row in rows if row["scenario"] == scenario]
    if mode:
        rows = [row for row in rows if row["mode"] == mode]
    return rows


def preflight_validate_fixture(fixture: str, request_path: Path | None = None) -> tuple[int, dict]:
    if not VALIDATOR_CONTRACT.exists():
        return 1, {"status": "fail", "errors": [f"missing validator contract: {repo_relative(VALIDATOR_CONTRACT)}"]}
    contract = load_json(VALIDATOR_CONTRACT)
    for row in contract.get("validatorResultRows", []):
        if row.get("fixture") != fixture:
            continue
        payload = {
            "status": "pass",
            "mode": "preflight-validate",
            "fixture": fixture,
            "validationStatus": row["expectedStatus"],
            "expectedError": row["expectedError"],
            "captureExecutionEnabled": False,
            "artifactWritesAllowed": False,
            "reproCommand": (
                f"python tools/screenshot_smoke.py --preflight-validate --request {repo_relative(request_path)}"
                if request_path
                else f"python tools/screenshot_smoke.py --preflight-validate --fixture {fixture}"
            ),
            "sourceValidatorContract": repo_relative(VALIDATOR_CONTRACT),
        }
        if request_path:
            payload["request"] = repo_relative(request_path)
        return 0, payload
    return 1, {"status": "fail", "errors": [f"unknown preflight fixture: {fixture}"]}


def preflight_validate_request(request: Path) -> tuple[int, dict]:
    path = request if request.is_absolute() else ROOT / request
    if not path.exists():
        return 1, {"status": "fail", "errors": [f"missing preflight request: {repo_relative(path)}"]}
    data = load_json(path)
    if data.get("captureExecutionEnabled") is not False or data.get("artifactWritesAllowed") is not False:
        return 1, {"status": "fail", "errors": ["preflight request must not enable capture execution or artifact writes"]}
    fixture = data.get("fixture")
    if not isinstance(fixture, str) or not fixture:
        return 1, {"status": "fail", "errors": ["preflight request fixture must be a non-empty string"]}
    return preflight_validate_fixture(fixture, path)


def preflight_validate_batch(batch: Path) -> tuple[int, dict]:
    path = batch if batch.is_absolute() else ROOT / batch
    if not path.exists():
        return 1, {"status": "fail", "errors": [f"missing preflight request batch: {repo_relative(path)}"]}
    data = load_json(path)
    if data.get("captureExecutionEnabled") is not False or data.get("artifactWritesAllowed") is not False:
        return 1, {"status": "fail", "errors": ["preflight request batch must not enable capture execution or artifact writes"]}
    requests = data.get("requests")
    if not isinstance(requests, list) or not requests:
        return 1, {"status": "fail", "errors": ["preflight request batch requests must be a non-empty list"]}
    rows: list[dict] = []
    errors: list[str] = []
    for request in requests:
        if not isinstance(request, str) or not request:
            errors.append("preflight request batch entries must be non-empty strings")
            continue
        request_code, request_payload = preflight_validate_request(Path(request))
        if request_code != 0:
            errors.extend(request_payload.get("errors", [f"failed request: {request}"]))
            continue
        rows.append(request_payload)
    if errors:
        return 1, {"status": "fail", "errors": errors}
    fail_rows = [row for row in rows if row["validationStatus"] == "fail"]
    payload = {
        "status": "pass",
        "mode": "preflight-validate",
        "batch": repo_relative(path),
        "validationStatus": "fail" if fail_rows else "pass",
        "expectedError": "batch-contained-request-validation-failures" if fail_rows else "",
        "captureExecutionEnabled": False,
        "artifactWritesAllowed": False,
        "reproCommand": f"python tools/screenshot_smoke.py --preflight-validate --batch {repo_relative(path)}",
        "counts": {
            "total": len(rows),
            "passed": sum(1 for row in rows if row["validationStatus"] == "pass"),
            "failed": len(fail_rows),
        },
        "rows": rows,
    }
    return 0, payload


def main() -> int:
    parser = argparse.ArgumentParser(description="List and dry-run screenshot smoke command matrix rows.")
    parser.add_argument("--list-matrix", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--preflight-validate", action="store_true")
    parser.add_argument("--fixture")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--batch", type=Path)
    parser.add_argument("--backend")
    parser.add_argument("--viewport")
    parser.add_argument("--scenario")
    parser.add_argument("--mode")
    parser.add_argument("--matrix", type=Path, default=None)
    args = parser.parse_args()
    selected_modes = sum(1 for selected in (args.list_matrix, args.dry_run, args.preflight_validate) if selected)
    if selected_modes == 0:
        parser.error("expected --list-matrix, --dry-run, or --preflight-validate")
    if selected_modes > 1:
        parser.error("choose only one of --list-matrix, --dry-run, or --preflight-validate")
    if args.preflight_validate:
        selected_preflight_inputs = sum(1 for selected in (args.fixture, args.request, args.batch) if selected)
        if selected_preflight_inputs != 1:
            parser.error("--preflight-validate requires exactly one of --fixture, --request, or --batch")
        if args.batch:
            returncode, payload = preflight_validate_batch(args.batch)
        elif args.request:
            returncode, payload = preflight_validate_request(args.request)
        else:
            returncode, payload = preflight_validate_fixture(args.fixture)
        print(json.dumps(payload, indent=2))
        return returncode

    source_path = args.matrix if args.matrix else None
    report, errors = load_valid_report(source_path or ROOT / "data" / "render-graph" / "developer-tools-screenshot-smoke-command-matrix.json")
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    rows = filtered_rows(report, args.backend, args.viewport, args.scenario, args.mode)
    if not rows:
        print(json.dumps({"status": "fail", "errors": ["no screenshot smoke command matrix rows matched filters"]}, indent=2))
        return 1
    if any(row["executableNow"] for row in rows):
        print(json.dumps({"status": "fail", "errors": ["matched rows must remain non-executable"]}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "mode": "list-matrix" if args.list_matrix else "dry-run",
        "count": len(rows),
        "rows": rows,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
