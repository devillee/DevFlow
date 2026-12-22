# Prompts worth copying

Swap in the real paths, skills, and done checks. Informal wording works.

## Understand

- `$devflow:mode read <thread>. restate the underlying issue in your own words, in plain english.`
- `$devflow:in-your-own-words <long or messy ask>`
- `$devflow:sharpen <the prompt you're about to send>`
- `$devflow:reframe <what you're building, in your own words>`
- `$devflow:mode investigate why <symptom>. give me what we know, what data you used, and your best hypotheses. don't change any code yet.`
- `use $devflow:how to understand <subsystem>. then use $devflow:why to find out why it broke recently.`
- `$devflow:recall my work on <topic> from last week, then read <issue>.`
- `$devflow:teach me why you implemented it this way and not <other way>. what did you trade off?`
- `$devflow:mode take over this branch. read the decision log, find what's done, and continue. don't redo finished work.`

## Build

- Bug: `$devflow:mode <symptom>. repro first, then fix and verify.`
- Bug in an app: `$devflow:mode repro this with $verify-<app>. if it repros on main, fix it and show me a video as proof.`
- Bug with a cheap test: `$devflow:mode repro <bug> first. if there's a cheap test path, $devflow:tdd it. then fix and rerun.`
- Feature: `$devflow:mode add <behavior>. <current output> stays byte-identical. verify both.`
- Refactor: `$devflow:mode move <code> into one module, zero behavior change. record the current output first and prove it's unchanged after.`
- Perf: `$devflow:mode <operation> takes <time> on <fixture>. trace it, fix the measured cause, show me before and after.`

## Design and plan

- `$devflow:mode prototype a few options for <feature>. take screenshots or videos for me to compare.`
- `$devflow:mode we need <feature>. $devflow:architect it first, and answer open questions with prototypes. let me review before proceeding.`
- `$devflow:mode write a tutorial for how i would use <new package> first. then $devflow:teach me why it beats the current one.`
- `ask $devflow:arena for a second opinion on this thread and our approach.`
- `$devflow:mode turn this design into a plan. small verifiable PRs, each with its own verification steps.`
- `$devflow:mode plan the migration of <library> to <target>. small verifiable PRs. the result must match the original exactly, bugs included.`

## Review and deliver

- `$devflow:mode prepare a local handoff. show the Gerrit review scope without pushing.`

- `$devflow:interrogate the whole branch, but skeptically. don't change anything yet. no nitpicks unless it's a real bug or regression.` Read the Dropped list too.
- `$devflow:no-prose <dir or repo>` audits agent-facing markdown, encodes enforceable rules in code and lints, and prunes the rest by blinded ablation.
- `$devflow:create-formal-verification-skill prove <property> holds in <module>, even when <steps> interleave or retry.` After merges or refactors in that code: `$devflow:maintain-formal-verification-skill`.
- `$devflow:swarm check every package under <dir> against its check script. one worker per package. one report.`

## Away and back

- `$devflow:mode im going to bed. <goal> in a fresh worktree off <base>. done means <checks>. keep a decision log. don't ask me before committing. continue until done. if you're truly stuck after a few hours, stop and write up why.`
- `$devflow:show-me-your-work catch me up on what you did last night.` Read its Attention section first.
- `$devflow:ketchup` catches you up on this chat since your last message and lists every call that waits on you.
- `$devflow:reflect capture what we learned so the next run doesn't repeat it.` Approve only edits that change a future decision.
- `$devflow:bro` restates the last reply in plain words.
