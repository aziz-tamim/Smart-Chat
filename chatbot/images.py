"""Free image generation via Pollinations.ai (no account / API key needed).

Flow: detect an image request -> (optional) let the chat model write a rich prompt
-> download the picture server-side -> store it next to the chat.
"""
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .storage import data_dir

SIZES = {                       # label -> (width, height)
    "Square": (768, 768),
    "Landscape": (1024, 576),
    "Portrait": (576, 1024),
}
ENDPOINT = "https://image.pollinations.ai/prompt/"
MODEL_CHAIN = ["flux", None]    # best free model first, then the service default
TIMEOUT = 75

_NOUN = r"(?:image|picture|photo|photograph|illustration|drawing|painting|sketch|logo|poster|wallpaper|artwork|portrait|icon|render|banner|cartoon|anime|meme|avatar|sticker|mascot|doodle|art|caricature)s?"
_VERB = r"(?:generate|create|make|produce|design|render|show\s+me|give\s+me|i\s+want|i\s+need)"
_LEAD = r"(?:(?:please|pls|can\s+you|could\s+you|would\s+you|will\s+you)\s+)*"
_TAIL = r"(?:\s*[^\w\s]*\s*$|\s+(?:of|for|showing|with|that|where|in|on|depicting|about|featuring|like)\b|\s*[:,\-])"
_NATURAL = re.compile(
    rf"^\s*{_LEAD}(?:"
    rf"(?:draw|paint|sketch|illustrate|imagine)\b\s+(?!me\s*$).+"                    # "draw a dragon"
    rf"|{_VERB}\s+(?:me\s+)?(?:an?\s+|the\s+|some\s+|one\s+)?(?:[\w'-]+\s+){{0,4}}?{_NOUN}{_TAIL}.*"
    rf")", re.I | re.S)
_SLASH = re.compile(r"^\s*/(?:image|img|imagine|draw)\b\s*(.*)$", re.I | re.S)


class ImageError(Exception):
    """User-friendly image generation failure."""


_MULTILINGUAL = re.compile(
    r"(ছবি\s*(আঁক|আক|তৈরি|তৈরী|বান)|এঁকে\s*দাও|चित्र\s*बना|तस्वीर\s*बना|फोटो\s*बना|dibuja\b|dibújame|"
    r"genera\s+una\s+imagen|crea\s+una\s+imagen|dessine\b|génère\s+une\s+image|crée\s+une\s+image|"
    r"\b(?:chh?obi|sobi|image|photo|picture)\b.{0,40}\b(?:bana+o|banan|anko|aanko|aaka|dao|den)\b|"      # Banglish
    r"\b(?:bana+o|anko|aanko)\b.{0,25}\b(?:chh?obi|image|photo|picture)\b|"
    r"ارسم|اصنع\s+صورة|zeichne\b|erstelle\s+ein\s+bild|рисуй|нарисуй)", re.I)


def is_image_request(text: str) -> bool:
    return bool(_SLASH.match(text) or _NATURAL.match(text) or _MULTILINGUAL.search(text))


_FOLLOWUP = re.compile(
    r"^\s*(?:(?:please|pls|can\s+you|could\s+you)\s+)*(?:"
    r"(?:make|turn|change|add|remove|replace|put|give|paint|try|edit|set|use|draw)\b.*\b(?:it|this|that|them|image|picture|background|colou?rs?|style|version)\b"
    r"|(?:another|again|redo|instead|more|less|one\s+more|same\s+but|try\s+again)\b.{0,50}"
    r"|(?:darker|brighter|bigger|smaller|lighter|bolder)\b.{0,50})", re.I | re.S)


def is_image_followup(text: str) -> bool:
    """'make it nighttime' right after a picture means: edit that picture."""
    return len(text) < 160 and bool(_FOLLOWUP.match(text))


def strip_command(text: str) -> str:
    m = _SLASH.match(text)
    return (m.group(1) if m else text).strip()


