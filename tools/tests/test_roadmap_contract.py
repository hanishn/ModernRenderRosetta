from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class RoadmapContractTests(unittest.TestCase):
    def test_roadmap_validator_accepts_checked_in_data(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/roadmap/validate_roadmap.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["phases"], 14)

    def test_generated_roadmap_docs_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/roadmap/generate_roadmap_docs.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["status"], "pass")

    def test_roadmap_terminology_lint_accepts_checked_in_docs(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/roadmap/check_roadmap_terminology.py"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertIn("docs/roadmap/rosetta-overview.md", result["files"])

    def test_generated_roadmap_task_backlog_is_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/roadmap/generate_roadmap_tasks.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertGreaterEqual(result["tasks"], 19)

    def test_generated_github_project_artifacts_are_current(self) -> None:
        proc = subprocess.run(
            [sys.executable, "tools/roadmap/generate_github_project_artifacts.py", "--check"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["status"], "pass")
        self.assertGreaterEqual(result["labels"], 30)
        self.assertGreaterEqual(result["issues"], 1)

    def test_validator_rejects_unknown_owner_and_missing_webgpu_mapping(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            source_dir = ROOT / "data" / "roadmap"
            work_dir = temp_root / "roadmap"
            work_dir.mkdir()
            for source in source_dir.glob("*.json"):
                data = json.loads(source.read_text(encoding="utf-8"))
                if source.name == "phases.json":
                    data = copy.deepcopy(data)
                    data["phases"][0]["owners"] = ["not-on-roster"]
                    del data["phases"][0]["milestones"][0]["rosettaMappings"]["webgpu"]
                (work_dir / source.name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "roadmap" / "validate_roadmap.py"), "--manifest", str(work_dir / "manifest.json")],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("references unknown roster id", proc.stdout)
        self.assertIn("missing backend: webgpu", proc.stdout)

    def test_validator_rejects_experimental_normal_phase_feature(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            source_dir = ROOT / "data" / "roadmap"
            work_dir = temp_root / "roadmap"
            work_dir.mkdir()
            for source in source_dir.glob("*.json"):
                data = json.loads(source.read_text(encoding="utf-8"))
                if source.name == "features.json":
                    data = copy.deepcopy(data)
                    data["features"][0]["readiness"] = "experimental"
                (work_dir / source.name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "roadmap" / "validate_roadmap.py"), "--manifest", str(work_dir / "manifest.json")],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("readiness is not allowed in normal phases", proc.stdout)

    def test_core_generated_docs_include_commercial_and_agent_contracts(self) -> None:
        commercial_policy = (ROOT / "docs" / "roadmap" / "commercial-policy.md").read_text(encoding="utf-8")
        agent_contract = (ROOT / "docs" / "roadmap" / "agent-workflow-contract.md").read_text(encoding="utf-8")
        rosetta = (ROOT / "docs" / "roadmap" / "rosetta-overview.md").read_text(encoding="utf-8")

        self.assertIn("Ray Tracing", commercial_policy)
        self.assertIn("Mesh Shaders", commercial_policy)
        self.assertIn("Required Evidence", agent_contract)
        self.assertIn("WebGPU", rosetta)

    def test_generated_audience_views_exist_and_are_manifest_driven(self) -> None:
        manifest = json.loads((ROOT / "data" / "roadmap" / "manifest.json").read_text(encoding="utf-8"))
        expected_paths = {doc["path"] for doc in manifest["generatedDocs"]}
        actual_paths = {path.name for path in (ROOT / "docs" / "roadmap").glob("*.md")}

        self.assertTrue(expected_paths.issubset(actual_paths))
        for path in (
            "product-roadmap.md",
            "engineering-roadmap.md",
            "qa-roadmap.md",
            "rosetta-backend-matrix.md",
            "tutorial-path.md",
            "current-status.md",
        ):
            text = (ROOT / "docs" / "roadmap" / path).read_text(encoding="utf-8")
            self.assertIn("Generated", text)
            self.assertIn("Do not hand-edit", text)

        current_status = (ROOT / "docs" / "roadmap" / "current-status.md").read_text(encoding="utf-8")
        self.assertIn("phase-0-roadmap-contract-slice-1", current_status)
        self.assertIn("feature-frame-graph", current_status)

    def test_task_backlog_preserves_repo_source_and_dependencies(self) -> None:
        backlog = json.loads((ROOT / "docs" / "roadmap" / "task-backlog.json").read_text(encoding="utf-8"))
        tasks = {task["id"]: task for task in backlog["tasks"]}

        self.assertEqual(backlog["sourceOfTruth"], "repo-roadmap-data")
        self.assertIn("phase-1-frame-graph-foundation", tasks)
        self.assertEqual(tasks["phase-1-frame-graph-foundation"]["dependencies"], ["phase-0-roadmap-contract-slice-1"])
        self.assertEqual(tasks["feature-frame-graph"]["dependencies"], ["feature-data-driven-everything"])
        self.assertEqual(tasks["phase-0-roadmap-contract-slice-1"]["status"], "accepted")
        self.assertEqual(tasks["feature-data-driven-everything"]["status"], "in_progress")
        self.assertEqual(tasks["feature-frame-graph"]["status"], "accepted")
        self.assertEqual(tasks["feature-async-compute"]["status"], "accepted")
        self.assertEqual(tasks["phase-1-frame-graph-foundation"]["status"], "accepted")
        self.assertEqual(tasks["phase-1-async-compute-core"]["status"], "accepted")
        self.assertEqual(tasks["feature-data-driven-everything"]["priority"], "critical")

    def test_github_issue_seed_preserves_task_source_and_label_coverage(self) -> None:
        labels = {
            label["name"]
            for label in json.loads((ROOT / "docs" / "github" / "labels.json").read_text(encoding="utf-8"))
        }
        issues = json.loads((ROOT / "docs" / "github" / "issue-seed.json").read_text(encoding="utf-8"))
        by_task = {issue["sourceTaskId"]: issue for issue in issues}

        self.assertIn("feature-data-driven-everything", by_task)
        data_driven = by_task["feature-data-driven-everything"]
        self.assertEqual(data_driven["projectColumn"], "in-progress")
        self.assertIn("area:workflow", data_driven["labels"])
        self.assertIn("phase:phase-0", data_driven["labels"])
        for issue in issues:
            self.assertTrue(set(issue["labels"]).issubset(labels))
            self.assertIn("Generated from `docs/roadmap/task-backlog.json`", issue["body"])

    def test_generator_rejects_manifest_doc_without_renderer(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            source_dir = ROOT / "data" / "roadmap"
            work_dir = temp_root / "roadmap"
            work_dir.mkdir()
            for source in source_dir.glob("*.json"):
                data = json.loads(source.read_text(encoding="utf-8"))
                if source.name == "manifest.json":
                    data = copy.deepcopy(data)
                    data["generatedDocs"].append({"path": "missing-view.md", "title": "Missing View"})
                (work_dir / source.name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "tools" / "roadmap" / "generate_roadmap_docs.py"),
                    "--manifest",
                    str(work_dir / "manifest.json"),
                    "--check",
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("generated doc has no renderer", proc.stdout)

    def test_terminology_lint_rejects_forbidden_spelling_but_ignores_code_spans(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.roadmap.check_roadmap_terminology import lint_forbidden_terms

        with tempfile.TemporaryDirectory() as temp:
            doc = Path(temp) / "doc.md"
            doc.write_text("Use Web GPU here, but `webgpu` is an id.\n", encoding="utf-8")
            terminology = {
                "preferredSpellings": [
                    {
                        "canonical": "WebGPU",
                        "forbidden": ["Web GPU", "webgpu"],
                        "reason": "Use canonical spelling.",
                    }
                ]
            }

            findings = lint_forbidden_terms([doc], terminology)

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["term"], "Web GPU")

    def test_task_export_rejects_dependency_not_in_export(self) -> None:
        sys.path.insert(0, str(ROOT))
        from tools.roadmap.generate_roadmap_tasks import validate_backlog

        data = {
            "taskExport": {
                "requiredFields": ["id", "title", "type", "phase", "status", "priority", "owners", "reviewers", "qaOwners", "dependencies", "acceptanceGates", "source"],
                "allowedStatuses": ["planned"],
            }
        }
        backlog = {
            "tasks": [
                {
                    "id": "task-a",
                    "title": "Task A",
                    "type": "roadmap-feature",
                    "phase": "phase-0",
                    "status": "planned",
                    "priority": "critical",
                    "owners": ["graphics-developer"],
                    "reviewers": ["nhanish"],
                    "qaOwners": ["qa-lead"],
                    "dependencies": ["missing-task"],
                    "acceptanceGates": ["gate"],
                    "source": {"kind": "roadmap-data", "path": "data/roadmap/features.json", "id": "task-a"},
                }
            ]
        }

        errors = validate_backlog(backlog, data)

        self.assertTrue(any("depends on non-exported task" in error for error in errors))

    def test_task_export_rejects_unknown_status_override(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            source_dir = ROOT / "data" / "roadmap"
            work_dir = temp_root / "roadmap"
            work_dir.mkdir()
            for source in source_dir.glob("*.json"):
                data = json.loads(source.read_text(encoding="utf-8"))
                if source.name == "task-export.json":
                    data = copy.deepcopy(data)
                    data["taskExport"]["statusOverrides"]["missing-task"] = "accepted"
                (work_dir / source.name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "roadmap" / "validate_roadmap.py"), "--manifest", str(work_dir / "manifest.json")],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("taskExport.statusOverrides references unknown task: missing-task", proc.stdout)


if __name__ == "__main__":
    unittest.main()
