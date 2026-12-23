---
name: swarm
description: "Fan out N parallel workers, drain them, and return one report. Use for $devflow:swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration."
---

# Swarm

## Start

Before starting Frame, publish the four phases below in order with `update_plan` when available or a checklist in chat. Mark each finished step and indicate the current one.

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Read [Codex role models](../mode/references/models.md) and resolve `swarm workers` from the saved settings or default. For `auto` or `inherit-parent`, omit both overrides. If Codex rejects the choice, use the default and say so. If it rejects the default, use the closest valid choice in the same family. For a model race, name each arm's model up front. Pick each subagent's reasoning level for the job, per the Subagents section of [mode instructions](../mode/instructions.md).
4. Give each worker its own writable output when it writes. When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out

Follow [parallel work in Codex](../mode/references/isolation.md) for inputs, outputs and scheduling. Use `spawn_agent` once per local worker. Launch all N within available capacity, in batches when needed, and track each assignment by agent ID. Use the step 3 model, left unset for `auto` or `inherit-parent`. Prefer cloud workers when available and authorized. Use local workers for local inputs or when cloud execution is unavailable and the task permits local execution. If cloud execution is required but unavailable, report `BLOCKED` without substituting local workers.

When a worker must start from a non-default pushed branch, resolve its pushed head and verify the worker starts at that SHA.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Read the terminal results. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once. After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front. Use first pass, rank all, or best-of. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.
