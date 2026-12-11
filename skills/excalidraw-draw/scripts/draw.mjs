#!/usr/bin/env node

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, extname, join, resolve } from "node:path";
import { spawnSync } from "node:child_process";

const CJK_CHAR_RE = /[\u4e00-\u9fff]/;
const CJK_LINE_RE = /[\u4e00-\u9fff]/g;
const CORE_SHAPE_TYPES = new Set(["rectangle", "ellipse", "diamond"]);
const DEFAULT_LABEL_COLOR = "#1e1e1e";
const VALID_THEMES = new Set(["dark", "light"]);

const TONE_PALETTE = {
  core: { backgroundColor: "#a5d8ff", strokeColor: "#1971c2" },
  blue: { backgroundColor: "#a5d8ff", strokeColor: "#1971c2" },
  success: { backgroundColor: "#b2f2bb", strokeColor: "#2f9e44" },
  green: { backgroundColor: "#b2f2bb", strokeColor: "#2f9e44" },
  warn: { backgroundColor: "#ffec99", strokeColor: "#f08c00" },
  yellow: { backgroundColor: "#ffec99", strokeColor: "#f08c00" },
  danger: { backgroundColor: "#ffc9c9", strokeColor: "#e03131" },
  red: { backgroundColor: "#ffc9c9", strokeColor: "#e03131" },
  external: { backgroundColor: "#d0bfff", strokeColor: "#6741d9" },
  purple: { backgroundColor: "#d0bfff", strokeColor: "#6741d9" },
  muted: { backgroundColor: "#f1f3f5", strokeColor: "#868e96" },
  gray: { backgroundColor: "#f1f3f5", strokeColor: "#868e96" },
};

const BOOLEAN_FLAGS = new Set([
  "help",
  "h",
  "svg",
  "all-frames",
  "strict",
  "no-elbow",
  "transparent",
  "render-on-error",
]);

function printHelp() {
  const helpText = `Excalidraw 本地绘制辅助脚本（预检 / 版式展开 / check 闭环 / 导出）

用法:
  node draw.mjs build <input> [options]     一键预检、生成 .excalidraw、执行 check 并导出预览图
  node draw.mjs layout <spec.json> [opts]   将版式 JSON (flow/compare/grid/slides) 展开为 Element Skeletons
  node draw.mjs precheck <skeleton.json>    仅执行 Element Skeletons 静态预检（有 error 时退出码为 1）

build 常用选项:
  --mode <mode>           指定输入类型: diagram | mermaid | skeleton | layout | excalidraw（默认自动识别）
  --out-dir <dir>         输出目录（默认与输入文件同目录）
  --name <stem>           输出文件主名（默认取输入文件去扩展名）
  --scale <number>        PNG 分辨率倍率（默认 2）
  --svg                   额外导出 .svg（自动内嵌字体）
  --all-frames            按 frame 顺序导出多张 PNG（layout 为 slides 时默认开启）
  --slides-dir <dir>      --all-frames 导出目录（默认 <out-dir>/<name>-slides）
  --strict                将 check 的 warning 也视为失败
  --render-on-error       即使 check 报错也继续导出预览图（用于排查）
  --style <style>         传给 diagram/mermaid: excalidraw（默认）或 clean
  --title <text>          传给 diagram/mermaid 的图表标题
  --node-spacing <px>     传给 mermaid 的同层节点间距
  --rank-spacing <px>     传给 mermaid 的层级间距
  --no-elbow              传给 mermaid，关闭正交折线
  --colors <mode>         传给 mermaid: auto 或 none
  --font-size <px>        传给 mermaid 的字号
  --theme <theme>         渲染与场景主题: dark（默认）或 light（同步写入生成的 .excalidraw 偏好）
  --transparent           传给 render，透明背景
  --padding <px>          传给 render 的画布边距
  --browser-path <path>   透传浏览器路径（也可设 EXCALIDRAW_BROWSER_PATH）
  --fonts-url <urls>      透传字体镜像（也可设 EXCALIDRAW_FONTS_URL）
  --timeout <ms>          透传浏览器超时时间（毫秒）

layout 常用选项:
  --out <file>            写入生成的 Skeletons JSON 文件（不传则打印到 stdout）
`;
  process.stdout.write(helpText);
}

