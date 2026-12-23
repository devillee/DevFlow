# Monitoring in Codex

Use the caller's scope, observable exit condition and deadline. Recheck the actual state on every wake. Progress updates, elapsed time and a successful launcher exit alone do not establish success.

## Active run

For a single observation, run the requested check directly. For a sustained event watch, start a read-only watcher subagent with the exact target, condition and stop rule. Have it report the observation and wake the parent. Use a longer timed wait as a heartbeat in case the event is missed. When there is no event source, check at a useful interval. If the watcher cannot run, use a bounded local check in the current turn when possible. Never report monitoring as active without a running watcher or confirmed schedule.

## Across turns

For unattended work, use an available Codex scheduling tool only within the user's authorization. Check that it supports the requested interval and workspace. Include the repository, playbook, authorized actions, immutable targets, evidence location and stop condition in the task. Read back its ID, status and next run. A local run needs the machine and app available. When scheduling is unavailable, explain the limit and leave a resume point. An active CLI process alone cannot promise another turn after it exits.

On a hold, pause or cancel only this run's watchers and scheduled tasks, confirm their state and record anything still active. At completion, retire the run's remaining monitoring. On resume, check existing IDs and the latest evidence before starting anything new.

## GitHub watcher

Resolve [watch-pr](../scripts/watch-pr/watch-pr) from the installed mode directory. Run that absolute path from the target checkout with Bun and the authorized `gh` CLI available. No package installation is required. If the watcher is unavailable, report the cause; a one-time read cannot establish ongoing monitoring.

- For a single status check pass `--owner OWNER --repo REPO --pr NUMBER --status-only --max-query-errors 1`. Read the rows. `STATUS` is a snapshot even if the checks are pending or failing.
- For ongoing checks, omit `--status-only`. Use `--timeout` in seconds for a bounded watch. `READY` means ready for the caller's next step. It grants no merge permission.
- For a frozen queue pass `--owner OWNER --repo REPO --queued-stack --stack-prs 41,42`, replacing the example with the exact bottom-to-top list. Keep the list across restarts. Only `COMPLETE` at the original ceiling finishes the queue.
- Read the terminal JSON verdict. `BLOCKER` requires the caller's blocker handling. `TIMEOUT`, a failed query, or an interrupted process leaves unfinished work open.
