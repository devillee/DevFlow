# devflow 0.3.1 的 Codex 适配清单

[原版目录](../upstream/pstack/)只存上游。Git 树 `defc4895e1ba72b7192d051a9560ee9d0c6ad363` 对应 [cursor/plugins 固定提交](https://github.com/cursor/plugins/tree/37a77f767cd0a409a746e00bff005f6a9166d218/pstack)。快照含隐藏文件在内共 643 个文件，连同路径、内容与执行位一起验证。插件运行目录单独生成。

## 可以直接复核的内容

| 内容 | 变化 | 验证依据 |
|---|---|---|
| [22 份工作流](../upstream/pstack/skills/poteto-mode/playbooks/) | 发行目录 `skills/mode/playbooks/` 保留 18 份。15 份逐字节一致，2 份定点替换，1 份换用已批准的交付流程。 | [逐文件比对](../tests/test_package.py#L102) |
| [原代理](../upstream/pstack/agents/)和 [worker.md](../upstream/pstack/skills/poteto-mode/worker.md) | 保留 poteto-agent 与 comment-sicko 的原始角色名及全文。分工、委派首行和职责不改。 | 逐字节对照，CLI 实际读取角色与委派文件。 |
| 24 条原则 | 24 份正文原样保留。类型系统原则另有一行定位适配表的提示。 | 回取正文后与源文件比对。 |
| 59 个技能 | 还原 4 个拆分文件并去掉 YAML 和适配引导后，46 份正文相同。12 份仅有声明过的字面替换，另 1 份是安装和使用帮助。 | [反向核对](../tests/test_package.py#L102)把替换还原到源文，帮助单独核对路由表、引用和章节。 |
| 运行脚本 | 工作树审计换为 Git 检查，排除 PR 监控。日志助手和状态图可执行代码沿用原版。测试数据、测试代码与机器相关快照只留在源树。 | [脚本和执行位](../tests/test_integrity.py#L131)及[运行结果](verification.md)。 |

## 0.3.1 运行时白名单

[入口清单](../codex/entries.json)逐项列出 59 个技能、18 个 Playbook 和原样保留的技能附件。[生成器](../tools/build.py#L134)仅补充指名的工具、适配、许可与按规则生成的文件。本地市场与 ZIP 使用同一份内容和执行位清单。更新来源指纹不授予新增文件打包权限。

| 0.3.0 位置 | 0.3.1 处理 |
|---|---|
| `plugin.json`、`assets/devflow.svg`、`skills/` | 保留原入口、图标和全部工作流。清单版本升为 0.3.1。 |
| `LICENSE`、`NOTICE.md`、`cursor-team-kit/LICENSE` | 将来源说明和两份许可全文合并为根目录 `LICENSE`。 |
| `docs/harness/codex.md` | 移到 `skills/mode/references/codex.md`。只更新目录层级、依赖位置与交付链接。26 个入口同步引用新路径。 |
| `agents/*.md`、`cursor-team-kit/skills/*/SKILL.md` | 两个角色移至 `skills/mode/references/roles/`。deslop、control-cli、control-ui 供技能从 `skills/mode/references/` 下按名读取。五份内容均保持原样。 |
| `codex/history.py`、`codex/upstream.lock.json` | 历史查询脚本原样移到 `skills/mode/scripts/history.py`。锁文件只留在源码，构建继续核对原始 Git 树和依赖指纹。 |
| 根目录 README 和 `docs/guide/` | 不打包安装文档和 11 份教程。Help 内提供安装指引，改用随包的 setup、mode、工作流与两个示例文件。验证技能实际读取的功能地图样例仍有自己的 README。 |
| `skills/statechart/scripts/` | 只保留启动器、49 份 TypeScript、Lean 提取器与声明 ES 模块的最小 package.json。去掉 tsconfig、测试命令和开发依赖。 |

ZIP 从 228 个文件减为 212 个。18 份 Playbook、worker.md 与 0.3.0 逐字节一致。Gerrit 确认、范围复核和禁止自动重试的规则保持不变。

## 0.3.0 已批准的交付差异

0.3.0 相对 0.2.0 的 ZIP，207 个文件保持原内容和执行位，21 个文件更新，17 个文件排除，没有新增路径。下列调整只进入生成物。完整来源仍可从 [上游目录](../upstream/)复核。

| 位置 | 生成规则 |
|---|---|
| [Opening a PR](../codex/overrides/opening-a-pr.md) | 保留内部路径。bug-fix、feature、refactoring、perf-issue、hillclimb、visual-parity、authoring-a-skill 七个直接调用者原文不动。沿用各调用者的本地提交和验证顺序，按用户限制交付，避免重复提交。 |
| Gerrit 送审 | 默认停在本地。只有用户明确确认本次目的地和完整提交集合后才可发送。复核目标、基线、依赖和已有评审修订，变化后重新确认。只送往 `refs/for/<目标分支>`，不自动重试、发评或合入。未增加公开技能、推送程序或全局钩子。 |
| 三个原本直接要求发 PR 的位置 | automate-me 按原反馈流程处理，Git 目录进入统一交付，非 Git 个人目录留在本地。maintain-verification-skill 仅 changed 回读变更后整体交付一次。autonomous-run 原文第 9 行的额外修复单独保留，交接时单列，不自动随主任务送审。 |
| [宿主映射](../codex/adapter.md) | 计划中的 PR 编号表示变更单元。只读证据取自指定差异、提交与可核验的评审，why 单独调用也读取映射。报告格式用于本地摘要。保留调查、暂停及反思的限制和 worker 的条件性格式要求。deslop 和 no-comments 使用本次确认的比较基线。 |
| [当前发行清单](../codex/entries.json) | 排除 babysit、shipping、autopilot-full、autopilot-stack，make-bot-ui 入口和策略，7 个 watch-pr 文件，mode 专用的 bootstrap.ts、package.json、bun.lock 及 bugbot-triage.md。主入口、帮助与指南同步移除路由和失效链接。 |
| [工作树审计](../codex/overrides/worktree-audit.sh) | worktree-cleanup 第 3、5、8 行调整审计、占用核对和清理范围。保留 Git 祖先、未提交状态和远端跟踪检查。移除 PR 查询、Cursor 历史和缓存依赖。远端基线刷新失败标记为未知。已合入且干净也需核对活跃与置顶会话。见[隔离工作树测试](../tests/test_worktree_audit.py)。 |

## 为什么需要这些改动

| 适配点 | 原始依据 | Codex 处理和必要性 | 测试 |
|---|---|---|---|
| 插件和入口 | [plugin.json](../upstream/pstack/plugin.json)、[入口](../upstream/pstack/skills/poteto-mode/SKILL.md) | [发行清单](../codex/plugin.json)定义 devflow 品牌、图标、初始设置入口与示例。Codex 给技能加插件名前缀。只有 poteto-mode、poteto-help、setup-pstack 的公开名称映射为 mode、help、setup。 | 实际市场安装、核对 59 个身份路径及逐项显式调用。 |
| 触发标记 | 原 SKILL.md 的 disable-model-invocation | 58 个 true 分别生成 `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false`。setup 保留缺省。Codex 的格式校验不接受原专用头字段。 | [源标记对照](../tests/test_integrity.py#L131)，无显式调用时仅列出 setup。 |
| 宿主说明 | [原版的 Claude Code 映射方式](../upstream/pstack/docs/harness/claude-code.md) | [入口清单](../codex/entries.json)中 26 项直接使用宿主工具、工具名或需跨技能定位，按上下文读取同一张[映射表](../codex/adapter.md)。其余 33 项不插入该提示。 | 入口文件、有效相对路径、选择性可见性和读取回传测试。 |
| 长入口 | mode、help、setup、statechart | 本机 Codex CLI 在约 8,000 字节处截断长插件入口。保留短 SKILL.md，将完整正文移至同目录 instructions.md。保持相对路径基准。 | [CLI 回环检查](../tests/codex_install.py#L285)核对入口及后续工具输出中的全文。 |
| 工具、交接 | [主入口第 19–29、86–100 行](../upstream/pstack/skills/poteto-mode/SKILL.md#L19) | Task、询问、待办、文件附件和子代理角色按会话实际工具调用。保留原版的主动调查、委派、复验与独立性要求。 | 缺陷案例、帮助与只读场景。缺口见[待审批项](approvals.md)。 |
| 角色预算 | [setup 第 3–6 步](../upstream/pstack/skills/setup-pstack/SKILL.md#L30) | Codex 通过角色文件按需读取，模型与推理档位分开传递。保留默认角色矩阵、预算梯度、缺席处理和确认步骤。没有默认改成固定 GPT 型号。 | medium 预算预览。未替用户选模型或写文件。 |
| 会话 | [Recall](../upstream/pstack/skills/recall/SKILL.md#L15)、[Eval](../upstream/pstack/skills/poteto-mode/playbooks/eval.md#L22) | [history.py](../codex/history.py)通过 [App Server](https://learn.chatgpt.com/docs/app-server) 按确切工作目录查询，先列元数据再读取选定 ID 的回合。用于替代 Cursor 特有历史路径。 | 两个目录的本地真实会话正反对照，另测分页、子任务与归档参数。 |
| 三个外部技能 | [原始依赖](../upstream/pstack/README.md#not-shipped-here) | 直接收录相同提交的 deslop、control-cli、control-ui 和原许可，按路径引用，不增加顶层入口。 | 逐个比对 Git blob、包内内容与发现清单。 |
| 使用帮助 | [poteto-help](../upstream/pstack/skills/poteto-help/SKILL.md)、[教程](../upstream/pstack/docs/guide/) | [guide.py](../tools/guide.py)专门处理安装、示例、命令命名空间、路径和常驻模式说明。移除其他宿主的安装步骤、Cursor 项目介绍与带旧品牌的配图。当前只生成 Help 与任务示例。 | 帮助中的目标清单、章节和本地引用，独立帮助场景。 |
| 打包 | 原版还包括原宿主标识、Benny 和开发用测试语料 | Codex ZIP 含运行时所需的插件组件，市场索引单独放在插件目录外。Benny 本来就不注册为斜杠技能。 | 校验 212 个包内文件、执行位、重复生成以及篡改反例。 |

## 12 份技能与 2 份 Playbook 的字面替换

两份 Playbook 的修改见 0.3.0 交付差异。下表行号均指 [upstream/pstack/skills](../upstream/pstack/skills/) 下对应原始 SKILL.md。可直接查看 [33 条替换记录](../codex/bindings.json)的原值、目标值及每个文件的预期次数。共 61 处匹配，缺失或额外命中会中止构建。这里不统计完整覆盖文件、帮助、元数据、读取提示和长入口拆分。

| 原始技能 | 原文行 | 变化及必要性 |
|---|---|---|
| poteto-mode | 9、27、86、88、96、110 | 主标题、入口与设置命令使用 devflow 名称，模型规则指向 Codex 配置文件。更新交付入口及工作流清单。 |
| setup-pstack | 6、8、18、48、51–55、76、80 | 修改品牌和文件位置，移除 Cursor 专用 alwaysApply 及其 YAML，两个验证技能的推荐命令改为插件调用。 |
| arena | 17、28 | 参赛模型与交叉裁判从同一 Codex 角色文件读取。 |
| swarm | 22 | 工作代理从同一 Codex 角色文件读取。 |
| automate-me | 17、69、73、83 | 项目及用户技能目录切换为 .agents/skills，生成时写 Codex 的显式调用策略。按目标目录交付。 |
| create-verification-skill | 9、25、36、44 | 生成的入口与功能地图写入 Codex 能发现的目录，更新维护命令。 |
| maintain-verification-skill | 9、16、25、35、37 | 查找新目录，更新缺失时的创建命令。仅交付核实的纠正，排除产品代码。 |
| recall | 21、29 | 用 Git 及只读评审信息核对状态，标注 Change 编号，移除 gh 依赖。 |
| create-formal-verification-skill | 35、43 | 使用实际可调用的状态图与维护命令，保留指向同级文件的链接。 |
| maintain-formal-verification-skill | 9、28 | 更新缺失时的创建命令。 |
| no-prose | 15、30 | 调整待审技能目录和指向 Eval 的相对链接。 |
| reflect | 17 | 在原有审批后写入 Codex 的项目或用户技能目录，仍不直接编辑安装缓存。 |

## 上游更新

1. 选择官方提交，只替换 `upstream/pstack/` 的完整快照，包含隐藏文件和执行位。核对该提交的 `pstack` 子树 SHA，检查同版本外部依赖，再更新 [lock.json](../upstream/lock.json)。不要用一份已经编辑过的本地目录重新定义官方指纹。
2. 检查上游的目录、元数据、角色、工具和条件变化。只在 `codex/` 与 `tools/` 更新宿主对应关系。审查新增依赖并逐项更新白名单，核对实际入口、引用和测试依据。
3. 构建后按[验证记录](verification.md)复核。原条件在当前宿主无法实现时记录待审批项，不在构建器中修改工作流来绕过它。
