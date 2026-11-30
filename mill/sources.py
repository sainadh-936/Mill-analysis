"""Google Sheets access: authentication, worksheet discovery and loading."""

from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st

from mill.config import SHEETS_API


# --------------------------------------------------
# AUTHENTICATION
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
# WORKSHEET DISCOVERY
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


def available_sheet_titles(spreadsheet_id):
    """Titles of all worksheets in the spreadsheet (cached via get_worksheets)."""
    return {sheet.get("title", "") for sheet in get_worksheets(spreadsheet_id)}


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

def rows_to_dataframe(rows):
    """Turn Sheets API rows (first row = headers) into a DataFrame."""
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


@st.cache_data(ttl=300)
def load_sheet(spreadsheet_id, sheet_title):
    # Quote the worksheet name as an A1 range.
    # Escaping single quotes handles names such as: Paddy's Data
    escaped_title = sheet_title.replace("'", "''")
    range_name = f"'{escaped_title}'!A:ZZ"

    response = sheets_request(
        f"{SHEETS_API}/{spreadsheet_id}/values/{quote(range_name, safe='')}",
    )

    return rows_to_dataframe(response.json().get("values", []))
