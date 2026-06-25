#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tools.render_graph.generate_async_backend_plan_adapters import generated_adapters
    from tools.render_graph.generate_async_readiness_summary import build_summary
    from tools.render_graph.generate_async_scheduler_activation_preflight import OUTPUT as ACTIVATION_PREFLIGHT
    from tools.render_graph.generate_async_scheduler_activation_preflight import build_preflight
    from tools.render_graph.generate_frame_graph_parity import validate_schema_subset
    from tools.render_graph.render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from tools.render_graph.validate_render_graph import validate
else:
    from .generate_async_backend_plan_adapters import generated_adapters
    from .generate_async_readiness_summary import build_summary
    from .generate_async_scheduler_activation_preflight import OUTPUT as ACTIVATION_PREFLIGHT
    from .generate_async_scheduler_activation_preflight import build_preflight
    from .generate_frame_graph_parity import validate_schema_subset
    from .render_graph_common import DEFAULT_MANIFEST, ROOT, load_json, load_render_graphs, repo_relative
    from .validate_render_graph import validate


OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.json"
MARKDOWN_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-activation-matrix.md"
BACKEND_ADAPTERS_OUTPUT = ROOT / "docs" / "render-graph" / "bootstrap-async-backend-plan-adapters.json"
SCHEMA_PATH = Path("schemas") / "render-graph" / "async-backend-activation-matrix.schema.json"
SCHEMA_REF = repo_relative(ROOT / SCHEMA_PATH)
REQUIRED_BACKENDS = ["dx12", "vulkan", "webgpu"]


def build_matrix(backend_adapters: dict[str, Any], activation_preflight: dict[str, Any]) -> dict[str, Any]:
    activation_by_backend = {row["backend"]: row for row in activation_preflight["backendRows"]}
    rows: list[dict[str, Any]] = []
    for backend in backend_adapters["backendAdapters"]:
        activation = activation_by_backend[backend["backend"]]
        for candidate in backend["candidatePlans"]:
            rows.append({
                "backend": backend["backend"],
                "adapter": backend["adapter"],
                "pass": candidate["pass"],
                "requestedQueue": candidate["requestedQueue"],
                "executionQueue": candidate["executionQueue"],
                "fallbackQueue": candidate["fallbackQueue"],
                "adapterMode": candidate["mode"],
                "activationDecision": activation["decision"],
                "activationAllowed": activation["asyncSchedulerActivationAllowed"],
                "effectiveSchedulerMode": "async" if activation["asyncSchedulerActivationAllowed"] and candidate["asyncEnabled"] else "fallback",
                "effectiveAsyncEnabled": activation["asyncSchedulerActivationAllowed"] and candidate["asyncEnabled"],
                "fallbackCompatible": backend["fallbackCompatible"] and candidate["executionQueue"] == candidate["fallbackQueue"],
                "denialReasonCount": len(activation["denialReasons"]),
            })
    return {
        "$schema": SCHEMA_REF,
        "graph": backend_adapters["graph"],
        "sourceBackendAdapters": repo_relative(BACKEND_ADAPTERS_OUTPUT),
        "sourceActivationPreflight": repo_relative(ACTIVATION_PREFLIGHT),
        "status": "blocked_for_backend_activation",
        "globalActivationAllowed": activation_preflight["globalDecision"]["asyncSchedulerActivationAllowed"],
        "backendRows": rows,
    }


