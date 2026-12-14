// Where every "Try Debrief" / "Start a debrief" button goes.
// This is the ONLY place to change it, for all the landing pages.

// After you deploy, paste your Streamlit link here, e.g. "https://something.streamlit.app"
var LIVE_APP = "";

// While the app only runs on your laptop (start it with: streamlit run app.py)
var LAPTOP_APP = "http://localhost:8501";

// On your laptop (page opened as a file, or from localhost) use the laptop app.
var onLaptop = ["", "localhost", "127.0.0.1"].includes(location.hostname);
var APP_URL = onLaptop ? LAPTOP_APP : (LIVE_APP || LAPTOP_APP);

document.querySelectorAll(".app-link, [data-app-link]").forEach(function (a) { a.href = APP_URL; });
