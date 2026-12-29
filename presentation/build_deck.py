"""Builds the presentation: HTML deck (+ PNG per slide, PDF, PPTX with the Bangla script as notes) and the script document.
Run:  python presentation/build_deck.py          (from the project folder)"""
import base64
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image  # noqa: E402

from content import NOTES  # noqa: E402

HERE = Path(__file__).resolve().parent
SHOTS = HERE / "shots"
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)


# ------------------------------------------------------------------ pictures
def b64(img: Image.Image, width: int, quality=86) -> str:
    img = img.convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def shot(name, box=None, width=1500):
    im = Image.open(SHOTS / name)
    if box:
        im = im.crop(box)
    return b64(im, width)


def before_after():
    import os
    from chatbot import imageedit
    src = Path(os.environ["TEMP"]) / "sample_photo.png"
    raw = src.read_bytes()
    after = Image.open(io.BytesIO(imageedit.apply_local(raw, imageedit.detect_local("make it blue"))))
    before = Image.open(io.BytesIO(raw))
    return b64(before, 700), b64(after, 700)


IMG = {
    "hero_light": shot("01_hero_light.png", width=1700),
    "hero_dark": shot("09_hero_dark.png", width=1700),
    "chat": shot("02_chat_code.png", (740, 0, 1880, 960)),
    "search": shot("03_search.png", (740, 0, 1880, 960)),
    "docs": shot("04_docs.png", (740, 0, 1880, 960)),
    "voice": shot("06_voice_bangla.png", (740, 30, 1880, 830)),
    "menu": shot("10_dark_menu.png", (0, 80, 760, 830), 900),
    "robot": b64(Image.open(SHOTS / "robot.png"), 700),
}
IMG["before"], IMG["after"] = before_after()
IMG["aziz"] = b64(Image.open(HERE / "assets" / "aziz.jpg"), 420)
IMG["shajid"] = b64(Image.open(HERE / "assets" / "shajid.jpg"), 420)

# ------------------------------------------------------------------ slides
def S(sid, cls, inner):
    return f'<section class="slide {cls}" id="{sid}" data-id="{sid}">{inner}</section>'


def frame(src, cls=""):
    return (f'<div class="browser {cls}"><div class="bar"><i></i><i></i><i></i><span>localhost:8501 &nbsp;·&nbsp; Smart Chat</span></div>'
            f'<img src="{src}" alt=""></div>')


def head(tag, bn, en=""):
    return (f'<div class="tag">{tag}</div><h2>{bn}</h2>' + (f'<div class="en">{en}</div>' if en else ""))


slides = []

slides.append(S("title", "dark hero", f'''
<div class="blob b1"></div><div class="blob b2"></div>
<div class="left">
  <div class="chip">6th Semester Project &nbsp;·&nbsp; CST</div>
  <div class="logo">✦ Smart Chat</div>
  <h1>ফ্রি, বাংলা-বান্ধব<br>AI চ্যাটবট</h1>
  <p class="lead">কথা শোনে &nbsp;·&nbsp; ছবি বোঝে &nbsp;·&nbsp; ওয়েবে সার্চ করে সোর্স সহ উত্তর দেয়</p>
  <div class="by"><b>Team NeuralNest</b><br>Compact Polytechnic Institute · Computer Science &amp; Technology</div>
</div>
<div class="right">{frame(IMG["hero_light"], "tilt")}</div>'''))

USER_ICON = ('<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="ug" x1="0" y1="0" x2="1" y2="1">'
             '<stop offset="0" stop-color="#9A98FA"/><stop offset="1" stop-color="#C7B6FF"/></linearGradient></defs>'
             '<rect width="120" height="120" fill="url(#ug)"/><circle cx="60" cy="46" r="21" fill="#fff" opacity=".95"/>'
             '<path d="M18 120c2-27 20-40 42-40s40 13 42 40z" fill="#fff" opacity=".95"/></svg>')


def person(photo, name, role, big=False):
    av = f'<img src="{photo}" alt="">' if photo else USER_ICON
    return (f'<div class="member {"chief" if big else ""}"><div class="pic">{av}</div><b>{name}</b><span>{role}</span></div>')


