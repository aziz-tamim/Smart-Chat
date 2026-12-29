"""Builds PDF, PPTX (image slides + Bangla notes) and the Bangla script DOCX from the rendered slides."""
import textwrap
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Emu
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.oxml.ns import qn
from content import NOTES, QA

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
shots = sorted((OUT / "slides").glob("slide_*.png"))
ids = list(NOTES)
assert len(shots) == len(ids), (len(shots), len(ids))

# PDF
imgs = [Image.open(s).convert("RGB") for s in shots]
imgs[0].save(OUT / "Smart_Chat_Presentation.pdf", save_all=True, append_images=imgs[1:], resolution=144)

# PPTX
prs = Presentation(); prs.slide_width = Emu(12192000); prs.slide_height = Emu(6858000)
for s, i in zip(shots, ids):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    sl.shapes.add_picture(str(s), 0, 0, prs.slide_width, prs.slide_height)
    who, t, txt = NOTES[i]
    sl.notes_slide.notes_text_frame.text = f"[{who} · {t}]\n{txt}"
prs.save(OUT / "Smart_Chat_Presentation.pptx")

# DOCX script
d = Document()
for sec in d.sections: sec.left_margin = sec.right_margin = Cm(2); sec.top_margin = sec.bottom_margin = Cm(1.8)
st = d.styles["Normal"]; st.font.name = "Nirmala UI"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Nirmala UI"); st.element.rPr.rFonts.set(qn("w:cs"), "Nirmala UI")
for h in ("Heading 1", "Heading 2"):
    f = d.styles[h].font; f.name = "Nirmala UI"; f.color.rgb = RGBColor(0x4F, 0x46, 0xE5)
    d.styles[h].element.rPr.rFonts.set(qn("w:cs"), "Nirmala UI")
def P(t, bold=False):
    p = d.add_paragraph(); r = p.add_run(t); r.bold = bold; return p
def table(rows, head):
    t = d.add_table(rows=1, cols=len(head)); t.style = "Light Grid Accent 1"
    for c, h in zip(t.rows[0].cells, head): c.text = h
    for r in rows:
        cs = t.add_row().cells
        for c, v in zip(cs, r): c.text = str(v)
    return t

d.add_heading("Smart Chat — উপস্থাপনার স্ক্রিপ্ট", 0)
P("Team NeuralNest · Compact Polytechnic Institute · ৬ষ্ঠ সেমিস্টার প্রজেক্ট")

d.add_heading("১. টিম ও ভূমিকা", 1)
table([("Abdul Aziz", "Team Leader", "প্রেজেন্টার"), ("Shajidul Islam (Shajid)", "Assistant Leader", "প্রেজেন্টার"),
       ("Ayesha Israt Chadni", "সদস্য", "পাশে বসবেন"), ("Eanur Sima", "সদস্য", "পাশে বসবেন"), ("Fatema Akter", "সদস্য", "পাশে বসবেন")],
      ("নাম", "পদ", "উপস্থাপনায়"))
P("")
P("পাশে বসা সদস্যদের জন্য প্রস্তাবিত কাজ (শুধু পরামর্শ — নিজেরা মিলে ঠিক করুন):", True)
for t in ("Ayesha — ব্যাকআপ অপারেটর: হটস্পট রেডি রাখা, PDF/HTML ব্যাকআপ খোলা রাখা (Plan B)।",
          "Eanur Sima — Q&A-তে টেকনিক্যাল সাপোর্ট: প্রশ্ন এলে Aziz/Shajid-কে সাহায্য করা।",
          "Fatema — টাইমকিপার: সময় দেখে ইশারা দেওয়া।"):
    d.add_paragraph(t, style="List Bullet")

d.add_heading("২. সময়সূচি", 1)
rows = [(n + 1, i, NOTES[i][0], NOTES[i][1]) for n, i in enumerate(ids) if NOTES[i][1] != "backup"]
table(rows, ("স্লাইড", "বিষয়", "বক্তা", "সময়"))
P("")
P("মোট প্রায় ৯ মিনিট ২৫ সেকেন্ড (সীমা ১০ মিনিট)। স্লাইড ৫ (Live Demo)-তে Shajid কম্পিউটার চালাবে, Aziz ব্যাখ্যা করবে। স্লাইড ৯–১৩ ব্যাকআপ।")

d.add_heading("৩. স্লাইড-বাই-স্লাইড স্ক্রিপ্ট", 1)
for n, i in enumerate(ids):
    who, t, txt = NOTES[i]
    d.add_heading(f"স্লাইড {n+1} — {i}   ({who} · {t})", 2)
    for para in txt.split("\n"): P(para)

