# 个人全局 Agent 配置

这是喜东东的个人 Agent 全局配置仓库，一处维护、分发到多个 Agent：[AGENTS.md](AGENTS.md) 保存跨项目的协作规则，[skills/](skills/) 保存日常使用的技能及其脚本和参考资料，[sync.sh](sync.sh) 把两者同步到本机各 Agent 的全局目录。规则按个人习惯写成，公开仅供参考；项目级配置仍留在各自项目里。

## 分发目标

[sync.sh](sync.sh) 以当前用户的 `$HOME` 为根目录（跨主机、不同用户名通用），也可用 `--home <dir>` 指定目标目录。下表第一列就是 `--only` 的取值：

| Agent | 规则 | 技能 |
| :--- | :--- | :--- |
| `pi` | `~/.pi/agent/AGENTS.md` | `~/.pi/agent/skills` |
| `pi-meme` | `~/.pi-meme/config/agent/AGENTS.md` | `~/.pi-meme/resources/skills` |
| `claude` | `~/.claude/CLAUDE.md` | `~/.claude/skills` |
| `codex` | `~/.codex/AGENTS.md` | `~/.codex/skills` |
| `antigravity` | `~/.gemini/config/AGENTS.md` | `~/.gemini/config/skills` |

脚本顶部的 `AGENT_TABLE` 是这些路径的唯一来源，这张表与它保持一致；新增一个 Agent 只需在 `AGENT_TABLE` 加一行，`--only` 取值和 `--help` 输出会跟着变。

脚本会解析软链真实目录并对共享目录（例如软链指向 `~/.agents/skills`）自动去重；只同步本仓库管理的技能并自动清理已从仓库删除的旧技能，同时保留 `.system`、`ego-browser` 等非本仓库安装的技能。托管清单写在目标目录的 `.xdd-agent-flow-managed`。

## 同步

```bash
./sync.sh --dry-run              # 预览，不写入不删除
./sync.sh                        # 同步全部 Agent
./sync.sh --only pi,antigravity  # 只同步部分 Agent
./sync.sh --home /Volumes/home   # 指定目标 home，默认 $HOME
```

## 仓库技能清单

当前 [skills/](skills/) 共维护 **19** 个全局技能，按使用场景分组如下（其中来自 `cursor/plugins` 且涉及项目级技能目录的技能，已将硬编码的 `.cursor/skills` 统一调整为通用的 `.agents/skills`）：

### 验证基建与 CLI 操控

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [create-verification-skill](skills/create-verification-skill/SKILL.md) | 扫描项目并生成项目级验证技能（`.agents/skills/verify-<app>/`）与初始 Feature Map，让 Agent 能按真实用户路径启动、操控并留证验收。 | `cursor/plugins` (`pstack`) |
| [maintain-verification-skill](skills/maintain-verification-skill/SKILL.md) | 定期巡检已有验证技能与 Feature Map，对照源码与实跑结果修复漂移。 | `cursor/plugins` (`pstack`) |
| [cli-for-agents](skills/cli-for-agents/SKILL.md) | Agent 友好型 CLI 设计与评审规范（非交互参数、分层 `--help`、`--dry-run`、幂等与可行动报错）。 | `cursor/plugins` (`cli-for-agent`) |
| [control-cli](skills/control-cli/SKILL.md) | 用 `tmux` / PTY / 运行时 profiler 搭建本地探针，驱动、检查与分析交互式 CLI / TUI。 | `cursor/plugins` (`cursor-team-kit`) |

### 代码审查、溯源与演进

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [interrogate](skills/interrogate/SKILL.md) | 对抗式审查改动或设计方案，只保留能通过实际运行复现证明的缺陷，不直接改代码。 | `cursor/plugins` (`pstack`) |
| [blast-radius](skills/blast-radius/SKILL.md) | 排查改动在 diff 之外可能波及的调用方与边界，并用实际运行证明其安全性。 | `cursor/plugins` (`pstack`) |
| [why](skills/why/SKILL.md) | 基于 Git commit、PR 讨论等历史记录考证“为何如此设计”，明确区分事实引用与推断。 | `cursor/plugins` (`pstack`) |
| [correct](skills/correct/SKILL.md) | 针对反复出现的同类错误，按「架构 → 类型 → Lint → 文档」优先级把教训固化为仓库硬约束。 | `cursor/plugins` (`pstack`) |
| [no-prose](skills/no-prose/SKILL.md) | 审计 `AGENTS.md`、技能与规则等非结构化说明文档，将可机械校验的规则下沉为代码/类型/Lint，精简冗余文字。 | `cursor/plugins` (`pstack`) |

