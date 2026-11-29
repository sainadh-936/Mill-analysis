
# import re
# from pathlib import Path

# import pandas as pd
# import plotly.graph_objects as go
# import plotly.express as px
# import streamlit as st
# from plotly.subplots import make_subplots


# st.set_page_config(
#     page_title="Rice Mill Dashboard",
#     page_icon="📊",
#     layout="wide"
# )

# st.title("Rice Mill Production Dashboard")
# st.caption("Batch-level production and dryer performance")


# DRYERS = ["1", "2", "3", "4", "5", "6", "SKF", "MTECH"]

# REQUIRED_COLUMNS = [
#     "Batch No", "Dryer No", "Paddy Type",
#     "Broken", "Chaki", "Paya/Dish", "Rice", "Total"
# ]


# @st.cache_data
# def load_data(file_bytes):
#     from io import BytesIO

#     # Read all columns as strings initially.
#     # This prevents SKF and MTECH from being treated as missing values.
#     df = pd.read_csv(
#         BytesIO(file_bytes),
#         dtype=str,
#         skipinitialspace=True
#     )

#     # Clean column names
#     df.columns = df.columns.str.strip()

#     # Remove unnecessary columns created by blank spreadsheet columns
#     df = df.loc[
#         :,
#         ~df.columns.str.match(r"^Unnamed", case=False)
#     ]

#     # Validate required columns
#     missing = [
#         col for col in REQUIRED_COLUMNS
#         if col not in df.columns
#     ]

#     if missing:
#         raise ValueError(f"Missing columns: {missing}")

#     # Remove completely empty rows
#     df = df.dropna(how="all")

#     # Clean dryer identifiers
#     df["Dryer No"] = (
#         df["Dryer No"]
#         .fillna("")
#         .str.strip()
#         .str.upper()
#     )

#     # Handle numeric dryer IDs such as 1, 1.0, Dryer 1
#     def normalize_dryer(value):
#         value = value.strip().upper()
#         value = re.sub(r"^DRYER\s*", "", value)

#         aliases = {
#             "MILTECH": "MTECH",
#             "MILETECH": "MTECH",
#             "M TECH": "MTECH"
#         }

#         value = aliases.get(value, value)

#         if value in DRYERS:
#             return value

#         try:
#             number = float(value)
#             if number.is_integer():
#                 normalized = str(int(number))
#                 if normalized in DRYERS:
#                     return normalized
#         except (ValueError, TypeError):
#             pass

#         return value

#     df["Dryer No"] = df["Dryer No"].apply(normalize_dryer)

#     # Normalize text fields
#     df["Paddy Type"] = (
#         df["Paddy Type"]
#         .fillna("")
#         .str.strip()
#         .str.upper()
#     )

#     # Convert numeric columns
#     numeric_columns = [
#         "Batch No", "Broken", "Chaki",
#         "Paya/Dish", "Rice", "Total"
#     ]

#     for col in numeric_columns:
#         df[col] = pd.to_numeric(df[col], errors="coerce")

#     # Keep rows that have an actual batch number
#     df = df.dropna(subset=["Batch No"])

#     return df


# # Load CSV
# uploaded_file = st.sidebar.file_uploader(
#     "Upload mill data CSV",
#     type=["csv"]
# )

# if uploaded_file:
#     file_bytes = uploaded_file.getvalue()
# elif Path("mill_data.csv").exists():
#     file_bytes = Path("mill_data.csv").read_bytes()
# else:
#     st.error("Please upload mill_data.csv.")
#     st.stop()

# try:
#     df = load_data(file_bytes)
# except Exception as error:
#     st.error(f"Data loading error: {error}")
#     st.stop()


# # Identify invalid or missing dryer entries
# invalid_dryer_rows = df[
#     ~df["Dryer No"].isin(DRYERS)
# ]

# if not invalid_dryer_rows.empty:
#     st.warning(
#         f"{len(invalid_dryer_rows)} batch records have missing "
#         "or unrecognized dryer IDs. They are excluded from "
#         "dryer charts. Check the source spreadsheet."
#     )

# # Only recognized dryer records for analysis
# valid_df = df[df["Dryer No"].isin(DRYERS)].copy()

# if valid_df.empty:
#     st.error("No valid dryer records found.")
#     st.stop()


# # Sidebar filters
# st.sidebar.header("Filters")

# filtered_df = valid_df.copy()

# selected_dryers = st.sidebar.multiselect(
#     "Dryer",
#     DRYERS,
#     default=DRYERS
# )

# paddy_types = sorted(
#     filtered_df["Paddy Type"].unique().tolist()
# )

# selected_paddy = st.sidebar.multiselect(
#     "Paddy Type",
#     paddy_types,
#     default=paddy_types
# )

