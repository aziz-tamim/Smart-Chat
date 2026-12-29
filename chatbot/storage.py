"""Saving / loading conversations as JSON files."""
import json
import os
import tempfile
import time
import uuid
from pathlib import Path


def data_dir() -> Path:
    path = Path(os.getenv("CHATBOT_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def new_conversation() -> dict:
    now = time.time()
    return {
        "id": uuid.uuid4().hex[:12],
        "title": "New chat",
        "created": now,
        "updated": now,
        "messages": [],     # {"role": "user"|"assistant", "content": str, "sources": [str]?}
        "documents": {},    # {filename: [chunk, ...]}
    }


def _path(conv_id: str) -> Path:
    safe = "".join(c for c in conv_id if c.isalnum())
    return data_dir() / f"{safe}.json"


def save(conv: dict, touch: bool = True) -> None:
    if touch:
        conv["updated"] = time.time()
    target = _path(conv["id"])
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(conv, f, ensure_ascii=False)
        os.replace(tmp, target)  # atomic: never leaves a half-written file
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def load(conv_id: str) -> dict | None:
    try:
        with open(_path(conv_id), encoding="utf-8") as f:
            conv = json.load(f)
        conv.setdefault("messages", [])
        conv.setdefault("documents", {})
        return conv
    except (OSError, ValueError):
        return None


def list_conversations() -> list[dict]:
    """Newest first. Corrupt files are skipped, empty chats are hidden."""
    items = []
    for p in data_dir().glob("*.json"):
        conv = load(p.stem)
        if conv and (conv["messages"] or conv["documents"]):
            items.append({"id": conv["id"], "title": conv.get("title", "Untitled"),
                          "updated": conv.get("updated", 0), "pinned": bool(conv.get("pinned"))})
    return sorted(items, key=lambda c: (c["pinned"], c["updated"]), reverse=True)   # pinned first, then newest


def delete(conv_id: str) -> None:
    conv = load(conv_id)
    if conv:  # remove generated pictures that belong to this chat
        from .images import delete_image
        for m in conv["messages"]:
            for name in ([m["image"]] if m.get("image") else []) + list(m.get("images", [])):
                delete_image(name)
    try:
        _path(conv_id).unlink()
    except FileNotFoundError:
        pass


def rename(conv_id: str, title: str) -> bool:
    conv = load(conv_id)
    title = make_title(title, 60)
    if not conv or not title:
        return False
    conv["title"] = title
    save(conv, touch=False)                             # renaming should not reorder the list
    return True


def set_pinned(conv_id: str, pinned: bool) -> bool:
    conv = load(conv_id)
    if not conv:
        return False
    conv["pinned"] = bool(pinned)
    save(conv, touch=False)
    return True


def make_title(text: str, limit: int = 40) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def to_markdown(conv: dict) -> str:
    lines = [f"# {conv.get('title', 'Chat')}", ""]
    for m in conv["messages"]:
        who = "You" if m["role"] == "user" else "Assistant"
        lines += [f"**{who}:**", "", m["content"], ""]
        if m.get("image"):
            lines += [f"_[Generated image: {m.get('image_prompt', '')}]_", ""]
        if m.get("images"):
            lines += [f"_[{len(m['images'])} picture(s) attached]_", ""]
        for src in m.get("web_sources", []):
            lines.append(f"- Source: [{src.get('title', '')}]({src.get('url', '')})")
    return "\n".join(lines)


def to_json(conv: dict) -> str:
    export = {k: conv[k] for k in ("title", "created", "messages")}
    return json.dumps(export, ensure_ascii=False, indent=2)
