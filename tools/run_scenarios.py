from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import run_scenario

LOCK_FILE_NAME = ".scenario-batch.lock"
LOCK_STALE_AFTER_SECONDS = 6 * 60 * 60


class OutputRootLock:
    def __init__(self, path: Path, fd: int) -> None:
        self.path = path
        self.fd = fd

    def release(self) -> None:
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def process_is_running(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ exit 0 }} else {{ exit 1 }}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return result.returncode == 0
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def read_lock_payload(lock_path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(lock_path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def lock_diagnostics(lock_path: Path) -> dict[str, Any]:
    payload = read_lock_payload(lock_path)
    try:
        age_seconds = max(0.0, time.time() - lock_path.stat().st_mtime)
    except OSError:
        age_seconds = 0.0
    pid = payload.get("pid")
    pid_running = process_is_running(pid) if isinstance(pid, int) else False
    return {
        "path": str(lock_path),
        "payload": payload,
        "ageSeconds": round(age_seconds, 3),
        "stale": age_seconds >= LOCK_STALE_AFTER_SECONDS and not pid_running,
        "pidRunning": pid_running,
    }


def acquire_output_root_lock(out_root: Path, argv: list[str], force_unlock: bool = False) -> OutputRootLock:
    lock_path = out_root / LOCK_FILE_NAME
    payload = {
        "pid": os.getpid(),
        "argv": argv,
        "createdUtc": dt.datetime.now(dt.UTC).isoformat(),
        "message": "Scenario batch output root is in use. Use a distinct --out-root for parallel runs.",
    }
    try:
        fd = os.open(lock_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    except FileExistsError as exc:
        diagnostics = lock_diagnostics(lock_path)
        if force_unlock:
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass
            return acquire_output_root_lock(out_root, argv, force_unlock=False)
        raise RuntimeError(
            f"scenario output root is already locked: {out_root}\n"
            f"lock: {lock_path}\n"
            f"existing lock diagnostics: {json.dumps(diagnostics, indent=2)}\n"
            "Use a distinct --out-root for parallel scenario batches, or pass --force-unlock after confirming no batch owns this root."
        ) from exc
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)
        file.write("\n")
    fd = os.open(lock_path, os.O_RDONLY)
    return OutputRootLock(lock_path, fd)


def suite_directory(root: Path) -> Path:
    return root / "tests" / "scenarios" / "suites"


def resolve_suite_path(root: Path, suite: str) -> Path:
    suite_path = Path(suite)
    candidates: list[Path] = []
    if suite_path.is_absolute():
        candidates.append(suite_path)
    else:
        candidates.extend([
            root / suite_path,
            suite_directory(root) / suite_path,
        ])
        if suite_path.suffix != ".json":
            candidates.append(suite_directory(root) / f"{suite}.json")

    for candidate in candidates:
        if candidate.exists():
            return candidate
    checked = ", ".join(str(candidate) for candidate in candidates)
    raise ValueError(f"scenario suite '{suite}' was not found; checked {checked}")


def load_suite(root: Path, suite: str) -> dict[str, Any]:
    suite_path = resolve_suite_path(root, suite)
    try:
        data = json.loads(suite_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"scenario suite '{suite_path}' is invalid JSON: {exc}") from exc

    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError(f"scenario suite '{suite_path}' must include a non-empty scenarios array")

    scenario_paths: list[str] = []
    for index, item in enumerate(scenarios):
        if not isinstance(item, str) or not item:
            raise ValueError(f"scenario suite '{suite_path}' scenarios[{index}] must be a non-empty string")
        scenario_path = Path(item)
        resolved = scenario_path if scenario_path.is_absolute() else root / scenario_path
        if not resolved.exists():
            raise ValueError(f"scenario suite '{suite_path}' references missing scenario '{item}'")
        scenario_paths.append(str(resolved))

    name = data.get("name") or suite_path.stem
    if not isinstance(name, str):
        raise ValueError(f"scenario suite '{suite_path}' name must be a string")
    description = data.get("description", "")
    if not isinstance(description, str):
        raise ValueError(f"scenario suite '{suite_path}' description must be a string")
    expect_failures = data.get("expectFailures", False)
    if not isinstance(expect_failures, bool):
        raise ValueError(f"scenario suite '{suite_path}' expectFailures must be a boolean")

    return {
        "name": name,
        "description": description,
        "path": str(suite_path),
        "expectFailures": expect_failures,
        "scenarios": scenario_paths,
    }


def validate_suite_manifests(root: Path) -> dict[str, Any]:
    suite_paths = sorted(suite_directory(root).glob("*.json"))
    results: list[dict[str, Any]] = []
    referenced_by_path: dict[str, list[str]] = {}
    for suite_path in suite_paths:
        errors: list[str] = []
        suite: dict[str, Any] | None = None
        try:
            suite = load_suite(root, str(suite_path))
        except ValueError as exc:
            errors.append(str(exc))
        if suite is not None:
            scenario_paths = [Path(path).resolve() for path in suite["scenarios"]]
            seen: set[Path] = set()
            for scenario_path in scenario_paths:
                if scenario_path in seen:
                    errors.append(f"suite references duplicate scenario: {scenario_path}")
                seen.add(scenario_path)
                referenced_by_path.setdefault(str(scenario_path), []).append(str(suite_path))
                relative_parts = scenario_path.relative_to(root.resolve()).parts if path_is_within(scenario_path, root) else ()
                is_failure_fixture = "failures" in relative_parts
                if suite["expectFailures"] and not is_failure_fixture:
                    errors.append(f"expected-failure suite references non-failure scenario: {scenario_path}")
                if not suite["expectFailures"] and is_failure_fixture:
                    errors.append(f"normal suite references failure fixture: {scenario_path}")
        results.append({
            "path": str(suite_path),
            "name": suite.get("name") if suite else suite_path.stem,
            "expectFailures": suite.get("expectFailures") if suite else None,
            "status": "pass" if not errors else "fail",
            "errors": errors,
        })

    for scenario_path, suite_refs in referenced_by_path.items():
        if len(suite_refs) <= 1:
            continue
        for result in results:
            if result["path"] in suite_refs:
                result["status"] = "fail"
                result["errors"].append(f"scenario is referenced by multiple suites: {scenario_path}")

    failed = [result for result in results if result["status"] != "pass"]
    return {
        "status": "pass" if not failed else "fail",
        "counts": {
            "total": len(results),
            "passed": len(results) - len(failed),
            "failed": len(failed),
        },
        "suites": results,
    }


def discover_scenarios(root: Path, paths: list[Path]) -> list[Path]:
    if paths:
        return [path if path.is_absolute() else root / path for path in paths]
    normal_suite = suite_directory(root) / "normal.json"
    if normal_suite.exists():
        return [Path(path) for path in load_suite(root, str(normal_suite))["scenarios"]]
    return sorted((root / "tests" / "scenarios").glob("*.json"))


def tail_lines(text: str, count: int = 40) -> list[str]:
    return text.splitlines()[-count:]


def run_build(root: Path, preset: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for command in (["cmake", "--preset", preset], ["cmake", "--build", "--preset", preset]):
        proc = run_scenario.run_command(command, root)
        results.append({
            "command": command,
            "returncode": proc.returncode,
            "stdoutTail": tail_lines(proc.stdout),
            "stderrTail": tail_lines(proc.stderr),
            "status": "pass" if proc.returncode == 0 else "fail",
        })
        if proc.returncode != 0:
            break
    return results


def run_one_scenario(root: Path, scenario_path: Path, preset: str, out_root: Path, expect_failure: bool = False) -> dict[str, Any]:
    command = [
        sys.executable,
        str(root / "tools" / "run_scenario.py"),
        str(scenario_path),
        "--preset",
        preset,
        "--out-root",
        str(out_root),
        "--no-build",
    ]
    proc = subprocess.run(command, cwd=root, text=True, capture_output=True)
    stdout = proc.stdout.strip()
    summary: dict[str, Any] = {}
    if stdout:
        try:
            summary = json.loads(stdout)
        except json.JSONDecodeError:
            summary = {}

    report_path = Path(str(summary.get("jsonReport", ""))) if summary.get("jsonReport") else None
    report: dict[str, Any] = {}
    if report_path and report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))

    scenario_name = summary.get("scenario") or scenario_path.stem
    status = str(report.get("status") or summary.get("status") or "fail")
    errors = list(report.get("errors") or summary.get("errors") or [])
    if not report:
        errors.append("scenario JSON report was not written or could not be read")
    if proc.returncode != 0 and status == "pass":
        errors.append(f"scenario process returned {proc.returncode} despite passing report")
        status = "fail"

    artifacts = report.get("artifacts", {}) if isinstance(report.get("artifacts", {}), dict) else {}
    isolation_errors = validate_scenario_artifact_isolation(root, out_root, report)
    errors.extend(isolation_errors)
    visual_artifacts = visual_artifacts_from_report(report)
    actual_status = "pass" if status == "pass" and not errors else "fail"
    expected_status = "fail" if expect_failure else "pass"
    expectation_matched = actual_status == expected_status
    if expect_failure and actual_status == "fail" and not errors:
        errors.append("expected failure did not include diagnostic errors")
        expectation_matched = False

    return {
        "scenario": scenario_name,
        "path": str(scenario_path),
        "status": "pass" if expectation_matched else "fail",
        "actualStatus": actual_status,
        "expectedStatus": expected_status,
        "returncode": proc.returncode,
        "errors": errors,
        "isolationErrors": isolation_errors,
        "markdownReport": str(summary.get("report") or artifacts.get("markdownReport", "")),
        "jsonReport": str(summary.get("jsonReport") or artifacts.get("jsonReport", "")),
        "log": str(artifacts.get("log", "")),
        "visualArtifacts": visual_artifacts,
        "stdoutTail": tail_lines(proc.stdout),
        "stderrTail": tail_lines(proc.stderr),
    }


def validate_scenario_files(scenario_paths: list[Path]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for scenario_path in scenario_paths:
        errors: list[str] = []
        try:
            scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"scenario file could not be read as JSON: {exc}")
        else:
            errors.extend(run_scenario.validate_scenario(scenario))
        results.append({
            "path": str(scenario_path),
            "status": "pass" if not errors else "fail",
            "errors": errors,
        })
    return results


def path_is_within(path: Path, directory: Path) -> bool:
    try:
        path.resolve().relative_to(directory.resolve())
        return True
    except ValueError:
        return False


def artifact_path(root: Path, value: Any) -> Path | None:
    if not isinstance(value, str) or not value:
        return None
    path = Path(value)
    return path if path.is_absolute() else root / path


def validate_scenario_artifact_isolation(root: Path, out_root: Path, report: dict[str, Any]) -> list[str]:
    if not report:
        return []
    artifacts = report.get("artifacts", {}) if isinstance(report.get("artifacts", {}), dict) else {}
    out_dir = artifact_path(root, artifacts.get("outDir"))
    if out_dir is None:
        return ["scenario report is missing artifacts.outDir"]
    errors: list[str] = []
    if not path_is_within(out_dir, out_root):
        errors.append(f"scenario output directory escapes batch root: {out_dir}")

    paths_to_check: list[tuple[str, Any]] = [
        ("artifacts.verifierReport", artifacts.get("verifierReport")),
        ("artifacts.log", artifacts.get("log")),
        ("artifacts.markdownReport", artifacts.get("markdownReport")),
        ("artifacts.jsonReport", artifacts.get("jsonReport")),
    ]
    verifier_artifacts = report.get("verifierArtifacts", {})
    if isinstance(verifier_artifacts, dict):
        for key in ("log", "screenshot", "screenshotPng"):
            paths_to_check.append((f"verifierArtifacts.{key}", verifier_artifacts.get(key)))
        metadata = verifier_artifacts.get("metadata")
        if isinstance(metadata, dict):
            paths_to_check.append(("verifierArtifacts.metadata.image", metadata.get("image")))
        baseline_stats = verifier_artifacts.get("baselineStats")
        if isinstance(baseline_stats, dict):
            for key in ("diff", "diffPng"):
                paths_to_check.append((f"verifierArtifacts.baselineStats.{key}", baseline_stats.get(key)))
    for label, value in paths_to_check:
        path = artifact_path(root, value)
        if path is not None and not path_is_within(path, out_dir):
            errors.append(f"{label} escapes scenario output directory: {path}")
    return errors


def visual_artifacts_from_report(report: dict[str, Any]) -> dict[str, str]:
    verifier_artifacts = report.get("verifierArtifacts", {})
    if not isinstance(verifier_artifacts, dict):
        return {}
    baseline_stats = verifier_artifacts.get("baselineStats", {})
    if not isinstance(baseline_stats, dict):
        baseline_stats = {}
    result: dict[str, str] = {}
    for target_key, value in (
        ("screenshot", verifier_artifacts.get("screenshot")),
        ("screenshotPng", verifier_artifacts.get("screenshotPng")),
        ("baseline", baseline_stats.get("baseline")),
        ("diff", baseline_stats.get("diff")),
        ("diffPng", baseline_stats.get("diffPng")),
    ):
        if isinstance(value, str) and value:
            result[target_key] = value
    if baseline_stats:
        result["baselineStatus"] = str(baseline_stats.get("status", ""))
        for key in ("changedByteRatio", "meanByteDelta", "maxChangedByteRatio", "maxMeanByteDelta"):
            value = baseline_stats.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                result[key] = str(value)
    return result


def aggregate_report(
    scenarios: list[dict[str, Any]],
    build: list[dict[str, Any]],
    out_root: Path,
    suite: dict[str, Any] | None = None,
) -> dict[str, Any]:
    passed = sum(1 for scenario in scenarios if scenario["status"] == "pass")
    failed = len(scenarios) - passed
    actual_passed = sum(1 for scenario in scenarios if scenario.get("actualStatus", scenario["status"]) == "pass")
    actual_failed = len(scenarios) - actual_passed
    build_failed = any(result["status"] != "pass" for result in build)
    return {
        "status": "pass" if failed == 0 and not build_failed else "fail",
        "counts": {
            "total": len(scenarios),
            "passed": passed,
            "failed": failed,
            "actualPassed": actual_passed,
            "actualFailed": actual_failed,
        },
        "build": build,
        "scenarios": scenarios,
        "suite": suite,
        "artifacts": {
            "outRoot": str(out_root),
            "jsonReport": str(out_root / "scenario-batch-report.json"),
            "markdownReport": str(out_root / "scenario-batch-report.md"),
        },
    }


def write_markdown_report(path: Path, report: dict[str, Any]) -> None:
    counts = report["counts"]
    lines = [
        "# Scenario Batch Report",
        "",
        f"- Status: `{report['status']}`",
        f"- Total: `{counts['total']}`",
        f"- Passed: `{counts['passed']}`",
        f"- Failed: `{counts['failed']}`",
        f"- Actual passed: `{counts['actualPassed']}`",
        f"- Actual failed: `{counts['actualFailed']}`",
        f"- Output root: `{report['artifacts']['outRoot']}`",
        "",
    ]
    suite = report.get("suite")
    if suite:
        lines.extend([
            "## Suite",
            "",
            f"- Name: `{suite['name']}`",
            f"- Description: {suite['description']}",
            f"- Manifest: `{suite['path']}`",
            f"- Expect failures: `{suite['expectFailures']}`",
            "",
        ])
    lines.extend(["## Build", ""])
    if report["build"]:
        for build in report["build"]:
            lines.append(f"- `{build['status']}` `{' '.join(build['command'])}` return=`{build['returncode']}`")
            for line in build.get("stderrTail", [])[-5:]:
                lines.append(f"  - stderr: `{line}`")
    else:
        lines.append("- Skipped")

    lines.extend(["", "## Scenarios", ""])
    for scenario in report["scenarios"]:
        lines.append(f"- `{scenario['status']}` `{scenario['scenario']}`")
        if "actualStatus" in scenario or "expectedStatus" in scenario:
            lines.append(f"  - Actual: `{scenario.get('actualStatus', scenario['status'])}` Expected: `{scenario.get('expectedStatus', 'pass')}`")
        if scenario.get("markdownReport"):
            lines.append(f"  - Report: `{scenario['markdownReport']}`")
        if scenario.get("log"):
            lines.append(f"  - Log: `{scenario['log']}`")
        for error in scenario.get("errors", [])[:5]:
            lines.append(f"  - Error: `{error}`")
    gallery_entries = [
        scenario for scenario in report["scenarios"]
        if scenario.get("visualArtifacts")
    ]
    lines.extend(["", "## Visual Artifact Gallery", ""])
    if not gallery_entries:
        lines.append("- None")
    for scenario in gallery_entries:
        artifacts = scenario.get("visualArtifacts", {})
        lines.append(f"### {scenario['scenario']}")
        if artifacts.get("screenshotPng"):
            lines.append(f"![{scenario['scenario']} screenshot]({artifacts['screenshotPng']})")
            lines.append(f"- Screenshot PNG: `{artifacts['screenshotPng']}`")
        elif artifacts.get("screenshot"):
            lines.append(f"- Screenshot: `{artifacts['screenshot']}`")
        if artifacts.get("diffPng"):
            lines.append(f"![{scenario['scenario']} baseline diff]({artifacts['diffPng']})")
            lines.append(f"- Baseline diff PNG: `{artifacts['diffPng']}`")
        elif artifacts.get("diff"):
            lines.append(f"- Baseline diff: `{artifacts['diff']}`")
        if artifacts.get("baseline"):
            lines.append(f"- Baseline: `{artifacts['baseline']}`")
        if artifacts.get("baselineStatus"):
            lines.append(
                "- Baseline stats: "
                f"status=`{artifacts.get('baselineStatus')}` "
                f"changedByteRatio=`{artifacts.get('changedByteRatio', '')}` "
                f"meanByteDelta=`{artifacts.get('meanByteDelta', '')}` "
                f"maxChangedByteRatio=`{artifacts.get('maxChangedByteRatio', '')}` "
                f"maxMeanByteDelta=`{artifacts.get('maxMeanByteDelta', '')}`"
            )
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenarios", type=Path, nargs="*")
    parser.add_argument("--preset", default="vs2022-debug")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--out-root", type=Path, default=None)
    parser.add_argument("--expect-failures", action="store_true")
    parser.add_argument("--suite", default=None, help="Named suite from tests/scenarios/suites or a suite JSON path")
    parser.add_argument("--validate-suites", action="store_true", help="Validate scenario suite manifests and exit")
    parser.add_argument("--validate-only", action="store_true", help="Validate scenario files and exit without building or running them")
    parser.add_argument("--force-unlock", action="store_true", help="Remove an existing output-root lock before starting; use only after confirming no batch is running")
    args = parser.parse_args()

    root = run_scenario.repo_root()
    if args.validate_suites:
        report = validate_suite_manifests(root)
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "pass" else 1

    suite = None
    if args.suite and args.scenarios:
        parser.error("--suite cannot be combined with explicit scenario paths")
    if args.suite:
        try:
            suite = load_suite(root, args.suite)
        except ValueError as exc:
            parser.error(str(exc))
        scenario_paths = [Path(path) for path in suite["scenarios"]]
        if suite["expectFailures"] and not args.expect_failures:
            args.expect_failures = True
    else:
        scenario_paths = discover_scenarios(root, args.scenarios)

    if args.validate_only:
        validation_results = validate_scenario_files(scenario_paths)
        failed = [result for result in validation_results if result["status"] != "pass"]
        print(json.dumps({
            "status": "pass" if not failed else "fail",
            "suite": suite,
            "counts": {
                "total": len(validation_results),
                "passed": len(validation_results) - len(failed),
                "failed": len(failed),
            },
            "scenarios": validation_results,
        }, indent=2))
        return 0 if not failed else 1

    out_root = args.out_root or root / "build" / "scenario-runs"
    out_root.mkdir(parents=True, exist_ok=True)

    try:
        output_lock = acquire_output_root_lock(out_root, sys.argv, force_unlock=args.force_unlock)
    except RuntimeError as exc:
        parser.error(str(exc))

    try:
        build = [] if args.no_build else run_build(root, args.preset)
        build_failed = any(result["status"] != "pass" for result in build)
        scenario_results: list[dict[str, Any]] = []
        if not build_failed:
            for scenario_path in scenario_paths:
                scenario_results.append(run_one_scenario(root, scenario_path, args.preset, out_root, args.expect_failures))

        report = aggregate_report(scenario_results, build, out_root, suite)
        json_path = out_root / "scenario-batch-report.json"
        markdown_path = out_root / "scenario-batch-report.md"
        json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        write_markdown_report(markdown_path, report)
        print(json.dumps({
            "status": report["status"],
            "counts": report["counts"],
            "suite": suite,
            "report": str(markdown_path),
            "jsonReport": str(json_path),
        }, indent=2))
        return 0 if report["status"] == "pass" else 1
    finally:
        output_lock.release()


if __name__ == "__main__":
    sys.exit(main())
