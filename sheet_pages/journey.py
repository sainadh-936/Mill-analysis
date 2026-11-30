"""Production Journey page: the latest batches through every processing stage.

Stages and their order are defined in mill/journey.py (STAGES).
"""

import streamlit as st

from mill.journey import last_n_batches, load_all_stages
from mill.journey_view import render_batch_rows, render_stage_cards

BATCH_WINDOWS = {"Last 5": 5, "Last 10": 10, "Last 20": 20}
DEFAULT_WINDOW = "Last 10"

st.subheader("Production Journey")
st.caption("Before Cooking → After Cooking → 3rd Whitner → 2nd Silky → Final")

stage_data, error = load_all_stages()

if error:
    st.error(
        "Could not access the Google Sheets API. Check that the "
        "Google Sheets API is enabled and that your API key or "
        "credentials are configured correctly. "
        f"Details: {error}"
    )
    st.stop()

window = st.segmented_control(
    "Batches",
    list(BATCH_WINDOWS),
    default=DEFAULT_WINDOW,
    key="journey_window",
) or DEFAULT_WINDOW  # tapping the selected option de-selects it

batches = last_n_batches(stage_data, BATCH_WINDOWS[window])

if not batches:
    st.info("No batch data has been entered in any stage yet.")
    st.stop()

st.markdown(f"##### Stage summary — last {len(batches)} batches")
render_stage_cards(stage_data, batches)

st.markdown("##### Batch journeys — newest first")
render_batch_rows(stage_data, batches)