function parseArgs(argv) {
  const positional = [];
  const options = {};
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "-h" || token === "--help") {
      options.help = true;
      continue;
    }
    if (!token.startsWith("--")) {
      positional.push(token);
      continue;
    }
    const eqIndex = token.indexOf("=");
    if (eqIndex !== -1) {
      const key = token.slice(2, eqIndex);
      options[key] = token.slice(eqIndex + 1);
      continue;
    }
    const key = token.slice(2);
    if (BOOLEAN_FLAGS.has(key)) {
      options[key] = true;
      continue;
    }
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      throw new Error(`选项 --${key} 缺少参数值`);
    }
    options[key] = next;
    i += 1;
  }
  return { positional, options };
}

function readJsonFile(filePath) {
  const absPath = resolve(filePath);
  if (!existsSync(absPath)) {
    throw new Error(`输入文件不存在: ${absPath}`);
  }
  const raw = readFileSync(absPath, "utf8");
  try {
    return { absPath, data: JSON.parse(raw) };
  } catch (err) {
    throw new Error(`JSON 解析失败 (${absPath}): ${err.message}`);
  }
}

function estimateTextMetrics(text, fontSize = 18) {
  const lines = String(text ?? "").split("\n");
  let maxUnits = 0;
  for (const line of lines) {
    let units = 0;
    for (const ch of line) {
      units += CJK_CHAR_RE.test(ch) ? 1.05 : 0.58;
    }
    if (units > maxUnits) maxUnits = units;
  }
  return {
    lineCount: Math.max(1, lines.length),
    width: Math.ceil(maxUnits * fontSize),
    height: Math.ceil(lines.length * fontSize * 1.35),
  };
}

function resolveTone(tone, fallback = "core") {
  const key = typeof tone === "string" ? tone.trim().toLowerCase() : fallback;
  return TONE_PALETTE[key] ?? TONE_PALETTE[fallback];
}

function sanitizeId(raw, fallback) {
  const cleaned = String(raw || fallback)
    .trim()
    .replace(/[^a-zA-Z0-9_-]+/g, "_");
  return cleaned || fallback;
}

function makeTitleElement(title, x, y, fontSize = 26) {
  return {
    type: "text",
    x,
    y,
    text: String(title),
    fontSize,
  };
}

function expandFlowLayout(spec, opts = {}) {
  const steps = Array.isArray(spec.steps) ? spec.steps : [];
  if (steps.length === 0) {
    throw new Error("flow 版式需要非空的 steps 数组");
  }
  const gap = Number(spec.gap ?? opts.gap ?? 150);
  const startX = 40;
  let cardTop = 24;
  const elements = [];

  if (spec.title) {
    elements.push(makeTitleElement(spec.title, startX, cardTop, opts.titleFontSize ?? 26));
    cardTop += 62;
  }

  const cardBoxes = [];
  let cursorX = startX;
  const maxStepHeight = steps.reduce((acc, step, idx) => {
    const labelText = step.body ? `${step.title}\n${step.body}` : String(step.title ?? `步骤 ${idx + 1}`);
    const metrics = estimateTextMetrics(labelText, 18);
    const h = Number(step.height ?? Math.max(108, metrics.height + 44));
    return Math.max(acc, h);
  }, 108);

  steps.forEach((step, idx) => {
    const id = sanitizeId(step.id, `step_${idx + 1}`);
    const labelText = step.body ? `${step.title}\n${step.body}` : String(step.title ?? `步骤 ${idx + 1}`);
    const metrics = estimateTextMetrics(labelText, 18);
    const width = Number(step.width ?? Math.max(176, Math.min(280, metrics.width + 48)));
    const height = Number(step.height ?? maxStepHeight);
    const colors = resolveTone(step.tone, "core");

    elements.push({
      type: "rectangle",
      id,
      x: cursorX,
      y: cardTop,
      width,
      height,
      backgroundColor: colors.backgroundColor,
      strokeColor: colors.strokeColor,
      fillStyle: "solid",
      roundness: { type: 3 },
      label: { text: labelText, fontSize: 18, strokeColor: DEFAULT_LABEL_COLOR },
    });

    cardBoxes.push({ id, x: cursorX, y: cardTop, width, height });
    cursorX += width + gap;
  });

  const arrows = Array.isArray(spec.arrows) ? spec.arrows : [];
  for (let i = 0; i < cardBoxes.length - 1; i += 1) {
    const fromBox = cardBoxes[i];
    const toBox = cardBoxes[i + 1];
    const arrowSpec = arrows[i] ?? {};
    const arrowX = fromBox.x + fromBox.width;
    const arrowY = Math.round(fromBox.y + fromBox.height / 2);
    const dx = toBox.x - arrowX;

    const arrowEl = {
      type: "arrow",
      x: arrowX,
      y: arrowY,
      points: [
        [0, 0],
        [dx, 0],
      ],
      start: { id: fromBox.id },
      end: { id: toBox.id },
    };
    if (arrowSpec.label) {
      arrowEl.label = { text: String(arrowSpec.label), fontSize: 16 };
    }
    elements.push(arrowEl);
  }

  if (spec.loopBack && cardBoxes.length >= 2) {
    const fromId = spec.loopBack.from ? sanitizeId(spec.loopBack.from, "") : cardBoxes[cardBoxes.length - 1].id;
    const toId = spec.loopBack.to ? sanitizeId(spec.loopBack.to, "") : cardBoxes[0].id;
    const fromBox = cardBoxes.find((b) => b.id === fromId) ?? cardBoxes[cardBoxes.length - 1];
    const toBox = cardBoxes.find((b) => b.id === toId) ?? cardBoxes[0];
    const startXLoop = Math.round(fromBox.x + fromBox.width / 2);
    const startYLoop = fromBox.y + fromBox.height;
    const endXLoop = Math.round(toBox.x + toBox.width / 2);
    const endYLoop = toBox.y + toBox.height;
    const dropY = 72;

    const loopArrow = {
      type: "arrow",
      x: startXLoop,
      y: startYLoop,
      points: [
        [0, 0],
        [0, dropY],
        [endXLoop - startXLoop, endYLoop - startYLoop + dropY],
        [endXLoop - startXLoop, endYLoop - startYLoop],
      ],
      elbowed: true,
      start: { id: fromBox.id },
      end: { id: toBox.id },
    };
    if (spec.loopBack.label) {
      loopArrow.label = { text: String(spec.loopBack.label), fontSize: 16 };
    }
    elements.push(loopArrow);
  }

  return elements;
}