slides.append(S("team", "light", head("OUR TEAM", "আমাদের টিম", "Team NeuralNest") + f'''
<div class="leaders">{person(IMG["aziz"], "Abdul Aziz", "Team Leader", True)}{person(IMG["shajid"], "Shajidul Islam", "Assistant", True)}</div>
<div class="mlabel">Team Members</div>
<div class="members">{person(None, "Ayesha Israt", "Team Member")}{person(None, "Eanur Sima", "Team Member")}{person(None, "Fatema Akter", "Team Member")}</div>'''))

slides.append(S("why", "light", head("WHY SMART CHAT", "সমস্যা ও আমাদের সমাধান", "Three problems we saw → one free app that fixes them") + '''
<div class="probs">
 <div class="prob"><span>💳</span><b>ভালো ফিচার পেইড</b></div>
 <div class="prob"><span>🎙️</span><b>বাংলা ভয়েস ভুল বোঝে</b></div>
 <div class="prob"><span>❓</span><b>উত্তরের সোর্স নেই (hallucination)</b></div>
</div>
<div class="downarrow">▼</div>
<div class="grid4">
 <div class="pillar p1"><div class="num">0৳</div><h3>100% ফ্রি</h3><p>কোনো পেইড টুল বা সাবস্ক্রিপশন নয়</p></div>
 <div class="pillar p2"><div class="num">বাং</div><h3>বাংলা-বান্ধব</h3><p>ভয়েস ইনপুটে ৩২টি ভাষা, বাংলা সহ</p></div>
 <div class="pillar p3"><div class="num">[1]</div><h3>বিশ্বাসযোগ্য</h3><p>ওয়েব সার্চ + সোর্স লিংক; না জানলে অনুমান করে না</p></div>
 <div class="pillar p4"><div class="num">4×</div><h3>মাল্টিমোডাল</h3><p>লেখা · ভয়েস · ছবি · ডকুমেন্ট</p></div>
</div>'''))

feats = [("💬", "Streaming Chat", "৫টি মোড · real-time উত্তর"), ("🌐", "Web Search", "রেফারেন্স ও সোর্স লিংক"),
         ("🎨", "Image Generation", "'draw a …' বললেই ছবি"), ("🖼️", "Picture Upload & Edit", "বোঝা, রঙ বদলানো, রিড্র"),
         ("🎙️", "Voice In & Out", "বাংলা সহ ৩২ ভাষা"), ("📄", "Document Q&A", "PDF · Word · TXT · Code"),
         ("🌙", "Dark Mode", "এক ক্লিকে থিম বদল"), ("📌", "Saved Chats", "পিন · রিনেম · এডিট · এক্সপোর্ট")]
tiles = "".join(f'<div class="tile"><div class="ico">{i}</div><b>{t}</b><span>{d}</span></div>' for i, t, d in feats)
slides.append(S("features", "light", head("FEATURES AT A GLANCE", "এক নজরে ফিচার", "Everything in one free app") +
                f'<div class="tiles">{tiles}</div>'))

slides.append(S("chat", "light split", f'''
<div class="txt">{head("CHAT & MODES", "স্মার্ট চ্যাট", "Streaming answers · 5 modes")}
 <ul class="ticks">
  <li>উত্তর <b>real-time</b> এ stream হয়</li>
  <li>৫টি মোড: General · Study Tutor · <b>Coding Helper</b> · Interview Coach · Summarizer</li>
  <li>নিজের মেসেজ <b>Edit / Copy</b>, follow-up সাজেশন</li>
  <li>মডেল: GPT-OSS 20B/120B, Qwen 3.8 (Groq free)</li>
  <li>এক মডেলের লিমিট শেষ? <b>অটো সুইচ</b> পরের মডেলে</li>
 </ul></div>
<div class="vis">{frame(IMG["chat"])}</div>'''))

