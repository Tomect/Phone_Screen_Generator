#!/usr/bin/env python3
"""Native macOS home menu for Phone Screen Generator (AI-generated)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = {"Text conversation": "example.json", "Document / homework": "example_document.json",
         "Photo gallery": "example_gallery.json", "Short-form video": None,
         "Lock screen": "example_lockscreen.json", "Home screen": "example_homescreen.json",
         "Notes": "example_notes.json", "Phone sequence": "example_sequence.json",
         "DND notification burst": "example_dnd_burst.json", "Portrait photo gallery": "example_gallery.json"}
ACTIONS = ["Create configuration", "Edit configuration", "Validate configuration",
           "Render preview", "Render full video", "Run automated tests", "Quit"]


def apple(script, *args):
    result = subprocess.run(["osascript", "-e", script, *map(str,args)],
                            capture_output=True, text=True)
    if result.returncode:
        if "-128" in result.stderr:
            return None
        raise RuntimeError(result.stderr.strip())
    return result.stdout.rstrip("\n")


def choose(prompt, options):
    result = apple('''on run argv
set picked to choose from list (items 2 thru -1 of argv) with title "Phone Screen Generator" with prompt (item 1 of argv) OK button name "Continue" cancel button name "Back / Cancel"
if picked is false then return ""
return item 1 of picked
end run''', prompt, *options)
    return result or None


def file_dialog(prompt, folder=False):
    command = "choose folder" if folder else "choose file"
    result = apple(f'''on run argv
return POSIX path of ({command} with prompt (item 1 of argv))
end run''', prompt)
    return Path(result) if result else None


def save_dialog(prompt, default, suffix):
    result = apple('''on run argv
return POSIX path of (choose file name with prompt (item 1 of argv) default name (item 2 of argv))
end run''', prompt, default)
    if not result:
        return None
    path = Path(result)
    return path if path.suffix.lower() == suffix else Path(str(path)+suffix)


def alert(message):
    apple('''on run argv
display dialog (item 1 of argv) with title "Phone Screen Generator" buttons {"OK"} default button "OK"
end run''', message)


def run_task(script, *args):
    cmd = [sys.executable, str(ROOT / script), *map(str,args)]
    print("\nRunning:", subprocess.list2cmdline(cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    alert("Task completed successfully." if result.returncode == 0 else
          "Task failed. See the Terminal window for details.")
    return result.returncode


def edit(path):
    subprocess.run(["open", "-a", "TextEdit", str(path)], check=True)


def create(mode):
    folder = None
    if mode in ("Photo gallery", "Portrait photo gallery", "Short-form video"):
        folder = file_dialog("Select the source media folder", folder=True)
        if folder is None:
            return
    filename = {"Text conversation":"conversation.json","Document / homework":"document.json",
                "Photo gallery":"gallery.json","Short-form video":"short_video.json"}.get(mode, mode.lower().replace(" ","_")+".json")
    output = save_dialog("Save editable JSON configuration", filename, ".json")
    if output is None:
        return
    if output.exists():
        raise ValueError("Configuration already exists. Choose a new filename to avoid overwriting it.")
    if mode == "Short-form video":
        if run_task("short_video.py", folder, "-o", output) != 0:
            return
    else:
        config = json.loads((ROOT / MODES[mode]).read_text(encoding="utf-8"))
        if mode in ("Photo gallery","Portrait photo gallery"):
            config["photos"] = os.path.relpath(folder, output.parent)
            if mode == "Portrait photo gallery": config["orientation"]="portrait"
        if mode == "Text conversation":
            config["mode"] = "messages"
            config["clock"] = ""
        with output.open("x", encoding="utf-8") as handle:
            json.dump(config, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    edit(output)


def preview_duration():
    result = apple('''display dialog "Preview duration in seconds (minimum 6):" default answer "15" with title "Phone Screen Generator" buttons {"Cancel", "Continue"} default button "Continue" cancel button "Cancel"
return text returned of result''')
    if result is None:
        return None
    try:
        value = float(result)
    except ValueError:
        raise ValueError("Enter a preview duration in seconds.")
    if not 6 <= value <= 3600:
        raise ValueError("Preview duration must be between 6 and 3600 seconds.")
    return value


def main():
    while True:
        try:
            action = choose("Choose an action", ACTIONS)
            if action in (None, "Quit"):
                break
            if action == "Create configuration":
                mode = choose("Choose a generator", list(MODES))
                if mode:
                    create(mode)
                continue
            if action == "Run automated tests":
                result = subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],cwd=ROOT)
                alert("Tests passed." if result.returncode == 0 else "Tests failed. See Terminal for details.")
                continue
            config = file_dialog("Choose an existing JSON configuration")
            if config is None:
                continue
            if action == "Edit configuration":
                edit(config)
                continue
            if action == "Validate configuration":
                result = subprocess.run([sys.executable,str(ROOT/"conversation.py"),str(config),"--validate"],capture_output=True,text=True,cwd=ROOT)
                print(result.stdout+result.stderr,flush=True)
                alert((result.stdout+result.stderr).strip() or "Validation finished.")
                continue
            args = []
            if action == "Render preview":
                seconds = preview_duration()
                if seconds is None:
                    continue
                args = ["--preview", str(seconds)]
            default = config.stem + ("_Preview.mov" if args else ".mov")
            output = save_dialog("Save rendered video", default, ".mov")
            if output is None:
                continue
            if output.exists():
                raise ValueError("Output already exists. Choose a new filename.")
            run_task("conversation.py", config, "-o", output, *args)
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            print(f"Error: {exc}",file=sys.stderr,flush=True)
            alert(str(exc))


if __name__ == "__main__":
    main()
