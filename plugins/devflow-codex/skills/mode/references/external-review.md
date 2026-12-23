# External review

DevFlow shares an optional OpenAI-compatible Chat Completions connection between Codex and Claude Code. It supplies read-only judges for Arena, Eval, Show Me Your Work, and No Prose. The calling workflow owns the comparison, evidence, and completion rules.

## Setup

Use the installed [external review helper](../scripts/external_review.py) with Python 3.9 or newer. Resolve the path from this reference's plugin root. Run `status` to read the current configuration and its path. For status-only requests, report it and stop. When a saved configuration is invalid, show the error and let the user prepare a corrected draft.

1. Offer to configure, edit, or disable external review. Explain that enabling it permits sending the scoped materials for these four workflows to the selected gateway from either host. Keep existing choices when the user edits a field.
2. Get the API base URL, including any version prefix, and the environment variable name that holds the bearer key. Omit `api_key_env` for an unauthenticated endpoint. Use HTTPS for remote credentials. The running host needs access to the variable. Ask for the name only.
3. Run `models` with the draft `gateway` object on stdin. If discovery is unavailable, accept manually supplied model IDs. Let the user choose and order the reviewers. Confirm the actual vendor behind each model alias.
4. Run `probe` on the proposed enabled configuration. It uses a synthetic prompt for each reviewer and returns the normalized draft with the expected returned model ID pinned where needed. If a gateway remaps an alias, show the reported ID and have the user confirm its vendor before saving. To revalidate a changed mapping, remove that entry's old `response_model` in the draft and probe it again.
5. Show the gateway address, ordered models and vendors, and credential variable name. Save the probed draft only after confirmation. For a confirmed disable, save `{"enabled":false}`. Report the saved path.

The following is an example draft for `probe`.

```json
{
  "enabled": true,
  "gateway": {
    "base_url": "https://gateway.example.org/v1",
    "api_key_env": "DEVFLOW_REVIEW_KEY"
  },
  "reviewers": [
    {"model": "review-model-a", "vendor": "vendor-a"},
    {"model": "review-model-b", "vendor": "vendor-b"}
  ]
}
```

Each command writes one JSON result. Inspect its `status` even when the process exits nonzero. The `models` result contains `models`. Use the `config` returned by a successful `probe` as the input to `save`.

```sh
python3 "$review_tool" status
python3 "$review_tool" models < "$gateway_input"
python3 "$review_tool" probe < "$review_draft"
python3 "$review_tool" save < "$confirmed_review_config"
```

The shared user file is `external-review.json` in `DEVFLOW_CONFIG_DIR` when set, otherwise in the `devflow` subdirectory of `XDG_CONFIG_HOME`, Windows `APPDATA`, or `~/.config`. Setup updates the same file on both hosts. Each review reads it again, so an address, credential reference, or model change saved via setup applies to the next call.

## Dispatch

Use only the review route for the calling workflow. Check the user's scope and any restrictions on sharing first. A status check is local and sends nothing. If sending is not authorized, leave the external route unused. Do not enable it during a review or use unrelated credentials.

Follow the caller's native judge selection first. Reach the external route when the native judge is unavailable and the review step applies. Missing Python, a disabled connection, or a failed gateway call leaves that route unavailable. Use the effective model vendor, including any gateway alias mapping confirmed by the user. Match the effective model ID to `model` or `response_model` in the shared configuration when available. Fable and Opus count as Anthropic when they resolve to Claude models. Pass the vendors the workflow compares against in `source_vendors`. Use canonical names such as `openai`, `anthropic`, `google`, `deepseek`, or `alibaba`. Use an empty list when the required source-vendor evidence is unknown.

Build each prompt from the caller's rubric and scoped evidence as data. Use anonymous labels for blinded grades. Give the remote judge the content it needs, since it has no workspace tools. Keep credentials, unrelated transcripts, and material outside the approved scope out of the prompt. If trimming would remove evidence the judge needs, report the evidence gap.

Run `review` with a JSON request on stdin. Example shape for Arena.

```json
{
  "workflow": "arena",
  "source_vendors": ["openai"],
  "prompts": ["Score the labeled candidates against the rubric. Return scores, rationale, and recommended label. ..."]
}
```

```sh
python3 "$review_tool" review < "$review_request"
```

For pairwise judging, send both orders in one batch. Keep the label-to-artifact mapping private, map both answers back to artifacts and count a position-dependent flip as a tie. Check for verbosity bias. An incomplete pair cannot determine a winner. Group the prompts that need the same reviewer. The helper tries the configured eligible reviewers in order and returns all answers from the same reviewer. Accept results after checking the required scores, labels, or findings against the supplied material. Use the returned model and vendor when reporting the verdict. Mark independence only after a verified vendor comparison.

| Workflow | Evidence and result |
| --- | --- |
| `arena` | Score the anonymous candidate artifacts against the common rubric. The parent compares its own scores with the judge's. If no judge can run, record the reason for the Phase C skip. |
| `eval` | Run deterministic checks first. Call the judge for unresolved subjective criteria only. Use sanitized labels and the same scale and reviewer for both orders of a pairwise test. Report unavailable subjective scores as a gap. |
| `show-me-your-work` | Review the exact decision trail and transcript evidence for this run against the vendor of the model that did the work. Verify independence before reporting `reviewed by <model>`. An unavailable or incomplete audit remains unmet. |
| `no-prose` | Combine automated probes with a verified judge from another vendor than the model producing the artifacts under review. Send only the blinded diffs and built artifacts for scoring. Require both orders for pairwise judgments. Missing independent scores leave the ablation inconclusive. |

Arena and Eval inherit the original unknown-parent fallback and must disclose when the vendor comparison did not run. Show Me Your Work and No Prose require known source-vendor evidence and a verified independent reviewer.
