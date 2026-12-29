"""Builds PDF, PPTX (image slides + Bangla notes) and the Bangla script DOCX from the rendered slides."""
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
rows = [(n + 1, i, NOTES[i][0], NOTES[i][1]) for n, i in enumerate(ids)]
table(rows, ("স্লাইড", "বিষয়", "বক্তা", "সময়"))
P("")
P("মোট প্রায় ১২–১৪ মিনিট, এরপর প্রশ্নোত্তর। স্লাইড ১২ (Live Demo)-তে Shajid কম্পিউটার চালাবে, Aziz ব্যাখ্যা করবে।")

d.add_heading("৩. স্লাইড-বাই-স্লাইড স্ক্রিপ্ট", 1)
for n, i in enumerate(ids):
    who, t, txt = NOTES[i]
    d.add_heading(f"স্লাইড {n+1} — {i}   ({who} · {t})", 2)
    for para in txt.split("\n"): P(para)

d.add_heading("৪. লাইভ ডেমো রান-শিট", 1)
P("সব ধাপ ইংরেজি/বাংলা প্রম্পট দিয়ে করুন। আগে থেকে অ্যাপ চালু রাখুন: streamlit run final_chatbot.py → http://localhost:8501", True)
table([("১", "প্রশ্ন করা", "Explain how a hash table works with an example", "উত্তর stream হয়ে আসে"),
       ("২", "ওয়েব সার্চ", "Where is Compact Polytechnic Institute located?", "ফেনী, একাডেমি রোড; সোর্স লিংক ও ছবি"),
       ("৩", "বাংলা ভয়েস", "মাইক চেপে বাংলায় কিছু বলুন (সেটিংসে ভাষা: আমি যে ভাষায় বলি)", "বাংলা লেখা আসে, উত্তর শোনায়"),
       ("৪", "ছবি", "ছবি আপলোড করে: make it black & white; তারপর: draw a friendly robot teaching students", "লোকাল এডিট সাথে সাথে; ছবি আঁকতে ~৪৫ সেকেন্ড"),
       ("৫", "ডার্ক মোড ও Edit", "থিম বাটন চাপুন; নিজের মেসেজে hover করে Edit", "থিম বদলায়, মেসেজ এডিট হয়")],
      ("#", "ধাপ", "প্রম্পট / কাজ", "প্রত্যাশিত ফল"))
P("")
P("Plan B (ইন্টারনেট/মডেল সমস্যা হলে):", True)
for t in ("ডেমোর চ্যাটগুলো আগে থেকে একবার চালিয়ে সেভ করে রাখুন — সাইডবারে খুলে দেখানো যাবে।",
          "PDF/HTML স্লাইড ও স্ক্রিনশট রেডি রাখুন; মোবাইল হটস্পট ব্যাকআপ হিসেবে।",
          "ছবি আঁকা সবচেয়ে আগে শুরু করুন (৪৫ সেকেন্ডের কাউন্টডাউন আছে), অপেক্ষার ফাঁকে অন্য কথা বলুন।"):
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
