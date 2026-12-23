# Parallel work in Codex

## Execution location

Check the available launcher. Ordinary Codex subagents can share the parent's checkout. A new conversation, agent ID or branch name does not allocate a separate worktree or cloud machine. Use an available, authorized cloud runner for cloud work. If the task requires a remote environment or durable service you cannot provide, report that part as blocked. Identify the actual environment in the report.

## Inputs and outputs

- For read-only checks, share stable inputs. Give each writer its own output. For competing edits to the same paths, prepare separate worktrees or independent copies before dispatch. Give each worker its absolute working directory, input revision and output location. Run its checks there.
- For a commit or pushed branch, resolve the requested revision once and verify each checkout against that SHA. Keep comparison revisions separate. For a review of local changes, include scoped staged, unstaged and untracked inputs, including deletions. Check that each copy matches the intended input. A clean checkout alone omits local edits.
- If worktree creation is unavailable, a separate temporary directory per worker is suitable for file-only work. Copy only the needed inputs. When a Git worktree, branch or history is required, report the missing capability if it cannot be provided. Keep the original index and user changes intact.
- Check each returned artifact at its assigned path. Preserve outputs for the workflow's comparison, verification or handoff.

## Scheduling

Start independent workers together up to the session's available capacity. Keep the rest queued and launch the next assignment when a slot frees. Preserve the requested count, briefs, inputs and selection rule. A queued task has not dropped out. If simultaneous execution is itself required and cannot be provided, report the limitation. Keep dependent steps and shared-device operations in their original order.
