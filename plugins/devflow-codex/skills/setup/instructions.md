## Steps

### 1. Detect available models

Read [Codex role models](../mode/references/models.md) for the nine roles, defaults and budget ladder. Use `list_agent_models` to identify eligible subagent models and their supported reasoning efforts. If discovery is unavailable, ask for the user's available IDs and efforts. Both aliases remain valid. Do not launch test agents to discover models.

### 2. Load current state

Read `$CODEX_HOME/devflow-models.md` (default `~/.codex/devflow-models.md`). Show recorded choices as saved. For a query or preview, do not write anything. Distinguish saved, unavailable and proposed values.

Preserve existing role labels, model IDs, aliases, slot counts and order. Start missing roles from the shared defaults. For legacy files map an unlimited budget to large and flag retired roles for removal. Show all migrations before saving. Treat unrecognized IDs as needing a choice. Do not silently rewrite custom entries.

### 3. Budget, map, and confirm

**(a) Ask for a budget.** Follow [Codex user input](../mode/references/user-input.md). Offer these exact labels and identify the current budget (default large). During full setup, ask about native progress in the same round. Wait for the budget choice before proposing the mapping. Leave the optional skill offers for steps 7 and 8.

- `large — xhigh reasoning`
- `medium — high reasoning`
- `small — medium reasoning`

**(b) Apply it.** For a new mapping or a budget change, compute each concrete entry's effort from its role and slot in the shared table. Never shift an already shifted value. On a rerun with the same budget, keep saved choices including custom efforts. Leave `auto` and `inherit-parent` unchanged.

**(c) Show the roles and confirm.** Show all nine roles with each ID and effort or alias. Explain which choices are unavailable, which lines would be dropped, and any missing vendor diversity. Runner and reviewer lists determine fan-out. The judge pool supplies at most one eligible cross-vendor judge. Offer edits from the detected choices or aliases. Use the same question method to offer acceptance or changes. A budget choice alone does not confirm the mapping. Wait for explicit approval before writing.

### 4. Validate

Check every concrete ID and effort together against the detected options, capped at xhigh. If no supported level fits a target, ask for a choice. Never write an unavailable pair. An all-OpenAI catalog can configure the roles even though it cannot provide another vendor for an OpenAI parent.

### 5. Write the rule

Save only the confirmed model settings to `$CODEX_HOME/devflow-models.md` using the same resolved path as step 2. Create the directory if needed. Use the following header, substituting the selected budget and its label effort, then one line per role in table order. Each line uses `role: model-id effort` or `role: auto`. Separate list entries with a comma and space. Use no placeholders or provider-specific effort suffixes.

```text
# defaults: 3
# budget: large (xhigh)
```

Skip an identical write. Preserve unrelated user comments. Leave Codex's global model, progress settings and other hosts' files alone.

### 6. Confirm

Read back the budget and all nine roles. Report the saved path and any differences. The next delegation reads the settings. For a model-only request, stop here.

### 7. Offer a verification skill (optional)

Check whether the project has a way to drive the real app for proof (a `verify-*` skill, or an existing harness). If not, offer once: "want a project-local verification skill, so agents can drive the app the way a user does and prove changes work? I can generate one with $devflow:create-verification-skill." On yes, invoke [create-verification-skill](../create-verification-skill/SKILL.md) (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.

### 8. Offer a formal verification skill (optional)

Check whether the project already has a formal verification skill (a project skill that runs a model checker, a proof, or another verifier against the code). If not, offer once: "want a formal verification skill, so agents can prove a key property of your code holds in every case in scope, not only the cases tests reach? I can generate one with $devflow:create-formal-verification-skill." On yes, invoke [create-formal-verification-skill](../create-formal-verification-skill/SKILL.md) (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.
