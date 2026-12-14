""""My contacts": every contact you've saved, as one spreadsheet.

Sorted by company (A to Z), then by seniority inside each company
(Managing Director at the top, Analyst near the bottom), then by name.

Where it lives: in the student's own browser (see browser_store.py), so it's
still there next time. Nothing is saved on a server. It can also be
downloaded as a CSV, and that CSV can be loaded on another device.
"""

import csv
import io
from datetime import date

COLUMNS = ["Company", "Name", "Title", "Office", "Details referenced in email",
           "Follow-up requested", "Email", "Email status", "Event", "Date met",
           "Topics discussed", "Personal details"]

# Seniority at a bank, most senior first. We look for these words in the title.
# Order matters: "managing director" must be checked before plain "director".
SENIORITY = [
    (0, ["chairman", "ceo", "head of", "partner", "founder"]),
    (1, ["managing director", "md"]),
    (2, ["executive director", "senior vice president", "svp", "director", "principal"]),
    (3, ["vice president", "vp"]),
    (4, ["associate"]),
    (5, ["analyst"]),
    (6, ["intern", "summer"]),
    (7, ["recruit", "human resources", "hr", "talent", "campus"]),
]
UNKNOWN_RANK = 8


def seniority_rank(title):
    """'Vice President' -> 3. Smaller number = more senior. Unknown titles go last."""
    words = title.lower().replace(",", " ").replace("-", " ")
    padded = f" {words} "
    for rank, keywords in SENIORITY:
        for keyword in keywords:
            if f" {keyword} " in padded or (len(keyword) > 3 and keyword in words):
                return rank
    return UNKNOWN_RANK


def make_row(contact, draft, event_name):
    """One contact card (+ its email draft) -> one spreadsheet row."""
    return {
        "Company": contact["firm"],
        "Name": contact["name"],
        "Title": contact["title"],
        "Office": contact["office"],
        "Email": contact["email"],
        "Email status": contact["email_status"],
        "Event": event_name,
        "Date met": date.today().isoformat(),
        "Follow-up requested": contact["follow_up"],
        "Details referenced in email": "; ".join(draft.get("details_used", [])),
        "Topics discussed": "; ".join(contact["topics"]),
        "Personal details": "; ".join(contact["personal_details"]),
    }


def _same_person(a, b):
    return (a["Name"].strip().lower() == b["Name"].strip().lower()
            and a["Company"].strip().lower() == b["Company"].strip().lower())


def add_rows(saved_rows, new_rows):
    """Add new rows. If someone is already saved (same name + company), update them."""
    for new in new_rows:
        for i, old in enumerate(saved_rows):
            if _same_person(old, new):
                saved_rows[i] = new
                break
        else:
            saved_rows.append(new)
    return saved_rows


def sorted_rows(rows):
    """Company A to Z (blank company last), then most senior first, then name."""
    def sort_key(row):
        company = row["Company"].strip().lower()
        return (company == "", company, seniority_rank(row["Title"]), row["Name"].lower())
    return sorted(rows, key=sort_key)


def to_csv(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(sorted_rows(rows))
    return output.getvalue()


def from_csv(file_text):
    """Read a tracker CSV you downloaded earlier. Missing columns become blank."""
    reader = csv.DictReader(io.StringIO(file_text))
    return [{column: (row.get(column) or "") for column in COLUMNS} for row in reader]
