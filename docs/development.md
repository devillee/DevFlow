# 开发与发布

## 仓库目录

| 路径 | 用途 |
|---|---|
| `plugins/devflow-codex/` | Codex 插件源码，从根目录的 `plugin.json` 加载。 |
| `plugins/devflow-claude/` | Claude Code 插件源码，从 `.claude-plugin/plugin.json` 加载。 |
| `.agents/plugins/marketplace.json` | Codex 市场，指向 `./plugins/devflow-codex`。 |
| `.claude-plugin/marketplace.json` | Claude Code 市场，指向 `./plugins/devflow-claude`。 |
| `upstream/` | pstack 和 cursor-team-kit 固定快照，用于查阅、署名和变更追溯。 |
| `tests/` | 直接检查两个原生插件和市场入口。 |

直接修改对应宿主的插件目录。技能、Playbook、钩子、脚本和附件随该目录一起安装。跨宿主的工作流变更需要检查双方的入口、宿主语法和本地资源链接。显式技能调用分别写作 `$devflow:<name>` 和 `/devflow:<name>`。

Codex 以 `upstream/pstack` 为参考。Claude Code 以 `upstream/lock.json` 中 `pstackClaudeCode` 锁定的上游原生目录为基线。Claude Code 保留与 Codex 对应的 Playbook 和运行资源，其余工作流内容沿用上游实现。同步时更新对应的锁定指纹，并复核 DevFlow 命名、市场入口和本地交付及 Gerrit 规则。[上游锁定](../upstream/lock.json) · [pstack 源码](https://github.com/cursor/plugins/tree/main/pstack)

## 本地试装

从仓库根目录添加本地 Codex 市场并安装。

```sh
codex plugin marketplace add "$PWD"
codex plugin add devflow@devflow-codex
```

Claude Code 支持单次会话加载，也支持从本地市场安装。

```sh
claude --plugin-dir "$PWD/plugins/devflow-claude"

claude plugin marketplace add "$PWD"
claude plugin install devflow@devflow-claude
```

## 测试

```sh
uv run --no-project --with pyyaml==6.0.3 python -m unittest discover -s tests -v
uv run --no-project --with pyyaml==6.0.3 python tests/codex_install.py --all
claude plugin validate --strict "$PWD"
claude plugin validate --strict "$PWD/plugins/devflow-claude"
```

单元测试检查市场入口、技能与资源链接、工作流约束、工作树审计和外部评审接口。Codex CLI 集成测试在隔离配置中从仓库市场安装插件，以本地回环端点验证技能发现、显式调用和资源加载。Claude Code 安装后可用 `claude plugin details devflow` 检查技能和子代理，再在新会话调用 `/devflow:help`。[测试目录](../tests/)

## 发布

两个市场都读取 GitHub 仓库的 `main` 分支。Codex 版按 DevFlow 版本发布。Claude Code 的两个插件清单跟随锁定的上游版本。`main` 上的插件目录即为市场安装内容，**Validate DevFlow plugins** 以只读权限运行单元测试和 Claude Code 严格校验。[Codex 清单](../plugins/devflow-codex/plugin.json) · [Claude Code 清单](../plugins/devflow-claude/.claude-plugin/plugin.json) · [验证工作流](../.github/workflows/validate-plugins.yml)
