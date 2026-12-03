"use strict";
/* Page behaviour: sending files to Python and showing the report. */

const MAX_ROWS = 100;
// On this computer the page talks to app.py. Anywhere else it is the hosted website,
// which accepts smaller uploads and cannot read folders from the visitor's disk.
const HOSTED = !["127.0.0.1", "localhost"].includes(location.hostname);
const MAX_UPLOAD = (HOSTED ? 3 : 28) * 1024 * 1024;
const VERDICT = {
  High: "Strong overlap. Read both files carefully.",
  Medium: "A noticeable amount is shared. Worth a review.",
  Low: "A little is shared. It may be quoting or coincidence.",
  Minimal: "No meaningful overlap found.",
};

let report = null;
let busy = false;
let unreadable = [];
let levelFilter = "All";
let current = 0;   // position of the pair open in the review window
let hit = -1;      // match selected inside the review window

function status(message, isError) {
  $("status").textContent = message;
  $("status").className = isError ? "error" : "";
}

const settings = () => ({
  phrase_length: $("phrase").value,
  min_words: $("min").value,
  ignore_common: $("common").checked,
  question: $("question").value,
});

/* ---------- Talking to the Python program ---------- */

function showProgress() {
  const steps = [...$("progress").querySelectorAll("li")];
  let at = 0;
  const mark = () => steps.forEach((s, i) => s.className = i < at ? "done" : i === at ? "now" : "");
  mark();
  $("progress").hidden = false;
  const timer = setInterval(() => { at = Math.min(at + 1, steps.length - 1); mark(); }, 280);
  return () => { clearInterval(timer); $("progress").hidden = true; };
}

async function run(makeBody) {
  if (busy) return;
  busy = true;
  unreadable = [];
  status("");
  $("results").hidden = true;
  document.querySelectorAll(".needs-results").forEach(a => a.hidden = true);
  const stop = showProgress();
  const started = performance.now();
  try {
    const body = await makeBody();
    const response = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...body, settings: settings() }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    const seconds = (performance.now() - started) / 1000;
    await new Promise(done => setTimeout(done, Math.max(0, 900 - seconds * 1000)));
    report = data;
    show();
    status(`Finished in ${seconds.toFixed(1)} seconds.`);
    $("overview").scrollIntoView();
  } catch (error) {
    status(error instanceof TypeError ? "Cannot reach the program. Is app.py still running?" : error.message, true);
  } finally {
    stop();
    busy = false;
  }
}

function toBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1] || "");
    reader.onerror = () => reject(new Error("Could not read " + file.name));
    reader.readAsDataURL(file);
  });
}

// items: list of { file, name }
function upload(items) {
  if (!items.length) return;
  run(async () => {
    if (items.reduce((sum, item) => sum + item.file.size, 0) > MAX_UPLOAD)
      throw new Error(HOSTED
        ? "The website accepts about 3 MB at a time. Run CopyLens on your computer for larger folders."
        : "These files are too large together. Use the folder path box instead.");
    const files = [];
    for (const { file, name } of items) {
      try {
        files.push({ name, data: await toBase64(file) });
      } catch {
        unreadable.push(name);
      }
    }
    return { source: "upload", files };
  });
}

function fromInput(input) {
  const items = [...input.files].map(file => ({ file, name: file.webkitRelativePath || file.name }));
  input.value = "";
  upload(items);
}

/* ---------- Drag and drop (including whole folders) ---------- */

