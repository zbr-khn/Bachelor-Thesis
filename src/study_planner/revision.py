"""Bounded deterministic correction rules driven by reviewer feedback."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from study_planner.models import Priority, ReviewResult, StudyPlan, StudyTask
from study_planner.tools import daily_capacities


def _renumber(tasks: list[StudyTask]) -> None:
    for number, task in enumerate(tasks, start=1):
        task.task_id = f"T{number:03d}"


def revise_plan(
    plan: StudyPlan, review: ReviewResult, availability: dict[date, int]
) -> StudyPlan:
    """Apply only corrections corresponding to structured review issue codes."""
    codes = {issue.issue_code for issue in review.issues}
    goal = plan.original_goal
    if "INVALID_DURATION" in codes:
        plan.tasks = [task for task in plan.tasks if task.estimated_minutes > 0]
    if "MISSING_TITLE" in codes:
        for task in plan.tasks:
            if not task.title.strip():
                task.title = f"Study {task.subject}"
    if "INVALID_PRIORITY" in codes:
        for task in plan.tasks:
            if task.priority not in set(Priority):
                task.priority = Priority.MEDIUM
    if "DEADLINE_VIOLATION" in codes:
        for task in plan.tasks:
            task.scheduled_date = min(
                goal.final_deadline, max(goal.start_date, task.scheduled_date)
            )
    if "MISSING_REQUIRED_DEADLINE" in codes:
        for task in plan.tasks:
            task.due_date = goal.final_deadline
    if "DUPLICATE_TASK_ID" in codes:
        _renumber(plan.tasks)

    if {"DAILY_CAPACITY_EXCEEDED", "INFEASIBLE_WORKLOAD"} & codes:
        capacities = daily_capacities(goal, availability)
        remaining = dict(sorted(capacities.items()))
        feasible: list[StudyTask] = []
        removed_minutes = 0
        ordered_tasks = sorted(
            plan.tasks,
            key=lambda item: (item.priority is not Priority.HIGH, item.scheduled_date),
        )
        for task in ordered_tasks:
            day = next((item for item, value in remaining.items() if value > 0), None)
            if day is None:
                removed_minutes += task.estimated_minutes
                continue
            original_duration = task.estimated_minutes
            duration = min(task.estimated_minutes, remaining[day])
            task.scheduled_date = day
            task.estimated_minutes = duration
            remaining[day] -= duration
            feasible.append(task)
            removed_minutes += max(0, original_duration - duration)
        plan.tasks = feasible
        if removed_minutes or "INFEASIBLE_WORKLOAD" in codes:
            plan.limitations.append(
                "Revision reduced or rescheduled work to fit the available study capacity."
            )

    if "MISSING_EXAM_REVIEW" in codes:
        capacities = daily_capacities(goal, availability)
        used: dict[date, int] = defaultdict(int)
        for task in plan.tasks:
            used[task.scheduled_date] += task.estimated_minutes
        day = next(
            (
                item
                for item in sorted(capacities, reverse=True)
                if capacities[item] - used[item] >= 30
            ),
            None,
        )
        if day is not None:
            plan.tasks.append(
                StudyTask(
                    task_id=f"T{len(plan.tasks) + 1:03d}",
                    title="Final revision and mock test",
                    description="Review key material and attempt a short assessment.",
                    subject=goal.subjects[0] if goal.subjects else "General study",
                    priority=Priority.HIGH,
                    estimated_minutes=min(60, capacities[day] - used[day]),
                    scheduled_date=day,
                    due_date=goal.final_deadline,
                    source="deterministic revision",
                )
            )
        else:
            limitation = (
                "No capacity remained for a separate mock test; integrate self-checks "
                "into sessions."
            )
            if limitation not in plan.limitations:
                plan.limitations.append(limitation)
    if "MISSING_LIMITATION" in codes:
        plan.limitations.append(
            "Available capacity does not permit complete coverage of every requested item."
        )

    _renumber(plan.tasks)
    plan.total_estimated_minutes = sum(task.estimated_minutes for task in plan.tasks)
    plan.revision_count += 1
    return plan
