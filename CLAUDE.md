I'm building a tool for UNC students who recruit for finance and banking. It turns messy notes from firm visits into organized contacts and personalized follow-up emails. I'm a beginner. I know some Python from my intro CS class. Please explain each step simply and keep the code simple.

## The problem
At firm visits (e.g. Jefferies visiting UNC), students talk to 10+ bankers back to back. Afterward they forget names, details and who to follow up with. Networking trackers exist, but nobody uses them because typing notes by hand is too much work.

## What the tool does (v1)
1. INPUT: after the event, the student gives notes in either form:
   - Voice: they talk for 1-3 minutes ("Talked to Sarah, VP in Charlotte, UNC alum, likes golf, said to email her about the summer program. Then Mike, analyst in New York...")
   - Photo: they upload pictures of handwritten notes, business cards or name tags
2. ATTENDEE LIST (optional but recommended): the student uploads the event's attendee list as pasted text, a CSV, or a screenshot of an email
3. ORGANIZE: the tool splits the notes into one card per person: name, title, office, topics discussed, personal details mentioned, follow-up requested
4. MATCH AND CONFIRM: for any partial name, it searches the attendee list and asks the student to confirm. Example: "Is 'Mike, NY analyst' Mike Chen (Analyst) or Michael Torres (Associate)?" The student taps the right one. If nothing matches, keep a partial card
5. FILL GAPS: it asks short questions about missing info ("Did Sarah give you her email?"). The student can say "I don't know" and the tool moves on
6. EMAIL SUGGESTION: if there's no email, suggest one based on the firm's common format (e.g. first.last@jefferies.com) and clearly label it "unverified, double check"
7. FOLLOW-UPS: draft one short, personalized follow-up email per person that references what they actually talked about. Plain, human tone, not stiff or AI-sounding. Under 120 words
8. OUTPUT: show the contact cards and drafts. Let the student edit and copy each draft, and download all contacts as CSV

## Optional (build after v1 works)
- "Connect Gmail" button that searches the student's inbox for the event email (e.g. "Jefferies info session") and pulls the attendee list automatically. Use Google OAuth with read-only Gmail access. Keep it optional; uploading the list manually must always work
- Saved tracker across events, with follow-up reminders
- Prep mode before an event: rank who to talk to (UNC alumni, target office, seniority) and suggest talking points from info the student pastes in

