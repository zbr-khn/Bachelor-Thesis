"""Reproducible demonstration-only draft fixtures."""

from __future__ import annotations

from datetime import date
from typing import Any

from study_planner.models import Priority, StudyGoal, StudyPlan, StudyTask, utc_now


def create_review_revision_defective_draft(
    goal: StudyGoal,
    courses: list[dict[str, Any]],
    availability: dict[date, int],
) -> StudyPlan:
    """Create a realistic flawed exam draft for the review-and-revision demo.

    The defects are intentional and limited to the initial draft: two useful study
    sessions are placed on the first day, exceeding daily capacity, and no separate
    exam review or assessment task is included.
    """
    del courses, availability
    first_day = goal.start_date
    return StudyPlan(
        plan_id=f"defective-draft-{goal.goal_id}",
        original_goal=goal,
        created_at=utc_now(),
        mode="rule",
        tasks=[
            StudyTask(
                task_id="D001",
                title="Study Python fundamentals",
                description="Focused study session covering Python fundamentals.",
                subject="Python Programming",
                priority=Priority.HIGH,
                estimated_minutes=120,
                scheduled_date=first_day,
                due_date=goal.final_deadline,
                source="demonstration defective draft",
            ),
            StudyTask(
                task_id="D002",
                title="Study Functions and modules",
                description="Focused study session covering Functions and modules.",
                subject="Python Programming",
                priority=Priority.HIGH,
                estimated_minutes=60,
                scheduled_date=first_day,
                due_date=goal.final_deadline,
                source="demonstration defective draft",
            ),
        ],
        total_estimated_minutes=180,
        planning_notes=[
            "Intentional defective draft for demonstrating normal review and revision."
        ],
    )