### 需求、进展与文档协作

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [reframe](skills/reframe/SKILL.md) | 从现有代码与描述出发提炼专业工程术语、跨领域借词，并用准确词汇重写需求描述。 | `cursor/plugins` (`pstack`) |
| [ketchup](skills/ketchup/SKILL.md) | 用大白话和小图示汇总自上次发言以来的对话进展，并列出所有待用户拍板事项。 | `cursor/plugins` (`pstack`) |
| [repo-atlas](skills/repo-atlas/SKILL.md) | 建立、查阅与同步项目内文档，整理已确认的需求、决策和维护经验，检查过期内容与失效引用。 | 自维护 |
| [archify-pr](skills/archify-pr/SKILL.md) | 将分支改动或 PR/MR 转化为架构图、流程图、时序图、ERD 或生命周期图解，辅助评审。 | Archify PR |
| [excalidraw-draw](skills/excalidraw-draw/SKILL.md) | 使用本地 `@excalidraw/cli` 绘制手绘风格架构图、思维导图与学习讲解图，自动布局、支持中文小赖手写体并执行 `check` 自检闭环。 | 自维护 |
| [herdr](skills/herdr/SKILL.md) | 在 `HERDR_ENV=1` 环境下通过 `herdr` CLI 检视与操控终端多路复用器的工作区、标签页与窗格。 | Herdr |

### 前端与鉴权技术栈

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [better-auth-best-practices](skills/better-auth-best-practices/SKILL.md) | Better Auth 服务端/客户端配置、数据库适配器、Session 管理、插件与环境变量最佳实践。 | Better Auth |
| [vercel-composition-patterns](skills/vercel-composition-patterns/SKILL.md) | React 可扩展组件组合模式（复合组件、Context Provider、消除布尔属性膨胀，含 React 19 变化）。 | Vercel |
| [vercel-react-best-practices](skills/vercel-react-best-practices/SKILL.md) | Vercel 维护的 React 与 Next.js 性能优化指南，覆盖数据获取、打包体积、渲染等规则。 | Vercel |
| [vercel-react-view-transitions](skills/vercel-react-view-transitions/SKILL.md) | 基于 React `<ViewTransition>` 与原生 View Transition API 实现路由切换、共享元素与列表重排动画。 | Vercel |

## 新机器恢复

安装要用的 Agent 和 GitHub CLI。仓库公开，克隆不需要授权；推送自己的改动时才需要用 `gh auth login --hostname github.com` 登录自己的账号。

```bash
gh repo clone xidongdong-153/xdd-agent-flow "$HOME/xdd-agent-flow"
cd "$HOME/xdd-agent-flow"
```

如果这台电脑已有全局规则或同名技能，先预览差异再执行同步（用法见上方「同步」）：

```bash
./sync.sh --dry-run
./sync.sh
```

打开一段新对话，点名一个常用技能，确认能读到它的说明。

## 本机工具（按需补装）

同步只覆盖规则和技能，下面这些工具各自安装，只在对应 Agent 或技能用到时才需要：

- **Herdr**：终端多路复用器，`herdr` 技能要求 `HERDR_ENV=1`，相关操作从 Herdr 的终端会话进入。
- **Excalidraw CLI**：`excalidraw-draw` 技能依赖官方 `@excalidraw/cli`（需 Node.js 22+ 与本机 Chrome/Edge/Chromium/Firefox），用 `npm install -g @excalidraw/cli` 安装，免账号离线可用。
- **Antigravity 附加组件**：Chrome DevTools 插件用 `agy plugin install chrome-devtools-plugin@antigravity-plugins-official` 安装，常用机是 `1.10.1`，可用 `agy plugin list` 查看；Ego 完成首次设置后运行 `ego-browser skill`，并在 Antigravity 自定义页确认技能已出现（[Ego lite 下载](https://lite.ego.app/)）；Magpie MCP 在 Antigravity 的 MCP 设置中配置 `magpie-mcp`，地址和 `Authorization` 凭据从你有权限访问的配置来源获取。需要 Magpie 时再调用一次你常用的只读工具。

## 同步更新

在常用机把变动过的规则或技能目录更新到仓库，查看差异后提交并 `git push`。在本机或另一台机器的仓库目录运行：

```bash
git pull --ff-only
./sync.sh --dry-run
./sync.sh
```

## 参考来源

[AGENTS.md](AGENTS.md) 的开工与排障纪律、证据标准，以及 [reframe](skills/reframe/SKILL.md)、[ketchup](skills/ketchup/SKILL.md) 等工作流技能，借鉴自 Lauren Tan（土豆姐）的 Agent 工程方法论（参考清单同时由 Grok 梳理补充）：

- **本人一手主页**：X 账号 [@poteto](https://x.com/poteto)
- **系统化归档站**：[poteto.fyi](https://poteto.fyi/)（中文）/ [poteto.fyi/en/](https://poteto.fyi/en/)（英文），收录 X 长文、Prompt 手册、公开访谈转录与 `pstack` 说明
- **开源技能与工具**：
  - `cursor/plugins` 官方插件仓库：[github.com/cursor/plugins](https://github.com/cursor/plugins)（本仓库引入了其中 `pstack`、`cli-for-agent`、`cursor-team-kit` 的部分技能）
  - 个人 GitHub 主页：[github.com/poteto](https://github.com/poteto)（含 `how`、`noodle`、`brainmaxxing`、`verification-skill-example`）
- **关键演讲与访谈**：
  - 《All Code Is Slop (Except Mine)》（AI Engineer CODE 峰会）
  - Matt Pocock 直播访谈（Shipping thousands of PRs）
  - Latent Space《Deep Dive on Grok Bot 1.0》（与 Matt Palmer）
- **中文区汇总线索**：[@boss_leo_liu 的 X 帖子](https://x.com/boss_leo_liu/status/2130271276753457356)

