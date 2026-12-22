# devflow for Codex

This directory contains build inputs. Use the [project instructions](../README.md) to build and install the local marketplace. The distributable plugin lives in `dist/codex/plugins/devflow/`.

- [entries.json](entries.json) lists the upstream skills, playbooks and supporting files selected for release. [bindings.json](bindings.json) specifies the expected substitutions.
- [build.py](../tools/build.py) generates both the marketplace and ZIP from a single file list. It maps [adapter.md](adapter.md), the two role files and three helper skills into `skills/mode/references/`. It places [history.py](history.py) and [worktree-audit.sh](overrides/worktree-audit.sh) in `skills/mode/scripts/`.
- [Opening a PR](overrides/opening-a-pr.md) handles local delivery. Each Gerrit push requires explicit confirmation of the exact destination and commits.
- [Attribution](NOTICE.md) and both upstream licenses are combined into the distributed `LICENSE`. Source pins, this README and the upstream tutorials stay outside the package.

Use the [verification instructions](../docs/verification.md) after changing the allowlist or any runtime paths.
