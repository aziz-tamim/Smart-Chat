import pytest

from chatbot import images, llm, rag, storage, voice


# ---- storage
def test_save_load_roundtrip_and_listing():
    c = storage.new_conversation()
    assert storage.list_conversations() == []          # empty chats hidden
    c["messages"].append({"role": "user", "content": "hi"})
    c["title"] = storage.make_title("hi")
    storage.save(c)
    assert storage.load(c["id"])["messages"][0]["content"] == "hi"
    assert [x["id"] for x in storage.list_conversations()] == [c["id"]]
    storage.delete(c["id"])
    storage.delete(c["id"])                             # idempotent
    assert storage.load(c["id"]) is None


def test_corrupt_file_is_skipped():
    (storage.data_dir() / "bad.json").write_text("{not json", encoding="utf-8")
    assert storage.list_conversations() == []


def test_conversation_id_cannot_escape_data_dir():
    assert storage._path("../../evil").parent == storage.data_dir()


def test_title_and_exports():
    assert len(storage.make_title("x" * 200)) <= 40
    c = storage.new_conversation()
    c["messages"] = [{"role": "user", "content": "Q"}, {"role": "assistant", "content": "A"}]
    assert "**You:**" in storage.to_markdown(c) and "A" in storage.to_json(c)


# ---- rag
def test_chunking_overlaps_and_covers_text():
    text = " ".join(f"Sentence number {i}." for i in range(300))
    chunks = rag.chunk_text(text, size=200, overlap=40)
    assert len(chunks) > 5 and all(len(c) <= 200 for c in chunks)
    assert chunks[0].startswith("Sentence number 0") and "299" in chunks[-1]
    assert rag.chunk_text("   ") == []
    with pytest.raises(ValueError):
        rag.chunk_text("abc", size=10, overlap=10)


def test_retrieval_ranks_relevant_chunk_first():
    docs = {"os.txt": ["A semaphore controls access to shared resources between processes.",
                       "Paging divides memory into fixed-size blocks called pages."],
            "db.txt": ["Normalization reduces redundancy in relational database tables."]}
    top = rag.retrieve("what is paging in memory?", docs, k=1)
    assert top[0][0] == "os.txt" and "Paging" in top[0][1]
    assert rag.retrieve("zzzz qqqq", docs)             # nothing matches: still shows the model the document
    assert rag.retrieve("anything", {}) == []


def test_extract_text_errors_are_friendly():
    assert rag.extract_text("a.txt", "héllo".encode()) == "héllo"
    for name, data in [("a.exe", b"x"), ("a.txt", b"   "), ("a.pdf", b"not a pdf")]:
        with pytest.raises(rag.DocumentError):
            rag.extract_text(name, data)


def test_extract_real_pdf():
    from pypdf import PdfWriter
    import io
    w = PdfWriter(); w.add_blank_page(200, 200); buf = io.BytesIO(); w.write(buf)
    with pytest.raises(rag.DocumentError):               # blank page -> no text
        rag.extract_text("blank.pdf", buf.getvalue())


# ---- llm helpers
def test_trim_history_keeps_latest_within_budget():
    msgs = [{"role": "user", "content": "x" * 100} for _ in range(10)]
    kept = llm.trim_history(msgs, budget=350)
    assert 1 <= len(kept) <= 4 and kept[-1] is msgs[-1]
    huge = [{"role": "user", "content": "x" * 10_000}]
    assert llm.trim_history(huge, budget=10) == huge     # never drops the question


def test_system_prompt_includes_persona_style_and_sources():
    p = llm.build_system_prompt("Study Tutor", "Concise", [("a.pdf", "chunk text")])
    assert "tutor" in p.lower() and "short" in p.lower() and "[1] (from a.pdf)" in p


def test_lc_messages_roles():
    out = llm.to_lc_messages("sys", [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}])
    assert [type(m).__name__ for m in out] == ["SystemMessage", "HumanMessage", "AIMessage"]


