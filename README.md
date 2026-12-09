# Antigravity 开发配置

这是喜东东的个人开发配置仓库。[AGENTS.md](AGENTS.md) 保存跨项目的协作规则，[skills/](skills/) 保存日常使用的技能及其脚本和参考资料，[sync.sh](sync.sh) 负责把规则和技能同步到本机各 Agent 的全局目录。

## 同步覆盖的 Agent 与路径

[sync.sh](sync.sh) 默认以当前用户的 `$HOME` 为根目录（跨主机、不同用户名通用），也可用 `--home <dir>` 指定目标目录：

- **Pi**：`~/.pi/agent/AGENTS.md` 与 `~/.pi/agent/skills`
- **Claude**：`~/.claude/CLAUDE.md` 与 `~/.claude/skills`
- **Codex**：`~/.codex/AGENTS.md` 与 `~/.codex/skills`
- **Antigravity**：`~/.gemini/config/AGENTS.md` 与 `~/.gemini/config/skills`

脚本会解析软链真实目录并对共享目录（例如软链指向 `~/.agents/skills`）自动去重；只同步本仓库管理的技能并自动清理已从仓库删除的旧技能，同时保留 `.system`、`ego-browser` 等非本仓库安装的技能。

## 在另一台 Mac 恢复

安装 Antigravity 和 GitHub CLI。用 `gh auth login --hostname github.com` 登录有权访问这个私有仓库的 GitHub 账号，然后克隆。

```bash
gh repo clone xidongdong-153/agy-dev-kit "$HOME/agy-dev-kit"
cd "$HOME/agy-dev-kit"
```

如果这台电脑已有全局规则或同名技能，先预览差异再执行同步：

```bash
./sync.sh --dry-run
./sync.sh
```

按需只同步部分 Agent 时可传 `--only`（可选 `pi,claude,codex,antigravity`）：

```bash
./sync.sh --only pi,antigravity
```

- **Chrome DevTools** 插件通过 `agy plugin install chrome-devtools-plugin@antigravity-plugins-official` 安装。常用机使用的是 `1.10.1`，可用 `agy plugin list` 查看已安装的版本。
- **Ego** 完成首次设置后运行 `ego-browser skill`，并在 Antigravity 自定义页确认技能已出现。 [Ego lite 下载](https://lite.ego.app/)
- **Magpie MCP** 在 Antigravity 的 MCP 设置中配置 `magpie-mcp`。从你有权限访问的配置来源获取服务地址和 `Authorization` 凭据，在这台机配置。
- **终端工具** 按使用到的技能补装。Herdr 相关操作从 Herdr 的终端会话进入。

打开一段新对话，点名一个常用技能，确认能读到它的说明。需要 Magpie 时，再调用一次你常用的只读工具。

## 同步更新

在常用机把变动过的规则或技能目录更新到仓库，查看差异后提交并 `git push`。在本机或其他 Mac 的仓库目录运行：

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
  - `pstack` 官方插件仓库：[github.com/cursor/plugins/tree/main/pstack](https://github.com/cursor/plugins/tree/main/pstack)
  - 个人 GitHub 主页：[github.com/poteto](https://github.com/poteto)（含 `how`、`noodle`、`brainmaxxing`、`verification-skill-example`）
- **关键演讲与访谈**：
  - 《All Code Is Slop (Except Mine)》（AI Engineer CODE 峰会）
  - Matt Pocock 直播访谈（Shipping thousands of PRs）
  - Latent Space《Deep Dive on Grok Bot 1.0》（与 Matt Palmer）
- **中文区汇总线索**：[@boss_leo_liu 的 X 帖子](https://x.com/boss_leo_liu/status/2130271276753457356)

