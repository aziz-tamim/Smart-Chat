"""Editing pictures the user uploaded.

Simple edits (change colour, black & white, brighter ...) are done right here on the computer with Pillow: exact, instant,
free, and the picture never leaves the machine. Anything creative ("add a hat", "make it a cartoon") is redrawn by the
free image service from a description of the picture (see final_chatbot.generate_edit_reply)."""
import colorsys
import io
import math
import re

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

COLORS = {  # name -> hue in degrees
    "red": 0, "orange": 28, "gold": 45, "yellow": 55, "lime": 90, "green": 125, "teal": 175, "cyan": 185, "aqua": 185,
    "sky": 200, "blue": 225, "navy": 235, "indigo": 255, "violet": 272, "purple": 280, "magenta": 305, "pink": 330,
    "maroon": 350, "brown": 25,
}
_QUESTION = re.compile(r"^\s*(?:what|who|whom|whose|where|when|why|how|which|is|are|was|does|do|can\s+you\s+(?:tell|read|explain|describe)|"
                       r"describe|read|explain|tell|summari[sz]e|translate|extract|solve|identify|list)\b", re.I)
_EDIT = re.compile(r"\b(?:change|edit|modify|recolou?r|colou?r|colou?rs|make|turn|convert|transform|add|remove|replace|put|apply|"
                   r"redraw|restyle|filter|blur|brighten|darken|grayscale|greyscale|sepia|invert|enhance|generate|create|draw|"
                   r"cartoon|anime|sketch|paint|background|style|version|variation|different|another)\b", re.I)


_TEXTY = re.compile(r"\b(?:summary|summari[sz]e|description|caption|story|poem|essay|code|text|table|list|explain|"
                    r"explanation|translation|answer|solution|email|letter|alt\s*text|ocr)\b", re.I)


def is_edit_request(text: str) -> bool:
    """Is this a request to change / recreate an attached picture (as opposed to a question about it)?"""
    return bool(_EDIT.search(text)) and not _QUESTION.match(text) and not _TEXTY.search(text)


def _color_in(t: str) -> tuple[str, int] | None:
    for name, hue in COLORS.items():
        if re.search(rf"\b{name}\b", t):
            return name, hue
    return None


def detect_local(text: str) -> dict | None:
    """Which exact, on-computer edit does this text ask for? None = needs the AI."""
    t = text.lower()
    if _QUESTION.match(t):
        return None
    if re.search(r"black\s*(?:and|&|n)\s*white|b\s*&\s*w|gr[ae]yscale|monochrome|\bgr[ae]y\b", t):
        return {"op": "gray", "label": "black & white"}
    if re.search(r"\bsepia\b|vintage|old[- ]?(?:style|photo)", t):
        return {"op": "sepia", "label": "sepia"}
    if re.search(r"\binvert|negative\b", t):
        return {"op": "invert", "label": "inverted colours"}
    if re.search(r"\bblur", t):
        return {"op": "blur", "label": "blurred"}
    if re.search(r"\bbright(?:er|en)?\b|\blighter\b", t):
        return {"op": "bright", "label": "brighter"}
    if re.search(r"\bdark(?:er|en)?\b|\bdim\b", t):
        return {"op": "dark", "label": "darker"}
    if re.search(r"\bsharp|\benhance|\bclearer\b|\bhd\b|\bcontrast", t):
        return {"op": "sharp", "label": "sharper, higher contrast"}
    if re.search(r"\bwarm(?:er)?\b", t):
        return {"op": "warm", "label": "warmer"}
    if re.search(r"\bcool(?:er)?\b", t) and "cool " not in t[:0]:
        return {"op": "cool", "label": "cooler"}
    color = _color_in(t)
    short = len(t.split()) <= 7 and re.search(r"\b(?:it|this|that|image|picture|photo|card|pic)\b", t)
    if re.search(r"colou?r|hue|recolou?r", t) or (color and short):
        if color:
            return {"op": "hue", "hue": color[1], "label": f"recoloured to {color[0]}"}
        return {"op": "hue", "hue": None, "label": "a different colour scheme"}
    return None


def _ref_hue(img: Image.Image) -> float | None:
    """Dominant hue (degrees) among clearly coloured pixels; None if the picture is basically grey."""
    small = img.convert("RGB").copy()
    small.thumbnail((200, 200))
    x = y = n = 0.0
    raw = small.tobytes()
    for i in range(0, len(raw) - 2, 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > 0.25 and v > 0.25:
            x += math.cos(h * 2 * math.pi) * s
            y += math.sin(h * 2 * math.pi) * s
            n += s
    if n < 8:
        return None
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def _shift_hue(img: Image.Image, degrees: float) -> Image.Image:
    h, s, v = img.convert("RGB").convert("HSV").split()
    k = round(degrees / 360 * 256)
    h = h.point(lambda p: (p + k) % 256)
    return Image.merge("HSV", (h, s, v)).convert("RGB")


def apply_local(data: bytes, spec: dict) -> bytes:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    op = spec["op"]
    if op == "gray":
        out = ImageOps.grayscale(img).convert("RGB")
    elif op == "sepia":
        out = ImageOps.colorize(ImageOps.grayscale(img), "#2B1B0E", "#F3E3C3", mid="#9C7A52")
    elif op == "invert":
        out = ImageOps.invert(img)
    elif op == "blur":
        out = img.filter(ImageFilter.GaussianBlur(max(img.size) / 140))
    elif op == "bright":
        out = ImageEnhance.Brightness(img).enhance(1.3)
    elif op == "dark":
        out = ImageEnhance.Brightness(img).enhance(0.7)
    elif op == "sharp":
        out = ImageEnhance.Contrast(img.filter(ImageFilter.UnsharpMask(2, 150, 3))).enhance(1.2)
    elif op in ("warm", "cool"):
        r, g, b = img.split()
        up, down = (r, b) if op == "warm" else (b, r)
        up = up.point(lambda p: min(255, int(p * 1.12 + 6)))
        down = down.point(lambda p: int(p * 0.88))
        out = Image.merge("RGB", (up, g, down) if op == "warm" else (down, g, up))
    else:  # hue
        ref = _ref_hue(img)
        target = spec.get("hue")
        if ref is None:                      # grey picture: tint it instead
            col = colorsys.hsv_to_rgb((target if target is not None else 225) / 360, .7, 1)
            out = ImageOps.colorize(ImageOps.grayscale(img), (0, 0, 0), tuple(int(c * 255) for c in col))
        else:
            out = _shift_hue(img, 140 if target is None else target - ref)
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=92)
    return buf.getvalue()
