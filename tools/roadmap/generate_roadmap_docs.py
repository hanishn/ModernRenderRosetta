#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.roadmap.roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from tools.roadmap.validate_roadmap import validate
else:
    from .roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative
    from .validate_roadmap import validate


def line_list(values: list[str]) -> list[str]:
    return [f"- {value}" for value in values]


BACKEND_LABELS = {
    "vulkan": "Vulkan",
    "dx12": "DX12",
    "webgpu": "WebGPU",
}


def backend_list(backends: list[str]) -> str:
    return ", ".join(BACKEND_LABELS.get(backend, backend) for backend in backends)


def code_list(values: list[str]) -> str:
    return ", ".join(f"`{value}`" for value in values)


def markdown_document(lines: list[str]) -> str:
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


def render_roadmap_summary(data: dict) -> str:
    lines = [
        "# Roadmap Summary",
        "",
        "Generated from `data/roadmap`. Do not hand-edit.",
        "",
        "## Backend Roles",
        "",
        f"- Vulkan: {data['policy']['identity']['vulkanRole']}",
        f"- WebGPU: {data['policy']['identity']['webgpuRole']}",
        f"- DirectX 12: {data['policy']['identity']['dx12Role']}",
        "",
        "## Phases",
        "",
    ]
    for phase in data["phases"]:
        lines.extend([
            f"### {phase['index']}. {phase['name']}",
            "",
            phase["focus"],
            "",
            f"- Readiness: `{phase['readiness']}`",
            f"- Owners: {', '.join(phase['owners'])}",
            f"- Reviewers: {', '.join(phase['reviewers'])}",
            f"- QA owners: {', '.join(phase['qaOwners'])}",
            "",
            "Milestones:",
        ])
        for milestone in phase["milestones"]:
            lines.append(f"- `{milestone['id']}`: {milestone['name']} ({code_list(milestone['acceptanceGates'])})")
        lines.append("")
    return markdown_document(lines)


def render_commercial_policy(data: dict) -> str:
    policy = data["policy"]
    lines = [
        "# Commercial Feature Policy",
        "",
        "Generated from `data/roadmap/policy.json`. Do not hand-edit.",
        "",
        "## Hard Rules",
        "",
        *line_list(policy["hardRules"]),
        "",
        "## Readiness Tiers",
        "",
        *[f"- `{tier}`" for tier in policy["readinessTiers"]],
        "",
        "## Rejected Features",
        "",
    ]
    for feature in policy["rejectedFeatures"]:
        lines.extend([
            f"### {feature['name']}",
            "",
            f"- ID: `{feature['id']}`",
            f"- Readiness: `{feature['readiness']}`",
            f"- Reason: {feature['reason']}",
            f"- Review policy: `{feature['reviewPolicy']}`",
            f"- Review trigger: {feature['reviewTrigger']}",
            "",
        ])
    lines.extend([
        "## Platform Tiers",
        "",
    ])
    for platform in policy["platformTiers"]:
        lines.append(f"- `{platform['tier']}` `{platform['platform']}`: {backend_list(platform['backends'])}")
    return markdown_document(lines)


