"""Translate installation help, examples and links. Never applied to engineering procedures."""

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "adapters/codex"
ENTRIES = json.loads((HERE / "entries.json").read_text())
ALIASES = ENTRIES["aliases"]
SKILLS = {ALIASES.get(name, {}).get("name", name) for name in ENTRIES["skills"]}


def display(text, target="codex"):
    codex = target == "codex"
    prefix = "$devflow:" if codex else "/devflow:"
    for original, name in ALIASES.items():
        text = text.replace(original, name["name"])
    text = re.sub(r"\b(?:[Pp]oteto(?!-agent)|[Pp]stack)\b", "devflow", text)
    text = text.replace(
        "~/.cursor/rules/devflow-models.mdc",
        "$CODEX_HOME/devflow-models.md" if codex else "~/.claude/devflow-models.md",
    )
    text = text.replace(".cursor/skills", ".agents/skills" if codex else ".claude/skills")
    if codex:
        text = re.sub(r"(?<![\w./-])/verify-<app>", "$verify-<app>", text)
    return re.sub(
        r"(?<![\w./:-])/([a-z][a-z0-9-]*)\b",
        lambda m: prefix + m[1] if m[1] in SKILLS else m[0],
        text,
    )


def help_for_host(body, target):
    codex = target == "codex"
    if codex:
        host, adapter = "Codex", "codex.md"
        install = (
            "`codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main`, "
            "then `codex plugin add devflow@devflow-codex`."
        )
        dispatch = "use the poteto-agent instructions through the Codex adapter"
        kit_tools = ""
    else:
        host, adapter = "Claude Code", "claude.md"
        install = (
            "`claude plugin marketplace add 'devillee/DevFlow#main'`, "
            "then `claude plugin install devflow@devflow-claude`."
        )
        dispatch = "start the `devflow:poteto-agent` Agent with the installed mode path"
        kit_tools = (
            "The agent reads [deslop](../mode/references/deslop.md), "
            "[control-cli](../mode/references/control-cli.md) and [control-ui](../mode/references/control-ui.md) when needed. "
        )
    ref = f"[{host} adapter](../mode/references/{adapter})"
    body = re.sub(r"(?m)^\| .*?\(\.\./make-bot-ui/SKILL\.md\).*\n", "", body)
    body = re.sub(
        r'(?m)^- "(?:babysit this pr|land the stack|full autopilot on this queue)".*\n',
        "",
        body,
    )
    body = body.replace(
        "covers opening, babysitting, and landing a PR.",
        "covers local delivery. Every Gerrit push requires explicit user confirmation of the exact destination and commits.",
    ).replace(
        "Fix a misbehaving skill in its own PR",
        "Fix a misbehaving skill as a separate change",
    )
    body = body.replace(
        "a Custom Mode keeps it on", "automatic mode can route similar tasks in new sessions"
    )
    body = body.replace(
        "1. Install with `/add-plugin pstack` in chat, or from Customize in the sidebar.",
        f"1. In a terminal, run {install} Start a new chat.",
    )
    body = body.replace("Cursor's Plan Mode", f"{host} plan mode")
    if codex:
        body = body.replace("`/loop` needs", "The loop needs")
        body = body.replace(
            "](../no-comments/SKILL.md) |\n",
            "](../no-comments/SKILL.md) |\n"
            "| Clean up unnecessary code in the diff before committing | [`$devflow:deslop`](../deslop/SKILL.md) |\n",
        ).replace(
            "](../bro/SKILL.md) |\n",
            "](../bro/SKILL.md) |\n"
            "| Drive and inspect a real UI | [`$devflow:control-ui`](../control-ui/SKILL.md) |\n"
            "| Drive and inspect an interactive CLI or TUI | [`$devflow:control-cli`](../control-cli/SKILL.md) |\n",
        )
    else:
        body = body.replace(
            "Give each agent its own worktree, or run them as cloud agents, which each get their own machine.",
            "Give each writing agent a separate worktree or output directory.",
        ).replace(
            "as cloud agents", "as Claude Code subagents"
        ).replace(
            "The rule applies to new chats.", "DevFlow reads the rule when selecting a worker."
        ).replace(
            "The rule from `/setup-pstack` applies to new chats. Start one.",
            "Check the role's saved choice and the session's Agent model and effort settings.",
        ).replace(
            "which saves tokens when the chat runs on Auto or a cheaper model",
            "which can save tokens when the session uses a lower-cost model",
        )
    body = body.replace(
        'spawn it with `subagent_type: "poteto-agent"`',
        dispatch,
    )
    body = body.replace(
        "It was started with Enter. Start it as a Custom Mode, or start each task with",
        "Check automatic mode in `/setup-pstack`, then start a new session or use",
    )
    body = body.replace(
        "Typing `/principle-<name>`",
        ("Typing `$devflow:principle-<name>`" if codex else "Typing `/devflow:principle-<name>`"),
    )
    body = body.replace(
        "Installing changes nothing until the user invokes a skill. Only `/setup-pstack` loads from the user's words.",
        "When the session hook is active, ordinary requests for substantial engineering work can enter mode.",
    ).replace(
        "Only `/setup-pstack` loads from the user's words. The others load when the user types them or when `/poteto-mode` runs them, and it doesn't run every skill.",
        "Check automatic mode in `/setup-pstack`. Invoke a specific skill by name when you want to choose the entry yourself.",
    )
    body = body.replace(
        "It asks for a reasoning budget, maps a model to each role, and writes a rule.",
        "It offers automatic mode separately from configuring role models and a reasoning budget.",
    ).replace(
        "Start a real task with `/poteto-mode`, a goal, and a check that can pass or fail.",
        "Describe the goal and a check that can pass or fail. Use `/poteto-mode` when you want to enter mode explicitly.",
    )
    body = body.replace(
        'Without `/poteto-mode`, a phrase such as "babysit this pr" can start Cursor\'s own skill for the same job instead. ',
        "",
    )
    body = body.replace(
        "give the user the file's public copy: `https://github.com/cursor/plugins/blob/main/pstack/` followed by its path.",
        "link the actual installed file by its absolute path.",
    )
    body = re.sub(
        r"(?ms)^pstack is built for Cursor,.*?(?=^## Start a task)",
        f"Refer to the {ref} for runtime requirements.\n\n",
        body,
    )
    body = re.sub(
        r"(?ms)^Whether `/poteto-mode` stays on.*?Mid-chat,",
        "With automatic mode active, describe the task directly. Use `/poteto-mode` to enter explicitly at any time. Mid-chat,",
        body,
    )
    body = re.sub(
        r"(?ms)^Not in pstack:.*?(?=^## Playbooks)",
        f"{kit_tools}Use the {ref} for scheduling and skill authoring.\n\n",
        body,
    )
    # Help must work entirely from installed skills, without the source tutorials.
    links = {
        "skills and guide pages": "skills and workflow files",
        "The [README](../../README.md) and [guide page 1](../../docs/guide/01-setup.md) have the details.": "See [automatic mode settings](../setup/automatic-mode.md) for the toggle.",
        "[Guide page 2](../../docs/guide/02-poteto-mode.md)": "[The recipe file](references/recipes.md)",
        "[Guide page 6](../../docs/guide/06-verify-and-ship.md)": "[Opening a PR](../mode/playbooks/opening-a-pr.md)",
        "[Guide page 8](../../docs/guide/08-principles.md)": "[The principles index](../mode/instructions.md#principles)",
        "[guide page 7](../../docs/guide/07-overnight.md)": "[Autonomous run](../mode/playbooks/autonomous-run.md)",
        "[Guide page 10](../../docs/guide/10-recipes-and-pitfalls.md) has more pitfalls and the recipes worth copying.": "See [recipes](references/recipes.md) for examples.",
        "[Guide page 9](../../docs/guide/09-make-it-yours.md) covers each of these.": "See [Authoring a skill](../mode/playbooks/authoring-a-skill.md) and [Eval](../mode/playbooks/eval.md).",
    }
    for old, new in links.items():
        if body.count(old) != 1:
            raise ValueError(f"Unexpected help reference: {old}")
        body = body.replace(old, new)
    return body


def help_reference(text, target="codex"):
    if target == "codex":
        text = text.replace("/loop until done", "continue until done").replace(
            "`/loop`", "the loop"
        )
    text = re.sub(
        r"(?m)^- `/poteto-mode (?:open the pr|babysit this pr|land the stack|full autopilot|autopilot these changes).*\n",
        "",
        text,
    ).replace(
        "## Review and ship\n",
        "## Review and deliver\n\n- `/poteto-mode prepare a local handoff. show the Gerrit review scope without pushing.`\n",
    )
    return display(text, target)
