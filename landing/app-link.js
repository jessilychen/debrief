// Where every "Try Debrief" / "Start a debrief" button goes.
// This is the ONLY place to change it, for all the landing pages.

// After you deploy, paste your Streamlit link here, e.g. "https://something.streamlit.app"
var LIVE_APP = "";

// While the app only runs on your laptop (start it by double-clicking "Start Debrief.command")
var LAPTOP_APP = "http://localhost:8501";

// On your laptop (page opened as a file, or from localhost) use the laptop app.
var onLaptop = ["", "localhost", "127.0.0.1"].includes(location.hostname);
var APP_URL = onLaptop ? LAPTOP_APP : LIVE_APP;

// Is the laptop app running? Ask it, and give up after 2 seconds.
function laptopAppIsRunning() {
  var giveUp = new AbortController();
  var timer = setTimeout(function () { giveUp.abort(); }, 2000);
  return fetch(LAPTOP_APP + "/_stcore/health", { mode: "no-cors", cache: "no-store", signal: giveUp.signal })
    .then(function () { return true; }, function () { return false; })
    .finally(function () { clearTimeout(timer); });
}

// A small message box, used instead of sending people to an error page.
function showMessage(title, text) {
  var box = document.createElement("dialog");
  box.style.cssText = "max-width:420px;padding:28px;border:0;border-radius:16px;background:#fff;color:#222;" +
    "font:16px/1.5 system-ui,sans-serif;box-shadow:0 20px 60px rgba(0,0,0,.4);margin:auto";
  var heading = document.createElement("strong");
  heading.textContent = title;
  heading.style.cssText = "display:block;font-size:20px;margin-bottom:8px";
  var words = document.createElement("p");
  words.textContent = text;
  words.style.cssText = "margin:0 0 20px";
  var close = document.createElement("button");
  close.textContent = "Close";
  close.style.cssText = "font:inherit;padding:10px 20px;border:0;border-radius:8px;background:#13294B;color:#fff;cursor:pointer";
  close.onclick = function () { box.close(); };
  box.append(heading, words, close);
  box.addEventListener("close", function () { box.remove(); });
  document.body.append(box);
  box.showModal();
  return box;
}

function openApp(event) {
  if (!onLaptop) {
    if (LIVE_APP) return;  // a normal link to the live app
    event.preventDefault();
    showMessage("Debrief isn't online yet", "The live version is coming soon.");
    return;
  }
  event.preventDefault();
  if (document.querySelector("dialog[open]")) return;  // the message is already showing
  laptopAppIsRunning().then(function (running) {
    if (running) { location.href = APP_URL; return; }
    if (document.querySelector("dialog[open]")) return;
    var box = showMessage("Start the app first",
      'Double-click "Start Debrief.command" in your debrief folder. This page opens the app by itself once it\'s running.');
    // Keep checking, and go there as soon as it's ready.
    var checking = setInterval(function () {
      if (!box.open) { clearInterval(checking); return; }
      laptopAppIsRunning().then(function (ready) {
        if (ready && box.open) { clearInterval(checking); location.href = APP_URL; }
      });
    }, 1500);
  });
}

document.querySelectorAll(".app-link, [data-app-link]").forEach(function (a) {
  a.href = APP_URL || "#";
  a.addEventListener("click", openApp);
});
