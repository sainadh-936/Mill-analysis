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

## Production Journey (first page)

Follows one batch through the processing stages, in order:

**Before Cooking → After Cooking → 3rd Whitner → 2nd Silky → Final**

- Dry Paddy is not part of the journey (its batch numbers are separate).
- A batch is matched across stages by its batch number.
- Choose **Last 10** or **Last 20** batches, then tap a batch. A marker
  travels stage by stage, and each card lights up with that batch's values and
  the change (▲/▼) from the previous stage that has the same measurement.
  **Replay** runs it again.
- Dryer numbers are shown for Before and After Cooking only.
- Only measurements that have values are shown. A stage with no data, or no
  row for the chosen batch, shows **"Data not available"**; it fills in
  automatically once data is entered in the sheet.
- If a batch has several rows in one stage (e.g. split across dryers), its
  values are averaged and all its dryers are listed.
- Below the animation, one summary card per stage covers the selected batches:
  per-dryer averages for Before/After Cooking, per-paddy averages for the other
  stages, each with a TOTAL row.
- Desktop shows stages left to right (→); phones stack them (↓).

To add, remove or reorder a stage, edit `STAGES` in `mill/journey.py`.

## Project structure

```
app.py              entry point: page config + navigation
mill/journey.py     journey stages, batch matching and stage summaries
mill/journey_view.py animated flow and stage summary cards
mill/config.py      spreadsheet id, tab names, column layouts, dish rule
mill/sources.py     Google Sheets auth and loading (cached 5 minutes)
mill/cleaning.py    renaming, validation and type conversion (pure pandas)
mill/filters.py     sidebar filters (dryer + paddy, or paddy only)
mill/sections.py    dashboard building blocks
mill/dashboard.py   render_tab(): load → clean → filter → sections
sheet_pages/        journey page + one file per worksheet tab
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

## Deploying (Streamlit Community Cloud)

After merging a change into `main`, **reboot the app**: Manage app → ⋮ →
Reboot app.

Streamlit Cloud pulls the new files but keeps the same Python process, and
modules already imported (for example `mill/cleaning.py`) stay in memory as
the old version. A newly added page or module that imports a new function from
them then fails with an `ImportError`, even though the code in `main` is
correct. A reboot starts a fresh process that loads every module from the new
code. The same applies locally: restart `streamlit run` after pulling.

## Changing things

**Rename a tab:** change its constant in `mill/config.py`.

**Add a tab:** add a constant in `mill/config.py`, copy a file in
`sheet_pages/`, and add an `st.Page(...)` entry in `app.py`. If the new tab has
different headers, add a column map in `config.py` and a cleaner in
`mill/cleaning.py` (see `clean_layout_b` / `clean_final`).

**Customise one tab's dashboard:** edit the `sections=[...]` list in that
tab's page file. A section is any function `section(df, ctx)`; put new ones in
`mill/sections.py` or directly in the page file. Other tabs are unaffected.
