"""Views for the Production Journey page.

render_flow():         animated batch journey (HTML/CSS/JS component)
render_stage_cards():  per-stage summary cards (static HTML)

Both lay stages out left-to-right with → arrows on wide screens, and
stack them top-to-bottom with ↓ arrows on phones.
"""

import html
import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from mill.journey import stage_summary

# --------------------------------------------------
# ANIMATED BATCH FLOW
# --------------------------------------------------

_FLOW_TEMPLATE = r"""
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
  :root {
    --bg: transparent;
    --text: #1f2328;
    --muted: #6b7280;
    --card: #ffffff;
    --border: #d9dde3;
    --accent: #14866d;
    --accent-soft: rgba(20, 134, 109, 0.12);
    --idle: #eef0f3;
    --na: #9aa1ab;
  }
  :root.dark {
    --text: #e8eaed;
    --muted: #9aa1ab;
    --card: #1c1f26;
    --border: #343a46;
    --accent: #3fcf9f;
    --accent-soft: rgba(63, 207, 159, 0.14);
    --idle: #262a33;
    --na: #6b7280;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; background: var(--bg); color: var(--text);
    font-family: "Source Sans Pro", "Source Sans 3", system-ui, -apple-system, "Segoe UI", sans-serif; }
  .bar { display: flex; align-items: center; justify-content: space-between; gap: 12px;
    margin: 2px 2px 14px; }
  .title { font-size: 1.05rem; font-weight: 600; }
  .title .num { color: var(--accent); }
  button.replay { font: inherit; font-size: .9rem; color: var(--accent); background: var(--accent-soft);
    border: 1px solid transparent; border-radius: 999px; padding: 6px 14px; cursor: pointer; }
  button.replay:hover { border-color: var(--accent); }

  .flow { display: flex; flex-direction: row; align-items: stretch;
    overflow-x: auto; padding: 6px 4px 14px; scroll-behavior: smooth; }
  .stage { flex: 1 1 0; min-width: 172px; background: var(--card); border: 1.5px solid var(--border);
    border-radius: 14px; padding: 12px 14px; opacity: .45; filter: grayscale(1);
    transform: scale(.97); transition: opacity .45s ease, transform .45s ease, filter .45s ease,
    border-color .45s ease, box-shadow .45s ease; }
  .stage.on { opacity: 1; filter: none; transform: scale(1); border-color: var(--accent);
    box-shadow: 0 0 0 4px var(--accent-soft); }
  .stage.done { box-shadow: none; }
  .stage.na.on { border-style: dashed; border-color: var(--na); box-shadow: none; }
  .head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
  .badge { flex: 0 0 auto; width: 22px; height: 22px; border-radius: 50%; display: grid;
    place-items: center; font-size: .75rem; font-weight: 700; background: var(--idle); color: var(--muted);
    transition: background .45s ease, color .45s ease; }
  .stage.on .badge { background: var(--accent); color: #fff; }
  .stage.na.on .badge { background: var(--na); }
  .name { font-weight: 600; font-size: .98rem; }
  .meta { font-size: .8rem; color: var(--muted); min-height: 1.1em; margin-bottom: 6px; }
  .rows { display: grid; grid-template-columns: 1fr auto auto; column-gap: 8px; row-gap: 3px;
    font-size: .9rem; }
  .rows > * { opacity: 0; transform: translateY(4px); transition: opacity .3s ease, transform .3s ease; }
  .stage.on .rows > * { opacity: 1; transform: none; }
  .k { color: var(--muted); }
  .v { font-weight: 600; text-align: right; font-variant-numeric: tabular-nums; }
  .d { font-size: .78rem; color: var(--muted); text-align: right; font-variant-numeric: tabular-nums;
    white-space: nowrap; }
  .na-text { font-size: .88rem; color: var(--na); font-style: italic; padding: 10px 0 4px; }

  .link { position: relative; flex: 0 0 40px; align-self: center; height: 24px; }
  .track { position: absolute; left: 4px; right: 10px; top: 50%; height: 2px; margin-top: -1px;
    background: var(--border); border-radius: 2px; overflow: hidden; }
  .fill { position: absolute; inset: 0; background: var(--accent); transform-origin: left center;
    transform: scaleX(0); }
  .arrow { position: absolute; right: 2px; top: 50%; width: 0; height: 0; margin-top: -5px;
    border-left: 8px solid var(--border); border-top: 5px solid transparent;
    border-bottom: 5px solid transparent; transition: border-color .2s ease; }
  .dot { position: absolute; top: 50%; left: 4px; width: 12px; height: 12px; margin: -6px 0 0 -6px;
    border-radius: 50%; background: var(--accent); opacity: 0;
    box-shadow: 0 0 0 4px var(--accent-soft), 0 0 14px var(--accent); }
  .link.run .dot { animation: travel-x var(--t) ease-in-out forwards; }
  .link.run .fill { animation: fill-x var(--t) ease-in-out forwards; }
  .link.done .fill { transform: none; }
  .link.done .arrow { border-left-color: var(--accent); }
  @keyframes travel-x { 0% { left: 4px; opacity: 1; } 90% { opacity: 1; } 100% { left: calc(100% - 12px); opacity: 0; } }
  @keyframes fill-x { to { transform: scaleX(1); } }

  @media (max-width: 640px) {
    .flow { flex-direction: column; overflow-x: visible; padding: 4px 2px 8px; }
    .stage { flex: 0 0 auto; width: 100%; min-width: 0; }
    .rows { grid-template-columns: 1fr auto auto; }
    .link { flex: 0 0 34px; width: 24px; height: auto; align-self: center; }
    .track { left: 50%; right: auto; top: 3px; bottom: 9px; width: 2px; height: auto; margin: 0 0 0 -1px; }
    .fill { transform-origin: center top; transform: scaleY(0); }
    .arrow { left: 50%; right: auto; top: auto; bottom: 1px; margin: 0 0 0 -5px;
      border-top: 8px solid var(--border); border-left: 5px solid transparent;
      border-right: 5px solid transparent; border-bottom: 0; }
    .link.done .arrow { border-top-color: var(--accent); border-left-color: transparent; }
    .dot { left: 50%; top: 3px; margin: -6px 0 0 -6px; }
    .link.run .dot { animation-name: travel-y; }
    .link.run .fill { animation-name: fill-y; }
    @keyframes travel-y { 0% { top: 3px; opacity: 1; } 90% { opacity: 1; } 100% { top: calc(100% - 12px); opacity: 0; } }
    @keyframes fill-y { to { transform: scaleY(1); } }
  }
  @media (prefers-reduced-motion: reduce) {
    .stage, .rows > *, .badge { transition: none; }
  }
</style>
</head>
<body>
  <div class="bar">
    <div class="title">Batch <span class="num" id="batch"></span> journey</div>
    <button class="replay" id="replay" type="button">&#9654; Replay</button>
  </div>
  <div class="flow" id="flow"></div>
<script>
(function () {
  const DATA = __DATA__;
  const STEP_MS = 700;

  // Follow the Streamlit theme when it can be read; otherwise the OS setting.
  try {
    const bg = getComputedStyle(window.parent.document.body).backgroundColor;
    const m = bg.match(/\d+/g);
    if (m && (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) < 128) document.documentElement.classList.add('dark');
  } catch (e) {
    if (window.matchMedia('(prefers-color-scheme: dark)').matches) document.documentElement.classList.add('dark');
  }

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt = (n) => Number(n).toLocaleString(undefined, {maximumFractionDigits: 2});

  document.getElementById('batch').textContent = DATA.batch;
  const flow = document.getElementById('flow');
  const stages = [], links = [];

  DATA.stages.forEach((s, i) => {
    if (i > 0) {
      const link = document.createElement('div');
      link.className = 'link';
      link.style.setProperty('--t', STEP_MS + 'ms');
      link.innerHTML = '<div class="track"><div class="fill"></div></div><div class="arrow"></div><div class="dot"></div>';
      flow.appendChild(link); links.push(link);
    }
    const el = document.createElement('div');
    el.className = 'stage' + (s.available ? '' : ' na');
    const meta = [];
    if (s.dryers.length) meta.push('Dryer ' + s.dryers.map(esc).join(', '));
    if (s.paddy.length) meta.push(s.paddy.map(esc).join(', '));
    let body;
    if (!s.available) {
      body = '<div class="na-text">Data not available</div>';
    } else if (!s.values.length) {
      body = '<div class="na-text">No measurements entered</div>';
    } else {
      body = '<div class="rows">' + s.values.map((v) => {
        let d = '';
        if (v.delta !== null) {
          d = v.delta > 0 ? '&#9650; ' + fmt(v.delta) : v.delta < 0 ? '&#9660; ' + fmt(-v.delta) : '= 0';
        }
        return '<span class="k">' + esc(v.label) + '</span><span class="v">' + fmt(v.value) +
               '</span><span class="d">' + d + '</span>';
      }).join('') + '</div>';
    }
    el.innerHTML = '<div class="head"><span class="badge">' + (i + 1) + '</span><span class="name">' +
      esc(s.label) + '</span></div><div class="meta">' + meta.join(' &middot; ') + '</div>' + body;
    // Stagger the value rows as the card lights up.
    el.querySelectorAll('.rows > *').forEach((r, j) => { r.style.transitionDelay = (Math.floor(j / 3) * 70) + 'ms'; });
    flow.appendChild(el); stages.push(el);
  });

  const isRow = () => getComputedStyle(flow).flexDirection === 'row';
  function keepInView(el) {
    if (!isRow() || flow.scrollWidth <= flow.clientWidth + 1) return;
    const f = flow.getBoundingClientRect(), r = el.getBoundingClientRect();
    if (r.left >= f.left && r.right <= f.right) return;  // already fully visible
    const left = flow.scrollLeft + (r.left - f.left) - (f.width - r.width) / 2;
    flow.scrollTo({left: Math.max(0, left), behavior: 'smooth'});
  }

  let timers = [];
  function reset() {
    timers.forEach(clearTimeout); timers = [];
    stages.forEach((s) => s.classList.remove('on', 'done'));
    links.forEach((l) => l.classList.remove('run', 'done'));
    flow.scrollTo({left: 0});
  }
  function showAll() {
    stages.forEach((s) => s.classList.add('on', 'done'));
    links.forEach((l) => l.classList.add('done'));
  }
  function play() {
    reset();
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { showAll(); return; }
    let t = 120;
    stages.forEach((s, i) => {
      if (i > 0) {
        const link = links[i - 1];
        timers.push(setTimeout(() => { stages[i - 1].classList.add('done'); link.classList.add('run'); }, t));
        t += STEP_MS;
        timers.push(setTimeout(() => { link.classList.remove('run'); link.classList.add('done'); }, t));
      }
      timers.push(setTimeout(() => { s.classList.add('on'); keepInView(s); }, t));
      t += 260;
    });
  }
  document.getElementById('replay').addEventListener('click', play);

  // Size the iframe to its content so there is never an inner scrollbar.
  function sendHeight() {
    const h = Math.ceil(document.documentElement.getBoundingClientRect().height) + 4;
    window.parent.postMessage({isStreamlitMessage: true, type: 'streamlit:setFrameHeight', height: h}, '*');
  }
  new ResizeObserver(sendHeight).observe(document.body);
  window.addEventListener('load', sendHeight);
  sendHeight();

  play();
})();
</script>
</body>
</html>
"""


