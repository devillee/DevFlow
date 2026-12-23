## Find out what they need

Infer the need from the message and the conversation. A named situation, such as "which skill reviews a PR?", goes straight to its section. If the need is still unclear, follow [Codex user input](../mode/references/user-input.md). Ask one question with these five choices, grouped with the model question below when applicable. Stop until the user replies, then answer only the selected section:

- Get set up
- Start a task with `$devflow:mode`
- Pick a skill for a situation
- Fix a run that went wrong
- Make pstack my own

Check the state that changes the answer, and mention it only when it does:

- Check `$CODEX_HOME/devflow-models.md` (default `~/.codex/devflow-models.md`) for saved roles. Missing roles use the [Codex role defaults](../mode/references/models.md).
- No `verify-*` skill or other app harness in the project means agents have no scripted way to drive the app. Mention `$devflow:create-verification-skill` when the question is about proving a change works.
- No formal verification skill in the project means no property is checked past what tests reach. Mention `$devflow:create-formal-verification-skill` when the question is about a race, an invariant, or another case tests rarely hit. When one exists and the code it covers changed after the commit it records as last in sync, mention `$devflow:maintain-formal-verification-skill` if the question touches that code.

When the model rule is missing and it matters, ask whether the user wants to pick a model for each role and a reasoning budget now. It matters when the user is new, the question is about setup or cost, or the answer depends on which models run. Ask at most once per chat. If the need is also unclear, ask both questions together. Offer two choices:

- Now: give them `$devflow:setup` to type, and answer their question too.
- Later: answer their question, and add one line saying every role keeps its default model until they run `$devflow:setup`.

## Get set up

1. Add the DevFlow marketplace and install the Codex plugin.

   ```sh
   codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main
   codex plugin add devflow@devflow-codex
   ```

2. Run [`$devflow:setup`](../setup/SKILL.md). It asks for a reasoning budget, maps a model to each role, and saves the mapping for the next delegation. Then it offers once each to generate a verification skill and a formal verification skill for the project, unless the project already has one.
3. Start a real task with `$devflow:mode`, a goal, and a check that can pass or fail.

Installing changes nothing until the user invokes a skill. Only `$devflow:setup` loads from the user's words. The [README](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/README.md) and [guide page 1](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/01-setup.md) have the details. Offer to word their first prompt with them, per [`references/prompting.md`](references/prompting.md).

If cost is the worry, say where the tokens go and how to spend fewer. pstack spends extra tokens on subagents and review panels. Rerun `$devflow:setup` and pick a smaller budget or cheaper models. A role set to `auto` or `inherit-parent` runs on the chat's model, which saves tokens when the chat runs on Auto or a cheaper model. A shorter panel list runs fewer subagents, one for each entry. Save `$devflow:mode` for work that needs rigor.

pstack is built for Cursor, and it also installs in Claude Code with `/plugin marketplace add cursor/plugins`, then `/plugin install pstack@cursor-plugins`. There, each command takes a `pstack:` prefix, such as `/pstack:poteto-mode`. The [Claude Code adapter](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/harness/claude-code.md) maps the Cursor names, and a step that needs a Cursor-only feature, such as Bugbot or Automations, is skipped with a one-line note.

Other tools can read the skills, because they use the Agent Skills format. But most workflow skills, including `/poteto-mode`, `/how`, and `/teach`, spawn Cursor subagents, some with per-role models, and Custom Modes are Cursor features, so those parts may not work there.

## Start a task with `$devflow:mode`

`$devflow:mode` matches the task to a playbook, copies the playbook's steps into the todo list, and runs the other skills as the steps need them. A good prompt states the goal and how to tell it's done. It doesn't list skills, because a hand-written sequence tends to drop or reorder steps the playbook would keep. Read [`references/prompting.md`](references/prompting.md) before you help word one. [Guide page 2](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/02-poteto-mode.md) has examples.

Whether `$devflow:mode` stays on depends on how the user starts it:

- Enter on `$devflow:mode` attaches the skill to one message. It fades as the chat moves on.
- Option+Enter on Mac or Alt+Enter on Windows, or Use as Mode from the skill entry, makes it a Custom Mode. It stays in context every turn until the user exits the mode, and it stays out of casual turns.
- Cursor's docs list Custom Modes in the Agents Window and the CLI. Elsewhere, start each new task with `$devflow:mode`.

Link [Cursor's skills docs](https://cursor.com/docs/skills) when this comes up. Mid-chat, "new task" makes the mode match a fresh playbook. `$devflow:mode` uses Codex subagents for direct playbook assignments. For the same behavior, follow the Subagents section of [mode instructions](../mode/instructions.md) and pass the installed [playbook worker](../../agents/playbook-worker.md) file by absolute path. No named agent registration is required.

## Pick a skill

The default answer is `$devflow:mode`, which runs most of the others when its steps need them. Name a skill directly when the user wants more or less of something than the playbook gives. Read the skill before you recommend it, and give one example prompt.

| The user wants to | Skill |
|---|---|
| Do any non-trivial task with rigor | [`$devflow:mode`](../mode/SKILL.md) |
| Check that the agent understood their goal and the problem before it starts | [`$devflow:in-your-own-words`](../in-your-own-words/SKILL.md) |
| Get a prompt rewritten deeper, not bigger, before sending it: what a top professional would add, their raw material and methods, and an outside check. It returns the prompt and doesn't do the task | [`$devflow:sharpen`](../sharpen/SKILL.md) |
| Learn the expert words for what they're building, including words borrowed from neighboring fields, with every cited source checked, and get their description rewritten with them | [`$devflow:reframe`](../reframe/SKILL.md) |
| Know how code works now, or where new code should live | [`$devflow:how`](../how/SKILL.md) |
| Know why code is shaped this way, or where a number came from | [`$devflow:why`](../why/SKILL.md) |
| Understand a change or subsystem, explained plainly | [`$devflow:teach`](../teach/SKILL.md) |
| Catch up on their own recent work on a topic | [`$devflow:recall`](../recall/SKILL.md) |
| Catch up on what changed in this chat since their last message, in plain words and small visuals, with every item waiting on them listed and decidable from the reply alone | [`$devflow:ketchup`](../ketchup/SKILL.md) |
| Catch up like `$devflow:ketchup`, in a short subtitled video of slides, with the waiting calls as text under it | [`$devflow:ketchup-video`](../ketchup-video/SKILL.md) |
| Know what a small diff could break outside itself | [`$devflow:blast-radius`](../blast-radius/SKILL.md) |
| Settle types and module shape before code that crosses a function boundary | [`$devflow:architect`](../architect/SKILL.md) |
| Get several attempts at one brief, merged into the best one | [`$devflow:arena`](../arena/SKILL.md) |
| Run parallel checks over slices or race workers locally or on an available cloud runner | [`$devflow:swarm`](../swarm/SKILL.md) |
| Have different models review a diff and try to break it | [`$devflow:interrogate`](../interrogate/SKILL.md) |
| Fix a bug test-first when a cheap local test exists | [`$devflow:tdd`](../tdd/SKILL.md) |
| Apply TypeScript rules to `.ts` or `.tsx` work | [`$devflow:typescript-best-practices`](../typescript-best-practices/SKILL.md) |
| Strip comments before review, using a reviewer that didn't write them | [`$devflow:no-comments`](../no-comments/SKILL.md) |
| Clean AI tells out of prose | [`$devflow:unslop`](../unslop/SKILL.md) |
| Write docs, an RFC, a README, a PR description, or a commit message to a standard | [`$devflow:technical-writing`](../technical-writing/SKILL.md) |
| Hear the last reply again in plain words | [`$devflow:bro`](../bro/SKILL.md) |
| Give agents a scripted way to drive the app and prove behavior | [`$devflow:create-verification-skill`](../create-verification-skill/SKILL.md) |
| Bring a verification skill and its feature map back in line with the app | [`$devflow:maintain-verification-skill`](../maintain-verification-skill/SKILL.md) |
| Formally verify a race, invariant, or other property that tests rarely reach | [`$devflow:create-formal-verification-skill`](../create-formal-verification-skill/SKILL.md) |
| Bring a formal verification back in line after the code it covers changed, and learn whether a failure is drift or a bug | [`$devflow:maintain-formal-verification-skill`](../maintain-formal-verification-skill/SKILL.md) |
| Show a TLA+ model or a Lean 4 proof as Mermaid charts, with the shortest path to each rule break or unproven gap | [`$devflow:statechart`](../statechart/SKILL.md) |
| Vet a performance number before reporting or acting on it | [`$devflow:benchmark-checklist`](../benchmark-checklist/SKILL.md) |
| Run a large or cross-cutting change, or one to review after stepping away | [`$devflow:figure-it-out`](../figure-it-out/SKILL.md) |
| Keep a decision log during a run, and review it afterward | [`$devflow:show-me-your-work`](../show-me-your-work/SKILL.md) |
| Pick a model for each role and a reasoning budget | [`$devflow:setup`](../setup/SKILL.md) |
| Turn their own working habits into a personal mode skill | [`$devflow:automate-me`](../automate-me/SKILL.md) |
| Turn what a finished task taught into skill edits | [`$devflow:reflect`](../reflect/SKILL.md) |
| Stop agents from repeating the same mistakes in this repo | [`$devflow:correct`](../correct/SKILL.md) |
| Audit agent-facing prose, replace enforceable rules with code and checks, and prune the rest by blinded ablation | [`$devflow:no-prose`](../no-prose/SKILL.md) |
| Build a page whose buttons wake a Grok Bot over a webhook | [`/make-bot-ui`](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/skills/make-bot-ui/SKILL.md) |
| Find their way around pstack | `$devflow:help` |

If a skill directory next to this one is missing from the table, read its frontmatter and route by its description. The `principle-*` directories are covered under principles below.

Close calls:

- `$devflow:how` explains what the code does. `$devflow:why` explains the reasons. `$devflow:teach` runs one or both and explains the result plainly.
- `$devflow:arena` gives every worker the same brief and merges the best parts. `$devflow:swarm` splits work into slices or a race and returns one report.
- `$devflow:interrogate` reviews the diff. `$devflow:blast-radius` looks for breakage outside the diff and proves the one fact that makes the change safe.
- `$devflow:recall` rebuilds context across recent chats. `$devflow:ketchup` covers only this chat since the user's last message. Resuming one specific chat or branch is the [Session pickup playbook](../mode/playbooks/session-pickup.md).
- `$devflow:figure-it-out` designs one rigorous run. The [Autonomous run playbook](../mode/playbooks/autonomous-run.md) drives one task to a finish condition.
- `$devflow:correct` starts from recurring agent mistakes and encodes fixes. `$devflow:no-prose` audits existing docs, rules, and skills top-down and deletes prose that fails blinded ablation.

Not in pstack:

- DevFlow bundles [`$devflow:deslop`](../deslop/SKILL.md), [`$devflow:control-cli`](../control-cli/SKILL.md), and [`$devflow:control-ui`](../control-ui/SKILL.md).
- For skill authoring in Codex, use `$skill-creator`.
- pstack has no `/orchestrate` skill. If the slash menu shows `/orchestrate`, another plugin provides it.

## Playbooks and principles

Playbooks are step lists inside `$devflow:mode`, not skills, so they have no slash command. Inside `$devflow:mode`, describing the task picks one, and these phrases name one directly:

- "babysit this pr" or "check on pr 123" runs [Babysit](../mode/playbooks/babysit.md). Check mode reports once. Drive mode stops at merge-ready. Babysitting never authorizes a merge.
- "prepare a local handoff" or "send this for Gerrit review" runs [Opening a PR](../mode/playbooks/opening-a-pr.md). Each Gerrit push requires explicit confirmation of the exact preview.
- "land the stack" runs [Shipping](../mode/playbooks/shipping.md).
- "take over this branch" runs [Session pickup](../mode/playbooks/session-pickup.md).
- "pause safely" runs [Pause safely](../mode/playbooks/pause-safely.md).
- "full autopilot on this queue" runs [Autopilot-full](../mode/playbooks/autopilot-full.md). "autopilot, don't merge" runs [Autopilot-stack](../mode/playbooks/autopilot-stack.md).
- "run the eval playbook" runs [Eval](../mode/playbooks/eval.md).

Without `$devflow:mode`, a phrase such as "babysit this pr" can start Cursor's own skill for the same job instead. The Playbooks section of [mode instructions](../mode/instructions.md) lists every playbook. [Guide page 6](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/06-verify-and-ship.md) covers opening, babysitting, and landing a PR.

pstack has no planning skill. Cursor's Plan Mode works alongside it. For work that spans phases or stacked PRs, asking `$devflow:mode` for a plan runs the [Multi-phase plan playbook](../mode/playbooks/multi-phase-plan.md), which writes the plan and doesn't implement it. For a design question, the [Prototype playbook](../mode/playbooks/prototype.md) or [architect](../architect/SKILL.md) settles it in code first.

Principles are one-rule skills that `$devflow:mode` reads and cites in its replies. The user rarely invokes one. They steer with the names instead, as in "apply prove it works. show me the real output." Typing `$devflow:principle-<name>` still loads one on demand. [Guide page 8](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/08-principles.md) lists them.

## Fix a run that went wrong

| Symptom | Fix |
|---|---|
| The mode stopped applying after a few turns | It was started with Enter. Start it as a Custom Mode, or start each task with `$devflow:mode`. |
| A question got treated as the next step of the last task | Say "new task", or say the turn doesn't need the mode. |
| A new model choice had no effect | Check the saved role, model availability and any inheritance alias. Existing workers retain their model. |
| Runs cost more than expected | See the cost paragraph under Get set up. |
| A skill didn't load on its own | Only `$devflow:setup` loads from the user's words. The others load when the user types them or when `$devflow:mode` runs them, and it doesn't run every skill. |
| Parallel agents overwrote each other | Follow [parallel work in Codex](../mode/references/isolation.md). Give each writer an independent checkout or output path. Local subagents can share a workspace. |
| An overnight run moved but finished nothing | Define a checkable exit condition and verify the [Codex monitoring](../mode/references/monitoring.md) mechanism. An active turn alone does not schedule future checks. See [guide page 7](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/07-overnight.md). |
| The reply claims success from a green build | Ask for the real command, flow, stored value, or profile. That's the prove-it-works principle. |

For a run that drifts, [`references/prompting.md`](references/prompting.md) has one-line steers. [Guide page 10](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/10-recipes-and-pitfalls.md) has more pitfalls and the recipes worth copying.

## Make pstack my own

- [`$devflow:automate-me`](../automate-me/SKILL.md) drafts a personal mode skill from the user's own history, to use alongside `$devflow:mode`.
- [`$devflow:reflect`](../reflect/SKILL.md) after a session turns its lessons into skill edits the user approves.
- `$devflow:mode write a skill for <workflow>` runs the [authoring playbook](../mode/playbooks/authoring-a-skill.md). A new standalone project skill lives at `.agents/skills/<name>/SKILL.md` and is invoked as `$<name>`. The [eval playbook](../mode/playbooks/eval.md) tests a skill change blind.
- Fix a misbehaving skill in its own PR, not inside the feature work where it went wrong.

[Guide page 9](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/pstack/docs/guide/09-make-it-yours.md) covers each of these.

## Reply

Lead with the answer. Give at most one example prompt in a code block, adapted from [`references/recipes.md`](references/recipes.md) when one fits, then the link to that file. Keep it short unless the user asked for the whole map.
