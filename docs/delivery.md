# 本地交付与 Gerrit

DevFlow 依照任务范围和各 Playbook 的验证步骤准备本地交付。是否创建本地提交由任务约束和工作流决定。

Gerrit 送审前，DevFlow 展示实际远端和项目、目标分支与基线、按依赖排序的完整提交 SHA、Change-Id、已有评审修订及验证缺口。用户确认这次目标和提交集合后，才向对应的 `refs/for/<目标分支>` 推送一次。目标、提交集合或远端修订变化后，重新核对并等待确认。[Codex 送审工作流](../plugins/devflow-codex/skills/mode/playbooks/opening-a-pr.md) · [Claude Code 送审工作流](../plugins/devflow-claude/skills/mode/references/local-delivery.md)

推送后核对评审及其 patch set 对应的提交 SHA，报告确认的评审链接和待核验的结果。
