# DevFlow

DevFlow 是基于 pstack 的工程工作流插件，支持 Codex 和 Claude Code。两个版本共用 59 个技能入口和 18 份 Playbook，可根据任务选择调查、设计、实现或验证流程，并用可检查的证据交付结果。

## 安装与更新

### Codex

在 Codex 的 **Add plugin marketplace** 中填写 `https://github.com/devillee/DevFlow.git`，将 Git ref 设为 `main`，然后从 **DevFlow for Codex** 市场安装 `devflow`。

也可以使用 Codex CLI。

```sh
codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main
codex plugin add devflow@devflow-codex
```

Codex 启动时检查 Git 源。需要立即更新时，运行 `codex plugin marketplace upgrade devflow-codex`，再开启新会话。

### Claude Code

从与 Codex 相同的 GitHub 仓库添加 `main` 分支上的市场，再安装 `devflow`。

```sh
claude plugin marketplace add 'devillee/DevFlow#main'
claude plugin install devflow@devflow-claude
```

在新会话中输入 `/devflow:help`。更新时运行 `claude plugin marketplace update devflow-claude` 和 `claude plugin update devflow@devflow-claude`，再开启新会话。

从仓库根目录试用当前 checkout 时，运行 `claude --plugin-dir "$PWD/plugins/devflow-claude"` 即可在单次会话中加载插件。

## 开始使用

| Codex | Claude Code | 用途 |
|---|---|---|
| `$devflow:mode` | `/devflow:mode` | 描述目标、约束和可验证的结果，启动相应工作流。 |
| `$devflow:help` | `/devflow:help` | 查找合适的技能、Playbook 和示例。 |
| `$devflow:setup` | `/devflow:setup` | 设置自动进入 mode，或配置角色模型和推理预算。 |
| `$devflow:architect`、`$devflow:interrogate`、`$devflow:tdd` | `/devflow:architect`、`/devflow:interrogate`、`/devflow:tdd` | 直接调用单项技能。 |

自动进入 mode 默认开启。Codex 可从 **Review hooks** 或 CLI 的 `/hooks` 信任插件钩子。Claude Code 启用插件后会载入同一份路由提示。复杂排查、架构设计和跨文件变更可以直接描述任务，简单问题直接处理。

在任一宿主的 `setup` 中选择关闭自动 mode，之后的新会话即可使用上表的命令手动进入。再次运行 `setup` 可以重新打开，两个宿主分别保存设置。

```text
查清导入模块为什么漏掉最后一条记录。只做调查，不改代码。
$devflow:mode 复现最后一条记录丢失，修复后用同一输入验证。只保留本地修改。
```

默认在本地交付。每次向 Gerrit 送审前，先确认实际目标和待推送的完整提交集合。[交付规则](docs/delivery.md)

Claude Code 通过原生 Agent 运行子任务，使用当前环境可用的 Claude 模型。Arena 会记录跨厂商评审缺席，再继续比较候选方案。

## 开发与发布

宿主适配位于 `adapters/codex/` 和 `adapters/claude/`。源码推到 `main` 后，GitHub Actions 构建、校验并提交两个市场使用的插件包。[开发与发布指南](docs/development.md)

## 来源与许可

DevFlow 基于 Lauren Tan 的 pstack。打包的 pstack 和 cursor-team-kit 内容沿用各自的 MIT 许可。[上游锁定](upstream/lock.json) · [署名与来源](adapters/codex/NOTICE.md) · [许可](LICENSE)