slides.append(S("search", "light split", f'''
<div class="txt">{head("WEB SEARCH WITH SOURCES", "ওয়েব সার্চ + রেফারেন্স", "Auto-searches like ChatGPT")}
 <ul class="ticks">
  <li>সার্চ দরকার কিনা <b>নিজেই বোঝে</b></li>
  <li>বাংলিশ প্রশ্নও <b>ইংরেজি query</b> তে বদলে নেয়</li>
  <li>টপ পেজ পড়ে <b>[1] [2]</b> সাইটেশন সহ উত্তর</li>
  <li>নিচে <b>সোর্স লিংক + প্রাসঙ্গিক ছবি</b></li>
  <li>কিছু না পেলে বলে — <b>অনুমান করে না</b></li>
 </ul>
 <div class="note">সঠিক উত্তর: ফেনী, একাডেমি রোড (Amin Plaza)</div></div>
<div class="vis">{frame(IMG["search"])}</div>'''))

slides.append(S("pictures", "light", head("PICTURES", "ছবি: বোঝা · বদলানো · বানানো", "Understand · Edit · Generate") + f'''
<div class="pics">
 <div class="pcard"><div class="cap">১ · ছবি বদলানো <small>make it blue — নিজস্ব কোড, কম্পিউটারেই</small></div>
  <div class="ba"><figure><img src="{IMG["before"]}"><figcaption>আগে</figcaption></figure><div class="arrow">➜</div><figure><img src="{IMG["after"]}"><figcaption>পরে</figcaption></figure></div>
  <small class="priv">🔒 ছবি কোথাও পাঠানো হয় না</small></div>
 <div class="pcard"><div class="cap">২ · ছবি বানানো <small>"draw a friendly robot teaching students"</small></div>
  <div class="single"><img src="{IMG["robot"]}"></div><small class="priv">ফ্রি ইমেজ সার্ভিস (Pollinations / FLUX)</small></div>
 <div class="pcard info"><div class="cap">৩ · ছবি বোঝা</div>
  <p>ছবি আপলোড করলে <b>Qwen 3.8 vision</b> মডেল বর্ণনা করে বা প্রশ্নের উত্তর দেয়।</p>
  <p>সৃজনশীল বদল (cartoon, hat ইত্যাদি) → AI আবার এঁকে দেয়।</p></div>
</div>'''))

slides.append(S("voice", "light split", f'''
<div class="txt">{head("VOICE ASSISTANT", "বাংলা ভয়েস — সঠিকভাবে", "Whisper large-v3 · 32 languages")}
 <ul class="ticks">
  <li>মাইকে বলুন → <b>Whisper</b> লেখায় বদলায়</li>
  <li>উত্তর <b>উচ্চারণ করে শোনায়</b> (উত্তরের ভাষায়)</li>
  <li>সমস্যা: বাংলা → <b>হিন্দি</b> হয়ে যেত</li>
  <li>সমাধান: <b>“আমি যে ভাষায় বলি”</b> সেটিং + অটো-সংশোধন</li>
 </ul></div>
<div class="vis">{frame(IMG["voice"])}</div>'''))

slides.append(S("docs", "light split", f'''
<div class="txt">{head("DOCUMENT Q&A", "ডকুমেন্ট থেকে প্রশ্ন", "RAG — Retrieval-Augmented Generation")}
 <ul class="ticks">
  <li>PDF · Word · TXT · CSV · Code আপলোড</li>
  <li>ফাইল ছোট অংশে ভাগ → প্রাসঙ্গিক অংশ খুঁজে উত্তর</li>
  <li>কোন অংশ থেকে নিয়েছে তা দেখায় <b>(Sources used)</b></li>
  <li>Summary · Quiz · Flashcards এক ক্লিকে</li>
 </ul></div>
<div class="vis">{frame(IMG["docs"])}</div>'''))

slides.append(S("design", "light", head("DESIGN & EXPERIENCE", "পরিষ্কার ডিজাইন, লাইট ও ডার্ক", "Light / dark · pin · rename · responsive") + f'''
<div class="two">
 <div>{frame(IMG["hero_dark"])}<div class="cap2">ডার্ক মোড — এক ক্লিকে</div></div>
 <div class="menuwrap"><div class="shot-card"><img src="{IMG["menu"]}"></div><div class="cap2">চ্যাট পিন · রিনেম · ডিলিট</div>
  <ul class="ticks small"><li>সব চ্যাট নিজে থেকেই সেভ হয়</li><li>মোবাইল স্ক্রিনেও ঠিকঠাক</li></ul></div>
</div>'''))

