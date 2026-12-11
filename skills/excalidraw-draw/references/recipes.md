# Excalidraw 绘制模板与速查

按需参考对应模板，替换内容后通过 `@excalidraw/cli` 生成。

## 1. 架构图模板（`excalidraw diagram`）

适合系统架构、微服务拓扑、数据流转、调用链路。

```json
{
  "title": "RAG 检索问答架构",
  "direction": "RIGHT",
  "nodeSpacing": 64,
  "layerSpacing": 84,
  "groups": [
    { "id": "orchestrator", "label": "Agent 编排层" },
    { "id": "storage", "label": "知识与存储" }
  ],
  "nodes": [
    { "id": "user", "label": "用户提问", "kind": "client" },
    { "id": "planner", "label": "意图识别\n与拆解", "kind": "service", "group": "orchestrator" },
    { "id": "need_rag", "label": "需要检索?", "kind": "decision", "group": "orchestrator" },
    { "id": "vector", "label": "向量库", "kind": "database", "group": "storage" },
    { "id": "llm", "label": "大模型生成", "kind": "external" },
    { "id": "tip", "label": "召回 Top-5\n再重排", "kind": "note" }
  ],
  "edges": [
    { "from": "user", "to": "planner", "label": "Prompt" },
    { "from": "planner", "to": "need_rag" },
    { "from": "need_rag", "to": "vector", "label": "是", "kind": "success" },
    { "from": "vector", "to": "llm", "label": "上下文片段" },
    { "from": "need_rag", "to": "llm", "label": "否（直答）", "kind": "info" },
    { "from": "llm", "to": "user", "label": "流式回答", "kind": "success" }
  ]
}
```

- 节点 `kind`：`default`、`service`、`database`、`queue`、`client`、`external`、`warning`、`decision`（菱形）、`terminal`（胶囊）、`note`（便签）。
- 边 `kind`：`success`、`failure`、`warning`、`info`。
- `direction`：`DOWN`（默认）或 `RIGHT`。
- 生成与自检：
  ```bash
  excalidraw diagram arch.json --out arch.excalidraw
  excalidraw check arch.excalidraw
  excalidraw render arch.excalidraw --out arch.png --scale 2
  ```

## 2. 思维导图模板（`excalidraw mermaid`）

适合知识树、学习提纲、概念拆解、复盘总结。Pele 会自动双侧展开并按分支配色。

```mermaid
mindmap
  root((TCP 可靠传输))
    连接管理
      三次握手
      四次挥手
      TIME_WAIT
    流量控制
      滑动窗口
      接收端通告 rwnd
    拥塞控制
      慢启动
      拥塞避免
      快重传与快恢复
    差错恢复
      序列号与 ACK
      超时重传 RTO
```

- 生成与自检：
  ```bash
  excalidraw mermaid tcp-mindmap.mmd --out tcp-mindmap.excalidraw --title "TCP 可靠传输知识图谱"
  excalidraw check tcp-mindmap.excalidraw
  excalidraw render tcp-mindmap.excalidraw --out tcp-mindmap.png --scale 2
  ```

## 3. Mermaid 时序图 / 架构流程图（`excalidraw mermaid`）

适合带泳道、时序交互、状态机、ER 图的场景。流程图支持内置语义样式类（无需写 `classDef`）：`service`、`database`、`queue`、`client`、`external`、`pending`、`warning`、`danger`、`error`、`success`、`decision`、`terminal`、`highlight`、`muted`、`note`。

```mermaid
sequenceDiagram
  autonumber
  participant U as 用户
  participant A as Agent
  participant T as 工具/CLI
  U->>A: 发起任务
  A->>T: 执行命令并获取输出
  T-->>A: 返回 JSON / 状态码
  A-->>U: 汇总结果与证据
```

