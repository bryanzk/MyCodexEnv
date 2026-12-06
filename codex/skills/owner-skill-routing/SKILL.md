---
name: owner-skill-routing
description: Use on the owner's machine when choosing a skill or sub-agent role for a stage of the delivery-harness-framework skill, whenever committee-review-loop reviews a plan, and when the owner asks in Chinese for an expert committee or a scoring loop ("专家委员会", "打分循环", "委员会评审"), which goes to committee-review-loop. Holds the owner's local routing, which takes precedence over the DHF skill map.
---

# Owner Skill Routing

Local routing for the owner's machine. The `delivery-harness-framework` skill
defines the stage gates and its `references/skill-map.md` lists generic
choices; this skill holds what is specific to this machine. Where the two
differ, this skill wins.

## Committee Requests In Chinese

When the owner asks for "专家委员会", "打分循环", "委员会评审", or to keep
improving an output until it reaches a numeric score, use
`committee-review-loop`. A one-off review is not a committee request.

## Plan Reviews

When `committee-review-loop` reviews a plan, read
`../committee-review-loop/references/plan-governor.md` (relative to this skill
directory) before the first committee round, and apply it: admit each finding
before it drives a revision, and run a simplification review when the same
unresolved category repeats for two rounds.

## Skills On This Machine

- The skill map's Codex and Claude Code columns apply as written. The owner's
  older skills that the map replaced (`planner`, `req-to-dev`,
  `review-swarm`, `codex-retrospective`, `frontend-design`, `critique`,
  `doc-updater`, `verification-loop`) are not routed to.
- Before asking the user to run a skill that the skill map marks "ask the user
  to run", read its installed `SKILL.md`: a copy on this machine without
  `disable-model-invocation: true` may be invoked directly.

## Subagent Role Routing

Main 先决定是否委派；关键词本身不触发 spawn，显式 skill role 优先，Product/Handoff 标签本身不路由。小型、串行、紧耦合任务由 main 完成。

- Read-only：Browser QA → `browser_qa`；Security/privacy → `security_privacy`；Release/runtime readback → `operations_release`；Architecture → `architect`；Exploration → `explorer`；Review/review-swarm → `reviewer`；Non-browser QA 无匹配 specialist → main。
- 授权 implementation：Python/data/API → `python_data`；Web/Cloudflare → `web_cloudflare`；Apple → `apple_platform`；Elixir/OTP → `elixir_orchestrator`；Product/content → `product_content`；无匹配 specialist 的授权 implementation → `worker`。
- 原始用户请求已授权 implementation，且 main 分配互不重叠的 exact repo-relative write_set 后，workspace-write agent 才可编辑该范围并运行 assigned focused gate。read-only agent 永不写入；writer 不得 commit、push、deploy、操作 remote/shared runtime 或写未分配路径。
- Debug explorer 只读定位后返回 main；main 保留授权判断、任务拆分、集成、remote/shared runtime mutation 与 fresh final verification。
