"""Smart Chat Assistant - Streamlit + Groq (LangChain).

Run:  streamlit run final_chatbot.py
"""
import hashlib
import html
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from chatbot import attachments, imageedit, images, llm, rag, search, settings, storage, theme, voice
from chatbot.config import (MODELS, PERSONAS, QUICK_ACTIONS, STARTER_PROMPTS, STYLES, VOICE_MODES, WEB_MODES)

load_dotenv()
ICON = Path(__file__).parent / "assets" / "favicon.png"
st.set_page_config(page_title="Smart Chat Assistant", page_icon=str(ICON) if ICON.exists() else "✦", layout="wide")

AVATAR = ":material/auto_awesome:"
MISSING_KEY_MSG = "Add your free Groq API key in the sidebar to start chatting."
DESCRIBE_PROMPT = "Describe this picture in detail. If it contains any text, read it out."


# ---------------------------------------------------------------- state
def init_state():
    ss = st.session_state
    if "conv" not in ss:
        saved = storage.list_conversations()
        ss.conv = (storage.load(saved[0]["id"]) if saved else None) or storage.new_conversation()
    ss.setdefault("prefs", settings.load())
    ss.setdefault("gen_error", None)
    ss.setdefault("notices", [])          # [(kind, text)] shown once after a rerun
    ss.setdefault("api_key", os.getenv("GROQ_API_KEY", ""))
    ss.setdefault("renaming", None)       # id of the chat being renamed in the sidebar
    ss.setdefault("editing", None)        # index of the user message being edited
    ss.setdefault("speak_id", None)       # reply that should be read aloud once


def switch_to(conv: dict):
    st.session_state.conv = conv
    st.session_state.editing = None
    st.session_state.gen_error = None
    st.session_state.notices = []


def notify(kind: str, text: str):
    st.session_state.notices.append((kind, text))


def toggle_dark():
    prefs = st.session_state.prefs
    prefs["dark"] = not prefs["dark"]
    settings.save(prefs)


def attach_files(files) -> tuple[list[str], list[str]]:
    """Read uploaded files into the current chat. Returns (document names, picture file names)."""
    docs, pics = [], []
    for f in files or []:
        if attachments.is_image(f.name):
            if len(pics) >= attachments.MAX_IMAGES_PER_MESSAGE:
                notify("info", f"Only {attachments.MAX_IMAGES_PER_MESSAGE} pictures per message - skipped {f.name}.")
                continue
            try:
                pics.append(attachments.save_picture(f.getvalue()))
            except attachments.AttachmentError as e:
                notify("error", f"{f.name}: {e}")
            continue
        if f.name in conv["documents"]:
            notify("info", f"{f.name} is already attached.")
            continue
        try:
            conv["documents"][f.name] = rag.chunk_text(rag.extract_text(f.name, f.getvalue()))
            docs.append(f.name)
        except rag.DocumentError as e:
            notify("error", f"{f.name}: {e}")
    if docs and not conv["messages"]:
        conv["title"] = storage.make_title(f"Document: {docs[0]}")
    if docs:
        storage.save(conv)
    return docs, pics


@st.cache_data(ttl=3600, show_spinner=False)
def live_models(key: str) -> frozenset:
    return frozenset(llm.available_models(key)) if key else frozenset()


@st.cache_resource
def _cooldowns() -> dict:
    """model id -> time until which its free limit is considered used up (shared by all sessions)."""
    return {}


def _cooling(model_id: str) -> bool:
    return _cooldowns().get(model_id, 0) > time.time()


init_state()
prefs = st.session_state.prefs
dark = bool(prefs["dark"])
st.markdown(theme.css(dark), unsafe_allow_html=True)

conv = st.session_state.conv
_live = live_models(st.session_state.api_key.strip())
# only offer models Groq currently serves (falls back to the full list if the lookup fails)
AVAILABLE = {k: v for k, v in MODELS.items() if not _live or v in _live} or dict(MODELS)
messages = conv["messages"]

