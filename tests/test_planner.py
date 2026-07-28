"""Planner behavior tests."""

from __future__ import annotations

from study_planner.input_module import parse_goal
from study_planner.planner import create_plan
from study_planner.tools import load_availability, load_course_data


def make_goal(**overrides: object) -> object:
    raw: dict[str, object] = {
        "goal_id": "plan",
        "description": "Prepare for Python examination",
        "subjects": ["Python Programming"],
        "topics": ["Python fundamentals", "Functions and modules"],
        "start_date": "2026-08-03",
        "final_deadline": "2026-08-09",
        "available_hours_per_day": 2,
        "preferred_session_length_minutes": 60,
        "user_priority": "High",
    }
    raw.update(overrides)
    return parse_goal(raw)


def test_generates_unique_structured_tasks() -> None:
    plan = create_plan(make_goal(), load_course_data(), load_availability())  # type: ignore[arg-type]
    assert plan.tasks
    assert len({task.task_id for task in plan.tasks}) == len(plan.tasks)
    assert all(task.estimated_minutes > 0 for task in plan.tasks)


def test_tasks_respect_dates_and_exclusion() -> None:
    goal = make_goal(excluded_days=["2026-08-04"])
    plan = create_plan(goal, load_course_data(), load_availability())  # type: ignore[arg-type]
    assert all(goal.start_date <= task.scheduled_date <= goal.final_deadline for task in plan.tasks)  # type: ignore[union-attr]
    assert all(task.scheduled_date not in goal.excluded_days for task in plan.tasks)  # type: ignore[union-attr]


def test_exam_gets_assessment_when_capacity_permits() -> None:
    plan = create_plan(make_goal(), load_course_data(), load_availability())  # type: ignore[arg-type]
    assert any("mock test" in task.title.casefold() for task in plan.tasks)


def test_impossible_workload_states_limitation() -> None:
    goal = make_goal(
        subjects=["Python Programming", "Database Systems", "Software Engineering"],
        topics=[],
        final_deadline="2026-08-04",
        available_hours_per_day=0.5,
        preferred_session_length_minutes=30,
    )
    plan = create_plan(goal, load_course_data(), load_availability())  # type: ignore[arg-type]
    assert plan.limitations
    assert plan.total_estimated_minutes <= 60
