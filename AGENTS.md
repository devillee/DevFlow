# Repository Guidelines

## Project Structure

DevFlow packages engineering workflows for Codex and Claude Code.

- Edit `plugins/devflow-codex/` and `plugins/devflow-claude/` directly. Each directory is a self-contained installable plugin with its own manifest, skills, and resources. The Codex plugin also ships hooks.
- The Codex and Claude Code marketplace manifests live at `.agents/plugins/marketplace.json` and `.claude-plugin/marketplace.json`.
- `upstream/` holds pinned pstack and cursor-team-kit snapshots for reference and attribution. Update `upstream/lock.json` when importing a new upstream revision.
- `tests/` checks the native plugin directories. GitHub Actions runs read-only validation. [Validation workflow](.github/workflows/validate-plugins.yml)

## Local Development

Run commands from the repository root. CI uses Python 3.13.

- To try Codex, run `codex plugin marketplace add "$PWD"`, then `codex plugin add devflow@devflow-codex`.
- `claude --plugin-dir "$PWD/plugins/devflow-claude"` loads the local Claude Code plugin.

## Coding Style

Use four-space indentation and `snake_case` for Python functions and variables. Use two-space indentation in JSON manifests. Give each skill a lowercase, hyphenated directory name that matches the `name` in its `SKILL.md` frontmatter. Write explicit user commands as `$devflow:<name>` for Codex and `/devflow:<name>` for Claude Code.

## Testing

Run `uv run --no-project --with pyyaml==6.0.3 python -m unittest discover -s tests -v`. Name test files `test_*.py` and methods `test_*`. Cover changed installation and skill behavior for each affected host.

For host changes, run `uv run --no-project --with pyyaml==6.0.3 python tests/codex_install.py --all` for Codex. For Claude Code, validate the repository root and `plugins/devflow-claude` with `claude plugin validate --strict`. See the [development guide](docs/development.md).

## Commits and Pull Requests

Use a short, change-focused subject with an established prefix, such as `feat: 支持通用外部评审` or `docs: 更新公开仓库安装说明`. In pull requests, describe the change, name the affected hosts, and list the checks run. Link the related issue when one exists.
