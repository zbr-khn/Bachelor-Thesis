"""Execution-scoped short-term memory."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SessionMemory:
    """Transient values retained only during one agent run."""

    normalized_goal: dict[str, Any] = field(default_factory=dict)
    constraints: dict[str, Any] = field(default_factory=dict)
    tool_results: dict[str, Any] = field(default_factory=dict)
    draft_plan: dict[str, Any] = field(default_factory=dict)
    reviewer_feedback: list[dict[str, Any]] = field(default_factory=list)
    revision_history: list[dict[str, Any]] = field(default_factory=list)
    approval_status: str = "pending"

    def record(self, category: str, value: Any) -> None:
        """Store a supported memory category."""
        if not hasattr(self, category):
            raise ValueError(f"Unsupported memory category: {category}")
        setattr(self, category, value)