# filtered_df = filtered_df[
#     filtered_df["Dryer No"].isin(selected_dryers)
#     & filtered_df["Paddy Type"].isin(selected_paddy)
# ]

# if filtered_df.empty:
#     st.warning("No records match the selected filters.")
#     st.stop()


# # KPI cards
# col1, col2, col3, col4, col5 = st.columns(5)

# col1.metric(
#     "Total Batches",
#     f"{filtered_df['Batch No'].nunique():,}"
# )

# col2.metric(
#     "Average Broken",
#     f"{filtered_df['Broken'].mean():.2f}"
# )

# col3.metric(
#     "Average Good Rice",
#     f"{filtered_df['Rice'].mean():.2f}"
# )

# col4.metric(
#     "Total Avg Paya",
#     f"{filtered_df['Paya/Dish'].mean():.2f}"
# )

# col5.metric(
#     "Toal Avg Rice",
#     f"{filtered_df['Total'].mean():.2f}"
# )


# st.divider()


# # Eight individual line graphs
# st.subheader("Broken vs Batch Number — Dryer-wise")

# fig = make_subplots(
#     rows=4,
#     cols=2,
#     subplot_titles=[f"Dryer {dryer}" for dryer in DRYERS],
#     vertical_spacing=0.09,
#     horizontal_spacing=0.10
# )

# for index, dryer in enumerate(DRYERS):

#     row = (index // 2) + 1
#     col = (index % 2) + 1

#     dryer_df = filtered_df[
#         filtered_df["Dryer No"] == dryer
#     ].dropna(subset=["Batch No", "Broken"])

#     dryer_df = dryer_df.sort_values("Batch No")

#     fig.add_trace(
#         go.Scatter(
#             x=dryer_df["Batch No"],
#             y=dryer_df["Broken"],
#             mode="lines+markers",
#             name=f"Dryer {dryer}",
#             marker=dict(size=6),
#             line=dict(width=2),
#             customdata=dryer_df[["Paddy Type"]].values,
#             hovertemplate=(
#                 "Batch: %{x}<br>"
#                 "Broken: %{y}<br>"
#                 "Paddy: %{customdata[0]}"
#                 "<extra></extra>"
#             )
#         ),
#         row=row,
#         col=col
#     )

#     fig.update_xaxes(
#         title_text="Batch No",
#         row=row,
#         col=col
#     )

#     fig.update_yaxes(
#         title_text="Broken",
#         row=row,
#         col=col
#     )

# fig.update_layout(
#     height=1250,
#     showlegend=False,
#     template="plotly_dark",
#     margin=dict(t=70, b=40, l=50, r=30)
# )

# st.plotly_chart(fig, use_container_width=True)


# st.divider()


# # Dryer-wise summary table
# st.subheader("Dryer-wise Summary")

# dryer_summary = (
#     filtered_df.groupby("Dryer No")["Broken"]
#     .agg(
#         Average_Broken="mean",
#         Batch_Count="count",
#         Minimum_Broken="min",
#         Maximum_Broken="max"
#     )
#     .reindex(DRYERS)
#     .reset_index()
# )

# st.dataframe(
#     dryer_summary,
#     use_container_width=True,
#     hide_index=True
# )


# # Detailed records
# st.subheader("Batch Records")

# st.dataframe(
#     filtered_df.sort_values("Batch No"),
#     use_container_width=True,
#     hide_index=True
# )

# st.download_button(
#     "Download filtered data",
#     data=filtered_df.to_csv(index=False).encode("utf-8"),
#     file_name="filtered_mill_data.csv",
#     mime="text/csv"
# )




# # Paddy-wise dryer performance
# st.divider()
# st.subheader("Paddy-wise Dryer Performance")

# average_columns = [
#     "Broken",
#     "Chaki",
#     "Paya/Dish",
#     "Rice",
#     "Total"
# ]

# for paddy in sorted(filtered_df["Paddy Type"].dropna().unique()):

#     st.markdown(f"### Paddy Type: {paddy}")

#     paddy_df = filtered_df[
#         filtered_df["Paddy Type"] == paddy
#     ]

#     paddy_summary = (
#         paddy_df.groupby("Dryer No")
#         .agg(
#             **{
#                 f"Avg {column}": (column, "mean")
#                 for column in average_columns
#             },
#             **{
#                 "Batch Count": ("Batch No", "nunique")
#             }
#         )
#         .reindex(DRYERS)
#         .rename_axis("Dryer")
#         .reset_index()
#     )

#     paddy_summary["Batch Count"] = (
#         paddy_summary["Batch Count"]
#         .fillna(0)
#         .astype(int)
#     )

#     # Calculate overall averages across all batches of this paddy type
#     total_row = {
#         "Dryer": "TOTAL",
#         "Batch Count": paddy_df["Batch No"].nunique()
#     }