slides.append(S("demo", "dark demo", '''
<div class="blob b1"></div><div class="blob b2"></div>
<div class="tag">LIVE DEMO</div><h2 class="big">এবার লাইভ দেখি 🚀</h2>
<div class="steps">
 <div class="step"><i>1</i><b>প্রশ্ন করা</b><span>Explain how a hash table works with an example</span></div>
 <div class="step"><i>2</i><b>ওয়েব সার্চ</b><span>Where is Compact Polytechnic Institute located?</span></div>
 <div class="step"><i>3</i><b>বাংলা ভয়েস</b><span>মাইকে বাংলায় বলুন</span></div>
 <div class="step"><i>4</i><b>ছবি এডিট</b><span>ছবি দিন → make it black &amp; white</span></div>
 <div class="step"><i>5</i><b>ডার্ক মোড ও Edit</b><span>এক ক্লিকে থিম · মেসেজ এডিট</span></div>
</div>
<div class="demo-time">⏱ ~৫ মিনিট &nbsp;·&nbsp; Shajid চালায়, Aziz বোঝায়</div>'''))


def box(t, s, cls=""):
    return f'<div class="abox {cls}"><b>{t}</b><span>{s}</span></div>'


slides.append(S("arch", "light", head("HOW IT WORKS", "ভেতরে কীভাবে কাজ করে", "Architecture & tech stack") + f'''
<div class="arch">
  <div class="col c1">{box("👤 ব্যবহারকারী", "ব্রাউজার")}</div>
  <div class="ar">➜</div>
  <div class="col c2">{box("🖥️ Streamlit UI", "চ্যাট · মাইক · আপলোড · থিম", "brand")}
     {box("🧠 App logic (Python + LangChain)", "intent: চ্যাট / সার্চ / ছবি / ডকুমেন্ট", "brand2")}</div>
  <div class="ar">⇄</div>
  <div class="col c3">{box("⚡ Groq (free API)", "GPT-OSS · Qwen Vision · Whisper")}
     {box("🌐 Web Search (ddgs)", "সার্চ + পেজ পড়া")}
     {box("🎨 Pollinations (FLUX)", "ইমেজ জেনারেশন")}
     {box("💾 Local storage", "চ্যাট JSON · ছবি · সেটিংস")}</div>
</div>
<div class="stats mini"><div class="stat"><div class="n">109</div><b>অটো টেস্ট</b></div><div class="stat"><div class="n">3</div><b>স্ক্রিন সাইজ</b></div><div class="stat"><div class="n">2</div><b>থিম (লাইট · ডার্ক)</b></div><div class="stat"><div class="n">E2E</div><b>আসল API পরীক্ষা</b></div></div>
'''))

slides.append(S("testing", "light", head("QUALITY", "ঠিকঠাক চলছে কিনা — যাচাই", "Testing") + '''
<div class="stats">
 <div class="stat"><div class="n">100+</div><b>অটোমেটিক টেস্ট</b><span>pytest</span></div>
 <div class="stat"><div class="n">3</div><b>স্ক্রিন সাইজে ব্রাউজার টেস্ট</b><span>ডেস্কটপ · ল্যাপটপ · মোবাইল</span></div>
 <div class="stat"><div class="n">2</div><b>থিমে কনট্রাস্ট স্ক্যান</b><span>লাইট ও ডার্ক</span></div>
 <div class="stat"><div class="n">E2E</div><b>আসল API দিয়ে পরীক্ষা</b><span>চ্যাট · ছবি · ভয়েস · সার্চ</span></div>
</div>'''))

