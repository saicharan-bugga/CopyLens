"use strict";
/* Small drawing helpers and the three charts: network, heatmap and score rings.
   No libraries: everything is plain HTML and SVG. */

const $ = id => document.getElementById(id);

// Elements are built with textContent only, so text inside a submission can never run as code.
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function svg(tag, attributes = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

const LEVELS = ["High", "Medium", "Low", "Minimal"];
const LEVEL_COLOUR = { High: "var(--critical)", Medium: "var(--serious)", Low: "var(--warning)", Minimal: "var(--good)" };
const LEVEL_ICON = { High: "!", Medium: "▲", Low: "•", Minimal: "✓" };
// One blue hue from faint to strong; the dark theme runs the other way.
const RAMP = {
  light: ["#eef4fb", "#cce3fd", "#9dc8f7", "#6aabf1", "#2370cd", "#0f4a96"],
  dark: ["#1b2430", "#0e3d7e", "#1757ac", "#2370cd", "#6aabf1", "#b6d5f8"],
};

const strengthOf = pair => Math.min(100, Math.round(pair.score + pair.reworded / 2));
const theme = () => document.documentElement.dataset.theme === "dark" ? "dark" : "light";

function rampStep(value) {
  if (value <= 0) return 0;
  return value < 20 ? 1 : value < 40 ? 2 : value < 60 ? 3 : value < 80 ? 4 : 5;
}

function describe(pair) {
  return `${pair.a} and ${pair.b}\n${pair.score}% copied, ${pair.reworded}% reworded (${pair.level})`;
}

function tooltip(node, text) {
  const box = $("tooltip");
  node.addEventListener("pointermove", event => {
    box.textContent = text;
    box.hidden = false;
    box.style.left = Math.min(event.clientX + 14, innerWidth - box.offsetWidth - 8) + "px";
    box.style.top = (event.clientY + 16) + "px";
  });
  node.addEventListener("pointerleave", () => { box.hidden = true; });
}

/* ---------- Network: files are dots, shared text pulls them together ---------- */

// A tiny force simulation: all dots push apart, linked dots pull together.
function layout(count, links, width, height) {
  const points = Array.from({ length: count }, (_, i) => ({
    x: width / 2 + Math.cos(2 * Math.PI * i / count) * height / 3,
    y: height / 2 + Math.sin(2 * Math.PI * i / count) * height / 3,
  }));
  const ideal = Math.sqrt(width * height / count) * 0.75;
  for (let round = 0; round < 300; round++) {
    const heat = 14 * (1 - round / 300) + 0.5;
    const move = points.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < count; i++) {
      for (let j = i + 1; j < count; j++) {
        const dx = points[i].x - points[j].x, dy = points[i].y - points[j].y;
        const distance = Math.hypot(dx, dy) || 1;
        const push = ideal * ideal / distance;
        move[i].x += dx / distance * push; move[i].y += dy / distance * push;
        move[j].x -= dx / distance * push; move[j].y -= dy / distance * push;
      }
    }
    for (const link of links) {
      const a = points[link.i], b = points[link.j];
      const dx = a.x - b.x, dy = a.y - b.y;
      const distance = Math.hypot(dx, dy) || 1;
      const pull = distance * distance / ideal * (0.4 + link.strength / 100);
      move[link.i].x -= dx / distance * pull; move[link.i].y -= dy / distance * pull;
      move[link.j].x += dx / distance * pull; move[link.j].y += dy / distance * pull;
    }
    points.forEach((p, i) => {
      move[i].x += (width / 2 - p.x) * 1.4;   // gentle pull to the middle
      move[i].y += (height / 2 - p.y) * 2.2;
      const length = Math.hypot(move[i].x, move[i].y) || 1;
      p.x = Math.max(70, Math.min(width - 70, p.x + move[i].x / length * Math.min(length, heat)));
      p.y = Math.max(30, Math.min(height - 42, p.y + move[i].y / length * Math.min(length, heat)));
    });
  }
  return points;
}

