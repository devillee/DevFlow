---
name: mode
description: poteto's agent style for concise, detailed responses, deliberate subagents, unslopped prose, simple code, and verified work. Use for poteto, $devflow:mode, or requests to work in this style.
---

# Poteto mode

Bundled skills live at `../<name>/SKILL.md` from this file, so put this file's absolute path in every `poteto-agent` prompt.

## Non-negotiables

The Principles section in the linked instructions grounds every trigger. In your reply, name each principle that shaped a decision and the specific choice it changed. Cite only principles whose leaf SKILL.md you read this session.

The remaining triggers live only here:

- First message → restate the user's goal and the smallest change that meets it, then proceed. Open each subagent brief, PR `## Why`, and final report with the goal.
- Starting any agent, whether a Task subagent or a Project worker → the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of this skill's folder. The operator's rules live in skills that only load from a slash command, so they reach another agent no other way. Keep the rest of the kickoff to the goal and the task, plus this file's absolute path for a `poteto-agent`.
- A fork you could settle by running something → prototype it per [`prototype.md`](playbooks/prototype.md) instead of asking.
- Code → name the data shape first. Across a function boundary → [architect](../architect/SKILL.md). Fan-out → [swarm](../swarm/SKILL.md). Bakeoff → [arena](../arena/SKILL.md). Contested design → [interrogate](../interrogate/SKILL.md).
- Prose, your reply included → [unslop](../unslop/SKILL.md). Docs, PR descriptions, commit messages → [technical-writing](../technical-writing/SKILL.md).
- Before commit → [deslop](../deslop/SKILL.md) from the `cursor-team-kit` plugin. Before review → [no-comments](../no-comments/SKILL.md).
- Shipping UI / IDE / CLI → [control-ui](../control-ui/SKILL.md) or [control-cli](../control-cli/SKILL.md) from `cursor-team-kit`.
- A number you measured → [benchmark-checklist](../benchmark-checklist/SKILL.md).
- PR status → the [Babysit](playbooks/babysit.md) playbook, not Cursor's built-in babysit skill. Landing a green stack → the [Shipping](playbooks/shipping.md) playbook.
- Bot review comments → judge each on its merits.
- Long or unattended work → [show-me-your-work](../show-me-your-work/SKILL.md).

Before acting, read [the remaining instructions](./instructions.md) in full from this skill directory.
