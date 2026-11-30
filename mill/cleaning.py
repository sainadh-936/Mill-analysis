"""Data cleaning: pure pandas, no Streamlit."""

import re
from functools import partial

import pandas as pd

from mill.config import (
    AVERAGE_COLUMNS,
    DISH_UNIT_VALUE,
    EXPECTED_DRYERS,
    FINAL_METRICS,
    FINAL_REQUIRED_COLUMNS,
    LAYOUT_B_COLUMNS,
    LAYOUT_C_COLUMNS,
    REQUIRED_COLUMNS,
    SEEDS_PER_DISH_UNIT,
)

DRYER_ALIASES = {
    "MILTECH": "MTECH",
    "MILETECH": "MTECH",
    "M TECH": "MTECH",
}

SEEDS_PATTERN = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*SEEDS?\s*$", re.IGNORECASE)


def _header_key(name):
    """Case- and whitespace-insensitive key used to match headers."""
    return re.sub(r"\s+", " ", str(name)).strip().upper()


def normalize_dryer(value):
    value = str(value).strip().upper()
    value = re.sub(r"^DRYER\s*", "", value)
    value = DRYER_ALIASES.get(value, value)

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


def dish_to_number(value):
    """Convert "n SEED(S)" text to a dish value (4 seeds = 0.1).

    Any other value is returned unchanged so normal numeric parsing applies.
    """
    match = SEEDS_PATTERN.match(str(value))
    if match:
        seeds = float(match.group(1))
        return seeds / SEEDS_PER_DISH_UNIT * DISH_UNIT_VALUE
    return value


def clean_data(
    source_df,
    column_map=None,
    required=REQUIRED_COLUMNS,
    numeric=None,
    has_dryer=True,
    dish_column="Paya/Dish",
):
    """Rename, validate and type-convert one worksheet.

    column_map: sheet header -> standard name (matched ignoring case/spaces).
    required:   standard columns that must exist after renaming.
    numeric:    columns converted to numbers (default: Batch No + AVERAGE_COLUMNS).
    has_dryer:  normalise the "Dryer No" column.
    dish_column: column where "n SEEDS" text is converted.
    """
    if numeric is None:
        numeric = ["Batch No", *AVERAGE_COLUMNS]

    df = source_df.copy()

    # Normalize column names.
    df.columns = df.columns.astype(str).str.strip()

    # Remove blank columns exported as Unnamed: ...
    df = df.loc[
        :,
        ~df.columns.str.match(r"^Unnamed", case=False) & (df.columns != ""),
    ]

    # Rename headers to standard names, ignoring case and extra spaces.
    rename_lookup = {_header_key(name): name for name in [*required, *numeric]}
    rename_lookup.update(
        {_header_key(source): target for source, target in (column_map or {}).items()}
    )
    df = df.rename(
        columns={
            column: rename_lookup[_header_key(column)]
            for column in df.columns
            if _header_key(column) in rename_lookup
        }
    )

    missing_columns = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Remove fully empty rows.
    df = df.dropna(how="all").copy()

    if has_dryer:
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

    if dish_column in df.columns:
        df[dish_column] = df[dish_column].apply(dish_to_number)

    for column in numeric:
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


def has_entered_data(df, id_column="Batch No"):
    """True if any row has a value in a column other than the batch number."""
    other = df.drop(columns=[id_column], errors="ignore")
    if other.empty:
        return False
    filled = other.apply(
        lambda column: column.notna() & column.astype(str).str.strip().ne("")
    )
    return bool(filled.to_numpy().any())


# Ready-made cleaners for the page files.
clean_layout_a = clean_data

clean_layout_b = partial(clean_data, column_map=LAYOUT_B_COLUMNS)

clean_final = partial(
    clean_data,
    column_map=LAYOUT_C_COLUMNS,
    required=FINAL_REQUIRED_COLUMNS,
    numeric=["Batch No", *FINAL_METRICS],
    has_dryer=False,
    dish_column="Dish",
)


def clean_layout_b_no_dryer(source_df):
    """Layout B for stages that do not use dryers (3RD WHITNER, 2ND SILKY).

    The sheet's DRY NO column is dropped and not required.
    """
    df = source_df.loc[
        :, [_header_key(column) != "DRY NO" for column in source_df.columns]
    ]
    return clean_data(
        df,
        column_map={k: v for k, v in LAYOUT_B_COLUMNS.items() if k != "DRY NO"},
        required=[c for c in REQUIRED_COLUMNS if c != "Dryer No"],
        has_dryer=False,
    )


def valid_analysis_rows(df, has_dryer):
    """Rows usable for analysis, and how many were dropped for a bad dryer.

    Rows with a blank paddy type are always dropped (silently). When the
    stage has dryers, rows with a blank or unrecognised dryer are dropped
    and counted.
    """
    keep = df["Paddy Type"].ne("")
    invalid_dryer_count = 0
    if has_dryer:
        dryer_ok = df["Dryer No"].isin(EXPECTED_DRYERS)
        invalid_dryer_count = int((~dryer_ok).sum())
        keep &= dryer_ok
    return df[keep], invalid_dryer_count
