"""Debrief: turn messy firm-visit notes into contact cards and follow-up emails.

Run it with:   streamlit run app.py

The app moves through four screens ("stages"), saved in st.session_state.stage:
  input   -> four short questions, one at a time: event, how to add notes,
             the notes themselves, attendee list
  confirm -> "Did you mean Mike Chen or Michael Torres?" (skipped if not needed)
  review  -> one card per person with a small form to fill gaps
  drafts  -> one editable follow-up email per person + CSV download
"""

import csv
import hmac
import io
import os
import urllib.parse

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # reads your .env file on your laptop (Streamlit Cloud uses Secrets instead)

import ai
import browser_store
import counter
import look
import tracker
import transcribe

st.set_page_config(page_title="Debrief", page_icon=os.path.join(os.path.dirname(__file__), "icon.png"))

SAMPLE_FOLDER = os.path.join(os.path.dirname(__file__), "sample_data")
CARD_FIELDS = ["name", "title", "office", "email", "follow_up"]


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def load_sample(filename):
    with open(os.path.join(SAMPLE_FOLDER, filename)) as f:
        return f.read()


def split_name(full_name):
    """'Mike Chen' -> ('Mike', 'Chen'). 'Mike' -> ('Mike', '')."""
    parts = full_name.split()
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], parts[-1]