d.add_heading("৪. লাইভ ডেমো রান-শিট", 1)
P("সব ধাপ ইংরেজি/বাংলা প্রম্পট দিয়ে করুন। আগে থেকে অ্যাপ চালু রাখুন: streamlit run final_chatbot.py → http://localhost:8501", True)
table([("১", "প্রশ্ন করা", "Explain how a hash table works with an example", "উত্তর stream হয়ে আসে"),
       ("২", "ওয়েব সার্চ", "Where is Compact Polytechnic Institute located?", "ফেনী, একাডেমি রোড; সোর্স লিংক ও ছবি"),
       ("৩", "বাংলা ভয়েস", "মাইক চেপে বাংলায় বলুন", "বাংলা লেখা আসে, উত্তর বাংলায়"),
       ("৪", "ছবি এডিট", "+ দিয়ে ছবি দিন → make it black and white", "সাথে সাথে সাদা-কালো (লোকালি)"),
       ("৫", "ডার্ক মোড ও Edit", "চাঁদ আইকন; নিজের মেসেজে hover → Edit", "থিম বদলায়, মেসেজ এডিট হয়")],
      ("#", "ধাপ", "প্রম্পট / কাজ", "প্রত্যাশিত ফল"))
P("")
P("Plan B (ইন্টারনেট/মডেল সমস্যা হলে):", True)
for t in ("ডেমোর চ্যাটগুলো আগে থেকে একবার চালিয়ে সেভ করে রাখুন — সাইডবারে খুলে দেখানো যাবে।",
          "PDF/HTML স্লাইড ও স্ক্রিনশট রেডি রাখুন; মোবাইল হটস্পট ব্যাকআপ হিসেবে।",
          "ছবি আঁকা (draw a robot) লাইভে করবেন না — ৪৫ সেকেন্ড লাগে; ব্যাকআপ স্লাইডে দেখান।"):
    d.add_paragraph(t, style="List Bullet")

d.add_heading("৫. সম্ভাব্য প্রশ্নোত্তর (Viva)", 1)
for q, a in QA:
    P("প্র: " + q, True); P("উ: " + a)

d.add_heading("৬. শোকেসের আগের চেকলিস্ট", 1)
for t in ("একই কম্পিউটার থেকে প্রেজেন্ট করুন — মাইক শুধু localhost/HTTPS-এ চলে।",
          ".env-এ GROQ_API_KEY আছে কিনা দেখুন (কীটি কাউকে দেখাবেন না, চ্যাটে/স্লাইডে দেবেন না)।",
          "Groq ফ্রি টায়ারে মডেলভেদে দৈনিক সীমা আছে — আগের দিন অতিরিক্ত টেস্ট করবেন না। সীমা শেষ হলে অ্যাপ নিজেই অন্য মডেলে চলে যায়।",
          "ছবি আঁকা: ৪৫ সেকেন্ডে ১টি — ডেমো আগে শুরু করুন।",
          "ওয়েব সার্চ best-effort — ইন্টারনেট ধীর হলে ফলাফল দেরিতে আসতে পারে।",
          "data/ ফোল্ডার মুছবেন না — এখানেই আপনাদের চ্যাট ইতিহাস।",
          "ব্যাকআপ: মোবাইল হটস্পট, PDF স্লাইড, চার্জার।",
          "স্লাইডশো: HTML ফাইল ব্রাউজারে খুলে F চাপুন (ফুলস্ক্রিন); N = স্পিকার নোট; G = সব স্লাইড; ←/→ = পরের/আগের।"):
    d.add_paragraph(t, style="List Bullet")
d.save(OUT / "Smart_Chat_Bangla_Script.docx")
print("exported")


# ---------------------------------------------------------------- plain-text script
W = 78
LINE = "=" * W
THIN = "-" * W
main_ids = [i for i in ids if NOTES[i][1] != "backup"]
back_ids = [i for i in ids if NOTES[i][1] == "backup"]
titles = {"title": "শুরু", "team": "আমাদের টিম", "why": "সমস্যা ও সমাধান", "features": "ফিচার এক নজরে", "demo": "লাইভ ডেমো",
          "arch": "ভেতরের গঠন ও যাচাই", "challenges": "সমস্যা, সমাধান ও ভবিষ্যৎ", "thanks": "ধন্যবাদ ও প্রশ্নোত্তর",
          "search": "ওয়েব সার্চ", "pictures": "ছবি", "voice": "ভয়েস", "docs": "ডকুমেন্ট", "design": "ডিজাইন"}
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
out = []
A = out.append
A(LINE); A("SMART CHAT — ১০ মিনিটের উপস্থাপনা (বাংলা স্ক্রিপ্ট)"); A("Team NeuralNest · Compact Polytechnic Institute · ৬ষ্ঠ সেমিস্টার প্রজেক্ট"); A(LINE); A("")
A("মূল কথা: সহজভাবে দেখাব → লাইভে চালিয়ে দেখাব → ছোট করে শেষ করব। কথা কম, দেখানো বেশি।"); A("")