slides.append(S("challenges", "light", head("CHALLENGES", "যা শিখলাম — সমস্যা ও সমাধান", "Problems we hit and how we fixed them") + '''
<div class="rows">
 <div class="prow"><div class="p">🎙️ বাংলা ভয়েস → হিন্দি</div><div class="arrow">➜</div><div class="s">“আমি যে ভাষায় বলি” সেটিং + অটো-সংশোধন</div></div>
 <div class="prow"><div class="p">❌ ভুল জায়গার নাম বলা (hallucination)</div><div class="arrow">➜</div><div class="s">ওয়েব সার্চ + সোর্স যাচাই + “না জানলে অনুমান নয়”</div></div>
 <div class="prow"><div class="p">⏳ ফ্রি লিমিট (ছবি ৪৫ সেকেন্ডে ১টি, মডেলের দৈনিক সীমা)</div><div class="arrow">➜</div><div class="s">কাউন্টডাউন + লোকাল ছবি এডিট + অটো মডেল-সুইচ</div></div>
</div>
<div class="futurebar"><b>ভবিষ্যতে:</b> ইউজার লগইন · ক্লাউড ডেপ্লয় (HTTPS) · মোবাইল অ্যাপ · উন্নত ছবি এডিট &nbsp;&nbsp;|&nbsp;&nbsp; <b>সীমা:</b> ফ্রি সার্ভিসে ছবি ধীর; AI-র উত্তর সোর্স দেখে যাচাই করুন</div>'''))

slides.append(S("future", "light", head("LIMITS & FUTURE", "সীমাবদ্ধতা ও ভবিষ্যৎ পরিকল্পনা", "Honest limits · what's next") + '''
<div class="two cols">
 <div class="card soft"><h3>এখনকার সীমাবদ্ধতা</h3><ul class="ticks small warn">
  <li>ফ্রি সার্ভিস — ছবি বানাতে সময় লাগে</li><li>ওয়েব সার্চ সবসময় নিখুঁত নয়</li><li>AI এখনও ভুল করতে পারে — সোর্স দেখে যাচাই করুন</li><li>লোকালহোস্টে চলে, ইন্টারনেট লাগে</li></ul></div>
 <div class="card"><h3>ভবিষ্যতে যা করব</h3><ul class="ticks small">
  <li>ইউজার লগইন ও আলাদা চ্যাট</li><li>ক্লাউডে ডেপ্লয় (HTTPS)</li><li>মোবাইল অ্যাপ / PWA</li><li>উন্নত ছবি এডিট</li><li>Vector search দিয়ে ডকুমেন্ট RAG</li></ul></div>
</div>'''))

slides.append(S("thanks", "dark hero center", '''
<div class="blob b1"></div><div class="blob b2"></div>
<div class="logo">✦ Smart Chat</div>
<h1>ধন্যবাদ</h1>
<p class="lead">আপনাদের প্রশ্ন ও পরামর্শ স্বাগত &nbsp;·&nbsp; Questions?</p>
<div class="names">Abdul Aziz · Shajidul Islam (Shajid) · Ayesha Israt · Eanur Sima · Fatema Akter</div>
<div class="by">Team NeuralNest · Compact Polytechnic Institute</div>'''))

byid = {x.split('id="')[1].split('"')[0]: x for x in slides}
MAIN = [k for k, v in NOTES.items() if v[1] != "backup"]
missing = [k for k in NOTES if k not in byid]
assert not missing, f"slides missing for notes: {missing}"
slides = []
for k in NOTES:
    x = byid[k]
    if k not in MAIN:
        x = x.replace('class="slide ', 'class="slide backup ', 1).replace("</section>", '<div class="ribbon">BACKUP</div></section>')
    slides.append(x)

CSS = open(HERE / "deck.css", encoding="utf-8").read()
JS = open(HERE / "deck.js", encoding="utf-8").read()
notes_js = {k: {"who": v[0], "time": v[1], "text": v[2]} for k, v in NOTES.items()}
import json  # noqa: E402

html = f'''<!DOCTYPE html><html lang="bn"><head><meta charset="utf-8"><title>Smart Chat — Team NeuralNest</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head>
<body><div id="stage">{"".join(slides)}</div>
<canvas id="snow"></canvas>
<div id="hud"><span id="count"></span></div>
<div id="notes" hidden><div class="who"></div><div class="body"></div><div class="hint">N = নোট বন্ধ</div></div>
<div id="help" hidden>← → / Space: পরের-আগের · F: ফুলস্ক্রিন · N: স্পিকার নোট · G: সব স্লাইড · Home/End</div>
<script>const MAIN_COUNT={len(MAIN)};const NOTES={json.dumps(notes_js, ensure_ascii=False)};{JS}</script></body></html>'''
(OUT / "Smart_Chat_Presentation.html").write_text(html, encoding="utf-8")
print("html written", len(html) // 1024, "KB")
