#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.roadmap.generate_roadmap_tasks import build_backlog
    from tools.roadmap.roadmap_common import ROOT, load_roadmap, repo_relative
    from tools.roadmap.validate_roadmap import validate
else:
    from .generate_roadmap_tasks import build_backlog
    from .roadmap_common import ROOT, load_roadmap, repo_relative
    from .validate_roadmap import validate


DEFAULT_CONFIG = ROOT / "data" / "github" / "project-scaffold.json"


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_config(config: dict[str, Any], backlog: dict[str, Any], allowed_statuses: set[str]) -> list[str]:
    project = config.get("githubProject", {})
    errors: list[str] = []
    labels = project.get("labels", [])
    label_names = [label.get("name") for label in labels]
    if len(label_names) != len(set(label_names)):
        errors.append("githubProject.labels names must be unique")
    columns = project.get("columns", [])
    column_ids = [column.get("id") for column in columns]
    if len(column_ids) != len(set(column_ids)):
        errors.append("githubProject.columns ids must be unique")
    mapped_statuses = {
        status
        for column in columns
        for status in column.get("mappedStatuses", [])
    }
    include_statuses = set(project.get("issueExport", {}).get("includeStatuses", []))
    unknown_mapped = sorted(mapped_statuses - allowed_statuses)
    if unknown_mapped:
        errors.append(f"githubProject.columns mapped unknown task statuses: {', '.join(unknown_mapped)}")
    unknown_included = sorted(include_statuses - allowed_statuses)
    if unknown_included:
        errors.append(f"githubProject.issueExport includes unknown task statuses: {', '.join(unknown_included)}")
    if project.get("project", {}).get("defaultColumn") not in column_ids:
        errors.append("githubProject.project.defaultColumn must match a configured column id")
    return errors


