---
name: arena
description: "Spawn N parallel candidates at the same task, pick a base, graft the strongest parts of the losers into it. Use for $devflow:arena, 'arena this', 'throw it in the arena', or when one attempt at a non-trivial artifact would lock in the wrong shape."
---

# Arena

Before starting Frame, publish the six phases in order (Frame, Fan out, Cross-judge, Pick, Graft, Verify) with `update_plan` when available or a checklist in chat. Mark each finished step and indicate the current one.

## Phase A: Frame

Every candidate gets the same prompt, so the prompt is the contract.

1. State the artifact each candidate is producing.
2. Derive the rubric, 3-6 concrete gradeable criteria for what success looks like on *this* task. It is the picker's tool in Phase D. Candidates only see the task.
3. Read [Codex role models](../mode/references/models.md) and resolve `arena runners` from the saved settings or defaults. Keep each seat's order and effort, including inherited seats. If Codex rejects a choice, use the nearest valid choice in the same family or drop the seat, keep at least two runners, and say so. Spawn more for multiple design directions, and repeat one model when the work is generation-bound, not judgment-sensitive. Pick each subagent's reasoning level per the Subagents section of [mode instructions](../mode/instructions.md).
4. Give each candidate its own output location (a git worktree where possible, otherwise `/tmp/arena-<slug>/candidate-<n>/`), per the [separate-before-serializing-shared-state](../principle-separate-before-serializing-shared-state/SKILL.md) principle skill.

## Phase B: Fan out

Follow [parallel work in Codex](../mode/references/isolation.md) to prepare independent inputs and outputs. Call `spawn_agent` once per candidate, launching all N in parallel within capacity. Collect all batches before Phase C. Give each candidate the task, the path to the shared grounding, its own output path, and instructions to produce the artifact and a short rationale naming the alternatives it considered and what it rejected.

If a candidate produces no output, proceed with N-1 and note the dropout.

## Phase C: Cross-judge

After all Phase B candidates complete, resolve `arena cross-judge pool` using [Codex role models](../mode/references/models.md). Use one read-only judge. For a native judge start a fresh context with `fork_turns: "none"` and provide the rubric and labeled artifacts without the parent’s scores. Select the first eligible model from a vendor other than the parent's. Skip inheritance aliases. Different models from the same vendor do not qualify. If you do not know the parent's model, use the first concrete entry and say the vendor check did not run. If Codex rejects a choice, try the nearest eligible pair from that family, then the next eligible entry. If no native judge qualifies, follow [external review](../mode/references/external-review.md) with workflow `arena`. If neither route is available, record the skip and its reason. While you read in Phase D, the judge scores each labeled candidate on each rubric criterion and recommends a base.

## Phase D: Pick a base

Read every candidate end to end before picking. Score each against the rubric criterion by criterion, not on holistic feel, and compare with the cross-judge when Phase C ran one. Agreement on the base confirms the pick. Disagreement means one of you is biased or the rubric was ambiguous. Read both rationales before deciding.

Pick the base a future maintainer can extend most easily without breaking invariants. When two feel tied, prefer the cleaner boundary or smaller API, per the Laziness Protocol.

## Phase E: Graft

Walk each losing candidate once more for what is worth porting into the base, usually one or two things per candidate, not most of it. Fold each graft in by hand, per the [redesign-from-first-principles](../principle-redesign-from-first-principles/SKILL.md) principle skill, so the result stays coherent under one mental model. Don't paste mechanically.

If the candidates converge on one shape, that is strong agreement. Note it and ship the consensus shape. No graft is needed. If they wildly diverge, Phase A was under-specified. Reframe and re-run rather than averaging the divergence.

## Phase F: Verify

Verify the synthesized artifact like any other output, per the [prove-it-works](../principle-prove-it-works/SKILL.md) principle skill. If verification finds a problem the arena missed, either Phase A was wrong (re-frame and re-run) or a candidate caught it and you missed the graft (go back to Phase E). Don't paper over it.

## Outputs

One synthesized artifact, with a short synthesis note alongside naming the base and why, the cross-judge's verdict or that Phase C skipped the judge, each graft with its source candidate, what was rejected and why, any convergence or dropouts, and the verification result.