常用参数：
- `--node-spacing <px>`（默认 60）、`--rank-spacing <px>`（默认 72，边标签较长时可调大到 96–120）
- `--no-elbow`：关闭正交折线，改用直线/曲线箭头
- `--style clean`：光滑线条 + Nunito 字体（默认是手绘风格）
- `--colors none`：保留 Mermaid 原色

## 4. 辅助脚本 `scripts/draw.mjs` 与确定性版式模板（推荐讲解图优先用）

使用 `scripts/draw.mjs build <input>` 可自动完成：静态预检 → 生成 `.excalidraw` → `excalidraw check` → 导出 `--scale 2` PNG/SVG。

常用参数：
- `--out-dir <dir>`：指定输出目录（默认与输入同目录）
- `--svg`：额外导出矢量 `.svg`
- `--all-frames`：导出全部分页 frame 到 `<name>-slides/`（`layout: "slides"` 自动开启）
- `--strict`：将 `check` 的 warning 也视为失败
- `--style clean`：传给 `diagram` / `mermaid`，使用干净线条风格

若需单独查看/二次微调展开后的 Element Skeletons，可先运行：
```bash
node <skill-dir>/scripts/draw.mjs layout spec.json --out spec.skeleton.json
```

以下 4 种版式 JSON 可直接交给 `draw.mjs build` 使用（`tone` 支持 `core`/`blue`、`success`/`green`、`warn`/`yellow`、`danger`/`red`、`external`/`purple`、`muted`/`gray`）：

### 4.1 `flow`（横向步骤流 + 可选回环箭头）

```json
{
  "layout": "flow",
  "title": "浏览器事件循环（Event Loop）",
  "steps": [
    { "id": "stack", "title": "1. 调用栈", "body": "同步代码立即执行", "tone": "core" },
    { "id": "micro", "title": "2. 微任务队列", "body": "Promise.then\n清空全部再继续", "tone": "success" },
    { "id": "macro", "title": "3. 宏任务队列", "body": "setTimeout / I/O\n每次取 1 个", "tone": "warn" }
  ],
  "arrows": [
    { "label": "栈空后" },
    { "label": "微任务清空" }
  ],
  "loopBack": { "from": "macro", "to": "stack", "label": "下一轮循环" }
}
```

### 4.2 `compare`（左右双栏对比 + 底部总结）

```json
{
  "layout": "compare",
  "title": "SSR 与 CSR 渲染模式对比",
  "left": {
    "title": "服务端渲染 (SSR)",
    "tone": "core",
    "items": ["首屏直出 HTML，FCP 更快", "利于搜索引擎索引", "服务端承担渲染算力"]
  },
  "right": {
    "title": "客户端渲染 (CSR)",
    "tone": "external",
    "items": ["静态资源可走 CDN 缓存", "页面切换交互流畅", "首屏需等待 JS 下载执行"]
  },
  "summary": "选型建议：内容型/营销页优先 SSR，重交互后台优先 CSR"
}
```

### 4.3 `grid`（多列知识卡片网格）

```json
{
  "layout": "grid",
  "title": "HTTP 常见状态码分类",
  "columns": 2,
  "cards": [
    { "title": "2xx 成功", "body": "200 OK / 201 Created\n请求已成功处理", "tone": "success" },
    { "title": "3xx 重定向", "body": "301 永久 / 302 临时\n需配合 Location 跳转", "tone": "core" },
    { "title": "4xx 客户端错误", "body": "401 未认证 / 403 无权限\n404 资源不存在", "tone": "warn" },
    { "title": "5xx 服务端错误", "body": "500 内部异常\n502/504 网关异常", "tone": "danger" }
  ]
}
```

### 4.4 `slides`（多页 Frame 讲解幻灯片）

每页内嵌 `flow`、`compare` 或 `grid`，`build` 会自动生成多 `frame` 并导出全部 PNG 到 `<name>-slides/`：

