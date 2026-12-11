# 自由画布 Element Skeletons 与 `check` 排障

仅在需要打破常规网格/流式排布（如不规则批注、自定义位置）时手写 Skeletons，仍通过 `scripts/draw.mjs build` 执行静态预检与 `check` 闭环。

## 1. Element Skeletons 模板

```json
{
  "elements": [
    {
      "type": "text",
      "x": 40,
      "y": 16,
      "text": "浏览器事件循环（Event Loop）核心流程",
      "fontSize": 28
    },
    {
      "type": "rectangle",
      "id": "stack",
      "x": 40,
      "y": 90,
      "width": 210,
      "height": 124,
      "backgroundColor": "#a5d8ff",
      "strokeColor": "#1971c2",
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "1. 调用栈\n同步代码立即执行", "strokeColor": "#1e1e1e" }
    },
    {
      "type": "rectangle",
      "id": "micro",
      "x": 380,
      "y": 90,
      "width": 250,
      "height": 124,
      "backgroundColor": "#b2f2bb",
      "strokeColor": "#2f9e44",
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "2. 微任务队列\nPromise.then\n（清空全部再继续）", "strokeColor": "#1e1e1e" }
    },
    {
      "type": "rectangle",
      "id": "macro",
      "x": 770,
      "y": 90,
      "width": 220,
      "height": 124,
      "backgroundColor": "#ffec99",
      "strokeColor": "#f08c00",
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "3. 宏任务队列\nsetTimeout / I/O\n（每次取 1 个）", "strokeColor": "#1e1e1e" }
    },
    {
      "type": "arrow",
      "x": 250,
      "y": 152,
      "points": [[0, 0], [130, 0]],
      "start": { "id": "stack" },
      "end": { "id": "micro" },
      "label": { "text": "栈空后" }
    },
    {
      "type": "arrow",
      "x": 630,
      "y": 152,
      "points": [[0, 0], [140, 0]],
      "start": { "id": "micro" },
      "end": { "id": "macro" },
      "label": { "text": "微任务清空" }
    },
    {
      "type": "arrow",
      "x": 880,
      "y": 214,
      "points": [[0, 0], [0, 76], [-735, 76], [-735, 0]],
      "elbowed": true,
      "start": { "id": "macro" },
      "end": { "id": "stack" },
      "label": { "text": "下一轮循环" }
    }
  ]
}
```

### 关键规则
- **独立 `text` 元素不要写 `id`**（如需引用改用 `tempId`），否则 CLI 会跳过自动测字并导致 `width`/`height` 缺失。
- **卡片 `label` 显式带 `"strokeColor": "#1e1e1e"`**，确保默认暗色反相后呈现高对比度浅白文字。
- **不要手填** `seed`、`version`、`boundElements` 或手动计算文本居中坐标。
- **带中文标签的箭头**两端节点边缘间距建议 ≥ 130px，避免触发 `label_overlap`。

## 2. 多页讲解幻灯片（Frames）

在 `elements` 中定义多个 `{"type": "frame", "id": "f1", "name": "01-概念", "x": 0, "y": 0, "width": 960, "height": 540}`，同页元素设 `"frameId": "f1"`，然后执行：

```bash
node <skill-dir>/scripts/draw.mjs build deck.json --out-dir <out-dir> --all-frames
```

## 3. `excalidraw check` 常见问题与修法

| Issue 类型 | 含义 | 修法 |
| :--- | :--- | :--- |
| `text_overflow` | 文字超出容器边界 | 增大 `width`/`height`、插入 `\n` 换行或减小 `fontSize` |
| `arrow_through_shape` | 箭头穿过其他节点 | 调整节点声明顺序或坐标留出通道；给箭头加 `"elbowed": true` 或显式拐点 `points` |
| `overlap` / `label_overlap` | 形状或标签相互压住 | 增大 `--node-spacing` / `--rank-spacing`，或拉开节点间距（中文带标签箭头 ≥ 130px） |
| 悬空箭头 | 箭头端点未绑定目标形状 | 在 skeleton 中显式写 `start: { id }` 与 `end: { id }` |