# a key supplied after the "missing key" error should not leave a stale error behind
if st.session_state.api_key.strip() and st.session_state.gen_error == MISSING_KEY_MSG:
    st.session_state.gen_error = None


def html_frame(markup: str, height: int):
    """A small script-enabled frame (hover toolbar, audio player). st.iframe replaces the deprecated components.html."""
    if hasattr(st, "iframe"):
        st.iframe(markup, height=height)
    else:                                          # older Streamlit
        import streamlit.components.v1 as components
        components.html(markup, height=height)


def helper_model_id() -> str:
    """Model for small side jobs (search query, image prompt): the first one whose limit is not used up."""
    ids = list(AVAILABLE.values())
    return next((m for m in ids if not _cooling(m)), ids[0])


def pick(options, value, default=0):
    return options.index(value) if value in options else default


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    top = st.columns([5, 2], vertical_alignment="center")
    top[0].markdown('<div class="brand"><span>✦</span> Smart Chat</div>', unsafe_allow_html=True)
    top[1].button("", key="theme_toggle", icon=":material/light_mode:" if dark else ":material/dark_mode:",
                  help="Switch to light mode" if dark else "Switch to dark mode", on_click=toggle_dark)

    if st.button("＋  New chat", key="new_chat", width="stretch"):
        switch_to(storage.new_conversation())
        st.rerun()

    saved = storage.list_conversations()

    def commit_rename(cid: str):
        title = st.session_state.get(f"rn_{cid}", "")
        if storage.rename(cid, title) and cid == conv["id"]:
            conv["title"] = storage.make_title(title, 60)
        st.session_state.renaming = None

    def chat_row(c: dict):
        is_cur = c["id"] == conv["id"]
        if st.session_state.renaming == c["id"]:
            row = st.columns([6, 1], vertical_alignment="center", gap="small")
            row[0].text_input("Chat name", value=c["title"], key=f"rn_{c['id']}", max_chars=60,
                              label_visibility="collapsed", on_change=commit_rename, args=(c["id"],))
            if row[1].button("", key=f"rn_cancel_{c['id']}", icon=":material/close:", type="tertiary", help="Cancel"):
                st.session_state.renaming = None
                st.rerun()
            return
        row = st.columns([8, 1, 1], vertical_alignment="center", gap="small")
        if row[0].button(c["title"], key=f"chat_{c['id']}", width="stretch",
                         type="primary" if is_cur else "secondary") and not is_cur:
            loaded = storage.load(c["id"])
            if loaded:
                switch_to(loaded)
                st.rerun()
        pin_key = f"pin_{'on' if c['pinned'] else 'off'}_{c['id']}"
        if row[1].button("", key=pin_key, icon=":material/push_pin:", type="tertiary",
                         help="Unpin chat" if c["pinned"] else "Pin chat"):
            storage.set_pinned(c["id"], not c["pinned"])
            st.rerun()
        with row[2].popover("", icon=":material/more_horiz:", help="More"):
            if st.button("Rename", key=f"ren_{c['id']}", icon=":material/edit:", width="stretch"):
                st.session_state.renaming = c["id"]
                st.rerun()
            if st.button("Unpin chat" if c["pinned"] else "Pin chat", key=f"mpin_{c['id']}",
                         icon=":material/keep_off:" if c["pinned"] else ":material/keep:", width="stretch"):
                storage.set_pinned(c["id"], not c["pinned"])
                st.rerun()
            st.markdown('<div class="pop-sep"></div>', unsafe_allow_html=True)
            if st.button("Delete", key=f"rm_{c['id']}", icon=":material/delete:", width="stretch"):
                storage.delete(c["id"])
                if c["id"] == conv["id"]:
                    switch_to(storage.new_conversation())
                st.rerun()

    needle = ""
    if len(saved) > 8:
        needle = st.text_input("Search chats", placeholder="Search chats", icon=":material/search:",
                               label_visibility="collapsed", key="side_search").strip().lower()
    shown = [c for c in saved if needle in c["title"].lower()] if needle else saved
    pinned = [c for c in shown if c["pinned"]]
    recent = [c for c in shown if not c["pinned"]][:40 if needle else 25]
    rows = len(pinned) + len(recent)
    with st.container(height=min(rows * 42 + 70, 330) if rows > 6 else "content", border=False):
        if pinned:
            st.markdown('<div class="side-label chats">Pinned</div>', unsafe_allow_html=True)
            for c in pinned:
                chat_row(c)
        if recent:
            st.markdown('<div class="side-label chats">Chats</div>', unsafe_allow_html=True)
            for c in recent:
                chat_row(c)
        if needle and not rows:
            st.caption("No chats match your search.")

    st.markdown('<div class="side-label">Settings</div>', unsafe_allow_html=True)
    with st.expander("Mode & model", icon=":material/tune:", expanded=False):
        persona = st.selectbox("Mode", list(PERSONAS), index=pick(list(PERSONAS), prefs["persona"]))
        style = st.radio("Answer style", list(STYLES), index=pick(list(STYLES), prefs["style"]), horizontal=True)
        model_label = st.selectbox("Model", list(AVAILABLE))
        temperature = st.slider("Creativity", 0.0, 1.0, 0.5, 0.1,
                                help="Low = focused and factual, high = more creative.")

    with st.expander("Voice & images", icon=":material/graphic_eq:", expanded=False):
        speak_langs = st.multiselect(
            "Languages I speak (voice input)", list(voice.LANGUAGES), default=prefs["speak_langs"],
            help="Pick ONE for the best accuracy. Pick several (e.g. Bangla + English) and the mic auto-detects "
                 "between them, so Bangla is not mistaken for Hindi. Leave empty to auto-detect any language.")
        voice_mode = st.selectbox("Spoken replies", VOICE_MODES, index=pick(VOICE_MODES, prefs["voice_mode"], 1),
                                  help="Replies are read aloud in the reply's language.")
        image_size = st.selectbox("Image shape", list(images.SIZES), index=pick(list(images.SIZES), prefs["image_size"]))

    with st.expander("Tools & personalization", icon=":material/auto_fix_high:", expanded=False):
        web_mode = st.selectbox("Web search", WEB_MODES, index=pick(WEB_MODES, prefs["web_mode"]),
                                help="Auto searches the web for factual or up-to-date questions (like ChatGPT) and shows "
                                     "its sources. Always = every question. Off = never. Free; best effort.")
        followups_on = st.toggle("Suggest follow-up questions", value=prefs["followups"])
        instructions = st.text_area("About you & how to answer", value=prefs["instructions"], height=110, max_chars=1200,
                                    placeholder="e.g. I'm a 6th-semester CST student. Explain with simple examples.")

    if not st.session_state.api_key.strip():
        with st.expander("API key (required)", icon=":material/key:", expanded=True):
            st.caption("Get a free key at console.groq.com. It stays in memory only.")
            entered = st.text_input("Groq API key", type="password", placeholder="gsk_…",
                                    label_visibility="collapsed")
            if entered.strip():
                st.session_state.api_key = entered.strip()
                st.rerun()
    else:
        st.markdown('<div class="key-ok">● API key connected</div>', unsafe_allow_html=True)

    if messages:
        st.markdown('<div class="side-label">This chat</div>', unsafe_allow_html=True)
        st.download_button("Download as Markdown", storage.to_markdown(conv),
                           file_name="chat.md", mime="text/markdown", width="stretch")
        st.download_button("Download as JSON", storage.to_json(conv),
                           file_name="chat.json", mime="application/json", width="stretch")

