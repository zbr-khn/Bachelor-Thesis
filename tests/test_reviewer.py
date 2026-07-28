"""Reviewer rule tests."""

from __future__ import annotations

from copy import deepcopy

from study_planner.input_module import parse_goal
from study_planner.models import StudyTask
from study_planner.planner import create_plan
from study_planner.reviewer import review_plan
from study_planner.tools import load_availability, load_course_data


def valid_plan() -> object:
    goal = parse_goal(
        {
            "goal_id": "review",
            "description": "Study Python",
            "subjects": ["Python Programming"],
            "topics": ["Python fundamentals"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-09",
            "available_hours_per_day": 2,
        }
    )
    return create_plan(goal, load_course_data(), load_availability())


def test_valid_plan_passes() -> None:
    assert review_plan(valid_plan(), load_availability()).passed  # type: ignore[arg-type]


def test_detects_duplicate_ids() -> None:
    plan = valid_plan()
    duplicate = deepcopy(plan.tasks[0])  # type: ignore[union-attr]
    plan.tasks.append(duplicate)  # type: ignore[union-attr]
    review = review_plan(plan, load_availability())  # type: ignore[arg-type]
    assert "DUPLICATE_TASK_ID" in {issue.issue_code for issue in review.issues}


def test_detects_capacity_and_deadline() -> None:
    plan = valid_plan()
    task: StudyTask = plan.tasks[0]  # type: ignore[union-attr]
    task.estimated_minutes = 999
    task.due_date = task.due_date.replace(day=8)
    plan.total_estimated_minutes = 999  # type: ignore[union-attr]
    review = review_plan(plan, load_availability())  # type: ignore[arg-type]
    codes = {issue.issue_code for issue in review.issues}
    assert {"DAILY_CAPACITY_EXCEEDED", "MISSING_REQUIRED_DEADLINE"} <= codes


def test_detects_missing_exam_assessment() -> None:
    plan = valid_plan()
    plan.original_goal.description = "Prepare for examination"  # type: ignore[union-attr]
    plan.tasks = plan.tasks[:1]  # type: ignore[union-attr]
    review = review_plan(plan, load_availability())  # type: ignore[arg-type]
    assert "MISSING_EXAM_REVIEW" in {issue.issue_code for issue in review.issues}
