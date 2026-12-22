"""Render Claude Code's host bindings for the shared DevFlow workflows."""

import re
from pathlib import Path

HOST = Path(__file__).resolve().parents[1] / "adapters/claude"
CATALOG = Path(".claude-plugin/marketplace.json")
PLUGIN_DIR = Path("plugins/devflow-claude")
ADAPTER = (
    "\nRead [the Claude Code adapter](../mode/references/claude.md) once per context. "
    "Resolve paths from the installed skill directory `${CLAUDE_SKILL_DIR}`.\n"
)

AGENTS = """## Subagents

Use the `devflow:poteto-agent` type for each delegate spawned directly by a playbook. The conversation that received `/devflow:mode` runs the playbook. Routed skills such as Interrogate and Swarm keep their own agent types.

Read the [Claude Code adapter](references/claude.md#agents-and-models) and [role defaults](references/models.md). Choose the role's model and effort before each kickoff. Use an absolute skill path and a fresh agent for a new step. Resume only when a running process, worktree state or other expensive state must stay with the same agent.

Read the diffs and verify each result before incorporating it. A cross-vendor opinion requires a different provider. Use the calling skill's permitted fallback if a required model or capability is unavailable.

"""

AUTONOMY = """## Autonomy

Proceed with reversible, in-scope work and keep driving toward the stated check. Follow the user's scope for commits and external actions. Apply the local handoff and Gerrit confirmation rules in [Opening a PR](playbooks/opening-a-pr.md). Pause before irreversible actions.

"""

HOST_PARAGRAPHS = {
    "poteto-mode": (
        (
            r"^Bundled skills live at [^\n]+",
            "Bundled skills live at `../<name>/SKILL.md` from this file. Pass the absolute "
            "path of `skills/mode/SKILL.md` to each `devflow:poteto-agent`.",
        ),
        (
            r"^- Starting any agent, whether a Task subagent or a Project worker [^\n]+",
            "- Start each Agent kickoff with `Read <path>/worker.md before anything else.`, "
            "using the absolute installed mode directory. Include the goal and task, and the "
            "absolute mode entry path for a `devflow:poteto-agent`.",
        ),
        (r"^## Autonomy\n.*?(?=^## Subagents\n)", AUTONOMY),
        (r"^## Subagents\n.*?(?=^## Writing the reply\n)", AGENTS),
    ),
    "arena": (
        (
            r"^3\. Pick the runners from the [^\n]+",
            "3. Read the `arena runners` line in the [role defaults and setup overrides]"
            "(../mode/references/models.md). Use at least two available Claude model seats "
            "and state their aliases and efforts. Repeat a seat only for generation-bound work. "
            "Count Claude families as Anthropic when they resolve to Claude models. "
            "For a gateway-mapped alias, use its confirmed model vendor.",
        ),
        (
            r"^After all Phase B candidates complete, spawn one readonly judge [^\n]+",
            "Wait for all Phase B candidates. Read `arena cross-judge pool` from the "
            "[role defaults and setup overrides](../mode/references/models.md). "
            "The default native pool is empty. Try eligible native Agent entries in order "
            "as read-only judges. The vendor check compares the judge with the parent. "
            "Fable and other Claude models count as Anthropic. Inheritance entries use "
            "the parent vendor. For an unknown parent, use the first real entry and "
            "disclose that the vendor check could not run. If Agent rejects an entry, "
            "try a supported model in that family, then the next eligible entry. "
            "The judge scores every candidate by anonymous label on each rubric criterion "
            "and recommends a base.",
        ),
    ),
    "swarm": (
        (
            r"^3\. Pick the worker model from the [^\n]+",
            "3. Read the `swarm workers` line in the [role defaults and setup overrides]"
            "(../mode/references/models.md). Pick each worker's model and effort before dispatch. "
            "For a race, name each arm's choice up front.",
        ),
        (
            r"^Spawn all N workers in one message .*?\n\nWhen a worker must start [^\n]+",
            "Start all N workers as `general-purpose` Agents. Give each writer its own worktree "
            "or output directory. Prepare the exact base and inputs before dispatch, and wait "
            "for each worker to finish. For work that actually requires a separate machine, "
            "report that requirement and any resulting coverage gap.",
        ),
    ),
    "recall": (
        (
            r"^Transcripts live at [^\n]+",
            "Locate the recorded sessions using the [Claude Code workspace history instructions]"
            "(../mode/references/claude.md#workspace-history).",
        ),
    ),
    "automate-me": (
        (
            r"^Locate the active workspace's transcripts before fanning out\.[^\n]+",
            "Locate the active workspace's transcripts before fanning out. Follow the scope checks in "
            "[the Claude Code adapter](../mode/references/claude.md#workspace-history).",
        ),
        (
            r"^Use Cursor's built-in `create-skill` skill to author the skill\. Placement:",
            "Follow the skill-authoring guidance in [the Claude Code adapter]"
            "(../mode/references/claude.md). Place the new skill as follows.",
        ),
    ),
    "show-me-your-work": (
        (
            r"Read this run's transcript under [^\n]+?That reads unrelated private chats\.",
            "Find this run's transcript using [the Claude Code adapter]"
            "(../mode/references/claude.md#workspace-history).",
        ),
    ),
    "poteto-mode/playbooks/eval.md": (
        (
            r"Read each candidate's local transcript under [^\n]+?That crosses workspace boundaries and reads private chats from unrelated projects\.",
            "Read each candidate's transcript using [the Claude Code adapter]"
            "(../references/claude.md#workspace-history).",
        ),
    ),
    "poteto-mode/playbooks/session-pickup.md": (
        (
            r"A local transcript under the active workspace's [^\n]+? or a pushed branch\.",
            "Use [the scoped transcript](../references/claude.md#workspace-history), "
            "an authorized session link, or the named branch.",
        ),
    ),
}


def commands(text, names):
    text = text.replace("$devflow:", "/devflow:")
    return re.sub(
        r"(?<![\w./:-])/([a-z][a-z0-9-]*)\b",
        lambda match: "/devflow:" + names[match[1]] if match[1] in names else match[0],
        text,
    )


def bind(original, text, names):
    for pattern, replacement in HOST_PARAGRAPHS.get(original, ()):
        text, count = re.subn(pattern, lambda _: replacement, text, flags=re.M | re.S)
        if count != 1:
            raise ValueError(f"Unexpected Claude Code binding in {original}: {pattern}")
    text = commands(text, names)
    text = text.replace(".agents/skills", ".claude/skills")
    text = text.replace(
        "Set `policy.allow_implicit_invocation: false` in `agents/openai.yaml` by default.",
        "Set `disable-model-invocation: true` in the skill frontmatter by default.",
    )
    text = text.replace(
        "Check Codex activity with the adapter's history helper",
        "Check Claude Code activity as described in the adapter",
    )
    text = text.replace("Cursor's `/loop`", "Claude Code's `/loop`")
    text = text.replace(
        "Cursor's built-in `create-skill` (authoring)", "a skill-authoring workflow"
    )
    text = text.replace(
        "the **create-skill** skill (Cursor's built-in for authoring SKILL.md files)",
        "the skill-authoring guidance in [the Claude Code adapter](../references/claude.md)",
    )
    return text.rstrip("\n") + "\n"
