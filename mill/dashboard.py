"""Page runner: load → clean → filter → render sections for one worksheet."""

import re

import requests
import streamlit as st

from mill.cleaning import clean_data, has_entered_data
from mill.config import EXPECTED_DRYERS, SHEET_ID
from mill.filters import sidebar_filters
from mill.sections import DEFAULT_SECTIONS, TabContext
from mill.sources import available_sheet_titles, load_sheet


def _key_prefix(sheet_name):
    return re.sub(r"\W+", "_", sheet_name).strip("_").lower()


def render_tab(
    sheet_name,
    *,
    cleaner=clean_data,
    filters=sidebar_filters,
    sections=DEFAULT_SECTIONS,
):
    """Render one worksheet's page.

    cleaner:  turns the raw sheet into standard columns (see mill.cleaning).
    filters:  sidebar filter returning the rows to show (see mill.filters).
    sections: list of section functions, shown in order (see mill.sections).
    """
    st.subheader(f"{sheet_name} — Production Analysis")

    # 1. Is the worksheet in the spreadsheet?
    try:
        titles = available_sheet_titles(SHEET_ID)
    except requests.HTTPError as error:
        st.error(
            "Could not access the Google Sheets API. Check that the "
            "Google Sheets API is enabled and that your API key or "
            "credentials are configured correctly. "
            f"Details: {error}"
        )
        return
    except Exception as error:
        st.error(f"Could not discover worksheets. Details: {error}")
        return

    if sheet_name not in titles:
        st.warning(f'Sheet "{sheet_name}" is not available in the spreadsheet.')
        return

    # 2. Load, clean, filter and render.
    try:
        raw_df = load_sheet(SHEET_ID, sheet_name)

        if raw_df.empty:
            st.info(f"No data entered yet in {sheet_name}.")
            return

        df = cleaner(raw_df)

        if not has_entered_data(df):
            st.info(f"No data entered yet in {sheet_name}.")
            return

        ctx = TabContext(sheet_name=sheet_name, key_prefix=_key_prefix(sheet_name))

        filtered_df = filters(df, ctx)
        if filtered_df is None:
            return

        if "Dryer No" in filtered_df.columns:
            present = set(filtered_df["Dryer No"].unique())
            ctx.dryers = [dryer for dryer in EXPECTED_DRYERS if dryer in present]

        for index, section in enumerate(sections):
            if index:
                st.divider()
            section(filtered_df, ctx)

    except requests.HTTPError as error:
        st.error(f"Could not load worksheet '{sheet_name}'. Details: {error}")

    except Exception as error:
        st.error(f"Error processing worksheet '{sheet_name}': {error}")
