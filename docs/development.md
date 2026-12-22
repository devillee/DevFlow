# 开发与发布

## 仓库目录

| 目录 | 内容 |
|---|---|
| `upstream/` | pstack 和 cursor-team-kit 的固定快照，以及来源和文件指纹。 |
| `adapters/codex/` | Codex 插件清单、技能和资源白名单、宿主工具映射及覆盖文件。 |
| `plugins/devflow/` | 由构建生成的 Codex 安装包。 |
| `adapters/claude/` | Claude Code 插件清单、角色配置、子代理和宿主说明。 |
| `plugins/devflow-claude/` | 由构建生成的 Claude Code 安装包。 |
| `.agents/plugins/marketplace.json`、`.claude-plugin/marketplace.json` | 两个宿主各自的市场索引。 |
| `tools/`、`tests/` | 构建脚本和验证用例。 |
| `dist/` | 本地构建生成的 ZIP 和开发用市场目录。 |

[入口清单](../adapters/codex/entries.json)定义两个宿主共同打包的技能、Playbook 和附件。[绑定规则](../adapters/codex/bindings.json)约束基础文本替换及命中次数。Claude Code 的命令、前置字段、工作流绑定和代理定义由 [Claude Code 构建适配](../tools/claude.py)和 [Claude 适配目录](../adapters/claude/)管理。构建核对[上游锁定文件](../upstream/lock.json)，再为每个宿主生成市场目录和 ZIP。[构建脚本](../tools/build.py)

Codex 流程内部用动作和链接指向实际执行的技能或章节。[技能链接清单](../adapters/codex/skill-links.json)记录已核对的调用位置、目标和命中次数。用户输入框里的显式调用统一写 `$devflow:<name>`。

更新上游时，从选定的提交导入原始快照，更新锁定指纹，再审查技能、依赖和工作流的变化。[pstack 源码](https://github.com/cursor/plugins/tree/main/pstack)

## 本地开发

在仓库根目录使用 Python 3.9 或更新版本构建。构建生成 `dist/codex/`、`dist/claude/` 以及对应的独立插件 ZIP。

```sh
python3 tools/build.py
python3 tools/build.py --check
```

通过本地市场安装 Codex 版本。

```sh
codex plugin marketplace add "$PWD/dist/codex"
codex plugin add devflow@devflow-codex
```

Claude Code 可以直接加载构建目录，也可以用本地市场试装。

```sh
claude --plugin-dir "$PWD/dist/claude/plugins/devflow-claude"

claude plugin marketplace add "$PWD/dist/claude"
claude plugin install devflow@devflow-claude
```

运行 `python3 tools/build.py --sync-marketplace` 可同步仓库根目录的两个市场包。

## 测试

```sh
uv run --no-project --with pyyaml==6.0.3 python -m unittest discover -s tests -v
python3 tests/codex_install.py --all
claude plugin validate --strict "$PWD/dist/claude"
claude plugin validate --strict "$PWD/dist/claude/plugins/devflow-claude"
```

单元测试覆盖来源、双宿主打包、技能入口和工作树审计。Codex CLI 集成测试通过隔离配置和本地回环端点检查安装、显式调用及资源加载。Claude Code 本地安装后，使用 `claude plugin details devflow` 检查技能和子代理，再从会话调用 `/devflow:mode`、`/devflow:help` 或 `/devflow:setup`。[测试目录](../tests/)

## 发布

两个插件共用[插件版本号](../adapters/codex/plugin.json)。两个市场都从 GitHub 仓库的 `main` 分支读取。**Publish DevFlow plugins** 构建两个包，运行单元测试和 Claude Code CLI 严格校验，通过后把有变化的插件目录提交到 `main`。构建完成后可以用 `git pull --ff-only` 同步发布提交。[发布工作流](../.github/workflows/publish-plugins.yml)
