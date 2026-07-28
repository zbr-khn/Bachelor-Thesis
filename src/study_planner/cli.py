"""Command-line interface for interactive and reproducible runs."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from study_planner.agent import StudyPlannerAgent
from study_planner.config import DATA_DIR
from study_planner.exceptions import StudyPlannerError
from study_planner.input_module import interactive_goal, load_goal_file
from study_planner.models import StudyPlan


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI parser."""
    parser = argparse.ArgumentParser(
        prog="study-planner",
        description="Create a transparent, bounded study-task plan.",
    )
    parser.add_argument("--mode", choices=("rule", "llm", "baseline"), default="rule")
    parser.add_argument("--demo", action="store_true", help="Use the first sample goal.")
    parser.add_argument("--goal-file", type=Path, help="JSON object or list of goals.")
    parser.add_argument("--goal-index", type=int, default=0, help="Index in a JSON goal list.")
    parser.add_argument("--auto-approve", action="store_true")
    parser.add_argument("--run-id", help="Optional output directory identifier.")
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Run the workflow without final result files (useful for smoke checks).",
    )
    return parser


def _approval_prompt(plan: object) -> str:
    typed_plan = plan if isinstance(plan, StudyPlan) else None
    if typed_plan is not None:
        print(
            f"\nDraft summary: {len(typed_plan.tasks)} tasks, "
            f"{typed_plan.total_estimated_minutes} minutes, "
            f"review={typed_plan.review_status}, revisions={typed_plan.revision_count}"
        )
        if typed_plan.limitations:
            print("Limitations: " + " ".join(typed_plan.limitations))
    return input("Approve, regenerate, or cancel? [a/r/c]: ")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process status."""
    args = build_parser().parse_args(argv)
    try:
        if args.demo:
            goal = load_goal_file(DATA_DIR / "sample_goals.json", 0)
        elif args.goal_file:
            goal = load_goal_file(args.goal_file, args.goal_index)
        else:
            goal = interactive_goal()
        result = StudyPlannerAgent().run(
            goal,
            mode=args.mode,
            auto_approve=args.auto_approve,
            approval_callback=None if args.auto_approve else _approval_prompt,
            run_id=args.run_id,
            save_outputs=not args.no_save,
        )
    except (StudyPlannerError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(
        f"Plan status: {result.plan.review_status}; tasks: {len(result.plan.tasks)}; "
        f"minutes: {result.plan.total_estimated_minutes}; "
        f"approval: {result.plan.approval_status.value}"
    )
    if result.output_files:
        print(f"Results: {Path(result.output_files['plan_json']).parent}")
    elif result.plan.approval_status.value == "regeneration_requested":
        print("Regeneration was requested; run the command again with adjusted constraints.")
    else:
        print("No final output was saved.")
    return 0
