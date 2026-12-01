"""Deterministic document typing and revision timeline."""
import random
import regex
from conversation import number


def document_timeline(config):
    title = config.get("title", "Untitled document")
    content = config.get("content", "")
    if not isinstance(title, str) or not isinstance(content, str):
        raise ValueError("title and content must be strings")
    actions = config.get("actions", [{"type": "type", "text": content}])
    if not isinstance(actions, list) or not actions:
        raise ValueError("actions must be a non-empty array")
    for name in ("show_keyboard", "simulate_mistakes"):
        if name in config and not isinstance(config[name], bool):
            raise ValueError(f"{name} must be boolean")
    speed = number(config.get("characters_per_second", 5), "characters_per_second", .1)
    probability = number(config.get("mistake_probability", .03), "mistake_probability")
    if probability > 1:
        raise ValueError("mistake_probability must be <= 1")
    sentence_pause = number(config.get("sentence_pause", 1.5), "sentence_pause")
    paragraph_pause = number(config.get("paragraph_pause", 3), "paragraph_pause")
    rng = random.Random(config.get("seed", 2026))
    chars = []
    selection = 0
    t = 0.
    events = []

    def emit(key="", saving=False):
        events.append((t, {"text": "".join(chars), "selection": selection,
                           "key": key, "saving": saving}))

    def type_text(text):
        nonlocal t
        for ch in regex.findall(r"\X", text):
            if config.get("simulate_mistakes", True) and ch.isascii() and ch.isalpha() and rng.random() < probability:
                wrong = rng.choice([c for c in "abcdefghijklmnopqrstuvwxyz" if c != ch.lower()])
                chars.append(wrong)
                emit(wrong, True)
                t += rng.uniform(.3, .8)
                chars.pop()
                emit("delete", True)
                t += .2
            chars.append(ch)
            key = "space" if ch == " " else "return" if ch == "\n" else ch.lower()
            emit(key, True)
            interval = rng.uniform(.7, 1.3) / speed
            t += min(.075, interval/2)
            emit(saving=True)
            t += interval-min(.075, interval/2)
            pause = paragraph_pause if ch == "\n" else sentence_pause if ch in ".!?" else 0
            if pause:
                emit()
                t += pause

    emit()
    t = number(config.get("initial_delay", 3), "initial_delay")
    for action in actions:
        if not isinstance(action, dict):
            raise ValueError("Each action must be an object")
        kind = action.get("type")
        if kind == "pause":
            emit()
            t += number(action.get("seconds", 3), "pause seconds")
        elif kind in ("type", "rewrite"):
            text = action.get("text")
            if not isinstance(text, str):
                raise ValueError("Action text must be a string")
            if kind == "rewrite":
                count = action.get("count")
                if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= len(chars):
                    raise ValueError("rewrite count must select existing trailing characters")
                selection = count
                emit()
                t += number(action.get("selection_seconds", 1), "selection_seconds", .1)
                del chars[-count:]
                selection = 0
                emit("delete", True)
                t += .2
            type_text(text)
        else:
            raise ValueError("Action type must be type, pause or rewrite")
    emit()
    return events, t + number(config.get("end_hold", 8), "end_hold", .1)
