"""Renders each slide of the HTML deck to PNG (1920x1080)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE = Path(__file__).resolve().parent
OUT = HERE / "output"; (OUT / "slides").mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge")
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.goto((OUT / "Smart_Chat_Presentation.html").as_uri())
    pg.evaluate("document.body.classList.add('export');document.getElementById('stage').style.transform='none';document.getElementById('stage').style.left='0';document.getElementById('stage').style.top='0'")
    n = pg.evaluate("window.__count")
    for i in range(n):
        pg.evaluate(f"window.__show({i})"); pg.wait_for_timeout(500); pg.evaluate("window.__snowOnce()"); pg.wait_for_timeout(200)
        pg.screenshot(path=OUT / "slides" / f"slide_{i+1:02d}.png")
    b.close()
print("rendered", n)