def enhance_prompt(model, request: str, previous: str | None = None) -> str:
    """Ask the chat model to turn the user's wording into a vivid image prompt.
    Falls back to the user's own words if anything goes wrong."""
    base = strip_command(request)
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        system = ("You write prompts for an AI image generator. Reply with ONE English prompt of at most "
                  "60 words: subject, setting, style, lighting, colours, mood. No quotes, no preface, "
                  "no explanation.")
        user = f"Request: {base}"
        if previous:
            user = (f"Previous image prompt: {previous}\nIf the new request modifies the previous image, "
                    f"keep what is not changed and apply the change.\nNew request: {base}")
        out = model.invoke([SystemMessage(content=system), HumanMessage(content=user)]).content
        out = (out if isinstance(out, str) else "").strip().strip('"').strip()
        return out[:600] if len(out) > 5 else base
    except Exception:
        return base


def _looks_like_image(data: bytes) -> bool:
    return len(data) > 1000 and (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"
                                 or data[:4] == b"RIFF")


def _retry_after(err: urllib.error.HTTPError) -> int | None:
    """Seconds the service asks us to wait (free tier = 1 picture per 45 s per network)."""
    try:
        body = err.read().decode("utf-8", "replace") if err.fp else ""
    except Exception:
        body = ""
    if "FREE_LIMIT" not in body and err.code != 429:
        return None                      # a different 402 (e.g. a paid-only model)
    header = err.headers.get("Retry-After") if err.headers else None
    m = re.search(r"Retry after (\d+)s", body)
    value = header or (m.group(1) if m else None)
    return int(value) + 1 if value and str(value).isdigit() else 46


def fetch_image(prompt: str, size: str = "Square", seed: int | None = None,
                on_wait=None, max_wait: int = 75) -> tuple[bytes, str]:
    """Download one generated image. Returns (bytes, file extension).

    The free tier allows one picture every ~45 s per network, so when the service says
    'wait', we wait (reporting the countdown through on_wait) and try again."""
    w, h = SIZES.get(size, SIZES["Square"])
    seed = random.randint(1, 10**6) if seed is None else seed
    key = os.getenv("POLLINATIONS_API_KEY", "").strip()      # optional: lifts the free limit
    waited, last = 0, "no response"
    for _round in range(3):
        wait_for = None
        for model in MODEL_CHAIN:
            params = {"width": w, "height": h, "nologo": "true", "seed": seed}
            if model:
                params["model"] = model
            url = ENDPOINT + urllib.parse.quote(prompt[:900], safe="") + "?" + urllib.parse.urlencode(params)
            headers = {"User-Agent": "SmartChatAssistant/1.0"}
            if key:
                headers["Authorization"] = f"Bearer {key}"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as resp:
                    data = resp.read()
                if _looks_like_image(data):
                    return data, "png" if data[:4] == b"\x89PNG" else "jpg"
                last = "unexpected response"
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}"
                if e.code in (401, 403) and key:
                    key = ""                                   # bad key: carry on anonymously
                    continue
                wait_for = _retry_after(e)
                if wait_for is not None:
                    break                                      # network-wide limit: no point trying other models
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = str(getattr(e, "reason", e))
        if wait_for is None:
            break
        if waited + wait_for > max_wait:
            raise ImageError(f"The free image service allows one picture every 45 seconds on this network. "
                             f"Please try again in about {wait_for} seconds.")
        for left in range(wait_for, 0, -1):
            if on_wait:
                on_wait(left)
            time.sleep(1)
        waited += wait_for
    raise ImageError(f"Could not create the image ({last}). Check your internet connection and press Retry.")


def images_dir():
    path = data_dir() / "images"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_image(data: bytes, ext: str = "jpg") -> str:
    name = f"{uuid.uuid4().hex[:12]}.{ext if ext in ('jpg', 'png') else 'jpg'}"
    (images_dir() / name).write_bytes(data)
    return name


def load_image(name: str) -> bytes | None:
    safe = "".join(c for c in name if c.isalnum() or c == ".")
    try:
        return (images_dir() / safe).read_bytes()
    except OSError:
        return None


def delete_image(name: str) -> None:
    safe = "".join(c for c in name if c.isalnum() or c == ".")
    try:
        (images_dir() / safe).unlink()
    except OSError:
        pass
