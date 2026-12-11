# 确定性版式模板（`layout` JSON）

用 `scripts/draw.mjs build <spec.json> --out-dir <out-dir>` 一键完成：**版式展开 → 静态预检 → 生成 `.excalidraw` → `check` 闭环 → 导出 `--scale 2` PNG/SVG**（默认暗色；用户要求浅色时加 `--theme light`）。

`tone` 支持：`core`/`blue`、`success`/`green`、`warn`/`yellow`、`danger`/`red`、`external`/`purple`、`muted`/`gray`。

如需先导出中间 Skeletons 微调坐标，可运行：
```bash
node <skill-dir>/scripts/draw.mjs layout spec.json --out spec.skeleton.json
```

## 1. `flow`（横向步骤流 + 可选回环箭头）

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

## 2. `compare`（左右双栏对比 + 底部总结）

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

## 3. `grid`（多列知识卡片网格）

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

## 4. `slides`（多页 Frame 讲解幻灯片）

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
