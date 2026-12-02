#!/usr/bin/env python3
"""Render a scripted phone conversation to silent ProRes video."""
import argparse
import bisect
import json
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
import regex

MIN_REPLY = 5.0
VERSION = "1.6.1"


def number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(f"{name} must be a finite number >= {minimum}")
    return float(value)


def timeline(config):
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")
    messages = config.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty array")
    rng = random.Random(config.get("seed", 2026))
    speed = number(config.get("characters_per_second", 6), "characters_per_second", 0.1)
    default_delay = number(config.get("reply_delay", 5), "reply_delay", MIN_REPLY)
    t = 0.0
    history = []
    events = []

    def emit(draft="", typing=False, key=""):
        events.append((t, {"messages": [dict(m) for m in history],
                           "draft": draft, "typing": typing, "key": key}))

    emit()
    t = number(config.get("initial_delay", 3), "initial_delay")
    for i, m in enumerate(messages):
        if not isinstance(m, dict) or m.get("side") not in ("user", "other"):
            raise ValueError(f"Message {i+1}: side must be user or other")
        body = m.get("text")
        if not isinstance(body, str) or not body.strip():
            raise ValueError(f"Message {i+1}: text must not be empty")
        if i:
            t += number(m.get("delay", default_delay), f"Message {i+1} delay", MIN_REPLY)
        else:
            t += number(m.get("delay", 0), "First message delay")
        clusters = regex.findall(r"\X", body)
        typing_time = number(m.get("typing_seconds", max(0.6, len(clusters)/speed)),
                             f"Message {i+1} typing_seconds", 0.2)
        if m["side"] == "user":
            weights = [rng.uniform(.7, 1.3) for _ in clusters]
            total = sum(weights)
            draft = ""
            start = t
            for cluster, weight in zip(clusters, weights):
                key = "space" if cluster == " " else "return" if cluster == "\n" else cluster.lower()
                if regex.search(r"\p{Extended_Pictographic}|\p{Regional_Indicator}", cluster):
                    key = "emoji"
                draft += cluster
                emit(draft=draft, key=key)
                t += typing_time * weight / total
                # Release the key between characters.
                release = min(.07, typing_time * weight / total / 2)
                t -= release
                emit(draft=draft)
                t += release
            t = start + typing_time
            emit(draft=body)
            t += .25
        else:
            emit(typing=True)
            t += typing_time
        history.append({"side": m["side"], "text": body})
        emit()
    duration = t + number(config.get("end_hold", 8), "end_hold", 0.1)
    return events, duration


def mode_of(config):
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")
    mode = config.get("mode", "messages")
    if mode not in ("messages", "document", "gallery", "short_video", "lockscreen", "homescreen", "notes", "sequence"):
        raise ValueError("Unknown generator mode")
    return mode


def gallery_settings(config, fps=None, preview=None):
    from PIL import Image
    folder = config.get("photos")
    if not isinstance(folder, str) or not folder.strip():
        raise ValueError("photos must specify a folder")
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise ValueError("Photo folder does not exist")
    duration = number(config.get("duration", 300), "duration", 6)
    if preview is not None:
        duration = min(duration, number(preview, "preview", 6))
    fps = config.get("fps", 30) if fps is None else fps
    seed = config.get("seed", 2026)
    if type(fps) is not int or not 1 <= fps <= 60 or type(seed) is not int:
        raise ValueError("fps must be an integer 1–60 and seed an integer")
    for path in folder.rglob("*"):
        if path.suffix.lower() not in (".jpg",".jpeg",".png",".webp",".tif",".tiff",".bmp"):
            continue
        try:
            with Image.open(path) as image:
                image.verify()
            break
        except (OSError, ValueError):
            continue
    else:
        raise ValueError("No readable photographs found")
    return folder, duration, fps, seed


def build_timeline(config):
    if mode_of(config) in ("lockscreen", "homescreen", "notes", "sequence"):
        from phone import phone_timeline
        return phone_timeline(config)
    if mode_of(config) == "gallery":
        raise ValueError("Gallery uses its own frame renderer")
    if mode_of(config) == "document":
        from document import document_timeline
        return document_timeline(config)
    return timeline(config)


def dimensions(config, width=None, height=None):
    orientation = config.get("orientation", "landscape" if mode_of(config) in ("document", "gallery") else "portrait")
    if orientation not in ("portrait", "landscape"):
        raise ValueError("orientation must be portrait or landscape")
    w, h = (1500, 958) if orientation == "landscape" else (958, 1500)
    return width if width is not None else w, height if height is not None else h