#     for column in average_columns:
#         total_row[f"Avg {column}"] = paddy_df[column].mean()

#     # Append TOTAL row
#     paddy_summary = pd.concat(
#         [
#             paddy_summary,
#             pd.DataFrame([total_row])
#         ],
#         ignore_index=True
#     )

#     # Round average values
#     for column in average_columns:
#         avg_column = f"Avg {column}"

#         paddy_summary[avg_column] = (
#             paddy_summary[avg_column].round(2)
#         )

#     st.dataframe(
#         paddy_summary,
#         use_container_width=True,
#         hide_index=True
#     )




import re
from pathlib import Path
from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Rice Mill Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("Rice Mill Production Dashboard")
st.caption("Batch-level production and dryer performance")


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

EXPECTED_DRYERS = ["1", "2", "3", "4", "5", "6", "SKF", "MTECH"]

REQUIRED_COLUMNS = [
    "Batch No",
    "Dryer No",
    "Paddy Type",
    "Broken",
    "Chaki",
    "Paya/Dish",
    "Rice",
    "Total"
]

AVERAGE_COLUMNS = [
    "Broken",
    "Chaki",
    "Paya/Dish",
    "Rice",
    "Total"
]


# --------------------------------------------------
# DATA LOADING AND CLEANING
# --------------------------------------------------

@st.cache_data
def load_data(file_bytes):

    df = pd.read_csv(
        BytesIO(file_bytes),
        dtype=str,
        skipinitialspace=True
    )

    # Clean column names
    df.columns = df.columns.str.strip()

    # Remove unnecessary unnamed columns
    df = df.loc[
        :,
        ~df.columns.str.match(r"^Unnamed", case=False)
    ]

    # Validate required columns
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # Remove completely empty rows
    df = df.dropna(how="all").copy()

    # Normalize dryer identifiers
    def normalize_dryer(value):

        value = str(value).strip().upper()
        value = re.sub(r"^DRYER\s*", "", value)

        aliases = {
            "MILTECH": "MTECH",
            "MILETECH": "MTECH",
            "M TECH": "MTECH"
        }

        value = aliases.get(value, value)

        if value in EXPECTED_DRYERS:
            return value

        # Handle numeric values such as 1.0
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

    # Normalize paddy types
    df["Paddy Type"] = (
        df["Paddy Type"]
        .fillna("")
        .str.strip()
        .str.upper()
    )

    # Convert numeric columns
    numeric_columns = [
        "Batch No",
        "Broken",
        "Chaki",
        "Paya/Dish",
        "Rice",
        "Total"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    # Keep rows with valid batch numbers
    df = df.dropna(subset=["Batch No"])

    return df


# --------------------------------------------------
# LOAD CSV
# --------------------------------------------------

uploaded_file = st.sidebar.file_uploader(
    "Upload mill data CSV",
    type=["csv"]
)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "mill_data.csv"

if uploaded_file:
    file_bytes = uploaded_file.getvalue()

elif DATA_FILE.exists():
    file_bytes = DATA_FILE.read_bytes()

else:
    st.error("Please upload mill_data.csv.")
    st.stop()


try:
    df = load_data(file_bytes)

except Exception as error:
    st.error(f"Data loading error: {error}")
    st.stop()


# --------------------------------------------------
# IDENTIFY VALID DRYERS
# --------------------------------------------------

invalid_dryer_rows = df[
    ~df["Dryer No"].isin(EXPECTED_DRYERS)
]

if not invalid_dryer_rows.empty:

    st.warning(
        f"{len(invalid_dryer_rows)} records have missing "
        "or unrecognized dryer IDs. They are excluded "
        "from dryer analysis."
    )

# Keep only recognized dryer records
valid_df = df[
    df["Dryer No"].isin(EXPECTED_DRYERS)
    & df["Paddy Type"].ne("")
].copy()

if valid_df.empty:
    st.error("No valid dryer records found.")
    st.stop()


# Dynamically identify dryers with actual records
DRYERS = [
    dryer
    for dryer in EXPECTED_DRYERS
    if dryer in valid_df["Dryer No"].unique()
]


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Filters")

filtered_df = valid_df.copy()

selected_dryers = st.sidebar.multiselect(
    "Dryer",
    DRYERS,
    default=DRYERS
)

paddy_types = sorted(
    filtered_df["Paddy Type"].unique().tolist()
)

selected_paddy = st.sidebar.multiselect(
    "Paddy Type",
    paddy_types,
    default=paddy_types
)

filtered_df = filtered_df[
    filtered_df["Dryer No"].isin(selected_dryers)
    & filtered_df["Paddy Type"].isin(selected_paddy)
]

if filtered_df.empty:
    st.warning("No records match the selected filters.")
    st.stop()


# Active dryers after applying filters
active_dryers = [
    dryer
    for dryer in DRYERS
    if dryer in filtered_df["Dryer No"].unique()
]


# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Total Batches",
    f"{filtered_df['Batch No'].nunique():,}"
)

