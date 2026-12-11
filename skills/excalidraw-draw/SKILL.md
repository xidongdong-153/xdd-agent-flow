---
name: excalidraw-draw
description: 使用官方 `@excalidraw/cli` 在本地绘制 Excalidraw 手绘风格图解（架构图、流程图、时序图、ER 图、思维导图、学习讲解图与多页分步图），自动布局、导出可编辑 `.excalidraw` 与高分 PNG/SVG，并执行 `excalidraw check` 布局自检闭环。当用户要求画手绘图、架构图、思维导图、原理/学习讲解图或将 Mermaid 转为 Excalidraw 时使用。
---

# Excalidraw 手绘图绘制

基于本地 `@excalidraw/cli`（免账号、离线可用、复用本机 Chrome/Edge/Firefox，中文自动使用小赖手写体 Xiaolai）生成可二次编辑的 `.excalidraw` 场景及高清 PNG/SVG 预览图。

## 前置检查

首次在当前机器调用前，如命令不存在再安装（需要 Node.js 22+ 与已安装的 Chrome/Edge/Chromium/Firefox）：

```bash
command -v excalidraw || npm install -g @excalidraw/cli
```

若本机未自动找到浏览器，设置 `EXCALIDRAW_BROWSER_PATH` 或传 `--browser-path`。

## 场景路由（不要默认手算坐标）

优先使用高层语义描述或确定性版式脚本，不要自己心算复杂自由画布坐标：

| 图表类型 | 首选入口 / 命令 | 输入格式 | 说明 |
| :--- | :--- | :--- | :--- |
| 系统架构图、服务拓扑、业务流程图 | `scripts/draw.mjs build`（底层 `excalidraw diagram`） | JSON（`groups` / `nodes` / `edges`） | 自动分层与正交折线防交叉，内置语义节点色（`service`、`database`、`queue`、`client`、`external`、`decision`、`terminal`、`note`） |
| 时序图、类图、ER 图、状态图、泳道图、甘特图、时间线 | `scripts/draw.mjs build`（底层 `excalidraw mermaid`） | Mermaid（`.mmd`） | 转成可编辑形状与绑定箭头；支持内置样式类 `:::service`、`:::database`、`:::note` 等 |
| 思维导图（知识梳理、概念拆解） | `scripts/draw.mjs build`（底层 `excalidraw mermaid`） | Mermaid `mindmap` | 自动在根节点两侧平衡展开，按分支自动配色 |
| 标准学习讲解图（横向步骤流 / 双栏对比 / 多列网格 / 多页幻灯片） | `scripts/draw.mjs build`（内置 `layout` 展开） | 版式 JSON（`layout: "flow" \| "compare" \| "grid" \| "slides"`） | 脚本自动计算卡片宽高、≥150px 箭头间距、frame 边界与配色，免手算坐标 |
| 高度自由排布（不规则注释、特殊位置关系） | `scripts/draw.mjs build`（底层 `excalidraw render`） | Element Skeletons JSON（`elements`） | 先自动执行静态防呆预检，再由 CLI 自动测字补全；多页用 `frame` + `--all-frames` |

各模式完整模板与字段速查按需读取 [references/recipes.md](references/recipes.md)。

## 标准工作流

1. **确定输出路径**：若用户指定了目录则写入该目录；否则优先放入当前项目的 `docs/diagrams/`（非项目目录则放当前目录或临时目录），避免污染源码目录。
2. **编写输入源文件**：将 `.json`（架构、`layout` 版式或 Skeletons）或 `.mmd` 写入文件（优先用文件输入，避免 shell 引号转义破坏长文本或中文）。
3. **优先用辅助脚本一键完成“预检 → 生成 → check 闭环 → 导出”**：
   ```bash
   node <skill-dir>/scripts/draw.mjs build <input> --out-dir <out-dir>
   ```
   - 脚本会自动识别 `.mmd` / `diagram` JSON / `layout` 版式 JSON / `elements` Skeletons / `.excalidraw`，并在生成前对 Skeletons 执行静态防呆预检（拦截独立 `text` 误写 `id`、悬空箭头引用、重复 `id` 等常见错误）。
   - 自动生成 `.excalidraw` 后强制执行 `excalidraw check`；仅当检查无 `error` 时才默认导出 `--scale 2` 的 `.png`（`layout: "slides"` 自动导出到 `<name>-slides/`）。
   - 常用附加参数：`--svg`（额外导出矢量 `.svg`）、`--all-frames`（导出全部 frame）、`--strict`（warning 也视为失败）、`--style clean`（正式干净线条）、`--render-on-error`（排查报错时强行出图）。
   - 需要单独展开版式或排查底层命令时，也可调用 `layout` / `precheck` 子命令或直接使用原生 `excalidraw diagram|mermaid|render|check`（参数详见 `node <skill-dir>/scripts/draw.mjs --help`）。
4. **修复 `check` 问题并重跑**：
   - 若脚本在 `precheck` 或 `check` 阶段退出码为 `1`，根据返回的 JSON 问题列表修改源文件：
     - `text_overflow`（文字超框）：缩短单行文字、插入 `\n` 换行或增大容器宽高。
     - `arrow_through_shape`（箭头穿模）：调整节点声明顺序、增大 `--node-spacing`/`--rank-spacing`，或加 `"elbowed": true`。
     - 元素重叠 / 悬空箭头：检查节点间距、确认 `start: { id }` / `end: { id }` 存在。
   - 修改后重跑 `build` 直至 `ok: true`。
5. **查看并交付**：若环境支持查看图片，先打开生成的 PNG 肉眼确认文字清晰、无裁切和明显遮挡，再向用户交付 **`.excalidraw`（可二次手改）+ `.png`/`.svg`（可直接预览）** 路径。

## 视觉与中文最佳实践

- **默认手绘风格**即可获得 Excalidraw 手绘质感；需要正式文档/干净线条时加 `--style clean`。
- **导出分辨率**：PNG 默认 `--scale 2`（视网膜屏清晰）；嵌入网页或文档需无限缩放时同时导出 `.svg`（自动内嵌字体子集）。
- **中文与换行**：Excalifont 会自动加载小赖手写体（Xiaolai）。节点标签尽量简洁（每行 ≤ 12 个汉字，必要时用 `\n` 手动换行），避免单行过长拉宽整张图。
- **单图密度控制**：架构图/讲解图单张建议 6–15 个核心节点；超过 15 个节点时拆分为总览图 + 子模块图，或拆成多 `frame` 讲解页。
- **不要混用标准 JSON 与手算坐标**：手写自由画布时始终使用 Element Skeletons（`label`、`start`/`end`、`elbowed: true`），不要手填 `seed`、`version`、`boundElements` 或手动居中文本坐标；**独立 `text` 元素不要写 `id`（如需引用改用 `tempId`）**，否则 CLI 会将其视为已完整元素而跳过自动测字补全 `width`/`height`。
- **带中文标签的箭头间距**：相邻节点之间若箭头带中文标签，间距建议 ≥ 130px，避免标签左右压框触发 `label_overlap`。