async function walk(entry, found) {
  if (found.length > 300) return;
  if (entry.isFile) {
    const file = await new Promise((ok, fail) => entry.file(ok, fail));
    found.push({ file, name: entry.fullPath.replace(/^\//, "") });
    return;
  }
  const reader = entry.createReader();
  for (;;) {   // folders are handed over in batches
    const batch = await new Promise((ok, fail) => reader.readEntries(ok, fail));
    if (!batch.length) return;
    for (const child of batch) await walk(child, found);
  }
}

async function dropped(event) {
  event.preventDefault();
  $("drop").classList.remove("over");
  const entries = [...event.dataTransfer.items].map(i => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  const plain = [...event.dataTransfer.files].map(file => ({ file, name: file.name }));
  if (!entries.length) return upload(plain);
  try {
    const found = [];
    for (const entry of entries) await walk(entry, found);
    if (!found.length) return status("That folder has no files in it.", true);
    upload(found);
  } catch {
    status("The dropped items could not be opened. Try the Choose folder button.", true);
  }
}

/* ---------- Showing the report ---------- */

const needsReview = pair => pair.level === "High" || pair.level === "Medium";

function countUp(node, target, suffix) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    node.textContent = target + suffix;
    return;
  }
  const start = performance.now();
  const tick = now => {
    const part = Math.min(1, (now - start) / 700);
    node.textContent = Math.round(target * part) + suffix;
    if (part < 1) requestAnimationFrame(tick);
  };
  node.textContent = "0" + suffix;
  requestAnimationFrame(tick);
}

function stat(label, value, detail, suffix = "", alert = false) {
  const box = el("div", undefined, "stat" + (alert ? " alert" : ""));
  const number = el("b");
  box.append(el("span", label), number, el("small", detail));
  countUp(number, value, suffix);
  return box;
}

function note(kind, icon, title, lines) {
  if (!lines.length) return;
  const box = el("div", undefined, "note " + kind);
  const heading = el("h3", title), badge = el("i", icon), list = el("ul");
  badge.setAttribute("aria-hidden", "true");
  heading.prepend(badge);
  lines.forEach(line => list.append(el("li", line)));
  box.append(heading, list);
  $("notes").append(box);
}

function show() {
  $("results").hidden = false;
  document.querySelectorAll(".needs-results").forEach(a => a.hidden = false);
  $("search").value = "";
  levelFilter = "All";

  const flagged = report.pairs.filter(needsReview).length;
  const highest = report.pairs.length ? Math.max(...report.pairs.map(strengthOf)) : 0;
  $("headline").textContent = report.compared < 2 ? "Not enough files to compare"
    : flagged ? `${flagged} of ${report.pairs.length} pair${report.pairs.length === 1 ? "" : "s"} ${flagged === 1 ? "needs" : "need"} a closer look`
    : "No pair needs a closer look";
  $("stats").replaceChildren(
    stat("Files compared", report.compared, `out of ${report.total_files} found`),
    stat("Pairs checked", report.pairs.length, "every file against every other"),
    stat("Pairs to review", flagged, "High or Medium level", "", flagged > 0),
    stat("Strongest match", highest, "copied + half of reworded", "%"));

  $("notes").replaceChildren();
  if (report.compared < 2) note("warning", "?", "Nothing to compare", ["At least two files with enough text are needed."]);
  note("critical", "!", "Possible attempts to hide copying", report.disguise_warnings.map(w => `${w.name}: ${w.detail}`));
  note("serious", "▲", "Groups sharing text", report.groups.map(g => g.join(", ")));
  note("warning", "•", "Set aside to avoid false alarms", report.set_aside.map(f => `${f.name}: ${f.reason}`));
  note("warning", "=", "Short files that are identical", report.identical_short.map(g => g.join(" = ")));
  note("", "×", "Could not be read", [
    ...report.skipped.map(f => `${f.name}: ${f.reason}`),
    ...unreadable.map(name => `${name}: The browser could not open this file`),
  ]);
  if (report.common_ignored) note("", "i", "Common text", ["Phrases found in almost every submission were not counted."]);

  drawCharts();
  showFilters();
  showList();
}

function drawCharts() {
  const showingMap = !$("heatmap").hidden;
  drawNetwork(report, openPair);
  drawHeatmap(report, openPair);
  drawLegend(showingMap);
}

function chooseView(map) {
  $("heatmap").hidden = !map;
  $("network").hidden = map;
  $("tabMap").setAttribute("aria-pressed", map);
  $("tabNetwork").setAttribute("aria-pressed", !map);
  drawLegend(map);
}

function showFilters() {
  $("filters").replaceChildren(...["All", ...LEVELS].map(level => {
    const count = level === "All" ? report.pairs.length : report.pairs.filter(p => p.level === level).length;
    const button = el("button", `${level} (${count})`);
    button.type = "button";
    button.setAttribute("aria-pressed", level === levelFilter);
    button.addEventListener("click", () => {
      levelFilter = level;
      showFilters();
      showList();
      $("filters").querySelector('[aria-pressed="true"]').focus();
    });
    return button;
  }));
}

function meter(label, value, style) {
  const box = el("div", undefined, "meter " + style);
  const track = el("div"), fill = el("i");
  fill.style.width = value + "%";
  track.append(fill);
  box.append(el("span", label), track, el("b", value + "%"));
  return box;
}

function showList() {
  const wanted = $("search").value.trim().toLowerCase();
  const rows = [];
  let matching = 0;
  report.pairs.forEach((pair, i) => {
    if (levelFilter !== "All" && pair.level !== levelFilter) return;
    if (!`${pair.a} ${pair.b}`.toLowerCase().includes(wanted)) return;
    if (++matching > MAX_ROWS) return;
    const row = el("div", undefined, "pair");
    const who = el("div"), names = el("div", pair.a, "names");
    names.append(el("span", "↔"), pair.b);
    who.append(names, el("div", `Longest run ${pair.longest} words · vocabulary ${pair.vocabulary}%`, "detail"));
    const meters = el("div");
    meters.append(meter("Copied", pair.score, ""), meter("Reworded", pair.reworded, "soft"));
    const decision = reviewOf(pair).decision;
    if (decision) names.append(el("em", DECISIONS[decision], "decided " + decision));
    const button = el("button", "Compare", "btn small");
    button.type = "button";
    button.addEventListener("click", () => openPair(pair));
    row.append(el("div", i + 1, "rank"), who, meters, el("span", pair.level, "level " + pair.level), button);
    rows.push(row);
  });
  if (!rows.length) rows.push(el("p", "No pairs match this filter.", "empty"));
  $("list").replaceChildren(...rows);
  $("more").textContent = matching > MAX_ROWS
    ? `Showing the top ${MAX_ROWS} of ${matching} pairs. Search by name, or download the CSV for all.` : "";
}

/* ---------- Side-by-side review ---------- */

function openPair(pair) {
  current = report.pairs.indexOf(pair);
  $("tooltip").hidden = true;
  if (!$("viewer").open) $("viewer").showModal();
  $("viewTitle").textContent = `#${current + 1}  ${pair.a}  ↔  ${pair.b}`;
  $("rings").replaceChildren(ring(pair.score, "Copied", ""), ring(pair.reworded, "Reworded", "soft"),
    ring(pair.vocabulary, "Vocabulary", "faint"));
  $("verdict").replaceChildren(el("span", pair.level, "level " + pair.level), "  " + VERDICT[pair.level]);
  $("why").textContent = pair.explanation;
  showText("A", pair, "a");
  showText("B", pair, "b");
  showDecision(pair, showList);
  $("prevPair").disabled = current === 0;
  $("nextPair").disabled = current === report.pairs.length - 1;
  hit = -1;
  const total = pair.passages.length + pair.reworded_passages.length;
  $("hitCount").textContent = total ? `${total} match${total === 1 ? "" : "es"}` : "No matches";
  $("prevHit").disabled = $("nextHit").disabled = !total;
}

// Python counts an emoji as one character but a JavaScript string counts two.
// Array.from splits the same way Python does, so highlight positions line up.
function showText(side, pair, key) {
  const name = pair[key];
  const chars = Array.from(report.texts[name]);
  const exact = pair.passages.map((p, i) => ({ p, style: "c" + (i % 5) }));
  const reworded = pair.reworded_passages.map(p => ({ p, style: "reworded" }));
  const all = [...exact, ...reworded]
    .map(({ p, style }, id) => ({ id, style, from: p[key][0], to: p[key][1] }));
  const spans = withoutOverlap(all.slice(0, exact.length), all.slice(exact.length));
  const parts = [];
  let at = 0;
  for (const s of spans) {
    parts.push(chars.slice(at, s.from).join(""));
    const mark = el("mark", chars.slice(s.from, s.to).join(""), s.style);
    mark.dataset.id = s.id;
    mark.tabIndex = 0;
    mark.title = s.style === "reworded" ? "Reworded sentence" : "Copied passage";
    mark.addEventListener("click", () => selectMatch(s.id));
    mark.addEventListener("keydown", e => { if (e.key === "Enter") selectMatch(s.id); });
    parts.push(mark);
    at = s.to;
  }
  parts.push(chars.slice(at).join(""));
  $("name" + side).textContent = name;
  $("text" + side).replaceChildren(...parts);
  $("text" + side).scrollTop = 0;
}

// A reworded sentence may contain a short exact copy. Cut it into the pieces around
// the copy, so every character is shown exactly once.
function withoutOverlap(exact, reworded) {
  const copies = exact.slice().sort((x, y) => x.from - y.from);
  const pieces = [];
  for (const s of reworded) {
    let from = s.from;
    for (const c of copies) {
      if (c.to <= from || c.from >= s.to) continue;
      if (c.from > from) pieces.push({ ...s, from, to: c.from });
      from = c.to;
    }
    if (from < s.to) pieces.push({ ...s, from });
  }
  return [...copies, ...pieces].sort((x, y) => x.from - y.from);
}

// Match ids in the order they appear in the first file (a cut sentence counts once).
const matchOrder = () => [...new Set([...$("textA").querySelectorAll("mark")].map(m => Number(m.dataset.id)))];

function selectMatch(id) {
  hit = matchOrder().indexOf(id);
  document.querySelectorAll("mark.active").forEach(m => m.classList.remove("active"));
  for (const box of [$("textA"), $("textB")]) {
    const targets = box.querySelectorAll(`mark[data-id="${id}"]`);
    targets.forEach(target => target.classList.add("active"));
    box.scrollTo({ top: targets[0].offsetTop - 60, behavior: "smooth" });
  }
  $("hitCount").textContent = `Match ${hit + 1} of ${matchOrder().length}`;
}

function step(direction) {
  const order = matchOrder();
  if (!order.length) return;
  const next = hit < 0 ? (direction > 0 ? 0 : order.length - 1) : (hit + direction + order.length) % order.length;
  selectMatch(order[next]);
}

/* ---------- Export ---------- */

function downloadCsv() {
  // Quote every cell, and stop spreadsheets from treating a file name as a formula.
  const cell = v => `"${String(v).replace(/^[=+\-@]/, "'$&").replace(/"/g, '""')}"`;
  const lines = [["Rank", "File A", "File B", "Copied %", "Share of A %", "Share of B %",
    "Reworded %", "Vocabulary %", "Matched words", "Longest run", "Level", "Decision", "Note"]];
  report.pairs.forEach((p, i) => lines.push([i + 1, p.a, p.b, p.score, p.share_a, p.share_b,
    p.reworded, p.vocabulary, p.matched_words, p.longest, p.level,
    DECISIONS[reviewOf(p).decision] || "", reviewOf(p).note]));
  const blob = new Blob(["﻿" + lines.map(l => l.map(cell).join(",")).join("\r\n")], { type: "text/csv" });
  const link = el("a");
  link.href = URL.createObjectURL(blob);
  link.download = "copylens-report.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}

/* ---------- Honest wording for the hosted website ---------- */

if (HOSTED) {
  $("pathRow").hidden = true;
  $("privacy").textContent = "or choose them yourself. Files are sent to the server for analysis and not saved. Up to 3 MB.";
  $("privacyChip").textContent = "Files are not saved";
}

/* ---------- Wiring up the buttons ---------- */

$("folder").addEventListener("change", e => fromInput(e.target));
$("files").addEventListener("change", e => fromInput(e.target));
$("sample").addEventListener("click", () => run(async () => ({ source: "sample" })));
$("scan").addEventListener("click", () => run(async () => ({ source: "folder", path: $("path").value })));
$("path").addEventListener("keydown", e => { if (e.key === "Enter") $("scan").click(); });
$("phrase").addEventListener("input", () => $("phraseOut").textContent = $("phrase").value + " words");
$("search").addEventListener("input", showList);
$("tabNetwork").addEventListener("click", () => chooseView(false));
$("tabMap").addEventListener("click", () => chooseView(true));
$("csv").addEventListener("click", downloadCsv);
$("print").addEventListener("click", () => window.print());
$("printView").addEventListener("click", () => {
  document.body.classList.add("print-view");
  window.print();
});
addEventListener("afterprint", () => document.body.classList.remove("print-view"));
$("close").addEventListener("click", () => $("viewer").close());
$("viewer").addEventListener("close", () => $("tooltip").hidden = true);
$("prevPair").addEventListener("click", () => openPair(report.pairs[current - 1]));
$("nextPair").addEventListener("click", () => openPair(report.pairs[current + 1]));
$("prevHit").addEventListener("click", () => step(-1));
$("nextHit").addEventListener("click", () => step(1));

// Keyboard shortcuts in the review window: arrows for matches, [ and ] for pairs.
$("viewer").addEventListener("keydown", e => {
  if (e.target.matches("input, textarea")) return;
  const action = { ArrowRight: "nextHit", ArrowLeft: "prevHit", "]": "nextPair", "[": "prevPair" }[e.key];
  if (action) { e.preventDefault(); $(action).click(); }
});

// A link ending in #demo opens straight into the sample results.
if (location.hash === "#demo") $("sample").click();

// Without these, dropping a file outside the box would make the browser leave the page.
addEventListener("dragover", e => e.preventDefault());
addEventListener("drop", e => e.preventDefault());
$("drop").addEventListener("dragover", () => $("drop").classList.add("over"));
$("drop").addEventListener("dragleave", e => { if (!$("drop").contains(e.relatedTarget)) $("drop").classList.remove("over"); });
$("drop").addEventListener("drop", dropped);
