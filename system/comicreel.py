#!/usr/bin/env python3
"""Comic motion reel proof: panels pop in, objects appear on the spoken word, bubbles pop, impact shake, camera pushes to active panel."""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import artmaker as A, storyreel as S, reelmaker as rm
import soundfile as sf
W, H, FPS, SR = 1080, 1920, 30, rm.SR
FONT = "Comic Sans MS, Chalkboard SE, Marker Felt, Comic Neue, sans-serif"
DOT = '<pattern id="dt" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="13" cy="13" r="5" fill="#000" opacity=".13"/></pattern>'
PAN = {"p1": (40, 110, 1000, 470), "p2": (40, 610, 490, 450), "p3": (560, 610, 480, 450), "p4": (40, 1090, 1000, 340)}

def wrap(inner): return f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">{A.defs()}{DOT}{inner}</svg>'
def clip(k, inner):
    x, y, w, h = PAN[k]; return f'<clipPath id="cl{k}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath><g clip-path="url(#cl{k})">{inner}</g>'
def panel(k, col):
    x, y, w, h = PAN[k]
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{col}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="url(#dt)"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="none" stroke="#111" stroke-width="12"/>'
def bubble(x, y, w, h, t1, t2="", tail="l"):
    tx = x + 60 if tail == "l" else x + w - 110
    tt = (f'<text x="{x+w/2}" y="{y+h/2-6}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="46" fill="#111">{t1}</text>'
          f'<text x="{x+w/2}" y="{y+h/2+46}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="46" fill="#111">{t2}</text>') if t2 else \
         f'<text x="{x+w/2}" y="{y+h/2+16}" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="48" fill="#111">{t1}</text>'
    return (f'<path d="M{tx} {y+h-6} L{tx-24} {y+h+44} L{tx+56} {y+h-6}Z" fill="#fff" stroke="#111" stroke-width="8" stroke-linejoin="round"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34" fill="#fff" stroke="#111" stroke-width="8"/>'
            f'<rect x="{tx-18}" y="{y+h-12}" width="68" height="14" fill="#fff"/>' + tt)
def spark(x, y, s=1, c="#FFE27A"): return f'<path transform="translate({x} {y}) scale({s})" d="M0 -34 L9 -9 L34 0 L9 9 L0 34 L-9 9 L-34 0 L-9 -9Z" fill="{c}" stroke="#111" stroke-width="5"/>'
def paper(x, y, rot=0, blur=True):
    f = ' filter="url(#blur)"' if blur else ''
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#sh)"><rect x="-170" y="-110" width="340" height="220" rx="14" fill="#FBFBF4" stroke="#111" stroke-width="6"/>'
            f'<g{f}><rect x="-130" y="-62" width="260" height="14" rx="7" fill="#444"/><rect x="-130" y="-22" width="220" height="14" rx="7" fill="#444"/><rect x="-130" y="18" width="240" height="14" rx="7" fill="#444"/><rect x="-130" y="58" width="150" height="14" rx="7" fill="#444"/></g></g>')

# layers: id -> (svg, anchor(cx,cy), anim)
def layers():
    L = {}
    L["panels1"] = (panel("p1", "#FFD27A"), "p1")
    L["w1"] = (clip("p1", A.walter(300, 330, .72, "worry", look=-4)), "p1")
    L["b1"] = (bubble(540, 150, 450, 160, "Eyes acting", "strange?"), "p1")
    L["panels2"] = (panel("p2", "#8EC8FF"), "p2")
    L["eye2"] = (clip("p2", A.eye_icon(285, 860, .95, glow=False)), "p2")
    L["sp1"] = (spark(120, 700, 1.1), "p2"); L["sp2"] = (spark(440, 740, 1.4), "p2"); L["sp3"] = (spark(250, 650, 1.0, "#fff"), "p2")
    L["b2"] = (bubble(60, 640, 300, 96, "Light spots!"), "p2")
    L["panels3"] = (panel("p3", "#FFB1A8"), "p3")
    L["np3"] = (clip("p3", paper(800, 880, -4)), "p3")
    L["b3"] = (bubble(650, 650, 360, 96, "Blurry!"), "p3")
    L["glass3"] = (f'<g transform="translate(900 1010) rotate(8)" filter="url(#sh)"><g fill="rgba(255,255,255,.55)" stroke="#6B4A2B" stroke-width="9"><circle r="34"/><circle cx="84" r="34"/><path d="M34 0 Q42 -9 50 0" fill="none"/></g></g>', "p3")
    L["panels4"] = (panel("p4", "#B7F0C5"), "p4")
    L["t4"] = (f'<text x="540" y="1290" text-anchor="middle" font-family="Impact, Anton, sans-serif" font-size="118" fill="#E5342D" stroke="#111" stroke-width="14" paint-order="stroke">EYE DOCTOR!</text>'
               f'<text x="540" y="1385" text-anchor="middle" font-family="{FONT}" font-weight="900" font-size="52" fill="#111">Book it this week.</text>', "p4")
    return L

def ease_out_back(x):
    x = max(0, min(1, x)); c1, c3 = 1.9, 2.9
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def popped(img, t0, tt, kind="pop"):
    k = (tt - t0) / 0.32
    if k < 0: return None
    e = ease_out_back(k); s = max(0.01, e if kind == "pop" else 1)
    return s, min(1, k * 3)

