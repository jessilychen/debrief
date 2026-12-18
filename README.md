# 🤝 Debrief

**Turn messy notes from a recruiting event into organized contacts and personalized follow-up emails in about two minutes.**

**Live demo:** _add your Streamlit link here_ (passcode required)

![Demo](demo.gif)
<!-- Record with Kap (free on Mac), save as demo.gif in this folder. -->

## The problem

At firm visits (say, a bank visiting UNC), students talk to 10+ bankers back to back. By the time they get home, they've forgotten names, details and who asked them to follow up. Networking trackers exist, but nobody keeps them up, because typing notes by hand after every event is too much work.

## How it works

1. **Dump your notes** in any of four ways, or mix them:
   - **Conversation transcript:** the text of your actual coffee chat or event conversation (paste one you have, or turn a recording into text with everyone's OK)
   - **Typed notes**
   - **Photos** of handwritten notes, business cards or name tags
   - **Audio debrief:** talk for 1 to 5 minutes about who you met (recordings over 5 minutes are turned away before they're transcribed)

   Audio is always turned into text and then thrown away. Only the text is used.
2. **Add the attendee list** (optional): paste it, upload a CSV, or upload a screenshot of the event email.
3. **Get one card per person** with name, title, office, topics, personal details, and what they asked you to follow up about.
4. **Confirm half-remembered names.** "Is 'Mike, NY' **Mike Chen** (Analyst) or **Michael Torres** (Associate)?" Tap the right one.
5. **Fill gaps** in a short form. Leave anything blank you don't know.
6. **Suggested emails** come from the firm's format (copied from the attendee list, or typed by you), always labeled **unverified**.
7. **Get a short follow-up email for each person** (under 120 words) that mentions what you actually talked about, plus a **LinkedIn connection note** (under 200 characters). Edit, copy, or open it in your email app.
   - **Find their LinkedIn and work email** (optional button): a public web search returns the top 3 likely LinkedIn profiles and top 3 work-email guesses, each with a confidence percentage. It never logs in to LinkedIn, and emails are always labeled unverified.
   - **LinkedIn notes:** every contact also gets a LinkedIn connection note. It is always 200 characters or fewer (the app checks and trims it, so it never goes over LinkedIn's limit). Each email and note has a copy button.
8. **My contacts:** every contact you save, sorted by company A to Z, then by seniority (Managing Director first, Analyst last). It's shown two ways: a **by-company view** with each person's name next to quick notes on what you talked about, and a **spreadsheet** that also shows which details each email referenced. It saves itself in your own browser, so it's still there next time. Nothing is saved on a server. You can also download it as a CSV, as a backup or to move it to another device.

## Tech stack

| Part | Tool |
|---|---|
| App and UI | Python, [Streamlit](https://streamlit.io) |
| Speech to text | Whisper (open source, via [faster-whisper](https://github.com/SYSTRAN/faster-whisper)), running inside the app, then Claude fixes misheard words |
| Reading photos, organizing notes, matching names, writing emails | Claude API (Anthropic), with structured outputs |
| Usage counter | Google Sheets (via gspread) |
| Hosting | Streamlit Community Cloud |

## Privacy

- Debrief only uses what you give it: your notes, photos and the attendee list you received. It never looks people up online.
- There are no accounts. Your notes disappear when you close the tab. My contacts is saved only in your own browser, on your device, until you delete it there. On a shared computer, delete it when you're done.
- To do its job, your notes are sent to Anthropic (Claude), which doesn't use API data to train its models by default. Audio is turned into text inside the app and is never sent to another company; only the text goes to Claude.
- **Conversation transcripts:** before turning a conversation into text, the app asks you to confirm you're part of the conversation or everyone agreed. Only capture conversations you're in, and ask first on calls with people in other states or at firms that don't allow recording. Debrief throws its copy of the audio away right after transcribing. Only the text is kept, in your session, unless you download it.
- The usage counter stores only numbers (visits, people who ran a debrief, note sets, contacts, drafts, conversations and minutes transcribed). Never names, notes, emails or recordings. The numbers are private: they show only on a hidden admin page (the app's address + `/admin`) behind `ADMIN_PASSCODE`.

## Run it on your computer

You need Python 3.10 or newer.

```bash
cd debrief
python3.12 -m venv .venv          # make a private box for this project's packages
source .venv/bin/activate         # step into it (do this every time you open a new terminal)
pip install -r requirements.txt
cp .env.example .env              # then open .env and paste in your keys
streamlit run app.py
```

The first time you transcribe audio, the app downloads the Whisper model once (about 140 MB).

**Easier way to start it (Mac):** after that first setup, double-click `Start Debrief.command`. It starts the app and opens the landing page. Keep its Terminal window open while you use Debrief.

Click **"Try it with sample data"** to demo it with fake people.

### Keys you need (in `.env`)

| Name | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | console.anthropic.com → API Keys. Set a monthly spend limit too |
| `APP_PASSCODE` | Make one up. Leave blank on your laptop to skip the passcode |
| `ADMIN_PASSCODE` | A different one, just for you. Turns on the hidden admin page with your usage numbers (app address + `/admin`) |
| `COUNTER_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_JSON` | Optional, see below. Without them, counts go to a local file |

### Usage counter in Google Sheets (so the numbers survive restarts)

1. Create a blank Google Sheet. Its ID is the long part of the URL between `/d/` and `/edit`. Put it in `COUNTER_SHEET_ID`.
2. Go to console.cloud.google.com, create a project, then search for **Google Sheets API** and click **Enable**.
3. Go to **IAM & Admin → Service Accounts → Create service account** (any name, no roles needed).
4. Open the service account → **Keys → Add key → JSON**. A file downloads.
5. Share your Google Sheet with the service account's email (it looks like `name@project.iam.gserviceaccount.com`) as an **Editor**.
6. Paste the entire contents of the JSON file, as one line, into `GOOGLE_SERVICE_ACCOUNT_JSON`.

The sidebar says "Saved in: Google Sheet" when it works.

## Deploy (Streamlit Community Cloud)

1. Push this folder to a GitHub repo. `.env` is in `.gitignore`, so your keys stay off GitHub.
2. At share.streamlit.io, click **Create app**, pick the repo, and set the main file to `app.py`.
3. Under **Advanced settings**, choose Python 3.12 and paste your secrets in this format:

```toml
ANTHROPIC_API_KEY = "sk-ant-..."
APP_PASSCODE = "pick-something"
ADMIN_PASSCODE = "a-different-one-for-you"
COUNTER_SHEET_ID = "1AbC..."
GOOGLE_SERVICE_ACCOUNT_JSON = '''{"type": "service_account", ...the whole file...}'''
```

Streamlit turns these into environment variables, so the code reads them the same way it reads `.env`.

## Use it like an app on your phone

Once it's deployed, open your Streamlit link on your phone and add it to your home screen. It gets its own icon and opens full screen.

- **iPhone (Safari):** tap the Share button (square with an arrow), then **Add to Home Screen**, then **Add**.
- **Android (Chrome):** tap the ⋮ menu, then **Add to Home screen** (or **Install app**), then **Add**.

The first time you record, your phone asks for microphone permission. Tap **Allow**.

**Tip:** if you leave the app for a long time, your phone may reload it, which clears a debrief you haven't finished. My contacts stays saved, but download a copy now and then as a backup.

## Landing page on Vercel

Only the landing page (`landing/`) goes on Vercel. Vercel can't run the Streamlit app itself.

1. At vercel.com, click **Add New → Project** and import this GitHub repo.
2. Set **Root Directory** to `landing`, leave Framework Preset as **Other**, and click **Deploy**.

`landing/vercel.json` makes `voice.html` the home page. Every push to GitHub updates the site. Once the app is online somewhere, paste its link into `LIVE_APP` in `landing/app-link.js`.

## The Swift app (Mac now, iPhone later)

`swift-app/` is a native version of Debrief written in Swift and SwiftUI. It does the same four steps, but audio is turned into text by Apple's speech recognition on the device, and My contacts is saved in a file on the device.

```bash
cd swift-app
./build.sh install     # builds Debrief.app and puts it in Applications (no Xcode needed)
```

The first time, paste your Anthropic key in Settings (it's kept in the Keychain) and allow the microphone and speech recognition when macOS asks. After you rebuild the app, macOS may ask again.

Each person uses their own key, so there's no server. Never put a key in the code: anyone with the app could pull it out.

To check it still works: `swift-app/build/Debrief.app/Contents/MacOS/Debrief --check` (free).

**For iPhone:** install Xcode, create an iOS app project, and add the files in `swift-app/Sources/Debrief/` plus the two permission messages in `Info.plist`. The code already has phone versions of the layout, but they haven't been built or tested yet.

## Files

| File | What it does |
|---|---|
| `app.py` | Everything you see and click: the debrief screens, My contacts and the menu |
| `ai.py` | All Claude calls (organize notes, write drafts) + the email-pattern helper |
| `transcribe.py` | Voice notes and recorded conversations → text (Whisper, then a Claude cleanup), any length |
| `browser_store.py` | Saves My contacts in the student's own browser |
| `landing/app-link.js` | Where the landing page's "Try Debrief" buttons go (paste your live link here after you deploy) |
| `nav_menu.py` | The sidebar menu with the moving blue bracket (a small custom HTML/CSS/JavaScript component) |
| `look.py` | The look: the sky-blue top stripe, hover effects, the step tracker and the sidebar (colors and the Roboto font are in `.streamlit/config.toml`) |
| `tracker.py` | The "My contacts" spreadsheet: sorting by company and seniority, CSV save and load |
| `counter.py` | The usage counter (shown only on the hidden admin page) |
| `icon.png`, `.streamlit/config.toml` | App icon, colors, and hiding developer menus |
| `sample_data/` | A fake attendee list and a fake voice-style note for demos |
