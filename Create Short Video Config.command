#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v python3 >/dev/null || ! command -v ffprobe >/dev/null; then
 echo 'Install Python and FFmpeg: brew install python ffmpeg'
 read -r -p 'Press Enter to close'; exit 1
fi
FOLDER=$(osascript -e 'POSIX path of (choose folder with prompt "Choose short video folder")') || exit 0
OUT=$(osascript -e 'POSIX path of (choose file name with prompt "Save editable JSON configuration" default name "short_video.json")') || exit 0
[[ "$OUT" == *.json ]] || OUT="$OUT.json"
python3 short_video.py "$FOLDER" -o "$OUT"
read -r -p 'Press Enter to close'
