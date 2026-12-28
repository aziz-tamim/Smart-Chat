"""Voice: multilingual speech-to-text (Groq Whisper, free tier) and text-to-speech
(browser voices, with an online fallback for languages the browser has no voice for)."""
import json
import re
from typing import NamedTuple

PRIMARY_MODEL = "whisper-large-v3"            # far better than -turbo on Bangla & other low-resource languages
FALLBACK_MODEL = "whisper-large-v3-turbo"
MAX_SPOKEN_CHARS = 2500

# name shown in the UI -> Whisper / BCP-47 language code
LANGUAGES = {
    "English": "en", "Bangla": "bn", "Hindi": "hi", "Urdu": "ur", "Arabic": "ar", "Nepali": "ne",
    "Tamil": "ta", "Telugu": "te", "Marathi": "mr", "Gujarati": "gu", "Punjabi": "pa", "Kannada": "kn",
    "Malayalam": "ml", "Spanish": "es", "French": "fr", "German": "de", "Portuguese": "pt", "Italian": "it",
    "Russian": "ru", "Ukrainian": "uk", "Turkish": "tr", "Indonesian": "id", "Vietnamese": "vi", "Thai": "th",
    "Chinese": "zh", "Japanese": "ja", "Korean": "ko", "Persian": "fa", "Dutch": "nl", "Polish": "pl",
    "Swahili": "sw", "Filipino": "tl",
}
CODE_TO_NAME = {v: k for k, v in LANGUAGES.items()}
# Whisper reports the language as an English word, e.g. "Bengali" or "Nepali (macrolanguage)"
_WHISPER_NAMES = {"bengali": "bn", "bangla": "bn", "tagalog": "tl", "filipino": "tl", "farsi": "fa",
                  **{n.lower(): c for n, c in LANGUAGES.items()}}
# Languages Whisper often mixes up with one another. If it lands on one of these but you speak a
# look-alike from the same group (and not the one it picked), we trust *your* language.
CONFUSABLE_GROUPS = [{"hi", "ur", "bn", "ne", "mr", "pa", "gu"}, {"ar", "fa"}, {"ru", "uk"}, {"id"}]


class VoiceError(Exception):
    """User-friendly voice failure."""


class Transcript(NamedTuple):
    text: str
    code: str          # e.g. "bn" ("" if unknown)
    language: str      # e.g. "Bangla"
    corrected: bool    # True when we re-read the audio in one of your languages


def code_from_whisper(name: str) -> str:
    n = (name or "").strip().lower()
    if n in _WHISPER_NAMES:
        return _WHISPER_NAMES[n]
    if len(n) == 2:
        return n
    base = n.split(" (")[0]
    return _WHISPER_NAMES.get(base, "")


def pick_language(detected: str, spoken: list[str]) -> str | None:
    """Which of *my* languages should the audio be re-read in? None = keep Whisper's choice."""
    if not detected or not spoken or detected in spoken:
        return None
    for group in CONFUSABLE_GROUPS:
        if detected in group:
            mine = [c for c in spoken if c in group]
            return mine[0] if mine else None
    return None


def _call(client, model, audio, filename, language=None, verbose=False):
    kw = {"file": (filename, audio), "model": model, "temperature": 0}
    if language:
        kw["language"] = language
    kw["response_format"] = "verbose_json" if verbose else "text"
    return client.audio.transcriptions.create(**kw)


def transcribe(api_key: str, audio_bytes: bytes, filename: str = "voice.wav",
               languages: list[str] | None = None) -> Transcript:
    """languages = names from LANGUAGES that the user speaks.
    1 language -> forced (most accurate) · several -> auto-detect + correction · none -> pure auto-detect."""
    if not audio_bytes or len(audio_bytes) < 2000:
        raise VoiceError("The recording was empty. Hold the mic a little longer and try again.")
    from groq import Groq
    client = Groq(api_key=api_key, timeout=60, max_retries=1)
    spoken = [LANGUAGES[n] for n in (languages or []) if n in LANGUAGES]

    def run(language=None, verbose=False):
        try:
            return _call(client, PRIMARY_MODEL, audio_bytes, filename, language, verbose)
        except Exception as e:                           # e.g. rate limit on the big model -> try the small one
            if any(w in str(e).lower() for w in ("401", "invalid api key", "authentication")):
                raise
            return _call(client, FALLBACK_MODEL, audio_bytes, filename, language, verbose)

    def clean(t):
        return " ".join((t if isinstance(t, str) else getattr(t, "text", "")).split())

    if len(spoken) == 1:
        text = clean(run(spoken[0]))
        return Transcript(text, spoken[0], CODE_TO_NAME.get(spoken[0], ""), False)

    first = run(verbose=True)
    text, detected = clean(first), code_from_whisper(getattr(first, "language", ""))
    redo = pick_language(detected, spoken)
    if redo:
        text, detected = clean(run(redo)), redo
        return Transcript(text, detected, CODE_TO_NAME.get(detected, ""), True)
    return Transcript(text, detected, CODE_TO_NAME.get(detected, ""), False)


