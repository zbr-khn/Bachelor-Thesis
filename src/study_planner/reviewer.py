"""Deterministic critic for plan quality and constraint compliance."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date

from study_planner.models import (
    Priority,
    ReviewIssue,
    ReviewResult,
    Severity,
    StudyPlan,
)
from study_planner.tools import calculate_topic_coverage, daily_capacities


def review_plan(plan: StudyPlan, availability: dict[date, int]) -> ReviewResult:
    """Check a plan against explicit schema, deadline, coverage, and capacity rules."""
    issues: list[ReviewIssue] = []
    goal = plan.original_goal
    if not plan.tasks:
        issues.append(
            ReviewIssue("EMPTY_PLAN", Severity.ERROR, "The plan contains no tasks.")
        )
    ids = Counter(task.task_id for task in plan.tasks)
    duplicates = [task_id for task_id, count in ids.items() if count > 1]
    if duplicates:
        issues.append(
            ReviewIssue(
                "DUPLICATE_TASK_ID",
                Severity.ERROR,
                "Task IDs must be unique.",
                duplicates,
                "Assign stable unique task IDs.",
            )
        )

    for task in plan.tasks:
        if not task.title.strip():
            issues.append(
                ReviewIssue("MISSING_TITLE", Severity.ERROR, "Task title is empty.", [task.task_id])
            )
        if task.priority not in set(Priority):
            issues.append(
                ReviewIssue(
                    "INVALID_PRIORITY", Severity.ERROR, "Task priority is invalid.", [task.task_id]
                )
            )
        if task.estimated_minutes <= 0:
            issues.append(
                ReviewIssue(
                    "INVALID_DURATION",
                    Severity.ERROR,
                    "Task duration must be greater than zero.",
                    [task.task_id],
                )
            )
        if task.scheduled_date < goal.start_date or task.scheduled_date > goal.final_deadline:
            issues.append(
                ReviewIssue(
                    "DEADLINE_VIOLATION",
                    Severity.ERROR,
                    "Task is scheduled outside the planning period.",
                    [task.task_id],
                )
            )
        if task.due_date != goal.final_deadline:
            issues.append(
                ReviewIssue(
                    "MISSING_REQUIRED_DEADLINE",
                    Severity.ERROR,
                    "Task due date does not match the required final deadline.",
                    [task.task_id],
                )
            )

    capacities = daily_capacities(goal, availability)
    used: dict[date, int] = defaultdict(int)
    for task in plan.tasks:
        used[task.scheduled_date] += task.estimated_minutes
    capacity_days = [day for day, minutes in used.items() if minutes > capacities.get(day, 0)]
    if capacity_days:
        affected = [
            task.task_id for task in plan.tasks if task.scheduled_date in set(capacity_days)
        ]
        issues.append(
            ReviewIssue(
                "DAILY_CAPACITY_EXCEEDED",
                Severity.ERROR,
                f"Daily capacity is exceeded on {len(capacity_days)} day(s).",
                affected,
                "Move, shorten, or remove tasks until each day fits.",
            )
        )

    coverage = calculate_topic_coverage(goal, plan.tasks)
    if coverage < 1.0:
        severity = Severity.WARNING if plan.limitations else Severity.ERROR
        issues.append(
            ReviewIssue(
                "INCOMPLETE_COVERAGE",
                severity,
                f"Requested topic/subject coverage is {coverage:.0%}.",
                suggested_correction=(
                    "Represent missing items or state a transparent capacity limitation."
                ),
            )
        )
    total_capacity = sum(capacities.values())
    if plan.total_estimated_minutes > total_capacity:
        issues.append(
            ReviewIssue(
                "INFEASIBLE_WORKLOAD",
                Severity.ERROR,
                "Total planned workload exceeds available capacity.",
                suggested_correction=(
                    "Reduce the plan to capacity and state the unscheduled workload."
                ),
            )
        )
    examination = any(
        term in goal.description.casefold() for term in ("exam", "examination", "test")
    )
    has_assessment = any(
        term in f"{task.title} {task.description}".casefold()
        for task in plan.tasks
        for term in ("revision", "review", "mock test", "assessment", "recap")
    )
    if examination and not has_assessment:
        assessment_severity = (
            Severity.WARNING
            if plan.limitations and plan.total_estimated_minutes >= total_capacity
            else Severity.ERROR
        )
        issues.append(
            ReviewIssue(
                "MISSING_EXAM_REVIEW",
                assessment_severity,
                (
                    "Examination preparation has no separate revision or assessment "
                    "activity."
                ),
                suggested_correction="Add a revision or mock-test activity if capacity permits.",
            )
        )
    if coverage < 1.0 and not plan.limitations:
        issues.append(
            ReviewIssue(
                "MISSING_LIMITATION",
                Severity.ERROR,
                "An incomplete plan must state its limitation.",
                suggested_correction="Explain the capacity shortfall explicitly.",
            )
        )

    errors = [issue for issue in issues if issue.severity is Severity.ERROR]
    deadline_count = sum(
        issue.issue_code in {"DEADLINE_VIOLATION", "MISSING_REQUIRED_DEADLINE"}
        for issue in issues
    )
    return ReviewResult(
        passed=not errors,
        issues=issues,
        warnings=[issue.message for issue in issues if issue.severity is Severity.WARNING],
        coverage_ratio=coverage,
        capacity_violation_count=len(capacity_days),
        deadline_violation_count=deadline_count,
        summary=(
            "Plan passed all error-level checks."
            if not errors
            else f"Plan failed with {len(errors)} error-level issue(s)."
        ),
    )