function expandCompareLayout(spec, opts = {}) {
  if (!spec.left || !spec.right) {
    throw new Error("compare 版式需要 left 和 right 字段");
  }
  const startX = 40;
  let topY = 24;
  const elements = [];

  if (spec.title) {
    elements.push(makeTitleElement(spec.title, startX, topY, opts.titleFontSize ?? 26));
    topY += 60;
  }

  const colWidth = Number(spec.columnWidth ?? opts.columnWidth ?? 410);
  const colGap = Number(spec.columnGap ?? 44);
  const headerHeight = 56;
  const headerBodyGap = 12;

  const formatBody = (side) => {
    const items = Array.isArray(side.items) ? side.items : [];
    return items.map((item) => `• ${item}`).join("\n");
  };

  const leftBodyText = formatBody(spec.left);
  const rightBodyText = formatBody(spec.right);
  const leftMetrics = estimateTextMetrics(leftBodyText, 18);
  const rightMetrics = estimateTextMetrics(rightBodyText, 18);
  const bodyHeight = Math.max(160, leftMetrics.height + 48, rightMetrics.height + 48);

  const sides = [
    { key: "left", data: spec.left, body: leftBodyText, x: startX, defaultTone: "core" },
    { key: "right", data: spec.right, body: rightBodyText, x: startX + colWidth + colGap, defaultTone: "success" },
  ];

  for (const side of sides) {
    const colors = resolveTone(side.data.tone, side.defaultTone);
    elements.push({
      type: "rectangle",
      id: `${side.key}_header`,
      x: side.x,
      y: topY,
      width: colWidth,
      height: headerHeight,
      backgroundColor: colors.backgroundColor,
      strokeColor: colors.strokeColor,
      fillStyle: "solid",
      roundness: { type: 3 },
      label: { text: String(side.data.title ?? side.key), fontSize: 20, strokeColor: DEFAULT_LABEL_COLOR },
    });

    elements.push({
      type: "rectangle",
      id: `${side.key}_body`,
      x: side.x,
      y: topY + headerHeight + headerBodyGap,
      width: colWidth,
      height: bodyHeight,
      backgroundColor: "#ffffff",
      strokeColor: colors.strokeColor,
      fillStyle: "solid",
      roundness: { type: 3 },
      label: { text: side.body || "（无条目）", fontSize: 18, strokeColor: DEFAULT_LABEL_COLOR },
    });
  }

  if (spec.summary) {
    const summaryMetrics = estimateTextMetrics(spec.summary, 18);
    const summaryHeight = Math.max(64, summaryMetrics.height + 32);
    const summaryColors = resolveTone("warn", "warn");
    elements.push({
      type: "rectangle",
      id: "compare_summary",
      x: startX,
      y: topY + headerHeight + headerBodyGap + bodyHeight + 24,
      width: colWidth * 2 + colGap,
      height: summaryHeight,
      backgroundColor: summaryColors.backgroundColor,
      strokeColor: summaryColors.strokeColor,
      fillStyle: "solid",
      roundness: { type: 3 },
      label: { text: String(spec.summary), fontSize: 18, strokeColor: DEFAULT_LABEL_COLOR },
    });
  }

  return elements;
}