# remember settings between visits
_now = {"persona": persona, "style": style, "speak_langs": list(speak_langs), "voice_mode": voice_mode,
        "image_size": image_size, "web_mode": web_mode, "followups": followups_on, "instructions": instructions}
if any(prefs.get(k) != v for k, v in _now.items()):
    prefs.update(_now)
    settings.save(prefs)


# ---------------------------------------------------------------- main area
for kind, text in st.session_state.notices:
    {"error": st.error, "info": st.info, "success": st.success}[kind](text)
st.session_state.notices = []


def send_user_message(text: str):
    if not messages:
        conv["title"] = storage.make_title(text)
    messages.append({"role": "user", "content": text})
    st.session_state.gen_error = None
    storage.save(conv)
    st.rerun()


if conv["documents"]:
    with st.container(horizontal=True, gap="small"):
        for i, name in enumerate(list(conv["documents"])):
            if st.button(f"{name}  ✕", key=f"doc_{i}", icon=":material/description:",
                         help=f"Click to remove {name} from this chat"):
                del conv["documents"][name]
                storage.save(conv)
                st.rerun()

if not messages:
    docs_note = f" · {len(conv['documents'])} document(s) attached" if conv["documents"] else ""
    st.markdown(
        '<div class="hero"><div class="spark">✦</div>'
        f'<div class="hero-title">{theme.greeting()}, how can I help?</div>'
        f'<div class="hero-sub">{html.escape(persona)} · {html.escape(model_label)}{docs_note}</div></div>',
        unsafe_allow_html=True)
    if conv["documents"]:
        st.caption("Quick actions for your document")
        with st.container(horizontal=True, gap="small"):
            for i, (label, prompt) in enumerate(QUICK_ACTIONS.items()):
                if st.button(label, key=f"qa_{i}"):
                    send_user_message(prompt)
    cols = st.columns(2)
    for i, prompt in enumerate(STARTER_PROMPTS):
        if cols[i % 2].button(prompt, key=f"starter_{i}", width="stretch"):
            send_user_message(prompt)
    st.markdown('<div class="feature-row"><span>Pictures &amp; documents</span><span>Voice in any language</span>'
                '<span>Say “draw a…” for images</span><span>Web search</span></div>', unsafe_allow_html=True)


