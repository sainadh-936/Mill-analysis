# Rice Mill Production Dashboard

A Streamlit dashboard for batch-level rice mill production. It reads a Google
Spreadsheet and shows one page per worksheet tab. Pages are switched with the
buttons at the top of the page (on laptops and phones).

## Pages and column layouts

| Page | Layout | Header row in the sheet |
|---|---|---|
| Dry Paddy, AFTER COOKING | A | Batch No, Dryer No, Paddy Type, Broken, Chaki, Paya/Dish, Rice, Total |
| BEFORE COOKING, 3RD WHITNER, 2ND SILKY | B | BATCH NO, PADDY, DRY NO, RICE, CHAKI, BROKEN, DISH, TOTAL |
| FINAL | C | BATCH NO, PADDY, RICE, CHAKI, BROKEN, DISH, PADDY FLOW METER, RICE FLOW METER, OUTURN |

Layouts A and B are renamed to the same standard columns, so they share the
same dashboard: KPI cards, Broken vs batch per dryer, dryer summary, batch
records (with CSV download) and paddy-wise dryer performance. FINAL has no
dryer, so it shows KPI cards (including Dish and Outurn), a Broken & Outurn
trend chart, a paddy-wise summary and the batch records.

Data rules:

- Header matching ignores case and extra spaces.
- DISH cells written as seeds are converted at **4 seeds = 0.1**
  (`"2 SEEDS"` → 0.05). Other cells are read as numbers; blanks stay missing.
- Rows with a blank or unrecognised dryer are excluded from the analysis, with
  a warning. Rows with a blank paddy type are dropped.
- A tab with only batch numbers shows "No data entered yet".
- A tab missing from the spreadsheet shows
  `Sheet "<name>" is not available in the spreadsheet.`

## Project structure

```
app.py              entry point: page config + navigation
mill/config.py      spreadsheet id, tab names, column layouts, dish rule
mill/sources.py     Google Sheets auth and loading (cached 5 minutes)
mill/cleaning.py    renaming, validation and type conversion (pure pandas)
mill/filters.py     sidebar filters (dryer + paddy, or paddy only)
mill/sections.py    dashboard building blocks
mill/dashboard.py   render_tab(): load → clean → filter → sections
sheet_pages/        one file per worksheet tab
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` (it is git-ignored) with **one** of:

```toml
# Service account (recommended); share the sheet with its client_email
[gcp_service_account]
type = "service_account"
project_id = "..."
private_key = "..."
client_email = "..."
# ...rest of the service-account JSON fields

# or an OAuth access token / API key
[google_sheets]
access_token = "..."
api_key = "..."
```

Run:

```bash
streamlit run app.py
```

## Changing things

**Rename a tab:** change its constant in `mill/config.py`.

**Add a tab:** add a constant in `mill/config.py`, copy a file in
`sheet_pages/`, and add an `st.Page(...)` entry in `app.py`. If the new tab has
different headers, add a column map in `config.py` and a cleaner in
`mill/cleaning.py` (see `clean_layout_b` / `clean_final`).

**Customise one tab's dashboard:** edit the `sections=[...]` list in that
tab's page file. A section is any function `section(df, ctx)`; put new ones in
`mill/sections.py` or directly in the page file. Other tabs are unaffected.
