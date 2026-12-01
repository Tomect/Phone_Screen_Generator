#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v python3 >/dev/null || ! command -v ffmpeg >/dev/null; then
  echo 'Install Python and FFmpeg: brew install python ffmpeg'
  read -r -p 'Press Enter to close'; exit 1
fi
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv || exit 1; fi
PY=.venv/bin/python
if ! "$PY" -c 'import playwright, regex, PIL' 2>/dev/null; then
  "$PY" -m pip install -r requirements.txt || exit 1
fi
if ! "$PY" -c 'from playwright.sync_api import sync_playwright; import pathlib; p=sync_playwright().start(); assert pathlib.Path(p.chromium.executable_path).exists(); p.stop()' 2>/dev/null; then
  "$PY" -m playwright install chromium || exit 1
fi
CONFIG=$(osascript -e 'POSIX path of (choose file with prompt "Choose conversation JSON")') || exit 0
OUT=$(osascript -e 'POSIX path of (choose file name with prompt "Save conversation video" default name "Conversation.mov")') || exit 0
[[ "$OUT" == *.mov ]] || OUT="$OUT.mov"
"$PY" conversation.py "$CONFIG" -o "$OUT"
read -r -p 'Press Enter to close'