function drawNetwork(report, openPair) {
  const names = report.files;
  if (names.length < 2 || names.length > 60) {
    $("network").replaceChildren(el("p", names.length < 2
      ? "At least two comparable files are needed to draw the network."
      : "Too many files for a readable network. Use the ranked list below.", "empty"));
    return;
  }
  const width = 1000, height = 480;
  const index = new Map(names.map((name, i) => [name, i]));
  const links = report.pairs.filter(p => strengthOf(p) >= 10)
    .map(pair => ({ pair, i: index.get(pair.a), j: index.get(pair.b), strength: strengthOf(pair) }));
  const points = layout(names.length, links, width, height);
  const worst = names.map(() => "Minimal");
  for (const { pair, i, j } of links) {
    for (const n of [i, j]) {
      if (LEVELS.indexOf(pair.level) < LEVELS.indexOf(worst[n])) worst[n] = pair.level;
    }
  }

  const root = svg("svg", { viewBox: `0 0 ${width} ${height}`, role: "group", "aria-label": "Network of similar files" });
  const colours = RAMP[theme()];
  const edges = links.slice().reverse().map(link => {   // strongest drawn last, on top
    const line = svg("line", { class: "edge", stroke: colours[Math.max(2, rampStep(link.strength))],
      "stroke-width": 1.5 + link.strength / 13 });
    const hit = svg("line", { class: "edge-hit", tabindex: 0, role: "button", "aria-label": describe(link.pair) });
    hit.addEventListener("click", () => openPair(link.pair));
    hit.addEventListener("keydown", e => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openPair(link.pair); }
    });
    tooltip(hit, describe(link.pair) + "\nClick to compare");
    root.append(line, hit);
    return { ...link, line, hit };
  });

  const nodes = names.map((name, i) => {
    const group = svg("g", { class: "node" });
    group.append(
      svg("circle", { r: 15, fill: LEVEL_COLOUR[worst[i]] }),
      svg("text", { class: "mark" + (worst[i] === "High" ? " light" : ""), "text-anchor": "middle", y: 4 }, LEVEL_ICON[worst[i]]),
      svg("text", { "text-anchor": "middle", y: 32 }, name.length > 22 ? "…" + name.slice(-20) : name));
    tooltip(group, `${name}\nHighest level: ${worst[i]}`);
    root.append(group);
    return group;
  });

  function place() {
    nodes.forEach((g, i) => g.setAttribute("transform", `translate(${points[i].x} ${points[i].y})`));
    for (const edge of edges) {
      for (const line of [edge.line, edge.hit]) {
        line.setAttribute("x1", points[edge.i].x); line.setAttribute("y1", points[edge.i].y);
        line.setAttribute("x2", points[edge.j].x); line.setAttribute("y2", points[edge.j].y);
      }
    }
  }

  function focus(i) {   // fade everything that is not connected to file i
    const near = new Set([i]);
    for (const e of edges) {
      const linked = i === null || e.i === i || e.j === i;
      e.line.classList.toggle("dim", !linked);
      if (linked) { near.add(e.i); near.add(e.j); }
    }
    nodes.forEach((g, n) => g.classList.toggle("dim", i !== null && !near.has(n)));
  }

  nodes.forEach((group, i) => {
    let dragging = false;
    group.addEventListener("pointerenter", () => focus(i));
    group.addEventListener("pointerleave", () => { if (!dragging) focus(null); });
    group.addEventListener("pointerdown", e => { dragging = true; group.setPointerCapture(e.pointerId); });
    group.addEventListener("pointerup", () => { dragging = false; });
    group.addEventListener("pointercancel", () => { dragging = false; });
    group.addEventListener("pointermove", e => {
      if (!dragging) return;
      const spot = new DOMPoint(e.clientX, e.clientY).matrixTransform(root.getScreenCTM().inverse());
      points[i].x = Math.max(20, Math.min(width - 20, spot.x));
      points[i].y = Math.max(20, Math.min(height - 40, spot.y));
      place();
    });
  });

  place();
  $("network").replaceChildren(root);
}

/* ---------- Heatmap: every file against every file ---------- */

function drawHeatmap(report, openPair) {
  const names = report.files;
  if (names.length < 2 || names.length > 40) {
    $("heatmap").replaceChildren(el("p", names.length < 2
      ? "At least two comparable files are needed."
      : "The heatmap is shown for up to 40 files. Use the ranked list below.", "empty"));
    return;
  }
  const lookup = new Map();
  for (const p of report.pairs) {
    lookup.set(JSON.stringify([p.a, p.b]), p);
    lookup.set(JSON.stringify([p.b, p.a]), p);
  }
  const colours = RAMP[theme()];
  const table = el("table"), head = el("thead"), body = el("tbody"), top = el("tr");
  top.append(el("th"), ...names.map((name, i) => { const th = el("th", i + 1); th.title = name; return th; }));
  head.append(top);
  names.forEach((name, i) => {
    const row = el("tr");
    row.append(el("th", `${name}  ${i + 1}`));
    for (const other of names) {
      const cell = el("td"), pair = lookup.get(JSON.stringify([name, other]));
      if (!pair) {
        cell.append(el("span", undefined, "self"));
      } else {
        const value = strengthOf(pair), step = rampStep(value);
        const button = el("button", value, "cell");
        button.type = "button";
        button.style.background = colours[step];
        const strong = theme() === "dark" ? step < 4 : step >= 4;
        button.style.color = strong ? "#fff" : "#0b0b0b";
        button.setAttribute("aria-label", describe(pair));
        button.addEventListener("click", () => openPair(pair));
        tooltip(button, describe(pair));
        cell.append(button);
      }
      row.append(cell);
    }
    body.append(row);
  });
  table.append(head, body);
  $("heatmap").replaceChildren(table);
}

function drawLegend(showingMap) {
  if (showingMap) {
    const ramp = el("i", undefined, "ramp");
    ramp.style.background = `linear-gradient(90deg, ${RAMP[theme()].join(", ")})`;
    const item = el("span");
    item.append("No match", ramp, "Strong match");
    $("legend").replaceChildren(item);
    return;
  }
  const items = LEVELS.map(level => {
    const item = el("span"), dot = el("i", undefined, "dot");
    dot.style.background = LEVEL_COLOUR[level];
    item.append(dot, `${LEVEL_ICON[level]} ${level}`);
    return item;
  });
  items.push(el("span", "Thicker line = stronger match. Drag a dot to rearrange."));
  $("legend").replaceChildren(...items);
}

/* ---------- Score ring ---------- */

function ring(value, label, style) {
  const radius = 32, around = 2 * Math.PI * radius;
  const picture = svg("svg", { width: 84, height: 84, viewBox: "0 0 84 84", "aria-hidden": "true" });
  const arc = svg("circle", { class: "value", cx: 42, cy: 42, r: radius, transform: "rotate(-90 42 42)",
    "stroke-dasharray": around, "stroke-dashoffset": around });
  if (!value) arc.style.display = "none";
  picture.append(svg("circle", { class: "track", cx: 42, cy: 42, r: radius }), arc,
    svg("text", { x: 42, y: 48, "text-anchor": "middle" }, value + "%"));
  requestAnimationFrame(() => requestAnimationFrame(() =>
    arc.setAttribute("stroke-dashoffset", around * (1 - value / 100))));
  const box = el("div", undefined, "ring " + style);
  box.append(picture, el("span", label));
  return box;
}
