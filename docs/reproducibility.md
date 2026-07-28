# Reproducibility

The deterministic core uses Python's standard library and is intended to work on macOS,
Linux, and Windows with Python 3.11 or newer. Paths use `pathlib`; text is UTF-8; dates
use ISO 8601. The planner uses no randomness. Runtime measurements vary, while planned
task structure is deterministic for identical data and inputs.

```bash
python3.11 -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
python -m mypy src
python scripts/run_demo.py
python scripts/run_evaluation.py
python scripts/generate_figures.py
```

Inputs are versioned under `data/`: fictional course topics/effort, dated availability,
four sample goals, and eight evaluation cases. Demonstrations appear below
`results/demonstrations/`; evaluation evidence under `results/evaluation/`; figures under
`results/figures/`. Re-running a named demo replaces its generated files deterministically
except timestamps, UUID trace IDs, and measured durations.

LLM mode is intentionally excluded from required reproduction because provider responses,
availability, model versions, and network conditions vary. If exercised, install
`.[llm]`, set `OPENAI_API_KEY` only in the environment, optionally set `OPENAI_MODEL`, and
record the model metadata. Never publish the key or interpret fallback output as LLM
output.

The default optional model was verified against the official OpenAI model guidance in
July 2026. Set `OPENAI_MODEL` to pin another model available to the evaluator.
