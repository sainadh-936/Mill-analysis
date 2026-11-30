"""AFTER COOKING page (layout A).

Edit `sections=[...]` to change what this tab shows; other tabs are unaffected.
"""

from mill.config import AFTER_COOKING
from mill.dashboard import render_tab
from mill.sections import (
    batch_records_table,
    broken_by_dryer_chart,
    dryer_summary_table,
    kpi_cards,
    paddy_wise_performance,
)

render_tab(
    AFTER_COOKING,
    sections=[
        kpi_cards,
        broken_by_dryer_chart,
        dryer_summary_table,
        batch_records_table,
        paddy_wise_performance,
    ],
)
