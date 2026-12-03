#!/usr/bin/env python3
"""Comic motion reel v2: slanted panels, shaded characters, varied object animations, page turn, modern extruded captions."""
import os, sys, math, io, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import artmaker as A, storyreel as S, reelmaker as rm
import soundfile as sf
W, H, FPS, SR = 1080, 1920, 30, rm.SR
FONT = "Comic Sans MS, Chalkboard SE, Marker Felt, Comic Neue, sans-serif"
RUBIK = os.path.join(HERE, "fonts", "Rubik-VF.ttf")
DEFS = '''<defs>
<radialGradient id="skin" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#FFD9B8"/><stop offset=".7" stop-color="#F2BE98"/><stop offset="1" stop-color="#DFA27A"/></radialGradient>
<linearGradient id="cardi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2AA7A0"/><stop offset="1" stop-color="#14656B"/></linearGradient>
<linearGradient id="hair" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4F6FA"/><stop offset="1" stop-color="#B9C2D0"/></linearGradient>
<linearGradient id="iris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4FA3FF"/><stop offset="1" stop-color="#1B4F9C"/></linearGradient>
<pattern id="dt" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="4.5" fill="#000" opacity=".12"/></pattern>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="12" stdDeviation="12" flood-color="#000" flood-opacity=".28"/></filter>
<filter id="blur"><feGaussianBlur stdDeviation="4"/></filter>
</defs>'''
def wrap(inner): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{inner}</svg>'
INK = "#2A1F24"