## Rules
- Only use info the student provides: their own notes, attendee lists they received, and their own Gmail if they connect it. No scraping of LinkedIn, Handshake, Facebook or anything else. Exception (Dec 12): on the drafts screen the student can press a button to run a public web search (Claude's web search tool) for one person's LinkedIn profile and the firm's email format. It never logs in to or scrapes LinkedIn, and never looks for private info (home address, phone, personal email)
- No accounts or login for v1. Data stays in the session unless the student downloads it
- Keep API keys in environment variables, never in code

## Stack
- Python + Streamlit (UI; use st.audio_input for voice recording and st.file_uploader for photos and lists)
- OpenAI Whisper API for speech-to-text
- Claude API (Anthropic) for reading photos, organizing notes into structured JSON, matching names, and drafting emails
- Deploy on Streamlit Community Cloud so I have a live demo link
- Git + GitHub with a clean README (problem, demo GIF, how it works, tech stack)

## How to work with me
- Start with a plan and file structure, then build one step at a time, testing each step before moving on
- Order: (1) text notes in, contact cards out (2) email drafts (3) attendee list matching + confirmation (4) photo input (5) voice input (6) deploy (7) Gmail connection
- Add a simple usage counter (number of notes processed, number of drafts generated) so I can report real numbers on my resume
- Create sample test data: a fake attendee list and a fake voice-style note, so I can demo without real people's info

## Decisions made (Dec 9, 2026)
- Gmail connection is CUT. Manual attendee list upload (paste, CSV, screenshot) is the only way
- Notes can be typed, spoken (Whisper) or photographed, and all three can be combined
- Gap filling is a simple form under each contact card (blank = "I don't know"), not a one-question-at-a-time chat
- Email guessing: copy the pattern from any email in the attendee list; otherwise the student types the pattern. Never guess a firm's pattern from AI knowledge. Every guessed email is labeled "unverified, double check"
- Usage counter is stored in a Google Sheet so it survives restarts. It stores ONLY counts, never notes, names or emails
- Live demo is protected by a passcode (APP_PASSCODE env var)
- Python 3.12, virtual environment in .venv/
- Deadline: Friday Dec 11 (Saturday Dec 12 at the latest). The optional features (tracker, prep mode) are out of scope for this deadline
- Recorded conversations (added Dec 9): the student can record or upload a full coffee chat / event conversation. It is transcribed (Whisper, split into 10-minute pieces with ffmpeg so any length works) and used as another notes input. The student must tick a consent checkbox ("everyone knew and agreed") before recording or transcribing. Audio is never stored; the transcript lives only in the session unless downloaded
- Input restructured (Dec 9) into four tabs: (1) Conversation transcript (paste a transcript, or turn a recording into text), (2) Typed notes, (3) Photos of handwritten notes, (4) Audio debrief (student talks after the event). Audio is ALWAYS converted to text and discarded right away; only text is used downstream. The consent checkbox stays on the conversation tab, because capturing a conversation to transcribe it is legally the same as recording it
- Consent wording updated (Dec 9): checkbox reads "I'm part of this conversation, or everyone agreed." (one-party consent; the student uses it in NC and NY). Short caption: only capture conversations you're part of; ask first on calls with people in other states or at firms that don't allow recording. Don't name specific states in the UI
- "My contacts" tracker added (Dec 9): a sidebar page with one spreadsheet of every saved contact, sorted by company A to Z, then seniority (MD > Director > VP > Associate > Analyst > Intern > Recruiting), then name. Includes "Details referenced in email" (Claude returns details_used per draft). Contacts are saved automatically when drafts are written; same name + company = update, not duplicate. Session only, no server storage: download as CSV, upload it next time to continue
- Templates page added (Dec 9): save email and LinkedIn note templates (type, paste, or import .txt). Two starter templates included. On the contacts screen the student picks an email template (or default style) and optionally a LinkedIn note (under 200 characters). Templates are passed to Claude in the user message, not the system prompt. Session only; download/upload as CSV
- My contacts page now shows a "By company" view (company headers A to Z, people by seniority, name + title on the left, quick notes on the right: topics, personal details, follow-up) above the spreadsheet
- Phone app = option A (Dec 9): deployed Streamlit site added to the home screen (iOS and Android). NOT a native app store app; a native Expo app is a possible later project. Phone fixes: menu buttons at the top of every page (st.navigation hidden + segmented control, because the sidebar is hidden on phones), short tab names, blue theme and icon.png, toolbarMode minimal. Known limit: a full page reload (phones do this to background tabs) clears the session, so students should download My contacts after each event
- Sidebar menu (Dec 9, changed Dec 10): the curved-bracket menu (nav_menu.py) was REMOVED; the user didn't like it. The sidebar now uses plain st.page_link items; the current page is filled sky blue. On phones (under 768px) the sidebar is hidden, so the button row at the top of each page is used instead (hidden on wide screens with CSS)
- Design (Dec 10): "Carolina" direction picked from 15 options on the design canvas. Sky blue #4B9CD3 accent with navy #13294B text on top of it, navy sidebar, light blue page #F4F8FC, Outfit font. Colors/font in .streamlit/config.toml; hover effects, step tracker (Notes > Confirm > Contacts > Drafts) and sidebar usage list in look.py. Motion is subtle and mostly on hover (one soft fade on load). No stamps, confetti or busy animations, and no emojis in titles or buttons
- Templates page REMOVED (Dec 10). Claude always writes BOTH a follow-up email and a LinkedIn connection note for every contact. The drafts screen shows both in copy boxes (st.code with a copy button), with an Edit box below. LinkedIn notes can NEVER be over 200 characters: Claude aims for 120-170, ai.fit_linkedin() trims anything longer at a sentence or word boundary, and the edit box uses max_chars=200
- Audio debrief length (Dec 10): 1 to 5 minutes. The 1 minute is only guidance. Recordings over 5 minutes (plus 15 seconds of grace) are refused BEFORE anything is sent to Whisper (transcribe.transcribe(max_minutes=5) checks ffmpeg's duration first). Conversation recordings still have no length limit
- Sample contacts (Dec 10): My contacts has a "Show sample contacts" button that loads sample_data/my_contacts_sample.csv (20 fake people at 6 made-up firms, Sep to Nov 2026, .example emails) so you can see a full season. "Remove sample contacts" takes out only those rows
- The start animation is on hold (Dec 10); leave it out for now
- Private usage numbers (Dec 10): counts are no longer shown in the public sidebar. A hidden admin page (app address + /admin, not in any menu) shows them behind ADMIN_PASSCODE (separate from APP_PASSCODE). New counters: "visits" (once per browser session; Start over and admin visits don't add one) and "people_debriefed" (once per session that organizes notes). No accounts, so these estimate people; one person on two devices counts twice. For lasting numbers on Streamlit Cloud, the Google Sheet counter must be set up
- Restyle (Dec 10): colors and fonts now follow a clean white university-housing style (layout unchanged). White page, near-black #222222 text, Roboto font everywhere with medium-weight headings, navy #13294B buttons and sidebar, thin sky-blue #4B9CD3 stripe across the top, blue underlined links #2B6CB0, light gray #DADDE1 card borders, numbered step circles. This replaces the Outfit font and light blue page from the Carolina entry above. No UNC logos or wordmarks
- Notes step as questions (Dec 10): the top tracker (1 Notes > 2 Confirm > 3 Contacts > 4 Drafts) stays. Inside step 1, four questions are shown one at a time: Event, How (four big choice tiles: Type / Talk / Photos / Transcript; clicking one moves on), Notes (only the chosen way's box, plus "Add notes another way too"), Attendee list (optional, with the Organize button). The current question is a navy-bordered spotlight card with "Question N of 4"; finished ones fold into one line with an Edit link; later ones are faded. Typed values are kept between questions (KEEP_KEYS trick) and uploaded files are saved in session_state. Sample data jumps straight to question 4
- Clearer names (Dec 10): top steps are now Add notes > Match names > Review people > Copy follow-ups (page titles match). Question labels in step 1: "Event and your name", "How you'll add notes", "Your notes", "Attendee list (optional)" (its question reads "Who was there? (optional)"). Avoid one-word labels like "How" or "Confirm" that only make sense if you already know the app
- LinkedIn + email finder (Dec 12): drafts screen has "Find their LinkedIn and work email" per person (and "Find LinkedIn + email for everyone"). ai.find_profiles() uses web_search_20250305 (max 6 searches) and returns up to 3 LinkedIn options and 3 email guesses, each with a confidence %. Safety rules in plain Python: LinkedIn links must be linkedin.com/in/ links; links seen directly in search results are capped at 95%, links Claude only read on another page at 50% with a "check it" label; emails capped at 85% and always UNVERIFIED. "Use this email" updates the To line and My contacts. Only runs when the student presses the button (costs a few cents per person)
- Transcription no longer uses OpenAI (Dec 13): the Claude API can't take audio, so open-source Whisper (faster-whisper, "base.en") runs inside the app for free, then ai.clean_transcript() has Claude fix misheard words. ANTHROPIC_API_KEY is the only AI key. If the Claude cleanup fails, Whisper's text is used as is
- My contacts now saves itself (Dec 13): browser_store.py keeps the sorted CSV in the student's own browser (localStorage), replacing "session only". Never write contacts to a file on the server: on the live site everyone would share it. CSV download/upload stays for backups and other devices
- Landing page buttons (Dec 13): all "Try Debrief" / "Start a debrief" links get their address from landing/app-link.js. It uses localhost:8501 on the laptop; paste the Streamlit link into LIVE_APP after deploying
- Native Swift app added (Dec 14): swift-app/ holds a SwiftUI version of the whole v1 flow. This replaces the "NOT a native app" phone decision. Mac first (built by swift-app/build.sh with Apple's command line tools, no Xcode or outside packages), iPhone next with the same files once Xcode is installed. Just for the owner for now: their Anthropic key is in the Keychain, never in code. Sharing it with other students would need a small server that holds the key
- Swift app speech to text = Apple's Speech framework, on-device only (requiresOnDeviceRecognition), then the same Claude cleanup. Contacts are saved in Application Support/Debrief/my_contacts.csv, same columns as the web CSV
- Prompts live in two places: ai.py and swift-app/Sources/Debrief/Prompts.swift. Change both together
