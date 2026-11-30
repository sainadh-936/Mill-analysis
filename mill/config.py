"""Static configuration: spreadsheet, worksheet names and column layouts."""

# --------------------------------------------------
# GOOGLE SPREADSHEET
# --------------------------------------------------

SHEET_ID = "1iqq2SAjsTGYwkw4uRu9WOHtGHuOIM191CQJYe9gDHDU"
SHEETS_API = "https://sheets.googleapis.com/v4/spreadsheets"

# --------------------------------------------------
# WORKSHEET (TAB) NAMES — must match the sheet exactly
# --------------------------------------------------

DRY_PADDY = "Dry Paddy"
BEFORE_COOKING = "BEFORE COOKING"
AFTER_COOKING = "AFTER COOKING"
THIRD_WHITENER = "3RD WHITNER"  # spelled as in the sheet
SECOND_SILKY = "2ND SILKY"
FINAL = "FINAL"

TAB_NAMES = [
    DRY_PADDY,
    BEFORE_COOKING,
    AFTER_COOKING,
    THIRD_WHITENER,
    SECOND_SILKY,
    FINAL,
]

# --------------------------------------------------
# DRYERS AND STANDARD COLUMNS
# --------------------------------------------------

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
# COLUMN LAYOUTS
# Each map renames a sheet's headers to the standard names above.
# Matching ignores case and extra spaces.
# --------------------------------------------------

# Layout A — Dry Paddy, AFTER COOKING: headers are already standard.
LAYOUT_A_COLUMNS = {}

# Layout B — BEFORE COOKING, 3RD WHITNER, 2ND SILKY.
LAYOUT_B_COLUMNS = {
    "BATCH NO": "Batch No",
    "PADDY": "Paddy Type",
    "DRY NO": "Dryer No",
    "RICE": "Rice",
    "CHAKI": "Chaki",
    "BROKEN": "Broken",
    "DISH": "Paya/Dish",
    "TOTAL": "Total",
}

# Layout C — FINAL: no dryer, no total, plus flow meters and outturn.
LAYOUT_C_COLUMNS = {
    "BATCH NO": "Batch No",
    "PADDY": "Paddy Type",
    "RICE": "Rice",
    "CHAKI": "Chaki",
    "BROKEN": "Broken",
    "DISH": "Dish",
    "PADDY FLOW METER": "Paddy Flow Meter",
    "RICE FLOW METER": "Rice Flow Meter",
    "OUTURN": "Outurn",
}

FINAL_METRICS = ["Rice", "Chaki", "Broken", "Dish", "Outurn"]

FINAL_REQUIRED_COLUMNS = [
    "Batch No",
    "Paddy Type",
    *FINAL_METRICS,
]

# --------------------------------------------------
# DISH SEED CONVERSION
# Cells such as "2 SEEDS" are converted: 4 seeds = 0.1.
# --------------------------------------------------

SEEDS_PER_DISH_UNIT = 4
DISH_UNIT_VALUE = 0.1
