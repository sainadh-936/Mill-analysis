"""Production journey: the processing stages a batch passes through, in order.

Pure data logic (no Streamlit widgets). The page and the views live in
sheet_pages/journey.py and mill/journey_view.py.

To add or reorder a stage, edit STAGES below.
"""

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

from mill.cleaning import (
    clean_data,
    clean_final,
    clean_layout_b,
    clean_layout_b_no_dryer,
    has_entered_data,
    valid_analysis_rows,
)
from mill.config import (
    AFTER_COOKING,
    EXPECTED_DRYERS,
    BEFORE_COOKING,
    FINAL,
    SECOND_SILKY,
    SHEET_ID,
    THIRD_WHITENER,
)
from mill.sections import summary_with_total
from mill.sources import available_sheet_titles, load_sheet

# Display labels for standard column names ("Paya/Dish" matches the sheet's DISH).
MEASURE_LABELS = {"Paya/Dish": "Dish"}

DRYER_STAGE_MEASURES = ["Rice", "Chaki", "Broken", "Paya/Dish", "Total"]
FINAL_STAGE_MEASURES = ["Rice", "Chaki", "Broken", "Dish", "Outurn"]


@dataclass(frozen=True)
class Stage:
    key: str
    label: str
    sheet: str
    cleaner: Callable
    has_dryer: bool
    measures: tuple  # candidate measurement columns, in display order


STAGES = [
    Stage("before_cooking", "Before Cooking", BEFORE_COOKING, clean_layout_b, True, tuple(DRYER_STAGE_MEASURES)),
    Stage("after_cooking", "After Cooking", AFTER_COOKING, clean_data, True, tuple(DRYER_STAGE_MEASURES)),
    Stage("third_whitener", "3rd Whitner", THIRD_WHITENER, clean_layout_b_no_dryer, False, tuple(DRYER_STAGE_MEASURES)),
    Stage("second_silky", "2nd Silky", SECOND_SILKY, clean_layout_b_no_dryer, False, tuple(DRYER_STAGE_MEASURES)),
    Stage("final", "Final", FINAL, clean_final, False, tuple(FINAL_STAGE_MEASURES)),
]


@dataclass
class StageData:
    stage: Stage
    status: str  # "ok" | "missing_sheet" | "no_data" | "error"
    df: pd.DataFrame = field(default_factory=pd.DataFrame)
    columns: list = field(default_factory=list)  # measures with at least one value
    message: str = ""


def measure_label(column):
    return MEASURE_LABELS.get(column, column)


def _filled_columns(df, candidates):
    return [c for c in candidates if c in df.columns and df[c].notna().any()]


def load_stage(stage, titles):
    """Load and clean one stage. Never raises: failures become a status."""
    if stage.sheet not in titles:
        return StageData(stage, "missing_sheet", message=f'Sheet "{stage.sheet}" is not available.')
    try:
        raw = load_sheet(SHEET_ID, stage.sheet)
        if raw.empty:
            return StageData(stage, "no_data")
        df = stage.cleaner(raw)
        if not has_entered_data(df):
            return StageData(stage, "no_data")
        df, _ = valid_analysis_rows(df, has_dryer=stage.has_dryer)
        columns = _filled_columns(df, stage.measures)
        if df.empty or not columns:
            return StageData(stage, "no_data")
        return StageData(stage, "ok", df=df, columns=columns)
    except Exception as error:  # one bad sheet must not break the page
        return StageData(stage, "error", message=str(error))


def load_all_stages():
    """Returns (list[StageData], error message or "")."""
    try:
        titles = available_sheet_titles(SHEET_ID)
    except Exception as error:
        return [StageData(s, "error", message=str(error)) for s in STAGES], str(error)
    return [load_stage(stage, titles) for stage in STAGES], ""


def _batch_label(value):
    return int(value) if float(value).is_integer() else value


def last_n_batches(stage_data, n):
    """Highest n batch numbers found in any stage, newest first."""
    batches = set()
    for data in stage_data:
        if data.status == "ok":
            batches.update(data.df["Batch No"].dropna().tolist())
    return [_batch_label(b) for b in sorted(batches, reverse=True)[:n]]


def batch_journey(stage_data, batch):
    """One entry per stage describing `batch` at that stage.

    Each entry: {key, label, available, dryers, paddy, values:[{label, value, delta}]}
    `delta` is the change from the most recent earlier stage that has the
    same measure for this batch (None if there is none).
    """
    journey = []
    previous = {}  # measure label -> latest value seen at an earlier stage

    for data in stage_data:
        entry = {
            "key": data.stage.key,
            "label": data.stage.label,
            "available": False,
            "dryers": [],
            "paddy": [],
            "values": [],
        }
        rows = data.df[data.df["Batch No"] == batch] if data.status == "ok" else pd.DataFrame()

        if not rows.empty:
            entry["available"] = True
            if data.stage.has_dryer:
                entry["dryers"] = sorted(rows["Dryer No"].astype(str).unique().tolist())
            entry["paddy"] = sorted(rows["Paddy Type"].astype(str).unique().tolist())

            for column in data.columns:
                # More than one row (e.g. split across dryers) -> average.
                value = rows[column].mean()
                if pd.isna(value):
                    continue
                label = measure_label(column)
                delta = value - previous[label] if label in previous else None
                entry["values"].append(
                    {
                        "label": label,
                        "value": round(float(value), 2),
                        "delta": None if delta is None else round(float(delta), 2),
                    }
                )
                previous[label] = value

        journey.append(entry)

    return journey


def stage_summary(data, batches):
    """Summary table for one stage over `batches`, or None if nothing to show.

    Dryer stages: one row per dryer. Other stages: one row per paddy type.
    Both end with a TOTAL row averaged over all batches.
    """
    if data.status != "ok":
        return None
    df = data.df[data.df["Batch No"].isin(batches)]
    if df.empty:
        return None

    columns = _filled_columns(df, data.columns)
    if not columns:
        return None

    if data.stage.has_dryer:
        present = set(df["Dryer No"].unique())
        order = [d for d in EXPECTED_DRYERS if d in present]
        table = summary_with_total(df, "Dryer No", columns, order, "Dryer")
    else:
        order = sorted(df["Paddy Type"].unique())
        table = summary_with_total(df, "Paddy Type", columns, order, "Paddy")

    table = table.rename(columns={f"Avg {c}": measure_label(c) for c in columns})
    table = table.rename(columns={"Batch Count": "Batches"})
    return table, df["Batch No"].nunique()