function expandGridLayout(spec, opts = {}) {
  const cards = Array.isArray(spec.cards) ? spec.cards : [];
  if (cards.length === 0) {
    throw new Error("grid 版式需要非空的 cards 数组");
  }
  const columns = Math.max(1, Number(spec.columns ?? 2));
  const cardWidth = Number(spec.cardWidth ?? opts.cardWidth ?? (columns >= 3 ? 276 : 410));
  const colGap = Number(spec.colGap ?? 36);
  const rowGap = Number(spec.rowGap ?? 32);
  const startX = 40;
  let topY = 24;
  const elements = [];

  if (spec.title) {
    elements.push(makeTitleElement(spec.title, startX, topY, opts.titleFontSize ?? 26));
    topY += 60;
  }

  const rowCount = Math.ceil(cards.length / columns);
  let cursorY = topY;

  for (let r = 0; r < rowCount; r += 1) {
    const rowCards = cards.slice(r * columns, (r + 1) * columns);
    const rowHeight = rowCards.reduce((maxH, card, cIdx) => {
      const text = card.body ? `${card.title}\n${card.body}` : String(card.title ?? `卡片 ${r * columns + cIdx + 1}`);
      const metrics = estimateTextMetrics(text, 18);
      return Math.max(maxH, Number(card.height ?? Math.max(116, metrics.height + 44)));
    }, 116);

    rowCards.forEach((card, cIdx) => {
      const globalIdx = r * columns + cIdx;
      const text = card.body ? `${card.title}\n${card.body}` : String(card.title ?? `卡片 ${globalIdx + 1}`);
      const colors = resolveTone(card.tone, "core");
      elements.push({
        type: "rectangle",
        id: sanitizeId(card.id, `card_${globalIdx + 1}`),
        x: startX + cIdx * (cardWidth + colGap),
        y: cursorY,
        width: cardWidth,
        height: rowHeight,
        backgroundColor: colors.backgroundColor,
        strokeColor: colors.strokeColor,
        fillStyle: "solid",
        roundness: { type: 3 },
        label: { text, fontSize: 18, strokeColor: DEFAULT_LABEL_COLOR },
      });
    });

    cursorY += rowHeight + rowGap;
  }

  return elements;
}

function computeBoundingBox(elements) {
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;

  for (const el of elements) {
    const x = Number(el.x ?? 0);
    const y = Number(el.y ?? 0);
    let w = Number(el.width ?? 0);
    let h = Number(el.height ?? 0);

    if (el.type === "text" && (!w || !h)) {
      const m = estimateTextMetrics(el.text, el.fontSize ?? 20);
      w = w || m.width;
      h = h || m.height;
    }

    if (Array.isArray(el.points)) {
      for (const [px, py] of el.points) {
        minX = Math.min(minX, x + px);
        minY = Math.min(minY, y + py);
        maxX = Math.max(maxX, x + px);
        maxY = Math.max(maxY, y + py);
      }
      continue;
    }

    minX = Math.min(minX, x);
    minY = Math.min(minY, y);
    maxX = Math.max(maxX, x + w);
    maxY = Math.max(maxY, y + h);
  }

  if (!Number.isFinite(minX)) {
    return { minX: 0, minY: 0, maxX: 0, maxY: 0 };
  }
  return { minX, minY, maxX, maxY };
}

