#!/usr/bin/env python3
"""Flat-vector scene art for story reels (no AI generator needed). Renders 1080x1920 JPGs via Chromium."""
import sys, os, math
from playwright.sync_api import sync_playwright

SKIN, SKIN_D, HAIR, TEAL, TEAL_D, CREAM = "#F2C6A0", "#E3A97F", "#D9DEE6", "#1F8A8A", "#176B6B", "#FFF3E0"
INK = "#3B2F2F"

def defs():
    return '''<defs>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="#000" flood-opacity=".22"/></filter>
<filter id="blur"><feGaussianBlur stdDeviation="3.2"/></filter>
<filter id="soft"><feGaussianBlur stdDeviation="40"/></filter>
</defs>'''

def bg(c1, c2, shapes=""):
    return f'''<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
<rect width="1080" height="1920" fill="url(#bg)"/>{shapes}'''

def blobs(c, op=.16):
    return f'''<g opacity="{op}" fill="{c}"><circle cx="150" cy="300" r="260"/><circle cx="960" cy="900" r="320"/><circle cx="300" cy="1500" r="280"/></g>'''

def walter(cx=540, cy=720, s=1.0, mood="worry", glasses=True, look=0, arm=None):
    """Bust of Walter. cx,cy = head centre. mood: worry|squint|smile|happy"""
    brow = {"worry": (-9, 9), "squint": (4, -4), "smile": (-4, 4), "happy": (-6, 6)}[mood]
    if mood == "worry":
        mouth = f'<path d="M-34 78 Q0 52 34 78" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
    elif mood == "squint":
        mouth = f'<path d="M-26 74 L26 74" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
    else:
        mouth = f'<path d="M-46 64 Q0 126 46 64 Z" fill="#fff" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>'
    eyes = ""
    for sx in (-1, 1):
        ex = sx * 52
        if mood == "squint":
            eyes += f'<path d="M{ex-22} 12 Q{ex} -2 {ex+22} 12" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
        elif mood == "happy":
            eyes += f'<path d="M{ex-20} 14 Q{ex} -10 {ex+20} 14" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
        else:
            eyes += f'<ellipse cx="{ex}" cy="8" rx="17" ry="20" fill="#fff"/><circle cx="{ex+look}" cy="10" r="10" fill="{INK}"/><circle cx="{ex+look+3}" cy="6" r="3.5" fill="#fff"/>'
    brows = f'<path d="M-78 {-26+brow[0]} Q-52 {-40+brow[0]} -26 {-26-brow[0]}" stroke="#9AA3B0" stroke-width="11" fill="none" stroke-linecap="round"/><path d="M26 {-26-brow[1]} Q52 {-40-brow[1]} 78 {-26+brow[1]}" stroke="#9AA3B0" stroke-width="11" fill="none" stroke-linecap="round"/>'
    gl = ""
    if glasses:
        gl = f'<g fill="rgba(255,255,255,.22)" stroke="#6B4A2B" stroke-width="9"><circle cx="-52" cy="8" r="38"/><circle cx="52" cy="8" r="38"/></g><path d="M-14 6 Q0 -4 14 6" stroke="#6B4A2B" stroke-width="9" fill="none"/><path d="M-90 4 L-122 -6 M90 4 L122 -6" stroke="#6B4A2B" stroke-width="9" stroke-linecap="round"/>'
    return f'''<g transform="translate({cx} {cy}) scale({s})" filter="url(#sh)">
<path d="M-250 1300 L-250 560 Q-250 270 -120 215 L120 215 Q250 270 250 560 L250 1300 Z" fill="{TEAL}"/>
<path d="M-120 215 L0 340 L120 215 L90 205 L-90 205 Z" fill="{CREAM}"/>
<path d="M-8 340 L-8 1300 L8 1300 L8 340Z" fill="{TEAL_D}"/>
<circle cx="-22" cy="420" r="9" fill="{CREAM}"/><circle cx="-22" cy="500" r="9" fill="{CREAM}"/><circle cx="-22" cy="580" r="9" fill="{CREAM}"/>
<rect x="-46" y="150" width="92" height="90" rx="30" fill="{SKIN_D}"/>
<ellipse cx="-152" cy="30" rx="26" ry="38" fill="{SKIN_D}"/><ellipse cx="152" cy="30" rx="26" ry="38" fill="{SKIN_D}"/>
<path d="M-140 -10 Q-170 -120 -90 -170 Q0 -215 90 -170 Q170 -120 140 -10 Q150 -90 60 -140 Q0 -160 -60 -140 Q-150 -90 -140 -10Z" fill="{HAIR}"/>
<rect x="-146" y="-120" width="292" height="260" rx="130" fill="{SKIN}"/>
<path d="M-146 -40 Q-150 -150 -50 -165 Q10 -176 60 -160 Q140 -140 146 -40 Q120 -100 40 -112 Q-40 -122 -146 -40Z" fill="{HAIR}"/>
<ellipse cx="-92" cy="62" rx="26" ry="15" fill="#F29C8A" opacity=".45"/><ellipse cx="92" cy="62" rx="26" ry="15" fill="#F29C8A" opacity=".45"/>
<path d="M0 22 Q-14 52 4 56" stroke="{SKIN_D}" stroke-width="8" fill="none" stroke-linecap="round"/>
{brows}{eyes}{gl}{mouth}</g>'''

