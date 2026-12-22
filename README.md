# devflow

devflow 是面向 Codex 的本地工程工作流插件，当前版本 0.3.4。插件从 [pstack 0.15.51 的独立快照](upstream/pstack/)生成，保留 18 份 Playbook 和 59 个技能入口，其中 35 个普通技能、24 条工程原则。两份代理角色、worker.md 和七个直接调用交付流程的 Playbook 保留原文。

[GitHub 移植对照](docs/github.md)　[适配清单](docs/adaptation.md)　[验证记录](docs/verification.md)　[待审批条件](docs/approvals.md)

## 本地交付与 Gerrit

默认在本地交付。原工作流决定何时准备本地提交，用户限定只读或不提交时照此执行。原来的 [Opening a PR](codex/overrides/opening-a-pr.md) 仍是内部步骤。插件不创建或跟进 GitHub、Origin PR，不自动合入。

**每次推送 Gerrit 都需要用户明确确认。** 送审前展示实际目的地、项目、目标分支与基线、按依赖排序的完整提交 SHA、Change-Id、已有评审的修订及验证缺口。“继续”“提交代码”和无人值守授权均不包含推送许可。目标、提交集合或远端修订变化后，重新展示并等待确认。

只向已确认的 `refs/for/<目标分支>` 送审一次。回读不明时报告待核验，不自动重推、发评、投票或 Submit。该约束由插件工作流执行，未安装全局 Git 钩子。

## 构建和安装

### 从 GitHub 安装

在 Codex 中选择 **Add plugin marketplace**，将 Source 设为 `devillee/DevFlow`，Git ref 设为 `main`。添加源后安装 `devflow`。私有仓库需要本机 Git 具备该仓库的读取权限。

也可以使用 Codex CLI。

```sh
codex plugin marketplace add devillee/DevFlow --ref main
codex plugin add devflow@devflow-local
```

Codex 启动时会检查 Git 源。需要立即更新时，运行 `codex plugin marketplace upgrade devflow-local`，再开启新会话。

### 本地构建和安装

构建需要 Python 3.9 或更新版本。安装需要支持本地插件市场的 Codex CLI。在项目根目录运行。

```sh
python3 tools/build.py
python3 tools/build.py --check
codex plugin marketplace add "$PWD/dist/codex"
codex plugin add devflow@devflow-local
codex plugin list --marketplace devflow-local
```

已注册相同市场目录时，构建后重新执行 `codex plugin add devflow@devflow-local` 即可更新。开启新会话后，使用以下入口。

| 入口 | 用途 |
|---|---|
| `$devflow:mode` | 描述目标、限制和可验证的结果，按原版工作流执行。 |
| `$devflow:help` | 根据问题找到技能、工作流和示例。 |
| `$devflow:setup` | 检查当前环境可用的模型和预算。确认后使用 `$CODEX_HOME/devflow-models.md`，默认位于 `~/.codex/`。 |
| `$devflow:architect`、`$devflow:interrogate`、`$devflow:tdd` | 直接调用单项技能。 |

```text
$devflow:mode 查清导入模块为什么漏掉最后一条记录。只做调查，不改代码。
$devflow:mode 复现最后一条记录丢失，修复后用同一输入验证。只保留本地修改。
```

只有 setup 允许隐式选择。插件没有添加启动钩子，不改全局 AGENTS.md，不注册第三方模型或后台任务。独立厂商、云主机或外部服务缺失时，按原版对应步骤说明限制，不能把未完成的检查当作通过。

Codex 技能列表用空格分隔英文名称和中文名称，例如 `Devflow:Mode 工程工作流`。显示名称和描述来自 [entries.json 的 interfaces](codex/entries.json)。

## 发布新版本

更新 [插件清单](codex/plugin.json) 的版本，在仓库根目录运行。

```sh
python3 tools/build.py --sync-marketplace
```

命令构建并校验 ZIP 和本地市场，再同步根目录的 `.agents/plugins/marketplace.json` 和 `plugins/devflow/`。将源码改动和这两处生成物一并提交到 `main` 后推送。需要修改插件内容时，编辑构建输入并重新运行此命令。

## 发行物

- `dist/devflow-codex-0.3.4.zip` 是独立的 Codex 插件。根目录只有 `plugin.json`、`skills/`、`assets/` 和 `LICENSE`。版本来自 [Codex 清单](codex/plugin.json)。
- `dist/codex/` 是供 CLI 安装的本地市场。实际插件在 `plugins/devflow/`，目录需保留供后续安装和更新使用。
- 若只拿到 ZIP 与[市场索引](codex/marketplace.json)，将索引放入市场目录的 `.agents/plugins/marketplace.json`，把 ZIP 的内容解压至该市场目录的 `plugins/devflow/`，再以该市场目录执行上面的安装命令。不要将 ZIP 路径直接传给 `codex plugin add`。

卸载插件可执行 `codex plugin remove devflow@devflow-local`。不再需要本地市场时使用 `codex plugin marketplace remove devflow-local`。

## 源码分工

| 位置 | 内容 |
|---|---|
| [upstream/pstack](upstream/pstack/) | 官方快照，原件不做平台修改。 |
| [upstream/lock.json](upstream/lock.json) | 上游提交、版本、Git 树和外部依赖的指纹。 |
| [upstream/cursor-team-kit](upstream/cursor-team-kit/) | 同一提交下的 deslop、control-cli、control-ui 及许可。运行时按路径读取。 |
| [codex](codex/) | 插件清单、图标、[技能、工作流和资源白名单](codex/entries.json)、[定点替换](codex/bindings.json)、[交付和审计覆盖文件](codex/overrides/)、[宿主映射](codex/adapter.md)和限定工作区的历史查询。 |
| [tools/build.py](tools/build.py) | 核对来源，按同一份文件清单生成本地市场与 ZIP。仅使用 `--check` 时在临时目录重建并核对现有发行物。 |
| [tools/guide.py](tools/guide.py) | 将 Help 的安装说明、示例和链接指向包内资源。 |
| [tests](tests/) | 快照、替换反例、打包、CLI 安装、显式调用、工具回读和会话隔离。 |

[白名单](codex/entries.json)固定了公开技能的来源、工作流和技能附件。[生成器](tools/build.py#L134)逐项加入清单、图标、合并许可、角色和运行工具。上游新增文件不会自动进入发行包。

不要在上游快照或安装缓存里开发。版本升级和复核步骤见[适配清单](docs/adaptation.md)。构建产物位于被忽略的 dist 目录，源码检出后可离线构建。

## 测试

```sh
uv run --no-project --with pyyaml python -m unittest discover -s tests -v
python3 tests/codex_install.py --all
```

CLI 集成测试使用隔离目录和本机回环端点，不使用用户账号调用模型。独立模型试跑和外部依赖边界分别记录在[验证记录](docs/verification.md)。

## 来源与许可

[Lauren Tan 的 pstack](https://github.com/cursor/plugins/tree/37a77f767cd0a409a746e00bff005f6a9166d218/pstack) 与 [Cursor 的 cursor-team-kit](https://github.com/cursor/plugins/tree/37a77f767cd0a409a746e00bff005f6a9166d218/cursor-team-kit) 均保留原有 MIT 许可。详见 [NOTICE](codex/NOTICE.md) 和 [OpenAI 插件包格式](https://developers.openai.com/plugins/build/plugins)。
