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
else:
    from .roadmap_common import DEFAULT_MANIFEST, ROOT, load_roadmap, repo_relative


def require_list(path: str, value: Any, errors: list[str], *, non_empty: bool = True) -> list[Any]:
    if not isinstance(value, list) or (non_empty and not value):
        errors.append(f"{path} must be a {'non-empty ' if non_empty else ''}array")
        return []
    return value


def validate_unique(path: str, values: list[str], errors: list[str]) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            errors.append(f"{path} contains duplicate id: {value}")
        seen.add(value)


def require_roster_refs(path: str, ids: Any, roster_ids: set[str], errors: list[str]) -> None:
    for owner in require_list(path, ids, errors):
        if not isinstance(owner, str) or not owner:
            errors.append(f"{path} entries must be non-empty strings")
        elif owner not in roster_ids:
            errors.append(f"{path} references unknown roster id: {owner}")


def validate_mapping(path: str, mapping: Any, policy: dict[str, Any], errors: list[str]) -> None:
    required_backends = policy["crossApiMapping"]["requiredBackends"]
    allowed_statuses = set(policy["crossApiMapping"]["allowedStatuses"])
    unsupported_fields = policy["crossApiMapping"]["unsupportedRequiredFields"]
    if not isinstance(mapping, dict):
        errors.append(f"{path}.rosettaMappings must be an object")
        return
    for backend in required_backends:
        entry = mapping.get(backend)
        if not isinstance(entry, dict):
            errors.append(f"{path}.rosettaMappings missing backend: {backend}")
            continue
        status = entry.get("status")
        if status not in allowed_statuses:
            errors.append(f"{path}.rosettaMappings.{backend}.status is invalid: {status}")
        if status == "unsupported":
            for field in unsupported_fields:
                if not isinstance(entry.get(field), str) or not entry[field]:
                    errors.append(f"{path}.rosettaMappings.{backend} unsupported mapping missing {field}")


def collect_milestones(phases: list[dict[str, Any]], errors: list[str]) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    milestones: dict[str, dict[str, Any]] = {}
    milestone_phase_index: dict[str, int] = {}
    for phase in phases:
        phase_index = phase.get("index")
        for milestone in phase.get("milestones", []):
            milestone_id = milestone.get("id")
            if not isinstance(milestone_id, str) or not milestone_id:
                errors.append(f"{phase.get('id')}.milestones contains milestone without id")
                continue
            if milestone_id in milestones:
                errors.append(f"milestone id is duplicated: {milestone_id}")
                continue
            milestones[milestone_id] = milestone
            milestone_phase_index[milestone_id] = phase_index
    return milestones, milestone_phase_index


def detect_cycles(nodes: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str, stack: list[str]) -> None:
        if node_id in visited:
            return
        if node_id in visiting:
            cycle = " -> ".join([*stack, node_id])
            errors.append(f"dependency cycle detected: {cycle}")
            return
        visiting.add(node_id)
        for dependency in nodes[node_id].get("dependencies", []):
            if dependency in nodes:
                visit(dependency, [*stack, node_id])
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id, [])
    return errors


