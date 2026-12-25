# 个人全局 Agent 配置

这是喜东东的个人 Agent 全局配置仓库，一处维护、分发到多个 Agent：[AGENTS.md](AGENTS.md) 保存跨项目的协作规则，[skills/](skills/) 保存日常使用的技能及其脚本和参考资料，[sync.sh](sync.sh) 把两者同步到本机各 Agent 的全局目录。规则按个人习惯写成，公开仅供参考；项目级配置仍留在各自项目里。

## 分发目标

[sync.sh](sync.sh) 以当前用户的 `$HOME` 为根目录（跨主机、不同用户名通用），也可用 `--home <dir>` 指定目标目录。下表第一列就是 `--only` 的取值：

| Agent | 规则 | 技能 |
| :--- | :--- | :--- |
| `pi` | `~/.pi/agent/AGENTS.md` | `~/.pi/agent/skills` |
| `pi-meme` | `~/.pi/meme/AGENTS.md` | 不单独同步（复用 `~/.pi/agent/skills`） |
| `claude` | `~/.claude/CLAUDE.md` | `~/.claude/skills` |
| `codex` | `~/.codex/AGENTS.md` | `~/.codex/skills` |
| `antigravity` | `~/.gemini/config/AGENTS.md` | `~/.gemini/config/skills` |

脚本顶部的 `AGENT_TABLE` 是这些路径的唯一来源，这张表与它保持一致；新增一个 Agent 只需在 `AGENT_TABLE` 加一行，`--only` 取值和 `--help` 输出会跟着变。

脚本按软链指向的真实目录去重。共享 `~/.agents/skills` 的多个 Agent 只同步一次。托管清单写入各目标目录的 `.xdd-agent-flow-managed`。

旧技能清理会同时参考新旧托管清单和 Git 删除记录。目标机上后来独立安装的同名目录也可能进入清理范围。同步前留意预览中的 `remove retired skill`，尤其是曾在其他分支删除过的技能。

## 同步

```bash
./sync.sh --dry-run              # 预览，不写入不删除
./sync.sh                        # 同步全部 Agent
./sync.sh --only pi,pi-meme      # 同时更新 Pi 的技能和两端的规则
./sync.sh --home /Volumes/home   # 指定目标 home，默认 $HOME
```

Pi meme 复用 Pi 的技能目录，单独指定 `--only pi-meme` 只更新规则。预览会列出计划同步的技能，包含内容没变的目录。若在安装目录做过本地修改，先将需要保留的差异合回仓库。同名托管目录会被同步覆盖。

## 日常使用

普通任务直接说目标、约束和你希望看到的结果。遇到具体困难时再选技能。Pi meme 输入 `$` 或 `/` 后选择技能，原生 Pi 用 `/skill:名称`，Codex 用 `$名称`。以下示例可以在本仓库试用。

| 想解决的问题 | 原生 Pi 示例 |
| --- | --- |
| 体验说不准，想找专业词汇 | `/skill:reframe 多个 Agent 共用目录，但同一份东西只想更新一次，这种做法叫什么？` |
| 已经知道目标，想打磨交给 Agent 的任务 | `/skill:sharpen 帮我把“让同步预览更容易看懂”写得更具体，保留只读约束。` |
| 想看现在怎么运作 | `/skill:how 只同步 pi-meme 时，规则和技能分别走哪条路径？` |
| 想查当初为什么这么做 | `/skill:why 当初为什么把分发路径集中放进 AGENT_TABLE？` |
| 想判断一个改动会波及谁 | `/skill:blast-radius 如果移除一个共享技能，会影响哪些目录里的副本？` |

同一个问题反复出现时，保留一例真实请求、当时卡在哪里、原本应该看到什么。遇到不必要的等待、指令冲突或无效步骤，可用 `no-prose` 先审查对应说明。若根因在实现或接口，用 `correct` 追到源头。下次遇到同类任务再对照结果，无须每次开工填表。

## 测试由谁决定

