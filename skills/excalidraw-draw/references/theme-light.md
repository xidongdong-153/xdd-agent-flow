# 浅色主题规范（按需使用）

> **仅当用户明确要求浅色、亮色、白底或打印版时读取本文件。** 默认情况请保持暗色输出，不要主动切换到浅色。

## 调用方式

```bash
# 通过辅助脚本切换浅色（同步写入 .excalidraw 浅色偏好）
node <skill-dir>/scripts/draw.mjs build <input> --out-dir <out-dir> --theme light

# 原生 CLI 单独渲染浅色
excalidraw render <scene.excalidraw> --out <out.png> --scale 2 --theme light
```

`draw.mjs build` 在 `--theme light` 下会将生成的 `.excalidraw` 设为 `appState: { theme: "light", exportWithDarkMode: false }`，并导出浅色 PNG/SVG。

## 浅色柔和手绘配色

`layout` 版式直接填 `tone` 别名；手写 Skeletons 时卡片 `label` 建议搭配 `"strokeColor": "#1e1e1e"`：

| 语义 | `tone` 别名 | `backgroundColor` | `strokeColor` |
| :--- | :--- | :--- | :--- |
| 核心服务 / 概念 | `core` / `blue` | `#a5d8ff` | `#1971c2` |
| 存储 / 成功 / 完成 | `success` / `green` | `#b2f2bb` | `#2f9e44` |
| 决策 / 重点提醒 / 便签 | `warn` / `yellow` | `#ffec99` | `#f08c00` |
| 告警 / 风险 / 错误 | `danger` / `red` | `#ffc9c9` | `#e03131` |
| 外部系统 / 入口 / 终点 | `external` / `purple` | `#d0bfff` | `#6741d9` |
| 背景分组 / 弱化 | `muted` / `gray` | `#f1f3f5` | `#868e96` |

## 文档与打印搭配

- 正式白底技术文档或打印版可加 `--style clean`（干净线条 + Nunito 字体）。
- 需嵌入浅色网页或 PPT 且不带白色外框时可加 `--transparent`。
