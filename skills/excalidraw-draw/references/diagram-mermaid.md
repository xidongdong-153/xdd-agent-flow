# 架构图与 Mermaid 模板（`diagram` / `mermaid`）

推荐统一通过 `scripts/draw.mjs build <input> --out-dir <out-dir>` 执行“生成 → `check` 闭环 → 导出”（默认暗色；用户要求浅色时加 `--theme light`）。

## 1. 架构图 JSON 模板（`diagram`）

适合系统架构、微服务拓扑、数据流转、调用链路：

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

- **节点 `kind`**：`default`、`service`、`database`、`queue`、`client`、`external`、`warning`、`decision`（菱形）、`terminal`（胶囊）、`note`（便签）。
- **边 `kind`**：`success`、`failure`、`warning`、`info`。
- **`direction`**：`DOWN`（默认）或 `RIGHT`。
- **原生命令参考**：
  ```bash
  excalidraw diagram arch.json --out arch.excalidraw
  excalidraw check arch.excalidraw
  excalidraw render arch.excalidraw --out arch.png --scale 2 --theme dark
  ```

## 2. 思维导图模板（Mermaid `mindmap`）

适合知识树、学习提纲、概念拆解，自动双侧平衡展开并按分支配色：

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

## 3. Mermaid 时序图与流程图（`.mmd`）

适合泳道、时序交互、状态机、ER 图；流程图支持内置语义样式类（无需 `classDef`）：`service`、`database`、`queue`、`client`、`external`、`pending`、`warning`、`danger`、`error`、`success`、`decision`、`terminal`、`highlight`、`muted`、`note`。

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

常用透传参数（传给 `draw.mjs build` 或 `excalidraw mermaid`）：
- `--title "<标题>"`：图表标题
- `--node-spacing <px>`（默认 60）、`--rank-spacing <px>`（默认 72，边标签较长时可调大到 96–120）
- `--no-elbow`：关闭正交折线，改用直线/曲线箭头
- `--style clean`：光滑线条 + Nunito 字体（默认手绘风格）
- `--colors none`：保留 Mermaid 原色
