"""Builds the 1200x630 link-preview image (public/og/arc-share.jpg) from the first concept B desktop journey frame.

Lays the render out with the site's own type (Big Shoulders Display and Hanken Grotesk from Google Fonts) and the
concept B colours in headless Chromium, and saves a JPEG screenshot.
Run with the webapp-testing Python (Playwright):  python design/share/make_share.py [source.webp]

index.html points og:image at arc-share.jpg?v=<n>; raise n after remaking the image, because link previews and the
week-long /og/* cache keep the old picture under an unchanged address.
"""
import base64, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "public/renders-b/journey/desktop/000.webp"
OUT = ROOT / "public/og/arc-share.jpg"

img = "data:image/webp;base64," + base64.b64encode(SRC.read_bytes()).decode()
# Colours from src/styles.css: --night, --paper, --haze, --amber.
HTML = f"""<!doctype html><html><head>
<link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@500;600&family=Hanken+Grotesk:wght@400;500&display=block" rel="stylesheet">
<style>
  html, body {{ margin: 0; width: 1200px; height: 630px; overflow: hidden; background: #090c12; }}
  .frame {{ position: absolute; inset: 0 0 0 48px; background: url({img}) no-repeat; background-size: 1152px 720px;
           background-position: 0 -40px;
           -webkit-mask-image: linear-gradient(90deg, transparent, #000 160px); }}
  .shade {{ position: absolute; inset: 0;
           background: linear-gradient(90deg, rgba(9,12,18,.94) 0%, rgba(9,12,18,.78) 30%, rgba(9,12,18,0) 56%),
                       linear-gradient(0deg, rgba(9,12,18,.55) 0%, rgba(9,12,18,0) 22%); }}
  .mark {{ position: absolute; left: 68px; top: 54px; font: 500 34px/1 'Big Shoulders Display';
          letter-spacing: .08em; color: #eef1f5; }}
  .copy {{ position: absolute; left: 68px; top: 0; bottom: 0; display: flex; flex-direction: column;
          justify-content: center; color: #eef1f5; }}
  h1 {{ margin: 0; font: 500 112px/.88 'Big Shoulders Display'; letter-spacing: -.008em; }}
  p {{ margin: 30px 0 0; font: 400 26px/1.35 'Hanken Grotesk'; color: #9fb2cc; }}
  .note {{ position: absolute; left: 68px; bottom: 48px; display: flex; align-items: center; gap: 14px;
          font: 400 18px/1 'Hanken Grotesk'; color: #9fb2cc; }}
  .note i {{ width: 28px; height: 3px; border-radius: 2px; background: #ff8a3d; }}
</style></head><body>
  <div class="frame"></div><div class="shade"></div>
  <div class="mark">ARC</div>
  <div class="copy"><h1>A controller<br>sculpted<br>in layers.</h1><p>An original controller concept.</p></div>
  <div class="note"><i></i>A design study. Not a real product.</div>
</body></html>"""

OUT.parent.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=["--disable-gpu"])
    page = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(HTML, wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT), type="jpeg", quality=86)
    b.close()
print(OUT, OUT.stat().st_size // 1024, "KB")