function expandSlidesLayout(spec) {
  const slides = Array.isArray(spec.slides) ? spec.slides : [];
  if (slides.length === 0) {
    throw new Error("slides 版式需要非空的 slides 数组");
  }

  const elements = [];
  let frameX = 0;
  const frameY = 0;
  const frameGap = 120;

  slides.forEach((slide, idx) => {
    const innerLayout = slide.layout;
    if (!innerLayout || innerLayout === "slides") {
      throw new Error(`第 ${idx + 1} 页 slide 必须指定内层 layout (flow | compare | grid)`);
    }

    const innerElements = expandSingleLayout(slide, {
      titleFontSize: 24,
      columnWidth: 400,
      cardWidth: 400,
    });
    const bbox = computeBoundingBox(innerElements);
    const contentWidth = bbox.maxX - bbox.minX;
    const contentHeight = bbox.maxY - bbox.minY;
    const padX = 40;
    const padY = 36;
    const frameWidth = Math.max(960, Math.ceil(contentWidth + padX * 2));
    const frameHeight = Math.max(540, Math.ceil(contentHeight + padY * 2));
    const frameId = sanitizeId(slide.id, `frame_${idx + 1}`);
    const frameName = slide.name ?? `${String(idx + 1).padStart(2, "0")}-${slide.title ?? "slide"}`;

    elements.push({
      type: "frame",
      id: frameId,
      name: frameName,
      x: frameX,
      y: frameY,
      width: frameWidth,
      height: frameHeight,
    });

    const offsetX = frameX + padX - bbox.minX;
    const offsetY = frameY + padY - bbox.minY;

    for (const el of innerElements) {
      const positioned = {
        ...el,
        x: Math.round((el.x ?? 0) + offsetX),
        y: Math.round((el.y ?? 0) + offsetY),
        frameId,
      };
      if (positioned.id) {
        positioned.id = `${frameId}_${positioned.id}`;
      }
      if (positioned.start?.id) {
        positioned.start = { ...positioned.start, id: `${frameId}_${positioned.start.id}` };
      }
      if (positioned.end?.id) {
        positioned.end = { ...positioned.end, id: `${frameId}_${positioned.end.id}` };
      }
      elements.push(positioned);
    }

    frameX += frameWidth + frameGap;
  });

  return elements;
}

function expandSingleLayout(spec, opts = {}) {
  switch (spec.layout) {
    case "flow":
      return expandFlowLayout(spec, opts);
    case "compare":
      return expandCompareLayout(spec, opts);
    case "grid":
      return expandGridLayout(spec, opts);
    case "slides":
      return expandSlidesLayout(spec);
    default:
      throw new Error(`不支持的 layout 类型: ${spec.layout}（可选: flow, compare, grid, slides）`);
  }
}

function expandLayout(spec) {
  return { elements: expandSingleLayout(spec) };
}

function countCjk(line) {
  const matches = line.match(CJK_LINE_RE);
  return matches ? matches.length : 0;
}

function checkTextLines(text, sourceDesc, warnings) {
  const lines = String(text ?? "").split("\n");
  for (const line of lines) {
    const cjkCount = countCjk(line);
    if (cjkCount > 12) {
      warnings.push({
        type: "long_cjk_line",
        severity: "warning",
        target: sourceDesc,
        message: `${sourceDesc} 单行包含 ${cjkCount} 个汉字（建议 ≤ 12 字并插入 \\n 换行）`,
      });
      break;
    }
  }
}

function getEdgeGap(a, b) {
  const ax1 = Number(a.x ?? 0);
  const ay1 = Number(a.y ?? 0);
  const ax2 = ax1 + Number(a.width ?? 0);
  const ay2 = ay1 + Number(a.height ?? 0);

  const bx1 = Number(b.x ?? 0);
  const by1 = Number(b.y ?? 0);
  const bx2 = bx1 + Number(b.width ?? 0);
  const by2 = by1 + Number(b.height ?? 0);

  const dx = Math.max(0, bx1 - ax2, ax1 - bx2);
  const dy = Math.max(0, by1 - ay2, ay1 - by2);
  return Math.hypot(dx, dy);
}

