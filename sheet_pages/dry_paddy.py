"""Dry Paddy page (layout A).

Edit `sections=[...]` to change what this tab shows; other tabs are unaffected.
"""

from mill.config import DRY_PADDY
from mill.dashboard import render_tab
from mill.sections import (
    batch_records_table,
    broken_by_dryer_chart,
    dryer_summary_table,
    kpi_cards,
    paddy_wise_performance,
)

render_tab(
    DRY_PADDY,
    sections=[
        kpi_cards,
        broken_by_dryer_chart,
        dryer_summary_table,
        batch_records_table,
        paddy_wise_performance,
    ],
)
