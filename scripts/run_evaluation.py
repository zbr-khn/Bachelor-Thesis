"""Run the small illustrative baseline-versus-agent functional evaluation."""

from __future__ import annotations

import csv
import json
import time
from statistics import mean
from typing import Any

from study_planner.agent import StudyPlannerAgent
from study_planner.config import DATA_DIR, RESULTS_DIR
from study_planner.exceptions import InputValidationError
from study_planner.input_module import parse_goal
from study_planner.models import Severity, StudyPlan
from study_planner.reviewer import review_plan
from study_planner.tools import load_availability, save_json_result

FIELDS = [
    "case_id",
    "mode",
    "input_correctly_rejected",
    "schema_valid",
    "reviewer_passed",
    "issue_count",
    "error_count",
    "warning_count",
    "topic_coverage_ratio",
    "capacity_violation_count",
    "deadline_violation_count",
    "review_iterations",
    "revision_count",
    "runtime_ms",
    "final_task_count",
]


def _schema_valid(plan: StudyPlan) -> bool:
    return bool(
        plan.plan_id
        and plan.original_goal.description
        and all(task.task_id and task.title and task.estimated_minutes > 0 for task in plan.tasks)
    )


def _metric_row(
    case_id: str,
    mode: str,
    plan: StudyPlan,
    review: Any,
    runtime_ms: float,
    review_iterations: int,
) -> dict[str, Any]:
    errors = sum(issue.severity is Severity.ERROR for issue in review.issues)
    warnings = sum(issue.severity is Severity.WARNING for issue in review.issues)
    return {
        "case_id": case_id,
        "mode": mode,
        "input_correctly_rejected": False,
        "schema_valid": _schema_valid(plan),
        "reviewer_passed": review.passed,
        "issue_count": len(review.issues),
        "error_count": errors,
        "warning_count": warnings,
        "topic_coverage_ratio": review.coverage_ratio,
        "capacity_violation_count": review.capacity_violation_count,
        "deadline_violation_count": review.deadline_violation_count,
        "review_iterations": review_iterations,
        "revision_count": plan.revision_count,
        "runtime_ms": round(runtime_ms, 3),
        "final_task_count": len(plan.tasks),
    }


def main() -> None:
    """Execute real cases and generate CSV, JSON summary, and Markdown report."""
    cases = json.loads((DATA_DIR / "evaluation_cases.json").read_text(encoding="utf-8"))
    availability = load_availability()
    rows: list[dict[str, Any]] = []
    invalid_rejections = 0
    for case in cases:
        try:
            goal = parse_goal(case["goal"])
        except InputValidationError:
            rejected = not case["expect_valid"]
            invalid_rejections += int(rejected)
            rows.append(
                {
                    "case_id": case["case_id"],
                    "mode": "input_validation",
                    "input_correctly_rejected": rejected,
                    "schema_valid": False,
                    "reviewer_passed": False,
                    "issue_count": 0,
                    "error_count": 0,
                    "warning_count": 0,
                    "topic_coverage_ratio": 0,
                    "capacity_violation_count": 0,
                    "deadline_violation_count": 0,
                    "review_iterations": 0,
                    "revision_count": 0,
                    "runtime_ms": 0,
                    "final_task_count": 0,
                }
            )
            continue

        for mode in ("baseline", "rule"):
            started = time.perf_counter()
            result = StudyPlannerAgent().run(
                goal, mode=mode, auto_approve=True, save_outputs=False
            )
            runtime_ms = (time.perf_counter() - started) * 1000
            review = result.review or review_plan(result.plan, availability)
            iterations = sum(trace.component == "reviewer" for trace in result.traces)
            if mode == "baseline":
                iterations = 0
            rows.append(
                _metric_row(
                    case["case_id"], mode, result.plan, review, runtime_ms, iterations
                )
            )

    output_dir = RESULTS_DIR / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "evaluation_results.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    comparable = [row for row in rows if row["mode"] in {"baseline", "rule"}]
    summary: dict[str, Any] = {
        "evaluation_type": "Illustrative prototype evaluation; not a benchmark.",
        "case_count": len(cases),
        "valid_case_count": len({row["case_id"] for row in comparable}),
        "invalid_inputs_correctly_rejected": invalid_rejections,
        "generalization_warning": (
            "The small fictional case set does not support statistical or real-world "
            "generalization."
        ),
        "modes": {},
    }
    for mode in ("baseline", "rule"):
        selected = [row for row in comparable if row["mode"] == mode]
        summary["modes"][mode] = {
            "reviewer_pass_rate": round(
                mean(float(row["reviewer_passed"]) for row in selected), 4
            ),
            "mean_validation_error_count": round(
                mean(float(row["error_count"]) for row in selected), 4
            ),
            "mean_topic_coverage_ratio": round(
                mean(float(row["topic_coverage_ratio"]) for row in selected), 4
            ),
            "mean_runtime_ms": round(mean(float(row["runtime_ms"]) for row in selected), 4),
        }
    save_json_result(summary, output_dir / "evaluation_summary.json")

    baseline = summary["modes"]["baseline"]
    agent = summary["modes"]["rule"]
    baseline_pass = baseline["reviewer_pass_rate"]
    baseline_errors = baseline["mean_validation_error_count"]
    baseline_coverage = baseline["mean_topic_coverage_ratio"]
    agent_pass = agent["reviewer_pass_rate"]
    agent_errors = agent["mean_validation_error_count"]
    agent_coverage = agent["mean_topic_coverage_ratio"]
    report = f"""# Illustrative Prototype Evaluation

This is a small functional evaluation using fictional cases. It is not a benchmark and
does not demonstrate general real-world performance.

## Definitions

- **Baseline:** one-shot plan with no review or revision in its workflow.
- **Rule agent:** deterministic planning followed by explicit review and at most two revisions.

## Actual results

| Mode | Reviewer-pass rate | Mean validation errors | Mean topic coverage |
|---|---:|---:|---:|
| Baseline | {baseline_pass:.1%} | {baseline_errors:.3f} | {baseline_coverage:.1%} |
| Rule agent | {agent_pass:.1%} | {agent_errors:.3f} | {agent_coverage:.1%} |

Invalid inputs correctly rejected: {invalid_rejections}.

Results are reported as produced; no superiority is assumed. The small, authored case set,
fictional effort estimates, and deterministic rules are major threats to validity.
"""
    (output_dir / "evaluation_report.md").write_text(report, encoding="utf-8")
    print(f"Wrote {len(rows)} evaluation rows to {csv_path}")


if __name__ == "__main__":
    main()
