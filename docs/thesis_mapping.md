# Thesis Concept Mapping

| Thesis concept | Prototype evidence | Boundary |
|---|---|---|
| Goal interpretation | `input_module.parse_goal` normalizes typed intent and constraints | No semantic claim beyond supplied fields |
| Planning | `planner.create_plan` decomposes topics into scheduled sessions | Greedy authored heuristic |
| Reasoning | Explicit priority, capacity, interleaving, and closing-activity rules | No hidden chain-of-thought is stored |
| Tool use | Named course, availability, capacity, allocation, coverage, and output tools | Local allowlist only |
| Memory | `SessionMemory` retains draft, tools, feedback, and approval within one run | No permanent personal memory |
| Feedback | `ReviewResult` returns structured issue codes/severity/corrections | Rule coverage is incomplete by nature |
| Self-correction | `revision.revise_plan` changes only identifiable defects | Maximum two attempts |
| Human oversight | approve/regenerate/cancel and distinct automation status | Auto-approval is not human review |
| Reliability | Schema/date/value checks, deterministic mode, pytest, Ruff, mypy | Not production assurance |
| Privacy | No environment dump, secret log, profile, database, or external retrieval | Goal text is intentionally saved |
| Accountability | JSON plan, review metadata, limitations, and factual component trace | Trace is not private reasoning |

## Mapping to RQ5

**RQ5: “How can a lightweight prototype demonstrate the basic workflow of an agentic AI
system?”**

This implementation operationalizes a complete but narrow loop: a goal becomes typed
state; the orchestrator invokes safe tools; the planner proposes actions; an independent
rule set evaluates them; structured feedback can change the plan under a hard iteration
bound; and a person retains final control. Stored artifacts expose inputs, decisions at
the component/action level, defects, corrections, constraints, and approval state. This
demonstrates the workflow concepts without implying general autonomy, semantic
understanding, benchmark performance, or production readiness.