[测试与独立验证](AGENTS.md#测试与独立验证) 默认适用，无需先点名技能。实现者（Builder）负责实现和调试，可以读、跑测试。独立验收人（Hacker）根据原始需求推导预期和反例，决定复用、新增、调整或不留测试。验收发现的业务缺陷交回实现者修复。

| 场景 | 怎么处理 |
| --- | --- |
| 重复取消订单导致库存返还两次 | Hacker 可先用同一订单复现，核对库存只恢复一次。能稳定复现且成本低时，保留修复前失败、修复后通过的最小回归测试。 |
| 契约明确的新功能 | 双方可并行工作。Hacker 先从契约判断结果，独立选择能区分对错的输入。 |
| 行为变化已有充分保护，或自动化依赖不稳定 | 复用已有证据，再从真实入口走一遍并尝试反例。零新增也能验收通过。 |
| 仅调整帮助文字的列间距 | 无行为影响时直接交喜东东确认，记「未验」。 |
| 导出文件能打开，内容却混入其他租户的数据 | 保留文件可读性的断言，独立评估租户隔离。Hacker 可补能区分本租户与其他租户记录的最小回归用例。 |
| 修复后旧断言失败 | 先对照已确认的契约。实现错误交回 Builder。确需调整测试时，由 Hacker 说明依据，批量删除历史测试仍需明确授权。 |

单独要求审查时，`interrogate` 和 `blast-radius` 只报告发现。要求落地时，测试选择由独立 Hacker 在任务范围内完成。没有独立验收条件时保留「未验」，实现者继续其余工作。

## 仓库技能清单

[skills/](skills/) 共 22 个技能。下表中来自 `pstack` 的 11 个技能均已本地化，加上 `archify-pr`、`guided-learning` 共 13 个默认手动选择。其余 9 个按任务描述自动发现。手动策略在 `SKILL.md` 和 Codex 的 `agents/openai.yaml` 中声明，实际效果取决于宿主支持和用户设置。

### 验证基建与 CLI 操控

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [create-verification-skill](skills/create-verification-skill/SKILL.md) | 根据真实入口编写项目级验收技能和功能地图，记录如何启动、操作、留证和清理。 | `cursor/plugins`（`pstack`） |
| [maintain-verification-skill](skills/maintain-verification-skill/SKILL.md) | 复查验收手册与产品的差异，区分说明漂移、工具限制和产品回归。 | `cursor/plugins`（`pstack`） |
| [cli-for-agents](skills/cli-for-agents/SKILL.md) | 设计、实现或评审 CLI 的命令结构、参数、帮助和非交互行为。 | `cursor/plugins`（`cli-for-agent`） |
| [control-cli](skills/control-cli/SKILL.md) | 用已有终端、tmux 或分析工具实际操控和诊断交互式 CLI / TUI。 | `cursor/plugins`（`cursor-team-kit`） |

### 代码审查、溯源与演进

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [interrogate](skills/interrogate/SKILL.md) | 只读挑战改动或方案，寻找反例，将实跑确认的缺陷和待核实风险分开。 | `cursor/plugins`（`pstack`） |
| [blast-radius](skills/blast-radius/SKILL.md) | 追踪未改动的消费者和外部接口，核实决定兼容性的关键前提，说明实际观察范围。 | `cursor/plugins`（`pstack`） |
| [how](skills/how/SKILL.md) | 从具体操作追到当前实现、状态归属和最终结果，给出可核对的代码位置。 | `cursor/plugins`（`pstack`） |
| [why](skills/why/SKILL.md) | 基于 Git commit、PR 讨论等历史记录考证“为何如此设计”，明确区分事实引用与推断。 | `cursor/plugins`（`pstack`） |
| [correct](skills/correct/SKILL.md) | 分析重复犯错的诱因，优先从架构、类型和已有 Lint 机制解决。 | `cursor/plugins`（`pstack`） |
| [no-prose](skills/no-prose/SKILL.md) | 审查指令的冲突、冗余、失效引用和加载时机，明确要求精简时才改写。 | `cursor/plugins`（`pstack`） |

### 需求、进展与文档协作

| 技能 | 用途说明 | 来源 |
| :--- | :--- | :--- |
| [reframe](skills/reframe/SKILL.md) | 用项目原话和一手材料区分易混淆的术语，重写需求，按需扩展相邻领域的说法。 | `cursor/plugins`（`pstack`） |
| [sharpen](skills/sharpen/SKILL.md) | 保留原意，补上影响决策的一手材料、比较方法和结果依据，给出可复制的提示词。 | `cursor/plugins`（`pstack`） |
| [ketchup](skills/ketchup/SKILL.md) | 回顾自用户上次发言以来的变化和证据，列出仍需用户做的决定。 | `cursor/plugins`（`pstack`） |
| [repo-atlas](skills/repo-atlas/SKILL.md) | 建立、查阅与同步项目内文档，整理已确认的需求、决策和维护经验，检查过期内容与失效引用。 | 自维护 |
| [archify-pr](skills/archify-pr/SKILL.md) | 点名为分支或 PR/MR 变化绘图。原生图包依赖 Archify 核心，缺少核心时根据真实差异给出内联图解。 | Archify PR |
| [excalidraw-draw](skills/excalidraw-draw/SKILL.md) | 使用本地 `@excalidraw/cli` 绘制手绘风格架构图、思维导图与学习讲解图，默认暗色（支持切换浅色）、支持中文小赖手写体并执行 `check` 自检闭环。 | 自维护 |
| [herdr](skills/herdr/SKILL.md) | 在 `HERDR_ENV=1` 环境下通过 `herdr` CLI 检视与操控终端多路复用器的工作区、标签页与窗格。 | Herdr |
| [guided-learning](skills/guided-learning/SKILL.md) | 跨宿主通用的建构主义导师（Guided Learning）模式：只读诊断、不直接给答案或代劳修改，支持表格/Mermaid/ASCII 图解与按需退出。 | 改编自 Gemini Guided Learning |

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

