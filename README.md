# DevFlow

DevFlow 是基于 pstack 的 Codex 工程工作流插件，提供 59 个技能入口和 18 份 Playbook。它可以根据任务选择调查、设计、实现或验证流程，并用可检查的证据交付结果。

## 安装与更新

在 Codex 的 **Add plugin marketplace** 中填写 `https://github.com/devillee/DevFlow.git`，将 Git ref 设为 `main`，然后从 **DevFlow for Codex** 市场安装 `devflow`。私有仓库需要本机 Git 具备读取权限。

也可以使用 Codex CLI。

```sh
codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main
codex plugin add devflow@devflow-codex
```

Codex 启动时检查 Git 源。需要立即更新时，运行 `codex plugin marketplace upgrade devflow-codex`，再开启新会话。

## 开始使用

| 入口 | 用途 |
|---|---|
| `$devflow:mode` | 描述目标、约束和可验证的结果，启动相应工作流。 |
| `$devflow:help` | 查找合适的技能、Playbook 和示例。 |
| `$devflow:setup` | 查看可用模型和预算，确认后配置各角色使用的模型。 |
| `$devflow:architect`、`$devflow:interrogate`、`$devflow:tdd` | 直接调用单项技能。 |

```text
$devflow:mode 查清导入模块为什么漏掉最后一条记录。只做调查，不改代码。
$devflow:mode 复现最后一条记录丢失，修复后用同一输入验证。只保留本地修改。
```

默认在本地交付。每次向 Gerrit 送审前，先确认实际目标和待推送的完整提交集合。[交付规则](docs/delivery.md)

## 开发与发布

宿主适配位于 `adapters/codex/`，可安装的插件位于 `plugins/devflow/`。源码推到 `main` 后，GitHub Actions 构建、校验并提交更新后的插件包。[开发与发布指南](docs/development.md)

## 来源与许可

DevFlow 基于 Lauren Tan 的 pstack。打包的 pstack 和 cursor-team-kit 内容沿用各自的 MIT 许可。[上游锁定](upstream/lock.json) · [署名与来源](adapters/codex/NOTICE.md) · [许可](LICENSE)
