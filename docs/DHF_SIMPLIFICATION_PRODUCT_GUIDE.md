# DHF 档位使用指南

这份指南讲三件事：DHF 的三个档位是什么，谁来设定，提问前的 hook 做什么。

2026 年 7 月的版本让 hook 按提示词里的词自动选档位。那个做法已经停用：提示词里的文字不全是 owner 写的，粘贴进来的日志、网页和别的 agent 的输出都在里面。现在档位只由 owner 设定。旧版的设计记录留在 `docs/plans/2026-07-12-dhf-simplification-implementation-contract.md`。

## 三个档位

| 档位 | 守卫做什么 | 什么时候用 |
| --- | --- | --- |
| `light` | 拦截改控制面文件和读凭据文件。这两项在每个档位都生效 | 默认。日常问答、本地开发 |
| `standard` | 目前和 `light` 相同 | 预留 |
| `governed` | 另外加三项：没有声明允许写的阶段时，文件工具的写和删会被拦；文件工具只能写这个仓库、临时目录和 owner 在范围文件里加的目录；认不出的写类调用一律拦截。shell 命令不按阶段检查；这个档位下守卫检查命令文本里有没有受保护的路径 | 发布、改数据、多个 agent 同时写这类有风险的工作 |

无论哪个档位，完成结果都保留四项：交付结果、范围与约束、验证凭证、剩余风险或下一步。涉及实现、修复、文档或配置变更时，验证凭证必须是本次执行产生的 `command`、`exit_code`、`key_output` 和 `timestamp`。

## 谁设定档位

只有 owner。在那个仓库的目录里运行：

```bash
codex-task profile governed --reason RELEASE
```

- 记录按仓库保存，默认 8 小时到期，`--ttl` 可以改，最长 24 小时。到期后档位回到 `light`。
- 记录读不出时按 `governed` 处理：损坏的记录不能让档位变低。
- 查看当前档位和阶段：`codex-task status`。

`governed` 档下，写文件之前还要声明阶段：

```bash
codex-task declare development --reason FEATURE
```

这条命令只由你在终端运行；会话里的 agent 运行它会被守卫拦下。阶段只认你在终端最后一次 `declare` 或 `revoke`；会话消息里写的 `任务模式: development` 不算。

agent 不设定档位，提示词里的词也不改变档位。守卫按命令的文字拦截会话里运行的 `codex-task profile`、`declare`、`revoke`。这条规则只留审计痕迹，不是硬边界：把命令写进脚本文件再运行，守卫看不到。

看当前档位和它什么时候到期：

```bash
codex-task status
```

新会话开始时，交给模型的文字里也有一行档位，例如 `- profile=governed [owner record, 2026-12-02T08:30:00-05:00, expires 2026-12-02T16:30:00-05:00]`。这一行不显示在你的屏幕上（2026-12-02 一次交互式会话的观察）。要看当前档位，运行上面的 `codex-task status`。

## 提问前的 hook 做什么

`codex/hooks/dhf_preprompt.py` 开着的时候，在每次提问前运行（参考机器上它关着，见下一节）。它读 owner 设定的档位和阶段，用固定的句子告诉模型。它读的是守卫读的同一份记录。

| 当前状态 | hook 加什么 |
| --- | --- |
| `light` | 什么都不加 |
| `standard` | 一句：档位是 `standard`，守卫的规则与 `light` 相同 |
| `governed`，没有声明阶段 | 档位、阶段为空的原因、守卫会拦文件工具的写和删、owner 怎样声明阶段 |
| `governed`，阶段允许写 | 档位、阶段；策略文件里写了这个阶段的最低验证要求时，一并说明 |
| `governed`，阶段不允许写 | 档位、阶段、守卫会拦文件工具的写和删 |
| `governed`，阶段策略或范围文件读不出，或策略里没有阶段 | 档位、是哪个文件、守卫会拦文件工具的写和删 |
| 档位记录读不出 | 说明记录读不出，按最严格的档位处理 |

每段都以一句结尾：这段文字只是说明，不授予任何权限。

它不做的事：

- 不读提示词的文本。「no dhf」「使用 DHF」这类词不再有作用。
- 不选、不升、不改档位。
- 不拦截任何调用。拦截只发生在守卫里。
- 不加载任何项目专属的文件。
- hook 自己出错时放行，不加任何文字，不影响提问。

守卫只对文件工具（`apply_patch`、`write`、`edit`、`multi_edit`、`delete`、`delete_file`）按阶段拦截，不按阶段检查 shell 命令。所以 hook 的句子只说文件工具。

## 现在是否在运行

「仓库里有这份代码」不等于「你的机器上在运行」。

- hook 登记在 `codex/config.template.toml` 里。在参考机器上，owner 把它关着。
- 查看本机状态：

```bash
python3 scripts/harness_status.py status --runtime
```

输出的 `hooks_disabled` 里列着被 owner 关掉的 hook。

- 想让它不说话：把档位留在 `light`，或者保持 hook 关闭。

## 在其他机器上启用

先按 `docs/CODEX_ENV_REPRODUCTION.md` 安装运行时，再用上面的命令核对。不要对已有的个人 Codex 目录做带 `--delete` 的全量同步。

底层的运行时合同见 `docs/HARNESS_RUNTIME.md`；档位的规范见 `docs/dhf-spec.md` 第 9 节。