def eye_icon(cx, cy, s=1.0, iris="#2F80ED", spots=False, glow=True):
    sp = ""
    if spots:
        import random; random.seed(4)
        for _ in range(16):
            x, y, r = random.uniform(-170, 170), random.uniform(-90, 90), random.uniform(5, 17)
            sp += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#fff" opacity=".9"/>'
    g = '<circle r="300" fill="#fff" opacity=".12" filter="url(#soft)"/>' if glow else ""
    return f'''<g transform="translate({cx} {cy}) scale({s})">{g}<g filter="url(#sh)">
<path d="M-250 0 Q0 -210 250 0 Q0 210 -250 0Z" fill="#fff"/>
<circle r="108" fill="{iris}"/><circle r="108" fill="none" stroke="#1B4F9C" stroke-width="8"/>
<circle r="52" fill="#0E1B33"/><circle cx="-30" cy="-34" r="24" fill="#fff"/><circle cx="26" cy="30" r="10" fill="#fff" opacity=".8"/></g>{sp}</g>'''

def sun_window(x, y):
    return f'''<g transform="translate({x} {y})"><rect width="360" height="440" rx="26" fill="#BDE6FF"/><circle cx="260" cy="110" r="64" fill="#FFE27A"/>
<path d="M0 330 Q120 260 240 320 T360 300 V440 H0Z" fill="#9BD38E"/><rect width="360" height="440" rx="26" fill="none" stroke="#fff" stroke-width="18"/><path d="M180 0V440M0 220H360" stroke="#fff" stroke-width="14"/></g>'''

def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">{defs()}{body}</svg>'

def scene1():
    return svg(bg("#FFE9C7", "#F6B58A", blobs("#fff", .35)) + sun_window(60, 200) +
      '<rect x="0" y="1210" width="1080" height="710" fill="#C98B5B"/><rect x="0" y="1210" width="1080" height="30" fill="#B07548"/>' +
      walter(480, 720, 1.2, "worry", look=-6) + eye_icon(860, 760, .5, glow=False) +
      '<g transform="translate(250 900) rotate(-20)" filter="url(#sh)"><g fill="none" stroke="#6B4A2B" stroke-width="9"><circle cx="0" cy="0" r="38" fill="rgba(255,255,255,.3)"/><circle cx="100" cy="0" r="38" fill="rgba(255,255,255,.3)"/><path d="M38 0 Q50 -10 62 0"/></g></g>')

def scene2():
    return svg(bg("#13306B", "#2F80ED", blobs("#7FB6FF", .3)) + eye_icon(540, 700, 1.9, spots=True) +
      '<g fill="#FFE27A">' + "".join(f'<path transform="translate({x} {y}) scale({s})" d="M0 -30 L8 -8 L30 0 L8 8 L0 30 L-8 8 L-30 0 L-8 -8Z"/>' for x, y, s in [(140, 340, 1.2), (940, 300, .9), (900, 1000, 1.1), (170, 1000, .8)]) + '</g>')

def scene3():
    lines = "".join(f'<rect x="{80+ (i%2)*10}" y="{790+i*34}" width="{400-(i*17)%90}" height="16" rx="8" fill="#555"/>' for i in range(7))
    paper = f'''<g transform="translate(300 1050) rotate(-4)" filter="url(#sh)"><rect width="520" height="360" rx="14" fill="#FBFBF4"/>
<g filter="url(#blur)" transform="translate(-60 -770)">{lines}</g><rect x="40" y="30" width="200" height="40" rx="8" fill="#888" filter="url(#blur)"/></g>'''
    return svg(bg("#E8F0FF", "#9DB8E8", blobs("#fff", .45)) + '<rect y="1320" width="1080" height="600" fill="#7A5A3C"/>' +
      walter(540, 640, 1.2, "squint", look=0) + paper +
      '<g fill="none" stroke="#FF5A4F" stroke-width="14" stroke-linecap="round"><path d="M130 520 L190 500 M120 600 L195 600 M130 680 L190 700"/><path d="M950 520 L890 500 M960 600 L885 600 M950 680 L890 700"/></g>')

