"""FINAL page (layout C: no dryer, adds flow meters and outturn).

Edit `sections=[...]` to change what this tab shows; other tabs are unaffected.
"""

from mill.cleaning import clean_final
from mill.config import FINAL, FINAL_METRICS
from mill.dashboard import render_tab
from mill.filters import paddy_filter
from mill.sections import (
    batch_records_table,
    batch_trend_chart,
    metric_kpis,
    paddy_summary,
)

render_tab(
    FINAL,
    cleaner=clean_final,
    filters=paddy_filter,
    sections=[
        metric_kpis(FINAL_METRICS),
        batch_trend_chart(["Broken", "Outurn"]),
        paddy_summary(FINAL_METRICS),
        batch_records_table,
    ],
)