def lines_to_list(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def contacts_to_csv(contacts, drafts=None):
    """Build the CSV file text. drafts is an optional {contact index: draft dict}."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Title", "Office", "Firm", "Email", "Email status",
                     "Topics", "Personal details", "Follow-up requested",
                     "Draft subject", "Draft body", "LinkedIn note"])
    for i, c in enumerate(contacts):
        draft = (drafts or {}).get(i, {})
        writer.writerow([c["name"], c["title"], c["office"], c["firm"], c["email"],
                         c["email_status"], "; ".join(c["topics"]),
                         "; ".join(c["personal_details"]), c["follow_up"],
                         draft.get("subject", ""), draft.get("body", ""),
                         draft.get("linkedin_note", "")])
    return output.getvalue()


def go_to(stage):
    st.session_state.stage = stage
    st.rerun()


# ---------------------------------------------------------------------------
# Passcode (protects your API credits on the public demo)
# ---------------------------------------------------------------------------

def require_passcode():
    passcode = os.environ.get("APP_PASSCODE", "")
    if not passcode or st.session_state.get("unlocked"):
        return  # no passcode set (e.g. on your laptop), or already unlocked

    st.title("Debrief")
    entered = st.text_input("Enter the demo passcode", type="password")
    if entered:
        if hmac.compare_digest(entered, passcode):
            st.session_state.unlocked = True
            st.rerun()
        else:
            st.error("Wrong passcode.")
    st.stop()  # don't draw the rest of the app


# ---------------------------------------------------------------------------
# Sidebar: page menu + start over
# ---------------------------------------------------------------------------

def show_sidebar(current_page):
    with st.sidebar:
        # The page menu (on computers; phones use the button row at the top
        # of each page instead, because phones hide the sidebar).
        look.brand()
        saved_count = len(st.session_state.get("saved_contacts", []))
        menu = [
            ("Debrief", "New debrief", ":material/edit_note:"),
            ("Contacts", f"My contacts  ·  {saved_count}" if saved_count else "My contacts", ":material/group:"),
        ]
        for name, label, icon in menu:
            # The page you're on gets a key so look.py can fill it sky blue.
            with st.container(key="nav_on" if name == current_page else f"nav_{name}"):
                st.page_link(PAGES[name], label=label, icon=icon)

        st.divider()
        if st.button("Start over"):
            # Keep the passcode, "My contacts" and the "already counted" flags
            # (so starting over doesn't count you as a new visitor). Clear the rest.
            keep = {key: st.session_state[key] for key in
                    ["unlocked", "saved_contacts", "store_seen", "store_works",
                     "visit_counted", "debrief_counted", "admin"]
                    if key in st.session_state}
            st.session_state.clear()
            st.session_state.update(keep)
            st.rerun()
        st.caption("My contacts is saved in this browser, on this device. "
                   "Nothing is saved on a server.")


# ---------------------------------------------------------------------------
# Stage 1: input
# ---------------------------------------------------------------------------

# The notes step is four short questions, shown one at a time ("spotlight").
# Finished questions fold up into one line; the ones still to come are faded.
QUESTIONS = ["Which event was it?", "How do you want to add your notes?",
             "Your notes", "Who was there? (optional)"]
# Short names for the folded-up lines, e.g. "✓ How you'll add notes · Talk it out".
QUESTION_SHORT = ["Event and your name", "How you'll add notes", "Your notes", "Attendee list (optional)"]

# The four ways to add notes: (key, tile title, tile description, icon).
METHODS = [
    ("type", "Type them", "Fastest if you jotted notes on your phone.", ":material/keyboard:"),
    ("talk", "Talk it out", "Speak for 1 to 5 minutes right after the event.", ":material/mic:"),
    ("photos", "Photos", "Handwritten notes, business cards, name tags.", ":material/photo_camera:"),
    ("transcript", "Transcript", "Paste or record a conversation you were part of.", ":material/description:"),
]
METHOD_TITLES = {"type": "Type your notes", "talk": "Talk it out",
                 "photos": "Add photos of your notes", "transcript": "Add a conversation transcript"}

# Text boxes we keep. Streamlit forgets a box's value when it isn't on the
# screen, so on every run we hand each value back to it (a common Streamlit trick).
KEEP_KEYS = ["event_name", "student_name", "student_blurb", "notes", "debrief",
             "transcript", "attendees_text", "recording_consent"]


def go_to_question(number):
    st.session_state.question = number


def notes_summary():
    """One short line saying which notes the student has added so far."""
    parts = []
    if st.session_state.get("notes", "").strip():
        parts.append("typed notes")
    if st.session_state.get("debrief", "").strip():
        parts.append("spoken debrief")
    if st.session_state.get("transcript", "").strip():
        parts.append("transcript")
    photos = st.session_state.get("saved_note_photos", [])
    if photos:
        parts.append(f"{len(photos)} photo" + ("s" if len(photos) > 1 else ""))
    return ", ".join(parts).capitalize() if parts else "Nothing added yet"


def answer_summary(number):
    if number == 0:
        bits = [st.session_state.get("event_name", ""), st.session_state.get("student_name", "")]
        return " · ".join(b for b in bits if b) or "Skipped"
    if number == 1:
        method = st.session_state.get("method")
        return next((title for key, title, _, _ in METHODS if key == method), "Not picked")
    if number == 2:
        return notes_summary()
    return ""


def show_input_stage():
    for key in KEEP_KEYS:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]

    current = st.session_state.get("question", 0)

    for number, question in enumerate(QUESTIONS):
        if number < current:
            # Done: one line with a check and an Edit button.
            with st.container(key=f"qdone_{number}"):
                left, right = st.columns([6, 1], vertical_alignment="center")
                left.markdown(look.question_line("done", number, QUESTION_SHORT[number],
                                                 answer_summary(number)), unsafe_allow_html=True)
                right.button("Edit", key=f"edit_{number}", type="tertiary",
                             on_click=go_to_question, args=(number,))
        elif number == current:
            with st.container(border=True, key="spotlight"):
                st.markdown(f'<div class="debrief-qcount">Question {number + 1} of {len(QUESTIONS)}</div>',
                            unsafe_allow_html=True)
                st.subheader(question if number != 2 else
                             METHOD_TITLES.get(st.session_state.get("method"), "Your notes"))
                [ask_event, ask_method, ask_notes, ask_attendees][number]()
        else:
            st.markdown(look.question_line("later", number, QUESTION_SHORT[number], ""),
                        unsafe_allow_html=True)


def ask_event():
    st.caption("This goes in the subject line of every follow-up.")
    st.text_input("Event", key="event_name", placeholder="e.g. Jefferies info session at UNC")
    col1, col2 = st.columns(2)
    col1.text_input("Your name (for the sign-off)", key="student_name")
    col2.text_input("About you, one line (optional)", key="student_blurb",
                    placeholder="e.g. UNC sophomore, interested in IB")
    left, right = st.columns([1, 1], vertical_alignment="center")
    # on_click runs BEFORE the page is drawn again, so it can fill in the boxes.
    left.button("Try it with sample data (fake people)", type="tertiary", on_click=use_sample)
    with right:
        st.button("Next", type="primary", key="next_0", on_click=go_to_question, args=(1,),
                  use_container_width=True)


def use_sample():
    st.session_state.debrief = load_sample("voice_note.txt")
    st.session_state.attendees_text = load_sample("attendees.csv")
    st.session_state.event_name = "Kestrel Partners info session at UNC"
    st.session_state.method = "talk"
    go_to_question(3)


def pick_method(method):
    st.session_state.method = method
    go_to_question(2)


def ask_method():
    st.caption("Pick one. You can add notes another way after.")
    chosen = st.session_state.get("method")
    for row in (METHODS[:2], METHODS[2:]):
        cols = st.columns(2)
        for col, (key, title, description, icon) in zip(cols, row):
            with col.container(key=f"tileon_{key}" if key == chosen else f"tile_{key}"):
                st.button(f"**{title}**  \n{description}", key=f"pick_{key}", icon=icon,
                          on_click=pick_method, args=(key,), use_container_width=True)


def ask_notes():
    method = st.session_state.get("method", "type")
    if method == "type":
        st.text_area("Everything you remember, in any order", key="notes", height=220,
                     placeholder="Sarah, VP Charlotte, UNC alum, golf, email her re: summer "
                                 "program. Mike, NY analyst, M&A...")
    elif method == "talk":
        st.write("Talk for **1 to 5 minutes** about who you met: names, titles, offices, what "
                 "you talked about, and anything they asked you to follow up on.")
        audio_to_text("debrief", "Record your debrief (up to 5 minutes)", max_minutes=5)
        st.text_area("Your debrief as text (fix any mistakes)", key="debrief", height=200,
                     placeholder="Talked to Sarah, VP in Charlotte, UNC alum, likes golf...")
    elif method == "photos":
        saved = st.session_state.get("saved_note_photos", [])
        uploaded = st.file_uploader("Handwritten notes, business cards or name tags",
                                    type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
        if uploaded:
            st.session_state.saved_note_photos = uploaded
        elif saved:
            st.caption(f"{len(saved)} photo(s) added.")
            st.button("Remove photos", type="tertiary",
                      on_click=lambda: st.session_state.pop("saved_note_photos", None))
    else:
        show_conversation_tab()

    st.caption(f"Added so far: {notes_summary()}")
    left, right = st.columns([1, 1], vertical_alignment="center")
    left.button("Add notes another way too", type="tertiary", on_click=go_to_question, args=(1,))
    right.button("Next", type="primary", key="next_2", on_click=go_to_question, args=(3,),
                 use_container_width=True)


def ask_attendees():
    st.caption("The event's list of bankers. It helps match half-remembered names. "
               "Paste it, upload a CSV, or add a screenshot of the event email. Or skip it.")
    st.text_area("Paste the list", key="attendees_text", height=120)
    attendee_file = st.file_uploader("...or upload a CSV / text file", type=["csv", "txt"])
    if attendee_file:
        st.session_state.saved_attendee_file = attendee_file
    attendee_photos = st.file_uploader("...or upload screenshots", type=["png", "jpg", "jpeg", "webp"],
                                       accept_multiple_files=True)
    if attendee_photos:
        st.session_state.saved_attendee_photos = attendee_photos

    if st.button("Organize my notes", type="primary", use_container_width=True):
        organize()


def organize():
    note_photos = st.session_state.get("saved_note_photos", [])
    attendee_file = st.session_state.get("saved_attendee_file")
    attendee_photos = st.session_state.get("saved_attendee_photos", [])

    notes = st.session_state.get("notes", "")
    debrief = st.session_state.get("debrief", "")
    if debrief.strip():
        notes = (notes + "\n\nMY SPOKEN DEBRIEF:\n" + debrief).strip()
    attendee_text = st.session_state.get("attendees_text", "")
    if attendee_file:
        attendee_text += "\n" + attendee_file.getvalue().decode("utf-8", errors="ignore")

    transcript = st.session_state.get("transcript", "")

    if not notes.strip() and not note_photos and not transcript.strip():
        st.warning("Add some notes first (question 3): typed notes, a spoken debrief, "
                   "a photo, or a transcript.")
        return

    try:
        with st.spinner("Reading your notes and sorting out who's who..."):
            result = ai.organize_notes(notes, note_photos, attendee_text,
                                       attendee_photos, transcript)
    except Exception as error:
        st.error(f"Something went wrong: {error}")
        return

    if not result.contacts:
        st.warning("I couldn't find any people in those notes. Try adding names.")
        return

    counter.add("notes_processed", 1)
    if not st.session_state.get("debrief_counted"):
        st.session_state.debrief_counted = True
        counter.add("people_debriefed", 1)
    counter.add("contacts_created", len(result.contacts))

    # Save everything we need later, in our own session_state keys.
    st.session_state.contacts = [c.model_dump() for c in result.contacts]
    st.session_state.firm = result.firm
    st.session_state.email_pattern = result.email_pattern
    st.session_state.pattern_from_list = bool(result.email_pattern)
    st.session_state.info = {
        "event_name": st.session_state.get("event_name", ""),
        "student_name": st.session_state.get("student_name", ""),
        "student_blurb": st.session_state.get("student_blurb", ""),
    }

    needs_asking = any(c["needs_confirmation"] and c["possible_matches"]
                       for c in st.session_state.contacts)
    go_to("confirm" if needs_asking else "review")


def audio_to_text(target_key, record_label, allow_upload=False, disabled=False,
                  is_conversation=False, max_minutes=None):
    """Record (or upload) audio, turn it into text, then throw the audio away.

    The text is added to the text box whose key is target_key. The text box
    must be drawn AFTER this function runs (a Streamlit rule).
    """
    # Each time we finish, we bump this number. New widget keys = empty widgets,
    # so the audio disappears from the page once it's been turned into text.
    round_number = st.session_state.get(f"{target_key}_round", 0)

    message = st.session_state.pop(f"{target_key}_message", None)
    if message:
        st.success(message)

    recording = st.audio_input(record_label, key=f"{target_key}_mic_{round_number}",
                               disabled=disabled)
    if allow_upload:
        uploaded = st.file_uploader(
            "...or upload an audio file from your phone (any length)",
            type=["m4a", "mp3", "wav", "mp4", "aac", "ogg", "webm", "mov"],
            key=f"{target_key}_file_{round_number}", disabled=disabled)
        recording = uploaded or recording

    if recording and not disabled and st.button("Turn audio into text",
                                                key=f"{target_key}_go"):
        try:
            with st.spinner("Transcribing... usually 1 to 3 minutes per 10 minutes of audio."):
                text, minutes = transcribe.transcribe(recording, max_minutes=max_minutes)
        except transcribe.TooLongError as error:
            st.warning(f"{error} Record a shorter debrief, or paste longer notes in the "
                       "\"Type them\" box. Nothing was transcribed.")
            return
        except Exception as error:
            st.error(f"Couldn't transcribe the audio: {error}")
            return
        if not text:
            st.warning("I couldn't hear any words in that audio.")
            return

        old_text = st.session_state.get(target_key, "")
        st.session_state[target_key] = (old_text + "\n\n" + text).strip()
        if is_conversation:
            counter.add("conversations_transcribed", 1)
            counter.add("minutes_transcribed", minutes)

        st.session_state[f"{target_key}_round"] = round_number + 1
        st.session_state[f"{target_key}_message"] = (
            "Done. The audio has been thrown away. Only the text below is kept.")
        st.rerun()


def show_conversation_tab():
    """A transcript of an actual conversation (coffee chat or firm event)."""
    st.write("Use the text of your actual conversation (a coffee chat, or a whole firm "
             "event). Debrief pulls the useful details out of it.")
    st.write("**Already have a transcript?** For example, from your phone's voice memo app? "
             "Paste it in the box below.")
    st.write("**Have a recording?** Turn it into text here. The audio is thrown away right "
             "after, and only the text is used.")

    st.caption("Only capture conversations you're part of. On calls with people in other "
               "states, or at firms that don't allow recording, ask first.")
    consent = st.checkbox("I'm part of this conversation, or everyone agreed.",
                          key="recording_consent")

    audio_to_text("transcript", "Record here", allow_upload=True, disabled=not consent,
                  is_conversation=True)

    st.text_area("Conversation transcript (fix mistakes or delete parts you don't want used)",
                 key="transcript", height=220)
    if st.session_state.get("transcript"):
        st.download_button("Download transcript (.txt)", data=st.session_state.transcript,
                           file_name="conversation_transcript.txt", mime="text/plain")


# ---------------------------------------------------------------------------
# Stage 2: confirm partial names against the attendee list
# ---------------------------------------------------------------------------

def match_label(match):
    details = ", ".join(part for part in [match["title"], match["office"]] if part)
    return f"{match['name']} ({details})" if details else match["name"]


def show_confirm_stage():
    st.write("Some names in your notes could be more than one person on the attendee list.")

    contacts = st.session_state.contacts
    none_option = "None of these (keep what I wrote)"

    for i, c in enumerate(contacts):
        if not (c["needs_confirmation"] and c["possible_matches"]):
            continue
        hint = ", ".join(part for part in [c["name"], c["title"], c["office"]] if part)
        options = [match_label(m) for m in c["possible_matches"]] + [none_option]
        st.radio(f"**\"{hint}\"** is...", options, key=f"match_{i}")

    if st.button("Confirm", type="primary"):
        for i, c in enumerate(contacts):
            if not (c["needs_confirmation"] and c["possible_matches"]):
                continue
            options = [match_label(m) for m in c["possible_matches"]]
            choice = st.session_state[f"match_{i}"]
            if choice in options:
                match = c["possible_matches"][options.index(choice)]
                # The attendee list is the trusted source for name and title.
                c["name"] = match["name"]
                c["first_name"], c["last_name"] = split_name(match["name"])
                c["title"] = match["title"] or c["title"]
                c["office"] = c["office"] or match["office"]
                c["email"] = c["email"] or match["email"]
            c["needs_confirmation"] = False
        go_to("review")


# ---------------------------------------------------------------------------
# Stage 3: review cards and fill gaps
# ---------------------------------------------------------------------------

def collect_cards(pattern):
    """Read everything the student typed into the cards and return clean contacts."""
    contacts = []
    for i, original in enumerate(st.session_state.contacts):
        if st.session_state.get(f"remove_{i}"):
            continue
        c = dict(original)
        for field in CARD_FIELDS:
            c[field] = st.session_state[f"{field}_{i}"].strip()
        c["topics"] = lines_to_list(st.session_state[f"topics_{i}"])
        c["personal_details"] = lines_to_list(st.session_state[f"personal_{i}"])
        c["first_name"], c["last_name"] = split_name(c["name"])
        c["firm"] = c["firm"] or st.session_state.firm

        guess = ai.guess_email(pattern, c["first_name"], c["last_name"])
        if c["email"] and c["email"] == original.get("guessed_email"):
            c["email_status"] = "UNVERIFIED guess, double check"
        elif c["email"]:
            c["email_status"] = "from notes / attendee list"
        elif guess:
            c["email"] = guess
            c["email_status"] = "UNVERIFIED guess, double check"
        else:
            c["email_status"] = "unknown"
        c["guessed_email"] = guess
        contacts.append(c)
    return contacts


def show_review_stage():
    st.write("Check each card. Fill in anything you remember. "
             "**Leave a box blank if you don't know**, that's fine.")

    pattern = st.text_input(
        "Firm email pattern", value=st.session_state.email_pattern,
        help="Use the words first, last, f (first initial) and l (last initial). "
             "Example: first.last@firm.com")
    if st.session_state.pattern_from_list:
        st.caption("Pattern copied from an email on your attendee list.")
    else:
        st.caption("Know the firm's email format? Type it above (e.g. first.last@firm.com) "
                   "to get suggested emails. Suggestions are always marked unverified.")

    for i, c in enumerate(st.session_state.contacts):
        with st.container(border=True, key=f"card_review_{i}"):
            st.subheader(c["name"] or "Unknown person")

            col1, col2 = st.columns(2)
            name = col1.text_input("Full name", value=c["name"], key=f"name_{i}")
            col2.text_input("Title", value=c["title"], key=f"title_{i}",
                            placeholder="Did they mention their title?")
            col1.text_input("Office", value=c["office"], key=f"office_{i}",
                            placeholder="Which city?")
            email = col2.text_input("Email", value=c["email"], key=f"email_{i}",
                                    placeholder="Did they give you their email?")

            first, last = split_name(name)
            guess = ai.guess_email(pattern, first, last)
            if not email.strip() and guess:
                st.warning(f"Suggested email: **{guess}**. Unverified, double check before sending.")
            elif not email.strip() and not last:
                st.caption("Add their last name to get a suggested email.")

            st.text_input("What did they ask you to follow up about?",
                          value=c["follow_up"], key=f"follow_up_{i}")
            col3, col4 = st.columns(2)
            col3.text_area("Topics discussed (one per line)",
                           value="\n".join(c["topics"]), key=f"topics_{i}")
            col4.text_area("Personal details (one per line)",
                           value="\n".join(c["personal_details"]), key=f"personal_{i}")
            st.checkbox("Remove this card", key=f"remove_{i}")

    st.caption("Debrief will write a follow-up email and a LinkedIn connection note "
               "(under 200 characters) for each person.")

    col_a, col_b = st.columns(2)
    if col_a.button("Write emails + LinkedIn notes", type="primary"):
        contacts = collect_cards(pattern)
        if not contacts:
            st.warning("No cards left.")
            return
        info = st.session_state.info
        try:
            with st.spinner("Writing your follow-ups..."):
                result = ai.draft_emails(
                    contacts, info["student_name"], info["student_blurb"], info["event_name"])
        except Exception as error:
            st.error(f"Something went wrong: {error}")
            return

        drafts = {}
        for d in result.drafts:
            index = d.contact_number - 1
            if 0 <= index < len(contacts):
                drafts[index] = {"subject": d.subject, "body": d.body,
                                 "details_used": d.details_used,
                                 "linkedin_note": d.linkedin_note}
        counter.add("drafts_generated", len(drafts))

        # Save every contact to "My contacts" (updates anyone already saved).
        new_rows = [tracker.make_row(c, drafts.get(i, {}), info["event_name"])
                    for i, c in enumerate(contacts)]
        tracker.add_rows(st.session_state.setdefault("saved_contacts", []), new_rows)

        st.session_state.contacts = contacts
        st.session_state.email_pattern = pattern
        st.session_state.drafts = drafts
        go_to("drafts")

    col_b.download_button("Download contacts (CSV)",
                          data=contacts_to_csv(collect_cards(pattern)),
                          file_name="contacts.csv", mime="text/csv")


# ---------------------------------------------------------------------------
# Stage 4: drafts
# ---------------------------------------------------------------------------

def run_lookup(i, contact):
    """Search the web for one person's LinkedIn and email; keep the answer in the session."""
    name = contact["name"] or "this person"
    try:
        with st.spinner(f"Searching the web for {name}... (10-30 seconds)"):
            found = ai.find_profiles(contact, st.session_state.get("firm", ""),
                                     st.session_state.info.get("event_name", ""),
                                     st.session_state.get("email_pattern", ""))
    except Exception as error:
        st.error(f"Couldn't search for {name}: {error}")
        return
    st.session_state.setdefault("lookups", {})[i] = found


def use_email(i, address):
    contact = st.session_state.contacts[i]
    contact["email"] = address
    contact["email_status"] = "UNVERIFIED (found with web search)"
    # Update this person in "My contacts" too (same name + company = update).
    row = tracker.make_row(contact, st.session_state.drafts.get(i, {}),
                           st.session_state.info.get("event_name", ""))
    tracker.add_rows(st.session_state.setdefault("saved_contacts", []), [row])


def plain(text):
    """Text from the web, made safe to show: no link or formatting characters."""
    return "".join(ch for ch in str(text) if ch not in "[]()*_`<>#|$\\")


def show_lookup(i, contact):
    found = st.session_state.get("lookups", {}).get(i)
    with st.expander("Find their LinkedIn and work email", expanded=found is not None):
        if found is None:
            st.caption("Searches the public web for their LinkedIn profile and the firm's email "
                       "format. Takes about 10 to 30 seconds.")
            if st.button("Search the web", key=f"find_{i}", icon=":material/search:"):
                run_lookup(i, contact)
                st.rerun()
            return

        st.caption("Percentages are Claude's estimate from what it found, not a guarantee. "
                   "Open the profile before you connect. Emails are never verified.")

        st.markdown("**LinkedIn: top matches**")
        if not found["linkedin"]:
            st.write("No LinkedIn profile found. Try searching LinkedIn for their name and firm.")
        for option in found["linkedin"]:
            url = option["url"]
            if not url.startswith("http"):
                url = "https://" + url
            label = plain(option["name"]) + (" · " + plain(option["headline"]) if option["headline"] else "")
            st.markdown(f"**{option['confidence']}% match** · [{label}]({url})")
            note = plain(option["reason"])
            if not option["seen_in_search"]:
                note += " · Read on another page, not seen directly in search results. Open it to check."
            st.caption(note)

        st.markdown("**Work email: top guesses**")
        if not found["emails"]:
            st.write("No email format found for this firm.")
        for n, option in enumerate(found["emails"]):
            left, right = st.columns([3, 1], vertical_alignment="center")
            left.code(option["email"], language=None)
            right.button("Use this email", key=f"use_email_{i}_{n}", type="tertiary",
                         on_click=use_email, args=(i, option["email"]))
            st.caption(f"{option['confidence']}% likely · {plain(option['reason'])}")

        if st.button("Search again", key=f"refind_{i}", type="tertiary"):
            st.session_state.lookups.pop(i, None)
            run_lookup(i, contact)
            st.rerun()


def show_drafts_stage():
    st.write("Each person gets an email and a LinkedIn connection note. Use the copy button "
             "in the corner of each box. Send within 24 hours if you can.")

    contacts = st.session_state.contacts
    drafts = st.session_state.drafts

    if st.button("Find LinkedIn + email for everyone", icon=":material/search:"):
        for i, c in enumerate(contacts):
            if i in drafts and i not in st.session_state.get("lookups", {}):
                run_lookup(i, c)
        st.rerun()

    for i, c in enumerate(contacts):
        if i not in drafts:
            continue
        # Your edits (from the "Edit" box below) are kept under these keys.
        subject = st.session_state.get(f"subject_{i}", drafts[i]["subject"])
        body = st.session_state.get(f"body_{i}", drafts[i]["body"])
        note = st.session_state.get(f"linkedin_{i}", drafts[i].get("linkedin_note", ""))
        drafts[i].update(subject=subject, body=body, linkedin_note=note)  # keep edits for the CSV

        with st.container(border=True, key=f"card_draft_{i}"):
            st.subheader(c["name"] or "Unknown person")
            details = " · ".join(part for part in [c["title"], c["office"]] if part)
            if details:
                st.caption(details)

            if c["email"] and c["email_status"].startswith("UNVERIFIED"):
                st.warning(f"To: {c['email']} (unverified guess, double check)")
            elif c["email"]:
                st.write(f"To: {c['email']}")
            else:
                st.info("No email yet. Ask a friend, check the event email, or find it another way.")

            col_email, col_linkedin = st.columns([3, 2], gap="medium")
            with col_email:
                st.markdown("**Email**")
                st.caption("Subject")
                st.code(subject, language=None, wrap_lines=True)
                st.caption(f"Message · {len(body.split())} words")
                st.code(body, language=None, wrap_lines=True)
                if c["email"]:
                    link = (f"mailto:{c['email']}?subject={urllib.parse.quote(subject)}"
                            f"&body={urllib.parse.quote(body)}")
                    st.link_button("Open in my email app", link)
            with col_linkedin:
                st.markdown("**LinkedIn note**")
                st.caption(f"Connection request · {len(note)} / {ai.LINKEDIN_LIMIT} characters")
                st.code(note, language=None, wrap_lines=True)

            show_lookup(i, c)

            with st.expander("Edit"):
                st.text_input("Subject", value=subject, key=f"subject_{i}")
                st.text_area("Email", value=body, key=f"body_{i}", height=230)
                # max_chars stops you from typing past LinkedIn's limit.
                st.text_area("LinkedIn note", value=note, key=f"linkedin_{i}", height=90,
                             max_chars=ai.LINKEDIN_LIMIT)

    st.divider()
    col_a, col_b = st.columns(2)
    col_a.download_button("Download contacts + drafts (CSV)",
                          data=contacts_to_csv(contacts, drafts),
                          file_name="contacts.csv", mime="text/csv", type="primary")
    if col_b.button("← Back to contacts"):
        go_to("review")


# ---------------------------------------------------------------------------
# "My contacts" page: every saved contact as one spreadsheet
# ---------------------------------------------------------------------------

def quick_notes(row):
    """The handful of things worth remembering about someone, as short bullets."""
    notes = []
    for column in ["Topics discussed", "Personal details"]:
        notes += [part.strip() for part in row[column].split(";") if part.strip()]
    if row["Follow-up requested"]:
        notes.append(f"**Follow up:** {row['Follow-up requested']}")
    return notes


def show_contacts_page():
    page_menu("Contacts")
    st.title("My contacts")
    st.write("Everyone you've saved, sorted by company (A to Z), then by seniority "
             "(Managing Director first, Analyst last).")

    saved = st.session_state.setdefault("saved_contacts", [])

    if st.session_state.get("store_works", True):
        st.caption("Saved automatically in this browser, on this device. To move your contacts to "
                   "another device, download the CSV below and add it there.")
    else:
        st.warning("This browser is blocking storage (private window?), so your contacts won't be "
                   "here next time. Download the CSV before you leave.")

    with st.expander("Add contacts from a CSV (from another device or a backup)"):
        old_file = st.file_uploader("Your My-contacts CSV", type=["csv"], key="tracker_file")
        if old_file and st.button("Add to My contacts"):
            old_rows = tracker.from_csv(old_file.getvalue().decode("utf-8", errors="ignore"))
            # Existing rows first, so anything from today replaces the old copy.
            st.session_state.saved_contacts = tracker.add_rows(old_rows, saved)
            st.rerun()

    # Sample data: a full fall recruiting season of fake people, so you can see
    # what this page looks like once it fills up.
    sample_rows = tracker.from_csv(load_sample("my_contacts_sample.csv"))
    sample_keys = {(r["Name"], r["Company"]) for r in sample_rows}
    has_sample = any((r["Name"], r["Company"]) in sample_keys for r in saved)

    if not saved:
        st.info("No contacts yet. Do a debrief and write your follow-up emails, and "
                "everyone you met shows up here.")
    if not has_sample and st.button("Show sample contacts (a full season, fake people)"):
        st.session_state.saved_contacts = tracker.add_rows(saved, sample_rows)
        st.rerun()
    if has_sample and st.button("Remove sample contacts"):
        st.session_state.saved_contacts = [r for r in saved
                                           if (r["Name"], r["Company"]) not in sample_keys]
        st.rerun()
    if not saved:
        return

    rows = tracker.sorted_rows(saved)
    companies = sorted({row["Company"] or "Unknown company" for row in rows}, key=str.lower)
    st.caption(f"{len(rows)} contact{'s' * (len(rows) != 1)} at "
               f"{len(companies)} compan{'ies' if len(companies) != 1 else 'y'}")

    # ---- Quick view: names + quick notes, grouped by company ----
    st.subheader("By company")
    current_company = None
    for n, row in enumerate(rows):  # already sorted: company A to Z, then most senior first
        company = row["Company"] or "Unknown company"
        if company != current_company:
            st.markdown(f"#### {company}")
            current_company = company
        with st.container(border=True, key=f"card_saved_{n}"):
            col_name, col_notes = st.columns([1, 2])
            col_name.markdown(f"**{row['Name'] or 'Unknown'}**")
            col_name.caption(" · ".join(part for part in [row["Title"], row["Office"]] if part))
            notes = quick_notes(row)
            col_notes.markdown("\n".join(f"- {note}" for note in notes) if notes
                               else "_No notes yet_")

    # ---- Spreadsheet ----
    st.subheader("Spreadsheet")
    st.dataframe(rows, column_order=tracker.COLUMNS, hide_index=True,
                 width="stretch")

    st.download_button("Download My contacts (CSV)", data=tracker.to_csv(saved),
                       file_name="my_contacts.csv", mime="text/csv", type="primary")
    st.caption("Download a copy now and then as a backup: clearing your browser's data also "
               "clears this list.")

    with st.expander("Delete contacts"):
        # Each choice is (name, company), which is also how we tell people apart.
        people = [(row["Name"], row["Company"]) for row in rows]
        chosen = st.multiselect("Who should be removed?", people,
                                format_func=lambda p: " · ".join(part for part in p if part) or "Unknown")
        if st.button("Delete selected", disabled=not chosen):
            st.session_state.saved_contacts = [r for r in saved
                                               if (r["Name"], r["Company"]) not in chosen]
            st.rerun()


# ---------------------------------------------------------------------------
# Admin page: usage numbers, only for you (not in the menu, needs ADMIN_PASSCODE)
# ---------------------------------------------------------------------------

def show_admin_page():
    st.title("Admin")
    admin_passcode = os.environ.get("ADMIN_PASSCODE", "")
    if not admin_passcode:
        st.info("The admin page is off. Add ADMIN_PASSCODE to your Streamlit secrets "
                "(or your .env file on your laptop) to turn it on.")
        return
    if not st.session_state.get("admin"):
        entered = st.text_input("Admin passcode", type="password")
        if entered:
            if hmac.compare_digest(entered, admin_passcode):
                st.session_state.admin = True
                st.rerun()
            else:
                st.error("Wrong passcode.")
        return

    st.caption("Only you can see this page. It isn't in the menu: open it by adding "
               "/admin to the app's address.")
    counts = counter.get_counts()
    col1, col2, col3 = st.columns(3)
    col1.metric("People who ran a debrief", counts["people_debriefed"])
    col2.metric("Contacts captured", counts["contacts_created"])
    col3.metric("Visits", counts["visits"])
    col4, col5, col6, col7 = st.columns(4)
    col4.metric("Note sets", counts["notes_processed"])
    col5.metric("Drafts written", counts["drafts_generated"])
    col6.metric("Conversations", counts["conversations_transcribed"])
    col7.metric("Audio minutes", counts["minutes_transcribed"])

    st.caption("Visits = new browser sessions. People who ran a debrief = sessions that "
               "organized at least one set of notes. With no accounts, one person on two "
               "devices counts twice, so treat these as close estimates.")
    if counter.where_saved().startswith("local"):
        st.warning("These numbers are in a local file, which Streamlit Cloud wipes when the "
                   "app restarts. Set up the Google Sheet counter (see the README) to keep "
                   "numbers you can put on a resume.")
    else:
        st.caption("Saved in your Google Sheet, so they survive restarts.")

    col_a, col_b = st.columns(2)
    if col_a.button("Refresh numbers"):
        counter.get_counts.clear()
        st.rerun()
    if col_b.button("Log out of admin"):
        st.session_state.admin = False
        st.rerun()


# ---------------------------------------------------------------------------
# Menu at the top of every page (the sidebar is hidden on phones)
# ---------------------------------------------------------------------------

def page_menu(current):
    """Two buttons: Debrief / Contacts. current = the page we're on."""
    saved_count = len(st.session_state.get("saved_contacts", []))
    labels = {"Contacts": f"Contacts ({saved_count})"}
    # The "top_menu" key lets the CSS below hide this row on wide screens,
    # where the sidebar menu is showing.
    with st.container(key="top_menu"):
        choice = st.segmented_control("Menu", ["Debrief", "Contacts"], default=current,
                                      format_func=lambda name: labels.get(name, name),
                                      label_visibility="collapsed", key=f"menu_{current}")
    if choice and choice != current:
        st.switch_page(PAGES[choice])  # switch_page keeps your session (a link would not)


# ---------------------------------------------------------------------------
# Main: pick which screen to show
# ---------------------------------------------------------------------------

def debrief_page():
    page_menu("Debrief")
    stage = st.session_state.get("stage", "input")
    step = {"input": 0, "confirm": 1, "review": 2}.get(stage, 3)
    look.eyebrow(f"Event debrief · step {step + 1} of 4")
    st.title(["Add your notes", "Match names", "Review people", "Copy your follow-ups"][step])
    look.steps(step)
    if stage == "input":
        show_input_stage()
    elif stage == "confirm":
        show_confirm_stage()
    elif stage == "review":
        show_review_stage()
    else:
        show_drafts_stage()


require_passcode()

PAGES = {
    "Debrief": st.Page(debrief_page, title="New debrief", icon=":material/edit_note:", default=True),
    "Contacts": st.Page(show_contacts_page, title="My contacts", icon=":material/group:",
                        url_path="contacts"),
    # Hidden: not in any menu. Open it at <app address>/admin.
    "Admin": st.Page(show_admin_page, title="Admin", icon=":material/lock:", url_path="admin"),
}
# We draw our own menu (page_menu below) so it's easy to tap on a phone.
page = st.navigation(list(PAGES.values()), position="hidden")
current_page = next(name for name, p in PAGES.items() if p.title == page.title)

# Wide screens (computers): use the sidebar menu and hide the button row.
st.markdown("""<style>
@media (min-width: 768px) { .st-key-top_menu { display: none; } }
</style>""", unsafe_allow_html=True)

# Count each new browser session once, as one "visit" (admin visits don't count).
if current_page != "Admin" and not st.session_state.get("visit_counted"):
    st.session_state.visit_counted = True
    counter.add("visits", 1)

look.apply()
show_sidebar(current_page)
page.run()
browser_store.sync()  # load / save "My contacts" in the student's own browser