def main(out):
    L = layers()
    lines = ["Eyes acting *strange*?", "*Light* *spots* flickering.", "Words *blurry*, even with glasses.", "See an *eye* *doctor*."]
    clips = rm.tts([l.replace("*", "") for l in lines], "am_michael", 0.92)
    segs = []; t = 0.3
    for c in clips:
        d = len(c) / SR; segs.append((t, d)); t += d + 0.45
    total = t + 1.0
    # events: layer -> time
    def wt(li, wi): return S.word_times(lines[li].replace("*", ""), segs[li][0], segs[li][1])[wi][0]
    ev = {"panels1": 0.0, "w1": 0.25, "b1": segs[0][0], "panels2": segs[1][0] - 0.4, "eye2": segs[1][0] - 0.3, "b2": segs[1][0],
          "sp1": wt(1, 0), "sp2": wt(1, 1), "sp3": wt(1, 2), "panels3": segs[2][0] - 0.4, "np3": segs[2][0] - 0.3, "b3": wt(2, 0) + .0,
          "glass3": wt(2, 3), "panels4": segs[3][0] - 0.4, "t4": wt(3, 2)}
    # raster layers
    imgs = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": W, "height": H})
        for k, (svg, pk) in L.items():
            pg.set_content(f'<body style="margin:0;background:transparent">{wrap(svg)}</body>')
            im = Image.open(__import__("io").BytesIO(pg.screenshot(omit_background=True))).convert("RGBA"); imgs[k] = im
        b.close()
    # background: paper + dark caption band
    bg = Image.new("RGBA", (W, H), (255, 244, 214, 255)); d = ImageDraw.Draw(bg)
    for yy in range(0, H, 26):
        for xx in range(0, W, 26): d.ellipse([xx + 8, yy + 8, xx + 18, yy + 18], fill=(0, 0, 0, 22))
    d.rounded_rectangle([0, 1470, W, H], radius=0, fill=(18, 24, 48, 255))
    # audio
    N = int(total * SR) + SR; vo = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
    def add(buf, s, at, g=1.0):
        a = int(at * SR); e = min(N, a + len(s)); buf[a:e] += s[:e - a] * g
    for (st, dd), c in zip(segs, clips): add(vo, c / (np.abs(c).max() + 1e-6) * .9, st)
    for k, tm in ev.items():
        if not k.startswith("panels"): add(fx, rm.sfx_pop(), tm, .35)
    add(fx, rm.sfx_ding(), ev["t4"] + .05, .5)
    m = rm.music(N / SR + 1)[:N]; venv = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same")
    mix = vo + fx + m * .10 * (1 - .7 * np.clip(venv / (venv.max() + 1e-6) * 3, 0, 1)); mix /= max(1, np.abs(mix).max() / .95)
    os.makedirs("/tmp/comic", exist_ok=True); sf.write("/tmp/comic/a.wav", mix[:int(total * SR)], SR)
    # words for captions
    allw = []
    for i, (st, dd) in enumerate(segs):
        for (tm, w), rw in zip(S.word_times(lines[i].replace("*", ""), st, dd), lines[i].split()): allw.append((tm, (w, "*" in rw)))
    chunks = S.chunk(allw); S.CAP_Y = 1650
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "/tmp/comic/a.wav",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    cent = {k: (v[0] + v[2] / 2, v[1] + v[3] / 2) for k, v in PAN.items()}
    order = ["p1", "p2", "p3", "p4"]
    for fi in range(int(total * FPS)):
        tt = fi / FPS; fr = bg.copy()
        for k, (svg, pk) in L.items():
            tm = ev[k]; r = popped(None, tm, tt, "pop")
            if not r: continue
            s, a_ = r; im = imgs[k]; cx, cy = cent[pk]
            if k.startswith("panels") or k in ("np3",):
                pass
            if k == "t4":
                shake = max(0, 1 - (tt - tm) / .5) * 14; cx += math.sin(tt * 90) * shake
                s2 = s
            ox = (0, 0)
            # float idle for objects
            fy = math.sin(tt * 2.2 + hash(k) % 7) * 4 if not k.startswith("panels") and k not in ("t4", "b1", "b2", "b3") else 0
            bx = im.getbbox()
            if not bx: continue
            crop = im.crop(bx); sw, sh = max(1, int(crop.width * s)), max(1, int(crop.height * s))
            crop = crop.resize((sw, sh), Image.BILINEAR)
            if a_ < 1: crop.putalpha(crop.getchannel("A").point(lambda v: int(v * a_)))
            bcx, bcy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            fr.alpha_composite(crop, (int(bcx - sw / 2 + (cx - cx if k != "t4" else 0) + (math.sin(tt * 90) * max(0, 1 - (tt - tm) / .5) * 14 if k == "t4" else 0)), int(bcy - sh / 2 + fy)))
        # camera push to active panel
        act = max([i for i, (st, dd) in enumerate(segs) if st - .3 <= tt] or [0])
        px, py = cent[order[act]]; z = 1.0 + .035 * S.ease((tt - (segs[act][0] - .3)) / .6)
        cw, ch = W / z, H / z; ax = W / 2 + (px - W / 2) * .2; ay = H / 2 + (py - H / 2) * .2
        x0 = min(max(ax - cw / 2, 0), W - cw); y0 = min(max(ay - ch / 2, 0), H - ch)
        fr = fr.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)
        cur = None
        for chn in chunks:
            if chn[0][0] <= tt: cur = chn
            else: break
        if cur:
            a_i = max(i for i, w in enumerate(cur) if w[0] <= tt)
            S.draw_caption(fr, [w[1] for w in cur], a_i, (tt - cur[a_i][0]) / .14, (255, 196, 0))
        ImageDraw.Draw(fr).rectangle([0, 0, int(W * tt / total), 10], fill=(229, 52, 45, 255))
        ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); print("OK", out, total)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pins/story-pilot/eyes-comic-proof.mp4")