function precheckSkeleton(data) {
  const elements = Array.isArray(data?.elements) ? data.elements : null;
  if (!elements) {
    return {
      ok: false,
      errors: [{ type: "invalid_skeleton", severity: "error", message: "Skeleton JSON 缺少 elements 数组" }],
      warnings: [],
    };
  }

  const errors = [];
  const warnings = [];
  const idMap = new Map();
  let hasFrames = false;
  let coreShapeCount = 0;

  elements.forEach((el, index) => {
    const desc = el?.id ? `元素(${el.id})` : `元素[${index}]`;
    if (el?.type === "frame") hasFrames = true;
    if (CORE_SHAPE_TYPES.has(el?.type)) coreShapeCount += 1;

    if (el?.type === "text" && el.id !== undefined) {
      errors.push({
        type: "text_with_id",
        severity: "error",
        target: desc,
        message: `${desc} 是独立 text 元素却设置了 id="${el.id}"，会导致 CLI 跳过自动测字；请删除 id 或改用 tempId`,
      });
    }

    if (el?.id !== undefined) {
      if (idMap.has(el.id)) {
        errors.push({
          type: "duplicate_id",
          severity: "error",
          target: desc,
          message: `存在重复的 id="${el.id}"`,
        });
      } else {
        idMap.set(el.id, el);
      }
    }

    if (el?.type === "text" && el.text) {
      checkTextLines(el.text, desc, warnings);
    }
    if (el?.label?.text) {
      checkTextLines(el.label.text, desc, warnings);
    }
  });

  elements.forEach((el, index) => {
    if (el?.type !== "arrow") return;
    const desc = el?.id ? `箭头(${el.id})` : `箭头[${index}]`;
    const startId = el.start?.id;
    const endId = el.end?.id;

    if (startId && !idMap.has(startId)) {
      errors.push({
        type: "missing_arrow_target",
        severity: "error",
        target: desc,
        message: `${desc} 的 start.id="${startId}" 不存在`,
      });
    }
    if (endId && !idMap.has(endId)) {
      errors.push({
        type: "missing_arrow_target",
        severity: "error",
        target: desc,
        message: `${desc} 的 end.id="${endId}" 不存在`,
      });
    }

    const labelText = el.label?.text ? String(el.label.text) : "";
    if (startId && endId && idMap.has(startId) && idMap.has(endId) && CJK_CHAR_RE.test(labelText)) {
      const gap = getEdgeGap(idMap.get(startId), idMap.get(endId));
      if (gap < 130) {
        warnings.push({
          type: "tight_cjk_arrow_gap",
          severity: "warning",
          target: desc,
          message: `${desc} 带有中文标签 "${labelText}"，两端形状边缘间距约 ${Math.round(gap)}px（< 130px），可能触发 label_overlap`,
        });
      }
    }
  });

  if (!hasFrames && coreShapeCount > 15) {
    warnings.push({
      type: "high_node_density",
      severity: "warning",
      target: "scene",
      message: `当前单画布包含 ${coreShapeCount} 个核心形状（建议 6–15 个），超密时建议拆分或使用多 frame 幻灯片`,
    });
  }

  return {
    ok: errors.length === 0,
    errors,
    warnings,
  };
}

function detectMode(absPath, explicitMode) {
  if (explicitMode) {
    const valid = new Set(["diagram", "mermaid", "skeleton", "layout", "excalidraw"]);
    if (!valid.has(explicitMode)) {
      throw new Error(`不支持的 --mode: ${explicitMode}`);
    }
    return { mode: explicitMode, parsedJson: absPath.endsWith(".json") ? readJsonFile(absPath).data : null };
  }

  const ext = extname(absPath).toLowerCase();
  if (ext === ".mmd" || ext === ".mermaid") {
    return { mode: "mermaid", parsedJson: null };
  }
  if (ext === ".excalidraw") {
    return { mode: "excalidraw", parsedJson: null };
  }
  if (ext === ".json") {
    const { data } = readJsonFile(absPath);
    if (typeof data?.layout === "string") {
      return { mode: "layout", parsedJson: data };
    }
    if (Array.isArray(data?.elements)) {
      return { mode: "skeleton", parsedJson: data };
    }
    if (Array.isArray(data?.nodes) || Array.isArray(data?.edges)) {
      return { mode: "diagram", parsedJson: data };
    }
    throw new Error(`无法自动识别 JSON 输入类型（缺少 layout / elements / nodes 字段）: ${absPath}`);
  }

  throw new Error(`不支持的文件扩展名: ${ext}（请使用 .json / .mmd / .excalidraw 或显式指定 --mode）`);
}

function pushOptionIfPresent(args, options, key, cliFlag = `--${key}`) {
  if (options[key] !== undefined && options[key] !== true) {
    args.push(cliFlag, String(options[key]));
  }
}

function runExcalidraw(cliArgs) {
  const res = spawnSync("excalidraw", cliArgs, { encoding: "utf8" });
  if (res.error) {
    if (res.error.code === "ENOENT") {
      throw new Error("未找到 `excalidraw` 命令，请先安装: npm install -g @excalidraw/cli");
    }
    throw res.error;
  }
  return {
    status: res.status ?? 1,
    stdout: (res.stdout ?? "").trim(),
    stderr: (res.stderr ?? "").trim(),
  };
}

function parseCheckOutput(stdout, stderr) {
  if (stdout) {
    try {
      return JSON.parse(stdout);
    } catch {
      return { rawStdout: stdout, rawStderr: stderr || undefined };
    }
  }
  return { rawStderr: stderr || undefined };
}

function appendBrowserArgs(args, options) {
  pushOptionIfPresent(args, options, "browser-path");
  pushOptionIfPresent(args, options, "fonts-url");
  pushOptionIfPresent(args, options, "timeout");
}

