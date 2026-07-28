# Illustrative Evaluation Method

## Objective and definitions

The evaluation checks whether explicit prototype constraints are satisfied on a small,
fictional case set. It compares a one-shot baseline against the deterministic rule agent.
It is illustrative functional testing, not a benchmark or proof of practical learning
benefit.

- **Baseline:** validated input and a one-shot session plan; no reviewer or revision loop.
- **Agent:** capacity-aware deterministic planner, local critic, and up to two revisions.

## Cases and metrics

`data/evaluation_cases.json` contains a normal seven-day exam, multiple subjects, short
heavy deadline, impossible workload, excluded day, high-priority subject, omitted
optional fields, and contradictory dates. The invalid case tests correct rejection.

For valid cases the script records schema validity, reviewer outcome, issue/error/warning
counts, topic coverage, capacity/deadline violations, review iterations, revision count,
runtime, and task count. For invalid input it records whether rejection matched the case
expectation. The same external rule reviewer evaluates final baseline output solely for
measurement; this does not make review part of the baseline workflow.

## Procedure

1. Install the declared development dependencies with Python 3.11+.
2. Run `python scripts/run_evaluation.py`.
3. Inspect CSV rows and generated JSON/Markdown summary.
4. Run `python scripts/generate_figures.py`; figures read the CSV, not hard-coded values.
5. Optionally repeat and compare deterministic structural metrics. Runtime naturally varies.

## Limitations and threats to validity

The authored cases overlap the authored rules, use fictional effort estimates, and are
too few for statistical inference. Pass rate is rule conformity, not study effectiveness.
The baseline is only one reasonable simple implementation. Coverage uses transparent
text matching and may not capture conceptual equivalence. Runtime depends on hardware.
No learner outcomes, longitudinal behavior, independent raters, or real educational data
are included. Results must be reported even when the agent does not outperform baseline.
