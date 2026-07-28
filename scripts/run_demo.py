"""Run reproducible demonstrations and save their real outputs."""

from __future__ import annotations

import json
from pathlib import Path

from study_planner.agent import StudyPlannerAgent
from study_planner.config import DATA_DIR
from study_planner.demonstrations import create_review_revision_defective_draft
from study_planner.input_module import parse_goal


def main() -> None:
    """Execute reproducible demonstrations and save their real outputs."""
    samples = json.loads((DATA_DIR / "sample_goals.json").read_text(encoding="utf-8"))
    cases = [
        ("demo-1-python-exam", samples[0], None),
        ("demo-2-multi-subject", samples[1], None),
        ("demo-3-impossible-workload", samples[3], None),
        (
            "demo-4-review-and-revision",
            {
                "goal_id": "review-revision-demo",
                "description": "Prepare for my Python examination with a corrected plan.",
                "subjects": ["Python Programming"],
                "topics": ["Python fundamentals", "Functions and modules"],
                "start_date": "2026-08-03",
                "final_deadline": "2026-08-05",
                "available_hours_per_day": 2,
                "excluded_days": [],
                "preferred_session_length_minutes": 60,
                "user_priority": "High",
                "additional_constraints": ["Include a revision or assessment task"],
            },
            create_review_revision_defective_draft,
        ),
    ]
    for run_id, raw, draft_plan_factory in cases:
        goal = parse_goal(raw)
        result = StudyPlannerAgent().run(
            goal,
            mode="rule",
            auto_approve=True,
            run_id=run_id,
            draft_plan_factory=draft_plan_factory,
        )
        destination = Path(result.output_files["plan_json"]).parent
        print(
            f"{run_id}: {len(result.plan.tasks)} tasks, "
            f"review={result.plan.review_status}, revisions={result.plan.revision_count}, "
            f"limitations={len(result.plan.limitations)} -> {destination}"
        )


if __name__ == "__main__":
    main()
