#!/bin/bash
# Double-click me to use the browser version of Debrief.
# It starts the app, then opens the landing page. Close this window to stop the app.
cd "$(dirname "$0")"

if curl -s --max-time 2 http://localhost:8501/_stcore/health >/dev/null; then
  echo "Debrief is already running."
  open landing/voice.html
  exit
fi

if [ ! -x .venv/bin/streamlit ]; then
  echo "Set up Debrief first. See \"Run it on your computer\" in README.md."
  exit 1
fi

# Open the landing page as soon as the app is ready (checks for up to a minute).
(for _ in {1..60}; do
  sleep 1
  curl -s --max-time 2 http://localhost:8501/_stcore/health >/dev/null && open landing/voice.html && break
done) &

echo "Starting Debrief. Keep this window open while you use it."
.venv/bin/streamlit run app.py --server.headless true --server.port 8501 --server.address localhost