def render_flow(journey, batch):
    """Animated journey of one batch through every stage."""
    data = json.dumps({"batch": batch, "stages": journey}).replace("</", "<\\/")
    page = _FLOW_TEMPLATE.replace("__DATA__", data)
    # All sheet text inside DATA is escaped by the page's script before display.
    if hasattr(st, "iframe"):
        st.iframe(page, height="content")
    else:  # older Streamlit: the page reports its own height
        components.html(page, height=330, scrolling=False)


# --------------------------------------------------
# STAGE SUMMARY CARDS
# --------------------------------------------------

_CARDS_CSS = """
<style>
.mj-cards { display: flex; flex-direction: row; align-items: stretch; gap: 0;
  overflow-x: auto; padding: 4px 2px 12px; }
.mj-card { flex: 0 0 auto; min-width: 240px; max-width: 420px; border: 1px solid rgba(128,128,128,.28);
  border-radius: 14px; padding: 12px 14px; background: rgba(128,128,128,.04); }
.mj-card.na { border-style: dashed; }
.mj-head { display: flex; align-items: baseline; gap: 8px; margin-bottom: 8px; }
.mj-badge { display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 50%;
  background: #14866d; color: #fff; font-size: .75rem; font-weight: 700; }
.mj-card.na .mj-badge { background: #9aa1ab; }
.mj-name { font-weight: 600; }
.mj-count { margin-left: auto; font-size: .8rem; opacity: .65; white-space: nowrap; }
.mj-na { font-style: italic; opacity: .6; font-size: .9rem; padding: 6px 0; }
.mj-table { border-collapse: collapse; width: 100%; font-size: .86rem; font-variant-numeric: tabular-nums; }
.mj-table th { text-align: right; font-weight: 600; opacity: .7; padding: 4px 6px;
  border-bottom: 1px solid rgba(128,128,128,.3); white-space: nowrap; }
.mj-table td { text-align: right; padding: 4px 6px; border-bottom: 1px solid rgba(128,128,128,.12);
  white-space: nowrap; }
.mj-table th:first-child, .mj-table td:first-child { text-align: left; }
.mj-table tr.total td { font-weight: 700; border-bottom: 0; }
.mj-arrow { flex: 0 0 34px; display: grid; place-items: center; font-size: 1.3rem; opacity: .45; }
.mj-arrow::before { content: "\\2192"; }
@media (max-width: 640px) {
  .mj-cards { flex-direction: column; overflow-x: visible; }
  .mj-card { max-width: none; min-width: 0; }
  .mj-card { padding: 10px 10px; }
  .mj-card .mj-scroll { overflow-x: auto; }
  .mj-table { font-size: .78rem; }
  .mj-table th, .mj-table td { padding: 4px 2px; }
  .mj-table th { white-space: normal; vertical-align: bottom; }
  .mj-table td:first-child { white-space: normal; word-break: break-word; }
  .mj-arrow { flex: 0 0 26px; }
  .mj-arrow::before { content: "\\2193"; }
}
</style>
"""