def validate_phase_order(nodes: dict[str, dict[str, Any]], item_phase_index: dict[str, int], errors: list[str]) -> None:
    for item_id, item in nodes.items():
        item_phase = item_phase_index[item_id]
        for dependency in item.get("dependencies", []):
            if dependency not in item_phase_index:
                errors.append(f"{item_id} depends on unknown item: {dependency}")
                continue
            if item_phase_index[dependency] > item_phase:
                errors.append(f"{item_id} depends on later-phase item: {dependency}")


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    roster_members = data.get("roster", {}).get("members", [])
    roster_ids = {member.get("id") for member in roster_members if isinstance(member, dict)}
    if not roster_ids:
        errors.append("roster.members must define at least one member")
    validate_unique("roster.members", [item for item in roster_ids if isinstance(item, str)], errors)
    for required_id in ("nhanish", "graphics-developer", "qa-lead", "tools-engineer", "docs-engineer"):
        if required_id not in roster_ids:
            errors.append(f"roster missing required member: {required_id}")

    policy = data.get("policy", {})
    readiness_tiers = set(policy.get("readinessTiers", []))
    allowed_normal_readiness = set(policy.get("normalPhaseAllowedReadiness", []))
    if "experimental" in allowed_normal_readiness:
        errors.append("normalPhaseAllowedReadiness must not include experimental")
    if not {"core", "broad", "optional", "experimental", "rejected"}.issubset(readiness_tiers):
        errors.append("policy.readinessTiers must include core, broad, optional, experimental, rejected")

    rejected_by_id = {item.get("id"): item for item in policy.get("rejectedFeatures", []) if isinstance(item, dict)}
    for feature_id in ("ray-tracing", "mesh-shaders", "metal-backend", "moltenvk"):
        feature = rejected_by_id.get(feature_id)
        if not feature:
            errors.append(f"policy.rejectedFeatures missing required rejected feature: {feature_id}")
            continue
        if feature.get("readiness") != "rejected":
            errors.append(f"policy.rejectedFeatures.{feature_id} must be readiness rejected")
        for field in ("reason", "reviewPolicy", "reviewTrigger"):
            if not isinstance(feature.get(field), str) or not feature[field]:
                errors.append(f"policy.rejectedFeatures.{feature_id} missing {field}")

    phases = data.get("phases", [])
    if not isinstance(phases, list) or len(phases) != 14:
        errors.append("phases must contain exactly 14 phases")
        phases = []
    phase_ids = [phase.get("id") for phase in phases if isinstance(phase, dict)]
    validate_unique("phases", [item for item in phase_ids if isinstance(item, str)], errors)
    expected_indexes = list(range(len(phases)))
    actual_indexes = [phase.get("index") for phase in phases]
    if actual_indexes != expected_indexes:
        errors.append(f"phase indexes must be contiguous starting at 0: {actual_indexes}")

    for phase in phases:
        phase_path = phase.get("id", "phase<?>")
        require_roster_refs(f"{phase_path}.owners", phase.get("owners"), roster_ids, errors)
        require_roster_refs(f"{phase_path}.reviewers", phase.get("reviewers"), roster_ids, errors)
        require_roster_refs(f"{phase_path}.qaOwners", phase.get("qaOwners"), roster_ids, errors)
        readiness = phase.get("readiness")
        if readiness not in readiness_tiers:
            errors.append(f"{phase_path}.readiness is invalid: {readiness}")
        elif readiness not in allowed_normal_readiness:
            errors.append(f"{phase_path}.readiness is not allowed in normal phases: {readiness}")

    milestones, milestone_phase_index = collect_milestones(phases, errors)
    errors.extend(detect_cycles(milestones))
    validate_phase_order(milestones, milestone_phase_index, errors)
    for milestone_id, milestone in milestones.items():
        require_roster_refs(f"{milestone_id}.owners", milestone.get("owners"), roster_ids, errors)
        require_roster_refs(f"{milestone_id}.reviewers", milestone.get("reviewers"), roster_ids, errors)
        require_roster_refs(f"{milestone_id}.qaOwners", milestone.get("qaOwners"), roster_ids, errors)
        readiness = milestone.get("readiness")
        if readiness not in readiness_tiers:
            errors.append(f"{milestone_id}.readiness is invalid: {readiness}")
        elif readiness not in allowed_normal_readiness:
            errors.append(f"{milestone_id}.readiness is not allowed in normal phases: {readiness}")
        if not milestone.get("acceptanceGates"):
            errors.append(f"{milestone_id}.acceptanceGates must be non-empty")
        validate_mapping(milestone_id, milestone.get("rosettaMappings"), policy, errors)

    features = data.get("features", [])
    feature_by_id = {feature.get("id"): feature for feature in features if isinstance(feature, dict)}
    feature_phase_index: dict[str, int] = {}
    phase_index_by_id = {phase.get("id"): phase.get("index") for phase in phases}
    for feature_id, feature in feature_by_id.items():
        phase_id = feature.get("phase")
        if phase_id not in phase_index_by_id:
            errors.append(f"{feature_id}.phase references unknown phase: {phase_id}")
            continue
        feature_phase_index[feature_id] = phase_index_by_id[phase_id]
        require_roster_refs(f"{feature_id}.owners", feature.get("owners"), roster_ids, errors)
        require_roster_refs(f"{feature_id}.reviewers", feature.get("reviewers"), roster_ids, errors)
        require_roster_refs(f"{feature_id}.qaOwners", feature.get("qaOwners"), roster_ids, errors)
        readiness = feature.get("readiness")
        if readiness not in readiness_tiers:
            errors.append(f"{feature_id}.readiness is invalid: {readiness}")
        elif readiness not in allowed_normal_readiness:
            errors.append(f"{feature_id}.readiness is not allowed in normal phases: {readiness}")
    errors.extend(detect_cycles(feature_by_id))
    validate_phase_order(feature_by_id, feature_phase_index, errors)

    glossary_terms = data.get("glossary", {}).get("terms", [])
    if not glossary_terms:
        errors.append("glossary.terms must be non-empty")
    for term in glossary_terms:
        for backend in policy.get("crossApiMapping", {}).get("requiredBackends", []):
            if backend not in term.get("apiEquivalents", {}):
                errors.append(f"glossary term {term.get('id')} missing API equivalent: {backend}")

    terminology = data.get("terminology", {})
    scan = terminology.get("scan", {})
    if not scan.get("include"):
        errors.append("terminology.scan.include must be non-empty")
    seen_forbidden: set[str] = set()
    for index, rule in enumerate(terminology.get("preferredSpellings", [])):
        canonical = rule.get("canonical")
        forbidden = rule.get("forbidden", [])
        if not canonical:
            errors.append(f"terminology.preferredSpellings[{index}].canonical must be non-empty")
        if not forbidden:
            errors.append(f"terminology.preferredSpellings[{index}].forbidden must be non-empty")
        if canonical in forbidden:
            errors.append(f"terminology.preferredSpellings[{index}] forbids its canonical spelling: {canonical}")
        for term in forbidden:
            if term in seen_forbidden:
                errors.append(f"terminology preferred spelling duplicate forbidden term: {term}")
            seen_forbidden.add(term)
    coverage = terminology.get("requiredGlossaryCoverage", {})
    if not coverage.get("paths"):
        errors.append("terminology.requiredGlossaryCoverage.paths must be non-empty")

    taxonomy = data.get("qaTaxonomy", {})
    for key in ("severity", "priority", "confidence", "categories", "auditTrailRequired"):
        if not taxonomy.get(key):
            errors.append(f"qaTaxonomy.{key} must be non-empty")

    schema_stubs = data.get("schemaStubs", {})
    for key in ("capabilityTruthTable", "artifactManifest", "shaderInterface"):
        stub = schema_stubs.get(key)
        if not isinstance(stub, dict):
            errors.append(f"schemaStubs.{key} must be defined")
            continue
        schema_path = ROOT / stub.get("schemaPath", "")
        if not schema_path.exists():
            errors.append(f"schemaStubs.{key}.schemaPath does not exist: {stub.get('schemaPath')}")
        if not stub.get("requiredFields"):
            errors.append(f"schemaStubs.{key}.requiredFields must be non-empty")

    task_export = data.get("taskExport", {})
    if task_export:
        allowed_statuses = set(task_export.get("allowedStatuses", []))
        default_status = task_export.get("defaultStatus")
        if default_status not in allowed_statuses:
            errors.append(f"taskExport.defaultStatus is not in allowedStatuses: {default_status}")
        status_overrides = task_export.get("statusOverrides", {})
        if not isinstance(status_overrides, dict):
            errors.append("taskExport.statusOverrides must be an object")
        else:
            known_task_ids = {feature["id"] for feature in data["features"]}
            for phase in data["phases"]:
                known_task_ids.update(milestone["id"] for milestone in phase["milestones"])
            for item_id, status in status_overrides.items():
                if item_id not in known_task_ids:
                    errors.append(f"taskExport.statusOverrides references unknown task: {item_id}")
                if status not in allowed_statuses:
                    errors.append(f"taskExport.statusOverrides.{item_id} has invalid status: {status}")
        priority_by_readiness = task_export.get("priorityByReadiness", {})
        missing_priorities = sorted(allowed_normal_readiness - set(priority_by_readiness))
        if missing_priorities:
            errors.append(f"taskExport.priorityByReadiness missing readiness tiers: {', '.join(missing_priorities)}")
        outputs = task_export.get("outputs", {})
        for key in ("markdown", "json"):
            if not isinstance(outputs.get(key), str) or not outputs[key]:
                errors.append(f"taskExport.outputs.{key} must be non-empty")
        required_fields = set(task_export.get("requiredFields", []))
        for field in ("id", "title", "type", "status", "priority", "source"):
            if field not in required_fields:
                errors.append(f"taskExport.requiredFields missing {field}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    manifest_path = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest
    data, load_errors = load_roadmap(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "manifest": repo_relative(manifest_path), "errors": errors}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "manifest": repo_relative(manifest_path),
        "phases": len(data["phases"]),
        "features": len(data["features"]),
        "docs": len(data["manifest"]["generatedDocs"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