function resolveTheme(options, mode, scenePath) {
  if (options.theme !== undefined) {
    const normalized = String(options.theme).trim().toLowerCase();
    if (!VALID_THEMES.has(normalized)) {
      throw new Error(`不支持的 --theme: ${options.theme}（可选: dark, light）`);
    }
    return normalized;
  }

  if (mode === "excalidraw") {
    const { data } = readJsonFile(scenePath);
    if (data?.appState?.theme === "light" || data?.appState?.exportWithDarkMode === false) {
      return "light";
    }
  }

  return "dark";
}

function applySceneTheme(scenePath, theme) {
  const { data } = readJsonFile(scenePath);
  const existingAppState = data.appState && typeof data.appState === "object" ? data.appState : {};
  data.appState = {
    ...existingAppState,
    theme,
    exportWithDarkMode: theme === "dark",
  };
  writeFileSync(scenePath, `${JSON.stringify(data, null, 2)}\n`, "utf8");
}

function handleBuild(positional, options) {
  const inputPath = positional[0];
  if (!inputPath) {
    throw new Error("build 子命令缺少输入文件路径");
  }

  const absInput = resolve(inputPath);
  if (!existsSync(absInput)) {
    throw new Error(`输入文件不存在: ${absInput}`);
  }

  const { mode, parsedJson } = detectMode(absInput, options.mode);
  const outDir = resolve(options["out-dir"] ?? dirname(absInput));
  mkdirSync(outDir, { recursive: true });

  const stem = options.name ?? basename(absInput, extname(absInput));
  const scenePath = mode === "excalidraw" ? absInput : join(outDir, `${stem}.excalidraw`);
  const theme = resolveTheme(options, mode, scenePath);

  let cliInputPath = absInput;
  let precheckReport = null;
  let generatedSkeletonPath = null;
  let isSlidesLayout = false;

  if (mode === "layout") {
    const spec = parsedJson ?? readJsonFile(absInput).data;
    isSlidesLayout = spec.layout === "slides";
    const skeleton = expandLayout(spec);
    generatedSkeletonPath = join(outDir, `${stem}.skeleton.json`);
    writeFileSync(generatedSkeletonPath, `${JSON.stringify(skeleton, null, 2)}\n`, "utf8");
    cliInputPath = generatedSkeletonPath;
    precheckReport = precheckSkeleton(skeleton);
  } else if (mode === "skeleton") {
    const skeleton = parsedJson ?? readJsonFile(absInput).data;
    precheckReport = precheckSkeleton(skeleton);
  }

  if (precheckReport && !precheckReport.ok) {
    process.stdout.write(
      `${JSON.stringify(
        {
          ok: false,
          stage: "precheck",
          mode,
          input: absInput,
          skeleton: generatedSkeletonPath ?? undefined,
          precheck: precheckReport,
        },
        null,
        2
      )}\n`
    );
    process.exit(1);
  }

  if (mode !== "excalidraw") {
    let cliSubcmd = mode;
    const genArgs = [];
    if (mode === "skeleton" || mode === "layout") {
      cliSubcmd = "render";
    }
    genArgs.push(cliSubcmd, cliInputPath, "--out", scenePath);

    if (mode === "diagram" || mode === "mermaid") {
      pushOptionIfPresent(genArgs, options, "style");
      pushOptionIfPresent(genArgs, options, "title");
    }
    if (mode === "mermaid") {
      pushOptionIfPresent(genArgs, options, "node-spacing");
      pushOptionIfPresent(genArgs, options, "rank-spacing");
      if (options["no-elbow"]) genArgs.push("--no-elbow");
      pushOptionIfPresent(genArgs, options, "colors");
      pushOptionIfPresent(genArgs, options, "font-size");
    }
    appendBrowserArgs(genArgs, options);

    const genRes = runExcalidraw(genArgs);
    if (genRes.status !== 0) {
      process.stdout.write(
        `${JSON.stringify(
          {
            ok: false,
            stage: "generate_scene",
            mode,
            command: `excalidraw ${genArgs.join(" ")}`,
            stdout: genRes.stdout || undefined,
            stderr: genRes.stderr || undefined,
          },
          null,
          2
        )}\n`
      );
      process.exit(1);
    }

    applySceneTheme(scenePath, theme);
  }

  const checkArgs = ["check", scenePath];
  if (options.strict) checkArgs.push("--strict");
  appendBrowserArgs(checkArgs, options);

  const checkRes = runExcalidraw(checkArgs);
  const checkData = parseCheckOutput(checkRes.stdout, checkRes.stderr);
  const checkPassed = checkRes.status === 0;

  if (!checkPassed && !options["render-on-error"]) {
    process.stdout.write(
      `${JSON.stringify(
        {
          ok: false,
          stage: "check",
          mode,
          theme,
          scene: scenePath,
          skeleton: generatedSkeletonPath ?? undefined,
          precheck: precheckReport ?? undefined,
          check: checkData,
        },
        null,
        2
      )}\n`
    );
    process.exit(1);
  }

  const outputs = {};
  const scale = String(options.scale ?? "2");
  const exportAllFrames = Boolean(options["all-frames"] || isSlidesLayout);

  const renderCommonArgs = ["--theme", theme];
  pushOptionIfPresent(renderCommonArgs, options, "padding");
  if (options.transparent) renderCommonArgs.push("--transparent");
  appendBrowserArgs(renderCommonArgs, options);

  if (exportAllFrames) {
    const slidesDir = resolve(options["slides-dir"] ?? join(outDir, `${stem}-slides`));
    mkdirSync(slidesDir, { recursive: true });
    const frameArgs = ["render", scenePath, "--all-frames", "--out", slidesDir, "--scale", scale, ...renderCommonArgs];
    const frameRes = runExcalidraw(frameArgs);
    if (frameRes.status !== 0) {
      throw new Error(`导出 frames 失败: ${frameRes.stderr || frameRes.stdout}`);
    }
    outputs.slidesDir = slidesDir;
  } else {
    const pngPath = join(outDir, `${stem}.png`);
    const pngArgs = ["render", scenePath, "--out", pngPath, "--scale", scale, ...renderCommonArgs];
    const pngRes = runExcalidraw(pngArgs);
    if (pngRes.status !== 0) {
      throw new Error(`导出 PNG 失败: ${pngRes.stderr || pngRes.stdout}`);
    }
    outputs.png = pngPath;
  }

  if (options.svg) {
    const svgPath = join(outDir, `${stem}.svg`);
    const svgArgs = ["render", scenePath, "--out", svgPath, ...renderCommonArgs];
    const svgRes = runExcalidraw(svgArgs);
    if (svgRes.status !== 0) {
      throw new Error(`导出 SVG 失败: ${svgRes.stderr || svgRes.stdout}`);
    }
    outputs.svg = svgPath;
  }

  process.stdout.write(
    `${JSON.stringify(
      {
        ok: checkPassed,
        mode,
        theme,
        scene: scenePath,
        skeleton: generatedSkeletonPath ?? undefined,
        outputs,
        precheck: precheckReport ?? undefined,
        check: checkData,
      },
      null,
      2
    )}\n`
  );

  if (!checkPassed) {
    process.exit(1);
  }
}