col2.metric(
    "Average Broken",
    f"{filtered_df['Broken'].mean():.2f}"
)

col3.metric(
    "Average Good Rice",
    f"{filtered_df['Rice'].mean():.2f}"
)

col4.metric(
    "Total Avg Paya",
    f"{filtered_df['Paya/Dish'].mean():.2f}"
)

col5.metric(
    "Total Avg Rice",
    f"{filtered_df['Total'].mean():.2f}"
)


st.divider()


# --------------------------------------------------
# DRYER-WISE BROKEN LINE GRAPHS
# --------------------------------------------------

st.subheader("Broken vs Batch Number — Dryer-wise")

num_dryers = len(active_dryers)
num_cols = 2
num_rows = (num_dryers + num_cols - 1) // num_cols

fig = make_subplots(
    rows=num_rows,
    cols=num_cols,
    subplot_titles=[
        f"Dryer {dryer}"
        for dryer in active_dryers
    ],
    vertical_spacing=0.09,
    horizontal_spacing=0.10
)

for index, dryer in enumerate(active_dryers):

    row = (index // num_cols) + 1
    col = (index % num_cols) + 1

    dryer_df = filtered_df[
        filtered_df["Dryer No"] == dryer
    ].dropna(
        subset=["Batch No", "Broken"]
    )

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
            )
        ),
        row=row,
        col=col
    )

    fig.update_xaxes(
        title_text="Batch No",
        row=row,
        col=col
    )

    fig.update_yaxes(
        title_text="Broken",
        row=row,
        col=col
    )

fig.update_layout(
    height=max(400, num_rows * 350),
    showlegend=False,
    template="plotly_dark",
    margin=dict(
        t=70,
        b=40,
        l=50,
        r=30
    )
)

st.plotly_chart(
    fig,
    use_container_width=True
)


st.divider()


# --------------------------------------------------
# DRYER-WISE SUMMARY
# --------------------------------------------------

st.subheader("Dryer-wise Summary")

dryer_summary = (
    filtered_df.groupby("Dryer No")
    .agg(
        Average_Broken=("Broken", "mean"),
        Batch_Count=("Batch No", "nunique"),
        Minimum_Broken=("Broken", "min"),
        Maximum_Broken=("Broken", "max")
    )
    .reindex(active_dryers)
    .rename_axis("Dryer")
    .reset_index()
)

dryer_summary = dryer_summary.round(2)

st.dataframe(
    dryer_summary,
    use_container_width=True,
    hide_index=True
)


# --------------------------------------------------
# DETAILED BATCH RECORDS
# --------------------------------------------------

st.subheader("Batch Records")

st.dataframe(
    filtered_df.sort_values("Batch No"),
    use_container_width=True,
    hide_index=True
)

st.download_button(
    "Download filtered data",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="filtered_mill_data.csv",
    mime="text/csv"
)


# --------------------------------------------------
# PADDY-WISE DRYER PERFORMANCE
# --------------------------------------------------

st.divider()

st.subheader("Paddy-wise Dryer Performance")

for paddy in sorted(
    filtered_df["Paddy Type"].dropna().unique()
):

    st.markdown(f"### Paddy Type: {paddy}")

    paddy_df = filtered_df[
        filtered_df["Paddy Type"] == paddy
    ]

    # Identify only dryers that processed this paddy
    paddy_dryers = [
        dryer
        for dryer in active_dryers
        if dryer in paddy_df["Dryer No"].unique()
    ]

    # Calculate averages for each dryer
    paddy_summary = (
        paddy_df.groupby("Dryer No")
        .agg(
            **{
                f"Avg {column}": (column, "mean")
                for column in AVERAGE_COLUMNS
            },
            **{
                "Batch Count": ("Batch No", "nunique")
            }
        )
        .reindex(paddy_dryers)
        .rename_axis("Dryer")
        .reset_index()
    )

    # Calculate overall averages across all batches
    # of this paddy type
    total_row = {
        "Dryer": "TOTAL",
        "Batch Count": paddy_df["Batch No"].nunique()
    }

    for column in AVERAGE_COLUMNS:
        total_row[f"Avg {column}"] = (
            paddy_df[column].mean()
        )

    # Append TOTAL row
    paddy_summary = pd.concat(
        [
            paddy_summary,
            pd.DataFrame([total_row])
        ],
        ignore_index=True
    )

    # Round average columns
    for column in AVERAGE_COLUMNS:
        avg_column = f"Avg {column}"

        paddy_summary[avg_column] = (
            paddy_summary[avg_column].round(2)
        )

    st.dataframe(
        paddy_summary,
        use_container_width=True,
        hide_index=True
    )
