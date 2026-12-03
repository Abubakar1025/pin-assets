import glob, os, re, sys
import markdown
from weasyprint import HTML

BOOK = sys.argv[1]
OUT = sys.argv[2]
SAMPLE = len(sys.argv) > 3

TITLE = "Stiff No More"
SUBTITLE = "The 30-Day Plan to Ease Joint Pain and Inflammation After 40"

files = sorted(glob.glob(os.path.join(BOOK, "*.md")))
md = markdown.Markdown(extensions=["tables", "attr_list", "md_in_html", "sane_lists"])

chapters_html = []
toc = []
for f in files:
    src = open(f, encoding="utf-8").read()
    src = re.sub(r'<(section|div)(\s)(?!class="plate)', r'<\1 markdown="1"\2', src)
    md.reset()
    html = md.convert(src)
    sec_id = re.search(r'id="([^"]+)"', src).group(1)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html).group(1)
    num = re.search(r'<p class="chapter-num">(.*?)</p>', html)
    toc.append((sec_id, num.group(1) if num else "", h1))
    chapters_html.append(html)

toc_html = '<section class="toc"><h1>Contents</h1><ul>' + "".join(
    f'<li><a href="#{i}"><span class="toc-num">{n}</span><span class="toc-title">{t}</span></a></li>'
    for i, n, t in toc
) + "</ul></section>"

cover = f"""
<section class="cover">
  <svg class="cover-art" viewBox="0 0 600 600" xmlns="http://www.w3.org/2000/svg">
    <circle cx="300" cy="300" r="270" fill="none" stroke="#F4EDE1" stroke-opacity="0.15" stroke-width="2"/>
    <circle cx="300" cy="300" r="215" fill="none" stroke="#F4EDE1" stroke-opacity="0.22" stroke-width="2"/>
    <circle cx="300" cy="300" r="160" fill="#C8734F"/>
    <path d="M300 420 C 300 360, 300 300, 300 230" stroke="#F4EDE1" stroke-width="7" stroke-linecap="round" fill="none"/>
    <path d="M300 330 C 250 330, 215 295, 210 245 C 260 245, 295 280, 300 330 Z" fill="#F4EDE1"/>
    <path d="M300 290 C 350 290, 385 255, 390 205 C 340 205, 305 240, 300 290 Z" fill="#E9D9C4"/>
    <path d="M300 245 C 280 225, 275 195, 300 170 C 325 195, 320 225, 300 245 Z" fill="#F4EDE1"/>
  </svg>
  <div class="cover-text">
    <p class="cover-kicker">A Practical Guide for Adults Over 40</p>
    <h1 class="cover-title">{TITLE}</h1>
    <p class="cover-sub">{SUBTITLE}</p>
    <div class="cover-rule"></div>
    <p class="cover-points">Eat &nbsp;·&nbsp; Move &nbsp;·&nbsp; Sleep &nbsp;·&nbsp; Feel Better</p>{"<p class=\"cover-badge\">Free Sample</p>" if SAMPLE else ""}
  </div>
</section>
"""

disclaimer = """
<section class="disclaimer">
<p class="disc-title">Medical Disclaimer</p>
<p>This book is for general educational purposes only. It is not medical advice and is not a substitute for diagnosis or treatment by a qualified health care provider. The information here is not intended to diagnose, treat, cure or prevent any disease.</p>
<p>Always talk with your doctor before starting a new exercise program, changing your diet, taking any dietary supplement or stopping or changing any medicine, especially if you have a medical condition, take prescription medicines or are pregnant or breastfeeding. If you have a medical emergency, call 911.</p>
<p>Results vary from person to person. The author and publisher are not responsible for any outcome from the use of the information in this book.</p>
<p class="disc-copy">© 2026. All rights reserved. No part of this book may be reproduced or shared without permission.</p>
</section>
"""

css = open(os.path.join(os.path.dirname(__file__), "style.css")).read()
doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{css}</style></head><body>
{cover}{disclaimer}{toc_html}{''.join(chapters_html)}
</body></html>"""
open(OUT.replace(".pdf", ".html"), "w").write(doc)
HTML(string=doc, base_url=".").write_pdf(OUT)
print("ok")