def _fmt(value):
    if pd.isna(value):
        return "–"
    if isinstance(value, float):
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return str(value)


def _table_html(table):
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in table.columns)
    rows = []
    for _, row in table.iterrows():
        is_total = str(row.iloc[0]) == "TOTAL"
        cells = "".join(f"<td>{html.escape(_fmt(v))}</td>" for v in row.tolist())
        rows.append(f'<tr class="{"total" if is_total else ""}">{cells}</tr>')
    return f'<div class="mj-scroll"><table class="mj-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def render_stage_cards(stage_data, batches):
    """One summary card per stage for the selected batches."""
    parts = []
    for index, data in enumerate(stage_data):
        if index:
            parts.append('<div class="mj-arrow" aria-hidden="true"></div>')

        result = stage_summary(data, batches)
        name = html.escape(data.stage.label)
        badge = f'<span class="mj-badge">{index + 1}</span>'

        if result is None:
            parts.append(
                f'<div class="mj-card na"><div class="mj-head">{badge}<span class="mj-name">{name}</span></div>'
                '<div class="mj-na">Data not available</div></div>'
            )
            continue

        table, batch_count = result
        parts.append(
            f'<div class="mj-card"><div class="mj-head">{badge}<span class="mj-name">{name}</span>'
            f'<span class="mj-count">{batch_count} batches</span></div>{_table_html(table)}</div>'
        )

    st.html(_CARDS_CSS + '<div class="mj-cards">' + "".join(parts) + "</div>")
