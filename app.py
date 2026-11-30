"""Rice Mill Production Dashboard — entry point.

One page per worksheet; each page lives in sheet_pages/ and decides its own
cleaning, filters and sections. Run with: streamlit run app.py
"""

import streamlit as st

from mill.config import (
    AFTER_COOKING,
    BEFORE_COOKING,
    DRY_PADDY,
    FINAL,
    SECOND_SILKY,
    THIRD_WHITENER,
)

st.set_page_config(
    page_title="Rice Mill Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("Rice Mill Production Dashboard")
st.caption("Batch-level production and dryer performance")

# The journey overview comes first; worksheet pages follow in sheet order.
pages = [
    st.Page("sheet_pages/journey.py", title="Production Journey", url_path="journey", default=True),
    st.Page("sheet_pages/dry_paddy.py", title=DRY_PADDY, url_path="dry-paddy"),
    st.Page("sheet_pages/before_cooking.py", title=BEFORE_COOKING, url_path="before-cooking"),
    st.Page("sheet_pages/after_cooking.py", title=AFTER_COOKING, url_path="after-cooking"),
    st.Page("sheet_pages/third_whitener.py", title=THIRD_WHITENER, url_path="3rd-whitner"),
    st.Page("sheet_pages/second_silky.py", title=SECOND_SILKY, url_path="2nd-silky"),
    st.Page("sheet_pages/final.py", title=FINAL, url_path="final"),
]

# Streamlit's own menu moves into the sidebar on phones, so it is hidden and
# replaced by pill buttons that stay at the top of the page on every screen.
pg = st.navigation(pages, position="hidden")

titles = [page.title for page in pages]
choice = st.pills(
    "Sheet",
    titles,
    selection_mode="single",
    default=pg.title,
    label_visibility="collapsed",
)
# Tapping the current pill de-selects it (None); ignore that and stay put.
if choice and choice != pg.title:
    st.switch_page(pages[titles.index(choice)])

pg.run()