# ---------- characters ----------
def walter(x, y, s=1.0, mood="worry", hand=False):
    eyes = ""
    for sx in (-1, 1):
        ex = sx * 54
        if mood == "happy": eyes += f'<path d="M{ex-22} 16 Q{ex} -12 {ex+22} 16" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
        elif mood == "squint": eyes += f'<path d="M{ex-22} 12 Q{ex} 0 {ex+22} 12" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>'
        else: eyes += (f'<ellipse cx="{ex}" cy="8" rx="19" ry="23" fill="#fff"/><circle cx="{ex-4}" cy="12" r="13" fill="#6B4226"/><circle cx="{ex-4}" cy="12" r="6.5" fill="#1A0F0A"/>'
                       f'<circle cx="{ex+2}" cy="5" r="4.5" fill="#fff"/><path d="M{ex-22} -8 Q{ex} -22 {ex+22} -8" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    tilt = {"worry": 10, "squint": -6, "happy": -4}[mood]
    brows = (f'<path d="M-86 {-34+tilt} Q-56 {-52+tilt} -22 {-36-tilt}" stroke="#E9EDF3" stroke-width="15" fill="none" stroke-linecap="round"/>'
             f'<path d="M22 {-36-tilt} Q56 {-52+tilt} 86 {-34+tilt}" stroke="#E9EDF3" stroke-width="15" fill="none" stroke-linecap="round"/>')
    stache = '<path d="M-52 52 Q-30 34 0 46 Q30 34 52 52 Q30 70 0 62 Q-30 70 -52 52Z" fill="url(#hair)" stroke="#9AA6B8" stroke-width="3"/>'
    if mood == "worry": mouth = f'<path d="M-30 90 Q0 68 30 90" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    elif mood == "squint": mouth = f'<path d="M-24 86 L24 86" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
    else: mouth = f'<path d="M-44 72 Q0 132 44 72Z" fill="#8C2F39" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/><path d="M-34 74 Q0 88 34 74 L30 80 Q0 92 -30 80Z" fill="#fff"/>'
    wr = '<g stroke="#C98A63" stroke-width="4" fill="none" stroke-linecap="round" opacity=".7"><path d="M-112 14 l-14 -6 M-112 26 l-16 2"/><path d="M112 14 l14 -6 M112 26 l16 2"/><path d="M-70 100 Q-60 120 -40 124 M70 100 Q60 120 40 124"/></g>'
    gl = ('<g fill="rgba(210,235,255,.28)" stroke="#6B4A2B" stroke-width="10"><circle cx="-54" cy="8" r="42"/><circle cx="54" cy="8" r="42"/></g>'
          '<path d="M-14 4 Q0 -8 14 4" stroke="#6B4A2B" stroke-width="10" fill="none"/><path d="M-94 2 L-128 -8 M94 2 L128 -8" stroke="#6B4A2B" stroke-width="10" stroke-linecap="round"/>'
          '<path d="M-78 -14 Q-60 -26 -40 -20" stroke="#fff" stroke-width="6" fill="none" opacity=".8" stroke-linecap="round"/>')
    hnd = ('<g transform="translate(-80 150) rotate(-12)"><path d="M-40 140 Q-70 40 -30 0 L40 -10 Q74 20 52 140Z" fill="url(#cardi)"/>'
           '<rect x="-26" y="-70" width="76" height="86" rx="34" fill="url(#skin)" stroke="#C98A63" stroke-width="3"/>'
           '<path d="M-6 -66 v34 M14 -70 v38 M34 -62 v32" stroke="#C98A63" stroke-width="3" opacity=".6"/></g>') if hand else ""
    return f'''<g transform="translate({x} {y}) scale({s})" filter="url(#sh)">
<path d="M-260 1400 L-260 580 Q-260 290 -120 232 L120 232 Q260 290 260 580 L260 1400Z" fill="url(#cardi)"/>
<path d="M-120 232 L0 360 L120 232 L94 214 L-94 214Z" fill="#FFF3E0"/><path d="M-120 232 L-30 330 L-70 420 L-190 330Z M120 232 L30 330 L70 420 L190 330Z" fill="#1A7C7C"/>
<path d="M-8 360 L-8 1400 L8 1400 L8 360Z" fill="#0F5C60"/>
<g fill="#FFF3E0"><circle cx="-26" cy="440" r="11"/><circle cx="-26" cy="530" r="11"/><circle cx="-26" cy="620" r="11"/></g>
<path d="M-200 700 Q-120 740 -60 700 M200 700 Q120 740 60 700 M-190 800 Q-110 840 -50 800 M190 800 Q110 840 50 800" stroke="#0F5C60" stroke-width="5" fill="none" opacity=".35"/>
<rect x="-48" y="150" width="96" height="100" rx="32" fill="#D79A72"/><ellipse cx="0" cy="214" rx="82" ry="28" fill="#000" opacity=".14"/>
<ellipse cx="-156" cy="34" rx="28" ry="42" fill="#E3A97F"/><ellipse cx="156" cy="34" rx="28" ry="42" fill="#E3A97F"/><path d="M-160 14 Q-148 40 -160 58 M160 14 Q148 40 160 58" stroke="#C98A63" stroke-width="6" fill="none"/>
<path d="M-146 -6 Q-176 -130 -92 -178 Q0 -224 92 -178 Q176 -130 146 -6 Q158 -96 60 -148 Q0 -166 -60 -148 Q-158 -96 -146 -6Z" fill="url(#hair)"/>
<rect x="-148" y="-124" width="296" height="268" rx="132" fill="url(#skin)"/>
<path d="M-148 -42 Q-152 -156 -50 -170 Q10 -182 60 -166 Q144 -146 148 -42 Q122 -104 40 -118 Q-40 -128 -148 -42Z" fill="url(#hair)"/>
<path d="M-60 -150 Q-20 -176 30 -164 M70 -140 Q100 -120 114 -90" stroke="#fff" stroke-width="7" fill="none" opacity=".8" stroke-linecap="round"/>
<ellipse cx="-96" cy="68" rx="28" ry="16" fill="#F28C7E" opacity=".4"/><ellipse cx="96" cy="68" rx="28" ry="16" fill="#F28C7E" opacity=".4"/>
<path d="M0 20 Q-18 56 6 62 Q22 62 24 54" stroke="#C98A63" stroke-width="7" fill="none" stroke-linecap="round"/>
{wr}{brows}{eyes}{gl}{stache}{mouth}</g>{hnd and f'<g transform="translate({x} {y}) scale({s})" filter="url(#sh)">{hnd}</g>'}'''

def eye(cx, cy, s=1.0, spots=False):
    sp = ""
    if spots:
        random.seed(4)
        for _ in range(18):
            sp += f'<circle cx="{random.uniform(-180,180):.0f}" cy="{random.uniform(-80,80):.0f}" r="{random.uniform(5,16):.0f}" fill="#fff" opacity=".9"/>'
    return (f'<g transform="translate({cx} {cy}) scale({s})"><g filter="url(#sh)"><path d="M-250 0 Q0 -210 250 0 Q0 210 -250 0Z" fill="#fff" stroke="#111" stroke-width="8"/>'
            f'<circle r="112" fill="url(#iris)" stroke="#111" stroke-width="8"/><g stroke="#1B4F9C" stroke-width="3" opacity=".5">' + "".join(f'<path d="M0 0 L{110*math.cos(a/12*2*math.pi):.0f} {110*math.sin(a/12*2*math.pi):.0f}"/>' for a in range(12)) +
            f'</g><circle r="54" fill="#0A1426"/><circle cx="-34" cy="-38" r="26" fill="#fff"/><circle cx="28" cy="32" r="11" fill="#fff" opacity=".85"/></g>{sp}</g>')
def spark(x, y, s=1, c="#FFE27A"): return f'<path transform="translate({x} {y}) scale({s})" d="M0 -38 L10 -10 L38 0 L10 10 L0 38 L-10 10 L-38 0 L-10 -10Z" fill="{c}" stroke="#111" stroke-width="6" stroke-linejoin="round"/>'
def qmark(x, y, s=1, rot=0, c="#fff"): return f'<g transform="translate({x} {y}) rotate({rot}) scale({s})"><text text-anchor="middle" font-family="Impact, Anton, sans-serif" font-size="150" fill="{c}" stroke="#111" stroke-width="12" paint-order="stroke">?</text></g>'
def bubble(x, y, w, h, t1, t2="", tx=60):
    ty = (f'<text x="{x+w/2}" y="{y+h/2-6}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="48" fill="#111">{t1}</text><text x="{x+w/2}" y="{y+h/2+48}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="48" fill="#111">{t2}</text>') if t2 else f'<text x="{x+w/2}" y="{y+h/2+17}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="50" fill="#111">{t1}</text>'
    return (f'<g filter="url(#sh)"><path d="M{x+tx} {y+h-6} L{x+tx-26} {y+h+48} L{x+tx+58} {y+h-6}Z" fill="#fff" stroke="#111" stroke-width="8" stroke-linejoin="round"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="36" fill="#fff" stroke="#111" stroke-width="8"/><rect x="{x+tx-20}" y="{y+h-12}" width="70" height="14" fill="#fff"/></g>' + ty)
def paper_abc():
    t = lambda dx, c, o: f'<text x="{dx}" y="40" text-anchor="middle" font-family="Georgia, serif" font-weight="900" font-size="120" fill="{c}" opacity="{o}">ABC</text>'
    return ('<g filter="url(#sh)"><rect x="-190" y="-120" width="380" height="240" rx="14" fill="#FBFBF4" stroke="#111" stroke-width="7"/>'
            f'<g filter="url(#blur)">{t(-9,"#444",.6)}{t(9,"#444",.6)}<rect x="-140" y="62" width="280" height="12" rx="6" fill="#555"/><rect x="-140" y="86" width="200" height="12" rx="6" fill="#555"/></g></g>')
def glasses():
    return '<g filter="url(#sh)"><g fill="rgba(210,235,255,.5)" stroke="#6B4A2B" stroke-width="10"><circle cx="-46" r="38"/><circle cx="46" r="38"/></g><path d="M-8 -4 Q0 -12 8 -4" stroke="#6B4A2B" stroke-width="10" fill="none"/></g>'
def doctor():
    return ('<g filter="url(#sh)"><path d="M-240 700 L-240 360 Q-240 150 -110 100 L110 100 Q240 150 240 360 L240 700Z" fill="#fff" stroke="#9FB9C8" stroke-width="4"/><path d="M-110 100 L0 230 L110 100Z" fill="#CFE8F2"/>'
            '<rect x="-46" y="-8" width="92" height="110" rx="30" fill="#D79A72"/><circle cx="0" cy="-170" r="62" fill="#3A2A25"/>'
            '<rect x="-130" y="-120" width="260" height="262" rx="124" fill="url(#skin)"/><path d="M-130 -30 Q-124 -150 0 -160 Q124 -150 130 -30 Q70 -94 0 -86 Q-70 -94 -130 -30Z" fill="#3A2A25"/>'
            f'<ellipse cx="-50" cy="12" rx="15" ry="19" fill="{INK}"/><ellipse cx="50" cy="12" rx="15" ry="19" fill="{INK}"/><circle cx="-45" cy="6" r="5" fill="#fff"/><circle cx="55" cy="6" r="5" fill="#fff"/>'
            f'<path d="M-44 70 Q0 112 44 70Z" fill="#8C2F39" stroke="{INK}" stroke-width="6"/><ellipse cx="-86" cy="52" rx="24" ry="14" fill="#F28C7E" opacity=".4"/><ellipse cx="86" cy="52" rx="24" ry="14" fill="#F28C7E" opacity=".4"/>'
            '<path d="M-70 230 Q-120 400 -40 520" stroke="#1F8A8A" stroke-width="13" fill="none"/><circle cx="-36" cy="532" r="24" fill="#9AA3B0"/></g>')

# ---------- panels ----------
def poly(pts): return " ".join(f"{x},{y}" for x, y in pts)
def centroid(pts): return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
PANELS = {
 "p1": [(40, 110), (1040, 110), (1040, 590), (40, 640)],
 "p2": [(40, 680), (520, 652), (490, 1330), (40, 1370)],
 "p3": [(560, 650), (1040, 622), (1040, 1370), (530, 1330)],
 "p4": [(40, 110), (1040, 140), (1040, 790), (40, 750)],
 "p5": [(40, 830), (1040, 870), (1040, 1400), (40, 1360)],
}
def pframe(k, c1, c2, rays=False):
    pts = poly(PANELS[k]); cx, cy = centroid(PANELS[k]); r = ""
    if rays: r = "".join(f'<path d="M{cx} {cy} L{cx+1400*math.cos(a/14*2*math.pi):.0f} {cy+1400*math.sin(a/14*2*math.pi):.0f} L{cx+1400*math.cos((a+.5)/14*2*math.pi):.0f} {cy+1400*math.sin((a+.5)/14*2*math.pi):.0f}Z" fill="#fff" opacity=".18"/>' for a in range(14))
    return (f'<defs><linearGradient id="g{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient><clipPath id="cp{k}"><polygon points="{pts}"/></clipPath></defs>'
            f'<g filter="url(#sh)"><polygon points="{pts}" fill="url(#g{k})"/></g><g clip-path="url(#cp{k})">{r}<polygon points="{pts}" fill="url(#dt)"/></g><polygon points="{pts}" fill="none" stroke="#111" stroke-width="12" stroke-linejoin="round"/>')
def clipped(k, inner): return f'<defs><clipPath id="cc{k}"><polygon points="{poly(PANELS[k])}"/></clipPath></defs><g clip-path="url(#cc{k})">{inner}</g>'
def at(x, y, inner, s=1, rot=0): return f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">{inner}</g>'

def build():
    """layer: key -> dict(svg, page, panel, line, word, anim, idle)"""
    L = {}
    def add(k, svg, page, panel, t, anim="pop", idle="float", clip=True, anchor=None):
        L[k] = dict(svg=svg, page=page, panel=panel, t=t, anim=anim, idle=idle, anchor=anchor)
    # page 1
    add("f1", pframe("p1", "#FFC857", "#FF9F43", rays=True), 1, "p1", ("pan", 1), "pop", "none")
    add("w1", clipped("p1", walter(330, 330, .78, "worry", hand=True)), 1, "p1", ("line", 1), "slide_l", "breathe")
    add("b1", bubble(560, 150, 440, 170, "Eyes acting", "strange?"), 1, "p1", ("line", 1), "pop", "float")
    add("q1", qmark(740, 470, 1.0, -12, "#fff"), 1, "p1", ("word", 1, 2), "spin", "wobble"); add("q2", qmark(930, 420, .8, 14, "#FFE27A"), 1, "p1", ("word", 1, 2, .2), "spin", "wobble")
    add("f2", pframe("p2", "#59A5FF", "#2F6BE0", rays=True), 1, "p2", ("pan", 2), "slide_l", "none")
    add("e2", clipped("p2", eye(285, 1010, .95, spots=False)), 1, "p2", ("line", 2), "pop", "pulse")
    for i, (x, y, sc, c) in enumerate([(110, 800, 1.2, "#FFE27A"), (440, 840, 1.5, "#fff"), (250, 760, 1.0, "#FFE27A"), (380, 1210, 1.1, "#fff"), (120, 1180, .9, "#FFE27A")]):
        add(f"s{i}", spark(x, y, sc, c), 1, "p2", ("word", 2, [0, 1, 2, 3, 4][i] if False else min(i, 4)), "pop", "flicker")
    add("b2", bubble(60, 700, 330, 100, "Light spots!"), 1, "p2", ("line", 2), "slide_l", "float")
    add("f3", pframe("p3", "#FF8FA3", "#E8456B"), 1, "p3", ("pan", 3), "slide_r", "none")
    add("n3", clipped("p3", at(800, 1000, paper_abc(), 1.0, -5)), 1, "p3", ("line", 3), "slide_r", "float")
    add("g3", at(930, 1230, glasses(), 1.0, 10), 1, "p3", ("word", 3, 4), "drop", "float")
    add("b3", bubble(640, 690, 370, 100, "Blurry!", tx=250), 1, "p3", ("word", 3, 0), "pop", "float")
    # page 2
    add("f4", pframe("p4", "#BDE6FF", "#7BCB6B"), 2, "p4", ("pan", 4), "slide_r", "none")
    park = ('<circle cx="860" cy="260" r="80" fill="#FFE27A"/><path d="M40 560 Q300 460 620 520 T1040 500 V800 H40Z" fill="#6CC36B"/>'
            '<g><rect x="132" y="360" width="30" height="160" fill="#7A5A3C"/><circle cx="146" cy="330" r="110" fill="#3E9B52"/></g><g><rect x="690" y="380" width="26" height="130" fill="#7A5A3C"/><circle cx="702" cy="350" r="90" fill="#46A758"/></g>'
            '<path d="M420 800 Q470 600 560 520 L620 520 Q650 640 700 800Z" fill="#EBD7AD"/>')
    add("park", clipped("p4", park), 2, "p4", ("pan", 4), "none", "none")
    add("cur", clipped("p4", '<defs><linearGradient id="cu" x1="0" x2="1"><stop offset="0" stop-color="#05070D" stop-opacity=".98"/><stop offset=".6" stop-color="#0B1020" stop-opacity=".92"/><stop offset="1" stop-color="#0B1020" stop-opacity="0"/></linearGradient></defs><path d="M-420 100 H640 Q520 330 600 560 Q540 700 620 820 H-420Z" fill="url(#cu)"/>'), 2, "p4", ("word", 4, 3), "slide_l_big", "none")
    add("b4", bubble(560, 170, 420, 100, "Dark curtain!", tx=300), 2, "p4", ("word", 4, 2), "pop", "float")
    add("f5", pframe("p5", "#C9F2E8", "#53C9B3", rays=True), 2, "p5", ("pan", 5), "slide_r", "none")
    add("d5", clipped("p5", at(300, 1020, doctor(), .74)), 2, "p5", ("line", 5), "slide_l", "breathe")
    add("c5", f'<g filter="url(#sh)"><rect x="560" y="930" width="440" height="270" rx="34" fill="#fff" stroke="#111" stroke-width="8"/>'
              f'<text x="780" y="1020" text-anchor="middle" font-family="Impact, Anton, sans-serif" font-size="62" fill="#E5342D" stroke="#111" stroke-width="2">EYE DOCTOR</text>'
              f'<text x="780" y="1100" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="48" fill="#111">Book a checkup</text><text x="780" y="1160" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="48" fill="#E5342D">THIS WEEK</text></g>', 2, "p5", ("word", 5, 3), "pop", "shake_in")
    add("h5", f'<g transform="translate(900 960)">{"".join(spark(dx,dy,s,c) for dx,dy,s,c in [(-20,-20,1,"#FFE27A")])}</g>', 2, "p5", ("word", 5, 4), "pop", "flicker")
    return L

LINES = ["Eyes acting *strange*?", "Light *spots* flickering? Don't ignore them.", "Words *blurry*, even with new glasses?",
         "A dark *curtain* creeping in from the side?", "Never wait. Only an *eye doctor* can tell.", "Book a checkup *this week.* Save this."]
PAGE_SWITCH_LINE = 4  # index (0-based) at which page 2 starts

def eo(k):
    k = max(0, min(1, k)); return 1 - (1 - k) ** 3
def eb(x):
    x = max(0, min(1, x)); c1, c3 = 1.8, 2.8; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def caption_groups(allw):
    out, cur = [], []
    for w in allw:
        cur.append(w)
        plain = w[1][0].strip(".,?!")
        if len(cur) >= 2 or w[1][0][-1] in ".?!," or len(plain) > 5:
            out.append(cur); cur = []
    if cur:
        if out and len(cur) == 1 and len(cur[0][1][0]) <= 3 and not out[-1][-1][1][0][-1] in ".?!,": out[-1] += cur
        else: out.append(cur)
    return out

def draw_cap(fr, words, act, k, cy=1700):
    size = 150
    while True:
        f = ImageFont.truetype(RUBIK, size); f.set_variation_by_axes([900])
        d = ImageDraw.Draw(fr); txt = " ".join(w[0] for w in words).upper()
        if d.textlength(txt, font=f) <= 940 or size < 80: break
        size -= 6
    sp = d.textlength(" ", font=f) * 1.1; ws = [d.textlength(w[0].upper(), font=f) for w in words]
    total = sum(ws) + sp * (len(words) - 1); x = (W - total) / 2
    layer = Image.new("RGBA", (W, 360), (0, 0, 0, 0))
    for i, (w, key) in enumerate(words):
        wl = Image.new("RGBA", (int(ws[i]) + 160, 300), (0, 0, 0, 0)); wd = ImageDraw.Draw(wl)
        face = (255, 214, 10) if i == act else ((255, 122, 89) if key else (255, 255, 255))
        for o in range(14, 0, -1): wd.text((80, 60 + o), w.upper(), font=f, fill=(20, 8, 50, 255), stroke_width=3, stroke_fill=(20, 8, 50, 255))
        wd.text((80, 60), w.upper(), font=f, fill=face, stroke_width=3, stroke_fill=(20, 8, 50, 255))
        if i == act:
            sc = 1.0 + .22 * (1 - eo(k)); ang = 3 * (1 - eo(k)) * (1 if (len(w) % 2) else -1)
            wl = wl.resize((int(wl.width * sc), int(wl.height * sc)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
        layer.alpha_composite(wl, (int(x - 80 - (wl.width - ws[i] - 160) / 2), int(10 - (wl.height - 300) / 2)))
        x += ws[i] + sp
    sh = layer.copy(); a = sh.getchannel("A").filter(ImageFilter.GaussianBlur(10)); sh = Image.new("RGBA", sh.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * .6)))
    fr.alpha_composite(sh, (0, cy - 180 + 10)); fr.alpha_composite(layer, (0, cy - 180))

def main(out):
    L = build()
    clips = rm.tts([l.replace("*", "") for l in LINES], "am_michael", 0.92)
    segs = []; t = 0.35
    for c in clips:
        dur = len(c) / SR; segs.append((t, dur)); t += dur + 0.4
    total = t + 1.0
    def wtime(li, wi): ws = S.word_times(LINES[li].replace("*", ""), segs[li][0], segs[li][1]); return ws[min(wi, len(ws) - 1)][0]
    def ttime(spec):
        kind = spec[0]
        if kind == "pan": return {1: 0.0, 2: segs[1][0] - .5, 3: segs[2][0] - .5, 4: segs[3][0] - .5, 5: segs[4][0] - .5}[spec[1]] if spec[1] != 4 else segs[3][0] - .45
        if kind == "line": return segs[spec[1] if spec[1] <= 5 else 0][0] if False else segs[{1: 0, 2: 1, 3: 2, 5: 4}[spec[1]]][0] - (0.2 if spec[1] in (1,) else .1)
        li = {1: 0, 2: 1, 3: 2, 4: 3, 5: 5 if len(spec) > 2 and spec[2] >= 3 else 4}[spec[1]]
        wi = spec[2]; return wtime(li, wi) + (spec[3] if len(spec) > 3 else 0)
    for k, v in L.items(): v["t0"] = ttime(v["t"])
    # sparks: 5 spots across words of line 2 (0-indexed line 1): spread over words
    n_words = len(LINES[1].split())
    for i in range(5): L[f"s{i}"]["t0"] = wtime(1, 1 + i) if 1 + i < n_words else wtime(1, 1)
    L["b4"]["t0"] = wtime(3, 2); L["cur"]["t0"] = wtime(3, 3); L["d5"]["t0"] = segs[4][0] - .1
    L["c5"]["t0"] = wtime(5, 2); L["h5"]["t0"] = wtime(5, 4)
    L["f4"]["t0"] = segs[3][0] - .55; L["park"]["t0"] = segs[3][0] - .5; L["f5"]["t0"] = segs[4][0] - .5
    page_t = segs[PAGE_SWITCH_LINE - 1][0] + segs[PAGE_SWITCH_LINE - 1][1] + .05
    # raster
    imgs = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": H})
        for k, v in L.items():
            pg.set_content(f'<body style="margin:0;background:transparent">{wrap(v["svg"])}</body>')
            im = Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert("RGBA"); bx = im.getbbox()
            imgs[k] = (im.crop(bx), bx) if bx else None
        b.close()
    bg = Image.new("RGBA", (W, H), (255, 244, 214, 255)); d = ImageDraw.Draw(bg)
    for yy in range(0, H, 24):
        for xx in range(0, W, 24): d.ellipse([xx + 8, yy + 8, xx + 16, yy + 16], fill=(0, 0, 0, 18))
    band = Image.new("RGBA", (W, H - 1460), (0, 0, 0, 255)); g = np.zeros((H - 1460, W, 3), np.uint8)
    for yy in range(H - 1460): t_ = yy / (H - 1460); g[yy, :] = (int(52 - 30 * t_), int(18 - 8 * t_), int(104 - 50 * t_))
    bg.paste(Image.fromarray(g), (0, 1460))
    # audio
    N = int(total * SR) + SR; vo = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
    def add_(buf, s, at_, gn=1.0):
        a = max(0, int(at_ * SR)); e = min(N, a + len(s)); buf[a:e] += s[:e - a] * gn
    for (st, dd), c in zip(segs, clips): add_(vo, c / (np.abs(c).max() + 1e-6) * .9, st)
    for k, v in L.items():
        if not k.startswith("f") and k not in ("park",): add_(fx, rm.sfx_pop(), v["t0"], .3)
        elif k.startswith("f"): add_(fx, rm.sfx_whoosh(), v["t0"] - .05, .22)
    add_(fx, rm.sfx_whoosh(), page_t, .4); add_(fx, rm.sfx_ding(), L["c5"]["t0"] + .05, .5)
    m = rm.music(N / SR + 1)[:N]; venv = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same")
    mix = vo + fx + m * .10 * (1 - .7 * np.clip(venv / (venv.max() + 1e-6) * 3, 0, 1)); mix /= max(1, np.abs(mix).max() / .95)
    os.makedirs("/tmp/comic2", exist_ok=True); sf.write("/tmp/comic2/a.wav", mix[:int(total * SR)], SR)
    allw = []
    for i, (st, dd) in enumerate(segs):
        for (tm, w), rw in zip(S.word_times(LINES[i].replace("*", ""), st, dd), LINES[i].split()): allw.append((tm, (w, "*" in rw)))
    groups = caption_groups(allw)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "/tmp/comic2/a.wav",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    prog_end = L["c5"]["t0"]
    for fi in range(int(total * FPS)):
        tt = fi / FPS; fr = bg.copy()
        # page offsets
        pk = S.ease((tt - page_t) / .55)
        off = {1: -W * pk, 2: W * (1 - pk)}
        act_line = max([i for i, (st, dd) in enumerate(segs) if st - .1 <= tt] or [0])
        for k, v in L.items():
            if imgs[k] is None: continue
            if v["page"] == 2 and tt < page_t - .6 and v["t0"] > tt: continue
            kk = (tt - v["t0"]) / .38
            if kk < 0: continue
            if v["page"] == 1 and pk >= 1: continue
            if v["page"] == 2 and pk <= 0 and v["t0"] > tt: continue
            crop, bx = imgs[k]; anim = v["anim"]
            ax, ay = centroid(PANELS[v["panel"]])
            s = 1.0; ox = oy = 0; rot = 0; alpha = 1.0
            if anim == "pop": s = max(.01, eb(kk)); alpha = min(1, kk * 3)
            elif anim == "slide_l": ox = -(1 - eo(kk)) * 700; alpha = min(1, kk * 4)
            elif anim == "slide_r": ox = (1 - eo(kk)) * 700; alpha = min(1, kk * 4)
            elif anim == "slide_l_big": ox = -(1 - eo(min(1, (tt - v["t0"]) / .7))) * 700; alpha = 1
            elif anim == "drop": oy = -(1 - eb(kk)) * 600; alpha = min(1, kk * 4)
            elif anim == "spin": s = max(.01, eb(kk)); rot = (1 - eo(kk)) * 220; alpha = min(1, kk * 4)
            idle = v["idle"]; ph = hash(k) % 10
            if idle == "float": oy += math.sin(tt * 2.4 + ph) * 6
            elif idle == "breathe": s *= 1 + .012 * math.sin(tt * 2.0 + ph); oy += math.sin(tt * 2.0 + ph) * 4
            elif idle == "pulse": s *= 1 + .035 * math.sin(tt * 4.0)
            elif idle == "wobble": rot += math.sin(tt * 5 + ph) * 6
            elif idle == "flicker": alpha *= .55 + .45 * (math.sin(tt * 14 + ph * 2) > -.2); s *= 1 + .1 * math.sin(tt * 8 + ph)
            elif idle == "shake_in": ox += math.sin(tt * 80) * max(0, 1 - (tt - v["t0"]) / .5) * 12
            # slow push inside panel while its line is active
            if not k.startswith("f") and k != "park" and v["idle"] != "none":
                s *= 1 + .02 * min(1, max(0, (tt - v["t0"]) / 3))
            cx_, cy_ = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            vx, vy = (cx_ - ax) * s, (cy_ - ay) * s
            im = crop
            sw, sh_ = max(1, int(im.width * s)), max(1, int(im.height * s)); im = im.resize((sw, sh_), Image.BILINEAR)
            if rot: im = im.rotate(rot, expand=True, resample=Image.BILINEAR)
            if alpha < 1: im.putalpha(im.getchannel("A").point(lambda q: int(q * alpha)))
            px_ = ax + vx + ox + off[v["page"]] - im.width / 2; py_ = ay + vy + oy - im.height / 2
            if v["anim"] != "slide_l_big": pass
            fr.alpha_composite(im, (int(px_), int(py_))) if (-W < px_ < W and -H < py_ < H) else None
        # camera: push toward active panel + impact shake at CTA
        pan = {0: "p1", 1: "p2", 2: "p3", 3: "p4", 4: "p5", 5: "p5"}[act_line]
        cx_, cy_ = centroid(PANELS[pan]); zt = S.ease((tt - (segs[act_line][0] - .2)) / .7); z = 1 + .045 * zt
        ax = W / 2 + (cx_ - W / 2) * .25 * zt; ay = H / 2 + (cy_ - H / 2) * .25 * zt
        sk = max(0, 1 - (tt - L["c5"]["t0"]) / .5) * 10 if tt >= L["c5"]["t0"] else 0
        cw, ch = W / z, H / z; x0 = min(max(ax - cw / 2 + math.sin(tt * 90) * sk, 0), W - cw); y0 = min(max(ay - ch / 2 + math.cos(tt * 70) * sk, 0), H - ch)
        fr = fr.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
        cur = None
        for gp in groups:
            if gp[0][0] <= tt: cur = gp
            else: break
        if cur:
            ai = max(i for i, w in enumerate(cur) if w[0] <= tt); draw_cap(fr, [w[1] for w in cur], ai, (tt - cur[ai][0]) / .16)
        ImageDraw.Draw(fr).rectangle([0, 0, int(W * min(1, tt / total)), 10], fill=(255, 214, 10, 255))
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); print("OK", out, round(total, 1))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pins/story-pilot/eyes-comic-v2.mp4")
