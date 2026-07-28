"""Revision-loop correction tests."""

from __future__ import annotations

from study_planner.input_module import parse_goal
from study_planner.planner import create_plan
from study_planner.reviewer import review_plan
from study_planner.revision import revise_plan
from study_planner.tools import load_availability, load_course_data


def test_revision_fixes_duplicate_and_deadline() -> None:
    goal = parse_goal(
        {
            "goal_id": "revise",
            "description": "Study Python",
            "subjects": ["Python Programming"],
            "topics": ["Python fundamentals"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-09",
            "available_hours_per_day": 2,
        }
    )
    plan = create_plan(goal, load_course_data(), load_availability())
    plan.tasks[1].task_id = plan.tasks[0].task_id
    plan.tasks[0].due_date = goal.start_date
    review = review_plan(plan, load_availability())
    revised = revise_plan(plan, review, load_availability())
    assert len({task.task_id for task in revised.tasks}) == len(revised.tasks)
    assert all(task.due_date == goal.final_deadline for task in revised.tasks)
    assert revised.revision_count == 1


def test_revision_trims_capacity_violation() -> None:
    goal = parse_goal(
        {
            "goal_id": "trim",
            "description": "Study Python",
            "subjects": ["Python Programming"],
            "topics": ["Python fundamentals"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-03",
            "available_hours_per_day": 1,
            "preferred_session_length_minutes": 60,
        }
    )
    plan = create_plan(goal, load_course_data(), load_availability())
    plan.tasks[0].estimated_minutes = 180
    plan.total_estimated_minutes = 180
    review = review_plan(plan, load_availability())
    revised = revise_plan(plan, review, load_availability())
    assert revised.total_estimated_minutes <= 60
