# Antigravity 开发配置

这是喜东东的个人开发配置仓库。[AGENTS.md](AGENTS.md) 保存跨项目的协作规则，[skills/](skills/) 保存日常使用的技能及其脚本和参考资料。

## 在另一台 Mac 恢复

安装 Antigravity 和 GitHub CLI。用 `gh auth login --hostname github.com` 登录有权访问这个私有仓库的 GitHub 账号，然后克隆。

```bash
gh repo clone xidongdong-153/agy-dev-kit "$HOME/agy-dev-kit"
cd "$HOME/agy-dev-kit"
```

如果这台电脑已有全局规则或同名技能，先备份或合并对应文件，再运行以下命令。

```bash
mkdir -p "$HOME/.gemini/config/skills"
cp AGENTS.md "$HOME/.gemini/config/AGENTS.md"
rsync -a skills/ "$HOME/.gemini/config/skills/"
```

- **Chrome DevTools** 插件通过 `agy plugin install chrome-devtools-plugin@antigravity-plugins-official` 安装。常用机使用的是 `1.10.1`，可用 `agy plugin list` 查看已安装的版本。
- **Ego** 完成首次设置后运行 `ego-browser skill`，并在 Antigravity 自定义页确认技能已出现。 [Ego lite 下载](https://lite.ego.app/)
- **Magpie MCP** 在 Antigravity 的 MCP 设置中配置 `magpie-mcp`。从你有权限访问的配置来源获取服务地址和 `Authorization` 凭据，在这台机配置。
- **终端工具** 按使用到的技能补装。Herdr 相关操作从 Herdr 的终端会话进入。

打开一段新对话，点名一个常用技能，确认能读到它的说明。需要 Magpie 时，再调用一次你常用的只读工具。

## 同步更新

在常用机把变动过的规则或技能目录更新到仓库，查看差异后提交并 `git push`。在另一台 Mac 的仓库目录运行 `git pull --ff-only`，再执行上面的复制命令。若技能有删除或改名，在这台机的全局技能目录中对应整理旧目录。
