"""User preferences saved between visits (a small JSON file next to the chats)."""
import json
import os
import tempfile

from .storage import data_dir

DEFAULTS = {
    "dark": False,
    "speak_langs": ["English", "Bangla"],     # languages the user speaks (voice input)
    "voice_mode": "When I use the mic",
    "image_size": "Square",
    "persona": "General Assistant",
    "style": "Balanced",
    "instructions": "",                        # "about me / how to answer" text
    "web_mode": "Auto (recommended)",
    "followups": True,
}


def _path():
    return data_dir() / "settings.json"


def load() -> dict:
    prefs = dict(DEFAULTS)
    try:
        with open(_path(), encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved, dict):
            prefs.update({k: saved[k] for k in DEFAULTS if k in saved and type(saved[k]) is type(DEFAULTS[k])})
    except (OSError, ValueError):
        pass
    return prefs


def save(prefs: dict) -> None:
    clean = {k: prefs.get(k, v) for k, v in DEFAULTS.items()}
    fd, tmp = tempfile.mkstemp(dir=_path().parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)
        os.replace(tmp, _path())
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
