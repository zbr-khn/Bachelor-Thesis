"""Optional OpenAI-assisted planner with strict local validation and safe failure."""

from __future__ import annotations

import json
import os
from datetime import date
from typing import Any

from study_planner.exceptions import LLMProviderError
from study_planner.models import Priority, StudyGoal, StudyPlan, StudyTask, utc_now


def create_llm_plan(
    goal: StudyGoal,
    courses: list[dict[str, Any]],
    model: str,
) -> StudyPlan:
    """Request JSON tasks from OpenAI; raise a safe error for agent fallback."""
    if not os.getenv("OPENAI_API_KEY"):
        raise LLMProviderError("OPENAI_API_KEY is not set.")
    try:
        # The SDK is an optional runtime dependency; deterministic mode never imports it.
        from openai import OpenAI

        client = OpenAI()
        response = client.responses.create(
            model=model,
            input=[
                {
                    "role": "system",
                    "content": (
                        "Return only JSON for a bounded study plan. Do not claim human approval."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "goal": {
                                "description": goal.description,
                                "subjects": goal.subjects,
                                "topics": goal.topics,
                                "start_date": goal.start_date.isoformat(),
                                "final_deadline": goal.final_deadline.isoformat(),
                                "daily_minutes": int(goal.available_hours_per_day * 60),
                            },
                            "courses": courses,
                        }
                    ),
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "study_plan",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "tasks": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "title": {"type": "string"},
                                        "description": {"type": "string"},
                                        "subject": {"type": "string"},
                                        "priority": {
                                            "type": "string",
                                            "enum": ["High", "Medium", "Low"],
                                        },
                                        "estimated_minutes": {"type": "integer"},
                                        "scheduled_date": {"type": "string"},
                                    },
                                    "required": [
                                        "title",
                                        "description",
                                        "subject",
                                        "priority",
                                        "estimated_minutes",
                                        "scheduled_date",
                                    ],
                                    "additionalProperties": False,
                                },
                            },
                            "limitations": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["tasks", "limitations"],
                        "additionalProperties": False,
                    },
                }
            },
        )
        raw = json.loads(response.output_text)
        tasks: list[StudyTask] = []
        for index, item in enumerate(raw["tasks"], start=1):
            scheduled = date.fromisoformat(item["scheduled_date"])
            if not goal.start_date <= scheduled <= goal.final_deadline:
                raise ValueError("LLM task date is outside the planning period")
            duration = int(item["estimated_minutes"])
            if duration <= 0:
                raise ValueError("LLM duration must be positive")
            tasks.append(
                StudyTask(
                    task_id=f"L{index:03d}",
                    title=str(item["title"]).strip(),
                    description=str(item["description"]).strip(),
                    subject=str(item["subject"]).strip(),
                    priority=Priority(item["priority"]),
                    estimated_minutes=duration,
                    scheduled_date=scheduled,
                    due_date=goal.final_deadline,
                    source="OpenAI LLM-assisted planner",
                )
            )
        if not tasks:
            raise ValueError("LLM returned no tasks")
        return StudyPlan(
            plan_id=f"llm-{goal.goal_id}",
            original_goal=goal,
            created_at=utc_now(),
            mode="llm",
            tasks=tasks,
            total_estimated_minutes=sum(task.estimated_minutes for task in tasks),
            planning_notes=["LLM-generated draft; all fields are reviewed locally."],
            limitations=[str(item) for item in raw["limitations"]],
            provider="OpenAI",
            model=model,
        )
    except Exception as exc:
        raise LLMProviderError(f"LLM planning failed local validation: {exc}") from exc
