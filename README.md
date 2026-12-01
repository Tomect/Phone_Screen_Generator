# Phone Screen Generator

Offline scripted messaging, document and photo gallery video generator for theatre projection, originally developed for Dear Evan Hansen (Phones 3, 4 and 5).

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

Double-click **Launch Phone Screen.command** (the existing Launch Conversation.command also works) (or run it using bash). It prompts for a JSON config and output file. Initial dependency and Chromium installation require internet; rendering is local and offline.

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

Default messaging output: 958 × 1500 pixels, 30 fps, silent ProRes 422 LT. The portrait ratio is the inverse of the previously measured landscape opening; override width and height if the portrait opening differs. Output is screen-only. In QLab, scale uniformly and loop if desired; each loop restarts with an empty conversation, rather than seamlessly continuing the chat.

## Tests

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Tests cover timeline behaviour, emoji clusters, validation and timing. A browser/FFmpeg render and QLab playback must also be checked on the show Mac.

The keyboard is simulated; punctuation and emoji appear in the draft but do not switch to separate keyboard layouts. The status clock is static.

## Document mode (Phone 4)

Use [example_document.json](example_document.json). Set mode to document; older configs without mode remain messages. Default document output is landscape 1500 × 958, with no keyboard. Both modes use the shared ProRes renderer.

Fields: title (toolbar), heading (page), content (plain text), orientation (landscape or portrait), show_keyboard (boolean), characters_per_second, simulate_mistakes, mistake_probability (0–1), initial_delay, sentence_pause, paragraph_pause, end_hold, seed. Alternatively supply actions instead of content: type with text, pause with seconds, rewrite with count (number of trailing grapheme clusters), text and optional selection_seconds. Rewrites select and replace trailing text only. Word count is whitespace-based. Saving indicator is simulated.

```sh
.venv/bin/python conversation.py example_document.json --validate
.venv/bin/python conversation.py example_document.json --preview 20 -o DocumentPreview.mov
.venv/bin/python conversation.py example_document.json -o Phone4.mov
```

Version 1.2.0 adds document mode. Existing messaging configuration and CLI are retained. TikTok is not implemented.

## Gallery mode (Phone 3)

Version 1.3.0 imports the Pillow-based rendering engine from [Gallery Generator](https://github.com/Tomect/Gallery-Generator) (MIT). The original repository remains independent. Gallery uses the same launcher and config-driven CLI, but retains its native renderer.

Copy example_gallery.json and set photos to a directory relative to the JSON file (absolute paths also work). Place private photographs in photos/ or private/. Use only photographs with permission. Supported JPEG, PNG, WEBP, TIFF and BMP; convert HEIC first. Default 1500 × 958, five minutes, 30 fps, silent ProRes 422 LT. Portrait is also available; optional width/height overrides. Set clock to an empty string for a blank status centre, or omit for the original Photos label.

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python conversation.py example_gallery.json --validate
.venv/bin/python conversation.py example_gallery.json --preview 15 -o GalleryPreview.mov
.venv/bin/python conversation.py example_gallery.json -o Phone3.mov
```

Gallery previews are at least six seconds. The gallery returns to its opening grid before looping. No photos are bundled. Standalone gallery.py CLI remains available. Existing messages and documents are unchanged. TikTok remains pending.
