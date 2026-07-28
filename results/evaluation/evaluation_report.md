# Illustrative Prototype Evaluation

This is a small functional evaluation using fictional cases. It is not a benchmark and
does not demonstrate general real-world performance.

## Definitions

- **Baseline:** one-shot plan with no review or revision in its workflow.
- **Rule agent:** deterministic planning followed by explicit review and at most two revisions.

## Actual results

| Mode | Reviewer-pass rate | Mean validation errors | Mean topic coverage |
|---|---:|---:|---:|
| Baseline | 71.4% | 0.571 | 100.0% |
| Rule agent | 100.0% | 0.000 | 90.5% |

Invalid inputs correctly rejected: 1.

Results are reported as produced; no superiority is assumed. The small, authored case set,
fictional effort estimates, and deterministic rules are major threats to validity.
