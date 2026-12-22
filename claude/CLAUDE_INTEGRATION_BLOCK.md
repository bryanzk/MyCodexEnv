<!-- ccwf:integration:start -->
## Claude-Code-Workflow Integration (Managed by MyCodexEnv)

### P0 门禁（Verification Gate）
- 任何完成声明前必须提供验证证据：
  - `command`
  - `exit_code`
  - `key_output`
  - `timestamp`
- 无证据不得宣称“已完成/已修复/已通过”。
- 项目类型检查清单：`~/.claude/workflow/docs/verification-checklist.md`

### Skill 安全扫描（引入第三方 skill/MCP 前）
- `~/.claude/workflow/scripts/scan_skill_security.sh <path>`
<!-- ccwf:integration:end -->