@pytest.mark.parametrize("msg,expect", [
    ("Error code: 401 - invalid api key", "API key"),
    ("Error code: 429 rate limit exceeded", "Rate limit"),
    ("Connection error.", "internet"),
    ("model not found", "different model"),
    ("weird", "Something went wrong"),
])
def test_friendly_errors(msg, expect):
    assert expect in llm.friendly_error(Exception(msg))


def test_clean_reply_normalises_citations():
    assert llm.clean_reply("seven rounds【1】 and 【2】") == "seven rounds[1] and [2]"


# ---- images
@pytest.mark.parametrize("text", [
    "Generate an image of a cat", "draw a dragon", "/image sunset over the sea", "Please create a picture of a red car",
    "make me a logo for my coffee shop", "imagine a city on mars", "Can you generate a photo of a lighthouse?",
    "Show me a picture of the Eiffel Tower", "ekta cat er chobi banao", "amar jonno ekta chobi anko"])
def test_image_requests_detected(text):
    assert images.is_image_request(text)


@pytest.mark.parametrize("text", [
    "Explain how to create an image in Photoshop", "create an image classification model in python", "What is an image?",
    "Write a SQL query to find the second highest salary", "how do I draw a graph in matplotlib?", "generate a report",
    "tell me about paintings by Monet", "I like this picture", "what is image processing", "photo diya ki hobe"])
def test_normal_questions_not_images(text):
    assert not images.is_image_request(text)


def test_strip_command_and_enhancer_fallback():
    assert images.strip_command("/image  a red fox ") == "a red fox"

    class Broken:
        def invoke(self, *_):
            raise RuntimeError("down")
    assert images.enhance_prompt(Broken(), "/image a red fox") == "a red fox"

    class Good:
        def invoke(self, msgs):
            return type("R", (), {"content": ' "A red fox in snow, golden hour" '})()
    assert images.enhance_prompt(Good(), "draw a fox") == "A red fox in snow, golden hour"


def test_fetch_image_fallback_and_errors(monkeypatch):
    import urllib.error
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 2000
    seen = []

    class Resp:
        def __init__(self, data): self.data = data
        def read(self): return self.data
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def fake_open(req, timeout=0):
        seen.append(req.full_url)
        if "model=flux" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 502, "bad gateway", {}, None)
        return Resp(png)
    monkeypatch.setattr(images.urllib.request, "urlopen", fake_open)
    data, ext = images.fetch_image("a cat", "Landscape", seed=1)
    assert ext == "png" and data == png and len(seen) == 2 and "width=1024" in seen[0]

    def offline(req, timeout=0):
        raise urllib.error.URLError("no internet")
    monkeypatch.setattr(images.urllib.request, "urlopen", offline)
    with pytest.raises(images.ImageError, match="internet"):
        images.fetch_image("a cat")


def test_image_files_saved_loaded_and_removed_with_chat():
    name = images.save_image(b"\xff\xd8\xff" + b"0" * 1500, "jpg")
    assert images.load_image(name)[:3] == b"\xff\xd8\xff"
    assert images.load_image("../../etc/passwd") is None
    c = storage.new_conversation()
    c["messages"] = [{"role": "assistant", "content": "x", "image": name, "image_prompt": "p"}]
    storage.save(c)
    storage.delete(c["id"])
    assert images.load_image(name) is None


def test_image_prompt_reaches_model_history():
    out = llm.to_lc_messages("sys", [{"role": "assistant", "content": "Here is your image.", "image_prompt": "red fox"}])
    assert "red fox" in out[1].content


# ---- voice
def test_speech_text_cleans_markdown():
    t = voice.speech_text("## Title\n\n1. **Bold** point [1]\n```py\nx=1\n```\nSee [docs](http://a.b) now")
    assert t == "Title Bold point (code omitted) See docs now"
    assert len(voice.speech_text("word " * 2000)) <= voice.MAX_SPOKEN_CHARS + 2


def test_player_html_is_safe_and_flags_autoplay():
    html_ = voice.player_html("</script><b>hi</b>", "id1", True)
    assert "</script><b>" not in html_ and '"autoplay": true' in html_


class _Verbose:
    def __init__(self, text, language): self.text, self.language = text, language


