"""Bounded orchestrator for planning, critique, revision, approval, and output."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from study_planner.baseline import create_baseline_plan
from study_planner.config import MAX_REVISIONS, RESULTS_DIR, get_settings
from study_planner.exceptions import LLMProviderError
from study_planner.llm_provider import create_llm_plan
from study_planner.memory import SessionMemory
from study_planner.models import (
    AgentResult,
    ApprovalStatus,
    ExecutionTrace,
    StudyGoal,
    StudyPlan,
    to_primitive,
    utc_now,
)
from study_planner.output import save_result_bundle
from study_planner.planner import create_plan
from study_planner.reviewer import review_plan
from study_planner.revision import revise_plan
from study_planner.tools import (
    calculate_available_minutes,
    load_availability,
    load_course_data,
)

ApprovalCallback = Callable[[object], str]
DraftPlanFactory = Callable[[StudyGoal, list[dict[str, Any]], dict[date, int]], StudyPlan]


def _plan_snapshot(plan: StudyPlan) -> str:
    """Return a compact factual summary of scheduled tasks for trace output."""
    return "; ".join(
        (
            f"{task.task_id} {task.scheduled_date.isoformat()} "
            f"{task.estimated_minutes}m {task.title}"
        )
        for task in plan.tasks
    )


class StudyPlannerAgent:
    """Coordinate allowlisted components with a two-revision ceiling."""

    def __init__(self, results_root: Path = RESULTS_DIR) -> None:
        self.results_root = results_root
        self.memory = SessionMemory()
        self.traces: list[ExecutionTrace] = []

    def _trace(
        self,
        component: str,
        action: str,
        input_summary: str,
        output_summary: str,
        started: float,
        iteration: int = 0,
        status: str = "success",
    ) -> None:
        self.traces.append(
            ExecutionTrace(
                trace_id=str(uuid.uuid4()),
                timestamp=utc_now(),
                component=component,
                action=action,
                input_summary=input_summary,
                output_summary=output_summary,
                status=status,
                duration_ms=round((time.perf_counter() - started) * 1000, 3),
                iteration=iteration,
            )
        )

    def run(
        self,
        goal: StudyGoal,
        mode: str = "rule",
        auto_approve: bool = False,
        approval_callback: ApprovalCallback | None = None,
        run_id: str | None = None,
        save_outputs: bool = True,
        draft_plan_factory: DraftPlanFactory | None = None,
    ) -> AgentResult:
        """Execute one bounded planning session."""
        if mode not in {"rule", "llm", "baseline"}:
            raise ValueError("mode must be rule, llm, or baseline")
        if draft_plan_factory is not None and mode != "rule":
            raise ValueError("draft_plan_factory is only supported in rule mode")
        self.memory = SessionMemory()
        self.traces = []
        started = time.perf_counter()
        self.memory.normalized_goal = to_primitive(goal)
        self._trace(
            "input",
            "validate_and_interpret_goal",
            f"Goal {goal.goal_id}",
            f"{len(goal.subjects)} subject(s), {len(goal.topics)} explicit topic(s)",
            started,
        )

        started = time.perf_counter()
        courses = load_course_data()
        self.memory.tool_results["course_count"] = len(courses)
        self._trace(
            "tool",
            "load_course_data",
            "Approved courses.json",
            f"Loaded {len(courses)} fictional courses",
            started,
        )
        started = time.perf_counter()
        availability = load_availability()
        capacity = calculate_available_minutes(goal, availability)
        self.memory.tool_results["available_minutes"] = capacity
        self._trace(
            "tool",
            "load_availability_and_calculate_capacity",
            f"{goal.start_date} to {goal.final_deadline}",
            f"Calculated {capacity} available minutes",
            started,
        )

        started = time.perf_counter()
        if mode == "baseline":
            plan = create_baseline_plan(goal, courses)
            self._trace(
                "baseline",
                "one_shot_plan",
                f"Goal {goal.goal_id}",
                f"Created {len(plan.tasks)} tasks without review or revision",
                started,
            )
            review = None
        else:
            if draft_plan_factory is not None:
                plan = draft_plan_factory(goal, courses, availability)
                self._trace(
                    "planner",
                    "inject_defective_draft",
                    f"Goal {goal.goal_id}; capacity {capacity} minutes",
                    (
                        f"Initial draft contains {len(plan.tasks)} tasks and "
                        f"{plan.total_estimated_minutes} planned minutes: "
                        f"{_plan_snapshot(plan)}"
                    ),
                    started,
                )
            elif mode == "llm":
                settings = get_settings()
                try:
                    plan = create_llm_plan(goal, courses, settings.openai_model)
                    output = f"Created {len(plan.tasks)} LLM-generated tasks"
                    status = "success"
                except LLMProviderError as exc:
                    plan = create_plan(goal, courses, availability, mode="llm")
                    plan.provider = "deterministic-rules-fallback"
                    plan.model = settings.openai_model
                    plan.planning_notes.append(f"Safe LLM fallback used: {exc}")
                    output = "LLM unavailable or invalid; used deterministic fallback"
                    status = "fallback"
                self._trace(
                    "planner",
                    "llm_assisted_plan",
                    f"Goal {goal.goal_id}; model metadata {settings.openai_model}",
                    output,
                    started,
                    status=status,
                )
            else:
                plan = create_plan(goal, courses, availability)
                self._trace(
                    "planner",
                    "create_draft_plan",
                    f"Goal {goal.goal_id}; capacity {capacity} minutes",
                    f"Created {len(plan.tasks)} capacity-aware tasks",
                    started,
                )
            self.memory.draft_plan = to_primitive(plan)
            iteration = 0
            while True:
                started = time.perf_counter()
                review = review_plan(plan, availability)
                self.memory.reviewer_feedback.append(to_primitive(review))
                self._trace(
                    "reviewer",
                    "review_plan",
                    f"{len(plan.tasks)} tasks",
                    (
                        f"{review.summary} Issues: "
                        f"{', '.join(issue.issue_code for issue in review.issues) or 'none'}"
                    ),
                    started,
                    iteration,
                )
                if review.passed or iteration >= MAX_REVISIONS:
                    break
                iteration += 1
                started = time.perf_counter()
                issue_codes = sorted({issue.issue_code for issue in review.issues})
                plan = revise_plan(plan, review, availability)
                self.memory.revision_history.append(
                    {"iteration": iteration, "issue_codes": issue_codes}
                )
                self._trace(
                    "revision",
                    "revise_plan",
                    f"Issues: {', '.join(issue_codes)}",
                    (
                        "Revised plan: applied deterministic corrections; "
                        f"{len(plan.tasks)} tasks, {plan.total_estimated_minutes} minutes, "
                        f"revision_count={plan.revision_count}: {_plan_snapshot(plan)}"
                    ),
                    started,
                    iteration,
                )
            plan.review_status = "passed" if review.passed else "failed_after_bounded_revision"

        started = time.perf_counter()
        if auto_approve:
            plan.approval_status = ApprovalStatus.AUTO_APPROVED
            approval_note = (
                "Auto-approved for reproducible demonstration; not external human review"
            )
        elif approval_callback is not None:
            decision = approval_callback(plan).strip().lower()
            mapping = {
                "approve": ApprovalStatus.APPROVED,
                "a": ApprovalStatus.APPROVED,
                "regenerate": ApprovalStatus.REGENERATION_REQUESTED,
                "r": ApprovalStatus.REGENERATION_REQUESTED,
                "cancel": ApprovalStatus.CANCELLED,
                "c": ApprovalStatus.CANCELLED,
            }
            plan.approval_status = mapping.get(decision, ApprovalStatus.CANCELLED)
            approval_note = f"Interactive decision: {plan.approval_status.value}"
        else:
            plan.approval_status = ApprovalStatus.PENDING
            approval_note = "Awaiting human approval"
        self.memory.approval_status = plan.approval_status.value
        self._trace(
            "human_oversight",
            "approval",
            "Plan summary presented or automation flag evaluated",
            approval_note,
            started,
        )

        result = AgentResult(plan=plan, review=review, traces=self.traces)
        if save_outputs and plan.approval_status not in {
            ApprovalStatus.CANCELLED,
            ApprovalStatus.REGENERATION_REQUESTED,
        }:
            result.output_files = save_result_bundle(result, run_id, self.results_root)
            started = time.perf_counter()
            self._trace(
                "output",
                "save_result_bundle",
                "Approved project results directory",
                f"Saved {len(result.output_files)} result files",
                started,
            )
            # Re-save trace so it includes the output event itself.
            from study_planner.tools import save_json_result

            save_json_result(
                self.traces,
                Path(result.output_files["trace_json"]),
                self.results_root,
            )
        return result
