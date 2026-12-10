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

优先用高层语义描述交由官方引擎自动布局，仅在需要自由排布卡片/分步画板时使用 Element Skeletons：

| 图表类型 | 首选命令 | 输入格式 | 说明 |
| :--- | :--- | :--- | :--- |
| 系统架构图、服务拓扑、业务流程图 | `excalidraw diagram` | JSON（`groups` / `nodes` / `edges`） | 自动分层与正交折线防交叉，内置语义节点色（`service`、`database`、`queue`、`client`、`external`、`decision`、`terminal`、`note`） |
| 时序图、类图、ER 图、状态图、泳道图、甘特图、时间线 | `excalidraw mermaid` | Mermaid（`.mmd`） | 转成可编辑形状与绑定箭头；支持内置样式类 `:::service`、`:::database`、`:::note` 等 |
| 思维导图（知识梳理、概念拆解） | `excalidraw mermaid` | Mermaid `mindmap` | 自动在根节点两侧平衡展开，按分支自动配色 |
| 学习讲解图（自由画布、对比卡片、带注释/高亮块、多页幻灯片） | `excalidraw render` | Element Skeletons JSON | 只需写 `label`、`start`/`end` 绑定，CLI 自动测字宽高并扩框；多页用 `frame` + `--all-frames` |

各模式完整模板与字段速查按需读取 [references/recipes.md](references/recipes.md)。

## 标准工作流

1. **确定输出路径**：若用户指定了目录则写入该目录；否则优先放入当前项目的 `docs/diagrams/`（非项目目录则放当前目录或临时目录），避免污染源码目录。
2. **编写输入源文件**：将 `.json` 或 `.mmd` 写入文件（优先用文件输入，避免 shell 引号转义破坏长文本或中文）。
3. **先生成 `.excalidraw` 源文件，再渲染预览图**：
   - 架构图（JSON）：
     ```bash
     excalidraw diagram arch.json --out arch.excalidraw
     excalidraw render arch.excalidraw --out arch.png --scale 2
     ```
   - Mermaid / 思维导图：
     ```bash
     excalidraw mermaid topic.mmd --out topic.excalidraw
     excalidraw render topic.excalidraw --out topic.png --scale 2
     ```
   - 学习讲解图（Element Skeletons）：
     ```bash
     excalidraw render lesson.json --out lesson.excalidraw
     excalidraw render lesson.excalidraw --out lesson.png --scale 2
     # 多页分步讲解图（按 frame 顺序导出多张 PNG）：
     excalidraw render deck.excalidraw --all-frames --out slides/ --scale 2
     ```
4. **必须执行布局自检闭环**：
   ```bash
   excalidraw check <file>.excalidraw
   ```
   - 返回 `{"issues": [...], "total": n}`；若存在 `severity: "error"`，CLI 退出码为 `1`。
   - 重点修复 `text_overflow`（文字超框）、`arrow_through_shape`（箭头穿模）、元素重叠、悬空箭头；常见修法：调整声明顺序解交叉、增大 `--node-spacing` / `--rank-spacing`、缩短标签或换行、增大 skeleton 节点宽高。
   - 修复后重新生成 `.excalidraw`、重跑 `check` 直至无 error，再重导出最终 PNG/SVG。
5. **查看并交付**：若环境支持查看图片，先打开生成的 PNG 肉眼确认文字清晰、无裁切和明显遮挡，再向用户交付 **`.excalidraw`（可二次手改）+ `.png`/`.svg`（可直接预览）** 路径。

## 视觉与中文最佳实践

- **默认手绘风格**即可获得 Excalidraw 手绘质感；需要正式文档/干净线条时加 `--style clean`。
- **导出分辨率**：PNG 默认 `--scale 2`（视网膜屏清晰）；嵌入网页或文档需无限缩放时同时导出 `.svg`（自动内嵌字体子集）。
- **中文与换行**：Excalifont 会自动加载小赖手写体（Xiaolai）。节点标签尽量简洁（每行 ≤ 12 个汉字，必要时用 `\n` 手动换行），避免单行过长拉宽整张图。
- **单图密度控制**：架构图/讲解图单张建议 6–15 个核心节点；超过 15 个节点时拆分为总览图 + 子模块图，或拆成多 `frame` 讲解页。
- **不要混用标准 JSON 与手算坐标**：手写自由画布时始终使用 Element Skeletons（`label`、`start`/`end`、`elbowed: true`），不要手填 `seed`、`version`、`boundElements` 或手动居中文本坐标；**独立 `text` 元素不要写 `id`（如需引用改用 `tempId`）**，否则 CLI 会将其视为已完整元素而跳过自动测字补全 `width`/`height`。
- **带中文标签的箭头间距**：相邻节点之间若箭头带中文标签，间距建议 ≥ 130px，避免标签左右压框触发 `label_overlap`。

## 可选：Excalidraw+ 云端协作

若用户明确要求同步到 Excalidraw+ 工作区或调用云端 MCP 工具（图表、表格、协同链接），先确认登录状态再调用：

```bash
excalidraw whoami || excalidraw login --web
excalidraw mcp instructions
excalidraw mcp tools --output table
```

未明确要求云端同步时，全程使用本地免费命令，不触发 `login` 或上传。
