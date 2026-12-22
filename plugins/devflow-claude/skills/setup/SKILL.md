---
name: setup
description: "Inspect or configure DevFlow's automatic mode, role models, reasoning budgets, and external review for Claude Code using /devflow:setup."
---

Read [the Claude Code adapter](../mode/references/claude.md) once per context. Resolve paths from the installed skill directory `${CLAUDE_SKILL_DIR}`.

For a request about external review or its gateway, follow only [external review setup](../mode/references/external-review.md#setup).

For full setup or requests about automatic mode, start with [automatic mode settings](./automatic-mode.md). For full setup or requests about role models and budgets, follow the model steps below. During full setup, offer [external review setup](../mode/references/external-review.md#setup) after the model choices.

# Set up DevFlow on Claude Code

1. Read [the role defaults](../mode/references/models.md) and the current `devflow-models.md` if it exists. Its path is inside `CLAUDE_CONFIG_DIR`, defaulting to `~/.claude`. Keep existing role choices unless the user edits them.
2. Check the current Agent tool's supported model aliases and effort levels. Use any account restrictions already visible. Ask the user which choices are available if that information is missing. `inherit-parent` and `auto` both use the parent session's model. An alias in the tool schema alone does not establish account access.
3. Offer large, medium and small budgets. Start from the role defaults and keep the user's model families and panel sizes. Large keeps each role's default effort. Medium lowers each one level and small lowers each two levels on the ladder `xhigh` > `high` > `medium` > `low`. Use the highest supported level at or below the result. Leave inheritance aliases alone. The native cross-judge pool defaults to `none`.
4. Show the proposed role table and wait for confirmation. Resolve unavailable choices before saving. Write the confirmed `# budget` and role lines in the defaults file's format to the user configuration file. Report the path. The next role selection reads it. Leave Claude Code settings and project instructions alone.
5. When the project lacks an app verification harness, offer `/devflow:create-verification-skill` once. When it lacks formal verification, offer `/devflow:create-formal-verification-skill` once. Follow the user's choice.