A("১. সময়ের হিসাব (মোট ৯ মিনিট ২৫ সেকেন্ড, ৩৫ সেকেন্ড হাতে রাখা)"); A(THIN)
t = 0
for n, i in enumerate(main_ids, 1):
    mm, ss = NOTES[i][1].split(":"); t += int(mm) * 60 + int(ss)
    A(f"  স্লাইড {n}  {titles[i]:<26} {NOTES[i][1]:>5}   বলবে: {NOTES[i][0]:<20} (এ পর্যন্ত {t//60}:{t%60:02d})".translate(BN))
A(THIN); A("")

A("২. কে কী করবে"); A(THIN)
A("  • Abdul Aziz (Team Leader)  — শুরু, টিম পরিচিতি, সমস্যা-সমাধান, ফিচার, চ্যালেঞ্জ; ডেমোতে ব্যাখ্যা করবে।")
A("  • Shajid (Assistant Leader) — ডেমোতে কম্পিউটার চালাবে; ভেতরের গঠন বলবে।")
A("  • Ayesha / Eanur Sima / Fatema — পাশে বসবেন। (নিচের কাজগুলো শুধু পরামর্শ, নিজেরা মিলে ঠিক করুন)")
A("      - Ayesha : ব্যাকআপ — হটস্পট রেডি, PDF স্লাইড আলাদা খোলা।")
A("      - Eanur  : প্রশ্নোত্তরে টেকনিক্যাল সাহায্য।")
A("      - Fatema : সময় দেখে ইশারা দেওয়া (৫ মিনিটে ডেমো শেষ না হলে ছোট ইশারা)।")
A(""); A("৩. শুরুর আগে (১০ মিনিট আগে সেরে রাখুন)"); A(THIN)
for t_ in ("কম্পিউটারে চালু করুন:  streamlit run final_chatbot.py   →  http://localhost:8501  (এই কম্পিউটার থেকেই প্রেজেন্ট করুন, নইলে মাইক চলবে না)।",
           "স্লাইড খুলুন: Smart_Chat_Presentation.html → ব্রাউজারে F চাপুন (ফুলস্ক্রিন)। N চাপলে স্পিকার নোট।",
           "অ্যাপ আর স্লাইড আলাদা ট্যাবে রাখুন; Alt+Tab / Ctrl+Tab দিয়ে বদলান।",
           "মাইকের অনুমতি (Allow) আগেই দিয়ে রাখুন; একবার বাংলায় বলে পরীক্ষা করুন।",
           "সেটিংসে ‘Languages I speak’ = Bangla + English; ‘Web search’ = Auto।",
           "ডেমোতে দেখানোর একটা ছবি (JPG/PNG) ডেস্কটপে রাখুন।",
           "ডেমোর প্রশ্নগুলো আগেই একবার চালিয়ে রাখুন (সাইডবারে সেভ থাকবে — ব্যাকআপ)। তবে আগের দিন অতিরিক্ত টেস্ট করবেন না: ফ্রি মডেলের দৈনিক সীমা আছে।",
           "ইন্টারনেট ঠিক আছে কিনা দেখুন; ব্যাকআপ হিসেবে মোবাইল হটস্পট রাখুন।",
           ".env ফাইল বা API Key কখনো স্ক্রিনে দেখাবেন না। data/ ফোল্ডার মুছবেন না।"):
    A("  [ ] " + t_)
A("")

A("৪. কখন কী বলব — স্লাইড ধরে ধরে"); A(LINE)
for n, i in enumerate(main_ids, 1):
    who, tm, txt = NOTES[i]
    A(f"স্লাইড {n} — {titles[i]}   |   বলবে: {who}   |   সময়: {tm}".translate(BN)); A(THIN)
    for para in txt.split("\n"):
        A(textwrap.fill(para, W - 2, initial_indent="  ", subsequent_indent="  ", break_long_words=False))
    A("")