def render(config, output, width=None, height=None, fps=None, preview=None):
    mode = mode_of(config)
    width, height = dimensions(config, width, height)
    if mode == "short_video":
        from short_video import render_feed
        return render_feed(config, output, width, height, fps, preview)
    if mode == "gallery":
        from gallery import render_gallery
        folder, duration, gallery_fps, seed = gallery_settings(config, fps, preview)
        return render_gallery(folder, output, duration, gallery_fps, width, seed, height, config.get("clock", "Photos") or "")
    shell = mode in ("lockscreen", "homescreen", "notes", "sequence")
    if shell:
        from phone import assets
        config = assets(config)
    from playwright.sync_api import sync_playwright
    fps = 30 if fps is None else fps
    if width < 320 or height < 320 or width % 2 or height % 2 or not 1 <= fps <= 60:
        raise ValueError("Use even dimensions >=320 and fps 1–60")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg missing; install with brew install ffmpeg")
    events, duration = build_timeline(config)
    if preview is not None:
        duration = min(duration, number(preview, "preview", 0.1))
    frames = math.ceil(duration * fps)
    times = [e[0] for e in events]
    output = Path(output)
    if output.suffix.lower() != ".mov":
        raise ValueError("Output must end in .mov")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.stem + ".partial.mov")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(Path(__file__).with_name("phone.html" if shell else "document.html" if mode == "document" else "screen.html").resolve().as_uri())
        if shell or mode == "document":
            page.evaluate("(c) => setup(c)", config)
        else:
            page.evaluate("(c) => setup(c)", {"contact": str(config.get("contact", "Alex")),
                                             "clock": str(config.get("clock", "19:30"))})
        page.evaluate("document.fonts.ready")
        proc = subprocess.Popen([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "image2pipe", "-vcodec", "png", "-framerate", str(fps), "-i", "-",
            "-an", "-c:v", "prores_ks", "-profile:v", "1", "-pix_fmt", "yuv422p10le",
            str(temporary)], stdin=subprocess.PIPE)
        try:
            previous = None
            png = None
            for k in range(frames):
                now = k / fps
                idx = bisect.bisect_right(times, now) - 1
                state = events[idx][1]
                progress = 0
                if shell:
                    phase = int(now*2)%2 if state["screen"]=="notes" else 0
                    if state["transition"] and idx+1<len(times):
                        progress = min(1,(now-times[idx])/max(.001,times[idx+1]-times[idx]))
                else:
                    phase = int(now*2) % 2 if mode == "document" else (int((now-times[idx])*3) % 3 if state["typing"] else 0)
                signature = (idx, phase, progress)
                if signature != previous:
                    page.evaluate("(s) => draw(s)", {**state, "phase": phase, "progress": progress})
                    png = page.screenshot(animations="disabled")
                    previous = signature
                proc.stdin.write(png)
                if k % (fps*5) == 0:
                    print(f"Rendering {k/frames:.0%}", flush=True)
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg encoding failed")
            if shell:
                from notification_audio import write_track
                with tempfile.TemporaryDirectory(prefix="phone-audio-") as tmp:
                    wav = Path(tmp)/"notifications.wav"
                    if write_track(config, events, fps, frames, wav, ffmpeg):
                        mixed = Path(tmp)/"mixed.mov"
                        subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-i",str(temporary),
                                        "-i",str(wav),"-map","0:v:0","-map","1:a:0",
                                        "-c:v","copy","-c:a","pcm_s16le",str(mixed)],check=True)
                        shutil.copyfile(mixed,temporary)
            temporary.replace(output)
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            temporary.unlink(missing_ok=True)
            raise
        finally:
            browser.close()
    print(f"Saved {output.resolve()} ({frames/fps:.2f}s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("PhoneScreen.mov"))
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--fps", type=int)
    parser.add_argument("--preview", type=float, nargs="?", const=15)
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if mode_of(config) in ("lockscreen", "homescreen", "notes", "sequence"):
            from phone import assets
            config["_base"] = str(args.config.resolve().parent)
            if args.validate:
                assets(config)
                from notification_audio import settings
                settings(config)
            events, duration = build_timeline(config)
        elif mode_of(config) == "short_video":
            from short_video import prepare, plan
            config["_base"] = str(args.config.resolve().parent)
            clips, settings = prepare(config, args.fps, args.preview)
            duration = settings["frames"] / settings["fps"]
        elif mode_of(config) == "gallery":
            folder = config.get("photos")
            if not isinstance(folder, str) or not folder.strip():
                raise ValueError("photos must specify a folder")
            config["photos"] = str((args.config.resolve().parent / Path(folder).expanduser()).resolve())
            _, duration, _, _ = gallery_settings(config, args.fps, args.preview)
        else:
            events, duration = build_timeline(config)
        if args.validate:
            print(f"Valid: {mode_of(config)}, {duration:.2f}s")
        else:
            render(config, args.output, args.width, args.height, args.fps, args.preview)
    except KeyboardInterrupt:
        parser.exit(130, "\nRendering cancelled.\n")
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
