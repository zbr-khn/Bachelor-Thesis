"""Goal loading, normalization, interpretation, and validation."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

from study_planner.config import (
    DEFAULT_AVAILABLE_HOURS,
    DEFAULT_SESSION_MINUTES,
    PROJECT_ROOT,
)
from study_planner.exceptions import InputValidationError
from study_planner.models import Priority, StudyGoal


def _text(value: Any, field_name: str) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if not text:
        raise InputValidationError(f"{field_name} must not be empty.")
    return text


def _date(value: Any, field_name: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise InputValidationError(f"{field_name} must be an ISO date (YYYY-MM-DD).") from exc


def _string_list(value: Any, field_name: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InputValidationError(f"{field_name} must be a JSON list.")
    return [re.sub(r"\s+", " ", str(item)).strip() for item in value if str(item).strip()]


def parse_goal(raw: Mapping[str, Any]) -> StudyGoal:
    """Normalize and validate a goal mapping."""
    defaults: list[str] = []
    description = _text(raw.get("description"), "description")
    subjects = _string_list(raw.get("subjects"), "subjects")
    topics = _string_list(raw.get("topics", []), "topics")
    if not subjects and not topics:
        raise InputValidationError("At least one subject or topic is required.")
    start = _date(raw.get("start_date"), "start_date")
    deadline = _date(raw.get("final_deadline"), "final_deadline")
    if deadline < start:
        raise InputValidationError("final_deadline must be on or after start_date.")

    hours_raw = raw.get("available_hours_per_day")
    if hours_raw is None:
        hours = DEFAULT_AVAILABLE_HOURS
        defaults.append("available_hours_per_day defaulted to 2.0")
    else:
        try:
            hours = float(hours_raw)
        except (TypeError, ValueError) as exc:
            raise InputValidationError("available_hours_per_day must be numeric.") from exc
    if hours <= 0 or hours > 24:
        raise InputValidationError("available_hours_per_day must be greater than 0 and at most 24.")

    session_raw = raw.get("preferred_session_length_minutes")
    if session_raw is None:
        session = DEFAULT_SESSION_MINUTES
        defaults.append("preferred_session_length_minutes defaulted to 60")
    else:
        try:
            session = int(session_raw)
        except (TypeError, ValueError) as exc:
            raise InputValidationError(
                "preferred_session_length_minutes must be an integer."
            ) from exc
    if session <= 0 or session > int(hours * 60):
        raise InputValidationError(
            "preferred_session_length_minutes must be positive and no greater than daily capacity."
        )

    excluded_raw = raw.get("excluded_days", [])
    if not isinstance(excluded_raw, list):
        raise InputValidationError("excluded_days must be a JSON list.")
    excluded = [_date(item, "excluded_days item") for item in excluded_raw]
    if any(item < start or item > deadline for item in excluded):
        raise InputValidationError("excluded_days must fall within the planning period.")
    priority_raw = str(raw.get("user_priority", Priority.MEDIUM.value)).title()
    try:
        priority = Priority(priority_raw)
    except ValueError as exc:
        raise InputValidationError("user_priority must be High, Medium, or Low.") from exc
    if "user_priority" not in raw:
        defaults.append("user_priority defaulted to Medium")

    return StudyGoal(
        goal_id=_text(raw.get("goal_id", "goal"), "goal_id"),
        description=description,
        subjects=subjects,
        topics=topics,
        start_date=start,
        final_deadline=deadline,
        available_hours_per_day=hours,
        excluded_days=excluded,
        preferred_session_length_minutes=session,
        user_priority=priority,
        additional_constraints=_string_list(
            raw.get("additional_constraints", []), "additional_constraints"
        ),
        defaults_applied=defaults,
    )


def load_goal_file(
    path: Path, goal_index: int = 0, approved_root: Path = PROJECT_ROOT
) -> StudyGoal:
    """Load a goal from an approved JSON file."""
    if path.suffix.lower() != ".json":
        raise InputValidationError("Goal files must use JSON.")
    try:
        safe_path = path.resolve()
        safe_path.relative_to(approved_root.resolve())
    except ValueError as exc:
        raise InputValidationError("Goal file is outside the approved project directory.") from exc
    try:
        raw = json.loads(safe_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputValidationError(f"Could not read goal file: {exc}") from exc
    if isinstance(raw, list):
        if goal_index < 0 or goal_index >= len(raw):
            raise InputValidationError("goal-index is outside the goal list.")
        selected = raw[goal_index]
    else:
        selected = raw
    if not isinstance(selected, dict):
        raise InputValidationError("Selected goal must be a JSON object.")
    return parse_goal(selected)


def interactive_goal() -> StudyGoal:
    """Collect essential values interactively, applying documented defaults."""
    description = input("Study goal: ")
    subjects = input("Subjects (comma-separated): ")
    start_date = input("Start date (YYYY-MM-DD): ")
    deadline = input("Final deadline (YYYY-MM-DD): ")
    return parse_goal(
        {
            "goal_id": "interactive-goal",
            "description": description,
            "subjects": [item.strip() for item in subjects.split(",") if item.strip()],
            "topics": [],
            "start_date": start_date,
            "final_deadline": deadline,
        }
    )
