
# devflow help

Answer the user's question about devflow, hand them a prompt they can send, and link the file the answer came from. For a help question, don't start the work. The user asked how, and a devflow run spends real tokens, so let them send the prompt.

A message that asks for work, such as "use devflow to fix this bug", is not a help question. Read [`mode`](../mode/SKILL.md), do the work under it, and mention once that automatic mode can route similar tasks in new sessions.

This file maps questions to the skills and workflow files that hold the answers. Those files own the details. Read the file you route to before you quote it, and trust it when it disagrees with this map. The links here point into the installed plugin, which the user may not be able to open, so link the actual installed file by its absolute path.

## Find out what they need

Infer the need from the message and the conversation. A named situation, such as "which skill reviews a PR?", goes straight to its section. If the need is still unclear, ask one multiple-choice question with these options, then answer only the section they pick:

- Get set up
- Start a task with `$devflow:mode`
- Pick a skill for a situation
- Fix a run that went wrong
- Make devflow my own

Check the state that changes the answer, and mention it only when it does:

- No `$CODEX_HOME/devflow-models.md` means `$devflow:setup` hasn't run for this user, so every role uses its default model.
- No `verify-*` skill or other app harness in the project means agents have no scripted way to drive the app. Mention `$devflow:create-verification-skill` when the question is about proving a change works.
- No formal verification skill in the project means no property is checked past what tests reach. Mention `$devflow:create-formal-verification-skill` when the question is about a race, an invariant, or another case tests rarely hit. When one exists and the code it covers changed after the commit it records as last in sync, mention `$devflow:maintain-formal-verification-skill` if the question touches that code.

When the model rule is missing and it matters, ask whether the user wants to pick a model for each role and a reasoning budget now. It matters when the user is new, the question is about setup or cost, or the answer depends on which models run. Ask at most once per chat. If the need is also unclear, ask both questions together. Offer two choices:

- Now: give them `$devflow:setup` to type, and answer their question too.
- Later: answer their question, and add one line saying every role keeps its default model until they run `$devflow:setup`.

## Get set up

1. In a terminal, run `codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main`, then `codex plugin add devflow@devflow-codex`. Start a new chat.
2. Run [`$devflow:setup`](../setup/SKILL.md). It offers automatic mode separately from configuring role models and a reasoning budget. The rule applies to new chats. Then it offers once each to generate a verification skill and a formal verification skill for the project, unless the project already has one.
3. Describe the goal and a check that can pass or fail. Use `$devflow:mode` when you want to enter mode explicitly.

When the session hook is active, ordinary requests for substantial engineering work can enter mode. See [automatic mode settings](../setup/automatic-mode.md) for the toggle. Offer to word their first prompt with them, per [`references/prompting.md`](references/prompting.md).

If cost is the worry, say where the tokens go and how to spend fewer. devflow spends extra tokens on subagents and review panels. Rerun `$devflow:setup` and pick a smaller budget or cheaper models. A role set to `auto` or `inherit-parent` runs on the chat's model, which saves tokens when the chat runs on Auto or a cheaper model. A shorter panel list runs fewer subagents, one for each entry. Save `$devflow:mode` for work that needs rigor.

Refer to the [Codex adapter](../mode/references/codex.md) for runtime requirements.

## Start a task with `$devflow:mode`

`$devflow:mode` matches the task to a playbook, copies the playbook's steps into the todo list, and runs the other skills as the steps need them. A good prompt states the goal and how to tell it's done. It doesn't list skills, because a hand-written sequence tends to drop or reorder steps the playbook would keep. Read [`references/prompting.md`](references/prompting.md) before you help word one. [The recipe file](references/recipes.md) has examples.

With automatic mode active, describe the task directly. Use `$devflow:mode` to enter explicitly at any time. Mid-chat, "new task" makes the mode match a fresh playbook. `$devflow:mode` already uses `poteto-agent` for the subagents its playbook steps spawn. To get the same style from a subagent of your own, use the poteto-agent instructions through the Codex adapter.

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
| Run parallel checks over slices, or race workers, as cloud agents | [`$devflow:swarm`](../swarm/SKILL.md) |
| Have different models review a diff and try to break it | [`$devflow:interrogate`](../interrogate/SKILL.md) |
| Fix a bug test-first when a cheap local test exists | [`$devflow:tdd`](../tdd/SKILL.md) |
| Apply TypeScript rules to `.ts` or `.tsx` work | [`$devflow:typescript-best-practices`](../typescript-best-practices/SKILL.md) |
| Strip comments before review, using a reviewer that didn't write them | [`$devflow:no-comments`](../no-comments/SKILL.md) |
| Clean up unnecessary code in the diff before committing | [`$devflow:deslop`](../deslop/SKILL.md) |
| Clean AI tells out of prose | [`$devflow:unslop`](../unslop/SKILL.md) |
| Write docs, an RFC, a README, a PR description, or a commit message to a standard | [`$devflow:technical-writing`](../technical-writing/SKILL.md) |
| Hear the last reply again in plain words | [`$devflow:bro`](../bro/SKILL.md) |
| Drive and inspect a real UI | [`$devflow:control-ui`](../control-ui/SKILL.md) |
| Drive and inspect an interactive CLI or TUI | [`$devflow:control-cli`](../control-cli/SKILL.md) |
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
| Find their way around devflow | `$devflow:help` |

