# Implementation

## Module map

`models.py` defines dataclasses and enums for goals, tasks, plans, issues, reviews, traces,
and results. `config.py` resolves repository directories and non-secret model metadata.
`input_module.py` parses ISO dates, numeric capacity, priority, lists, and recorded
defaults. `tools.py` validates paths against resolved roots and exposes only named local
functions. `memory.py` stores transient workflow snapshots.

`planner.py` maps explicit topics to fictional course estimates. If topics are omitted,
it uses course topics and interleaves subjects so tight schedules do not automatically
exclude later subjects. It splits work into preferred-size sessions, greedily assigns the
earliest remaining capacity, and adds recap or mock-test work when at least 30 minutes
remain. Work beyond capacity is not scheduled and is stated as a limitation.

`baseline.py` creates one session per requested item and spreads sessions across valid
days. It is a plausible simple planner, but it has no critic or correction. It is not
hard-coded to fail.

`reviewer.py` checks non-empty plans/titles, enum priorities, positive durations, planning
dates, required due dates, daily/total capacity, unique IDs, requested-item coverage,
exam assessment, and honest limitation disclosure. A plan passes only with no `ERROR`.
Warnings permit incomplete coverage only when the limitation is explicit.

`revision.py` consumes issue codes, preserving unaffected task objects. It repairs titles,
durations, priorities, IDs, dates, and due dates; reschedules/trims over-capacity work;
adds exam assessment when possible; and adds limitation text when completeness is
impossible. `agent.py` always re-reviews and enforces `MAX_REVISIONS = 2`.

`llm_provider.py` uses the official OpenAI `responses` interface only when a key exists.
It requests strict JSON Schema, then locally reconstructs typed tasks and validates
positive duration and date bounds. Any dependency, API, parsing, or validation failure is
re-raised as a safe provider error and causes deterministic fallback. The trace labels
the LLM request/fallback but stores neither credentials nor hidden reasoning.

`output.py` writes the four-file bundle. `cli.py` supports interactive input, sample/demo
and indexed JSON input, all modes, automation approval, and concise terminal output.

## Error handling

Expected invalid input, unsafe tool paths, output failures, and LLM failures use narrow
custom exception types. Messages explain corrective action without environment dumps.
Core deterministic failures are not silently swallowed. The only broad provider catch is
at the optional SDK boundary; it is immediately wrapped with context so fallback is
traceable.
