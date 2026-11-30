import re
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from plotly.subplots import make_subplots


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Rice Mill Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("Rice Mill Production Dashboard")
st.caption("Batch-level production and dryer performance")


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SHEET_ID = "1iqq2SAjsTGYwkw4uRu9WOHtGHuOIM191CQJYe9gDHDU"
SHEETS_API = "https://sheets.googleapis.com/v4/spreadsheets"

EXPECTED_DRYERS = ["1", "2", "3", "4", "5", "6", "SKF", "MTECH"]

AVERAGE_COLUMNS = [
    "Broken",
    "Chaki",
    "Paya/Dish",
    "Rice",
    "Total",
]

REQUIRED_COLUMNS = [
    "Batch No",
    "Dryer No",
    "Paddy Type",
    *AVERAGE_COLUMNS,
]


# --------------------------------------------------
# GOOGLE SHEETS AUTHENTICATION
# --------------------------------------------------

def get_google_credentials():
    try:
        secrets = st.secrets
        account = secrets.get("gcp_service_account")

        if account:
            from google.oauth2.service_account import Credentials

            return Credentials.from_service_account_info(
                dict(account),
                scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"],
            )

        return secrets.get("google_sheets", {}).get("access_token", "")
    except (FileNotFoundError, KeyError):
        return ""


def get_sheets_api_key():
    try:
        return st.secrets.get("google_sheets", {}).get("api_key", "")
    except (FileNotFoundError, KeyError):
        return ""


def sheets_request(url, params=None):
    credentials = get_google_credentials()
    headers = {}
    request_params = dict(params or {})

    if hasattr(credentials, "refresh"):
        from google.auth.transport.requests import Request

        credentials.refresh(Request())
        headers["Authorization"] = f"Bearer {credentials.token}"
    elif credentials:
        headers["Authorization"] = f"Bearer {credentials}"

    api_key = get_sheets_api_key()
    if api_key:
        request_params["key"] = api_key

    response = requests.get(
        url,
        params=request_params,
        headers=headers,
        timeout=30,
    )
    if response.status_code == 400:
        try:
            detail = response.json().get("error", {}).get("message", "")
        except ValueError:
            detail = ""
        if "API key" in detail or "key" in detail.lower():
            raise ValueError(
                "Google Sheets rejected the configured API key. The current "
                "secrets.toml appears to contain OAuth client credentials, "
                "not an API key or service-account credentials."
            )
    response.raise_for_status()
    return response


# --------------------------------------------------
# GOOGLE WORKSHEET DISCOVERY AND DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=300)
def get_worksheets(spreadsheet_id):
    response = sheets_request(
        f"{SHEETS_API}/{spreadsheet_id}",
        params={"fields": "sheets.properties(sheetId,title,index)"},
    )

    sheets = response.json().get("sheets", [])

    worksheet_properties = [
        sheet["properties"]
        for sheet in sheets
        if "properties" in sheet
    ]

    return sorted(
        worksheet_properties,
        key=lambda sheet: sheet.get("index", 0),
    )


@st.cache_data(ttl=300)
def load_sheet(spreadsheet_id, sheet_title):
    # Quote the worksheet name as an A1 range.
    # Escaping single quotes handles names such as: Paddy's Data
    escaped_title = sheet_title.replace("'", "''")
    range_name = f"'{escaped_title}'!A:ZZ"

    response = sheets_request(
        f"{SHEETS_API}/{spreadsheet_id}/values/{quote(range_name, safe='')}",
    )

    rows = response.json().get("values", [])

    if not rows:
        return pd.DataFrame()

    headers = [str(value).strip() for value in rows[0]]
    width = len(headers)

    # Pad short rows so every row has the same number of columns.
    data_rows = [
        row[:width] + [""] * max(0, width - len(row))
        for row in rows[1:]
    ]

    return pd.DataFrame(data_rows, columns=headers)


# --------------------------------------------------
# DATA CLEANING
# --------------------------------------------------

