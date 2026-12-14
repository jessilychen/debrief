"""Saves "My contacts" in the student's own browser, so it's still there next time.

Every browser gives each website a small private storage box on your device,
called localStorage. We keep the contacts there, as the same sorted CSV text
you can download. Nobody else who uses the app can see your box.

Why not just write a file? On the live site, the app runs on one shared
computer, so a file there would mix everyone's contacts together.

Python can't reach into the browser, so a tiny bit of JavaScript does it:
  - when the page opens, it sends the saved contacts to Python
  - when the contacts change, it saves the new version
  - if another tab of the app saves something, it sends that to Python too
"""

import streamlit as st

import tracker

JS = """
export default function (component) {
  const { data, setStateValue } = component;
  const KEY = "debrief_my_contacts";
  // "when" makes every message different, so Python can tell a new one from an old one.
  const send = () => {
    let text = "", works = true;
    try { text = localStorage.getItem(KEY) || ""; } catch (error) { works = false; }
    setStateValue("saved", { text: text, works: works, when: Date.now() + Math.random() });
  };

  if (data.csv === null) {
    send();                       // the page just opened: hand over what's saved
  } else {
    try {
      if (localStorage.getItem(KEY) !== data.csv) localStorage.setItem(KEY, data.csv);
    } catch (error) { console.warn("Debrief: couldn't save contacts", error); }
  }

  const onChange = (event) => { if (event.key === KEY) send(); };
  window.addEventListener("storage", onChange);   // fires when ANOTHER tab saves
  return () => window.removeEventListener("storage", onChange);
}
"""

_store = st.components.v2.component("contacts_store", js=JS)


def sync():
    """Keep st.session_state.saved_contacts and the browser's copy the same.

    Call once at the end of every run, after the page is drawn.
    """
    state = st.session_state
    loaded = "store_seen" in state
    # Until we've heard what's saved, send None, so we never overwrite it by accident.
    csv_text = tracker.to_csv(state.get("saved_contacts", [])) if loaded else None
    message = _store(data={"csv": csv_text}, key="contacts_store",
                     on_saved_change=lambda: None).saved

    if message and message["when"] != state.get("store_seen"):
        rows = tracker.from_csv(message["text"])
        if not loaded:
            # First load: keep anything already added during this visit too.
            rows = tracker.add_rows(rows, state.get("saved_contacts", []))
        state.saved_contacts = rows
        state.store_seen = message["when"]
        state.store_works = message["works"]
        st.rerun()
