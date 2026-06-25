#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.roadmap.roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from tools.roadmap.validate_roadmap import validate
else:
    from .roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from .validate_roadmap import validate


def task_priority(readiness: str, config: dict[str, Any]) -> str:
    return config["priorityByReadiness"][readiness]


def task_source(path: str, item_id: str) -> dict[str, str]:
    return {
        "kind": "roadmap-data",
        "path": path,
        "id": item_id,
    }


def task_status(item_id: str, config: dict[str, Any]) -> str:
    return config.get("statusOverrides", {}).get(item_id, config["defaultStatus"])


def milestone_tasks(data: dict[str, Any]) -> list[dict[str, Any]]:
    config = data["taskExport"]
    tasks: list[dict[str, Any]] = []
    for phase in data["phases"]:
        for milestone in phase["milestones"]:
            tasks.append({
                "id": milestone["id"],
                "title": milestone["name"],
                "type": config["taskTypes"]["milestone"],
                "phase": phase["id"],
                "phaseIndex": phase["index"],
                "phaseName": phase["name"],
                "status": task_status(milestone["id"], config),
                "priority": task_priority(milestone["readiness"], config),
                "readiness": milestone["readiness"],
                "owners": milestone["owners"],
                "reviewers": milestone["reviewers"],
                "qaOwners": milestone["qaOwners"],
                "dependencies": milestone["dependencies"],
                "deliverables": milestone["deliverables"],
                "acceptanceGates": milestone["acceptanceGates"],
                "source": task_source("data/roadmap/phases.json", milestone["id"]),
            })
    return tasks


def feature_tasks(data: dict[str, Any]) -> list[dict[str, Any]]:
    config = data["taskExport"]
    phase_by_id = {phase["id"]: phase for phase in data["phases"]}
    tasks: list[dict[str, Any]] = []
    for feature in data["features"]:
        phase = phase_by_id[feature["phase"]]
        tasks.append({
            "id": feature["id"],
            "title": feature["name"],
            "type": config["taskTypes"]["feature"],
            "phase": feature["phase"],
            "phaseIndex": phase["index"],
            "phaseName": phase["name"],
            "status": task_status(feature["id"], config),
            "priority": task_priority(feature["readiness"], config),
            "readiness": feature["readiness"],
            "category": feature["category"],
            "owners": feature["owners"],
            "reviewers": feature["reviewers"],
            "qaOwners": feature["qaOwners"],
            "dependencies": feature["dependencies"],
            "deliverables": [],
            "acceptanceGates": feature["acceptanceGates"],
            "source": task_source("data/roadmap/features.json", feature["id"]),
        })
    return tasks


def build_backlog(data: dict[str, Any]) -> dict[str, Any]:
    tasks = [*milestone_tasks(data), *feature_tasks(data)]
    tasks.sort(key=lambda task: (task["phaseIndex"], task["type"], task["id"]))
    return {
        "sourceOfTruth": data["taskExport"]["sourceOfTruth"],
        "generatedFrom": [
            "data/roadmap/manifest.json",
            "data/roadmap/phases.json",
            "data/roadmap/features.json",
            "data/roadmap/task-export.json",
        ],
        "tasks": tasks,
    }


def validate_backlog(backlog: dict[str, Any], data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = set(data["taskExport"]["requiredFields"])
    allowed_statuses = set(data["taskExport"]["allowedStatuses"])
    task_ids = [task["id"] for task in backlog["tasks"]]
    known_ids = set(task_ids)
    if len(task_ids) != len(known_ids):
        errors.append("task backlog contains duplicate task ids")
    for item_id, status in data["taskExport"].get("statusOverrides", {}).items():
        if item_id not in known_ids:
            errors.append(f"taskExport.statusOverrides references non-exported task: {item_id}")
        if status not in allowed_statuses:
            errors.append(f"taskExport.statusOverrides.{item_id} has invalid status: {status}")
    for task in backlog["tasks"]:
        missing = sorted(field for field in required if field not in task)
        if missing:
            errors.append(f"{task.get('id', '<unknown>')} missing required fields: {', '.join(missing)}")
        if task.get("status") not in allowed_statuses:
            errors.append(f"{task['id']} has invalid status: {task.get('status')}")
        for dependency in task.get("dependencies", []):
            if dependency not in known_ids:
                errors.append(f"{task['id']} depends on non-exported task: {dependency}")
    return errors


def render_markdown(backlog: dict[str, Any]) -> str:
    lines = [
        "# Roadmap Task Backlog",
        "",
        "Generated from `data/roadmap`. Do not hand-edit.",
        "",
        f"- Source of truth: `{backlog['sourceOfTruth']}`",
        f"- Task count: {len(backlog['tasks'])}",
        "",
        "| ID | Type | Phase | Status | Priority | Owners | Dependencies | Acceptance gates |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for task in backlog["tasks"]:
        dependencies = ", ".join(f"`{item}`" for item in task["dependencies"]) if task["dependencies"] else "none"
        gates = ", ".join(f"`{item}`" for item in task["acceptanceGates"])
        owners = ", ".join(f"`{item}`" for item in task["owners"])
        lines.append(
            f"| `{task['id']}` {task['title']} | `{task['type']}` | {task['phaseIndex']}. {task['phaseName']} | "
            f"`{task['status']}` | `{task['priority']}` | {owners} | {dependencies} | {gates} |"
        )
    return "\n".join(lines) + "\n"


def output_paths(data: dict[str, Any]) -> dict[str, Path]:
    base_dir = DEFAULT_MANIFEST.parent
    return {
        "markdown": (base_dir / data["taskExport"]["outputs"]["markdown"]).resolve(),
        "json": (base_dir / data["taskExport"]["outputs"]["json"]).resolve(),
    }


def generated_outputs(data: dict[str, Any]) -> dict[Path, str]:
    backlog = build_backlog(data)
    errors = validate_backlog(backlog, data)
    if errors:
        raise ValueError("\n".join(errors))
    paths = output_paths(data)
    return {
        paths["markdown"]: render_markdown(backlog),
        paths["json"]: json.dumps(backlog, indent=2) + "\n",
    }


def write_outputs(outputs: dict[Path, str], check: bool) -> list[str]:
    stale: list[str] = []
    for path, content in outputs.items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(repo_relative(path))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return stale


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_roadmap(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        outputs = generated_outputs(data)
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    backlog = build_backlog(data)
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "tasks": len(backlog["tasks"]),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