def scene4():
    trees = "".join(f'<g transform="translate({x} {y})"><rect x="-18" y="0" width="36" height="180" fill="#7A5A3C"/><circle cy="-30" r="{r}" fill="#46A758"/><circle cx="-50" cy="20" r="{r*.6}" fill="#3C9450"/></g>' for x, y, r in [(150, 800, 150), (900, 760, 170), (640, 900, 110)])
    park = f'''<rect width="1080" height="1920" fill="#BDE6FF"/><circle cx="800" cy="300" r="90" fill="#FFE27A"/>
<path d="M0 1000 Q300 880 600 960 T1080 920 V1920 H0Z" fill="#7BCB6B"/>{trees}
<path d="M420 1920 Q500 1400 620 1000 L680 1000 Q700 1400 860 1920Z" fill="#E8D3A9"/>'''
    curtain = '''<linearGradient id="cur" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#05070D" stop-opacity=".98"/><stop offset=".55" stop-color="#0A0F1A" stop-opacity=".92"/><stop offset="1" stop-color="#0A0F1A" stop-opacity="0"/></linearGradient><path d="M0 0 H560 Q420 500 520 960 Q440 1400 540 1920 H0Z" fill="url(#cur)"/>'''
    return svg(park + curtain + eye_icon(850, 380, .42, glow=False))

def scene5():
    chart = '<g transform="translate(640 330)" filter="url(#sh)"><rect width="340" height="560" rx="22" fill="#fff"/>' + "".join(f'<rect x="{170-w/2}" y="{50+i*88}" width="{w}" height="{h}" rx="6" fill="#222"/>' for i, (w, h) in enumerate([(150, 70), (120, 56), (90, 42), (66, 30), (44, 20), (28, 12)])) + '</g>'
    doc = f'''<g transform="translate(330 900)" filter="url(#sh)"><path d="M-230 1100 L-230 900 Q-230 560 -110 500 L110 500 Q230 560 230 900 L230 1100Z" fill="#fff"/>
<path d="M-110 500 L0 620 L110 500Z" fill="#CFE8F2"/><rect x="-42" y="410" width="84" height="100" rx="28" fill="{SKIN_D}"/>
<path d="M-130 330 Q-150 130 0 120 Q150 130 130 330Z" fill="#3A2A25"/><circle cx="0" cy="105" r="62" fill="#3A2A25"/>
<rect x="-128" y="190" width="256" height="260" rx="120" fill="#E8B48C"/>
<path d="M-128 270 Q-120 160 0 150 Q120 160 128 270 Q60 205 0 215 Q-60 205 -128 270Z" fill="#3A2A25"/>
<ellipse cx="-48" cy="320" rx="14" ry="17" fill="{INK}"/><ellipse cx="48" cy="320" rx="14" ry="17" fill="{INK}"/>
<path d="M-40 385 Q0 425 40 385" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>
<path d="M-16 560 Q-80 700 -10 780" stroke="#1F8A8A" stroke-width="12" fill="none"/><circle cx="-10" cy="790" r="22" fill="#9AA3B0"/></g>'''
    return svg(bg("#DFF5F2", "#8FD3CB", blobs("#fff", .5)) + '<rect y="1380" width="1080" height="540" fill="#B6E3DC"/>' + chart + doc +
      walter(840, 1180, .6, "happy") + '<g transform="translate(540 220)" fill="#1F8A8A"><rect x="-26" y="-60" width="52" height="120" rx="12"/><rect x="-60" y="-26" width="120" height="52" rx="12"/></g>')

def scene6():
    hearts = "".join(f'<path transform="translate({x} {y}) scale({s})" d="M0 20 C-60 -30 -30 -70 0 -35 C30 -70 60 -30 0 20Z" fill="#FF5A7A" opacity=".9"/>' for x, y, s in [(880, 380, 1.5), (200, 500, 1.0), (940, 760, 1.0), (170, 880, 1.3)])
    phone = '<g transform="translate(640 880) rotate(14)" filter="url(#sh)"><rect width="190" height="340" rx="34" fill="#222"/><rect x="14" y="30" width="162" height="280" rx="16" fill="#9BE0FF"/><circle cx="95" cy="145" r="40" fill="#fff" opacity=".9"/><path d="M80 145 L110 145" stroke="#1F8A8A" stroke-width="10"/></g>'
    return svg(bg("#FFE0E8", "#FFB48A", blobs("#fff", .4)) + hearts + walter(480, 700, 1.2, "happy") + phone +
      '<g transform="translate(560 1040) rotate(14)" fill="' + SKIN + '"><rect x="0" y="0" width="150" height="110" rx="45"/></g>')

SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]

def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1920})
        for i, f in enumerate(SCENES, 1):
            pg.set_content(f'<body style="margin:0">{f()}</body>')
            pg.screenshot(path=os.path.join(outdir, f"{i}.png")); print("ok", i)
        b.close()

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "art/eyes-story")
