"""Typed domain models and JSON-safe serialization helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime
from enum import Enum, StrEnum
from typing import Any


class Priority(StrEnum):
    """Supported task priorities."""

    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Severity(StrEnum):
    """Reviewer issue severity."""

    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class ApprovalStatus(StrEnum):
    """Human oversight outcome."""

    PENDING = "pending"
    APPROVED = "approved"
    AUTO_APPROVED = "auto_approved_for_demonstration"
    REGENERATION_REQUESTED = "regeneration_requested"
    CANCELLED = "cancelled"


@dataclass
class StudyGoal:
    """Normalized study goal and planning constraints."""

    goal_id: str
    description: str
    subjects: list[str]
    topics: list[str]
    start_date: date
    final_deadline: date
    available_hours_per_day: float
    excluded_days: list[date]
    preferred_session_length_minutes: int
    user_priority: Priority
    additional_constraints: list[str]
    defaults_applied: list[str] = field(default_factory=list)


@dataclass
class StudyTask:
    """One scheduled unit of study work."""

    task_id: str
    title: str
    description: str
    subject: str
    priority: Priority
    estimated_minutes: int
    scheduled_date: date
    due_date: date
    dependencies: list[str] = field(default_factory=list)
    source: str = "rule-based planner"
    status: str = "planned"


@dataclass
class StudyPlan:
    """Structured study plan produced by a planning mode."""

    plan_id: str
    original_goal: StudyGoal
    created_at: datetime
    mode: str
    tasks: list[StudyTask]
    total_estimated_minutes: int
    planning_notes: list[str]
    review_status: str = "not_reviewed"
    revision_count: int = 0
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    limitations: list[str] = field(default_factory=list)
    provider: str = "deterministic-rules"
    model: str | None = None


@dataclass
class ReviewIssue:
    """One structured defect, warning, or informational observation."""

    issue_code: str
    severity: Severity
    message: str
    affected_task_ids: list[str] = field(default_factory=list)
    suggested_correction: str = ""


@dataclass
class ReviewResult:
    """Aggregate reviewer output."""

    passed: bool
    issues: list[ReviewIssue]
    warnings: list[str]
    coverage_ratio: float
    capacity_violation_count: int
    deadline_violation_count: int
    summary: str


@dataclass
class ExecutionTrace:
    """A factual, non-sensitive workflow event."""

    trace_id: str
    timestamp: datetime
    component: str
    action: str
    input_summary: str
    output_summary: str
    status: str
    duration_ms: float
    iteration: int = 0


@dataclass
class AgentResult:
    """Final plan, review, trace, and output paths."""

    plan: StudyPlan
    review: ReviewResult | None
    traces: list[ExecutionTrace]
    output_files: dict[str, str] = field(default_factory=dict)


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def to_primitive(value: Any) -> Any:
    """Recursively convert models, dates, and enums to JSON-safe values."""
    if hasattr(value, "__dataclass_fields__"):
        return to_primitive(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): to_primitive(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_primitive(item) for item in value]
    return value