# ----------------------------------------------------------------- text for speaking
def speech_text(markdown: str) -> str:
    """Turn a markdown answer into something pleasant to hear."""
    t = re.sub(r"```.*?```", " (code omitted) ", markdown, flags=re.S)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\((?:[^)]*)\)", r"\1", t)          # [text](url) -> text
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"\[(?:W)?\d+\]", "", t)                          # citations [1] / [W1]
    t = re.sub(r"^\s*\|?[\s:|-]{3,}\|?\s*$", "", t, flags=re.M)  # table separators
    t = t.replace("|", ", ")
    t = re.sub(r"(?:\s*,){2,}", ",", t)
    t = re.sub(r"^\s*,\s*", "", t, flags=re.M)
    t = re.sub(r"^\s{0,3}#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", t, flags=re.M)
    t = re.sub(r"[*_~>#]+", "", t)
    t = " ".join(t.split())
    t = re.sub(r"\s+,", ",", t).strip(" ,")
    if len(t) > MAX_SPOKEN_CHARS:
        t = t[:MAX_SPOKEN_CHARS].rsplit(" ", 1)[0] + "…"
    return t


_SCRIPTS = [  # (regex, language code) - non-Latin scripts identify the language (almost) on their own
    (r"[ঀ-৿]", "bn"), (r"[஀-௿]", "ta"), (r"[ఀ-౿]", "te"),
    (r"[઀-૿]", "gu"), (r"[਀-੿]", "pa"), (r"[ಀ-೿]", "kn"),
    (r"[ഀ-ൿ]", "ml"), (r"[฀-๿]", "th"), (r"[가-힯]", "ko"),
    (r"[぀-ヿ]", "ja"), (r"[一-鿿]", "zh"), (r"[֐-׿]", "he"),
    (r"[Ͱ-Ͽ]", "el"), (r"[඀-෿]", "si"),
]
_LATIN_OK = {"en", "es", "fr", "de", "pt", "it", "nl", "pl", "tr", "id", "vi", "sw", "tl"}


def detect_lang(text: str) -> str:
    """Best-guess language code of a reply (used to pick the spoken voice). Defaults to 'en'."""
    sample = text[:1500]
    letters = [c for c in sample if c.isalpha()]
    if not letters:
        return "en"
    for rx, code in _SCRIPTS:
        if len(re.findall(rx, sample)) > len(letters) * 0.3:
            return code
    try:
        from langdetect import DetectorFactory, detect_langs
        DetectorFactory.seed = 0
        probs = {str(p.lang).split("-")[0]: p.prob for p in detect_langs(sample)}
    except Exception:
        return "en"
    if len(re.findall(r"[ऀ-ॿ]", sample)) > len(letters) * 0.3:       # Devanagari
        return max((c for c in ("hi", "mr", "ne") if c in probs), key=probs.get, default="hi")
    if len(re.findall(r"[؀-ۿ]", sample)) > len(letters) * 0.3:       # Arabic script
        return max((c for c in ("ar", "ur", "fa") if c in probs), key=probs.get, default="ar")
    if len(re.findall(r"[Ѐ-ӿ]", sample)) > len(letters) * 0.3:       # Cyrillic
        return max((c for c in ("ru", "uk", "bg") if c in probs), key=probs.get, default="ru")
    best = max(((c, p) for c, p in probs.items() if c in _LATIN_OK), key=lambda x: x[1], default=("en", 0))
    return best[0] if best[1] >= 0.8 else "en"


