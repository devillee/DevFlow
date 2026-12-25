---
name: setup
description: Configure Codex native progress tracking (update_plan), role models, reasoning budgets and optional external review. Use for $devflow:setup, "configure pstack models", "pstack budget", or changing pstack's model choices.
---

# DevFlow setup

For all setup questions and confirmations, follow [Codex user input](../mode/references/user-input.md).

## External review

For external review or gateway requests, follow only the Setup section of [external review](../mode/references/external-review.md). During full setup, offer this optional connection separately. Leave it unchanged unless the user opts in.

## Native progress

For a progress-only request, handle this section and stop. During full setup, offer this option alongside the budget choice. Skip it for unrelated, targeted settings.

Check only `tools.update_plan.enabled` in the user's `$CODEX_HOME/config.toml` (default `~/.codex/config.toml`). Explain that this user-wide setting lets Codex show step progress across tasks. Offer Enable (recommended), Disable, or Keep current. Honor an explicit choice directly. For status checks, Keep current, or no answer, leave the file unchanged.

On Enable or Disable, set just that boolean to `true` or `false`. Preserve other settings and comments. Edit the existing key in place, respecting TOML dotted keys and inline tables. If absent, add the key in its proper scope. For a new table use:

```toml
[tools.update_plan]
enabled = true
```

Skip identical writes. Verify the saved value by parsing the TOML. Report any failure without claiming success. Explain that a new Codex session loads the setting. Distinguish the saved preference from tool availability in this session.

## Model setup

Read [the remaining instructions](./instructions.md) in full before configuring models.
