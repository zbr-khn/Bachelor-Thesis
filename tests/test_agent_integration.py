"""Full deterministic workflow tests."""

from __future__ import annotations

import json

from study_planner.agent import StudyPlannerAgent
from study_planner.demonstrations import create_review_revision_defective_draft
from study_planner.input_module import parse_goal
from study_planner.models import (
    ApprovalStatus,
    ReviewIssue,
    ReviewResult,
    Severity,
)


def goal() -> object:
    return parse_goal(
        {
            "goal_id": "integration",
            "description": "Prepare for Python examination",
            "subjects": ["Python Programming"],
            "topics": ["Python fundamentals", "Functions and modules"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-09",
            "available_hours_per_day": 2,
        }
    )


def test_complete_rule_mode_saves_bundle(tmp_path: object) -> None:
    result = StudyPlannerAgent(tmp_path).run(  # type: ignore[arg-type]
        goal(), mode="rule", auto_approve=True, run_id="test-run"  # type: ignore[arg-type]
    )
    assert result.review and result.review.passed
    assert result.plan.approval_status is ApprovalStatus.AUTO_APPROVED
    assert set(result.output_files) == {
        "plan_json",
        "plan_markdown",
        "trace_json",
        "review_metadata",
    }
    trace = json.loads(
        (tmp_path / "demonstrations/test-run/execution_trace.json").read_text(encoding="utf-8")  # type: ignore[operator]
    )
    assert {item["component"] for item in trace} >= {"tool", "reviewer", "human_oversight"}


def test_baseline_has_no_review_loop(tmp_path: object) -> None:
    result = StudyPlannerAgent(tmp_path).run(  # type: ignore[arg-type]
        goal(), mode="baseline", auto_approve=True, save_outputs=False  # type: ignore[arg-type]
    )
    assert result.review is None
    assert not any(trace.component == "reviewer" for trace in result.traces)


def test_llm_without_key_falls_back(monkeypatch: object, tmp_path: object) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)  # type: ignore[union-attr]
    result = StudyPlannerAgent(tmp_path).run(  # type: ignore[arg-type]
        goal(), mode="llm", auto_approve=True, save_outputs=False  # type: ignore[arg-type]
    )
    assert result.plan.provider == "deterministic-rules-fallback"
    assert result.review and result.review.passed


def test_revision_count_never_exceeds_two(monkeypatch: object, tmp_path: object) -> None:
    review_calls = 0

    def persistent_failure(plan: object, availability: object) -> ReviewResult:
        nonlocal review_calls
        review_calls += 1
        return ReviewResult(
            passed=False,
            issues=[ReviewIssue("FORCED_TEST_ISSUE", Severity.ERROR, "Persistent defect.")],
            warnings=[],
            coverage_ratio=1.0,
            capacity_violation_count=0,
            deadline_violation_count=0,
            summary="Forced persistent failure.",
        )

    def count_revision(plan: object, review: object, availability: object) -> object:
        plan.revision_count += 1  # type: ignore[union-attr]
        return plan

    monkeypatch.setattr("study_planner.agent.review_plan", persistent_failure)  # type: ignore[union-attr]
    monkeypatch.setattr("study_planner.agent.revise_plan", count_revision)  # type: ignore[union-attr]
    result = StudyPlannerAgent(tmp_path).run(  # type: ignore[arg-type]
        goal(), mode="rule", auto_approve=True, save_outputs=False  # type: ignore[arg-type]
    )
    assert result.plan.revision_count == 2
    assert review_calls == 3
    assert result.plan.review_status == "failed_after_bounded_revision"


def test_review_and_revision_demo_repairs_defective_draft(tmp_path: object) -> None:
    demo_goal = parse_goal(
        {
            "goal_id": "review-revision-demo-test",
            "description": "Prepare for my Python examination with a corrected plan.",
            "subjects": ["Python Programming"],
            "topics": ["Python fundamentals", "Functions and modules"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-05",
            "available_hours_per_day": 2,
            "preferred_session_length_minutes": 60,
            "user_priority": "High",
            "additional_constraints": ["Include a revision or assessment task"],
        }
    )
    result = StudyPlannerAgent(tmp_path).run(  # type: ignore[arg-type]
        demo_goal,
        mode="rule",
        auto_approve=True,
        run_id="demo-4-review-and-revision",
        draft_plan_factory=create_review_revision_defective_draft,
    )

    assert result.review and result.review.passed
    assert result.plan.review_status == "passed"
    assert result.plan.revision_count >= 1
    assert any(
        "mock test" in f"{task.title} {task.description}".casefold()
        or "assessment" in f"{task.title} {task.description}".casefold()
        for task in result.plan.tasks
    )

    trace = json.loads(
        (
            tmp_path
            / "demonstrations/demo-4-review-and-revision/execution_trace.json"  # type: ignore[operator]
        ).read_text(encoding="utf-8")
    )
    actions = [item["action"] for item in trace]
    reviewer_events = [item for item in trace if item["component"] == "reviewer"]
    revision_events = [item for item in trace if item["component"] == "revision"]

    assert "inject_defective_draft" in actions
    assert any("DAILY_CAPACITY_EXCEEDED" in item["output_summary"] for item in reviewer_events)
    assert any("MISSING_EXAM_REVIEW" in item["output_summary"] for item in reviewer_events)
    assert revision_events
    assert "Revised plan:" in revision_events[0]["output_summary"]
    assert len(reviewer_events) >= 2
    assert "Plan passed all error-level checks" in reviewer_events[-1]["output_summary"]