def _fake_groq(monkeypatch, script):
    """script(kwargs) -> response; records every call in the returned list."""
    calls = []

    class Client:
        def __init__(self, **kw):
            def create(**k):
                calls.append(k)
                return script(k)
            self.audio = type("A", (), {"transcriptions": type("T", (), {"create": staticmethod(create)})()})()
    import groq
    monkeypatch.setattr(groq, "Groq", Client)
    return calls


def test_transcribe_rejects_empty_audio():
    with pytest.raises(voice.VoiceError):
        voice.transcribe("k", b"")


def test_one_language_is_forced(monkeypatch):
    calls = _fake_groq(monkeypatch, lambda k: "  আজকে   রাবো  ")
    r = voice.transcribe("k", b"x" * 5000, languages=["Bangla"])
    assert calls[0]["language"] == "bn" and calls[0]["model"] == "whisper-large-v3" and len(calls) == 1
    assert (r.text, r.code, r.language, r.corrected) == ("আজকে রাবো", "bn", "Bangla", False)


def test_hindi_guess_is_corrected_to_bangla_for_a_bangla_speaker(monkeypatch):
    def script(k):
        if k.get("language") == "bn":
            return "বাংলা লেখা"
        return _Verbose("हिंदी पाठ", "Hindi")                     # Whisper's wrong guess
    calls = _fake_groq(monkeypatch, script)
    r = voice.transcribe("k", b"x" * 5000, languages=["Bangla", "English"])
    assert [c.get("language") for c in calls] == [None, "bn"]
    assert (r.text, r.code, r.corrected) == ("বাংলা লেখা", "bn", True)


def test_other_languages_are_left_alone(monkeypatch):
    calls = _fake_groq(monkeypatch, lambda k: _Verbose("Estudio informática", "Spanish"))
    r = voice.transcribe("k", b"x" * 5000, languages=["Bangla", "English"])
    assert len(calls) == 1 and (r.code, r.corrected) == ("es", False)
    calls = _fake_groq(monkeypatch, lambda k: _Verbose("मैं ठीक हूँ", "Hindi"))
    r = voice.transcribe("k", b"x" * 5000, languages=["Hindi", "Bangla"])   # Hindi speaker: no correction
    assert len(calls) == 1 and r.code == "hi" and not r.corrected


def test_no_languages_means_pure_autodetect(monkeypatch):
    calls = _fake_groq(monkeypatch, lambda k: _Verbose("hello", "English"))
    assert voice.transcribe("k", b"x" * 5000, languages=[]).code == "en" and len(calls) == 1


def test_falls_back_to_turbo_model_when_big_model_fails(monkeypatch):
    def script(k):
        if k["model"] == "whisper-large-v3":
            raise RuntimeError("rate limit")
        return "ok text"
    calls = _fake_groq(monkeypatch, script)
    assert voice.transcribe("k", b"x" * 5000, languages=["English"]).text == "ok text"
    assert [c["model"] for c in calls] == ["whisper-large-v3", "whisper-large-v3-turbo"]


def test_bad_key_is_not_retried(monkeypatch):
    def script(k):
        raise RuntimeError("Error code: 401 invalid api key")
    calls = _fake_groq(monkeypatch, script)
    with pytest.raises(RuntimeError):
        voice.transcribe("k", b"x" * 5000, languages=["English"])
    assert len(calls) == 1


def test_whisper_names_and_language_choice():
    assert voice.code_from_whisper("Bengali") == "bn" and voice.code_from_whisper("Nepali (macrolanguage)") == "ne"
    assert voice.pick_language("hi", ["bn", "en"]) == "bn"
    assert voice.pick_language("hi", ["hi", "bn"]) is None and voice.pick_language("es", ["bn"]) is None
    assert voice.pick_language("ur", ["bn"]) == "bn" and voice.pick_language("hi", ["en"]) is None


