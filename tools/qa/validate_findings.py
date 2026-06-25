#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_yaml_text(text: str) -> dict[str, Any]:
    proc = subprocess.run(
        ["yq", "-o=json", "e", ".", "-"],
        input=text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise ValueError(proc.stderr.strip())
    data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return data if isinstance(data, dict) else {}


def load_yaml(path: Path) -> dict[str, Any]:
    return load_yaml_text(path.read_text(encoding="utf-8"))


def split_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("unterminated YAML frontmatter")
    frontmatter = load_yaml_text(text[4:end])
    return frontmatter, text[end + 4 :].lstrip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def resolve_repo_path(root: Path, value: str) -> tuple[Path | None, str | None]:
    candidate = Path(value)
    if candidate.is_absolute():
        return None, "absolute paths are not allowed"
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        return None, "path escapes repository"
    return resolved, None


def known_categories(taxonomy: dict[str, Any]) -> set[str]:
    return {
        f"{parent}.{child}"
        for parent, children in taxonomy.get("categories", {}).items()
        if isinstance(children, dict)
        for child in children
    }


def category_has_changelog(taxonomy: dict[str, Any], category: str) -> bool:
    for entry in taxonomy.get("changelog", []):
        if category in json.dumps(entry):
            return True
    return False


def validate_unknown(value: Any, field: str, errors: list[str]) -> None:
    if isinstance(value, dict) and value.get("value") == "unknown" and not value.get("reason"):
        errors.append(f"{field} is unknown without a reason")


def validate_required_object_fields(data: dict[str, Any], fields: list[str], prefix: str, errors: list[str]) -> None:
    for field in fields:
        if field not in data:
            errors.append(f"missing {prefix}.{field}")
        else:
            validate_unknown(data[field], f"{prefix}.{field}", errors)


def validate_evidence(root: Path, finding: dict[str, Any], errors: list[str]) -> None:
    status = finding.get("status")
    evidence = finding.get("evidence", [])
    if not isinstance(evidence, list):
        errors.append("evidence must be a list")
        return
    has_primary = False
    for item in evidence:
        if not isinstance(item, dict):
            errors.append("evidence items must be objects")
            continue
        evidence_id = item.get("id", "<missing>")
        role = item.get("role")
        if role == "primary":
            has_primary = True
        if role not in {"primary", "secondary", "supporting"}:
            errors.append(f"evidence {evidence_id} has invalid role {role}")
        path_value = item.get("path")
        url_value = item.get("url")
        if url_value:
            if role != "supporting":
                errors.append(f"evidence {evidence_id} URL evidence must be supporting")
            for field in ("accessedAt", "snapshotPath"):
                if field not in item and "noSnapshotReason" not in item:
                    errors.append(f"evidence {evidence_id} URL missing {field} or noSnapshotReason")
        if not path_value:
            if item.get("missing") is True and item.get("missingReason") and status == "partial":
                continue
            errors.append(f"evidence {evidence_id} missing path")
            continue
        if is_url(str(path_value)):
            errors.append(f"evidence {evidence_id} path must be repo-relative; use url for URL evidence")
            continue
        resolved, path_error = resolve_repo_path(root, str(path_value))
        if path_error:
            errors.append(f"evidence {evidence_id} {path_error}: {path_value}")
            continue
        if resolved is None:
            continue
        if not resolved.exists():
            if item.get("missing") is True and item.get("missingReason") and status == "partial":
                continue
            errors.append(f"evidence {evidence_id} file does not exist: {path_value}")
            continue
        expected = item.get("sha256")
        if expected:
            actual = sha256(resolved)
            if str(expected).lower() != actual:
                errors.append(f"evidence {evidence_id} sha256 mismatch for {path_value}")
    if status in {"resolved", "closed"} and not has_primary:
        errors.append(f"{status} finding requires at least one primary evidence item")


def validate_hashed_report_path(root: Path, label: str, path_value: Any, hash_value: Any, errors: list[str]) -> None:
    if not path_value:
        errors.append(f"{label} missing reportPath")
        return
    if not hash_value:
        errors.append(f"{label} missing evidenceHash")
        return
    resolved, path_error = resolve_repo_path(root, str(path_value))
    if path_error:
        errors.append(f"{label} {path_error}: {path_value}")
        return
    if resolved is None:
        return
    if not resolved.exists():
        errors.append(f"{label} reportPath file does not exist: {path_value}")
        return
    expected = str(hash_value)
    if expected.startswith("sha256:"):
        expected = expected.removeprefix("sha256:")
    if not re.match(r"^[a-fA-F0-9]{64}$", expected):
        errors.append(f"{label} evidenceHash is not a SHA-256 value")
        return
    actual = sha256(resolved)
    if expected.lower() != actual:
        errors.append(f"{label} evidenceHash mismatch for {path_value}")


def validate_verification_runs(root: Path, finding: dict[str, Any], errors: list[str]) -> None:
    runs = finding.get("verification", {}).get("completedRuns", [])
    if runs is None:
        return
    if not isinstance(runs, list):
        errors.append("verification.completedRuns must be a list")
        return
    for index, run in enumerate(runs):
        label = f"verification.completedRuns[{index}]"
        if not isinstance(run, dict):
            errors.append(f"{label} must be an object")
            continue
        for field in ("command", "result", "reportPath", "evidenceHash"):
            if not run.get(field):
                errors.append(f"{label} missing {field}")
        validate_hashed_report_path(root, label, run.get("reportPath"), run.get("evidenceHash"), errors)


def validate_legacy(finding: dict[str, Any], now: dt.datetime, errors: list[str]) -> None:
    if not finding.get("legacy"):
        return
    for field in ("id", "title", "status", "owner", "createdBy", "migrationNote", "expiresAt"):
        if not finding.get(field):
            errors.append(f"legacy finding missing {field}")
    expires_at = finding.get("expiresAt")
    if expires_at:
        try:
            parsed = dt.datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if parsed <= now:
                errors.append("legacy finding is expired")
        except ValueError:
            errors.append("legacy expiresAt is not ISO 8601")


def validate_finding(root: Path, path: Path, contract: dict[str, Any], taxonomy: dict[str, Any], roster: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    try:
        finding, _body = split_frontmatter(path)
    except ValueError as exc:
        return [f"{path}: {exc}"]

    prefix = str(path)
    required = contract["findingFields"]["frontmatterRequired"]
    for field in required:
        if field not in finding:
            errors.append(f"{prefix} missing frontmatter field {field}")

    pattern = taxonomy["idFormat"]["pattern"]
    if "id" in finding and not re.match(pattern, str(finding["id"])):
        errors.append(f"{prefix} id does not match {pattern}")

    category = str(finding.get("category", ""))
    if category not in known_categories(taxonomy) and not category_has_changelog(taxonomy, category):
        errors.append(f"{prefix} category {category} is not in taxonomy and has no changelog entry")

    members = set(roster.get("members", {}).keys())
    for field in ("createdBy", "owner"):
        if finding.get(field) not in members:
            errors.append(f"{prefix} {field} is not in roster: {finding.get(field)}")

    for enum_name, enum_values in contract["enums"].items():
        if enum_name in {"severity", "priority", "confidence", "status"}:
            value = finding.get(enum_name)
            if value is not None and value not in enum_values:
                errors.append(f"{prefix} invalid {enum_name}: {value}")

    if finding.get("confidence") in {"suspected", "unknown"}:
        claim = finding.get("claimDiscipline", {})
        if not isinstance(claim, dict) or not claim.get("doNotConclude"):
            errors.append(f"{prefix} confidence {finding.get('confidence')} requires claimDiscipline.doNotConclude")

    if finding.get("status") in {"resolved", "closed"}:
        runs = finding.get("verification", {}).get("completedRuns", [])
        if not runs:
            errors.append(f"{prefix} {finding.get('status')} finding requires a completed verification run")

    for section_name in ("symptom", "rootCause", "fix", "verification", "reproducibility"):
        section = finding.get(section_name)
        if not isinstance(section, dict):
            errors.append(f"{prefix} missing section object {section_name}")
            continue
        validate_required_object_fields(section, contract["sections"][section_name]["required"], section_name, errors)

    environment = finding.get("environment")
    if not isinstance(environment, dict):
        errors.append(f"{prefix} missing section object environment")
    else:
        validate_required_object_fields(environment, contract["sections"]["environment"]["requiredCore"], "environment", errors)

    audit = finding.get("audit")
    if not isinstance(audit, list) or not audit:
        errors.append(f"{prefix} audit must include at least one status-change entry")
    else:
        for index, entry in enumerate(audit):
            if not isinstance(entry, dict):
                errors.append(f"{prefix} audit[{index}] must be an object")
                continue
            for field in contract["statusRules"]["auditFields"]:
                if field == "from":
                    if field not in entry:
                        errors.append(f"{prefix} audit[{index}] missing {field}")
                    continue
                if not entry.get(field):
                    errors.append(f"{prefix} audit[{index}] missing {field}")

    validate_evidence(root, finding, errors)
    validate_verification_runs(root, finding, errors)
    validate_legacy(finding, dt.datetime.now(dt.UTC), errors)
    return errors


def validate_all(root: Path) -> dict[str, Any]:
    spec_dir = root / "docs" / "qa" / "spec"
    contract = load_yaml(spec_dir / "diagnostic-contract.yml")
    taxonomy = load_yaml(spec_dir / "category-taxonomy.yml")
    roster = load_yaml(spec_dir / "roster.yml")
    finding_dir = root / "docs" / "qa" / "findings"
    finding_dir.mkdir(parents=True, exist_ok=True)
    findings = sorted(finding_dir.glob("*.md"))
    errors: list[str] = []
    for path in findings:
        errors.extend(validate_finding(root, path, contract, taxonomy, roster))
    return {
        "status": "pass" if not errors else "fail",
        "findingsChecked": len(findings),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=repo_root())
    args = parser.parse_args()
    root = args.root.resolve()
    result = validate_all(root)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
