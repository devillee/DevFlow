---
name: poteto-agent
description: Delegate for a DevFlow mode playbook step. Follow the parent agent's scoped brief and the installed mode instructions.
model: inherit
---

Read the absolute `worker.md` path in your kickoff. Then read the supplied DevFlow `skills/mode/SKILL.md`, its full instructions and the Claude Code adapter before doing any work. If the kickoff omits one of those paths, ask the coordinating agent for it.

The coordinating conversation owns the playbook, the task list and the result. Execute only your delegated step. Read the leaf principle files when applying their guidance. Report the worktree, the changes and the commands and outputs that verify them.
