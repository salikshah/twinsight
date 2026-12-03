from __future__ import annotations

import base64
import html
import json
from pathlib import Path
from string import Template

TEMPLATE = Template(r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>TwinSight audit</title>
<style>
  :root { --bg:#0b0d11; --surface:#14171d; --line:#262b33; --text:#eef1f5;
          --muted:#98a2b0; --accent:#5b8cff; --bad:#e05a5a; }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:var(--bg); color:var(--text); font:14px/1.5 system-ui, sans-serif; }
  header { position:sticky; top:0; display:flex; gap:8px 16px; align-items:center;
           flex-wrap:wrap; padding:10px 16px; background:var(--surface);
           border-bottom:1px solid var(--line); }
  .grow { flex:1; }
  .pill { font-variant-numeric:tabular-nums; color:var(--muted); white-space:nowrap; }
  main { padding:16px; max-width:1600px; margin:0 auto; }
  .imgs { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
  figure { background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:8px; }
  figure img { width:100%; height:auto; display:block; border-radius:4px; }
  figcaption { color:var(--muted); font-size:12px; padding-top:6px; }
  .prompt { background:var(--surface); border:1px solid var(--line); border-radius:8px;
            padding:12px 14px; margin:12px 0; }
  .prompt b { color:var(--accent); }
  .q { display:flex; align-items:center; gap:10px; padding:8px 0; border-bottom:1px solid var(--line); }
  .q span { flex:1; }
  button { font:inherit; padding:10px 14px; min-height:44px; border-radius:6px; cursor:pointer;
           background:var(--surface); color:var(--text); border:1px solid var(--line); }
  button[aria-pressed="true"] { background:var(--accent); border-color:var(--accent); color:#0b0d11; }
  button:hover { border-color:var(--accent); }
  button:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .shot { display:block; width:100%; padding:0; min-height:0; border:0; background:none;
          cursor:zoom-in; border-radius:4px; }
  .shot:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
  .zoom { position:fixed; inset:0; z-index:20; display:none; align-items:center;
          justify-content:center; padding:56px 16px 16px; background:var(--bg); }
  .zoom[data-open="true"] { display:flex; }
  .zoom img { max-width:100%; max-height:100%; width:auto; height:auto; }
  .zoom .close { position:absolute; top:12px; right:12px; }
  .row { display:flex; gap:10px; align-items:center; margin-top:12px; flex-wrap:wrap; }
  select, textarea { font:inherit; background:var(--surface); color:var(--text);
                     border:1px solid var(--line); border-radius:6px; padding:6px 8px; }
  textarea { flex:1; min-width:240px; resize:vertical; }
  kbd { background:#22262e; border:1px solid var(--line); border-radius:4px; padding:1px 5px; }
  .bar { height:4px; background:var(--line); border-radius:2px; overflow:hidden;
         flex:0 1 180px; min-width:80px; }
  .bar > i { display:block; height:100%; background:var(--accent); width:0; }
  @media (max-width:720px) {
    header { padding:10px 12px; }
    .bar { order:10; flex:1 1 100%; }
    .imgs { grid-template-columns:1fr; }
    main { padding:12px; }
    .q { align-items:flex-start; }
  }
</style></head><body>
<header>
  <h1 style="font-size:15px;font-weight:700;margin:0">TwinSight audit</h1>
  <span class="pill" id="counter" aria-live="polite">1 / $n</span>
  <div class="bar" aria-hidden="true"><i id="fill"></i></div>
  <span class="grow"></span>
  <label>rater <input id="rater" value="$rater" size="6"
     style="background:var(--surface);border:1px solid var(--line);border-radius:6px;
            color:var(--text);padding:4px 6px;font:inherit"></label>
  <button id="export">Export annotations</button>
</header>
<main>
  <div class="imgs">
    <figure>
      <button class="shot" data-shot="imgA" aria-label="Enlarge screenshot A">
        <img id="imgA" alt="Screenshot A of the current pair"></button>
      <figcaption>A</figcaption></figure>
    <figure>
      <button class="shot" data-shot="imgB" aria-label="Enlarge screenshot B">
        <img id="imgB" alt="Screenshot B of the current pair"></button>
      <figcaption>B</figcaption></figure>
  </div>
  <div class="prompt">
    <div><b>Task:</b> <span id="instruction"></span></div>
    <div><b>Target:</b> <span id="ask"></span></div>
  </div>
  <div class="q" role="group" aria-labelledby="q1-label">
    <span id="q1-label">Q1 — Do both screenshots show the same screen at the same size?</span>
    <button data-q="q1" data-v="1" aria-pressed="false">Yes</button><button data-q="q1"
      data-v="0" aria-pressed="false">No</button></div>
  <div class="q" role="group" aria-labelledby="q2-label">
    <span id="q2-label">Q2 — Does the visible difference between A and B unambiguously support
    the stated answer?</span>
    <button data-q="q2" data-v="1" aria-pressed="false">Yes</button><button data-q="q2"
      data-v="0" aria-pressed="false">No</button></div>
  <div class="q" role="group" aria-labelledby="q3-label">
    <span id="q3-label">Q3 — Is the target unambiguous — exactly one element matches?</span>
    <button data-q="q3" data-v="1" aria-pressed="false">Yes</button><button data-q="q3"
      data-v="0" aria-pressed="false">No</button></div>
  <div class="row">
    <label>Defect
      <select id="defect">
        <option>NONE</option><option>BLANK</option><option>CLIPPED</option>
        <option>OVERLAP</option><option>MISMATCH</option><option>OTHER</option>
      </select></label>
    <label style="flex:1">Note
      <textarea id="note" rows="1" placeholder="Optional (not scored)"
        style="width:100%"></textarea></label>
  </div>
  <div class="row">
    <button id="prev">← Previous</button>
    <button id="next">Next →</button>
    <span class="pill"><kbd>1</kbd>/<kbd>0</kbd> answer, <kbd>j</kbd>/<kbd>k</kbd> move,
      <kbd>e</kbd> export</span>
  </div>
</main>
<div class="zoom" id="zoom" data-open="false" role="dialog" aria-modal="true"
     aria-label="Enlarged screenshot">
  <button class="close" id="zoom-close">Close</button>
  <img id="zoom-img" alt="">
</div>
<script>
const PAIRS = $pairs;
const KEY = "twinsight-audit-$dataset";
let idx = 0;
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { state = {}; }

function cur() { return PAIRS[idx]; }
function persist() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
}
function render() {
  const p = cur();
  document.getElementById("imgA").src = p.a;
  document.getElementById("imgB").src = p.b;
  document.getElementById("instruction").textContent = p.instruction;
  document.getElementById("ask").textContent = p.ask;
  document.getElementById("defect").value = state[p.pair_id]?.defect || "NONE";
  document.getElementById("note").value = state[p.pair_id]?.note || "";
  document.getElementById("counter").textContent = (idx + 1) + " / " + PAIRS.length;
  document.getElementById("fill").style.width = (100 * (idx + 1) / PAIRS.length) + "%";
  document.querySelectorAll("button[data-q]").forEach(b => {
    const v = state[p.pair_id]?.[b.dataset.q];
    b.setAttribute("aria-pressed", String(v === Number(b.dataset.v)));
  });
}
function answer(q, v) {
  const p = cur();
  state[p.pair_id] = Object.assign({pair_id: p.pair_id}, state[p.pair_id] || {});
  state[p.pair_id][q] = v;
  persist(); render();
}
document.querySelectorAll("button[data-q]").forEach(b =>
  b.addEventListener("click", () => answer(b.dataset.q, Number(b.dataset.v))));
document.getElementById("defect").addEventListener("change", e => {
  const p = cur();
  state[p.pair_id] = Object.assign({pair_id: p.pair_id}, state[p.pair_id] || {});
  state[p.pair_id].defect = e.target.value; persist();
});
document.getElementById("note").addEventListener("change", e => {
  const p = cur();
  state[p.pair_id] = Object.assign({pair_id: p.pair_id}, state[p.pair_id] || {});
  state[p.pair_id].note = e.target.value; persist();
});
document.getElementById("next").addEventListener("click", () => {
  if (idx < PAIRS.length - 1) { idx++; render(); }
});
document.getElementById("prev").addEventListener("click", () => {
  if (idx > 0) { idx--; render(); }
});
document.getElementById("export").addEventListener("click", () => {
  const rater = document.getElementById("rater").value || "r1";
  const annotations = PAIRS
    .filter(p => state[p.pair_id])
    .map(p => Object.assign({rater}, state[p.pair_id]));
  const blob = new Blob([JSON.stringify({dataset: "$dataset", rater, annotations}, null, 2)],
                        {type: "application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "annotations-" + rater + ".json";
  a.click();
});
const zoom = document.getElementById("zoom");
const zoomImg = document.getElementById("zoom-img");
const zoomClose = document.getElementById("zoom-close");
let lastShot = null;
function openZoom(id) {
  const img = document.getElementById(id);
  zoomImg.src = img.src;
  zoomImg.alt = img.alt;
  lastShot = document.querySelector('button[data-shot="' + id + '"]');
  document.querySelector("header").inert = true;
  document.querySelector("main").inert = true;
  zoom.setAttribute("data-open", "true");
  zoomClose.focus();
}
function closeZoom() {
  zoom.setAttribute("data-open", "false");
  document.querySelector("header").inert = false;
  document.querySelector("main").inert = false;
  if (lastShot) lastShot.focus();
}
document.querySelectorAll("button[data-shot]").forEach(b =>
  b.addEventListener("click", () => openZoom(b.dataset.shot)));
zoomClose.addEventListener("click", closeZoom);
zoom.addEventListener("click", e => { if (e.target === zoom) closeZoom(); });
document.addEventListener("keydown", e => {
  if (zoom.getAttribute("data-open") === "true") {
    if (e.key === "Escape") { e.preventDefault(); closeZoom(); }
    return;
  }
  if (e.target.matches("input, textarea, select")) return;
  if (e.key === "1" || e.key === "0") {
    const qs = ["q1", "q2", "q3"];
    const p = cur();
    const nextQ = qs.find(q => state[p.pair_id]?.[q] === undefined) || "q3";
    answer(nextQ, Number(e.key));
  }
  if (e.key === "j") document.getElementById("next").click();
  if (e.key === "k") document.getElementById("prev").click();
  if (e.key === "e") document.getElementById("export").click();
});
render();
</script></body></html>""")


def _b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def build(payload: dict, out: Path, limit: int | None = None) -> Path:
    pairs = payload["pairs"][:limit] if limit else payload["pairs"]
    embedded = [{
        "pair_id": p["pair_id"],
        "instruction": html.escape(p["instruction"]),
        "ask": html.escape(str(p.get("ask", ""))),
        "a": _b64(Path(p["base_image"])),
        "b": _b64(Path(p["twin_image"])),
    } for p in pairs]
    doc = TEMPLATE.substitute(
        n=len(embedded),
        dataset=payload.get("dataset", "twinsight"),
        rater="r1",
        pairs=json.dumps(embedded),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
