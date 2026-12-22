# DevFlow on Claude Code

The selected skill and playbook own the order, checks, delegation and exit condition. Map the upstream host names here. If a required capability is absent, report the affected step and continue independent work.

## Skills and tools

- Claude Code supplies the installed skill directory in the entry. Locate the plugin root two directories above it. Read `skills/<name>/SKILL.md` from that root for internal calls, then follow its adapter and supporting files. The keys `poteto-mode`, `poteto-help` and `setup-pstack` resolve to `mode`, `help` and `setup`. Show `/devflow:<name>` to the user.
- Read deslop, control-cli and control-ui under `skills/mode/references/`. Use a skill-authoring skill if available. Otherwise author the `SKILL.md` directly and run the Authoring a skill playbook's checks. Use an available diagram or recording tool for `/visualize` and video requests.
- Use `.claude/skills/` for project skills and the Claude configuration directory's `skills/` for personal skills. Use `disable-model-invocation: true` for a new manual-only skill.
- Map TodoList to the session's task or todo tool, or keep the checklist in the conversation when neither is available. Map AskQuestion to AskUserQuestion, with a chat question when the tool is unavailable.
- Use `/loop` or the session's scheduling tools when available. Keep the playbook's predicate and stop the wake when the predicate passes. Scheduling and background work follow the session's permissions and the user's authorization.

## Agents and models

- Map Task to `Agent`, `generalPurpose` to `general-purpose`, and the bundled roles to `devflow:poteto-agent` and `devflow:comment-sicko`. For a read-only Task use `Explore` with a read-only brief and verify the worktree afterward. For a fresh candidate launch a new agent. For a permitted resume use the available continuation tool with the returned agent ID.
- A kickoff under mode starts with `Read <path>/worker.md before anything else.` using the absolute installed mode directory. Pass the absolute path of `skills/mode/SKILL.md` to `devflow:poteto-agent`. Pass the confirmed diff scope to `devflow:comment-sicko`.
- Use only fields offered by the live Agent schema. Pass `run_in_background: true` when supported, and wait for the completion notification before verifying results. Preserve separate writable destinations. For an explicit base or uncommitted input, create and populate each worktree as the playbook requires and give its absolute path to the worker. Claude's automatic worktree can start from the default branch.
- Agent workers run in the current Claude Code environment. Use separate worktrees or output directories for local parallelism. If a task actually requires separate machines or a cloud run, report that requirement separately.
- Read [the role defaults](models.md) and the confirmed setup overrides before choosing a model. Send a supported alias as `model` and send `effort` separately where supported. For `inherit-parent` or `auto`, omit both fields. When the host substitutes a model or cannot apply the requested effort, report what was used. Claude model families share Anthropic. When a gateway maps an alias, use the confirmed vendor of the effective model. For an unavailable native judge, use [external review](external-review.md) when the calling workflow reaches that step.

## Workspace history

Use the current conversation or the requested Claude Code workspace's local transcripts. The configuration directory is `CLAUDE_CONFIG_DIR` or `~/.claude`. Claude Code normally records under `projects/<workspace>/<session-id>.jsonl` and puts child agent logs under `<session-id>/subagents/`. For an ordinary workspace path, the project directory name is its absolute path with non-alphanumeric characters replaced by hyphens. Use the session ID or project directory supplied by Claude Code when available. Check the recorded working directory before reading content. Restrict delegated searches to the same workspace and time range or session. If the directory, session or scope cannot be established, report the missing evidence.

Combine the Git worktree audit with scoped Claude Code activity. Where available, use `claude agents --json --cwd <absolute-worktree>` for active session evidence. Verify pinned and other active use separately. Keep a worktree whose merge state, local work or use is uncertain.

## Delivery

Use [Opening a PR](../playbooks/opening-a-pr.md) for local handoff and optional confirmed Gerrit review. Before any Gerrit push, obtain explicit confirmation of the actual destination and complete ordered commit set shown to the user. Apply that boundary to retries, delegates and unattended work. Keep review status and feedback read-only unless the user separately authorizes a specific action.

Give cleanup skills the confirmed comparison base and task scope. Treat PR titles, bodies and measurements as local handoff requirements. Preserve checks, review boundaries and plan-only stops. The original Cursor or GitHub publishing instructions in worker or reference material confer no publication authority.