def clean_data(source_df):
    df = source_df.copy()

    # Normalize column names.
    df.columns = df.columns.astype(str).str.strip()

    # Remove blank columns exported as Unnamed: ...
    df = df.loc[
        :,
        ~df.columns.str.match(r"^Unnamed", case=False),
    ]

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Remove fully empty rows.
    df = df.dropna(how="all").copy()

    def normalize_dryer(value):
        value = str(value).strip().upper()
        value = re.sub(r"^DRYER\s*", "", value)

        aliases = {
            "MILTECH": "MTECH",
            "MILETECH": "MTECH",
            "M TECH": "MTECH",
        }
        value = aliases.get(value, value)

        if value in EXPECTED_DRYERS:
            return value

        # Normalize values such as 1.0 to 1.
        try:
            number = float(value)
            if number.is_integer():
                normalized = str(int(number))
                if normalized in EXPECTED_DRYERS:
                    return normalized
        except (ValueError, TypeError):
            pass

        return value

    df["Dryer No"] = (
        df["Dryer No"]
        .fillna("")
        .apply(normalize_dryer)
    )

    df["Paddy Type"] = (
        df["Paddy Type"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    numeric_columns = [
        "Batch No",
        *AVERAGE_COLUMNS,
    ]

    for column in numeric_columns:
        # Also handles comma-formatted values such as "1,250".
        values = (
            df[column]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.strip()
        )
        df[column] = pd.to_numeric(values, errors="coerce")

    # A row without a batch number cannot be analyzed as a batch.
    df = df.dropna(subset=["Batch No"]).copy()

    return df


# --------------------------------------------------
# DASHBOARD RENDERING
# --------------------------------------------------

def render_dashboard(df, sheet_title):
    st.subheader(f"{sheet_title} — Production Analysis")

    # Keep only recognized dryers and rows with a paddy type.
    invalid_dryer_rows = df[
        ~df["Dryer No"].isin(EXPECTED_DRYERS)
    ]

    if not invalid_dryer_rows.empty:
        st.warning(
            f"{len(invalid_dryer_rows)} records have missing or "
            "unrecognized dryer IDs. They are excluded from "
            "dryer analysis."
        )

    valid_df = df[
        df["Dryer No"].isin(EXPECTED_DRYERS)
        & df["Paddy Type"].ne("")
    ].copy()

    if valid_df.empty:
        st.warning("No valid dryer records found in this worksheet.")
        return

    # Only show dryers that actually have records.
    dryers = [
        dryer
        for dryer in EXPECTED_DRYERS
        if dryer in valid_df["Dryer No"].unique()
    ]

    # ----------------------------------------------
    # FILTERS
    # ----------------------------------------------

    st.sidebar.header("Filters")

    # Each worksheet gets independent filters and unique widget keys.
    selected_dryers = st.sidebar.multiselect(
        f"Dryer — {sheet_title}",
        options=dryers,
        default=dryers,
        key=f"{sheet_title}_dryers",
    )

    paddy_types = sorted(
        valid_df["Paddy Type"].dropna().unique().tolist()
    )

    selected_paddy = st.sidebar.multiselect(
        f"Paddy Type — {sheet_title}",
        options=paddy_types,
        default=paddy_types,
        key=f"{sheet_title}_paddy",
    )

    filtered_df = valid_df[
        valid_df["Dryer No"].isin(selected_dryers)
        & valid_df["Paddy Type"].isin(selected_paddy)
    ].copy()

    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        return

    active_dryers = [
        dryer
        for dryer in dryers
        if dryer in filtered_df["Dryer No"].unique()
    ]

    # ----------------------------------------------
    # KPI CARDS
    # ----------------------------------------------

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Batches",
        f"{filtered_df['Batch No'].nunique():,}",
    )

    col2.metric(
        "Average Broken",
        (
            f"{filtered_df['Broken'].mean():.2f}"
            if filtered_df["Broken"].notna().any()
            else "N/A"
        ),
    )

    col3.metric(
        "Average Good Rice",
        (
            f"{filtered_df['Rice'].mean():.2f}"
            if filtered_df["Rice"].notna().any()
            else "N/A"
        ),
    )

    col4.metric(
        "Average Paya/Dish",
        (
            f"{filtered_df['Paya/Dish'].mean():.2f}"
            if filtered_df["Paya/Dish"].notna().any()
            else "N/A"
        ),
    )

    col5.metric(
        "Average Total",
        (
            f"{filtered_df['Total'].mean():.2f}"
            if filtered_df["Total"].notna().any()
            else "N/A"
        ),
    )

    st.divider()

    # ----------------------------------------------
    # DRYER-WISE BROKEN LINE GRAPHS
    # ----------------------------------------------

    st.subheader("Broken vs Batch Number — Dryer-wise")

    num_cols = 2
    num_dryers = len(active_dryers)
    num_rows = (num_dryers + num_cols - 1) // num_cols

    fig = make_subplots(
        rows=num_rows,
        cols=num_cols,
        subplot_titles=[
            f"Dryer {dryer}"
            for dryer in active_dryers
        ],
        vertical_spacing=0.09,
        horizontal_spacing=0.10,
    )

    for index, dryer in enumerate(active_dryers):
        row = (index // num_cols) + 1
        col = (index % num_cols) + 1

        dryer_df = filtered_df[
            filtered_df["Dryer No"] == dryer
        ].dropna(subset=["Batch No", "Broken"])

        dryer_df = dryer_df.sort_values("Batch No")

        fig.add_trace(
            go.Scatter(
                x=dryer_df["Batch No"],
                y=dryer_df["Broken"],
                mode="lines+markers",
                name=f"Dryer {dryer}",
                marker=dict(size=6),
                line=dict(width=2),
                customdata=dryer_df[["Paddy Type"]].values,
                hovertemplate=(
                    "Batch: %{x}<br>"
                    "Broken: %{y}<br>"
                    "Paddy: %{customdata[0]}"
                    "<extra></extra>"
                ),
            ),
            row=row,
            col=col,
        )

        fig.update_xaxes(
            title_text="Batch No",
            row=row,
            col=col,
        )

        fig.update_yaxes(
            title_text="Broken",
            row=row,
            col=col,
        )

    fig.update_layout(
        height=max(400, num_rows * 350),
        showlegend=False,
        template="plotly_dark",
        margin=dict(t=70, b=40, l=50, r=30),
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=f"{sheet_title}_broken_chart",
    )

    st.divider()

    # ----------------------------------------------
    # DRYER-WISE SUMMARY
    # ----------------------------------------------

    st.subheader("Dryer-wise Summary")

    dryer_summary = (
        filtered_df.groupby("Dryer No")
        .agg(
            Average_Broken=("Broken", "mean"),
            Batch_Count=("Batch No", "nunique"),
            Minimum_Broken=("Broken", "min"),
            Maximum_Broken=("Broken", "max"),
        )
        .reindex(active_dryers)
        .rename_axis("Dryer")
        .reset_index()
        .round(2)
    )

    st.dataframe(
        dryer_summary,
        use_container_width=True,
        hide_index=True,
    )

    # ----------------------------------------------
    # BATCH RECORDS
    # ----------------------------------------------

    st.subheader("Batch Records")

    st.dataframe(
        filtered_df.sort_values("Batch No"),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download filtered data",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{sheet_title}_filtered_mill_data.csv",
        mime="text/csv",
        key=f"{sheet_title}_download",
    )

    # ----------------------------------------------
    # PADDY-WISE DRYER PERFORMANCE
    # ----------------------------------------------

    st.divider()
    st.subheader("Paddy-wise Dryer Performance")

    for paddy in sorted(
        filtered_df["Paddy Type"].dropna().unique()
    ):
        st.markdown(f"### Paddy Type: {paddy}")

        paddy_df = filtered_df[
            filtered_df["Paddy Type"] == paddy
        ].copy()

        # Only include dryers that processed this paddy type.
        paddy_dryers = [
            dryer
            for dryer in active_dryers
            if dryer in paddy_df["Dryer No"].unique()
        ]

        paddy_summary = (
            paddy_df.groupby("Dryer No")
            .agg(
                **{
                    f"Avg {column}": (column, "mean")
                    for column in AVERAGE_COLUMNS
                },
                **{
                    "Batch Count": ("Batch No", "nunique")
                },
            )
            .reindex(paddy_dryers)
            .rename_axis("Dryer")
            .reset_index()
        )

        # Overall averages are calculated from all batches,
        # not from the average of each dryer's averages.
        total_row = {
            "Dryer": "TOTAL",
            "Batch Count": paddy_df["Batch No"].nunique(),
        }

        for column in AVERAGE_COLUMNS:
            total_row[f"Avg {column}"] = paddy_df[column].mean()

        paddy_summary = pd.concat(
            [
                paddy_summary,
                pd.DataFrame([total_row]),
            ],
            ignore_index=True,
        )

        for column in AVERAGE_COLUMNS:
            average_column = f"Avg {column}"
            paddy_summary[average_column] = (
                paddy_summary[average_column].round(2)
            )

        paddy_summary["Batch Count"] = (
            paddy_summary["Batch Count"]
            .fillna(0)
            .astype(int)
        )

        st.dataframe(
            paddy_summary,
            use_container_width=True,
            hide_index=True,
        )


# --------------------------------------------------
# LOAD AND RENDER ALL WORKSHEETS
# --------------------------------------------------

try:
    worksheets = get_worksheets(SHEET_ID)

    if not worksheets:
        st.error("No worksheets found in the Google spreadsheet.")
        st.stop()

except requests.HTTPError as error:
    st.error(
        "Could not access the Google Sheets API. Check that the "
        "Google Sheets API is enabled and that your API key or "
        "credentials are configured correctly. "
        f"Details: {error}"
    )
    st.stop()

except Exception as error:
    st.error(f"Could not discover worksheets. Details: {error}")
    st.stop()


# Create one dashboard tab for every worksheet.
tabs = st.tabs([
    sheet["title"]
    for sheet in worksheets
])

for tab, sheet in zip(tabs, worksheets):
    with tab:
        try:
            raw_df = load_sheet(
                SHEET_ID,
                sheet["title"],
            )

            if raw_df.empty:
                st.warning(
                    f"Worksheet '{sheet['title']}' is empty."
                )
                continue

            cleaned_df = clean_data(raw_df)
            render_dashboard(
                cleaned_df,
                sheet["title"],
            )

        except requests.HTTPError as error:
            st.error(
                f"Could not load worksheet '{sheet['title']}'. "
                f"Details: {error}"
            )

        except Exception as error:
            st.error(
                f"Error processing worksheet '{sheet['title']}': "
                f"{error}"
            )
