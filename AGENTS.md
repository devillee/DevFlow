# Repository Guidelines

## Project Structure

DevFlow packages engineering workflows for Codex and Claude Code.

- `upstream/` contains pinned pstack and cursor-team-kit snapshots. Update `upstream/lock.json` when importing a new upstream revision.
- `adapters/codex/` and `adapters/claude/` contain host manifests and overrides. Shared hooks and review code live in `adapters/shared/`. The plugin logo lives in `adapters/codex/assets/`.
- `adapters/codex/entries.json` selects the skills, playbooks, and resources for both hosts. When changing workflow references, check `bindings.json` and `skill-links.json` in the same directory for affected targets and match counts.
- `tools/` builds the packages and `tests/` verifies them.

**Treat every file under `plugins/` as read-only.** Edit the package sources and use `dist/` for local builds and tests. GitHub Actions builds `plugins/devflow/` and `plugins/devflow-claude/` and commits generated updates to `main`. [Publish workflow](.github/workflows/publish-plugins.yml)

## Build and Development

Run commands from the repository root. CI uses Python 3.13.

- `python3 tools/build.py` builds and verifies both local marketplaces and ZIPs under `dist/`.
- `python3 tools/build.py --check` compares existing outputs with a clean build.
- To try the Codex build, run `codex plugin marketplace add "$PWD/dist/codex"`, then `codex plugin add devflow@devflow-codex`.
- `claude --plugin-dir "$PWD/dist/claude/plugins/devflow-claude"` loads the local Claude Code build.

## Coding Style

Use four-space indentation and `snake_case` for Python functions and variables. Use two-space indentation in JSON manifests. Give each skill a lowercase, hyphenated directory name that matches the `name` in its `SKILL.md` frontmatter. Write explicit user commands as `$devflow:<name>` for Codex and `/devflow:<name>` for Claude Code.

## Testing

Build first, then run `uv run --no-project --with pyyaml==6.0.3 python -m unittest discover -s tests -v`. Name test files `test_*.py` and methods `test_*`. Cover changed packaging and skill behavior for each affected host.

For host changes, run `python3 tests/codex_install.py --all` for Codex. For Claude Code, validate `dist/claude` and `dist/claude/plugins/devflow-claude` with `claude plugin validate --strict`. See the [development guide](docs/development.md).

## Commits and Pull Requests

Use a short, change-focused subject with an established prefix, such as `feat: 支持通用外部评审` or `docs: 更新公开仓库安装说明`. In pull requests, describe the change, name the affected hosts, and list the checks run. Link the related issue when one exists.
