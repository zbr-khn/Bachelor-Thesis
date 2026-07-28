# Architecture

## Components

- `input_module`: normalizes JSON/interactive fields, applies recorded defaults, and
  rejects missing essentials or contradictory constraints.
- `agent`: bounded orchestrator and factual trace recorder.
- `tools`: explicit allowlist for local course/availability reads, capacity/coverage
  calculations, allocation, and restricted result writes.
- `planner` / `baseline`: capacity-aware agent draft and simple one-shot comparator.
- `reviewer` / `revision`: explicit defect detection and issue-directed corrections.
- `memory`: execution-only state; it is discarded after the process/run.
- `llm_provider`: optional OpenAI JSON draft with local type/date/value checks.
- `output`: JSON, Markdown, trace, and review-metadata bundle.

```mermaid
flowchart TD
    U[User goal] --> V[Input validation and interpretation]
    V --> A[Bounded agent orchestrator]
    A --> T[Allowlisted JSON/CSV tools]
    T --> P[Draft planner]
    P --> R[Rule critic]
    R -->|Errors and attempts under 2| C[Deterministic correction]
    C --> R
    R -->|Pass or bound reached| H{Human decision}
    H -->|Approve| O[Final JSON, Markdown, trace]
    H -->|Regenerate| U
    H -->|Cancel| X[No finalized plan]
```

```mermaid
sequenceDiagram
    actor Human
    participant CLI
    participant Agent
    participant Tools
    participant Planner
    participant Reviewer
    participant Revision
    Human->>CLI: Goal and constraints
    CLI->>Agent: Validated StudyGoal
    Agent->>Tools: Load courses and availability
    Tools-->>Agent: Structured local data and capacity
    Agent->>Planner: Create draft
    Planner-->>Agent: StudyPlan
    loop At most two revisions
        Agent->>Reviewer: Check explicit rules
        Reviewer-->>Agent: Structured ReviewResult
        Agent->>Revision: Identifiable errors
        Revision-->>Agent: Corrected StudyPlan
    end
    Agent-->>Human: Concise plan and limitations
    Human->>Agent: Approve / regenerate / cancel
    Agent->>Tools: Save only finalized output
```

## Oversight and bounded autonomy

The system selects and schedules tasks but does not finalize an interactive plan without
an explicit decision. “Auto approved” is a distinct automation status used by tests and
demos, not evidence of independent human review. The correction loop stops on success or
after two revisions. It uses only known issue codes and allowlisted local operations.
Impossible workloads become reduced plans with visible limitations rather than claims of
complete coverage. There is no persistent learner profile or unrestricted action tool.
