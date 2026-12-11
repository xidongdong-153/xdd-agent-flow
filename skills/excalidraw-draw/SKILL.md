---
name: excalidraw-draw
description: 使用官方 `@excalidraw/cli` 在本地绘制 Excalidraw 手绘风格图解（默认暗色主题，支持按需切换浅色），自动布局、导出可编辑 `.excalidraw` 与高分 PNG/SVG，并执行 `excalidraw check` 布局自检闭环。当用户要求画手绘图、架构图、流程图、思维导图、原理/学习讲解图或将 Mermaid 转为 Excalidraw 时使用。
---

# Excalidraw 手绘图绘制

基于本地 `@excalidraw/cli`（免账号、离线可用、复用本机 Chrome/Edge/Firefox，中文自动使用小赖手写体 Xiaolai）生成可二次编辑的 `.excalidraw` 场景及高清 PNG/SVG 预览图。

> **渐进式按需读取规则**：不要一次性读取 `references/` 下的全部文件。先按「主题」和「图型」路由，仅读取本次任务实际需要的 1–2 个参考文件。

## 1. 主题选择（默认暗色）

| 主题模式 | 触发条件 | 命令参数 | 参考文件 |
| :--- | :--- | :--- | :--- |
| **暗色（默认）** | 用户未指定主题，或明确要求暗色/深色 | 默认即可（等价于 `--theme dark`） | 仅在需自定义配色、透明底或手写 Skeleton 调色时读 [references/theme-dark.md](references/theme-dark.md) |
| **浅色（按需）** | **仅当用户明确要求浅色 / 亮色 / 白底 / 打印版时** | 必须加 `--theme light` | 切到浅色时才读 [references/theme-light.md](references/theme-light.md) |

- 未收到浅色需求时，**不要读取** [references/theme-light.md](references/theme-light.md)。
- `draw.mjs build` 会自动把主题偏好（`appState.theme` 与 `exportWithDarkMode`）写入新生成的 `.excalidraw` 文件，并用于 PNG/SVG 导出；若输入本身是已有 `.excalidraw` 文件且未传 `--theme`，则沿用该文件原有偏好（不改写原文件）。

## 2. 图型路由（按需只读 1 份）

| 图表类型 | 输入格式 | 按需读取参考 |
| :--- | :--- | :--- |
| 系统架构图 / 服务拓扑 / 时序 / 类图 / ER / 状态 / 泳道 / 思维导图 | `diagram` JSON 或 Mermaid（`.mmd`） | [references/diagram-mermaid.md](references/diagram-mermaid.md) |
| 标准学习讲解图（横向步骤流 / 双栏对比 / 多列网格 / 多页幻灯片） | 版式 JSON（`layout: "flow" \| "compare" \| "grid" \| "slides"`） | [references/layout-specs.md](references/layout-specs.md) |
| 高度自由排布（不规则注释、自定义位置）或 `check` 报错排障 | Element Skeletons JSON（`elements`） | [references/skeletons-and-check.md](references/skeletons-and-check.md) |

## 3. 前置检查

首次在当前机器调用前，如命令不存在再安装（需要 Node.js 22+ 与已安装的 Chrome/Edge/Chromium/Firefox）：

```bash
command -v excalidraw || npm install -g @excalidraw/cli
```

若本机未自动找到浏览器，设置 `EXCALIDRAW_BROWSER_PATH` 或传 `--browser-path`。

## 4. 标准工作流

1. **确定输出路径**：若用户指定了目录则写入该目录；否则优先放入当前项目的 `docs/diagrams/`（非项目目录则放当前目录或临时目录），避免污染源码目录。
2. **编写输入源文件**：将 `.json` 或 `.mmd` 写入文件（优先用文件输入，避免 shell 引号转义破坏长文本或中文）。
3. **一键完成“预检 → 生成 → 写主题偏好 → `check` 闭环 → 导出”**：
   ```bash
   # 默认暗色
   node <skill-dir>/scripts/draw.mjs build <input> --out-dir <out-dir>

   # 仅当用户明确要求浅色时
   node <skill-dir>/scripts/draw.mjs build <input> --out-dir <out-dir> --theme light
   ```
   - 常用附加参数：`--svg`（额外导出矢量 `.svg`）、`--transparent`（透明底）、`--all-frames`（导出全部 frame）、`--strict`（warning 也视为失败）、`--style clean`（正式干净线条）、`--render-on-error`（排查报错时强行出图）。完整参数见 `node <skill-dir>/scripts/draw.mjs --help`。
4. **修复 `check` 问题并重跑**：若脚本退出码为 `1`，按返回的 JSON 问题列表修改源文件（常见修法见 [references/skeletons-and-check.md](references/skeletons-and-check.md)），重跑直至 `ok: true`。
5. **查看并交付**：若环境支持查看图片，先打开生成的 PNG 肉眼确认文字清晰、无裁切与明显遮挡，再交付 **`.excalidraw`（可二次编辑）+ `.png`/`.svg`（可直接预览）** 路径。

## 5. 最小通用护栏

- **风格**：默认手绘风格；正式文档/干净线条加 `--style clean`。
- **中文换行与密度**：节点标签每行尽量 ≤ 12 个汉字（必要时 `\n` 换行）；单画布建议 6–15 个核心节点，超出则拆图或改用 `slides` 多 `frame`。
- **中文箭头间距**：箭头带中文标签时，两端节点间距建议 ≥ 130px，避免 `label_overlap`。
