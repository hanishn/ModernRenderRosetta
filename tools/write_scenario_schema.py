#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import run_scenario


def schema_doc_path() -> Path:
    return run_scenario.repo_root() / run_scenario.SCENARIO_SCHEMA_DOC_PATH


def check_schema_reference(path: Path) -> list[str]:
    expected = run_scenario.scenario_schema_reference()
    if not path.exists():
        return [f"missing schema reference: {path}"]
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        return [f"schema reference is stale: {path}"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the checked-in schema reference is stale")
    args = parser.parse_args()

    path = schema_doc_path()
    if args.check:
        errors = check_schema_reference(path)
        if errors:
            for error in errors:
                print(error)
            return 1
        print(f"schema reference is current: {path}")
        return 0

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(run_scenario.scenario_schema_reference(), encoding="utf-8")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
