# devflow 0.3.1 需要保留的执行边界

本版沿用 0.3.0 已批准的[PR 流程与 Cursor 专属服务裁剪范围](adaptation.md)，采用[本地交付与确认后送审](../codex/overrides/opening-a-pr.md)。这项批准仅适用于插件设计。**每次实际推送 Gerrit 仍需用户明确确认本次目标和提交集合。** 没有授权本插件自动合入、远端跟进、发评或投票。

其他条件保持原要求。缺少原条件且没有上游明示回退时，受影响的步骤保留为未完成。其他互不依赖的工作可以继续。

| 编号 | pstack 原要求与出处 | 当前 Codex 环境的限制与影响 | 后续可审批方案 |
|---|---|---|---|
| 01 模型与裁判 | [模型角色和席位](../upstream/pstack/skills/setup-pstack/SKILL.md#L38)、[决策记录复核](../upstream/pstack/skills/show-me-your-work/SKILL.md#L65)、[消融评测](../upstream/pstack/skills/no-prose/SKILL.md#L39) | 当前可委派模型均属 OpenAI，原例中的 Claude、Gemini 不可选。可按上游授权使用实际可选的角色设置。两个 GPT 型号不能满足不同厂商复核。日志可写，异厂商复核仍欠缺。 | 保留原要求，另行接入经批准的独立厂商。若要接受同厂商替代，需要明确列出放宽的技能和条件。 |
| 02 独立云端 | [Swarm](../upstream/pstack/skills/swarm/SKILL.md#L24) | 本地子代理共享文件系统。工作树能隔离文件，不能证明独立云主机、进程或凭据隔离。已排除的 Shipping 和 Autopilot 不再接受任务。 | 接入满足原要求的远端环境，或另批特定流程允许不同的隔离标准。 |
| 03 只读权限 | [How](../upstream/pstack/skills/how/SKILL.md#L13)、[Arena 裁判](../upstream/pstack/skills/arena/SKILL.md#L28) | [Codex 的子代理继承父权限](https://learn.chatgpt.com/docs/agent-configuration/subagents)。只读任务说明和事后检查不能构成独立只读沙箱。父会话可写时不能声称技术上禁止写入。 | 使用已隔离的只读会话，或明确批准哪些场景可以接受指令约束加事后检查。 |
| 04 持续运行 | [Autonomous run](../upstream/pstack/skills/poteto-mode/playbooks/autonomous-run.md#L5) | 当前插件未注册后台服务。持续目标无法单独保证定时或事件唤醒。没有相应执行机制时，不能承诺离线持续运行。 | 为具体任务授权可用的监听或调度机制。若允许放宽唤醒频率或改为手动接续，需要另行决定。 |
| 05 历史与工作树 | [Eval 的轨迹核对](../upstream/pstack/skills/poteto-mode/playbooks/eval.md#L22)、[工作树清理](../upstream/pstack/skills/poteto-mode/playbooks/worktree-cleanup.md#L3) | 辅助脚本能按确切目录读取已索引的历史。索引可能缺少临时会话、其他目录引用和置顶状态。[生成的审计脚本](../codex/overrides/worktree-audit.sh)只查 Git 状态，不读取 Cursor 目录。历史缺失时不能证明盲测无污染，活跃、置顶、合入或本地变更不明确时保留工作树。 | 在授权的范围内提供缺失轨迹和置顶记录，或保留这些项未验证。若要在证据不全时放行，需要单独审批。 |
| 06 专属服务 | [make-bot-ui](../upstream/pstack/skills/make-bot-ui/SKILL.md#L13)、[Benny](../upstream/pstack/automations/benny/README.md)、[Babysit](../upstream/pstack/skills/poteto-mode/playbooks/babysit.md#L9) | 发行包已排除专属服务和 PR 自动化。Benny 原本就未打包。读取现有评审记录不会启动服务。 | 若需恢复，另批服务接入及其数据、账号与权限范围。 |
| 07 发布和对外写入 | [本版交付指引](../codex/overrides/opening-a-pr.md)、[Pause safely](../upstream/pstack/skills/poteto-mode/playbooks/pause-safely.md#L7) | 本地提交和推送分别授权。委派任务把确认交还协调会话。未经确认、目标或修订有变、范围存疑均暂停推送。暂停流程的 WIP 提交不进入送审。 | 由用户确认具体目的地和最终提交范围。该确认仅适用于本次送审，不包含重试、发评、投票或 Submit。此限制由工作流指令执行，不拦截插件外的 Git 命令。 |
| 08 持续模式与路径触发 | [主入口用法](../upstream/pstack/README.md)、[TypeScript 原路径声明](../upstream/pstack/skills/typescript-best-practices/SKILL.md#L4) | Codex 插件没有沿用 Cursor 的常驻模式快捷键或强制按 paths 匹配。TypeScript 适用范围保留，显式调用策略保留。已进入会话不等于新任务会自动加载。 | 保持显式入口。如果要加入启动钩子或新的自动触发规则，须另批触发范围。 |

## 不需要另行放宽的原版分支

- [Arena 第 C 阶段](../upstream/pstack/skills/arena/SKILL.md#L28)在原文指定的回退条件下允许跳过裁判并披露。这个例外只适用于相应步骤。
- [Eval 第 5 步](../upstream/pstack/skills/poteto-mode/playbooks/eval.md#L21)允许确定性检查足以决定结果时省去主观裁判。仍需核对真实轨迹。
- [Interrogate](../upstream/pstack/skills/interrogate/SKILL.md#L20)原本就略过 Arena 的裁判、选优和综合，主会话逐项复验。没有增加额外评审。
- [Setup](../upstream/pstack/skills/setup-pstack/SKILL.md#L40)本身支持用户选择模型、面板席位与继承别名。配置选择不能把同厂商包装为跨厂商验证。
