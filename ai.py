"""Everything that talks to Claude lives in this file.

Two jobs:
  1. organize_notes(): messy notes (+ photos, + attendee list) -> contact cards
  2. draft_emails():   contact cards -> one short follow-up email per person

We describe the shape of the answer we want with Pydantic classes below.
Claude is then forced to reply in exactly that shape, so we never have to
pick apart free-form text.
"""

import base64
from io import BytesIO

import anthropic
from PIL import Image, ImageOps
from pydantic import BaseModel

MODEL = "claude-opus-5-5"


# ---------------------------------------------------------------------------
# The shapes of the answers we want back from Claude
# ---------------------------------------------------------------------------

class AttendeeMatch(BaseModel):
    name: str
    title: str
    office: str
    email: str


class Contact(BaseModel):
    name: str              # as the student wrote it, may be partial ("Mike")
    first_name: str
    last_name: str
    title: str
    office: str
    firm: str
    email: str
    topics: list[str]            # what they talked about
    personal_details: list[str]  # alum, hobbies, hometown...
    follow_up: str               # what the banker asked the student to do
    needs_confirmation: bool     # True if we should ask "did you mean...?"
    possible_matches: list[AttendeeMatch]


class NotesResult(BaseModel):
    contacts: list[Contact]
    firm: str
    email_pattern: str  # e.g. "first.last@firm.com", or "" if unknown


class Draft(BaseModel):
    contact_number: int  # 1 = first contact in the list we sent
    subject: str
    body: str
    details_used: list[str]  # the details from the card the email mentions
    linkedin_note: str       # short LinkedIn connection note (we trim it to 200 characters in code)


class DraftsResult(BaseModel):
    drafts: list[Draft]


# ---------------------------------------------------------------------------
# Instructions for Claude
# ---------------------------------------------------------------------------

ORGANIZE_INSTRUCTIONS = """You help a college student who just left a finance recruiting event \
(for example, an investment bank visiting campus). They met several bankers back to back and \
dumped their memory as typed notes, a voice transcript, and/or photos of handwritten notes, \
business cards or name tags. They may also include a RECORDED CONVERSATION TRANSCRIPT: an \
automatic, unlabeled transcript of their actual conversations with bankers (one coffee chat, or \
several conversations back to back at an event).

How to read a recorded conversation transcript:
- There are no speaker labels and it may contain transcription mistakes. The student is one of \
the speakers. Work out who is talking from context.
- Only record facts about a banker that the banker said or confirmed. Never attribute the \
student's own background, questions or opinions to the banker.
- A new person usually starts with introductions ("Hi, I'm..."). Split into separate people \
when that happens.
- Pull out the useful parts (name, title, office, what they talked about, personal details, \
anything they asked the student to do). Ignore small talk and filler.

Turn this into one contact card per distinct person they met.

Rules:
- Use ONLY information in the student's notes, photos and attendee list. Never invent or assume \
details. If something is unknown, use an empty string or an empty list.
- If the same person is mentioned more than once, merge it into one card.
- A business card or name tag in a photo counts as a person they met.
- "topics": what they talked about (deals, groups, the summer program, recruiting timeline...).
- "personal_details": personal things worth remembering (UNC alum, hometown, hobbies, kids...).
- "follow_up": what the banker asked the student to do, in a few words ("email her about the \
summer analyst program"). Empty string if nothing was asked.
- "name": the name exactly as the student knew it, even if partial (e.g. "Mike").
- Split first_name and last_name when known.

Attendee list matching (only if an attendee list is provided):
- If the person's name in the notes is partial, misspelled or ambiguous, put EVERY plausible \
attendee in "possible_matches" (use title and office as clues) and set needs_confirmation to true.
- If exactly one attendee clearly is this person (full name matches), fill in name, title, office \
and email from the list, set needs_confirmation to false and leave possible_matches empty.
- If nobody on the list fits, set needs_confirmation to false and leave possible_matches empty.
- Without an attendee list, always set needs_confirmation to false.

"firm": the firm hosting the event, if you can tell.

"email_pattern": ONLY if the attendee list contains at least one real email address, describe \
the firm's pattern using the words first, last, f (first initial) and l (last initial), for \
example "first.last@firm.com" or "flast@firm.com". If the list has no email addresses, return \
an empty string. Never guess a pattern from general knowledge."""


