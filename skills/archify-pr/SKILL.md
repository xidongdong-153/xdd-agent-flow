---
name: archify-pr
description: 点名为 Git 分支差异、GitHub PR 或 GitLab MR 绘制结构、时序或状态变化图。可用 Archify 时生成本地图包，缺少核心时根据真实差异交付内联图解。
disable-model-invocation: true
license: Apache-2.0
metadata:
  version: "3.3"
  author: tt-a1i
---

# Archify PR

只处理用户指定的可视化范围。普通评审、摘要或创建 PR 不需要预检、推荐图包或询问是否配图。

## 从实际变更取材

- PR 或 MR 使用目标分支与指定 head 的共同祖先到 head 的差异，固定版本，区分远端提交和本地工作区。用户点名未提交改动时单独读对应 diff。基线缺失时用能取得的实际差异，标明范围。
- 沿变化追一层调用关系。选择最能解释变化的结构、时序、数据关系或状态图，标出真实路径和相关符号。只表达有依据的变化，不给合并或风险背书。

## 选择输出

只需要看懂变化时，直接给内联图解。用户指定 Archify 或需要可导出的图包时，在有 Node.js 的环境调用本技能目录下的包装器。把下方路径换成实际位置，省略未指定的可选参数。

```sh
node <archify-pr-root>/bin/archify-pr.mjs pr preflight --repo-root <repo> --base <base-ref> --head <head-ref> --json
```

- 包装器转交给已有的 `archify/bin/archify.mjs`，可通过 `ARCHIFY_BIN` 指向已安装的核心。遇到 `archify-pr/core-skill-missing` 或运行时不可用时，说明缺少什么，基于已核对的差异交付 Mermaid 或文字图解。明确尚未生成的原生格式，不自行安装、更新或修改配置。
- 核心可用时按 [图包工作流](references/pr-workflow.md) 构建、打开并核对本地产物。只生成图解时到此为止。用户明确授权向指定 PR 或 MR 发布时才进入附加流程，先预览并核对目标、版本和写入范围。工具默认策略不能代替授权。
