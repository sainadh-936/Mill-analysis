"""Views for the Production Journey page.

render_stage_cards():  per-stage summary cards for the selected batches
render_batch_rows():   one row per batch showing its values at every stage

Both are static HTML. Desktop shows stages left to right (→); on phones the
summary cards stack (↓) and each batch row swipes sideways.
"""

import html

import pandas as pd
import streamlit as st

from mill.journey import batch_journey, stage_summary

# --------------------------------------------------
# STAGE SUMMARY CARDS
# --------------------------------------------------

_CARDS_CSS = """
<style>
.mj-cards { display: flex; flex-direction: row; align-items: stretch; gap: 0;
  overflow-x: auto; padding: 4px 2px 12px; }
.mj-card { flex: 0 0 auto; min-width: 240px; max-width: 420px; border: 1px solid rgba(128,128,128,.28);
  border-radius: 14px; padding: 12px 14px; background: rgba(128,128,128,.04); }
.mj-card.na { border-style: dashed; min-width: 150px; }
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


# --------------------------------------------------
# BATCH JOURNEY ROWS
# --------------------------------------------------

_ROWS_CSS = """
<style>
.mj-jr { --cols: 1fr 18px 1fr 18px 1fr 18px 1fr 18px 1fr; font-variant-numeric: tabular-nums; }
.mj-jr-head, .mj-jr-row { display: grid; grid-template-columns: 58px 1fr; column-gap: 8px; }
.mj-jr-head { font-size: .8rem; font-weight: 600; opacity: .7; padding: 0 0 6px; }
.mj-jr-track { display: grid; grid-template-columns: var(--cols); align-items: stretch; }
.mj-jr-head .mj-jr-track > span { padding-left: 2px; }
.mj-jr-row { padding: 8px 0; border-top: 1px solid rgba(128,128,128,.18); }
.mj-jr-batch { font-weight: 700; font-size: 1rem; padding-top: 4px; }
.mj-jr-cell { border: 1px solid rgba(20,134,109,.45); border-radius: 10px; padding: 6px 8px;
  font-size: .8rem; min-width: 0; background: rgba(20,134,109,.05); }
.mj-jr-cell.na { border: 1px dashed rgba(128,128,128,.35); background: none; display: grid;
  place-items: center; opacity: .55; font-style: italic; }
.mj-jr-stage { display: none; font-weight: 600; font-size: .78rem; margin-bottom: 2px; }
.mj-jr-meta { opacity: .65; font-size: .74rem; margin-bottom: 3px; white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.mj-jr-vals { display: grid; grid-template-columns: 1fr auto auto; column-gap: 6px; row-gap: 1px; }
.mj-jr-k { opacity: .7; }
.mj-jr-v { font-weight: 600; text-align: right; }
.mj-jr-d { opacity: .55; font-size: .7rem; text-align: right; white-space: nowrap; align-self: center; }
.mj-jr-arrow { display: grid; place-items: center; opacity: .4; font-size: .9rem; }
.mj-jr-arrow::before { content: "\\2192"; }
@media (max-width: 640px) {
  .mj-jr-head { display: none; }
  .mj-jr-row { display: block; padding: 10px 0; }
  .mj-jr-batch { padding: 0 0 6px; }
  .mj-jr-batch::before { content: "Batch "; font-weight: 600; opacity: .7; }
  .mj-jr-track { grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: auto;
    overflow-x: auto; padding-bottom: 4px; scroll-snap-type: x proximity; }
  .mj-jr-track > .mj-jr-arrow { width: 14px; }
  .mj-jr-cell { width: 148px; scroll-snap-align: start; }
  .mj-jr-cell.na { display: block; text-align: left; }
  .mj-jr-cell.na .mj-jr-stage { font-style: normal; }
  .mj-jr-stage { display: block; }
}
</style>
"""


def _num(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def _cell_html(entry):
    stage = f'<div class="mj-jr-stage">{html.escape(entry["label"])}</div>'
    if not entry["available"]:
        return f'<div class="mj-jr-cell na">{stage}Not available</div>'

    meta = []
    if entry["dryers"]:
        meta.append("D" + ", ".join(html.escape(d) for d in entry["dryers"]))
    meta.extend(html.escape(p) for p in entry["paddy"])

    values = []
    for item in entry["values"]:
        delta = item["delta"]
        if delta is None:
            d = ""
        elif delta > 0:
            d = f"&#9650;{_num(delta)}"
        elif delta < 0:
            d = f"&#9660;{_num(-delta)}"
        else:
            d = "=0"
        values.append(
            f'<span class="mj-jr-k">{html.escape(item["label"])}</span>'
            f'<span class="mj-jr-v">{_num(item["value"])}</span>'
            f'<span class="mj-jr-d">{d}</span>'
        )

    body = f'<div class="mj-jr-vals">{"".join(values)}</div>' if values else "No measurements"
    return f'<div class="mj-jr-cell">{stage}<div class="mj-jr-meta">{" · ".join(meta)}</div>{body}</div>'


def _track(cells):
    arrow = '<div class="mj-jr-arrow" aria-hidden="true"></div>'
    return '<div class="mj-jr-track">' + arrow.join(cells) + "</div>"


def render_batch_rows(stage_data, batches):
    """One row per batch (in the given order) with its values at every stage.

    Each stage cell shows the change (▲/▼) from the previous stage that has
    the same measurement for that batch.
    """
    labels = [f"<span>{html.escape(d.stage.label)}</span>" for d in stage_data]
    head = f'<div class="mj-jr-head"><span>Batch</span>{_track(labels)}</div>'

    rows = []
    for batch in batches:
        cells = [_cell_html(entry) for entry in batch_journey(stage_data, batch)]
        rows.append(
            f'<div class="mj-jr-row"><div class="mj-jr-batch">{html.escape(str(batch))}</div>'
            f"{_track(cells)}</div>"
        )

    st.html(_ROWS_CSS + f'<div class="mj-jr">{head}{"".join(rows)}</div>')
