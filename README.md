# Text Convo Generator

Offline scripted text-message video generator for theatre projection, originally developed for Dear Evan Hansen (Phone 5).

**AI development disclosure:** This application is AI-generated, developed with ChatGPT assistance. Review the source and test output before use in production.

## Features

- Portrait light-blue messaging interface with visible QWERTY keyboard.
- Outgoing messages appear character by character with key highlights, then send.
- Incoming messages show animated typing dots, followed by the complete message.
- At least five seconds between each sent message and the start of the next typing action (including after incoming messages).
- UTF-8 JSON with emoji; grapheme clusters are typed together, using the operating system's emoji fonts. On macOS, Chromium uses available Apple Color Emoji glyphs.
- Deterministic timings, configurable pauses and typing speeds, scrolling chat, and silent ProRes 422 LT MOV output.

## macOS installation

```sh
brew install python ffmpeg
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

Double-click **Launch Conversation.command** (or run it using bash). It prompts for a JSON config and output file. Initial dependency and Chromium installation require internet; rendering is local and offline.

## Conversation configuration

Copy [example.json](example.json) and edit it in a UTF-8 text editor. Keep private conversations in the ignored conversations/ folder.

| Field | Meaning |
|---|---|
| contact | Display name of the other person |
| clock | Fixed status-bar time |
| initial_delay | Seconds before the first typing action (default 3) |
| reply_delay | Default pause between messages, minimum 5 seconds |
| characters_per_second | Default typing speed (6 grapheme clusters/sec) |
| seed | Reproducible variation in outgoing key timing |
| end_hold | Seconds to hold final conversation (default 8) |
| messages | Ordered list of message objects |
| side | user (outgoing) or other (incoming) |
| text | Full message, including emoji and escaped newlines |
| delay | Override pause before this message; minimum 5 seconds except first message |
| typing_seconds | Override the duration of typing this message |

Invalid delays below 5 seconds are rejected rather than silently shortened. The first message can start immediately if configured. Total duration is calculated from the conversation rather than fixed.

## CLI

```sh
.venv/bin/python conversation.py example.json --validate
.venv/bin/python conversation.py example.json --preview 20 -o Preview.mov
.venv/bin/python conversation.py example.json -o Conversation.mov
.venv/bin/python conversation.py example.json --width 958 --height 1500 --fps 30 -o Conversation.mov
```

Default output: 958 × 1500 pixels, 30 fps, silent ProRes 422 LT. The portrait ratio is the inverse of the previously measured landscape opening; override width and height if the portrait opening differs. Output is screen-only. In QLab, scale uniformly and loop if desired; each loop restarts with an empty conversation, rather than seamlessly continuing the chat.

## Tests

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Tests cover timeline behaviour, emoji clusters, validation and timing. A browser/FFmpeg render and QLab playback must also be checked on the show Mac.

The keyboard is simulated; punctuation and emoji appear in the draft but do not switch to separate keyboard layouts. The status clock is static.
