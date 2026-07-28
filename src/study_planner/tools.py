"""Allowlisted, path-restricted local data and scheduling tools."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from study_planner.config import DATA_DIR, RESULTS_DIR
from study_planner.exceptions import OutputError, ToolError
from study_planner.models import StudyGoal, StudyTask, to_primitive

ALLOWLISTED_TOOLS = frozenset(
    {
        "load_course_data",
        "load_availability",
        "calculate_available_minutes",
        "distribute_study_sessions",
        "calculate_topic_coverage",
        "save_json_result",
        "save_markdown_plan",
    }
)


def _within(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ToolError(f"Path is outside approved directory: {path}") from exc
    return resolved


def load_course_data(path: Path = DATA_DIR / "courses.json") -> list[dict[str, Any]]:
    """Read and minimally validate fictional course data from the data directory."""
    safe_path = _within(path, DATA_DIR)
    try:
        raw = json.loads(safe_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ToolError(f"Could not load course data: {exc}") from exc
    courses = raw.get("courses") if isinstance(raw, dict) else None
    if not isinstance(courses, list) or not all(isinstance(item, dict) for item in courses):
        raise ToolError("Course data must contain a 'courses' list.")
    return courses


def load_availability(path: Path = DATA_DIR / "availability.csv") -> dict[date, int]:
    """Read dated study capacity from the allowlisted CSV file."""
    safe_path = _within(path, DATA_DIR)
    result: dict[date, int] = {}
    try:
        with safe_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                day = date.fromisoformat(row["date"])
                minutes = int(row["available_minutes"])
                if minutes < 0:
                    raise ValueError("negative capacity")
                result[day] = minutes
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ToolError(f"Could not load availability: {exc}") from exc
    return result


def daily_capacities(
    goal: StudyGoal, availability: dict[date, int] | None = None
) -> dict[date, int]:
    """Return effective per-day capacity, respecting exclusions and user limits."""
    capacities: dict[date, int] = {}
    current = goal.start_date
    user_limit = int(goal.available_hours_per_day * 60)
    excluded = set(goal.excluded_days)
    while current <= goal.final_deadline:
        if current not in excluded:
            supplied = availability.get(current, user_limit) if availability else user_limit
            capacities[current] = min(user_limit, supplied)
        current += timedelta(days=1)
    return capacities


def calculate_available_minutes(
    goal: StudyGoal, availability: dict[date, int] | None = None
) -> int:
    """Calculate total capacity during the valid planning period."""
    return sum(daily_capacities(goal, availability).values())


def distribute_study_sessions(
    durations: Sequence[int], capacities: dict[date, int]
) -> list[tuple[date, int]]:
    """Allocate duration chunks greedily without exceeding daily capacity."""
    remaining = dict(sorted(capacities.items()))
    allocations: list[tuple[date, int]] = []
    for requested in durations:
        unallocated = requested
        while unallocated > 0:
            day = next((item for item, capacity in remaining.items() if capacity > 0), None)
            if day is None:
                return allocations
            chunk = min(unallocated, remaining[day])
            allocations.append((day, chunk))
            remaining[day] -= chunk
            unallocated -= chunk
    return allocations


def calculate_topic_coverage(goal: StudyGoal, tasks: Iterable[StudyTask]) -> float:
    """Return requested topic/subject coverage as a ratio between zero and one."""
    requested = goal.topics or goal.subjects
    if not requested:
        return 1.0
    searchable = " ".join(
        f"{task.title} {task.description} {task.subject}".casefold() for task in tasks
    )
    covered = sum(1 for item in requested if item.casefold() in searchable)
    return round(covered / len(requested), 4)


def save_json_result(value: Any, path: Path, results_root: Path = RESULTS_DIR) -> Path:
    """Serialize structured output safely beneath the results directory."""
    try:
        safe_path = _within(path, results_root)
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        safe_path.write_text(
            json.dumps(to_primitive(value), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except (OSError, TypeError, ToolError) as exc:
        raise OutputError(f"Could not save JSON result: {exc}") from exc
    return safe_path


def _plan_markdown(plan: Any) -> str:
    goal = plan.original_goal
    lines = [
        f"# Study Plan: {goal.description}",
        "",
        f"**Planning period:** {goal.start_date.isoformat()} to {goal.final_deadline.isoformat()}",
        f"**Mode:** {plan.mode}",
        f"**Review status:** {plan.review_status}",
        f"**Revision count:** {plan.revision_count}",
        f"**Approval status:** {plan.approval_status.value}",
        "",
        "## Assumptions and defaults",
        "",
    ]
    lines.extend(f"- {item}" for item in (goal.defaults_applied or ["No defaults applied."]))
    lines.extend(["", "## Daily task schedule", ""])
    grouped: dict[date, list[StudyTask]] = defaultdict(list)
    for task in plan.tasks:
        grouped[task.scheduled_date].append(task)
    for day, tasks in sorted(grouped.items()):
        lines.extend([f"### {day.isoformat()}", ""])
        for task in tasks:
            lines.append(
                f"- **{task.title}** — {task.subject}; {task.priority.value}; "
                f"{task.estimated_minutes} minutes (due {task.due_date.isoformat()})"
            )
        lines.append("")
    lines.extend(["## Planning notes", ""])
    lines.extend(f"- {item}" for item in (plan.planning_notes or ["None."]))
    lines.extend(["", "## Limitations", ""])
    limitations = plan.limitations or ["No material limitations identified."]
    lines.extend(f"- {item}" for item in limitations)
    lines.append("")
    return "\n".join(lines)


def save_markdown_plan(plan: Any, path: Path, results_root: Path = RESULTS_DIR) -> Path:
    """Save a readable study plan safely beneath the results directory."""
    try:
        safe_path = _within(path, results_root)
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        safe_path.write_text(_plan_markdown(plan), encoding="utf-8")
    except (OSError, ToolError) as exc:
        raise OutputError(f"Could not save Markdown plan: {exc}") from exc
    return safe_path