def apply_edit(idx: int, new_text: str):
    """Replace a sent message and drop everything after it, then the reply is generated again."""
    new_text = new_text.strip()
    if not new_text:
        return
    for dropped in messages[idx + 1:]:
        for name in ([dropped["image"]] if dropped.get("image") else []) + list(dropped.get("images", [])):
            images.delete_image(name)
    kept = dict(messages[idx], content=new_text)
    kept.pop("voice", None)
    kept.pop("voice_lang", None)
    messages[:] = messages[:idx] + [kept]
    if idx == 0 and not kept.get("images"):
        conv["title"] = storage.make_title(new_text)
    st.session_state.editing = None
    st.session_state.gen_error = None
    storage.save(conv)
    st.rerun()


def link_citations(text: str, web: list[dict]) -> str:
    """Turn the model's [W1] markers into small numbered links to the sources."""
    def repl(match):
        n = int(match.group(1))
        return f"[[{n}]]({web[n - 1]['url'].replace(')', '%29').replace(' ', '%20')})" if 1 <= n <= len(web) else ""
    return re.sub(r"\s?\[W(\d+)\]", lambda mo: " " + repl(mo) if repl(mo) else "", text) if web else text


def stream_with_citations(chunks, web: list[dict]) -> str:
    """Typing effect like st.write_stream, but [W1] markers already show as numbered links while streaming."""
    box, text = st.empty(), ""
    for piece in chunks:
        text += piece
        shown = re.sub(r"\s?\[W?\d*$", "", text) if web else text      # hide a half-typed marker such as "[W"
        box.markdown(link_citations(shown, web) + " ▌")
    box.markdown(link_citations(text, web))
    return text


def msg_id(m: dict) -> str:
    return conv["id"] + hashlib.md5(m["content"].encode()).hexdigest()[:8]


