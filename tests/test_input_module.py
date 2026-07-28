"""Input validation tests."""

from __future__ import annotations

import json

import pytest

from study_planner.exceptions import InputValidationError
from study_planner.input_module import load_goal_file, parse_goal
from study_planner.models import Priority


def valid_raw() -> dict[str, object]:
    return {
        "goal_id": "test",
        "description": "  Study   Python  ",
        "subjects": ["Python Programming"],
        "topics": ["Functions"],
        "start_date": "2026-08-03",
        "final_deadline": "2026-08-09",
        "available_hours_per_day": 2,
        "preferred_session_length_minutes": 60,
    }


def test_normalizes_and_defaults() -> None:
    goal = parse_goal(valid_raw())
    assert goal.description == "Study Python"
    assert goal.user_priority is Priority.MEDIUM
    assert goal.defaults_applied == ["user_priority defaulted to Medium"]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("description", " ", "description"),
        ("start_date", "03/08/2026", "ISO date"),
        ("available_hours_per_day", 0, "greater than 0"),
        ("preferred_session_length_minutes", 500, "daily capacity"),
    ],
)
def test_rejects_invalid_fields(field: str, value: object, message: str) -> None:
    raw = valid_raw()
    raw[field] = value
    with pytest.raises(InputValidationError, match=message):
        parse_goal(raw)


def test_rejects_contradictory_dates() -> None:
    raw = valid_raw()
    raw["final_deadline"] = "2026-08-01"
    with pytest.raises(InputValidationError, match="on or after"):
        parse_goal(raw)


def test_loads_goal_list_index(tmp_path: object) -> None:
    path = tmp_path / "goals.json"  # type: ignore[operator]
    path.write_text(json.dumps([valid_raw(), valid_raw()]), encoding="utf-8")
    assert load_goal_file(path, 1, tmp_path).goal_id == "test"


def test_rejects_goal_file_outside_approved_root(tmp_path: object) -> None:
    path = tmp_path / "goals.json"  # type: ignore[operator]
    path.write_text(json.dumps(valid_raw()), encoding="utf-8")
    approved = tmp_path / "approved"  # type: ignore[operator]
    approved.mkdir()
    with pytest.raises(InputValidationError, match="outside the approved"):
        load_goal_file(path, approved_root=approved)
