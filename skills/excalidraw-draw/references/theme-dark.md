# 暗色主题规范（默认）

`scripts/draw.mjs build` 默认以 `--theme dark` 生成和导出暗色图表，并同步在生成的 `.excalidraw` 中写入 `appState: { theme: "dark", exportWithDarkMode: true }`。

## 渲染机制与核心避坑

1. **源 JSON 沿用标准柔和色值即可**：Excalidraw 暗色模式会自动铺深色画布，并对元素填充、描边与文字做暗色反相 + 色相旋转。
2. **禁止手动写“深底 + 浅字”再叠加 `--theme dark`**：深色底会被二次反相成刺眼亮底，浅色字会反相成黑字导致不可读。
3. **手写 Skeletons 卡片文字显式设 `#1e1e1e`**：给形状 `label` 加上 `"strokeColor": "#1e1e1e"`（`diagram` / `mermaid` / `draw.mjs` 版式已自动处理），暗色反相后为高对比度浅白字，避免继承暖色/浅色描边造成对比度偏低。

## 暗色语义色板对照

`layout` 版式可直接用 `tone` 别名；手写 Skeletons 时按源值填写即可：

| 语义 | `tone` 别名 | 源 `backgroundColor` | 源 `strokeColor` | 暗色模式视觉效果 |
| :--- | :--- | :--- | :--- | :--- |
| 核心服务 / 概念 | `core` / `blue` | `#a5d8ff` | `#1971c2` | 深蓝底 + 亮蓝描边 + 浅白字 |
| 存储 / 成功 / 完成 | `success` / `green` | `#b2f2bb` | `#2f9e44` | 深绿底 + 翠绿描边 + 浅白字 |
| 决策 / 重点提醒 / 便签 | `warn` / `yellow` | `#ffec99` | `#f08c00` | 暗金棕底 + 琥珀描边 + 浅白字 |
| 告警 / 风险 / 错误 | `danger` / `red` | `#ffc9c9` | `#e03131` | 暗红底 + 朱红描边 + 浅白字 |
| 外部系统 / 入口 / 终点 | `external` / `purple` | `#d0bfff` | `#6741d9` | 深紫底 + 亮紫描边 + 浅白字 |
| 背景分组 / 弱化 | `muted` / `gray` | `#f1f3f5` | `#868e96` | 深灰底 + 中灰描边 + 浅白字 |

## 透明底与场景搭配

- 嵌入暗色幻灯片、暗色文档或网页时，可追加 `--transparent` 去掉纯黑画布底板，同时保留暗色反相后的卡片与浅白文字。
- 原生 CLI 单独导出暗色图时，给 `excalidraw render` / `excalidraw mermaid` 显式加 `--theme dark`。
