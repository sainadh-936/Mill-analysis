"""Sidebar filters.

A filter has the signature:

    filter(df: pd.DataFrame, ctx: TabContext) -> pd.DataFrame | None

It returns the filtered rows, or None after showing a message when there is
nothing to display. Filters only run for the page that is open, so the
sidebar shows a single set of widgets.
"""

import streamlit as st

from mill.cleaning import valid_analysis_rows
from mill.config import EXPECTED_DRYERS


def _paddy_multiselect(df, ctx):
    paddy_types = sorted(df["Paddy Type"].dropna().unique().tolist())
    return st.sidebar.multiselect(
        "Paddy Type",
        options=paddy_types,
        default=paddy_types,
        key=f"{ctx.key_prefix}_paddy",
    )


def sidebar_filters(df, ctx):
    """Dryer + paddy filters for tabs that have a dryer column."""
    # Keep only recognized dryers and rows with a paddy type.
    valid_df, invalid_dryer_count = valid_analysis_rows(df, has_dryer=True)

    if invalid_dryer_count:
        st.warning(
            f"{invalid_dryer_count} records have missing or "
            "unrecognized dryer IDs. They are excluded from "
            "the analysis."
        )

    if valid_df.empty:
        st.warning("No valid dryer records found in this worksheet.")
        return None

    # Only show dryers that actually have records.
    dryers = [
        dryer
        for dryer in EXPECTED_DRYERS
        if dryer in valid_df["Dryer No"].unique()
    ]

    st.sidebar.header("Filters")

    selected_dryers = st.sidebar.multiselect(
        "Dryer",
        options=dryers,
        default=dryers,
        key=f"{ctx.key_prefix}_dryers",
    )
    selected_paddy = _paddy_multiselect(valid_df, ctx)

    filtered_df = valid_df[
        valid_df["Dryer No"].isin(selected_dryers)
        & valid_df["Paddy Type"].isin(selected_paddy)
    ].copy()

    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        return None

    return filtered_df


def paddy_filter(df, ctx):
    """Paddy-only filter for tabs without a dryer column (e.g. FINAL)."""
    valid_df = df[df["Paddy Type"].ne("")]

    if valid_df.empty:
        st.warning("No records with a paddy type found in this worksheet.")
        return None

    st.sidebar.header("Filters")
    selected_paddy = _paddy_multiselect(valid_df, ctx)

    filtered_df = valid_df[valid_df["Paddy Type"].isin(selected_paddy)].copy()

    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        return None

    return filtered_df
