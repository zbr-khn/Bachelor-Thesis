# Agentic Study Task Planning System

A reproducible command-line research prototype supporting the bachelor thesis
“A Literature-Based Analysis of Agentic AI for Task Automation: Opportunities,
Challenges, and a Lightweight Prototype Demonstration.”

This is a bounded demonstration, not a production application, educational adviser,
benchmark, or general-purpose autonomous agent. Course data and effort estimates are
fictional. A person remains responsible for accepting, changing, or rejecting every plan.

## Features

- Deterministic rule mode that needs no API key or internet connection
- One-shot baseline for an illustrative functional comparison
- Optional OpenAI-assisted draft generation with structured JSON, local validation, and
  deterministic fallback
- Allowlisted JSON/CSV data tools with project-directory path restrictions
- Capacity-aware task breakdown, priorities, durations, dates, recap, and exam assessment
- Explicit rule-based critique and a maximum of two correction attempts
- Execution-scoped memory, factual JSON trace, structured plan, and readable Markdown
- Interactive approval plus clearly labelled auto-approval for automated demonstrations

## Architecture

The CLI validates a goal, the agent loads local course and availability data, and the
planner creates a draft. In agent modes a reviewer evaluates explicit rules and sends
structured issue codes to deterministic revision rules, at most twice. Approval precedes
final output. Baseline mode deliberately omits critique and revision but uses the same
validated input. See [architecture](docs/architecture.md) and
[implementation details](docs/implementation.md).

## Requirements and installation

- Python 3.11 or newer
- No runtime dependency for deterministic operation
- Matplotlib for figures; OpenAI SDK only for optional LLM mode

```bash
python3.11 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

Optional LLM support:

```bash
python -m pip install -e ".[llm]"
export OPENAI_API_KEY="..."            # never put the value in this repository
export OPENAI_MODEL="gpt-5.6-sol"       # optional override
study-planner --demo --mode llm --auto-approve
```

If the key, SDK, API, or returned schema is unavailable/invalid, LLM mode records the
provider/model metadata and safely uses the deterministic planner. No secret is logged.

## Usage

```bash
study-planner --help
study-planner --demo --mode rule --auto-approve
study-planner --goal-file data/sample_goals.json --goal-index 0 --mode rule --auto-approve
python -m study_planner --demo --mode rule --auto-approve
python scripts/run_demo.py
python scripts/run_evaluation.py
python scripts/generate_figures.py
```

Without `--demo` or `--goal-file`, the CLI requests a goal, subjects, and dates, then
offers approve, regenerate, or cancel. `--auto-approve` is only an automation mechanism;
its stored status does not claim external human review.

## Quality checks

```bash
python -m pytest -q
python -m ruff check .
python -m mypy src
```

Each successful run writes `plan.json`, `study_plan.md`, `execution_trace.json`, and
`review_metadata.json` under `results/demonstrations/<run-id>/`. Evaluation CSV, JSON,
and report files go to `results/evaluation/`; figures go to `results/figures/`.

## Privacy, security, and limitations

The application has no arbitrary shell, internet, database, persistent personal memory,
authentication, or unrestricted file tool. Data reads are restricted to `data/`, writes
to `results/`, and traces contain factual summaries rather than private reasoning.
Interactive goal content is stored in output by design, so users should avoid sensitive
information. Rule quality depends on authored heuristics and fictional effort estimates.
The small evaluation cannot establish effectiveness beyond its cases. LLM behavior can
vary and always remains subject to local validation and human approval.

## Troubleshooting

- “requires Python >=3.11”: invoke a newer interpreter explicitly.
- Goal rejected: use ISO `YYYY-MM-DD`, a deadline on/after start, and positive capacity.
- Figure import error: install `.[figures]` or `.[dev]`.
- LLM fallback: verify `OPENAI_API_KEY`, optional SDK installation, model access, and
  network availability. Rule mode remains fully usable.

## Repository structure

```text
data/                   fictional courses, availability, goals, evaluation cases
src/study_planner/      typed workflow modules and CLI
scripts/                demonstrations, evaluation, figures
tests/                  deterministic pytest suite
docs/                   architecture, method, mapping, reproducibility, rubric
results/                generated evidence
```

Released under the MIT License.