```json
{
  "layout": "slides",
  "slides": [
    {
      "name": "01-流程",
      "layout": "flow",
      "title": "第 1 页：核心流程",
      "steps": [
        { "title": "输入规范", "body": "编写 JSON / MMD", "tone": "core" },
        { "title": "自动校验", "body": "precheck + check", "tone": "warn" },
        { "title": "高清交付", "body": "导出 .excalidraw + PNG", "tone": "success" }
      ],
      "arrows": [{ "label": "生成" }, { "label": "通过后" }]
    },
    {
      "name": "02-对比",
      "layout": "compare",
      "title": "第 2 页：手动与脚本对比",
      "left": { "title": "手算坐标", "tone": "danger", "items": ["容易重叠", "易忘删 text.id"] },
      "right": { "title": "版式脚本", "tone": "success", "items": ["自动算间距", "强制 check 闭环"] }
    }
  ]
}
```

## 5. 原生 Element Skeletons 模板（高度自由排布时使用）

仅在需要打破常规网格/流式排布（如不规则批注、自定义位置）时手写 Skeletons，同样建议用 `scripts/draw.mjs build` 运行以享受 `precheck` 与 `check` 闭环：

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
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "1. 调用栈\n同步代码立即执行" }
    },
    {
      "type": "rectangle",
      "id": "micro",
      "x": 380,
      "y": 90,
      "width": 250,
      "height": 124,
      "backgroundColor": "#b2f2bb",
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "2. 微任务队列\nPromise.then / queueMicrotask\n（清空全部再继续）" }
    },
    {
      "type": "rectangle",
      "id": "macro",
      "x": 770,
      "y": 90,
      "width": 220,
      "height": 124,
      "backgroundColor": "#ffec99",
      "fillStyle": "solid",
      "roundness": { "type": 3 },
      "label": { "text": "3. 宏任务队列\nsetTimeout / I/O\n（每次取 1 个）" }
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

> 关键规则：独立 `text` 元素不要写 `id`（如需引用改用 `tempId`），CLI 才会自动测量文本并补齐 `width`/`height`；带中文标签的箭头两侧节点间距建议 ≥ 130px。

### 多页讲解幻灯片（Frames）

在 `elements` 中定义多个 `{"type": "frame", "id": "f1", "name": "01-概念", "x": 0, "y": 0, "width": 960, "height": 540}`，将对应页的元素设 `"frameId": "f1"`，然后导出：

```bash
excalidraw render deck.json --out deck.excalidraw
excalidraw check deck.excalidraw
excalidraw render deck.excalidraw --all-frames --out slides/ --scale 2
```

## 6. `excalidraw check` 常见问题与修法

| Issue 类型 | 含义 | 修法 |
| :--- | :--- | :--- |
| `text_overflow` | 文字超出容器边界 | 增大 `width`/`height`、在标签中插入 `\n` 换行、或减小 `fontSize` |
| `arrow_through_shape` | 箭头穿过其他节点 | 调整节点声明顺序或坐标留出通道；给箭头加 `"elbowed": true` 或显式拐点 `points` |
| `overlap` / 重叠 | 形状或标签相互压住 | 增大 `--node-spacing` / `--rank-spacing`，或拉开 skeleton 节点间距（建议 ≥ 80px） |
| 悬空箭头 | 箭头端点未绑定目标形状 | 在 skeleton 中显式写 `start: { id }` 与 `end: { id }` |

## 7. 常用柔和手绘配色（推荐直接复用）

| 语义 | 填充色 (`backgroundColor`) | 描边色 (`strokeColor`) |
| :--- | :--- | :--- |
| 核心服务 / 概念 | `#a5d8ff` | `#1971c2` |
| 存储 / 成功 / 完成 | `#b2f2bb` | `#2f9e44` |
| 决策 / 重点提醒 / 便签 | `#ffec99` | `#f08c00` |
| 告警 / 风险 / 错误 | `#ffc9c9` | `#e03131` |
| 外部系统 / 入口 / 终点 | `#d0bfff` | `#6741d9` |
| 背景分组 / 弱化 | `#f1f3f5` | `#868e96` |
