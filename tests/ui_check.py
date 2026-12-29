"""Browser-level layout QA (needs: pip install playwright; uses the installed Edge/Chrome).

    python tests/ui_check.py          # starts 3 throw-away servers, checks, prints a report

Scenarios: normal chat, API error (429), missing API key.
Sizes: 1912x950 (big monitor), 1300x850 (laptop), 390x844 (phone).
"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(tempfile.mkdtemp(prefix="ui_shots_"))
SIZES = [(1912, 950), (1300, 850), (390, 844)]
SPEECH_SPY = """(()=>{try{const o=SpeechSynthesis.prototype.speak;SpeechSynthesis.prototype.speak=function(u){
  try{(window.top.__spoken=window.top.__spoken||[]).push(u.text)}catch(e){} return o.apply(this,arguments)}}catch(e){}})()"""

GEOMETRY_JS = """() => {
  const r = e => e.getBoundingClientRect();
  const col = document.querySelector('.block-container');
  const c = r(col), cs = getComputedStyle(col);
  const inner = {l: c.left + parseFloat(cs.paddingLeft), r: c.right - parseFloat(cs.paddingRight)};
  const problems = [];
  const de = document.documentElement;
  if (de.scrollWidth > innerWidth + 1) problems.push('page scrolls horizontally ' + de.scrollWidth + '>' + innerWidth);
  document.querySelectorAll('[data-testid="stChatMessage"], [data-testid="stAlert"], .hero, [data-testid="stHorizontalBlock"]').forEach(e => {
    const b = r(e); if (b.width === 0 || e.closest('[data-testid="stSidebar"]')) return;
    if (b.left < inner.l - 2 || b.right > inner.r + 2)
      problems.push((e.dataset.testid || e.className) + ' outside column: ' + Math.round(b.left) + '-' + Math.round(b.right) + ' vs ' + Math.round(inner.l) + '-' + Math.round(inner.r));
  });
  document.querySelectorAll('[data-testid="stChatMessage"]').forEach(m => {   // no empty assistant bubbles
    const c = m.querySelector('[data-testid="stChatMessageContent"]');
    if (!c || c.getBoundingClientRect().height < 12 || (!c.innerText.trim() && !c.querySelector('img, iframe, canvas')))
      problems.push('empty chat bubble');
  });
  document.querySelectorAll('[data-testid="stChatMessage"]').forEach(m => {   // nothing may stick out of its bubble
    const mb = r(m);
    m.querySelectorAll('*').forEach(d => { const b = r(d);
      if (b.height > 0 && b.width > 0 && getComputedStyle(d).position !== 'fixed' && d.children.length === 0 && b.bottom > mb.bottom + 1 && !d.closest('[data-testid="stExpander"], [class*="st-key-actions_"]'))
        problems.push('content sticks out of message bubble: <' + d.tagName + '> by ' + Math.round(b.bottom - mb.bottom) + 'px'); });
  });
  const inp = document.querySelector('[data-testid="stChatInput"]');
  if (inp) { const b = r(inp);
    if (Math.abs(b.left - inner.l) > 6 || Math.abs(b.right - inner.r) > 6)
      problems.push('message box not aligned with column: ' + Math.round(b.left) + '-' + Math.round(b.right) + ' vs ' + Math.round(inner.l) + '-' + Math.round(inner.r)); }
  if (document.querySelector('[data-testid="stException"]')) problems.push('Streamlit exception on page');
  return problems;
}"""


CONTRAST_JS = """(minRatio) => {
  const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(',').map(s => parseFloat(s));
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const over = (t, b) => { const a = t.a + b.a * (1 - t.a); if (a === 0) return {r: 0, g: 0, b: 0, a: 0};
    return {r: (t.r * t.a + b.r * b.a * (1 - t.a)) / a, g: (t.g * t.a + b.g * b.a * (1 - t.a)) / a, b: (t.b * t.a + b.b * b.a * (1 - t.a)) / a, a}; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const pageBg = parse(getComputedStyle(document.querySelector('.stApp')).backgroundColor);
  const effBg = el => { const layers = [];
    for (let e = el; e; e = e.parentElement) { const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none') return null;                    // gradients: skip (white-on-gradient is fine)
      const c = parse(cs.backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 0.99) break; } }
    let bg = layers.length && layers[layers.length - 1].a >= 0.99 ? layers.pop() : pageBg;
    while (layers.length) bg = over(layers.pop(), bg); return bg; };
  const bad = [];
  const consider = (el, text) => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.1 || r.width < 2 || r.height < 2) return;
    if (r.right < 0 || r.left > innerWidth || r.bottom < 0 || r.top > innerHeight) return;
    if (el.closest('iframe, svg, [aria-hidden="true"], [data-testid="stSliderThumbValue"], [data-testid="stThumbValue"]')) return;
    if (el.tagName === 'INPUT' && ['radio', 'checkbox'].includes(el.type)) return;
    const bg = effBg(el); if (!bg) return;
    let fg = parse(cs.color); if (!fg) return; fg = over(fg, bg);
    const q = ratio(fg, bg);
    if (q < minRatio) bad.push(Math.round(q * 10) / 10 + ' : "' + text.trim().slice(0, 36) + '" <' + el.tagName.toLowerCase() + '> fg=' + cs.color + ' bg=rgb(' + Math.round(bg.r) + ',' + Math.round(bg.g) + ',' + Math.round(bg.b) + ')');
  };
  document.querySelectorAll('body *').forEach(el => {
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim().length > 1) { consider(el, n.textContent); break; }
    if ((el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') && el.type !== 'file' && el.type !== 'hidden' && (el.value || '').length) consider(el, el.value);
  });
  return bad;
}"""


def theme_scan(browser, failures):
    """Contrast scan of every visible text in BOTH themes, across the main screens."""
    pg = browser.new_page(viewport={"width": 1300, "height": 900})
    try:
        for url, scenario in (("http://localhost:8610", "chat"), ("http://localhost:8611", "error")):
            ready(pg, url)
            for dark in (False, True):
                want = "dark" if dark else "light"
                is_dark = pg.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor") != "rgb(250, 250, 253)"
                if is_dark != dark:
                    pg.locator(".st-key-theme_toggle button").first.click(); pg.wait_for_timeout(1500)
                tag = f"{want} {scenario}"
                new_chat(pg); check_contrast(pg, f"{tag} empty", failures)
                send(pg, "Show me code and a table")
                pg.wait_for_selector("text=Regenerate answer" if scenario == "chat" else "text=Retry", timeout=25000); pg.wait_for_timeout(900)
                check_contrast(pg, f"{tag} conversation", failures)
                for label in ("Mode & model", "Voice & images", "Tools & personalization"):
                    box = pg.locator('[data-testid="stSidebar"] details').filter(has_text=label).first
                    if box.get_attribute("open") is None:          # the expanders keep their state across a theme switch
                        pg.get_by_text(label).first.click(); pg.wait_for_timeout(450)
                pg.mouse.move(700, 450); pg.wait_for_timeout(500)
                check_contrast(pg, f"{tag} sidebar open", failures)
                pg.screenshot(path=OUT / f"theme_{want}_{scenario}.png")
                sel = pg.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"] div[role="combobox"], [data-testid="stSidebar"] [data-testid="stSelectbox"] input').first
                sel.scroll_into_view_if_needed(); sel.click(); pg.wait_for_timeout(600)
                check_contrast(pg, f"{tag} dropdown", failures)
                pg.screenshot(path=OUT / f"theme_{want}_{scenario}_dropdown.png"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
                pop = pg.locator('[data-testid="stSidebar"] [data-testid="stPopover"] button').first
                if pop.count():
                    pop.scroll_into_view_if_needed(); pop.click(); pg.wait_for_timeout(700)
                    check_contrast(pg, f"{tag} chat menu", failures)
                    pg.screenshot(path=OUT / f"theme_{want}_{scenario}_menu.png"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        # leave the app in light mode for the next scenario
        if pg.evaluate("getComputedStyle(document.querySelector('.stApp')).backgroundColor") != "rgb(250, 250, 253)":
            pg.locator(".st-key-theme_toggle button").first.click(); pg.wait_for_timeout(800)
    finally:
        pg.close()


def check_contrast(page, label, failures, minimum=3.0):
    page.wait_for_timeout(400)
    for line in page.evaluate(CONTRAST_JS, minimum):
        failures.append(f"[contrast {label}] {line}")


def start(port, extra_env):
    env = {**os.environ, "CHATBOT_DATA_DIR": tempfile.mkdtemp(prefix="qa_data_"), **extra_env}
    p = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(ROOT / "tests" / "qa_server.py"),
                          "--server.headless", "true", "--server.port", str(port)],
                         env=env, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://localhost:{port}/_stcore/health", timeout=1)
            return p
        except Exception:
            time.sleep(0.5)
    raise RuntimeError("server did not start")


def check(page, label, failures):
    page.wait_for_timeout(600)
    probs = page.evaluate(GEOMETRY_JS)
    for pr in probs:
        failures.append(f"[{label}] {pr}")
    return probs


def ready(page, url):
    page.goto(url)
    page.wait_for_selector('[data-testid="stChatInput"]', timeout=25000)
    page.wait_for_timeout(1200)


def new_chat(page):
    btn = page.locator(".st-key-new_chat button")
    on_screen = btn.evaluate("e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }")
    if not on_screen:  # phone: sidebar is collapsed, open it like a user would
        page.locator('[data-testid="stExpandSidebarButton"]').click()
        page.wait_for_timeout(600)
    btn.click()
    page.wait_for_timeout(1200)


def send(page, text, files=None):
    if files:
        page.locator('[data-testid="stChatInput"] input[type="file"]').set_input_files(files)
        page.wait_for_timeout(500)
    page.locator('[data-testid="stChatInput"] textarea').fill(text)
    page.keyboard.press("Enter")


def main():
    failures = []
    doc = Path(tempfile.mkdtemp()) / "notes.txt"
    doc.write_text("Paging divides memory into fixed-size pages. Semaphores synchronise processes.")
    servers = {"normal": start(8610, {"QA_WAIT": "1"}), "error": start(8611, {"QA_FAIL": "1"}),
               "nokey": start(8612, {"GROQ_API_KEY": ""})}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", args=["--use-fake-ui-for-media-stream",
                                                                 "--use-fake-device-for-media-stream"])
            for w, h in SIZES:
                tag = f"{w}x{h}"
                ctx = browser.new_context(viewport={"width": w, "height": h}, permissions=["microphone"])
                ctx.add_init_script(SPEECH_SPY)
                pg = ctx.new_page()
                js_errors = []
                pg.on("pageerror", lambda e: js_errors.append(str(e)))

                # --- normal: empty state, send, streamed reply, attach a file
                ready(pg, "http://localhost:8610")
                check(pg, f"{tag} empty", failures)
                pg.screenshot(path=OUT / f"{tag}_1_empty.png")
                send(pg, "Hi!")
                pg.wait_for_selector("text=Done.", timeout=20000)
                pg.wait_for_selector("text=Regenerate answer", timeout=10000)
                check(pg, f"{tag} reply", failures)
                pg.screenshot(path=OUT / f"{tag}_2_reply.png")
                new_chat(pg)
                send(pg, "What is paging?", files=str(doc))
                pg.wait_for_selector("text=Regenerate answer", timeout=20000)
                if pg.locator('[data-testid="stChatMessage"]', has_text="notes.txt").count() < 1:
                    failures.append(f"[{tag}] attachment name missing from message")
                if pg.locator('[class*="st-key-doc_"]').count() != 1:
                    failures.append(f"[{tag}] document pill missing")
                check(pg, f"{tag} attachment", failures)
                pg.screenshot(path=OUT / f"{tag}_3_attachment.png")

                # --- image generation
                new_chat(pg)
                send(pg, "Generate an image of a cozy cabin")
                pg.wait_for_selector("text=Continuing in", timeout=15000)     # rate-limit countdown is shown
                pg.screenshot(path=OUT / f"{tag}_3a_wait.png")
                pg.wait_for_selector('[data-testid="stImage"] img', timeout=20000)
                if pg.get_by_text("Continuing in").count():
                    failures.append(f"[{tag}] countdown message was not cleared")
                pg.wait_for_function("document.querySelector('[data-testid=stImage] img').naturalWidth > 0")
                pg.wait_for_selector("text=Regenerate answer", timeout=10000)
                for label in ("Download", "Prompt used"):
                    if pg.get_by_text(label).count() < 1:
                        failures.append(f"[{tag}] image message is missing '{label}'")
                if pg.locator('[data-testid="stImage"] img').evaluate("e => e.getBoundingClientRect().right") > w:
                    failures.append(f"[{tag}] image wider than the screen")
                check(pg, f"{tag} image", failures)
                pg.screenshot(path=OUT / f"{tag}_3b_image.png")

                # --- voice in -> transcript -> spoken reply (spoken exactly once), Listen button replays
                new_chat(pg)
                pg.evaluate("window.__spoken = []")
                pg.locator('[data-testid="stChatInputMicButton"]').click(); pg.wait_for_timeout(2000)
                pg.locator('[data-testid="stChatInputApproveButton"]').click()
                pg.wait_for_selector("text=Regenerate answer", timeout=30000); pg.wait_for_timeout(2500)
                if pg.get_by_text("Voice message").count() != 1:
                    failures.append(f"[{tag}] 'Voice message' label missing")
                spoken = pg.evaluate("window.__spoken || []")
                if not spoken or " ".join(spoken).count("Here is a quick") != 1 or " ".join(spoken).count("Done.") != 1:  # long replies are read in chunks, never twice
                    failures.append(f"[{tag}] reply should be spoken exactly once, was {len(spoken)}x")
                player = [f for f in pg.frames if f != pg.main_frame and f.locator("#b").count()]
                if len(player) != 1 or player[0].locator("#b").count() != 1:
                    failures.append(f"[{tag}] Listen button missing")
                else:
                    for _ in range(2):   # 1st click may just stop the reply that is still being read
                        player[0].locator("#b").click(); pg.wait_for_timeout(600)
                        if len(pg.evaluate("window.__spoken")) >= 2:
                            break
                    if len(pg.evaluate("window.__spoken")) < 2:
                        failures.append(f"[{tag}] Listen button did not start speech")
                    pg.locator('[data-testid="stChatInput"] textarea').click()   # leave state tidy
                check(pg, f"{tag} voice", failures)
                pg.screenshot(path=OUT / f"{tag}_3c_voice.png")

                # --- API error state
                ready(pg, "http://localhost:8611")
                send(pg, "Hi!")
                pg.wait_for_selector("text=Rate limit reached", timeout=15000)
                check(pg, f"{tag} api-error", failures)
                pg.screenshot(path=OUT / f"{tag}_4_error.png")

                # --- missing key state (the screenshot bug)
                ready(pg, "http://localhost:8612")
                send(pg, "Hi!")
                pg.wait_for_selector("text=Add your free Groq API key", timeout=15000)
                check(pg, f"{tag} no-key", failures)
                pg.screenshot(path=OUT / f"{tag}_5_nokey.png")
                if js_errors:
                    failures.append(f"[{tag}] JS errors: {js_errors[:2]}")
                pg.close()
            theme_scan(browser, failures)
            browser.close()
    finally:
        for p in servers.values():
            p.terminate()
    print("Screenshots:", OUT)
    if failures:
        print("\nFAILED:"); [print(" -", f) for f in failures]; sys.exit(1)
    print("ALL UI CHECKS PASSED")


if __name__ == "__main__":
    main()
