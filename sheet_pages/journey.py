"""Production Journey page: follow one batch through every processing stage.

Stages and their order are defined in mill/journey.py (STAGES).
"""

import streamlit as st

from mill.journey import batch_journey, last_n_batches, load_all_stages
from mill.journey_view import render_flow, render_stage_cards

BATCH_WINDOWS = {"Last 10": 10, "Last 20": 20}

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
    default="Last 10",
    key="journey_window",
) or "Last 10"

batches = last_n_batches(stage_data, BATCH_WINDOWS[window])

if not batches:
    st.info("No batch data has been entered in any stage yet.")
    st.stop()

batch = st.pills(
    "Batch",
    batches,
    selection_mode="single",
    default=batches[0],
    key=f"journey_batch_{window}",
)
if batch is None:  # tapping the selected pill de-selects it; keep the newest
    batch = batches[0]

render_flow(batch_journey(stage_data, batch), batch)

st.markdown(f"##### Stage summary — last {len(batches)} batches")
render_stage_cards(stage_data, batches)
