# Codex role models

Read `$CODEX_HOME/devflow-models.md` (default `~/.codex/devflow-models.md`) before choosing a model. This is a user preference file. Codex does not inject it automatically. An explicit choice for the current task takes precedence. Only [setup](../../setup/SKILL.md) saves changes.

## Read the roles

Split a role line at the first colon, then split its value at commas. The comma in `feature, refactoring` belongs to the key. Each entry is an exact model ID followed by a space and its effort, or the single word `auto` or `inherit-parent`. Preserve order, repetitions and aliases. Both aliases inherit the parent settings and each counts as one seat.

| Role | Large-budget starting effort | Used for |
|---|---|---|
| feature, refactoring | xhigh | Feature and refactoring implementations |
| bug-fix | xhigh | Bug fixes |
| perf-issue | xhigh | Performance fixes |
| hillclimb | xhigh | Experiment implementations |
| judgment and prose | xhigh | Judgment and writing |
| arena runners | high, high, xhigh | One candidate per entry |
| arena cross-judge pool | high, xhigh | Ordered alternatives for one judge |
| swarm workers | high | Workers, verification and trivial mechanical edits |
| interrogate reviewers | high, high, xhigh | One adversary per entry |

## Resolve defaults and budgets

Use `list_agent_models` for this session's available model IDs and supported efforts. Use the host's equivalent catalog if exposed instead. Never infer access from a model name in a file. Family and vendor are separate: prefer catalog information, and never infer different vendors from different versions or families of the same provider.

For a missing file or role, use the table with the recorded budget (default large). Choose the most capable available coding model for implementation and judgment, and a fast capable model for workers. For the three runner or reviewer seats, select distinct capable families where available, prioritizing diversity across vendors. For the judge pool prefer two distinct vendors if available. Preserve a same-vendor pool for future parents, but report when no entry can judge this parent. When no catalog is available, inherit for ordinary work and disclose unavailable model diversity. Never claim a required independent vendor or distinct-model comparison was satisfied by inheritance.

Budget sets the **starting** effort. Large keeps the table, medium lowers each slot one step, small lowers it two steps on `xhigh > high > medium > low`, floored at low. Additional panel entries use the final slot's starting effort. Use the highest effort supported by the selected ID at or below the target. Saved efforts already reflect the budget. Never lower them again merely because the file records a budget.

## Delegate

Apply these choices only when the workflow calls for delegation. Keep the assigned owner of each step.

For a concrete entry, pass the exact ID as `model` and the supported level separately as `reasoning_effort` to `spawn_agent`. Use `fork_turns: "none"` when overriding either field and supply a self-contained brief with the relevant paths. For either alias omit both overrides. Keep the workflow's existing brief and role.

Keep panel efforts fixed. For other work, start at the configured level, raise one step for exceptionally subtle work, lower one for judgment or two for routine work, bounded by low and xhigh. Honor explicit effort requests. Delegated verification uses the swarm worker model.

If a choice is unavailable or rejected, do not repeat the rejected pair. Follow the calling workflow's fallback rules first. For ordinary work prefer a valid pair in the same family, then the role default, then inheritance. Disclose substitutions and gaps. Do not save a runtime fallback.
