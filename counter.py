"""Usage counter for your resume numbers.

It stores ONLY numbers (never notes, names, emails or recordings):
  visits, people_debriefed, notes_processed, contacts_created,
  drafts_generated, conversations_transcribed, minutes_transcribed

"visits" = new browser sessions. "people_debriefed" = sessions that organized
at least one set of notes. There are no accounts, so one person on two
devices counts twice; these are close estimates of people, not exact.
Only you can see the numbers, on the hidden admin page (app address + /admin).

Where the numbers live:
  - In a Google Sheet, if GOOGLE_SERVICE_ACCOUNT_JSON and COUNTER_SHEET_ID are set.
    This survives app restarts, so use it for the live demo.
  - Otherwise in a local file, usage_counts.json. Fine on your laptop, but
    Streamlit Cloud wipes it on every restart.

Google Sheet layout (the app fills it in by itself):
  column A = counter name, column B = number
"""

import json
import os

import streamlit as st

COUNTER_NAMES = ["visits", "people_debriefed", "notes_processed", "contacts_created",
                 "drafts_generated", "conversations_transcribed", "minutes_transcribed"]
LOCAL_FILE = "usage_counts.json"


@st.cache_resource
def _get_sheet():
    """Connect to the Google Sheet once and reuse the connection. None if not set up."""
    credentials = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    sheet_id = os.environ.get("COUNTER_SHEET_ID")
    if not credentials or not sheet_id:
        return None
    try:
        import gspread
        client = gspread.service_account_from_dict(json.loads(credentials))
        return client.open_by_key(sheet_id).sheet1
    except Exception as error:
        print(f"Counter: could not open Google Sheet, using local file instead ({error})")
        return None


def where_saved():
    return "Google Sheet" if _get_sheet() else "local file (resets on Streamlit Cloud)"


# ---- reading -------------------------------------------------------------

def _read_local():
    if not os.path.exists(LOCAL_FILE):
        return {}
    with open(LOCAL_FILE) as f:
        return json.load(f)


def _read_sheet(sheet):
    counts = {}
    for row in sheet.get_all_values():
        if len(row) >= 2 and row[1].strip().isdigit():
            counts[row[0]] = int(row[1])
    return counts


@st.cache_data(ttl=60)  # don't hit Google on every click; refresh at most once a minute
def get_counts():
    sheet = _get_sheet()
    try:
        counts = _read_sheet(sheet) if sheet else _read_local()
    except Exception as error:
        print(f"Counter: could not read counts ({error})")
        counts = {}
    return {name: counts.get(name, 0) for name in COUNTER_NAMES}


# ---- adding --------------------------------------------------------------

def add(name, amount=1):
    """Add to a counter. Never crashes the app: counting is nice to have."""
    sheet = _get_sheet()
    try:
        if sheet:
            names_in_column_a = sheet.col_values(1)
            if name in names_in_column_a:
                row = names_in_column_a.index(name) + 1  # sheets count from 1
                current = sheet.cell(row, 2).value or "0"
                sheet.update_cell(row, 2, int(current) + amount)
            else:
                sheet.append_row([name, amount])
        else:
            counts = _read_local()
            counts[name] = counts.get(name, 0) + amount
            with open(LOCAL_FILE, "w") as f:
                json.dump(counts, f, indent=2)
    except Exception as error:
        print(f"Counter: could not save ({error})")

    get_counts.clear()  # so the admin page shows the new number right away
