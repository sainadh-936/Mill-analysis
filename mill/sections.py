"""Dashboard building blocks.

Every section has the same signature:

    section(df: pd.DataFrame, ctx: TabContext) -> None

`df` is the cleaned, filtered data for one worksheet. A page chooses which
sections to show, and in which order, by passing a list to `render_tab`.
To add a new chart, write one more function with this signature.
"""

from dataclasses import dataclass, field

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from mill.config import AVERAGE_COLUMNS


@dataclass
class TabContext:
    sheet_name: str
    key_prefix: str
    dryers: list = field(default_factory=list)  # active dryers, in display order


def _mean_text(series):
    return f"{series.mean():.2f}" if series.notna().any() else "N/A"


def _summary_with_total(df, group_column, metrics, group_order, label):
    """Average of each metric per group, plus a TOTAL row.

    The TOTAL row is calculated from all batches, not from the average of
    each group's averages.
    """
    summary = (
        df.groupby(group_column)
        .agg(
            **{f"Avg {column}": (column, "mean") for column in metrics},
            **{"Batch Count": ("Batch No", "nunique")},
        )
        .reindex(group_order)
        .rename_axis(label)
        .reset_index()
    )

    total_row = {label: "TOTAL", "Batch Count": df["Batch No"].nunique()}
    for column in metrics:
        total_row[f"Avg {column}"] = df[column].mean()

    summary = pd.concat([summary, pd.DataFrame([total_row])], ignore_index=True)

    for column in metrics:
        summary[f"Avg {column}"] = summary[f"Avg {column}"].round(2)

    summary["Batch Count"] = summary["Batch Count"].fillna(0).astype(int)
    return summary


# --------------------------------------------------
# SECTIONS FOR DRYER TABS (layouts A and B)
# --------------------------------------------------

def kpi_cards(df, ctx):
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Batches", f"{df['Batch No'].nunique():,}")
    col2.metric("Average Broken", _mean_text(df["Broken"]))
    col3.metric("Average Good Rice", _mean_text(df["Rice"]))
    col4.metric("Average Paya/Dish", _mean_text(df["Paya/Dish"]))
    col5.metric("Average Total", _mean_text(df["Total"]))


def broken_by_dryer_chart(df, ctx):
    st.subheader("Broken vs Batch Number — Dryer-wise")

    if not ctx.dryers:
        st.info("No dryer data to chart.")
        return

    num_cols = 2
    num_rows = (len(ctx.dryers) + num_cols - 1) // num_cols

    fig = make_subplots(
        rows=num_rows,
        cols=num_cols,
        subplot_titles=[f"Dryer {dryer}" for dryer in ctx.dryers],
        vertical_spacing=0.09,
        horizontal_spacing=0.10,
    )

    for index, dryer in enumerate(ctx.dryers):
        row = (index // num_cols) + 1
        col = (index % num_cols) + 1

        dryer_df = (
            df[df["Dryer No"] == dryer]
            .dropna(subset=["Batch No", "Broken"])
            .sort_values("Batch No")
        )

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
        fig.update_xaxes(title_text="Batch No", row=row, col=col)
        fig.update_yaxes(title_text="Broken", row=row, col=col)

    fig.update_layout(
        height=max(400, num_rows * 350),
        showlegend=False,
        template="plotly_dark",
        margin=dict(t=70, b=40, l=50, r=30),
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key=f"{ctx.key_prefix}_broken_chart",
    )


def dryer_summary_table(df, ctx):
    st.subheader("Dryer-wise Summary")

    dryer_summary = (
        df.groupby("Dryer No")
        .agg(
            Average_Broken=("Broken", "mean"),
            Batch_Count=("Batch No", "nunique"),
            Minimum_Broken=("Broken", "min"),
            Maximum_Broken=("Broken", "max"),
        )
        .reindex(ctx.dryers)
        .rename_axis("Dryer")
        .reset_index()
        .round(2)
    )

    st.dataframe(dryer_summary, width="stretch", hide_index=True)


def paddy_wise_performance(df, ctx):
    st.subheader("Paddy-wise Dryer Performance")

    for paddy in sorted(df["Paddy Type"].dropna().unique()):
        st.markdown(f"### Paddy Type: {paddy}")

        paddy_df = df[df["Paddy Type"] == paddy]

        # Only include dryers that processed this paddy type.
        paddy_dryers = [
            dryer
            for dryer in ctx.dryers
            if dryer in paddy_df["Dryer No"].unique()
        ]

        st.dataframe(
            _summary_with_total(
                paddy_df, "Dryer No", AVERAGE_COLUMNS, paddy_dryers, "Dryer"
            ),
            width="stretch",
            hide_index=True,
        )


# --------------------------------------------------
# SECTIONS THAT WORK ON ANY TAB
# --------------------------------------------------

def batch_records_table(df, ctx):
    st.subheader("Batch Records")

    st.dataframe(
        df.sort_values("Batch No"),
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        "Download filtered data",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"{ctx.sheet_name}_filtered_mill_data.csv",
        mime="text/csv",
        key=f"{ctx.key_prefix}_download",
    )


# --------------------------------------------------
# SECTION FACTORIES (configured with a list of metric columns)
# --------------------------------------------------

def metric_kpis(metrics):
    """KPI cards: batch count + the average of each metric."""

    def section(df, ctx):
        columns = st.columns(len(metrics) + 1)
        columns[0].metric("Total Batches", f"{df['Batch No'].nunique():,}")
        for column, metric in zip(columns[1:], metrics):
            column.metric(f"Average {metric}", _mean_text(df[metric]))

    return section


def batch_trend_chart(metrics):
    """One line chart with a line per metric against Batch No."""

    def section(df, ctx):
        st.subheader(f"{' & '.join(metrics)} vs Batch Number")

        chart_df = df.sort_values("Batch No")
        fig = go.Figure()

        for metric in metrics:
            metric_df = chart_df.dropna(subset=["Batch No", metric])
            fig.add_trace(
                go.Scatter(
                    x=metric_df["Batch No"],
                    y=metric_df[metric],
                    mode="lines+markers",
                    name=metric,
                    marker=dict(size=6),
                    line=dict(width=2),
                    customdata=metric_df[["Paddy Type"]].values,
                    hovertemplate=(
                        "Batch: %{x}<br>"
                        f"{metric}: %{{y}}<br>"
                        "Paddy: %{customdata[0]}"
                        "<extra></extra>"
                    ),
                )
            )

        fig.update_layout(
            height=420,
            template="plotly_dark",
            xaxis_title="Batch No",
            margin=dict(t=40, b=40, l=50, r=30),
        )

        st.plotly_chart(
            fig,
            width="stretch",
            key=f"{ctx.key_prefix}_trend_{'_'.join(metrics)}",
        )

    return section


def paddy_summary(metrics):
    """Average of each metric per paddy type, plus a TOTAL row."""

    def section(df, ctx):
        st.subheader("Paddy-wise Summary")
        paddies = sorted(df["Paddy Type"].dropna().unique())
        st.dataframe(
            _summary_with_total(df, "Paddy Type", metrics, paddies, "Paddy Type"),
            width="stretch",
            hide_index=True,
        )

    return section


DEFAULT_SECTIONS = [
    kpi_cards,
    broken_by_dryer_chart,
    dryer_summary_table,
    batch_records_table,
    paddy_wise_performance,
]