@pytest.mark.parametrize("text,code", [
    ("আমি ভালো আছি, ধন্যবাদ।", "bn"), ("Hello, how are you today?", "en"), ("Estoy estudiando informática en la universidad.", "es"),
    ("मैं ठीक हूँ और आप कैसे हैं", "hi"), ("میں ٹھیک ہوں اور آپ کیسے ہیں", "ur"), ("أنا أدرس علوم الحاسوب", "ar"),
    ("我在大学学习计算机科学", "zh"), ("நான் கல்லூரியில் படிக்கிறேன்", "ta"), ("12345 !!!", "en")])
def test_reply_language_detection(text, code):
    assert voice.detect_lang(text) == code


def test_player_gets_language_and_theme():
    h = voice.player_html("আমি ভালো", "id", False, lang="bn", dark=True)
    assert '"lang": "bn"' in h and "#1C1D36" in h and "translate_tts" in h


# ---- settings, attachments, search, theme
def test_settings_roundtrip_and_bad_values_ignored():
    from chatbot import settings
    p = settings.load(); assert p["dark"] is False and p["speak_langs"] == ["English", "Bangla"]
    p["dark"] = True; p["speak_langs"] = ["Hindi"]; settings.save(p)
    q = settings.load(); assert q["dark"] is True and q["speak_langs"] == ["Hindi"]
    (storage.data_dir() / "settings.json").write_text('{"dark": "yes", "web_mode": 5, "junk": 1}', encoding="utf-8")
    r = settings.load(); assert r["dark"] is False and r["web_mode"].startswith("Auto") and "junk" not in r
    (storage.data_dir() / "settings.json").write_text("{broken", encoding="utf-8")
    assert settings.load()["dark"] is False


def test_picture_formats_are_converted_and_bad_files_rejected():
    import io
    from PIL import Image
    from chatbot import attachments
    for fmt, mode in [("PNG", "RGBA"), ("JPEG", "RGB"), ("WEBP", "RGB"), ("GIF", "P"), ("BMP", "RGB")]:
        buf = io.BytesIO(); Image.new(mode, (3000, 1000)).save(buf, fmt)
        out = Image.open(io.BytesIO(attachments.prepare_image(buf.getvalue())))
        assert out.format == "JPEG" and max(out.size) == 1280
    with pytest.raises(attachments.AttachmentError):
        attachments.prepare_image(b"not a picture")
    assert attachments.is_image("Photo.JPG") and not attachments.is_image("notes.pdf")
    assert {"png", "jpg", "jpeg", "webp", "pdf", "docx"} <= set(attachments.FILE_TYPES)


def test_pictures_reach_the_model_only_for_recent_messages():
    import io
    from PIL import Image
    from chatbot import attachments
    buf = io.BytesIO(); Image.new("RGB", (50, 50), (200, 0, 0)).save(buf, "PNG")
    name = attachments.save_picture(buf.getvalue())
    msgs = [{"role": "user", "content": "what is this?", "images": [name]}, {"role": "assistant", "content": "a red square"},
            {"role": "user", "content": "and its colour?"}]
    lc = llm.to_lc_messages("sys", msgs)
    assert llm.has_pictures(lc) and lc[1].content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert not llm.has_pictures(llm.to_lc_messages("sys", [{"role": "user", "content": "hi"}]))


def test_docx_csv_and_code_files_are_readable():
    import io, docx
    d = docx.Document(); d.add_paragraph("Semaphores synchronise processes.")
    buf = io.BytesIO(); d.save(buf)
    assert "Semaphores" in rag.extract_text("n.docx", buf.getvalue())
    assert rag.extract_text("t.csv", b"a,b\n1,2") == "a,b\n1,2" and "def f" in rag.extract_text("x.py", b"def f(): pass")
    with pytest.raises(rag.DocumentError):
        rag.extract_text("x.exe", b"MZ")