function handleLayout(positional, options) {
  const inputPath = positional[0];
  if (!inputPath) {
    throw new Error("layout 子命令缺少版式 JSON 文件路径");
  }
  const { data } = readJsonFile(inputPath);
  const skeleton = expandLayout(data);
  const serialized = `${JSON.stringify(skeleton, null, 2)}\n`;

  if (options.out) {
    const outPath = resolve(options.out);
    mkdirSync(dirname(outPath), { recursive: true });
    writeFileSync(outPath, serialized, "utf8");
    process.stdout.write(`${JSON.stringify({ ok: true, out: outPath, elements: skeleton.elements.length }, null, 2)}\n`);
    return;
  }
  process.stdout.write(serialized);
}

function handlePrecheck(positional) {
  const inputPath = positional[0];
  if (!inputPath) {
    throw new Error("precheck 子命令缺少 Skeleton JSON 文件路径");
  }
  const { absPath, data } = readJsonFile(inputPath);
  const report = precheckSkeleton(data);
  process.stdout.write(`${JSON.stringify({ file: absPath, ...report }, null, 2)}\n`);
  if (!report.ok) {
    process.exit(1);
  }
}

function main() {
  try {
    const { positional, options } = parseArgs(process.argv.slice(2));
    const command = positional[0];

    if (options.help || !command) {
      printHelp();
      return;
    }

    const rest = positional.slice(1);
    if (command === "build") {
      handleBuild(rest, options);
    } else if (command === "layout") {
      handleLayout(rest, options);
    } else if (command === "precheck") {
      handlePrecheck(rest);
    } else {
      throw new Error(`未知子命令: ${command}（可选: build, layout, precheck）`);
    }
  } catch (err) {
    process.stderr.write(`${JSON.stringify({ ok: false, error: err.message }, null, 2)}\n`);
    process.exit(1);
  }
}

main();
