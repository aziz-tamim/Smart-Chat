"""End-to-end UI tests using Streamlit's AppTest with a fake model (no network)."""
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest

from chatbot import images, llm

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "final_chatbot.py")


class FakeModel:
    def __init__(self, fail=None, suggest=None, reply=None):
        self.fail = fail
        self.reply = reply
        self.suggest = suggest           # text returned by .invoke (follow-ups); None = invoke unavailable

    def invoke(self, messages):
        if self.suggest is None:
            raise RuntimeError("no invoke in this fake")
        return SimpleNamespace(content=self.suggest)

    def stream(self, messages):
        if self.fail:
            raise self.fail
        for part in ([self.reply] if self.reply else ["Hello ", "from ", "fake model"]):
            yield SimpleNamespace(content=part)


def make_app(monkeypatch, model):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm, "build_model", lambda *a, **k: model)
    monkeypatch.setattr(llm, "available_models", lambda key: set())
    return AppTest.from_file(APP, default_timeout=30).run()


def test_loads_clean_with_starters(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    assert not at.exception
    assert len([b for b in at.button if b.key and b.key.startswith("starter_")]) == 6


def test_send_message_streams_and_saves(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("What is a stack?").run()
    assert not at.exception
    assert [m.name for m in at.chat_message] == ["user", "assistant"]
    assert at.chat_message[1].markdown[0].value == "Hello from fake model"
    from chatbot import storage
    assert storage.list_conversations()[0]["title"] == "What is a stack?"


def test_regenerate_replaces_answer(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("hi").run()
    [b for b in at.button if "Regenerate" in b.label][0].click().run()
    assert not at.exception and len(at.chat_message) == 2


def test_error_is_friendly_and_retry_works(monkeypatch):
    model = FakeModel(fail=Exception("Error code: 429 rate limit"))
    at = make_app(monkeypatch, model)
    at.chat_input[0].set_value("hi").run()
    assert not at.exception and "Rate limit" in at.error[0].value
    model.fail = None
    [b for b in at.button if "Retry" in b.label][0].click().run()
    assert not at.error and at.chat_message[-1].markdown[0].value == "Hello from fake model"


def test_missing_key_shows_prompt_not_crash(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: False)
    monkeypatch.setattr(llm, "build_model", lambda *a, **k: FakeModel())
    monkeypatch.setattr(llm, "available_models", lambda key: set())
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.chat_input[0].set_value("hi").run()
    assert not at.exception and "API key" in at.error[0].value


def test_starter_prompt_and_new_chat(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    [b for b in at.button if b.key == "starter_0"][0].click().run()
    assert not at.exception and len(at.chat_message) == 2
    [b for b in at.button if "New chat" in b.label][0].click().run()
    assert not at.exception and len(at.chat_message) == 0


def png_bytes():
    import io
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (64, 64), (80, 70, 220)).save(buf, "PNG")
    return buf.getvalue() + b"\0" * 1200      # padded: passes the "looks like an image" size check


def test_image_request_creates_picture_and_regenerates(monkeypatch):
    calls = []
    monkeypatch.setattr(images, "fetch_image", lambda p, size="Square", seed=None, **kw: (calls.append(p), (png_bytes(), "png"))[1])
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("Generate an image of a red balloon").run()
    assert not at.exception and not at.error
    assert len(at.get("image")) == 1 and calls == ["Generate an image of a red balloon"]  # no enhancer in the fake -> raw words
    [b for b in at.button if "Regenerate" in b.label][0].click().run()
    assert not at.exception and len(at.get("image")) == 1 and len(calls) == 2


def test_image_failure_is_friendly(monkeypatch):
    def boom(*a, **k):
        raise images.ImageError("The free image service is busy right now.")
    monkeypatch.setattr(images, "fetch_image", boom)
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("draw a dragon").run()
    assert not at.exception and "busy" in at.error[0].value


def test_normal_question_is_not_treated_as_image(monkeypatch):
    monkeypatch.setattr(images, "fetch_image", lambda *a, **k: pytest.fail("should not draw"))
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("create an image classification model in python").run()
    assert not at.exception and at.chat_message[1].markdown[0].value == "Hello from fake model"


def test_image_followup_edits_previous_picture(monkeypatch):
    calls = []
    monkeypatch.setattr(images, "fetch_image", lambda p, size="Square", seed=None, **kw: (calls.append(p), (png_bytes(), "png"))[1])
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("draw a robot").run()
    at.chat_input[0].set_value("make it nighttime with neon lights").run()
    assert not at.exception and len(at.get("image")) == 2 and len(calls) == 2


def test_followup_phrase_without_a_picture_is_normal_chat(monkeypatch):
    monkeypatch.setattr(images, "fetch_image", lambda *a, **k: pytest.fail("should not draw"))
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("make it nighttime with neon lights").run()
    assert not at.exception and at.chat_message[1].markdown[0].value == "Hello from fake model"


def test_retired_models_are_hidden_from_dropdown(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k-live-test")
    monkeypatch.setattr(llm, "build_model", lambda *a, **k: FakeModel())
    monkeypatch.setattr(llm, "available_models", lambda key: {"openai/gpt-oss-20b"})
    at = AppTest.from_file(APP, default_timeout=30).run()
    model_box = [s for s in at.selectbox if s.label == "Model"][0]
    assert list(model_box.options) == ["GPT-OSS 20B (fast)"]


def test_dark_mode_toggle_switches_and_is_remembered(monkeypatch):
    from chatbot import settings, theme
    at = make_app(monkeypatch, FakeModel())
    css = lambda: "".join(m.value for m in at.markdown if "<style>" in m.value)
    assert theme.LIGHT["bg"] in css() and theme.DARK["bg"] not in css()
    [b for b in at.button if b.key == "theme_toggle"][0].click().run()
    assert not at.exception and theme.DARK["bg"] in css() and settings.load()["dark"] is True
    at2 = make_app(monkeypatch, FakeModel())                       # a brand-new session remembers it
    assert theme.DARK["bg"] in "".join(m.value for m in at2.markdown if "<style>" in m.value)
    [b for b in at2.button if b.key == "theme_toggle"][0].click().run()
    assert settings.load()["dark"] is False


def test_followup_chips_appear_and_clicking_one_asks_it(monkeypatch):
    at = make_app(monkeypatch, FakeModel(suggest="What is a queue?\nHow is it different?\nShow an example"))
    at.chat_input[0].set_value("What is a stack?").run()
    chips = [b for b in at.button if b.key and b.key.startswith("fu_")]
    assert [c.label for c in chips] == ["What is a queue?", "How is it different?", "Show an example"]
    chips[0].click().run()
    assert not at.exception and at.chat_message[2].markdown[0].value == "What is a queue?"
    assert len(at.chat_message) == 4


def test_followups_can_be_switched_off(monkeypatch):
    at = make_app(monkeypatch, FakeModel(suggest="a b c\nd e f\ng h i"))
    [t for t in at.toggle if t.label == "Suggest follow-up questions"][0].set_value(False).run()
    at.chat_input[0].set_value("hi there").run()
    assert not [b for b in at.button if b.key and b.key.startswith("fu_")]


def test_web_search_adds_cited_sources(monkeypatch):
    from chatbot import search
    seen = {}
    monkeypatch.setattr(search, "web_search", lambda q, **k: (seen.setdefault("q", q),
                        [{"title": "Python.org", "url": "https://python.org", "snippet": "latest"}])[1])
    monkeypatch.setattr(search, "enrich", lambda r, **k: r)
    at = make_app(monkeypatch, FakeModel())
    [s for s in at.selectbox if s.label == "Web search"][0].set_value("Always").run()
    at.chat_input[0].set_value("latest python version?").run()
    assert not at.exception and seen["q"] == "latest python version?"
    assert any("python.org" in str(b.proto.url) for b in at.get("link_button"))


def test_web_search_failure_degrades_gracefully(monkeypatch):
    from chatbot import search
    monkeypatch.setattr(search, "web_search", lambda q, **k: [])
    at = make_app(monkeypatch, FakeModel())
    [s for s in at.selectbox if s.label == "Web search"][0].set_value("Always").run()
    at.chat_input[0].set_value("anything new?").run()
    assert not at.exception and not at.error and at.chat_message[1].markdown[0].value == "Hello from fake model"
    assert any("Web search was unavailable" in c.value for c in at.caption)


def test_document_quick_actions_start_a_chat(monkeypatch):
    from chatbot import storage as st_
    from chatbot.config import QUICK_ACTIONS
    c = st_.new_conversation(); c["documents"] = {"notes.txt": ["Paging divides memory."]}; c["title"] = "Document: notes.txt"
    st_.save(c)
    at = make_app(monkeypatch, FakeModel())
    acts = [b for b in at.button if b.key and b.key.startswith("qa_")]
    assert [a.label for a in acts] == list(QUICK_ACTIONS)
    acts[2].click().run()                                           # "Quiz me"
    assert not at.exception and "multiple-choice" in at.chat_message[0].markdown[0].value


def test_voice_language_setting_is_saved(monkeypatch):
    from chatbot import settings
    at = make_app(monkeypatch, FakeModel())
    box = [m for m in at.multiselect if m.label.startswith("Languages I speak")][0]
    assert box.value == ["English", "Bangla"]
    box.set_value(["Bangla"]).run()
    assert settings.load()["speak_langs"] == ["Bangla"]


def test_instructions_reach_the_model(monkeypatch):
    sent = {}

    class Spy(FakeModel):
        def stream(self, messages):
            sent["system"] = messages[0].content
            yield from super().stream(messages)
    at = make_app(monkeypatch, Spy())
    [a for a in at.text_area if a.label.startswith("About you")][0].set_value("I am a CST student").run()
    at.chat_input[0].set_value("hello").run()
    assert "CST student" in sent["system"] and "same language" in sent["system"]


def test_edit_message_replaces_it_and_regenerates(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("first question").run()
    at.chat_input[0].set_value("second question").run()
    assert len(at.chat_message) == 4
    btn = [b for b in at.button if b.key == "editbtn_0"]
    assert btn and [b for b in at.button if b.key == "editbtn_2"]          # every sent message can be edited
    btn[0].click().run()
    [t for t in at.text_area if t.key == "edit_text_0"][0].set_value("first question, reworded").run()
    [b for b in at.button if b.key == "edit_save_0"][0].click().run()
    assert not at.exception
    assert [m.markdown[0].value for m in at.chat_message][0] == "first question, reworded"
    assert len(at.chat_message) == 2                                    # later messages were dropped, new answer made
    assert at.session_state["conv"]["messages"][0]["content"] == "first question, reworded"


def test_edit_can_be_cancelled(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    at.chat_input[0].set_value("keep me").run()
    at.chat_input[0].set_value("another").run()
    [b for b in at.button if b.key == "editbtn_0"][0].click().run()
    [b for b in at.button if b.key == "edit_cancel_0"][0].click().run()
    assert at.chat_message[0].markdown[0].value == "keep me" and len(at.chat_message) == 4


def test_more_image_wordings_are_recognised():
    for t in ["please generate a cartoon image =", "generate a cartoon", "make me an anime avatar!", "create art of a forest"]:
        assert images.is_image_request(t), t
    for t in ["what is a cartoon", "make a list of tasks", "generate a report", "create a function"]:
        assert not images.is_image_request(t), t


def _png(color=(200, 30, 30)):
    import io
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (120, 80), "white")
    ImageDraw.Draw(img).rectangle([10, 10, 110, 40], fill=color)
    buf = io.BytesIO(); img.save(buf, "PNG")
    return buf.getvalue()


def test_edit_request_wording():
    from chatbot import imageedit
    for t in ["this id card different color add please", "make it blue", "add a hat to him", "turn this into anime"]:
        assert imageedit.is_edit_request(t), t
    for t in ["what colour is this", "describe this picture", "create a summary of this image", "who is this?"]:
        assert not imageedit.is_edit_request(t), t


def test_local_recolour_really_changes_the_picture(monkeypatch):
    import io
    from PIL import Image
    from chatbot import imageedit
    out = Image.open(io.BytesIO(imageedit.apply_local(_png(), imageedit.detect_local("make it blue")))).convert("RGB")
    r, g, b = out.getpixel((60, 25))
    assert b > r and b > g                                   # the red block is blue now
    assert out.getpixel((5, 75))[0] > 240                    # white stays white
    gray = Image.open(io.BytesIO(imageedit.apply_local(_png(), imageedit.detect_local("make it black and white")))).convert("RGB")
    p = gray.getpixel((60, 25)); assert abs(p[0] - p[1]) < 4 and abs(p[1] - p[2]) < 4


def test_attached_picture_gets_edited_not_explained(monkeypatch):
    at = make_app(monkeypatch, FakeModel())
    from chatbot import attachments
    monkeypatch.setattr(images, "fetch_image", lambda *a, **k: pytest.fail("simple recolour must not call the service"))
    name = attachments.save_picture(_png())
    conv = at.session_state["conv"]
    conv["messages"].append({"role": "user", "content": "this id card different color add please", "images": [name]})
    at.run()
    assert not at.exception
    last = at.session_state["conv"]["messages"][-1]
    assert last["role"] == "assistant" and last.get("image") and "different colour" in last["content"]


def test_identity_prompt_names_the_team():
    from chatbot import llm
    p = llm.build_system_prompt("General Assistant", "Balanced")
    assert "NeuralNest Team" in p and "Compact Polytechnic Institute" in p and "6th semester" in p


def test_auto_search_decides_by_question(monkeypatch):
    from chatbot import search
    for q in ["Where is Compact Polytechnic Institute located?", "latest iPhone price", "Who is the CEO of Google?",
              "search the web for react 19 features"]:
        assert search.needs_search(q), q
    for q in ["hi", "thanks!", "write a python function to reverse a list", "Who made you?", "summarize this paragraph"]:
        assert not search.needs_search(q), q
    assert not search.needs_search("Where is it located?", has_pictures=True)
    assert not search.needs_search("What is the deadline?", has_documents=True)


def test_auto_mode_searches_and_cites_like_chatgpt(monkeypatch):
    from chatbot import search
    calls = []
    monkeypatch.setattr(search, "web_search", lambda q, **k: (calls.append(q),
                        [{"title": "CPI", "url": "https://cpi.edu.bd/about", "snippet": "Located in Dhaka."}])[1])
    monkeypatch.setattr(search, "enrich", lambda r, **k: r)
    at = make_app(monkeypatch, FakeModel(reply="It is in Dhaka [W1]."))
    at.chat_input[0].set_value("Where is Compact Polytechnic Institute located?").run()
    assert not at.exception and calls
    entry = at.session_state["conv"]["messages"][-1]
    assert "[[1]](https://cpi.edu.bd/about)" in entry["content"] and entry["web_sources"][0]["url"].endswith("/about")
    calls.clear()
    at.chat_input[0].set_value("hello").run()
    assert not calls                                            # chit-chat is not searched
