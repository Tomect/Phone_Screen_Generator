# Phone Screen Generator

Offline scripted messaging, document, photo gallery and short-video video generator for theatre projection, originally developed for Dear Evan Hansen (Phones 3, 4 and 5).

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

Double-click **Phone Screen Generator.command** for the home menu (recommended), or **Launch Phone Screen.command** for direct rendering (the existing Launch Conversation.command also works) (or run it using bash). It prompts for a JSON config and output file. Initial dependency and Chromium installation require internet; rendering is local and offline.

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

Version 1.2.0 adds document mode. Existing messaging configuration and CLI are retained. Short-video mode is available from v1.4.0.

## Gallery mode (Phone 3)

Version 1.3.0 imports the Pillow-based rendering engine from [Gallery Generator](https://github.com/Tomect/Gallery-Generator) (MIT). The original repository remains independent. Gallery uses the same launcher and config-driven CLI, but retains its native renderer.

Copy example_gallery.json and set photos to a directory relative to the JSON file (absolute paths also work). Place private photographs in photos/ or private/. Use only photographs with permission. Supported JPEG, PNG, WEBP, TIFF and BMP; convert HEIC first. Default 1500 × 958, five minutes, 30 fps, silent ProRes 422 LT. Portrait is also available; optional width/height overrides. Set clock to an empty string for a blank status centre, or omit for the original Photos label.

```sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python conversation.py example_gallery.json --validate
.venv/bin/python conversation.py example_gallery.json --preview 15 -o GalleryPreview.mov
.venv/bin/python conversation.py example_gallery.json -o Phone3.mov
```

Gallery previews are at least six seconds. The gallery returns to its opening grid before looping. No photos are bundled. Standalone gallery.py CLI remains available. Existing messages and documents are unchanged. 

## Short-video mode (Phone 2)

Version 1.4.0 adds an offline TikTok-inspired feed. AI-generated development. Run **Create Short Video Config.command** to scan a folder recursively and create editable JSON. Existing files are not overwritten. Or run:

```sh
python3 short_video.py /path/to/videos -o private/feed.json
.venv/bin/python conversation.py private/feed.json --validate
.venv/bin/python conversation.py private/feed.json --preview 20 -o Preview.mov
.venv/bin/python conversation.py private/feed.json -o Phone2.mov
```

Paths are relative to the configuration file. Edit username, description (Unicode/emoji), likes, comments, bookmarks, shares, optional profile_picture, sound, enabled, fit (cover/contain), and scroll (immediate/most/replay/random). Null or empty counts generate seeded values; zero is explicit. Ratios per 10 likes: 1 comment, 2 bookmarks, 0.5 shares, with configurable variation. Random viewing never immediately skips; only explicit immediate entries do. Most watches 70–95%; replay watches 110–140%. Default random weights 70/30. Videos reshuffle each pass; viewing duration is sampled again, but engagement metadata and simulated likes/bookmarks persist. Target duration is frame-rounded; final visit can be truncated. Default 300 seconds, 958 × 1500, 30 fps, silent ProRes 422 LT. Source audio is not supported. Smooth vertical swipe uses a held outgoing frame and playing incoming video. A progress bar resets at source loop boundaries. The last frame does not seamlessly join the first; QLab looping will restart the feed. No rotating sound disc in this version. Temporary normalised copies require disk space. Keep private videos and JSON in ignored private/ or videos/ directories. No network required after installation.

## Home menu (v1.5.0)

Double-click **Phone Screen Generator.command**. The native macOS menu offers creating configurations for all four generators, editing JSON in TextEdit, validating configurations, rendering previews or full videos, and running automated tests. Select a media folder for gallery or short-video configuration creation. Rendering progress is shown in Terminal; the menu returns after each operation. Cancel returns to the menu except at the top level, where it exits. Existing configuration files and output videos are protected against overwriting by this menu. The old launchers and CLI remain available. The home menu is AI-generated with ChatGPT assistance and requires macOS (AppleScript dialogs); it does not require Tkinter.

### v1.5.1 short-video preparation improvements

Only videos actually scheduled in the output are normalised, and preparation is capped at the longest required source portion (full clip for replay). Terminal shows source name, preparation progress and feed visits. The intermediate H.264 encoder uses the ultrafast preset. Interrupts terminate the active preparation process and clean temporary files. Preview mode is recommended for initial checks.

### v1.5.2 decoder shutdown

Each FFmpeg decoder is limited to the exact number of frames scheduled for its visit, including replays. It exits normally before its stdout pipe is closed. This avoids expected broken-pipe messages without suppressing actual decoder or encoder failures.

## Phone shell and DND notification sequences (v1.6.0)

Create configurations from the home menu: Lock screen, Home screen, Notes, Phone sequence, DND notification burst, or Portrait photo gallery. The shell uses the existing Chromium/ProRes renderer and supports portrait and landscape. Wallpaper and optional home_wallpaper are local image paths relative to the JSON. Blank clock reserves space for a QLab overlay; clock is not live inside the video. Date is configurable. Modes lockscreen, homescreen, notes, sequence share the same action syntax. The sequence starts locked by default; initial_screen overrides it.

Actions: wait (seconds), notification (app/title/body), burst (notifications array, interval, jitter), clear_notifications, dnd (enabled), unlock, home, open (app), lock, type (text/speed), delete (count/speed), clear (seconds), photo (index, -1 for grid), scroll (position in pixels). Transitions accept seconds. Supported apps: notes, photos, weather, calendar, deliveroo, messages, reminders. Weather, calendar, Deliveroo, messages and reminders are fictional configurable static cards; scroll is scripted. Photos uses a local folder, first 100 sorted supported images; no zoom animation yet in shell. For richer photo animations use the existing portrait gallery mode separately. Notes supports typing, backspacing and select-all/delete. The DND burst leaves notifications visible under the silenced banner, newest first, with an earlier-notification count. It never unlocks automatically. Render separate segments for QLab; hold the final frame or use a separate idle lock screen. DND is a theatrical simulation, not real OS behaviour. No personal data is fetched. All templates use fictional sample content. AI-generated development.

### Notification audio (v1.6.1)

Set `notification_audio` to `true` or an object such as `{"enabled":true,"volume":0.25,"file":null}` in any phone-shell config. The DND burst example enables audio. The built-in original synthesized bell plays on every notification, even under simulated DND (a deliberate theatrical effect). `file` can point to a local audio file relative to the JSON; up to five seconds of it are used. Set `sound:false` on a notification or burst to silence that event. Other existing configs remain silent by default. Audio is aligned to the first visible frame, mixed at 48 kHz mono PCM with peak protection, and embedded in the MOV without re-encoding video. Preview truncation also truncates audio. In QLab, route the video's audio to the desired output, and adjust levels when multiple phones play together.
