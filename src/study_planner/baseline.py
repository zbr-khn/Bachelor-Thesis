"""Simple one-shot comparison planner without critique or revision."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from study_planner.models import Priority, StudyGoal, StudyPlan, StudyTask, utc_now


def create_baseline_plan(goal: StudyGoal, courses: list[dict[str, Any]]) -> StudyPlan:
    """Create a reasonable one-shot plan by spreading subject/topic sessions by day."""
    requested = goal.topics or goal.subjects
    valid_days = [
        goal.start_date + timedelta(days=offset)
        for offset in range((goal.final_deadline - goal.start_date).days + 1)
        if goal.start_date + timedelta(days=offset) not in goal.excluded_days
    ]
    tasks: list[StudyTask] = []
    for index, item in enumerate(requested):
        if not valid_days:
            break
        subject = (
            goal.subjects[index % len(goal.subjects)] if goal.subjects else "General study"
        )
        tasks.append(
            StudyTask(
                task_id=f"B{index + 1:03d}",
                title=f"Study {item}",
                description=f"One-shot baseline session covering {item}.",
                subject=subject,
                priority=goal.user_priority if index == 0 else Priority.MEDIUM,
                estimated_minutes=goal.preferred_session_length_minutes,
                scheduled_date=valid_days[index % len(valid_days)],
                due_date=goal.final_deadline,
                source="baseline planner",
            )
        )
    return StudyPlan(
        plan_id=f"baseline-{goal.goal_id}",
        original_goal=goal,
        created_at=utc_now(),
        mode="baseline",
        tasks=tasks,
        total_estimated_minutes=sum(task.estimated_minutes for task in tasks),
        planning_notes=["One-shot baseline: no critic or revision loop was used."],
        review_status="not_reviewed_by_workflow",
    )