def should_speak(user_msg: dict) -> bool:
    return voice_mode == "Always" or (voice_mode == "When I use the mic" and bool(user_msg.get("voice")))


last_idx = len(messages) - 1
for idx, m in enumerate(messages):
    with st.chat_message(m["role"], avatar=AVATAR if m["role"] == "assistant" else None):
        if m["role"] == "user" and st.session_state.editing == idx:
            new_text = st.text_area("Edit message", value=m["content"], key=f"edit_text_{idx}",
                                    label_visibility="collapsed",
                                    height=min(240, max(68, 25 * (len(m["content"]) // 70 + m["content"].count("\n") + 1) + 16)))
            with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
                if st.button("Cancel", key=f"edit_cancel_{idx}"):
                    st.session_state.editing = None
                    st.rerun()
                if st.button("Send", key=f"edit_save_{idx}", type="primary", disabled=not new_text.strip()):
                    apply_edit(idx, new_text)
        else:
            st.markdown(m["content"])
        if m.get("voice"):
            st.caption(":material/mic: Voice message" + (f" · {m['voice_lang']}" if m.get("voice_lang") else ""))
        if m.get("images"):
            shown = [b for b in (images.load_image(n) for n in m["images"]) if b]
            if shown:
                st.image(shown, width=170)
        if m.get("image"):
            data = images.load_image(m["image"])
            if data:
                st.image(data)
                dl, info = st.columns([1, 3], vertical_alignment="center")
                dl.download_button("Download", data, file_name=f"image_{idx}.{m['image'].rsplit('.', 1)[-1]}",
                                   mime="image/png" if m["image"].endswith("png") else "image/jpeg",
                                   key=f"dl_{idx}", icon=":material/download:")
                info.caption("Edited locally · free" if m.get("local") else "Created with Pollinations.ai · free")
                with st.expander("Prompt used", icon=":material/edit_note:"):
                    st.caption(m.get("image_prompt", ""))
            else:
                st.caption("The image file is no longer available.")
        if m.get("note"):
            st.caption(f":material/visibility: {m['note']}")
        if (m["role"] == "user" and st.session_state.editing != idx
                and not (idx == last_idx and not st.session_state.gen_error)):
            with st.container(key=f"actions_{idx}"):
                html_frame(theme.message_actions_html(m["content"], idx, dark), 34)
            if st.button("Edit", key=f"editbtn_{idx}"):          # clicked by the hover toolbar (hidden by CSS)
                st.session_state.editing = idx
                st.rerun()
        if idx == last_idx and m["role"] == "assistant" and not m.get("image") and not st.session_state.gen_error:
            spoken = voice.speech_text(m["content"])
            if spoken:
                html_frame(voice.player_html(spoken, msg_id(m), st.session_state.speak_id == msg_id(m),
                                             lang=voice.detect_lang(spoken), dark=dark), 44)
        if m.get("attachments"):
            st.caption("  ·  ".join(f":material/description: {n}" for n in m["attachments"]))
        if m.get("web_images"):
            st.markdown('<div class="web-images">' + "".join(
                f'<a href="{html.escape(i["url"], quote=True)}" target="_blank" rel="noopener noreferrer" title="{html.escape(i["title"], quote=True)}">'
                f'<img src="{html.escape(i["thumb"], quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer"></a>'
                for i in m["web_images"]) + "</div>", unsafe_allow_html=True)
        if m.get("web_sources"):
            st.caption(f":material/public: Searched the web for “{m['web_query']}”" if m.get("web_query")
                       else ":material/public: Sources")
            with st.container(horizontal=True, gap="small", key=f"srcs_{idx}"):
                for i, s in enumerate(m["web_sources"], 1):
                    st.link_button(f"{i}  {search.domain(s['url'])}", s["url"], help=s["title"] or s["url"],
                                   icon=":material/open_in_new:")
        if m.get("web_note"):
            st.caption(f":material/public_off: {m['web_note']}")
        if m.get("sources"):
            with st.expander("Sources used", icon=":material/menu_book:"):
                for s in m["sources"]:
                    st.caption(s)


def generate_reply():
    """Answer the last (user) message, streaming the text into the chat."""
    key = st.session_state.api_key.strip()
    if not key:
        st.session_state.gen_error = MISSING_KEY_MSG
        return
    last = messages[-1]
    question = last["content"]
    excerpts = rag.retrieve(question, conv["documents"]) if conv["documents"] else []
    try:
        web, web_note, query, web_images = [], "", "", []
        do_search = web_mode == "Always" or (web_mode.startswith("Auto") and search.needs_search(
            question, bool(conv["documents"]), bool(last.get("images"))))
        if do_search:
            with st.spinner("Searching the web…"):
                helper = llm.build_model(helper_model_id(), 0.0, key, quick=True)
                query = llm.make_search_query(helper, messages)         # skipped for plain English questions
                with ThreadPoolExecutor(max_workers=1) as pool:          # pictures are looked up while the search runs
                    hits = pool.submit(search.image_search, query, 6)
                    web = search.web_search(query, k=6, extra_queries=(question,))
                    if web:
                        web = search.enrich(web, pages=3)
                    web_images = search.pictures(web, query, hits=hits.result()) if web else []
            if not web:
                web_note = "Web search returned nothing, so this answer could not be checked online."
        spoke_lang = next((m.get("voice_lang") for m in reversed(messages[-3:]) if m.get("voice_lang")), "")
        system = llm.build_system_prompt(persona, style, excerpts, instructions,
                                         spoke_lang if spoke_lang != "English" else "", web,
                                         web_failed=bool(do_search and not web))
        lc = llm.to_lc_messages(system, messages)
        model_id, note = AVAILABLE[model_label], ""
        if llm.has_pictures(lc):                  # the chosen text model cannot see pictures
            if _live and attachments.VISION_MODEL not in _live:
                raise RuntimeError("No available model can read pictures right now. Please try again later.")
            if model_id != attachments.VISION_MODEL:
                note = "Looked at your picture with Qwen 3.8 (vision model)"
            model_id = attachments.VISION_MODEL
        has_pics = llm.has_pictures(lc)
        order = [model_id] + ([] if has_pics else [m for m in AVAILABLE.values() if m != model_id])
        candidates = [m for m in order if not _cooling(m)] + [m for m in order if _cooling(m)]   # used-up ones last
        for n, cand in enumerate(candidates):
            model = llm.build_model(cand, temperature, key, quick=persona != "Coding Helper")   # low reasoning effort = words appear sooner
            try:
                with st.spinner("Thinking…"):  # outside the bubble: a failure must not leave an empty one
                    stream = llm.stream_reply(model, lc)
                    first = next(stream, None)  # surfaces auth/network errors before streaming starts
            except Exception as exc:
                if llm.is_transient(exc) and n < len(candidates) - 1:
                    if llm.is_rate_limit(exc):
                        _cooldowns()[cand] = time.time() + 120   # skip it for a while, try the next one quietly
                    continue
                raise
            if cand != model_id:
                label = next((k for k, v in AVAILABLE.items() if v == cand), cand)
                note = f"Answered by {label} because {model_label}'s free limit is used up for now"
            break
        if first is None:
            raise RuntimeError("The model returned an empty reply.")

        def chained():
            yield first
            yield from stream
        with st.chat_message("assistant", avatar=AVATAR):
            reply = stream_with_citations(chained(), web)
        entry = {"role": "assistant", "content": link_citations(llm.clean_reply(reply), web)}
        if excerpts:
            entry["sources"] = [f"[{i}] {n}: {c[:200]}…" for i, (n, c) in enumerate(excerpts, 1)]
        if web:
            entry["web_sources"] = [{"title": r["title"], "url": r["url"]} for r in web]
            entry["web_query"] = query
            if web_images:
                entry["web_images"] = web_images
        if web_note:
            entry["web_note"] = web_note
        if note:
            entry["note"] = note
        if followups_on and not re.search(r"\b(?:translate|translation|convert|rewrite|rephrase|paraphrase|proofread|correct|in english|to english)\b", question, re.I):
            entry["followups"] = llm.suggest_followups(llm.build_model(cand, 0.5, key, quick=True), question, entry["content"])
        messages.append(entry)
        st.session_state.speak_id = msg_id(entry) if should_speak(messages[-2]) else None
        storage.save(conv)
    except Exception as exc:  # network, auth, rate limit...
        st.session_state.gen_error = llm.friendly_error(exc)
        st.rerun()                             # redraw cleanly (drops any half-streamed text)
    else:
        st.rerun()


def _source_picture() -> bytes | None:
    """The picture being edited: attached to the last message, else the last picture in the chat."""
    last = messages[-1]
    for name in last.get("images", []):
        return images.load_image(name)
    for m in reversed(messages[:-1]):
        for name in ([m["image"]] if m.get("image") else []) + list(m.get("images", [])):
            return images.load_image(name)
    return None


def generate_edit_reply():
    """Change a picture: exact local edit when it is a simple one, otherwise an AI redraw."""
    request = messages[-1]["content"]
    key = st.session_state.api_key.strip()
    source = _source_picture()
    if source is None:
        st.session_state.gen_error = "I could not find the picture to edit. Please attach it again."
        st.rerun()
    try:
        spec = imageedit.detect_local(request)
        with st.chat_message("assistant", avatar=AVATAR):
            note = st.empty()
            if spec:
                with st.spinner("Editing your picture…"):
                    data, ext = imageedit.apply_local(source, spec), "jpg"
                prompt, text = f"Edited on this computer: {spec['label']}", f"Done: your picture, {spec['label']}."
                caption = "Edited on this computer. Your picture was not sent anywhere."
            else:
                if not key:
                    raise images.ImageError(MISSING_KEY_MSG)
                with st.spinner("Looking at your picture and redrawing it… usually 20–40 seconds"):
                    vision = llm.build_model(attachments.VISION_MODEL, 0.4, key)
                    prompt = llm.describe_for_redraw(vision, source, images.strip_command(request))
                    data, ext = images.fetch_image(
                        prompt, image_size,
                        on_wait=lambda s: note.info(f"The free image service allows one picture every 45 seconds "
                                                    f"on this network. Continuing in {s}s…"))
                text = "Here is a new version, redrawn by AI from your picture."
                caption = "Redrawn by AI, so it will look similar to the original but not identical."
            note.empty()
        name = images.save_image(data, ext)
        messages.append({"role": "assistant", "content": text, "image": name, "image_prompt": prompt, "note": caption,
                         "local": bool(spec)})
        st.session_state.speak_id = None
        storage.save(conv)
    except images.ImageError as exc:
        st.session_state.gen_error = str(exc)
        st.rerun()
    except Exception as exc:
        st.session_state.gen_error = llm.friendly_error(exc)
        st.rerun()
    else:
        st.rerun()


def generate_image_reply():
    """Turn the last user message into a picture (free Pollinations.ai service)."""
    request = messages[-1]["content"]
    key = st.session_state.api_key.strip()
    previous = next((m.get("image_prompt") for m in reversed(messages[-6:]) if m.get("image_prompt")), None)
    try:
        with st.chat_message("assistant", avatar=AVATAR):
            note = st.empty()
            with st.spinner("Painting your image… usually 5–20 seconds"):
                prompt = images.strip_command(request)
                if key:  # let the chat model write a richer prompt (optional step)
                    prompt = images.enhance_prompt(llm.build_model(helper_model_id(), 0.7, key), request, previous)
                data, ext = images.fetch_image(
                    prompt, image_size,
                    on_wait=lambda s: note.info(f"The free image service allows one picture every 45 seconds "
                                                f"on this network. Continuing in {s}s…"))
            note.empty()
        name = images.save_image(data, ext)
        messages.append({"role": "assistant", "content": "Here is your image.", "image": name,
                         "image_prompt": prompt})
        st.session_state.speak_id = None
        storage.save(conv)
    except images.ImageError as exc:
        st.session_state.gen_error = str(exc)
        st.rerun()
    except Exception as exc:
        st.session_state.gen_error = llm.friendly_error(exc)
        st.rerun()
    else:
        st.rerun()


if messages and messages[-1]["role"] == "user" and not st.session_state.gen_error:
    _last = messages[-1]["content"]
    has_pics = bool(messages[-1].get("images"))
    prev_was_image = len(messages) > 1 and bool(messages[-2].get("image"))
    wants_image = (images.is_image_request(_last) and (not has_pics or images._SLASH.match(_last))) or (
        prev_was_image and not has_pics and images.is_image_followup(_last))
    slash = bool(images._SLASH.match(_last))
    wants_edit = (has_pics and not slash and (imageedit.is_edit_request(_last) or images.is_image_request(_last))) or (
        prev_was_image and not has_pics and imageedit.detect_local(_last) is not None)
    if wants_edit:
        generate_edit_reply()
    elif wants_image:
        generate_image_reply()
    else:
        generate_reply()

if st.session_state.gen_error:
    with st.chat_message("assistant", avatar=AVATAR):
        st.error(st.session_state.gen_error)
        if st.button("Retry", icon=":material/refresh:"):
            st.session_state.gen_error = None
            st.rerun()
elif messages and messages[-1]["role"] == "assistant":
    if messages[-1].get("followups"):
        with st.container(horizontal=True, gap="small"):
            for i, q in enumerate(messages[-1]["followups"]):
                if st.button(q, key=f"fu_{i}", icon=":material/subdirectory_arrow_right:"):
                    send_user_message(q)
    if st.button("Regenerate answer", icon=":material/refresh:"):
        old = messages.pop()
        if old.get("image"):
            images.delete_image(old["image"])
        storage.save(conv)
        st.rerun()

submitted = st.chat_input("Message Smart Chat…", accept_file="multiple", file_type=attachments.FILE_TYPES,
                          accept_audio=True, audio_sample_rate=16000)
if submitted:
    text = (submitted.get("text") or "").strip()
    audio = submitted.get("audio")
    heard = None
    if audio is not None:
        if not st.session_state.api_key.strip():
            notify("error", MISSING_KEY_MSG)
        else:
            try:
                with st.spinner("Listening… transcribing your voice"):
                    heard = voice.transcribe(st.session_state.api_key.strip(), audio.getvalue(),
                                             languages=list(speak_langs))
                if heard.text:
                    text = f"{text} {heard.text}".strip()
                else:
                    heard = None
                    notify("info", "I couldn't hear any speech in that recording. Please try again.")
            except voice.VoiceError as e:
                notify("error", str(e))
            except Exception as e:
                notify("error", "Voice input failed. " + llm.friendly_error(e))
    docs_added, pics = attach_files(submitted.get("files"))
    if not text and pics:
        text = DESCRIBE_PROMPT                    # a picture on its own -> describe it
    if text:
        if not messages:
            conv["title"] = "Picture description" if text == DESCRIBE_PROMPT else storage.make_title(text)
        entry = {"role": "user", "content": text}
        if docs_added:
            entry["attachments"] = docs_added
        if pics:
            entry["images"] = pics
        if heard:
            entry["voice"] = True
            if heard.language:
                entry["voice_lang"] = heard.language
        messages.append(entry)
        st.session_state.gen_error = None
        storage.save(conv)
    elif docs_added:
        notify("success", f"Attached {', '.join(docs_added)}. Now ask a question about it, or use a quick action.")
    st.rerun()
