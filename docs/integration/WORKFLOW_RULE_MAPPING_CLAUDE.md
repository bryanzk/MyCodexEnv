# Claude 规则映射（上游 -> 本地）

## 基线
- 上游仓库：`runesleo/claude-code-workflow`
- 锁定提交：`7bcf8d2b60b7c8cd6f06803d87441bf0c2c9f5ed`
- 本地镜像：`vendor/claude-code-workflow/`

## 冲突优先级
1. 本地 ALWAYS 安全/验证规则
2. 上游 workflow 规则
3. 效率优化规则

## 规则映射

| 上游文件 | 本地落点 | 状态 | 说明 |
|---|---|---|---|
| `rules/behaviors.md` | 无 | 弃用 | 见「弃用/替代说明」 |
| `rules/skill-triggers.md` | 无 | 弃用 | 见「弃用/替代说明」 |
| `docs/task-routing.md` | 无 | 弃用 | 见「弃用/替代说明」 |
| `docs/agents.md` | 无 | 弃用 | 见「弃用/替代说明」 |
| `docs/content-safety.md` | 无 | 弃用 | 见「弃用/替代说明」 |

## 技能映射

| 上游技能 | 本地落点 | 状态 | 说明 |
|---|---|---|---|
| `systematic-debugging` | 无 | 弃用 | 见「弃用/替代说明」 |
| `verification-before-completion` | 无 | 弃用 | 见「弃用/替代说明」 |
| `experience-evolution` | 无 | 弃用 | 见「弃用/替代说明」 |

## 弃用/替代说明
- Claude 侧弃用原有的写回规则、文件规划技能和会话收尾技能：全局 `~/.claude/CLAUDE.md` 已覆盖计划与交接方式，热数据写回不再使用。
- Claude 侧弃用 `rules/behaviors.md` 和 `rules/skill-triggers.md`：Claude Code 会话不读取 `~/.claude/workflow/rules/`；完成前验证的四项证据、检查清单和 skill 安全扫描由 `claude/CLAUDE_INTEGRATION_BLOCK.md` 写明。
- Claude 侧弃用三个 workflow 技能、`agents/`、`commands/`、健康检查脚本，以及除 `verification-checklist.md` 外的 `docs/`：它们不在 Claude Code 的加载路径里，会话记录里没有为排查或交付读取它们的记录。测试次数和排查方式由全局 `~/.claude/CLAUDE.md` 规定。
- `claude/workflow/` 只保留托管段写到的文件；`test_sync_claude_injects_integration_block` 守住两边一致。
