---
name: deslop
description: Remove AI-generated code slop and clean up code style
---

# Remove AI code slop

Inspect the actual diff within the caller's scope against the confirmed base. For standalone branch cleanup, use the branch's comparison target. Remove AI-generated slop introduced by the change. Report the diff inspected and what you cleaned up, or that no cleanup was needed.

## Focus Areas

- Extra comments that are unnecessary or inconsistent with local style
- Defensive checks or try/catch blocks that are abnormal for trusted code paths
- Casts to `any` used only to bypass type issues
- Deeply nested code that should be simplified with early returns
- Other patterns inconsistent with the file and surrounding codebase

## Guardrails

- Keep behavior unchanged unless fixing a clear bug.
- Prefer minimal, focused edits over broad rewrites.
- Keep the final summary concise (1-3 sentences).
