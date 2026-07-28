"""Result-bundle creation."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from study_planner.config import RESULTS_DIR
from study_planner.models import AgentResult, to_primitive
from study_planner.tools import save_json_result, save_markdown_plan


def safe_run_id(value: str | None = None) -> str:
    """Return a filesystem-safe run identifier."""
    raw = value or datetime.now().strftime("%Y%m%dT%H%M%S")
    clean = re.sub(r"[^A-Za-z0-9_.-]", "-", raw).strip(".-")
    return clean or "run"


def save_result_bundle(
    result: AgentResult,
    run_id: str | None = None,
    results_root: Path = RESULTS_DIR,
) -> dict[str, str]:
    """Save plan JSON, Markdown, trace JSON, and review metadata."""
    destination = results_root / "demonstrations" / safe_run_id(run_id)
    plan_path = save_json_result(result.plan, destination / "plan.json", results_root)
    markdown_path = save_markdown_plan(
        result.plan, destination / "study_plan.md", results_root
    )
    trace_path = save_json_result(result.traces, destination / "execution_trace.json", results_root)
    metadata = {
        "review": to_primitive(result.review) if result.review else None,
        "revision_count": result.plan.revision_count,
        "approval_status": result.plan.approval_status,
        "mode": result.plan.mode,
        "provider": result.plan.provider,
        "model": result.plan.model,
    }
    review_path = save_json_result(metadata, destination / "review_metadata.json", results_root)
    return {
        "plan_json": str(plan_path),
        "plan_markdown": str(markdown_path),
        "trace_json": str(trace_path),
        "review_metadata": str(review_path),
    }
