"""Deterministic, explainable study-task planning."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date
from typing import Any

from study_planner.models import Priority, StudyGoal, StudyPlan, StudyTask, utc_now
from study_planner.tools import daily_capacities


def _course_topics(
    goal: StudyGoal, courses: list[dict[str, Any]]
) -> list[tuple[str, str, int]]:
    indexed: dict[str, dict[str, Any]] = {
        str(course.get("name", "")).casefold(): course for course in courses
    }
    units_by_subject: dict[str, deque[tuple[str, str, int]]] = {}
    if goal.topics:
        fallback_subject = goal.subjects[0] if goal.subjects else "General study"
        for topic in goal.topics:
            matched_subject = fallback_subject
            minutes = goal.preferred_session_length_minutes
            for course in courses:
                for item in course.get("topics", []):
                    if str(item.get("name", "")).casefold() == topic.casefold():
                        matched_subject = str(course.get("name", fallback_subject))
                        minutes = int(item.get("estimated_minutes", minutes))
            units_by_subject.setdefault(matched_subject, deque()).append(
                (matched_subject, topic, minutes)
        )
    else:
        for subject in goal.subjects:
            matched_course = indexed.get(subject.casefold())
            topics = matched_course.get("topics", []) if matched_course else []
            if topics:
                units_by_subject[subject] = deque(
                    (subject, str(item["name"]), int(item["estimated_minutes"]))
                    for item in topics
                )
            else:
                units_by_subject[subject] = deque(
                    [(subject, f"{subject} core material", goal.preferred_session_length_minutes)]
                )

    # Round-robin prevents a tight plan from silently excluding later subjects.
    ordered: list[tuple[str, str, int]] = []
    queues = list(units_by_subject.values())
    while any(queues):
        for queue in queues:
            if queue:
                ordered.append(queue.popleft())
    return ordered


def _allocate(
    goal: StudyGoal,
    units: list[tuple[str, str, int]],
    capacities: dict[date, int],
) -> tuple[list[StudyTask], int]:
    remaining = dict(sorted(capacities.items()))
    tasks: list[StudyTask] = []
    requested_total = sum(minutes for _, _, minutes in units)
    task_number = 1
    queue = deque((subject, topic, required, required, 1) for subject, topic, required in units)
    while queue:
        subject, topic, topic_remaining, original_required, part = queue.popleft()
        day = next((item for item, available in remaining.items() if available > 0), None)
        if day is None:
            return tasks, requested_total
        duration = min(
            topic_remaining,
            goal.preferred_session_length_minutes,
            remaining[day],
        )
        suffix = (
            f" (part {part})" if original_required > duration or part > 1 else ""
        )
        tasks.append(
            StudyTask(
                task_id=f"T{task_number:03d}",
                title=f"Study {topic}{suffix}",
                description=f"Focused study session covering {topic}.",
                subject=subject,
                priority=goal.user_priority if part == 1 else Priority.MEDIUM,
                estimated_minutes=duration,
                scheduled_date=day,
                due_date=goal.final_deadline,
            )
        )
        remaining[day] -= duration
        topic_remaining -= duration
        task_number += 1
        if topic_remaining > 0:
            queue.append((subject, topic, topic_remaining, original_required, part + 1))
    return tasks, requested_total


def _add_closing_activity(
    goal: StudyGoal, tasks: list[StudyTask], capacities: dict[date, int]
) -> None:
    used: dict[date, int] = defaultdict(int)
    for task in tasks:
        used[task.scheduled_date] += task.estimated_minutes
    remaining = {day: limit - used[day] for day, limit in capacities.items()}
    available_day = next(
        (day for day in sorted(remaining, reverse=True) if remaining[day] >= 30),
        None,
    )
    if available_day is None:
        return
    examination = any(
        term in goal.description.casefold() for term in ("exam", "examination", "test")
    )
    title = "Final mock test and review" if examination else "Revision and recap"
    duration = min(goal.preferred_session_length_minutes, remaining[available_day])
    tasks.append(
        StudyTask(
            task_id=f"T{len(tasks) + 1:03d}",
            title=title,
            description="Consolidate learning and identify remaining knowledge gaps.",
            subject=goal.subjects[0] if goal.subjects else "General study",
            priority=Priority.HIGH if examination else Priority.MEDIUM,
            estimated_minutes=duration,
            scheduled_date=available_day,
            due_date=goal.final_deadline,
            dependencies=[task.task_id for task in tasks[-2:]],
        )
    )


def create_plan(
    goal: StudyGoal,
    courses: list[dict[str, Any]],
    availability: dict[date, int],
    mode: str = "rule",
) -> StudyPlan:
    """Create a capacity-aware plan using course data and deterministic rules."""
    capacities = daily_capacities(goal, availability)
    units = _course_topics(goal, courses)
    examination = any(
        term in goal.description.casefold() for term in ("exam", "examination", "test")
    )
    planning_capacities = capacities.copy()
    if examination and sum(planning_capacities.values()) >= 30:
        latest_day = max(planning_capacities)
        reserve = min(
            60,
            max(30, sum(planning_capacities.values()) // 5),
            planning_capacities[latest_day],
        )
        planning_capacities[latest_day] -= reserve
    tasks, requested_minutes = _allocate(goal, units, planning_capacities)
    _add_closing_activity(goal, tasks, capacities)
    capacity = sum(capacities.values())
    limitations: list[str] = []
    if requested_minutes > capacity:
        limitations.append(
            f"Requested learning effort ({requested_minutes} minutes) exceeds available "
            f"capacity ({capacity} minutes). The plan prioritizes a feasible subset; "
            f"{requested_minutes - capacity} minutes remain unscheduled."
        )
    notes = [
        "Tasks are allocated chronologically within the lower of user and CSV availability.",
        "Course effort estimates are fictional planning estimates, not guarantees.",
    ]
    return StudyPlan(
        plan_id=f"plan-{goal.goal_id}",
        original_goal=goal,
        created_at=utc_now(),
        mode=mode,
        tasks=tasks,
        total_estimated_minutes=sum(task.estimated_minutes for task in tasks),
        planning_notes=notes,
        limitations=limitations,
    )
