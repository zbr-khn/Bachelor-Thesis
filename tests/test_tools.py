"""Allowlisted tool tests."""

from __future__ import annotations

import json
from datetime import date

import pytest

from study_planner.config import DATA_DIR
from study_planner.exceptions import OutputError, ToolError
from study_planner.input_module import parse_goal
from study_planner.tools import (
    calculate_available_minutes,
    distribute_study_sessions,
    load_availability,
    load_course_data,
    save_json_result,
)


def goal() -> object:
    return parse_goal(
        {
            "goal_id": "tools",
            "description": "Study Python",
            "subjects": ["Python Programming"],
            "start_date": "2026-08-03",
            "final_deadline": "2026-08-05",
            "available_hours_per_day": 2,
            "excluded_days": ["2026-08-04"],
        }
    )


def test_load_course_and_availability() -> None:
    assert len(load_course_data()) == 3
    assert load_availability()[date(2026, 8, 3)] == 120


def test_available_minutes_respects_exclusion() -> None:
    assert calculate_available_minutes(goal(), load_availability()) == 210  # type: ignore[arg-type]


def test_session_distribution_never_exceeds_capacity() -> None:
    allocations = distribute_study_sessions(
        [60, 80], {date(2026, 8, 3): 90, date(2026, 8, 4): 50}
    )
    assert sum(minutes for _, minutes in allocations) == 140
    assert sum(minutes for day, minutes in allocations if day == date(2026, 8, 3)) == 90


def test_rejects_read_outside_data(tmp_path: object) -> None:
    outside = tmp_path / "courses.json"  # type: ignore[operator]
    outside.write_text(json.dumps({"courses": []}), encoding="utf-8")
    with pytest.raises(ToolError, match="outside approved"):
        load_course_data(outside)


def test_json_output_is_restricted(tmp_path: object) -> None:
    root = tmp_path / "results"  # type: ignore[operator]
    saved = save_json_result({"ok": True}, root / "run" / "x.json", root)
    assert json.loads(saved.read_text(encoding="utf-8")) == {"ok": True}
    with pytest.raises(OutputError):
        save_json_result({}, DATA_DIR / "bad.json", root)