If a skill directory next to this one is missing from the table, read its frontmatter and route by its description. The `principle-*` directories are covered under principles below.

Close calls:

- `$devflow:how` explains what the code does. `$devflow:why` explains the reasons. `$devflow:teach` runs one or both and explains the result plainly.
- `$devflow:arena` gives every worker the same brief and merges the best parts. `$devflow:swarm` splits work into slices or a race and returns one report.
- `$devflow:interrogate` reviews the diff. `$devflow:blast-radius` looks for breakage outside the diff and proves the one fact that makes the change safe.
- `$devflow:recall` rebuilds context across recent chats. `$devflow:ketchup` covers only this chat since the user's last message. Resuming one specific chat or branch is the Session pickup playbook.
- `$devflow:figure-it-out` designs one rigorous run. The Autonomous run playbook drives one task to a finish condition.
- `$devflow:correct` starts from recurring agent mistakes and encodes fixes. `$devflow:no-prose` audits existing docs, rules, and skills top-down and deletes prose that fails blinded ablation.

Use the [Codex adapter](../mode/references/codex.md) for scheduling and skill authoring.

## Playbooks and principles

Playbooks are step lists inside `$devflow:mode`, not skills, so they have no slash command. Inside `$devflow:mode`, describing the task picks one, and these phrases name one directly:

- "take over this branch" runs Session pickup.
- "pause safely" runs Pause safely.
- "run the eval playbook" runs Eval.

The Playbooks section of [`mode`](../mode/SKILL.md) lists every playbook. [Opening a PR](../mode/playbooks/opening-a-pr.md) covers local delivery. Every Gerrit push requires explicit user confirmation of the exact destination and commits.

devflow has no planning skill. Codex plan mode works alongside it. For work that spans phases or stacked PRs, asking `$devflow:mode` for a plan runs the [Multi-phase plan playbook](../mode/playbooks/multi-phase-plan.md), which writes the plan and doesn't implement it. For a design question, the Prototype playbook or `$devflow:architect` settles it in code first.

Principles are one-rule skills that `$devflow:mode` reads and cites in its replies. The user rarely invokes one. They steer with the names instead, as in "apply prove it works. show me the real output." Typing `$devflow:principle-<name>` still loads one on demand. [The principles index](../mode/instructions.md#principles) lists them.

## Fix a run that went wrong

| Symptom | Fix |
|---|---|
| The mode stopped applying after a few turns | Check automatic mode in `$devflow:setup`, then start a new session or use `$devflow:mode`. |
| A question got treated as the next step of the last task | Say "new task", or say the turn doesn't need the mode. |
| A new model choice had no effect | The rule from `$devflow:setup` applies to new chats. Start one. |
| Runs cost more than expected | See the cost paragraph under Get set up. |
| A skill didn't load on its own | Check automatic mode in `$devflow:setup`. Invoke a specific skill by name when you want to choose the entry yourself. |
| Parallel agents overwrote each other | Give each agent its own worktree, or run them as cloud agents, which each get their own machine. |
| An overnight run moved but finished nothing | The loop needs a check that can pass or fail, not a duration. See [Autonomous run](../mode/playbooks/autonomous-run.md). |
| The reply claims success from a green build | Ask for the real command, flow, stored value, or profile. That's the prove-it-works principle. |

For a run that drifts, [`references/prompting.md`](references/prompting.md) has one-line steers. See [recipes](references/recipes.md) for examples.

## Make devflow my own

- [`$devflow:automate-me`](../automate-me/SKILL.md) drafts a personal mode skill from the user's own history, to use alongside `$devflow:mode`.
- [`$devflow:reflect`](../reflect/SKILL.md) after a session turns its lessons into skill edits the user approves.
- `$devflow:mode write a skill for <workflow>` runs the authoring playbook. The eval playbook tests a skill change blind.
- Fix a misbehaving skill as a separate change, not inside the feature work where it went wrong.

See [Authoring a skill](../mode/playbooks/authoring-a-skill.md) and [Eval](../mode/playbooks/eval.md).

## Reply

Lead with the answer. Give at most one example prompt in a code block, adapted from [`references/recipes.md`](references/recipes.md) when one fits, then the link to that file. Keep it short unless the user asked for the whole map.
