"""Local short-video feed planner and renderer. AI-generated with ChatGPT."""
import argparse
import json
import math
import time
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

EXTENSIONS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
RATIOS = {"comments": .1, "bookmarks": .2, "shares": .05}


def numeric(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def probe(path):
    if not shutil.which("ffprobe"):
        raise RuntimeError("FFprobe missing; install FFmpeg")
    try:
        data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_format", "-of", "json", str(path)], stderr=subprocess.PIPE))
        stream = data["streams"][0]
        duration = float(stream.get("duration") or data["format"]["duration"])
        numeric(duration, "video duration", .1, 86400)
        return {"duration": duration, "width": stream["width"], "height": stream["height"]}
    except (KeyError, IndexError, ValueError, subprocess.CalledProcessError) as exc:
        raise ValueError(f"Cannot probe video: {path}") from exc


def build_config(folder, output):
    folder, output = Path(folder).resolve(), Path(output).resolve()
    if not folder.is_dir():
        raise ValueError("Video folder does not exist")
    if output.exists():
        raise ValueError("Configuration already exists; choose a new filename")
    videos = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        info = probe(path)
        videos.append({"file": os.path.relpath(path, output.parent), "username": None,
                       "description": "", "likes": None, "comments": None,
                       "bookmarks": None, "shares": None, "profile_picture": None,
                       "sound": "Original sound", "scroll": "random", "fit": "cover",
                       "enabled": True, "source_info": info})
    if not videos:
        raise ValueError("No supported videos found")
    config = {"mode": "short_video", "orientation": "portrait", "clock": "",
              "duration": 300, "fps": 30, "seed": 2026, "shuffle": True,
              "audio": False, "scroll_probabilities": {"most": .7, "replay": .3},
              "engagement_variation": .35, "like_probability": .15,
              "bookmark_probability": .06, "transition_seconds": .3, "videos": videos}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as file:
        json.dump(config, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return config


def engagement(entry, rng, variation=.35):
    def supplied(name):
        value = entry.get(name)
        if value is None or value == "":
            return None
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a non-negative integer or null")
        return value
    likes = supplied("likes")
    if likes is None:
        likes = round(10 ** rng.uniform(1.3, 5.5))
    counts = {"likes": likes}
    for name, ratio in RATIOS.items():
        value = supplied(name)
        counts[name] = value if value is not None else round(likes * ratio * rng.uniform(1-variation, 1+variation))
    return counts


def prepare(config, fps=None, preview=None):
    base = Path(config.get("_base", "."))
    fps = config.get("fps", 30) if fps is None else fps
    if type(fps) is not int or not 1 <= fps <= 60:
        raise ValueError("fps must be an integer 1–60")
    duration = numeric(config.get("duration", 300), "duration", 1, 86400)
    if preview is not None:
        duration = min(duration, numeric(preview, "preview", .1, 86400))
    seed = config.get("seed", 2026)
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if config.get("audio", False) is not False:
        raise ValueError("Only silent output is supported")
    variation = numeric(config.get("engagement_variation", .35), "engagement_variation", 0, 1)
    probabilities = config.get("scroll_probabilities", {"most": .7, "replay": .3})
    if not isinstance(probabilities, dict) or probabilities.get("immediate", 0) != 0:
        raise ValueError("Random immediate skips are disabled; mark individual videos immediate")
    most = numeric(probabilities.get("most", .7), "most weight", 0, 1)
    replay = numeric(probabilities.get("replay", .3), "replay weight", 0, 1)
    if most+replay <= 0:
        raise ValueError("Scroll weights must have a positive sum")
    rng = random.Random(seed)
    entries = config.get("videos")
    if not isinstance(entries, list):
        raise ValueError("videos must be an array")
    clips = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError("Each video must be an object")
        if not entry.get("enabled", True):
            continue
        path = entry.get("file")
        if not isinstance(path, str) or not path:
            raise ValueError("Each enabled video needs a file")
        path = (base / Path(path).expanduser()).resolve()
        if not path.is_file():
            raise ValueError(f"Video not found: {path}")
        scroll = entry.get("scroll", "random")
        fit = entry.get("fit", "cover")
        if scroll not in ("immediate", "most", "replay", "random") or fit not in ("cover", "contain"):
            raise ValueError("Invalid scroll or fit")
        info = probe(path)
        avatar = entry.get("profile_picture")
        if avatar:
            avatar = (base / Path(avatar).expanduser()).resolve()
            if not avatar.is_file():
                raise ValueError(f"Profile picture not found: {avatar}")
        clips.append({"id": index, "path": str(path), "duration": info["duration"],
                      "username": str(entry.get("username") or f"user{rng.randrange(10000,99999)}").lstrip("@"),
                      "description": str(entry.get("description") or ""),
                      "sound": str(entry.get("sound") or "Original sound"),
                      "avatar": str(avatar) if avatar else None,
                      "scroll": scroll, "fit": fit, **engagement(entry, rng, variation)})
    if not clips:
        raise ValueError("No enabled videos")
    return clips, {"frames": max(1, round(duration*fps)), "fps": fps, "seed": seed,
                   "shuffle": bool(config.get("shuffle", True)), "most": most, "replay": replay,
                   "transition": max(1, round(numeric(config.get("transition_seconds", .3), "transition_seconds", .1, 1)*fps)),
                   "like_probability": numeric(config.get("like_probability", .15), "like_probability", 0, 1),
                   "bookmark_probability": numeric(config.get("bookmark_probability", .06), "bookmark_probability", 0, 1)}


def plan(clips, settings):
    rng = random.Random(settings["seed"]+1)
    remaining = settings["frames"]
    visits = []
    liked, saved = set(), set()
    while remaining:
        order = list(clips)
        if settings["shuffle"]:
            rng.shuffle(order)
            if len(order)>1 and visits and order[0]["id"] == visits[-1]["clip"]["id"]:
                order[0], order[1] = order[1], order[0]
        for clip in order:
            if not remaining:
                break
            behaviour = clip["scroll"]
            if behaviour == "random":
                behaviour = rng.choices(["most","replay"], [settings["most"],settings["replay"]])[0]
            d = clip["duration"]
            if behaviour == "immediate":
                seconds = min(d, rng.uniform(.3, 1.5))
            elif behaviour == "most":
                seconds = d*rng.uniform(.7,.95)
            else:
                seconds = d*(1+rng.uniform(.1,.4))
            n = min(remaining, max(1, round(seconds*settings["fps"])))
            key = clip["id"]
            visit = {"clip": clip, "behaviour": behaviour, "frames": n,
                     "liked": key in liked, "saved": key in saved, "like_at": None, "save_at": None}
            if behaviour != "immediate" and n >= settings["fps"]*2:
                if key not in liked and rng.random() < settings["like_probability"]:
                    visit["like_at"] = rng.randrange(n//3, max(n//3+1, n*2//3))
                    liked.add(key)
                if key not in saved and rng.random() < settings["bookmark_probability"]:
                    visit["save_at"] = rng.randrange(n//3, max(n//3+1, n*2//3))
                    saved.add(key)
            visits.append(visit)
            remaining -= n
    return visits


def compact(n):
    for threshold, suffix in [(1000000,"M"),(1000,"K")]:
        if n >= threshold:
            return f"{n/threshold:.1f}".rstrip("0").rstrip(".")+suffix
    return str(n)


def normalisation_jobs(visits, fps):
    """Only prepare sources and source frames actually needed by the feed."""
    jobs = {}
    for visit in visits:
        clip = visit["clip"]
        needed = min(visit["frames"], max(1, round(clip["duration"] * fps)))
        key = clip["id"]
        if key not in jobs or needed > jobs[key][1]:
            jobs[key] = (clip, needed)
    return list(jobs.values())


def normalise(ffmpeg, clip, path, vf, frames, fps):
    cmd = [ffmpeg, "-nostdin", "-v", "error", "-y", "-progress", "pipe:1",
           "-nostats", "-i", clip["path"], "-map", "0:v:0", "-an",
           "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264",
           "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", str(path)]
    with tempfile.TemporaryFile(mode="w+t") as errors:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors, text=True)
        last = 0.
        try:
            for line in proc.stdout:
                if line.startswith("frame="):
                    now = time.monotonic()
                    if now-last >= 1:
                        count = int(line.split("=",1)[1].strip())
                        print(f"  Preparing source: {min(100, count*100/frames):.0f}% ({count}/{frames} frames)", flush=True)
                        last = now
            if proc.wait():
                errors.seek(0)
                raise RuntimeError(f"FFmpeg could not prepare {clip['path']}: {errors.read().strip()}")
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            raise
        finally:
            proc.stdout.close()


def decoder_command(ffmpeg, path, frames):
    """Bound decoder output to exactly the number of frames consumed."""
    return [ffmpeg, "-nostdin", "-v", "error", "-stream_loop", "-1",
            "-i", str(path), "-map", "0:v:0", "-an", "-frames:v", str(frames),
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-threads", "1", "-"]


def render_feed(config, output, width=958, height=1500, fps=None, preview=None):
    from PIL import Image, ImageDraw
    from playwright.sync_api import sync_playwright
    import base64
    import io
    if width<320 or height<320 or width%2 or height%2 or width>=height:
        raise ValueError("Short-video mode requires even portrait dimensions >=320")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg missing")
    clips, settings = prepare(config, fps, preview)
    visits = plan(clips, settings)
    fps = settings["fps"]
    output = Path(output)
    if output.suffix.lower() != ".mov":
        raise ValueError("Output must end in .mov")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.stem+".partial.mov")
    size = width*height*3
    with tempfile.TemporaryDirectory(prefix="phone-feed-") as temp, sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width":width,"height":height}, device_scale_factor=1)
        page.goto(Path(__file__).with_name("short_video.html").resolve().as_uri())
        page.evaluate("(clock)=>setup(clock)", str(config.get("clock") or ""))
        page.evaluate("document.fonts.ready")
        cache = {}
        def overlay(clip, liked, saved):
            key = (clip["id"],liked,saved)
            if key not in cache:
                data = dict(clip)
                data["liked"],data["saved"] = liked,saved
                for name in ("likes","comments","bookmarks","shares"):
                    data[name] = compact(clip[name]+int((name=="likes" and liked) or (name=="bookmarks" and saved)))
                if clip["avatar"]:
                    with Image.open(clip["avatar"]) as pic:
                        pic.thumbnail((256,256))
                        buf=io.BytesIO()
                        pic.convert("RGB").save(buf,format="PNG")
                    data["avatar"]="data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode()
                page.evaluate("(data)=>draw(data)", data)
                page.evaluate("Promise.all(Array.from(document.images, i => i.decode().catch(()=>{})))")
                cache[key]=Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA")
            return cache[key]
        # Normalise each source once. Raw video is streamed per visit, not retained in RAM.
        sources={}
        jobs = normalisation_jobs(visits, fps)
        print(f"Preparing {len(jobs)} source videos for {settings['frames']/fps:.1f}s feed ({len(visits)} visits)", flush=True)
        for index, (clip, needed) in enumerate(jobs, 1):
            print(f"[{index}/{len(jobs)}] {Path(clip['path']).name} — up to {needed/fps:.1f}s", flush=True)
            path=Path(temp)/f"{clip['id']}.mp4"
            if clip["fit"]=="cover":
                vf=f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps={fps}"
            else:
                vf=f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}"
            normalise(ffmpeg, clip, path, vf, needed, fps)
            print("  Source ready", flush=True)
            sources[clip["id"]]=(path,probe(path)["duration"])
        print("Source preparation complete. Rendering feed…", flush=True)
        proc=subprocess.Popen([ffmpeg,"-v","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{width}x{height}","-framerate",str(fps),"-i","-","-an","-c:v","prores_ks","-profile:v","1","-pix_fmt","yuv422p10le",str(temporary)],stdin=subprocess.PIPE)
        decoder=None
        written=0
        previous=None
        def frame(raw, visit, k):
            clip=visit["clip"]
            liked=visit["liked"] or (visit["like_at"] is not None and k>=visit["like_at"])
            saved=visit["saved"] or (visit["save_at"] is not None and k>=visit["save_at"])
            img=Image.frombytes("RGB",(width,height),raw)
            layer=overlay(clip,liked,saved)
            img.paste(layer,(0,0),layer)
            length=max(1,round(clip["duration"]*fps))
            y=round(height*.91)
            draw=ImageDraw.Draw(img)
            draw.rectangle((0,y,width,y+max(2,width//300)),fill="#777777")
            draw.rectangle((0,y,round(width*((k%length)+1)/length),y+max(2,width//300)),fill="white")
            return img
        try:
            for visit_index, visit in enumerate(visits, 1):
                clip=visit["clip"]
                print(f"Visit {visit_index}/{len(visits)}: {Path(clip['path']).name} ({visit['behaviour']})", flush=True)
                decoder=subprocess.Popen(decoder_command(ffmpeg, sources[clip["id"]][0], visit["frames"]), stdout=subprocess.PIPE)
                for k in range(visit["frames"]):
                    raw=decoder.stdout.read(size)
                    if len(raw)!=size:
                        raise RuntimeError(f"Source decoder ended unexpectedly: {clip['path']} (frame {k+1}/{visit['frames']})")
                    current=frame(raw,visit,k)
                    result=current
                    transition=min(settings["transition"],visit["frames"])
                    if previous is not None and k<transition:
                        u=(k+1)/transition
                        y=round(height*u*u*(3-2*u))
                        result=Image.new("RGB",(width,height))
                        if y<height:
                            result.paste(previous.crop((0,y,width,height)),(0,0))
                        result.paste(current.crop((0,0,width,y)),(0,height-y))
                    proc.stdin.write(result.tobytes())
                    written+=1
                    if written%(fps*5)==0:
                        print(f"Rendering {written/settings['frames']:.0%}",flush=True)
                previous=current
                status = decoder.wait(timeout=30)
                decoder.stdout.close()
                decoder=None
                if status:
                    raise RuntimeError(f"FFmpeg decoder failed for {clip['path']} (exit {status})")
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg encoding failed")
            temporary.replace(output)
        except BaseException:
            if decoder is not None:
                if decoder.poll() is None:
                    decoder.kill()
                decoder.wait()
                decoder.stdout.close()
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            temporary.unlink(missing_ok=True)
            raise
        finally:
            browser.close()
    print(f"Saved {output.resolve()} ({written/fps:.2f}s)")


def main():
    parser=argparse.ArgumentParser(description="Create a short-video configuration from a folder")
    parser.add_argument("folder",type=Path)
    parser.add_argument("-o","--output",type=Path,required=True)
    args=parser.parse_args()
    try:
        config=build_config(args.folder,args.output)
        print(f"Created {args.output} with {len(config['videos'])} videos")
    except (ValueError,OSError,RuntimeError) as exc:
        parser.exit(1,f"Error: {exc}\n")


if __name__=="__main__":
    main()
