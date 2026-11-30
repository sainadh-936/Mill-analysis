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


def summary_with_total(df, group_column, metrics, group_order, label):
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
# TREND CHART HELPERS
# --------------------------------------------------

SMOOTHING_OPTIONS = list(range(10, 101, 10))
TREND_COLORS = ["#636EFA", "#EF553B", "#00CC96", "#AB63FA", "#FFA15A", "#19D3F3", "#FF6692", "#B6E880"]
AVERAGE_LINE_COLOR = "rgba(160, 160, 160, 0.9)"


def smoothing_control(ctx):
    """Slider for how many batches the trend line averages over."""
    return st.select_slider(
        "Smooth over last N batches",
        options=SMOOTHING_OPTIONS,
        value=SMOOTHING_OPTIONS[0],
        key=f"{ctx.key_prefix}_smooth",
        help="The bold line shows the average of the last N batches, "
        "so short-term ups and downs are evened out.",
    )


def chart_legend_caption(window):
    st.caption(
        f"● Dots = each batch  ·  **Bold line** = average of the last {window} batches"
        "  ·  ┄ Dashed line = overall average"
    )


def trend(values, window):
    """Trailing moving average; uses fewer batches until `window` are available."""
    return pd.Series(values).rolling(window, min_periods=1).mean()


def add_trend_traces(fig, x, y, color, name, window, avg, avg_label,
                     paddy=None, row=None, col=None):
    """Faint batch dots + bold smoothed trend + dashed average line."""
    position = {"row": row, "col": col} if row else {}
    x = pd.Series(x).reset_index(drop=True)
    y = pd.Series(y).reset_index(drop=True)

    hover = "Batch %{x}<br>" + f"{name}: " + "%{y}"
    if paddy is not None:
        hover += "<br>Paddy: %{customdata[0]}"
    fig.add_trace(
        go.Scatter(
            x=x, y=y, mode="markers", name=f"{name} (each batch)",
            marker=dict(size=5, color=color, opacity=0.35),
            customdata=None if paddy is None else pd.DataFrame({"p": list(paddy)}).values,
            hovertemplate=hover + "<extra></extra>",
            showlegend=False,
        ),
        **position,
    )
    fig.add_trace(
        go.Scatter(
            x=x, y=trend(y, window), mode="lines", name=name,
            line=dict(width=3, color=color, shape="spline", smoothing=0.6),
            hovertemplate=f"Batch %{{x}}<br>Average of last {window} batches: " + "%{y:.2f}<extra></extra>",
            showlegend=False,
        ),
        **position,
    )
    if pd.notna(avg):
        fig.add_hline(
            y=avg, line_dash="dash", line_width=1.5, line_color=AVERAGE_LINE_COLOR,
            annotation_text=f"{avg_label} {avg:.1f}", annotation_position="top left",
            annotation_font_size=11, annotation_font_color=AVERAGE_LINE_COLOR,
            **position,
        )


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


def _shared_range(values, pad_ratio=0.08):
    """Common y-axis range so every chart uses the same scale."""
    values = pd.Series(values).dropna()
    if values.empty:
        return None
    low, high = float(values.min()), float(values.max())
    pad = (high - low) * pad_ratio or 1.0
    return [low - pad, high + pad]


def broken_by_dryer_chart(df, ctx):
    st.subheader("Broken vs Batch Number — Dryer-wise")

    if not ctx.dryers:
        st.info("No dryer data to chart.")
        return

    window = smoothing_control(ctx)
    chart_legend_caption(window)

    mill_average = df["Broken"].mean()
    # Same scale on every dryer, so a higher line really means more broken.
    y_range = _shared_range(df["Broken"])

    # One chart per dryer in two columns; Streamlit stacks them on phones.
    columns = st.columns(2)
    for index, dryer in enumerate(ctx.dryers):
        dryer_df = (
            df[df["Dryer No"] == dryer]
            .dropna(subset=["Batch No", "Broken"])
            .sort_values("Batch No")
        )

        fig = go.Figure()
        add_trend_traces(
            fig,
            dryer_df["Batch No"],
            dryer_df["Broken"],
            color=TREND_COLORS[index % len(TREND_COLORS)],
            name="Broken",
            window=window,
            avg=mill_average,
            avg_label="Mill avg",
            paddy=dryer_df["Paddy Type"],
        )
        fig.update_layout(
            title=dict(text=f"Dryer {dryer}", x=0.5, xanchor="center"),
            height=340,
            showlegend=False,
            template="plotly_dark",
            margin=dict(t=50, b=40, l=50, r=20),
            xaxis_title="Batch No",
            yaxis_title="Broken",
            yaxis_range=y_range,
        )

        with columns[index % 2]:
            st.plotly_chart(
                fig,
                width="stretch",
                key=f"{ctx.key_prefix}_broken_chart_{dryer}",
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
            summary_with_total(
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
    """One chart with a smoothed trend (plus batch dots and average) per metric."""

    def section(df, ctx):
        st.subheader(f"{' & '.join(metrics)} vs Batch Number")

        window = smoothing_control(ctx)
        chart_legend_caption(window)

        chart_df = df.sort_values("Batch No")
        # One panel per metric, each with its own scale, sharing the batch axis.
        fig = make_subplots(
            rows=len(metrics),
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.08,
            subplot_titles=list(metrics),
        )

        for index, metric in enumerate(metrics):
            metric_df = chart_df.dropna(subset=["Batch No", metric])
            add_trend_traces(
                fig,
                metric_df["Batch No"],
                metric_df[metric],
                color=TREND_COLORS[index % len(TREND_COLORS)],
                name=metric,
                window=window,
                avg=metric_df[metric].mean(),
                avg_label=f"{metric} avg",
                paddy=metric_df["Paddy Type"],
                row=index + 1,
                col=1,
            )
            fig.update_yaxes(title_text=metric, row=index + 1, col=1)

        fig.update_xaxes(title_text="Batch No", row=len(metrics), col=1)
        fig.update_layout(
            height=280 * len(metrics) + 60,
            showlegend=False,
            template="plotly_dark",
            margin=dict(t=40, b=40, l=50, r=20),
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
            summary_with_total(df, "Paddy Type", metrics, paddies, "Paddy Type"),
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
