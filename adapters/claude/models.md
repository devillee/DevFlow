# Claude Code role defaults

Use these defaults when setup has no confirmed line for a role. The override file is `devflow-models.md` inside `CLAUDE_CONFIG_DIR`, or `~/.claude/devflow-models.md` when that variable is unset. DevFlow reads it when it chooses a worker.

The code playbook selects its own role. Use `judgment and prose` for judgment and writing, and `swarm workers` for mechanical changes and verification. Arena and Interrogate run one worker per panel entry. Start with each role's effort. Adjust it for task difficulty using the levels available to that model, up to `xhigh`. Keep the panel seats at their selected levels.

```text
# budget: large (xhigh)
feature, refactoring: opus xhigh
bug-fix: opus xhigh
perf-issue: opus xhigh
hillclimb: opus xhigh
judgment and prose: opus xhigh
arena runners: opus high, sonnet high, haiku medium
arena cross-judge pool: none
swarm workers: sonnet high
interrogate reviewers: opus high, sonnet high, haiku medium
```

If the current account cannot use a default, choose an available same-role alias or inherit the session model and disclose the substitution. Keep Arena's minimum of two independent candidates. The native Claude Code Agent tool has no cross-vendor seat. Arena records the skipped cross-judge and continues. A workflow requiring an independent provider still needs that provider's evidence.
