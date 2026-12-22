# pstack 的 Codex 移植对照

调研对象是公开仓库的生成器、适配文件和验证代码。没有安装或运行第三方插件、钩子或它们的更新脚本。链接固定在审阅时的提交，PR 状态按调研时所见记录。

## 上游可复用的分工

[已合入的 PR 637](https://github.com/cursor/plugins/pull/637) 为 Claude Code 实现了从同一份 pstack 生成发行目录的方式。[本次锁定提交的生成脚本](https://github.com/cursor/plugins/blob/37a77f767cd0a409a746e00bff005f6a9166d218/scripts/generate-pstack-harness-trees.mjs) 在需要时增加读取适配表的提示，另行核对相对链接和生成结果。源文件和产物分开，工作流只在上游定义一次。

| 来源 | 看过的实现 | devflow 的处理 |
|---|---|---|
| [PR 537，草稿](https://github.com/cursor/plugins/pull/537) | 解决发现、插件清单和隐式调用标记 | 逐个读取原始标记。入口注册成功不代表角色、工具和流程已执行。 |
| [PR 1143，未合入](https://github.com/cursor/plugins/pull/1143) | [原生 Codex 生成分支](https://github.com/alainkaiser/plugins/blob/c337366373ce1744070e307b72701c87dfe8317b/scripts/generate-pstack-harness-trees.mjs#L136-L165) 与[子代理、模型及历史处理](https://github.com/alainkaiser/plugins/blob/c337366373ce1744070e307b72701c87dfe8317b/pstack/docs/harness/codex.md) | 通过 Codex 提供的子代理工具传递角色和绝对路径。按工作区查询会话。没有把所有未配置型号一概替换成父模型。 |
| [上游问题 1176](https://github.com/cursor/plugins/issues/1176) | 提交者报告相同委派文字在不同宿主上可能被忽略或过度应用 | 属于外部报告。没有把提议的任务大小阈值引入 devflow。单独测试实际分工。 |

## 独立移植

| 仓库 | 可检查的证据 | 采用或排除的理由 |
|---|---|---|
| pattaraprach/pstack | [上游锁定](https://github.com/pattaraprach/pstack/blob/a1f4167a6b6aa5a20289e000df661fe220f7adf4/upstream/source.json)、[生成](https://github.com/pattaraprach/pstack/blob/a1f4167a6b6aa5a20289e000df661fe220f7adf4/tools/generate.mjs#L21-L36)、[逐文件验证](https://github.com/pattaraprach/pstack/blob/a1f4167a6b6aa5a20289e000df661fe220f7adf4/tools/validate.mjs#L28-L63)、[真实 CLI 配本机回环服务](https://github.com/pattaraprach/pstack/blob/a1f4167a6b6aa5a20289e000df661fe220f7adf4/tools/codex-smoke.mjs#L62-L97) | 对照项目的 pstack 子树与本版一致。借鉴源码和宿主层隔离、指纹校验、加载后二次读取。未引入[启动时强制路由](https://github.com/pattaraprach/pstack/blob/a1f4167a6b6aa5a20289e000df661fe220f7adf4/overlay/codex/hooks/session-start-context.md)，它会改变原版显式调用边界。 |
| mbokinala/pstack | [生成脚本](https://github.com/mbokinala/pstack/blob/5927f585bc802a822da276d335c9b6445084e2b4/scripts/build.mjs)与[补丁命中检查](https://github.com/mbokinala/pstack/blob/5927f585bc802a822da276d335c9b6445084e2b4/lib/convert.mjs#L19-L27) | 借鉴限制补丁目标和变动即报错。未照搬[改变授权描述的补丁](https://github.com/mbokinala/pstack/blob/5927f585bc802a822da276d335c9b6445084e2b4/adapters/patches.json)或附加技能。 |
| backnotprop/pstack | [生成调用策略的脚本](https://github.com/backnotprop/pstack/blob/b5041504c48fc9b357237d79e1fb6ebcbfe277ce/mirror-assets/codex-policy.py) | 从 Cursor 标记导出 Codex 的 YAML。未把其他项目中的技能总数和可见性当作本版依据。 |
| solimancifuentes/pstack-codex | [作用域与注册测试](https://github.com/solimancifuentes/pstack-codex/blob/215343691c26fc9369220eb693ac20df0981ccdd/source/tests/test_discovery.py)、[运行时角色约定](https://github.com/solimancifuentes/pstack-codex/blob/215343691c26fc9369220eb693ac20df0981ccdd/plugins/pstack-codex/runtime/codex.md) | 比较完整技能身份、缓存路径和启用状态。避免只数数量或把两个同名版本混在一起。 |
| Aqua-123/pstack-for-codex | [配置、代理和回退策略](https://github.com/Aqua-123/pstack-for-codex/blob/8d21ce03235e59f4cd3b7f3c5ea1bec11c16c96a/docs/codex-adaptation.md)、[宿主引用测试](https://github.com/Aqua-123/pstack-for-codex/blob/8d21ce03235e59f4cd3b7f3c5ea1bec11c16c96a/tests/codex-runtime-references.test.mjs) | 对照缺能力时的处理。未添加自动安装用户代理、会话钩子或把独立验证改为主会话自检的规则。 |
| ScriptedAlchemy/pstack-codex | [集成记录](https://github.com/ScriptedAlchemy/pstack-codex/blob/7f3b75256df824ca84a9b76b6bc202b967a221c2/INTEGRATION-TESTS.md)与[代理及运行时测试](https://github.com/ScriptedAlchemy/pstack-codex/blob/7f3b75256df824ca84a9b76b6bc202b967a221c2/tests/runtime/runtime.test.mjs) | 分开记录真实安装、合成用例和外部系统验证。没有新增其他维护流程或自动化。 |
| theomilll/pstack-codex | [移植校验](https://github.com/theomilll/pstack-codex/blob/270c71fa27e0f5128a073424e3e6fe3042606555/scripts/verify-port.sh#L34-L62) | 命名空间与数量检查值得保留。该版本把全套技能限制为显式调用，和本次锁定的 setup 例外不同。 |
| ericlitman/open-pstack | [按 Git 树做更新对照](https://github.com/ericlitman/open-pstack/blob/30383d5d8f5ed519fb80950d89485aaf4e782900/scripts/upstream-audit.py)、[额外的多供应商运行器](https://github.com/ericlitman/open-pstack/tree/30383d5d8f5ed519fb80950d89485aaf4e782900/plugins/pstack/skills/poteto-mode/scripts/runner) | 使用上游树作为输入。额外模型供应商、访问权限和外部运行器都没有打包。 |

选型的关键差异在于验证对象。原始树校验回答“依据哪一版”，生成差异检查回答“哪些内容被改了”，安装和任务实验回答“Codex 收到并执行了什么”。这三项各有独立证据。