# ----------------------------------------------------------------- the spoken-reply player
def player_html(text: str, msg_id: str, autoplay: bool, lang: str = "en", dark: bool = False) -> str:
    """Self-contained 'Listen' button (runs in a Streamlit component iframe).
    Uses a matching browser voice when there is one, otherwise Google's online voice for that language."""
    payload = json.dumps({"text": text, "id": msg_id, "autoplay": autoplay, "lang": lang}).replace("</", "<\\/")
    c = dict(bg="#1C1D36", fg="#E9EAF6", bd="#33355A", ac="#8F88FF", on="#2A2B58", mu="#A0A2C0") if dark else \
        dict(bg="#FFFFFF", fg="#1E1F33", bd="#E2E2EF", ac="#4F46E5", on="#ECEBFD", mu="#6C6E88")
    css = ("html,body{margin:0;background:transparent;font-family:'Segoe UI',system-ui,sans-serif}"
           f"button{{display:inline-flex;align-items:center;gap:7px;cursor:pointer;border:1px solid {c['bd']};background:{c['bg']};"
           f"color:{c['fg']};border-radius:999px;padding:6px 14px 6px 10px;font-size:13.5px;transition:all .15s}}"
           f"button:hover{{border-color:{c['ac']};color:{c['ac']}}}"
           f"button.on{{background:{c['on']};border-color:{c['ac']};color:{c['ac']}}}"
           "svg{width:17px;height:17px;fill:currentColor}"
           f".na{{color:{c['mu']};font-size:13px}}")
    return ('<meta name="referrer" content="no-referrer"><style>' + css + "</style>" + """
<button id="b" type="button" aria-label="Listen to this reply">
  <svg viewBox="0 0 24 24"><path d="M3 10v4h4l5 5V5L7 10H3zm13.5 2a4.5 4.5 0 0 0-2.5-4.03v8.05A4.5 4.5 0 0 0 16.5 12zM14 3.23v2.06a7 7 0 0 1 0 13.42v2.06a9 9 0 0 0 0-17.54z"/></svg>
  <span id="t">Listen</span>
</button>
<script>
const D = """ + payload + """;
const synth = window.speechSynthesis, b = document.getElementById('b'), t = document.getElementById('t');
let playing = false, audio = null, token = 0;
const set = on => { playing = on; b.classList.toggle('on', on); t.textContent = on ? 'Stop' : 'Listen'; };
const chunks = (s, max) => (s.match(/[^.!?\\u0964\\u3002\\uff01\\uff1f\\n]+[.!?\\u0964\\u3002\\uff01\\uff1f]*\\s*/g) || [s]).reduce((a, p) => {
  while (p.length > max) { a.push(p.slice(0, max)); p = p.slice(max); }
  const l = a[a.length - 1]; if (l && (l + p).length < max) a[a.length - 1] = l + p; else a.push(p); return a; }, []);
const voiceFor = lang => { const v = synth ? synth.getVoices() : [];
  const m = v.filter(x => x.lang.toLowerCase().replace('_', '-').startsWith(lang.toLowerCase()));
  return m.find(x => /natural|online|google/i.test(x.name)) || m[0] || null; };

function stop() { token++; if (synth) synth.cancel(); if (audio) { audio.pause(); audio = null; } set(false); }

function speakBrowser(v) {
  synth.cancel(); const parts = chunks(D.text, 200).filter(p => p.trim()); if (!parts.length) return;
  set(true);
  parts.forEach((p, i) => { const u = new SpeechSynthesisUtterance(p.trim()); u.voice = v; u.lang = v.lang; u.rate = 1.0;
    if (i === parts.length - 1) u.onend = u.onerror = () => set(false); synth.speak(u); });
}
function speakOnline() {     // no browser voice for this language -> Google's online voice (free, unofficial)
  const parts = chunks(D.text, 180).filter(p => p.trim()); if (!parts.length) return; const my = ++token; set(true);
  let i = 0;
  const next = () => { if (my !== token) return; if (i >= parts.length) { set(false); return; }
    audio = new Audio('https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=' + encodeURIComponent(D.lang) +
                      '&q=' + encodeURIComponent(parts[i++].trim()));
    audio.onended = next; audio.onerror = () => { if (my === token) { set(false); t.textContent = 'Voice unavailable'; setTimeout(() => set(false), 2500); } };
    audio.play().catch(() => { if (my === token) set(false); }); };
  next();
}
function speak() {
  const v = voiceFor(D.lang);
  if (v) speakBrowser(v); else if (D.lang === 'en' && synth && synth.getVoices().length) speakBrowser(synth.getVoices()[0]); else speakOnline();
}
b.onclick = () => (playing ? stop() : speak());
if (!synth && D.lang === 'en') { b.outerHTML = '<span class="na">Voice playback is not supported in this browser.</span>'; }
else if (D.autoplay) {
  let done = false; try { done = localStorage.getItem('spoken:' + D.id) === '1'; } catch (e) {}
  if (!done) { try { localStorage.setItem('spoken:' + D.id, '1'); } catch (e) {}
    let fired = false; const go = () => { if (!fired) { fired = true; speak(); } };
    if (!synth || synth.getVoices().length) go(); else { synth.onvoiceschanged = go; setTimeout(go, 800); } }
}
</script>""")
