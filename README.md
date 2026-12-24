# DevFlow

DevFlow 是基于 pstack 的工程工作流插件，分别为 Codex 和 Claude Code 提供原生插件。用 `mode` 按任务选择调查、设计、实现、验证或交付流程，并用可检查的证据交付结果。各版本的 Playbook 以插件内的清单为准。[Codex Playbook](plugins/devflow-codex/skills/mode/instructions.md#playbooks) · [Claude Code Playbook](plugins/devflow-claude/skills/mode/instructions.md#playbooks)

## 安装与更新

### Codex

在 Codex 的 **Add plugin marketplace** 中填写 `https://github.com/devillee/DevFlow.git`，将 Git ref 设为 `main`，然后从 **DevFlow for Codex** 市场安装 `devflow`。

也可以使用 Codex CLI。

```sh
codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main
codex plugin add devflow@devflow-codex
```

安装后，在新会话中输入 `$devflow:help`。手动刷新市场时，运行 `codex plugin marketplace upgrade devflow-codex`，再开启新会话。[Codex 市场文档](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)

运行 `$devflow:setup 开启原生进度` 可开启 Codex 的步骤清单。设置对当前用户的所有项目生效，在新会话中加载。可用 `$devflow:setup 查看原生进度设置` 查询，或用 `$devflow:setup 关闭原生进度` 关闭。单独设置进度不会修改模型配置。

### Claude Code

从与 Codex 相同的 GitHub 仓库添加 `main` 分支上的市场，再安装 `devflow`。

```sh
claude plugin marketplace add 'devillee/DevFlow#main'
claude plugin install devflow@devflow-claude
```

在新会话中输入 `/devflow:help`。更新时运行 `claude plugin marketplace update devflow-claude` 和 `claude plugin update devflow@devflow-claude`，再开启新会话。[Claude Code 插件文档](https://code.claude.com/docs/en/plugins/install)

## 开始使用

| Codex | Claude Code | 用途 |
|---|---|---|
| `$devflow:mode` | `/devflow:mode` | 描述目标、约束和可验证的结果，启动相应工作流。 |
| `$devflow:help` | `/devflow:help` | 查找合适的技能、Playbook 和示例。 |
| `$devflow:setup` | `/devflow:setup` | 配置角色模型、推理预算和外部评审。Codex 还可设置原生进度，Claude Code 还可设置自动 mode。 |
| `$devflow:architect`、`$devflow:interrogate`、`$devflow:tdd` | `/devflow:architect`、`/devflow:interrogate`、`/devflow:tdd` | 直接调用单项技能。 |

插件的 `SessionStart` 钩子默认加载自动路由提示。Codex 可从 **Review hooks** 或 CLI 的 `/hooks` 信任钩子。钩子运行后，复杂排查、架构设计和跨文件变更可直接描述任务，简单问题直接处理。

Claude Code 可用 `/devflow:setup 关闭自动 mode` 或 `/devflow:setup 开启自动 mode`。在 Codex 中，将 `$CODEX_HOME/devflow-mode`（默认 `~/.codex/devflow-mode`）设为一行 `off` 可关闭自动路由，改回 `on` 可恢复。两个宿主各自保存设置，新会话生效。随时可用上表的命令手动进入。

```text
查清导入模块为什么漏掉最后一条记录。只做调查，不改代码。
$devflow:mode 复现最后一条记录丢失，修复后用同一输入验证。只保留本地修改。
```

默认在本地交付。每次向 Gerrit 送审前，先确认实际目标和待推送的完整提交集合。[交付规则](docs/delivery.md)

### Codex PR 工作流

通过 `$devflow:mode` 描述交付目标，选择对应的 Playbook。

| 示例 | 工作流 |
|---|---|
| `$devflow:mode 检查 PR #123 的评审和 CI 状态` | [Babysit](plugins/devflow-codex/skills/mode/playbooks/babysit.md) 可查询一次状态，也可持续跟进至可合并。 |
| `$devflow:mode 逐个验证并合并这组依赖 PR` | [Shipping](plugins/devflow-codex/skills/mode/playbooks/shipping.md) 按依赖顺序合并已独立验证的 PR。 |
| `$devflow:mode 用 autopilot 跟进这组 PR，验证通过后交还给我合并` | [Autopilot-stack](plugins/devflow-codex/skills/mode/playbooks/autopilot-stack.md) 在验证和 CI 通过后交接。[Autopilot-full](plugins/devflow-codex/skills/mode/playbooks/autopilot-full.md) 可在明确授权下继续合并。 |

### 外部评审

当宿主找不到符合要求的原生评审时，Arena、Eval、Show Me Your Work 和 No Prose 可以调用同一个 OpenAI 兼容网关。运行 `$devflow:setup 外部评审` 或 `/devflow:setup 外部评审`，填写 API 基础地址、凭据环境变量名，以及按优先级排列的模型 ID 和实际模型厂商。Setup 会先用合成输入验证调用。该功能需要 Python 3.9 或更新版本。

开启后，两个宿主从同一份用户配置读取连接，并按各自工作流的范围将候选材料或审计证据提交给该网关。换网关、轮换凭据或调整模型时，重新进入 setup 的外部评审选项即可。Arena 可记录评审缺席，Eval 的确定性检查优先，要求独立审计或盲评的工作流仍需获得有效的异厂商结果。[配置和调用约定](plugins/devflow-codex/skills/mode/references/external-review.md)

## 开发与发布

两个市场直接安装 `main` 分支上的原生插件目录。开发时直接修改对应宿主的源码。GitHub Actions 以只读权限运行单元测试，并严格校验 Claude Code 市场和插件。两个宿主的本地试装、验证和发版步骤见开发指南。[Codex 源码](plugins/devflow-codex/) · [Claude Code 源码](plugins/devflow-claude/) · [开发与发布指南](docs/development.md)

## 来源与许可

DevFlow 基于 Lauren Tan 的 pstack。插件收录的 pstack 和 cursor-team-kit 内容沿用各自的 MIT 许可。[上游锁定](upstream/lock.json) · [Codex 署名与许可](plugins/devflow-codex/LICENSE) · [Claude Code 署名与许可](plugins/devflow-claude/LICENSE) · [仓库许可](LICENSE)