def test_web_search_falls_through_backends_and_never_raises(monkeypatch):
    from chatbot import search
    import ddgs
    tried = []

    class FakeDDGS:
        def __init__(self, **kw): pass
        def text(self, q, max_results=5, backend="auto"):
            tried.append(backend)
            if backend in ("yahoo", "google"):
                raise RuntimeError("No results found.")
            return [{"title": "T", "href": "http://x.test", "body": "snippet"}]
    monkeypatch.setattr(ddgs, "DDGS", FakeDDGS)
    out = search.web_search("python release")
    assert out == [{"title": "T", "url": "http://x.test", "snippet": "snippet"}] and tried[:2] == ["yahoo", "google"] and "auto" in tried

    class Dead(FakeDDGS):
        def text(self, *a, **k): raise RuntimeError("blocked")
    monkeypatch.setattr(ddgs, "DDGS", Dead)
    monkeypatch.setattr(search, "_wikipedia", lambda q, k: [])
    monkeypatch.setattr(search.time, "sleep", lambda s: None)
    assert search.web_search("anything") == [] and search.web_search("   ") == []


def test_followup_suggestions_are_parsed_and_failures_ignored():
    class M:
        def invoke(self, _): return type("R", (), {"content": "1. What is a queue?\n- How does it differ?\n\"Show an example\"\nx"})()
    assert llm.suggest_followups(M(), "q", "a") == ["What is a queue?", "How does it differ?", "Show an example"]

    class Boom:
        def invoke(self, _): raise RuntimeError("down")
    assert llm.suggest_followups(Boom(), "q", "a") == []


def test_system_prompt_language_instructions_and_web():
    p = llm.build_system_prompt("Study Tutor", "Concise", None, "I am a CST student", "Bangla",
                                [{"title": "T", "url": "http://x", "snippet": "s"}])
    assert "reply in Bangla" in p and "CST student" in p and "[W1] T" in p and "same language" in p


def test_rename_keeps_order_and_title_is_trimmed():
    a = storage.new_conversation(); a["messages"] = [{"role": "user", "content": "a"}]; a["title"] = "old"; storage.save(a)
    b = storage.new_conversation(); b["messages"] = [{"role": "user", "content": "b"}]; b["title"] = "newer"; storage.save(b)
    assert [c["title"] for c in storage.list_conversations()] == ["newer", "old"]
    assert storage.rename(a["id"], "  My   renamed chat ")
    assert [c["title"] for c in storage.list_conversations()] == ["newer", "My renamed chat"]
    assert not storage.rename(a["id"], "   ") and not storage.rename("missing", "x")


def test_both_palettes_are_complete_and_different():
    from chatbot import theme
    assert set(theme.LIGHT) == set(theme.DARK)
    light, dark = theme.css(False), theme.css(True)
    assert "__" not in light + dark and "color-scheme:dark" in dark and "color-scheme:light" in light
    assert theme.DARK["bg"] in dark and theme.LIGHT["bg"] in light and theme.DARK["bg"] not in light


def test_pinned_chats_come_first_and_pinning_keeps_time():
    from chatbot import storage
    a, b = storage.new_conversation(), storage.new_conversation()
    a["messages"] = [{"role": "user", "content": "old"}]; a["title"] = "old"; storage.save(a)
    b["messages"] = [{"role": "user", "content": "new"}]; b["title"] = "new"; storage.save(b)
    assert [c["title"] for c in storage.list_conversations()] == ["new", "old"]
    before = storage.load(a["id"])["updated"]
    assert storage.set_pinned(a["id"], True) and not storage.set_pinned("missing", True)
    ls = storage.list_conversations()
    assert [c["title"] for c in ls] == ["old", "new"] and ls[0]["pinned"] and storage.load(a["id"])["updated"] == before
    storage.set_pinned(a["id"], False)
    assert [c["title"] for c in storage.list_conversations()] == ["new", "old"]