A("৫. লাইভ ডেমো — ধাপ ও ঠিক যা লিখব/বলব"); A(LINE)
for line in ("ধাপ ১ (০:৪০)  প্রশ্ন        : Explain how a hash table works with an example",
             "ধাপ ২ (১:১০)  ওয়েব সার্চ  : Where is Compact Polytechnic Institute located?",
             "                           → বলুন: সার্চ করে সোর্স লিংক ও ছবি দিল; [1] ক্লিক করলে আসল সাইট খোলে।",
             "ধাপ ৩ (১:০০)  বাংলা ভয়েস  : মাইক চেপে বলুন “আমাকে একটা ভালো পড়ার টিপস দাও”",
             "                           → বলুন: বাংলাই লিখল, হিন্দি হলো না; Listen চাপলে পড়ে শোনায়।",
             "ধাপ ৪ (১:০০)  ছবি         : + দিয়ে ছবি দিন, লিখুন “make it black and white”",
             "                           → বলুন: এডিট কম্পিউটারেই হয়, ছবি কোথাও যায় না।",
             "ধাপ ৫ (০:৫০)  ডার্ক মোড   : চাঁদ আইকন; নিজের মেসেজে মাউস নিয়ে Edit; সাইডবারে Pin/Rename"):
    A("  " + line)
A("")
A("  নিয়ম: প্রতিটি ধাপে উত্তর আসার সময় চুপ না থেকে ব্যাখ্যা করুন (সার্চে ৩–৬ সেকেন্ড লাগতে পারে)।")
A("  “draw a robot” লাইভে করবেন না (ছবি বানাতে ~৪৫ সেকেন্ড) — ব্যাকআপ স্লাইডে দেখান।")
A("")

A("৬. কোথাও আটকে গেলে (Plan B) — থামবেন না, হাসিমুখে এগিয়ে যান"); A(LINE)
for p, q in (("উত্তর আসছে না / ধীর", "‘সার্চ ও মডেল ফ্রি সার্ভিসে চলে, মাঝে মাঝে সময় নেয়’ বলে সাইডবারের সেভ করা চ্যাট খুলে দেখান।"),
             ("মডেলের লিমিট শেষ", "অ্যাপ নিজেই অন্য মডেলে যায় — এটাকেই ফিচার হিসেবে দেখান (নিচে ‘Answered by …’ লেখা)।"),
             ("ইন্টারনেট নেই", "মোবাইল হটস্পট চালু করুন; না হলে ব্যাকআপ স্লাইড (স্ক্রিনশট) দেখান।"),
             ("মাইক কাজ করছে না", "ব্যাকআপ স্লাইড ‘voice’ দেখান; বাংলা লিখে একই প্রশ্ন করুন।"),
             ("পুরো অ্যাপ বন্ধ", "স্লাইডের স্ক্রিনশট দিয়ে বাকিটা বুঝিয়ে দিন (সব ফিচারের স্ক্রিনশট আছে)।"),
             ("সময় কম পড়ছে", "ধাপ ৫ বাদ দিন; সরাসরি স্লাইড ৬ (ভেতরের গঠন) → ৭ → ধন্যবাদ।")):
    A(f"  • {p}"); A(textwrap.fill(q, W - 6, initial_indent="      ➜ ", subsequent_indent="        "))
A("")

A("৭. শেষ করা (৩০ সেকেন্ড)"); A(LINE)
A("  ধন্যবাদ বলুন → ‘প্রশ্ন থাকলে করুন’ → প্রশ্নে Eanur / Aziz / Shajid সাহায্য করবে।"); A("")

A("৮. সম্ভাব্য প্রশ্ন ও ছোট উত্তর"); A(LINE)
for n, (q, a_) in enumerate(QA, 1):
    A(f"প্র{n}. {q}"); A(textwrap.fill(a_, W - 4, initial_indent="    উ: ", subsequent_indent="       ")); A("")

A("৯. ব্যাকআপ স্লাইড (শুধু দরকার হলে — স্লাইড ৯–১৩)"); A(LINE)
for i in back_ids:
    A(f"  • {titles[i]}: " + NOTES[i][2].replace('[ব্যাকআপ] ', ''))
A("")
A("১০. মনে রাখার ৫টি নিয়ম"); A(LINE)
for r in ("ধীরে ও স্পষ্ট বলুন; স্লাইড পড়ে শোনাবেন না — অ্যাপ দেখিয়ে বলুন।",
          "একজন কথা বললে অন্যজন মাউস/কিবোর্ড ছোঁবে না (শুধু Shajid চালাবে)।",
          "ভুল হলে ‘দেখুন, এটা ফ্রি সার্ভিস, আবার চেষ্টা করি’ — শান্ত থাকুন।",
          "দর্শকের দিকে তাকান, স্ক্রিনের দিকে নয়।",
          "সময় শেষের আগেই ধন্যবাদ বলে শেষ করুন।"):
    A("  • " + r)
(OUT / "Presentation_Script_Bangla.txt").write_text("\n".join(out) + "\n", encoding="utf-8-sig")
print("txt written")