DRAFT_INSTRUCTIONS = """You write follow-up emails for a college student who met bankers at a \
recruiting event. Write one email per contact.

Each email must:
- Be under 120 words (body only).
- Sound like a real, polite student wrote it: plain, warm and specific. Not stiff, not salesy.
- Open by thanking them for their time at the event and mention one or two specific things \
they actually talked about, taken from the contact card. Never invent details.
- If the contact asked the student to follow up about something, do exactly that in one clear \
sentence. Otherwise, end with a light, specific ask (for example a short call) or a simple thanks.
- Use the contact's first name in the greeting ("Hi Sarah,"). If the first name is unknown, use \
"Hi there,".
- End with the student's name as the sign-off.

Avoid these AI-sounding habits: "I hope this email finds you well", "I wanted to reach out", \
"I am writing to", "truly", "delve", "invaluable", "insightful", long dashes, exclamation marks \
in every sentence, and listing the student's whole resume.

Subject lines: short and specific, like "Thank you from UNC - Kestrel info session".

"details_used": list each specific detail from the contact card that the email mentions, as \
short phrases (for example "UNC alum", "summer analyst app opens in January", "plays golf").

"linkedin_note": always write one for every contact. It is the note sent with a LinkedIn \
connection request, so it has a hard limit of 200 characters including spaces. Aim for 120 to \
170 characters: one or two short sentences. Greet them by first name, say where you met, \
mention one specific thing from the conversation, and end there. No subject, no sign-off \
beyond the student's first name, no hashtags, no links, no emojis, no long dashes."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ask_claude(content, instructions, answer_shape, max_tokens=16000):
    """Send one request to Claude and return the answer in the shape we asked for."""
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment

    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=max_tokens,
        system=instructions,
        messages=[{"role": "user", "content": content}],
        output_format=answer_shape,
        output_config={"effort": "medium"},
        # If Claude's safety filter ever declines a request, the API quietly
        # retries on a fallback model instead of failing.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )

    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this request. Try rewording your notes.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("The answer was too long and got cut off. Try fewer notes at once.")
    return response.parsed_output


def image_block(uploaded_file):
    """Turn an uploaded photo into the format Claude reads.

    Phone photos are huge, so we shrink them first (Claude doesn't need more
    than about 1568 pixels on the long side) and fix sideways photos.
    """
    image = Image.open(uploaded_file)
    image = ImageOps.exif_transpose(image)  # fix rotation from phone cameras
    image = image.convert("RGB")
    image.thumbnail((1568, 1568))

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

    return {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/jpeg", "data": data},
    }


# ---------------------------------------------------------------------------
# The two main jobs
# ---------------------------------------------------------------------------

def organize_notes(notes_text, note_photos, attendee_text, attendee_photos,
                   conversation_transcript=""):
    """Messy notes in, NotesResult (a list of contact cards) out."""
    content = []

    if notes_text.strip():
        content.append({"type": "text", "text": "MY NOTES:\n" + notes_text})

    if conversation_transcript.strip():
        content.append({"type": "text",
                        "text": "RECORDED CONVERSATION TRANSCRIPT:\n" + conversation_transcript})

    for photo in note_photos:
        content.append({"type": "text", "text": "PHOTO OF MY NOTES / A BUSINESS CARD / A NAME TAG:"})
        content.append(image_block(photo))

    if attendee_text.strip():
        content.append({"type": "text", "text": "ATTENDEE LIST:\n" + attendee_text})

    for photo in attendee_photos:
        content.append({"type": "text", "text": "SCREENSHOT OF THE ATTENDEE LIST:"})
        content.append(image_block(photo))

    if not attendee_text.strip() and not attendee_photos:
        content.append({"type": "text", "text": "(No attendee list was provided.)"})

    return _ask_claude(content, ORGANIZE_INSTRUCTIONS, NotesResult)


LINKEDIN_LIMIT = 200  # LinkedIn's limit for a connection request note


def fit_linkedin(note, limit=LINKEDIN_LIMIT):
    """Make sure a LinkedIn note is never over the limit.

    Claude is asked to stay well under it, but we never trust that blindly: if a note
    is too long, cut it at the last full sentence that fits, or else the last full word.
    """
    note = " ".join(note.split())  # tidy spaces and line breaks
    if len(note) <= limit:
        return note
    cut = note[:limit]
    sentence_end = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if cut.endswith((".", "!", "?")):
        return cut
    if sentence_end >= 60:  # keep at least a real sentence
        return cut[:sentence_end + 1]
    return cut[:cut.rfind(" ", 0, limit - 1)].rstrip(",;:") + "."


def draft_emails(contacts, student_name, student_blurb, event_name):
    """Contact cards in, DraftsResult (one email + one LinkedIn note per contact) out.

    Every LinkedIn note comes back already checked with fit_linkedin, so it is never
    over LinkedIn's 200-character limit.
    """
    lines = [
        f"Student's name: {student_name or 'not given (sign off as [Your name])'}",
        f"About the student: {student_blurb or 'not given'}",
        f"Event: {event_name or 'not given'}",
        "",
        "CONTACTS:",
    ]
    for number, c in enumerate(contacts, start=1):
        lines.append(f"\nContact {number}:")
        lines.append(f"  Name: {c['name']} (first name: {c['first_name'] or 'unknown'})")
        lines.append(f"  Title: {c['title'] or 'unknown'}")
        lines.append(f"  Office: {c['office'] or 'unknown'}")
        lines.append(f"  Topics discussed: {'; '.join(c['topics']) or 'none noted'}")
        lines.append(f"  Personal details: {'; '.join(c['personal_details']) or 'none noted'}")
        lines.append(f"  Asked me to follow up about: {c['follow_up'] or 'nothing specific'}")

    content = [{"type": "text", "text": "\n".join(lines)}]
    result = _ask_claude(content, DRAFT_INSTRUCTIONS, DraftsResult)
    for draft in result.drafts:
        draft.linkedin_note = fit_linkedin(draft.linkedin_note)
    return result


# ---------------------------------------------------------------------------
# Email pattern (plain Python, no AI)
# ---------------------------------------------------------------------------

def guess_email(pattern, first_name, last_name):
    """Fill in a pattern like "first.last@firm.com" -> "sarah.lee@firm.com".

    Pattern words: first, last, f (first initial), l (last initial).
    Returns "" if we can't make a guess.
    """
    pattern = pattern.strip().lower()
    first = first_name.strip().lower().replace(" ", "")
    last = last_name.strip().lower().replace(" ", "")

    if "@" not in pattern or not first or not last:
        return ""

    local_part, domain = pattern.split("@", 1)

    # Read the pattern left to right, swapping each pattern word for the real
    # name. Longer words are checked first, so "flast" = f + last.
    replacements = [("first", first), ("last", last), ("f", first[0]), ("l", last[0]),
                    (".", "."), ("_", "_"), ("-", "-")]
    result = ""
    position = 0
    while position < len(local_part):
        for word, real_value in replacements:
            if local_part.startswith(word, position):
                result += real_value
                position += len(word)
                break
        else:
            return ""  # something we don't recognize, so don't guess

    return f"{result}@{domain}"