def test_results_about_the_exact_name_are_ranked_first_and_images_never_raise(monkeypatch):
    from chatbot import search
    import ddgs
    rows = [{"title": "Chittagong Polytechnic Institute", "url": "https://a.test", "snippet": "Chattogram"},
            {"title": "Compact Polytechnic Institute, Feni", "url": "https://b.test", "snippet": "Feni Sadar address"}]
    ranked = search._rank([{"title": r["title"], "url": r["url"], "snippet": r["snippet"]} for r in rows],
                          "Compact Polytechnic Institute Feni address")
    assert ranked[0]["url"] == "https://b.test"

    class Dead:
        def __init__(self, **kw): pass
        def images(self, *a, **k): raise RuntimeError("blocked")
    monkeypatch.setattr(ddgs, "DDGS", Dead)
    assert search.image_search("anything") == []
    assert search._relevant("Compact Polytechnic Institute Feni building", "Compact Polytechnic Institute location")
    assert not search._relevant("Actor in a green movie poster", "Compact Polytechnic Institute location")
    page = {"title": "Compact Polytechnic Institute", "snippet": "", "url": "https://cpifeni.edu.bd", "image": "https://cpifeni.edu.bd/a.jpg"}
    junk = {"title": "Weather", "snippet": "", "url": "https://w.test", "image": "https://w.test/x.jpg"}
    assert [p["thumb"] for p in search.pictures([junk, page], "Compact Polytechnic Institute location")][0] == page["image"]


def test_failed_search_tells_the_model_not_to_guess():
    from chatbot import llm
    p = llm.build_system_prompt("General Assistant", "Balanced", web_failed=True)
    assert "CANNOT verify" in p and "Never guess a location" in p


def test_summarize_this_document_always_sees_the_document():
    from chatbot import rag
    docs = {"notes.txt": [f"chunk number {i} about paging and semaphores" for i in range(12)]}
    got = rag.retrieve("Summarize the key points of this document", docs)
    assert len(got) == 8 and got[0][1].startswith("chunk number 0") and got == sorted(got, key=lambda e: int(e[1].split()[2]))
    assert rag.retrieve("anything at all here", {}) == []


def test_plain_english_search_needs_no_rewrite_but_banglish_does():
    f = lambda *m: llm.simple_query([{"role": "user", "content": x} for x in m])
    assert f("Who is the current Prime Minister of Japan?") == "Who is the current Prime Minister of Japan"
    assert f("Tell me about Feni") == "Feni"
    assert f("Compact Polytechnic Institute khota obosthito ?") is None
    assert f("বাংলাদেশের রাজধানী কোথায়?") is None
    assert f("tell me about Feni", "what is its population?") is None          # leans on the earlier message


def test_search_is_cached_and_engines_asked_together(monkeypatch):
    import time as _t
    from chatbot import search
    calls = []

    def fake(q, k, backend):
        calls.append(backend)
        if backend == "yahoo":
            _t.sleep(2)                       # a slow engine must not hold the answer back
            return []
        return [{"title": "T", "url": "https://x.org", "snippet": "s"}] if backend == "google" else []
    monkeypatch.setattr(search, "_engine_rows", fake)
    search._CACHE.clear()
    t0 = _t.time()
    r = search.web_search("unique cache test query", k=3)
    assert r and r[0]["url"] == "https://x.org" and _t.time() - t0 < 1.5
    n = len(calls)
    assert search.web_search("unique cache test query", k=3) and len(calls) == n    # second time: from the cache


def test_enrich_never_waits_for_a_slow_page(monkeypatch):
    import time as _t
    from chatbot import search

    def fake(url, *a, **k):
        if "slow" in url:
            _t.sleep(5)
        return ("text " * 80, "")
    monkeypatch.setattr(search, "page_info", fake)
    rows = [{"title": "a", "url": "https://slow.example/1", "snippet": ""}, {"title": "b", "url": "https://fast.example/2", "snippet": ""},
            {"title": "fb", "url": "https://www.facebook.com/x", "snippet": ""}]
    t0 = _t.time()
    out = search.enrich(rows, pages=2, deadline=1.0)
    assert _t.time() - t0 < 2 and "page" in out[1] and "page" not in out[0] and "page" not in out[2]


def test_generic_and_blocked_pictures_are_skipped():
    from chatbot import search
    assert not search._hotlinkable("https://s.w.org/images/home/wordpress-logo.png")
    assert not search._hotlinkable("https://scontent.xx.fbcdn.net/v/photo.jpg")
    assert search._hotlinkable("https://cpifeni.edu.bd/images/campus-building.jpg")
