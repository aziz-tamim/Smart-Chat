"""Launches the real app with a fake, slow-streaming model so the UI can be
checked in a browser without an API key or network:
    streamlit run tests/qa_server.py
"""
import os
import runpy
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("CHATBOT_DATA_DIR", tempfile.mkdtemp(prefix="qa_data_"))
os.environ.setdefault("GROQ_API_KEY", "qa-key")

from chatbot import images, llm, voice  # noqa: E402

REPLY = ("Here is a **quick answer** with a list:\n\n1. First point\n2. Second point\n\n"
         "```python\ndef hello():\n    return 'world'\n```\n\n"
         "| Col A | Col B |\n|---|---|\n| 1 | 2 |\n\n"
         "A_very_long_unbroken_token_" + "x" * 120 + "\n\nDone.")


class SlowFake:
    def stream(self, messages):
        if os.environ.get("QA_FAIL"):
            raise RuntimeError("Error code: 429 rate limit")
        for i in range(0, len(REPLY), 12):
            time.sleep(0.02)
            yield SimpleNamespace(content=REPLY[i:i + 12])


def _fake_image(prompt, size="Square", seed=None, on_wait=None, **kw):
    import io
    if os.environ.get("QA_WAIT") and on_wait:      # simulate the free-tier "one picture per 45 s" countdown
        for left in (3, 2, 1):
            on_wait(left)
            time.sleep(1)
    from PIL import Image, ImageDraw
    w, h = images.SIZES[size]
    img = Image.new("RGB", (w, h), (79, 70, 229))
    d = ImageDraw.Draw(img)
    for i in range(0, h, 4):
        d.line([(0, i), (w, i)], fill=(79 + i * 90 // h, 70, 229 - i * 60 // h))
    buf = io.BytesIO(); img.save(buf, "PNG")
    time.sleep(0.4)
    return buf.getvalue() + b"\0" * 1200, "png"


llm.build_model = lambda *a, **k: SlowFake()
llm.available_models = lambda key: set()
images.fetch_image = _fake_image
voice.transcribe = lambda key, audio, filename="voice.wav", languages=None: voice.Transcript(
    "What is a stack in programming?", "en", "English", False)
runpy.run_path(str(ROOT / "final_chatbot.py"), run_name="__main__")