def label_index(config: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {label["name"]: label for label in config["githubProject"]["labels"]}


def phase_label(task: dict[str, Any]) -> str:
    return f"phase:{task['phase']}"


def issue_labels(task: dict[str, Any], config: dict[str, Any]) -> list[str]:
    issue_export = config["githubProject"]["issueExport"]
    labels: list[str] = []
    if issue_export["statusLabels"]:
        labels.append(f"status:{task['status']}")
    if issue_export["priorityLabels"]:
        labels.append(f"priority:{task['priority']}")
    if issue_export["typeLabels"]:
        labels.append(f"type:{task['type']}")
    if issue_export["categoryLabels"] and "category" in task:
        labels.append(f"area:{task['category']}")
    if issue_export["phaseLabels"]:
        labels.append(phase_label(task))
    return labels


def column_for_status(status: str, config: dict[str, Any]) -> str:
    project = config["githubProject"]
    for column in project["columns"]:
        if status in column["mappedStatuses"]:
            return column["id"]
    return project["project"]["defaultColumn"]


def issue_body(task: dict[str, Any]) -> str:
    dependencies = ", ".join(f"`{item}`" for item in task["dependencies"]) if task["dependencies"] else "none"
    gates = ", ".join(f"`{item}`" for item in task["acceptanceGates"]) if task["acceptanceGates"] else "none"
    owners = ", ".join(f"`{item}`" for item in task["owners"])
    reviewers = ", ".join(f"`{item}`" for item in task["reviewers"])
    qa_owners = ", ".join(f"`{item}`" for item in task["qaOwners"])
    return "\n".join([
        "Generated from `docs/roadmap/task-backlog.json`. Do not hand-edit after import without syncing roadmap data.",
        "",
        f"- Source task: `{task['id']}`",
        f"- Type: `{task['type']}`",
        f"- Phase: `{task['phase']}` {task['phaseIndex']}. {task['phaseName']}",
        f"- Status: `{task['status']}`",
        f"- Priority: `{task['priority']}`",
        f"- Readiness: `{task['readiness']}`",
        f"- Owners: {owners}",
        f"- Reviewers: {reviewers}",
        f"- QA owners: {qa_owners}",
        f"- Dependencies: {dependencies}",
        f"- Acceptance gates: {gates}",
        f"- Source: `{task['source']['path']}#{task['source']['id']}`",
        "",
    ])


def labels_payload(config: dict[str, Any], backlog: dict[str, Any]) -> list[dict[str, str]]:
    configured = list(config["githubProject"]["labels"])
    existing = {label["name"] for label in configured}
    dynamic: list[dict[str, str]] = []
    for category in sorted({task["category"] for task in backlog["tasks"] if "category" in task}):
        name = f"area:{category}"
        if name not in existing:
            dynamic.append({
                "name": name,
                "color": "ededed",
                "description": f"Roadmap category {category}.",
            })
            existing.add(name)
    for phase in sorted({task["phase"] for task in backlog["tasks"]}):
        name = f"phase:{phase}"
        if name not in existing:
            dynamic.append({
                "name": name,
                "color": "bfd4f2",
                "description": f"Roadmap phase {phase}.",
            })
            existing.add(name)
    return [*configured, *dynamic]


def issues_payload(config: dict[str, Any], backlog: dict[str, Any]) -> list[dict[str, Any]]:
    include_statuses = set(config["githubProject"]["issueExport"]["includeStatuses"])
    issues: list[dict[str, Any]] = []
    for task in backlog["tasks"]:
        if task["status"] not in include_statuses:
            continue
        issues.append({
            "sourceTaskId": task["id"],
            "title": f"[{task['phase']}] {task['title']}",
            "body": issue_body(task),
            "labels": issue_labels(task, config),
            "projectColumn": column_for_status(task["status"], config),
            "assignees": [],
        })
    return issues


def project_payload(config: dict[str, Any], backlog: dict[str, Any]) -> dict[str, Any]:
    project = config["githubProject"]["project"]
    columns = config["githubProject"]["columns"]
    return {
        "title": project["title"],
        "description": project["description"],
        "columns": columns,
        "sourceBacklog": "docs/roadmap/task-backlog.json",
        "taskCount": len(backlog["tasks"]),
        "issueSeedCount": len(issues_payload(config, backlog)),
    }


def render_summary(config: dict[str, Any], backlog: dict[str, Any]) -> str:
    project = project_payload(config, backlog)
    labels = labels_payload(config, backlog)
    issues = issues_payload(config, backlog)
    lines = [
        "# GitHub Project Scaffold",
        "",
        "Generated from `data/github/project-scaffold.json` and `docs/roadmap/task-backlog.json`. Do not hand-edit.",
        "",
        f"- Project: `{project['title']}`",
        f"- Columns: {len(project['columns'])}",
        f"- Labels: {len(labels)}",
        f"- Seed issues: {len(issues)}",
        f"- Source tasks: {len(backlog['tasks'])}",
        "",
        "## Columns",
        "",
    ]
    for column in project["columns"]:
        mapped = ", ".join(f"`{status}`" for status in column["mappedStatuses"]) if column["mappedStatuses"] else "unmapped fallback"
        lines.append(f"- `{column['id']}` {column['name']}: {mapped}")
    lines.extend(["", "## Seed Issues", ""])
    for issue in issues:
        labels_text = ", ".join(f"`{label}`" for label in issue["labels"])
        lines.append(f"- `{issue['sourceTaskId']}` -> `{issue['projectColumn']}`: {issue['title']} ({labels_text})")
    return "\n".join(lines) + "\n"


def generated_outputs(config: dict[str, Any], backlog: dict[str, Any], allowed_statuses: set[str]) -> dict[Path, str]:
    errors = validate_config(config, backlog, allowed_statuses)
    if errors:
        raise ValueError("\n".join(errors))
    output_config = config["githubProject"]["outputs"]
    base_dir = DEFAULT_CONFIG.parent
    labels = labels_payload(config, backlog)
    issues = issues_payload(config, backlog)
    project = project_payload(config, backlog)
    return {
        (base_dir / output_config["summary"]).resolve(): render_summary(config, backlog),
        (base_dir / output_config["labels"]).resolve(): json.dumps(labels, indent=2) + "\n",
        (base_dir / output_config["project"]).resolve(): json.dumps(project, indent=2) + "\n",
        (base_dir / output_config["issues"]).resolve(): json.dumps(issues, indent=2) + "\n",
    }


def write_outputs(outputs: dict[Path, str], check: bool) -> list[str]:
    stale: list[str] = []
    for path, content in outputs.items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                stale.append(repo_relative(path))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return stale


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    roadmap, load_errors = load_roadmap()
    errors = [*load_errors, *validate(roadmap)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    backlog = build_backlog(roadmap)
    config = load_config(config_path)
    try:
        outputs = generated_outputs(config, backlog, set(roadmap["taskExport"]["allowedStatuses"]))
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    stale = write_outputs(outputs, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "labels": len(labels_payload(config, backlog)),
        "issues": len(issues_payload(config, backlog)),
        "outputs": [repo_relative(path) for path in outputs],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