def validate_matrix(matrix: dict[str, Any], backend_adapters: dict[str, Any], activation_preflight: dict[str, Any]) -> list[str]:
    errors = validate_schema_subset(matrix, load_json(ROOT / SCHEMA_PATH), "asyncBackendActivationMatrix")
    if matrix.get("$schema") != SCHEMA_REF:
        errors.append(f"asyncBackendActivationMatrix.$schema must be {SCHEMA_REF}: {matrix.get('$schema')}")
    if matrix.get("status") != "blocked_for_backend_activation":
        errors.append("asyncBackendActivationMatrix.status must be blocked_for_backend_activation")
    if matrix.get("sourceBackendAdapters") != repo_relative(BACKEND_ADAPTERS_OUTPUT):
        errors.append("asyncBackendActivationMatrix.sourceBackendAdapters must match generated backend adapters")
    if matrix.get("sourceActivationPreflight") != repo_relative(ACTIVATION_PREFLIGHT):
        errors.append("asyncBackendActivationMatrix.sourceActivationPreflight must match generated activation preflight")
    if matrix.get("globalActivationAllowed") is not False:
        errors.append("asyncBackendActivationMatrix.globalActivationAllowed must be false")
    expected_backends = [backend["backend"] for backend in backend_adapters["backendAdapters"]]
    row_backends = [row.get("backend") for row in matrix.get("backendRows", [])]
    if sorted(row_backends) != REQUIRED_BACKENDS or sorted(expected_backends) != REQUIRED_BACKENDS:
        errors.append(f"asyncBackendActivationMatrix.backendRows must cover dx12, vulkan, webgpu exactly: {row_backends}")
    activation_by_backend = {row["backend"]: row for row in activation_preflight["backendRows"]}
    adapter_by_backend = {row["backend"]: row for row in backend_adapters["backendAdapters"]}
    for row in matrix.get("backendRows", []):
        backend = row.get("backend")
        adapter = adapter_by_backend.get(backend)
        activation = activation_by_backend.get(backend)
        if not adapter or not activation:
            continue
        candidate = adapter["candidatePlans"][0]
        if row.get("adapter") != adapter["adapter"]:
            errors.append(f"asyncBackendActivationMatrix.{backend}.adapter must match backend adapter")
        if row.get("pass") != candidate["pass"]:
            errors.append(f"asyncBackendActivationMatrix.{backend}.pass must match backend adapter candidate")
        for field in ("requestedQueue", "executionQueue", "fallbackQueue"):
            if row.get(field) != candidate[field]:
                errors.append(f"asyncBackendActivationMatrix.{backend}.{field} must match backend adapter candidate")
        if row.get("adapterMode") != candidate["mode"]:
            errors.append(f"asyncBackendActivationMatrix.{backend}.adapterMode must match backend adapter candidate")
        if row.get("activationDecision") != activation["decision"]:
            errors.append(f"asyncBackendActivationMatrix.{backend}.activationDecision must match activation preflight")
        if row.get("activationAllowed") is not False:
            errors.append(f"asyncBackendActivationMatrix.{backend}.activationAllowed must be false")
        if row.get("effectiveSchedulerMode") != "fallback":
            errors.append(f"asyncBackendActivationMatrix.{backend}.effectiveSchedulerMode must be fallback")
        if row.get("effectiveAsyncEnabled") is not False:
            errors.append(f"asyncBackendActivationMatrix.{backend}.effectiveAsyncEnabled must be false")
        if row.get("fallbackCompatible") is not True:
            errors.append(f"asyncBackendActivationMatrix.{backend}.fallbackCompatible must be true")
        if row.get("denialReasonCount") != len(activation["denialReasons"]):
            errors.append(f"asyncBackendActivationMatrix.{backend}.denialReasonCount must match activation preflight")
    return errors


def render_markdown(matrix: dict[str, Any]) -> str:
    lines = [
        "# Bootstrap Async Backend Activation Matrix",
        "",
        "Generated from backend plan adapters and async scheduler activation preflight. Do not hand-edit.",
        "",
        f"- Graph: `{matrix['graph']}`",
        f"- Status: `{matrix['status']}`",
        f"- Global activation allowed: `{matrix['globalActivationAllowed']}`",
        f"- Source backend adapters: `{matrix['sourceBackendAdapters']}`",
        f"- Source activation preflight: `{matrix['sourceActivationPreflight']}`",
        "",
        "## Backend Rows",
        "",
        "| Backend | Adapter | Pass | Requested | Execution | Fallback | Adapter mode | Activation | Effective mode | Effective async | Denial reasons |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in matrix["backendRows"]:
        lines.append(
            f"| `{row['backend']}` | `{row['adapter']}` | `{row['pass']}` | `{row['requestedQueue']}` | "
            f"`{row['executionQueue']}` | `{row['fallbackQueue']}` | `{row['adapterMode']}` | "
            f"`{row['activationDecision']}` | `{row['effectiveSchedulerMode']}` | `{row['effectiveAsyncEnabled']}` | "
            f"{row['denialReasonCount']} |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(matrix: dict[str, Any], check: bool) -> list[str]:
    outputs = {OUTPUT: json.dumps(matrix, indent=2) + "\n", MARKDOWN_OUTPUT: render_markdown(matrix)}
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
    data, load_errors = load_render_graphs(manifest_path)
    errors = [*load_errors, *validate(data)]
    if errors:
        print(json.dumps({"status": "fail", "errors": errors}, indent=2))
        return 1
    try:
        backend_adapters = generated_adapters(data)["bootstrap-render-graph"]
        activation_preflight = build_preflight(build_summary(data))
    except ValueError as exc:
        print(json.dumps({"status": "fail", "errors": str(exc).splitlines()}, indent=2))
        return 1
    matrix = build_matrix(backend_adapters, activation_preflight)
    matrix_errors = validate_matrix(matrix, backend_adapters, activation_preflight)
    if matrix_errors:
        print(json.dumps({"status": "fail", "errors": matrix_errors}, indent=2))
        return 1
    stale = write_outputs(matrix, args.check)
    if stale:
        print(json.dumps({"status": "fail", "checked": True, "stale": stale}, indent=2))
        return 1
    print(json.dumps({
        "status": "pass",
        "checked": args.check,
        "matrix": repo_relative(OUTPUT),
        "markdown": repo_relative(MARKDOWN_OUTPUT),
        "backends": sorted(row["backend"] for row in matrix["backendRows"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