def render_agent_workflow_contract(data: dict) -> str:
    qa = data["qaTaxonomy"]
    policy = data["policy"]
    lines = [
        "# Agent Workflow Contract",
        "",
        "Generated from roadmap policy and QA taxonomy. Do not hand-edit.",
        "",
        "## Required Evidence",
        "",
        *line_list(policy["qaEvidenceDefaults"]["required"]),
        "",
        "## Failure Taxonomy",
        "",
        f"- Severity: {', '.join(qa['severity'])}",
        f"- Priority: {', '.join(qa['priority'])}",
        f"- Confidence: {', '.join(qa['confidence'])}",
        f"- Root cause status: {', '.join(qa['rootCauseStatus'])}",
        "",
        "## Artifact Layout",
        "",
    ]
    for key, value in policy["artifactLayout"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend([
        "",
        "## Categories",
        "",
    ])
    for category in qa["categories"]:
        lines.append(f"- `{category['id']}`: {category['name']}")
    return markdown_document(lines)


def render_rosetta_overview(data: dict) -> str:
    policy = data["policy"]
    lines = [
        "# Rosetta Overview",
        "",
        "Generated from roadmap phase mappings and glossary. Do not hand-edit.",
        "",
        "## Mapping Policy",
        "",
        f"- Rosetta mapping required backends: {backend_list(policy['crossApiMapping']['requiredBackends'])}",
        f"- Allowed statuses: {code_list(policy['crossApiMapping']['allowedStatuses'])}",
        f"- Unsupported required fields: {code_list(policy['crossApiMapping']['unsupportedRequiredFields'])}",
        "",
        "## Phase Mapping Matrix",
        "",
        "| Phase | Vulkan | DX12 | WebGPU |",
        "|---|---|---|---|",
    ]
    for phase in data["phases"]:
        statuses = {"vulkan": [], "dx12": [], "webgpu": []}
        for milestone in phase["milestones"]:
            for backend in statuses:
                statuses[backend].append(milestone["rosettaMappings"][backend]["status"])
        lines.append(
            f"| {phase['index']}. {phase['name']} | {', '.join(statuses['vulkan'])} | "
            f"{', '.join(statuses['dx12'])} | {', '.join(statuses['webgpu'])} |"
        )
    lines.extend([
        "",
        "## Glossary",
        "",
    ])
    for term in data["glossary"]["terms"]:
        lines.append(f"- `{term['term']}`: {term['definition']}")
    return markdown_document(lines)


def _feature_rows(data: dict) -> list[dict]:
    phase_names = {phase["id"]: f"{phase['index']}. {phase['name']}" for phase in data["phases"]}
    return [
        {
            **feature,
            "phaseName": phase_names.get(feature["phase"], feature["phase"]),
        }
        for feature in data["features"]
    ]


def render_product_roadmap(data: dict) -> str:
    policy = data["policy"]
    lines = [
        "# Product Roadmap View",
        "",
        "Generated from `data/roadmap`. Do not hand-edit.",
        "",
        "## Product Position",
        "",
        f"- Renderer identity: `{policy['identity']['rendererIdentity']}`",
        f"- Shipping baseline: `{policy['identity']['webgpuRole']}`",
        f"- Architecture validator: `{policy['identity']['dx12Role']}`",
        "",
        "## Commercial Guardrails",
        "",
        *line_list(policy["hardRules"]),
        "",
        "## Platform Targets",
        "",
    ]
    for platform in policy["platformTiers"]:
        lines.append(f"- `{platform['tier']}` `{platform['platform']}`: {backend_list(platform['backends'])}")
    lines.extend(["", "## Phase Outcomes", ""])
    for phase in data["phases"]:
        lines.extend([
            f"### {phase['index']}. {phase['name']}",
            "",
            phase["focus"],
            "",
            f"- Readiness: `{phase['readiness']}`",
            f"- Milestones: {len(phase['milestones'])}",
            "",
        ])
    return markdown_document(lines)


def render_engineering_roadmap(data: dict) -> str:
    lines = [
        "# Engineering Roadmap View",
        "",
        "Generated from phase and feature graph data. Do not hand-edit.",
        "",
        "## Feature Dependency Graph",
        "",
        "| Feature | Phase | Readiness | Dependencies | Acceptance gates |",
        "|---|---|---|---|---|",
    ]
    for feature in _feature_rows(data):
        dependencies = ", ".join(feature["dependencies"]) if feature["dependencies"] else "none"
        lines.append(
            f"| `{feature['id']}` {feature['name']} | {feature['phaseName']} | `{feature['readiness']}` | "
            f"{dependencies} | {code_list(feature['acceptanceGates'])} |"
        )
    lines.extend(["", "## Phase Ownership", ""])
    for phase in data["phases"]:
        lines.append(
            f"- `{phase['id']}`: owners={', '.join(phase['owners'])}; reviewers={', '.join(phase['reviewers'])}; "
            f"qa={', '.join(phase['qaOwners'])}"
        )
    return markdown_document(lines)


def render_qa_roadmap(data: dict) -> str:
    qa = data["qaTaxonomy"]
    lines = [
        "# QA Roadmap View",
        "",
        "Generated from QA taxonomy, policy, and roadmap milestones. Do not hand-edit.",
        "",
        "## Required Audit Trail",
        "",
        *line_list(qa["auditTrailRequired"]),
        "",
        "## Triage Fields",
        "",
        f"- Severity: {', '.join(qa['severity'])}",
        f"- Priority: {', '.join(qa['priority'])}",
        f"- Confidence: {', '.join(qa['confidence'])}",
        f"- Root cause status: {', '.join(qa['rootCauseStatus'])}",
        "",
        "## Acceptance Gates by Phase",
        "",
    ]
    for phase in data["phases"]:
        gates = sorted({gate for milestone in phase["milestones"] for gate in milestone["acceptanceGates"]})
        lines.append(f"- `{phase['id']}` {phase['name']}: {code_list(gates)}")
    lines.extend(["", "## QA Categories", ""])
    for category in qa["categories"]:
        lines.append(f"- `{category['id']}`: {category['name']}")
    return markdown_document(lines)


def render_rosetta_backend_matrix(data: dict) -> str:
    lines = [
        "# Rosetta Backend Matrix",
        "",
        "Generated from milestone backend mappings. Do not hand-edit.",
        "",
        "| Milestone | Phase | Vulkan | DX12 | WebGPU |",
        "|---|---|---|---|---|",
    ]
    for phase in data["phases"]:
        for milestone in phase["milestones"]:
            mappings = milestone["rosettaMappings"]
            lines.append(
                f"| `{milestone['id']}` {milestone['name']} | {phase['index']}. {phase['name']} | "
                f"`{mappings['vulkan']['status']}` | `{mappings['dx12']['status']}` | `{mappings['webgpu']['status']}` |"
            )
    return markdown_document(lines)


def render_tutorial_path(data: dict) -> str:
    lines = [
        "# Rosetta Tutorial Path",
        "",
        "Generated from roadmap phases and milestones. Do not hand-edit.",
        "",
        "Each step should become a reproducible tutorial chapter with schema-backed inputs, generated docs, and QA evidence.",
        "",
    ]
    for phase in data["phases"]:
        lines.extend([
            f"## {phase['index']}. {phase['name']}",
            "",
            phase["focus"],
            "",
        ])
        for milestone in phase["milestones"]:
            lines.append(f"- `{milestone['id']}` {milestone['name']}: {code_list(milestone['acceptanceGates'])}")
        lines.append("")
    return markdown_document(lines)


def _status_for(item_id: str, data: dict) -> str:
    return data["taskExport"].get("statusOverrides", {}).get(item_id, data["taskExport"]["defaultStatus"])


def _roadmap_tasks(data: dict) -> list[dict]:
    tasks: list[dict] = []
    for phase in data["phases"]:
        for milestone in phase["milestones"]:
            tasks.append({
                "id": milestone["id"],
                "title": milestone["name"],
                "type": "milestone",
                "phaseIndex": phase["index"],
                "phaseName": phase["name"],
                "status": _status_for(milestone["id"], data),
                "acceptanceGates": milestone["acceptanceGates"],
            })
    phase_by_id = {phase["id"]: phase for phase in data["phases"]}
    for feature in data["features"]:
        phase = phase_by_id[feature["phase"]]
        tasks.append({
            "id": feature["id"],
            "title": feature["name"],
            "type": "feature",
            "phaseIndex": phase["index"],
            "phaseName": phase["name"],
            "status": _status_for(feature["id"], data),
            "acceptanceGates": feature["acceptanceGates"],
        })
    return sorted(tasks, key=lambda task: (task["phaseIndex"], task["type"], task["id"]))


def render_current_status(data: dict) -> str:
    tasks = _roadmap_tasks(data)
    statuses = data["taskExport"]["allowedStatuses"]
    counts = {status: sum(1 for task in tasks if task["status"] == status) for status in statuses}
    active = [task for task in tasks if task["status"] == "in_progress"]
    accepted = [task for task in tasks if task["status"] == "accepted"]
    planned = [task for task in tasks if task["status"] == "planned"]
    lines = [
        "# Current Roadmap Status",
        "",
        "Generated from `data/roadmap`. Do not hand-edit.",
        "",
        "## Summary",
        "",
        *[f"- `{status}`: {counts[status]}" for status in statuses if counts[status]],
        "",
        "## Accepted",
        "",
    ]
    lines.extend(f"- `{task['id']}` {task['title']} ({task['phaseIndex']}. {task['phaseName']})" for task in accepted)
    lines.extend(["", "## In Progress", ""])
    lines.extend(
        f"- `{task['id']}` {task['title']} ({task['phaseIndex']}. {task['phaseName']}): {code_list(task['acceptanceGates'])}"
        for task in active
    )
    lines.extend(["", "## Next Planned", ""])
    for task in planned[:5]:
        lines.append(f"- `{task['id']}` {task['title']} ({task['phaseIndex']}. {task['phaseName']}): {code_list(task['acceptanceGates'])}")
    return markdown_document(lines)


RENDERERS = {
    "roadmap-summary.md": render_roadmap_summary,
    "commercial-policy.md": render_commercial_policy,
    "agent-workflow-contract.md": render_agent_workflow_contract,
    "rosetta-overview.md": render_rosetta_overview,
    "product-roadmap.md": render_product_roadmap,
    "engineering-roadmap.md": render_engineering_roadmap,
    "qa-roadmap.md": render_qa_roadmap,
    "rosetta-backend-matrix.md": render_rosetta_backend_matrix,
    "tutorial-path.md": render_tutorial_path,
    "current-status.md": render_current_status,
}


def generated_outputs(data: dict) -> dict[Path, str]:
    output_dir = (DEFAULT_MANIFEST.parent / data["manifest"]["docOutputDir"]).resolve()
    outputs: dict[Path, str] = {}
    for doc in data["manifest"]["generatedDocs"]:
        path = doc["path"]
        renderer = RENDERERS.get(path)
        if renderer is None:
            continue
        outputs[output_dir / path] = renderer(data)
    return outputs


def missing_renderers(data: dict) -> list[str]:
    return [doc["path"] for doc in data["manifest"]["generatedDocs"] if doc["path"] not in RENDERERS]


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
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_roadmap(manifest_path)
    errors = [*load_errors, *validate(data)]
    missing = missing_renderers(data)
    if missing:
        errors.extend(f"generated doc has no renderer: {path}" for path in missing)
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    stale = write_outputs(generated_outputs(data), args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "outputs": [repo_relative(path) for path in generated_outputs(data)],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
