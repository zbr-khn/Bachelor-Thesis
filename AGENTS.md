# Repository guidance

- This repository is a bachelor-level research prototype, not a production autonomous agent.
- Keep the rule-based mode deterministic and usable without network access.
- Preserve human approval, bounded revision (at most two attempts), and transparent limitations.
- Never store API keys, environment dumps, chain-of-thought, or personal student data.
- Restrict application file access to the project `data/` and `results/` directories.
- Run pytest, Ruff, and mypy after code changes.
