#!/usr/bin/env python3
"""Reel engine v2: voiceover + kinetic captions + animated graphics + SFX + music.

Usage: python3 system/reelmaker.py plans/<batch>.json [pin_id ...]
Renders every pin with type "video" (or the ids given) to pins/<batch>/<id>.mp4 + <id>-cover.jpg (1080x1920, 30fps).

Needs (setup.sh installs): kokoro-onnx soundfile cairosvg, Kokoro model files in ~/tts, Twemoji SVGs in ~/icons/package.
Optional plan fields per pin: "voice" (default af_heart), "icons" (twemoji codes for hook + each item),
"vo" (list of lines: hook, each item, cta) to override the auto script.
"""
import json, os, sys, math, subprocess, functools, re, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS = os.path.join(ROOT, "system")
HOME = os.path.expanduser("~")
TTS_DIR = os.environ.get("TTS_DIR", "/home/claude/tts")
EMOJI_DIR = os.environ.get("EMOJI_DIR", "/home/claude/icons/package")
W, H, FPS, SR = 1080, 1920, 30, 24000
SAGE, SAGE_D, TERRA, CREAM, INK = (63, 87, 68), (42, 58, 46), (200, 115, 79), (250, 246, 238), (42, 58, 46)

def font(name, size, var=None):
    f = ImageFont.truetype(os.path.join(SYS, "fonts", name), size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

@functools.lru_cache(None)
def F(kind, size):
    return font("Lora.ttf", size, "Bold") if kind == "serif" else font("SourceSans3.ttf", size, kind)

@functools.lru_cache(None)
def emoji(code, size):
    import cairosvg, io
    p = os.path.join(EMOJI_DIR, f"{code}.svg")
    png = cairosvg.svg2png(url=p, output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")

# ---------- easing ----------
def clamp(x): return max(0.0, min(1.0, x))
def out_back(x, s=1.70158):
    x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def out_cubic(x): x = clamp(x) - 1; return x * x * x + 1
def prog(t, start, dur): return clamp((t - start) / dur) if dur > 0 else 1.0

# ---------- audio ----------
def tts(lines, voice, speed):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(TTS_DIR, "kokoro-v1.0.onnx"), os.path.join(TTS_DIR, "voices-v1.0.bin"))
    out = []
    for ln in lines:
        s, sr = k.create(ln, voice=voice, speed=speed, lang="en-us")
        s = np.asarray(s, dtype=np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]
        if len(nz): s = s[max(0, nz[0] - 600): nz[-1] + 1200]
        out.append(s)
    return out

def env(n, a, r):
    e = np.ones(n, np.float32); a = min(a, n); r = min(r, n)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e

def sfx_pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 25) + 300
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 40) * 0.5).astype(np.float32)

def sfx_whoosh():
    n = int(0.45 * SR); rng = np.random.default_rng(1)
    noise = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, np.float32); y = 0.0
    for i in range(n):  # sweeping one-pole low-pass
        a = 0.02 + 0.25 * math.sin(math.pi * i / n)
        y += a * (noise[i] - y); out[i] = y
    return out * np.sin(np.linspace(0, np.pi, n)).astype(np.float32) * 0.9

def sfx_ding():
    n = int(1.0 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1046 * t) + 0.5 * np.sin(2 * np.pi * 1568 * t) + 0.25 * np.sin(2 * np.pi * 2093 * t)
    return (s * np.exp(-t * 4) * 0.25).astype(np.float32)

def sfx_tick():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 150) * 0.25).astype(np.float32)

def music(seconds):
    """Soft lo-fi pad + gentle pulse, 84 bpm, C - Am - F - G."""
    n = int(seconds * SR); t = np.arange(n) / SR
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    beat = 60 / 84; bar = beat * 4
    out = np.zeros(n, np.float32)
    for i in range(int(seconds / bar) + 1):
        c = chords[i % 4]; s0 = int(i * bar * SR); s1 = min(n, int((i + 1) * bar * SR) + int(0.4 * SR))
        if s0 >= n: break
        tt = t[s0:s1] - t[s0]
        pad = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt + 0.5) for f in c) / 6
        bass = 0.5 * np.sin(2 * np.pi * c[0] / 2 * tt)
        e = env(len(tt), int(0.35 * SR), int(0.5 * SR))
        out[s0:s1] += ((pad + bass) * e).astype(np.float32)
    # soft pulse on each beat
    for b in range(int(seconds / beat) + 1):
        s0 = int(b * beat * SR); m = int(0.18 * SR)
        if s0 + m >= n: break
        tt = np.arange(m) / SR
        out[s0:s0 + m] += (np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 22) * 0.6).astype(np.float32)
        if b % 2 == 1:
            hat = np.random.default_rng(b).standard_normal(int(0.04 * SR)).astype(np.float32) * np.exp(-np.arange(int(0.04 * SR)) / SR * 90).astype(np.float32)
            out[s0:s0 + len(hat)] += hat * 0.05
    return out / (np.abs(out).max() + 1e-6)

# ---------- script ----------
def build_script(p):
    if p.get("vo"):
        lines = p["vo"]
    else:
        lines = [f'{p["headline"]} {p.get("sub", "")}'.strip()]
        for i, it in enumerate(p.get("items", []), 1):
            main, _, small = it.partition("|")
            lines.append(f"{['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven'][i - 1]}. {main.strip()}. {small.strip()}".strip().rstrip(".") + ".")
        lines.append(p.get("vo_close", "Save this pin so you don't forget, and grab my free guide at the link."))
    return lines

DEFAULT_ICONS = {"joint": "1f9b5", "sleep": "1f319", "stress": "1f9d8", "gut": "1f957", "energy": "26a1",
                 "emotional": "1f36b", "habits": "1f33f", "psychology": "1f9e0"}

# ---------- drawing helpers ----------
def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= maxw or not cur: cur = test
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def fit_lines(draw, text, kind, start, maxw, maxlines):
    size = start
    while size > 40:
        f = F(kind, size); ls = wrap(draw, text, f, maxw)
        if len(ls) <= maxlines: return f, ls
        size -= 6
    f = F(kind, size); return f, wrap(draw, text, f, maxw)

THEMES = {
    "sage":  dict(top=(250, 246, 238), bot=(232, 239, 228), ink=(42, 58, 46), acc=(200, 115, 79), brand=(63, 87, 68), muted=(90, 105, 92), track=(220, 228, 216), stroke=(255, 255, 255), blobs=[(190, 214, 192), (244, 205, 186), (214, 228, 205), (246, 222, 200)]),
    "night": dict(top=(22, 30, 54), bot=(44, 40, 86), ink=(245, 243, 255), acc=(255, 183, 77), brand=(200, 205, 240), muted=(190, 196, 225), track=(60, 66, 104), stroke=(22, 30, 54), blobs=[(90, 80, 170), (60, 110, 180), (120, 80, 160), (70, 90, 150)]),
    "peach": dict(top=(255, 240, 230), bot=(252, 214, 196), ink=(74, 42, 32), acc=(226, 88, 70), brand=(140, 80, 60), muted=(120, 85, 70), track=(245, 210, 195), stroke=(255, 255, 255), blobs=[(255, 200, 170), (255, 225, 190), (250, 180, 160), (255, 215, 200)]),
    "mint":  dict(top=(246, 252, 249), bot=(214, 242, 232), ink=(16, 70, 64), acc=(0, 150, 136), brand=(16, 90, 80), muted=(60, 110, 100), track=(200, 232, 222), stroke=(255, 255, 255), blobs=[(170, 230, 210), (200, 240, 225), (160, 220, 230), (220, 245, 200)]),
}
STYLE_KEYS = {"theme": list(THEMES), "caption": ["color", "box"], "entry": ["slide", "drop", "zoom"]}

def pick_style(p):
    import hashlib
    st = dict(p.get("style", {}))
    h = int(hashlib.md5(p["id"].encode()).hexdigest(), 16)
    for i, (k, opts) in enumerate(STYLE_KEYS.items()):
        st.setdefault(k, opts[(h >> (i * 4)) % len(opts)])
    if p.get("board") == "sleep" and "style" not in p: st["theme"] = "night"
    return st

def make_bg(th):
    y = np.linspace(0, 1, H)[:, None]
    top, bot = np.array(th["top"], np.float32), np.array(th["bot"], np.float32)
    g = top * (1 - y)[..., None] + bot * y[..., None]
    g = np.repeat(g, W, axis=1)
    return Image.fromarray(g.astype(np.uint8), "RGB")

@functools.lru_cache(None)
def blob(r, color, alpha):
    im = Image.new("RGBA", (r * 2 + 80, r * 2 + 80), color + (0,))
    ImageDraw.Draw(im).ellipse((40, 40, 40 + 2 * r, 40 + 2 * r), fill=color + (alpha,))
    return im.filter(ImageFilter.GaussianBlur(30))

@functools.lru_cache(None)
def card(wd, ht):
    sh = Image.new("RGBA", (wd + 120, ht + 120), (42, 58, 46, 0))
    ImageDraw.Draw(sh).rounded_rectangle((60, 75, 60 + wd, 75 + ht), 60, fill=(42, 58, 46, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    ImageDraw.Draw(sh).rounded_rectangle((60, 60, 60 + wd, 60 + ht), 60, fill=(255, 255, 255, 255))
    return sh

def paste_scaled(base, im, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01: return
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    im2 = im.resize((w, h), Image.BICUBIC)
    if alpha < 1:
        a = im2.getchannel("A").point(lambda v: int(v * alpha)); im2.putalpha(a)
    base.alpha_composite(im2, (int(cx - w / 2), int(cy - h / 2)))

def text_layer(lines, fnt, color, spacing=1.12, align="center", width=W):
    lh = int(fnt.size * spacing)
    im = Image.new("RGBA", (width, lh * len(lines) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=fnt)
        x = (width - tw) / 2 if align == "center" else 0
        d.text((x, i * lh), ln, font=fnt, fill=color)
    return im

# ---------- reel ----------
def render(p, batch):
    voice, speed = p.get("voice", "af_heart"), p.get("speed", 1.0)
    st = pick_style(p); th = THEMES[st["theme"]]
    SAGE_D, TERRA, SAGE, MUTED, TRACK, STROKE = th["ink"], th["acc"], th["brand"], th["muted"], th["track"], th["stroke"]
    print("style", st)
    lines = build_script(p)
    clips = tts(lines, voice, speed)
    items = p.get("items", [])
    icons = p.get("icons") or [DEFAULT_ICONS.get(p["board"], "1f33f")] * (len(items) + 2)
    while len(icons) < len(items) + 2: icons.append(icons[-1])
    # timeline: [hook, item1..n, cta]
    gap = 0.45
    segs, t = [], 0.35
    for i, c in enumerate(clips):
        d = len(c) / SR
        segs.append({"start": t, "vo": t + 0.15, "dur": d, "end": t + 0.15 + d + gap, "text": lines[i]})
        t = segs[-1]["end"]
    total = t + 1.2
    segs[-1]["end"] = total
    # ---- audio mix ----
    N = int(total * SR) + SR
    vo = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
    def add(buf, s, at, g=1.0):
        a = int(at * SR); e = min(N, a + len(s)); buf[a:e] += s[: e - a] * g
    for sg, c in zip(segs, clips):
        add(vo, c / (np.abs(c).max() + 1e-6) * 0.9, sg["vo"])
    add(fx, sfx_whoosh(), 0.05, 0.6)
    for i, sg in enumerate(segs[1:-1], 1):
        add(fx, sfx_whoosh(), sg["start"] - 0.05, 0.45); add(fx, sfx_pop(), sg["start"] + 0.18, 0.8); add(fx, sfx_tick(), sg["start"] + 0.45, 0.8)
    add(fx, sfx_ding(), segs[-1]["start"] + 0.1, 0.9)
    m = music(N / SR + 1)[:N]
    venv = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same")
    duck = 1 - 0.65 * np.clip(venv / (venv.max() + 1e-6) * 3, 0, 1)
    mix = vo + fx * 0.8 + m * 0.13 * duck
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    tmpdir = f"/tmp/reel_{p['id']}"; os.makedirs(tmpdir, exist_ok=True)
    import soundfile as sf
    sf.write(f"{tmpdir}/a.wav", mix[: int(total * SR)], SR)
    # caption words with estimated timing
    words = []
    for sg in segs:
        ws = sg["text"].split(); wts = [len(re.sub(r"\W", "", w)) + 2 for w in ws]; tot = sum(wts); acc = 0
        for w, wt in zip(ws, wts):
            words.append((sg["vo"] + sg["dur"] * acc / tot, w, segs.index(sg))); acc += wt
    # chunk words into groups of <= 3 for kinetic captions
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w[1].endswith((".", "?", ",", "!")):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    # ---- static assets ----
    bg = make_bg(th)
    dummy = ImageDraw.Draw(bg)
    bc = th["blobs"]; blobs = [(blob(260, bc[0], 120), 160, 420, 0.35, 0), (blob(210, bc[1], 130), 920, 1450, 0.28, 2), (blob(150, bc[2], 120), 880, 300, 0.4, 4), (blob(120, bc[3], 110), 140, 1700, 0.5, 1)]
    kick_f = F("Black", 38); brand_f = F("Bold", 34); num_f = F("Black", 92); cap_f = F("Black", 92)
    hook_font, hook_lines = fit_lines(dummy, p["headline"], "serif", 120, 940, 3)
    hook_layer = text_layer(hook_lines, hook_font, SAGE_D)
    sub_layer = text_layer(wrap(dummy, p.get("sub", ""), F("SemiBold", 50), 900), F("SemiBold", 50), MUTED) if p.get("sub") else None
    item_layers = []
    for it in items:
        main = it.split("|")[0].strip()
        f, ls = fit_lines(dummy, main, "serif", 92, 920, 2)
        small = it.split("|")[1].strip() if "|" in it else ""
        item_layers.append((text_layer(ls, f, SAGE_D), text_layer(wrap(dummy, small, F("SemiBold", 46), 900), F("SemiBold", 46), MUTED) if small else None))
    cta1 = text_layer([p.get("end_title", "Save this pin")], F("serif", 110), SAGE_D)
    cta2 = text_layer(wrap(dummy, p.get("cta_line", "Free guide at the link"), F("Black", 64), 900), F("Black", 64), (255, 255, 255))
    em_big = [emoji(c, 330) for c in icons]
    pin_em = emoji(p.get("end_icon", "1f4cc"), 150)
    # ---- frames ----
    out = os.path.join(ROOT, "pins", batch, p["id"] + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", f"{tmpdir}/a.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    nframes = int(total * FPS)
    cover_saved = False
    for fi in range(nframes):
        t = fi / FPS
        fr = bg.copy().convert("RGBA")
        for b, x, y, sp, ph in blobs:
            fr.alpha_composite(b, (int(x - b.width / 2 + 40 * math.sin(t * sp + ph)), int(y - b.height / 2 + 30 * math.cos(t * sp * 0.8 + ph))))
        d = ImageDraw.Draw(fr)
        si = max(i for i, sg in enumerate(segs) if t >= sg["start"] or i == 0)
        sg = segs[si]; lt = t - sg["start"]
        # header: brand + progress
        d.text((70, 92), p.get("brand", "Daily Health Guide"), font=brand_f, fill=SAGE)
        d.rounded_rectangle((70, 150, W - 70, 162), 6, fill=TRACK)
        d.rounded_rectangle((70, 150, 70 + int((W - 140) * clamp(t / total)), 162), 6, fill=TERRA)
        # kicker pill
        kick = p.get("kicker", "").upper() if si == 0 or si == len(segs) - 1 else f"{p.get('kicker', '').upper()}  {si}/{len(items)}"
        kw = d.textlength(kick, font=kick_f) + 60; kx = (W - kw) / 2; ka = out_cubic(prog(lt, 0, 0.3))
        d.rounded_rectangle((kx, 210 - 20 * (1 - ka), kx + kw, 280 - 20 * (1 - ka)), 35, fill=TERRA)
        d.text((kx + 30, 222 - 20 * (1 - ka)), kick, font=kick_f, fill="white")
        if si == 0:  # HOOK
            s = out_back(prog(lt, 0.0, 0.5))
            paste_scaled(fr, hook_layer, W / 2, 400 + hook_layer.height / 2, 0.6 + 0.4 * s, clamp(s * 1.5))
            if sub_layer: paste_scaled(fr, sub_layer, W / 2, 430 + hook_layer.height + sub_layer.height / 2, 1, out_cubic(prog(lt, 0.5, 0.4)))
            es = out_back(prog(lt, 0.35, 0.6)); fl = 14 * math.sin(t * 2.2)
            paste_scaled(fr, card(480, 480), W / 2, 1130 + fl, es)
            paste_scaled(fr, em_big[0], W / 2, 1130 + fl, es * 0.95)
        elif si < len(segs) - 1:  # ITEM
            i = si - 1; tl, sl = item_layers[i]
            slide = out_cubic(prog(lt, 0.0, 0.45))
            cx = W / 2 + ((1 - slide) * 300 if st["entry"] == "slide" else 0)
            ey = -(1 - slide) * 400 if st["entry"] == "drop" else 0
            es = out_back(prog(lt, 0.1, 0.55)); fl = 12 * math.sin(t * 2.4) + ey
            if st["entry"] == "zoom": es = out_back(prog(lt, 0.0, 0.7), 2.6)
            paste_scaled(fr, card(500, 500), cx, 640 + fl, es)
            paste_scaled(fr, em_big[i + 1], cx, 640 + fl, es)
            bs = out_back(prog(lt, 0.25, 0.4))
            if bs > 0.01:
                r = int(85 * bs); bx, by = cx - 230, 420 + fl
                d.ellipse((bx - r, by - r, bx + r, by + r), fill=TERRA)
                nt = str(i + 1); nw = d.textlength(nt, font=num_f)
                if bs > 0.6: d.text((bx - nw / 2, by - 60), nt, font=num_f, fill="white")
            ts = out_cubic(prog(lt, 0.35, 0.45))
            paste_scaled(fr, tl, W / 2, 1010 + tl.height / 2 + 40 * (1 - ts), 1, ts)
            if sl: paste_scaled(fr, sl, W / 2, 1030 + tl.height + sl.height / 2, 1, out_cubic(prog(lt, 0.7, 0.4)))
        else:  # CTA
            s = out_back(prog(lt, 0.0, 0.5))
            paste_scaled(fr, pin_em, W / 2, 520 + 10 * math.sin(t * 3), s)
            paste_scaled(fr, cta1, W / 2, 720 + cta1.height / 2, 0.7 + 0.3 * s, clamp(s * 1.4))
            bs = out_back(prog(lt, 0.5, 0.5)); pulse = 1 + 0.03 * math.sin(t * 6)
            if bs > 0.01:
                bw, bh = 860 * bs * pulse, (cta2.height + 70) * bs * pulse
                d.rounded_rectangle((W / 2 - bw / 2, 960, W / 2 + bw / 2, 960 + bh), 40, fill=TERRA)
                if bs > 0.7: paste_scaled(fr, cta2, W / 2, 960 + bh / 2 + 5, 1)
            ay = 1180 + 20 * abs(math.sin(t * 4))
            if bs > 0.7:
                d.polygon([(W / 2 - 50, ay), (W / 2 + 50, ay), (W / 2, ay + 60)], fill=TERRA)
        # kinetic captions (current chunk)
        ch = next((c for c in reversed(chunks) if c[0][0] <= t), None)
        if ch and t < ch[-1][0] + 1.2 and si != len(segs) - 1:
            cy = 1560
            txt = " ".join(w for _, w, _ in ch)
            f2, ls = fit_lines(dummy, txt, "Black", 84, 960, 2)
            yy = cy - len(ls) * f2.size * 0.6
            wi = 0
            for ln in ls:
                lw = d.textlength(ln, font=f2) + (28 * (len(ln.split()) - 1) if st["caption"] == "box" else 0); x = W / 2 - lw / 2
                for w in ln.split():
                    wt = ch[min(wi, len(ch) - 1)][0]
                    col = TERRA if wt <= t < (ch[wi + 1][0] if wi + 1 < len(ch) else wt + 0.6) else SAGE_D
                    pop = out_back(prog(t, wt - 0.05, 0.2))
                    if st["caption"] == "box" and col == TERRA:
                        bw = d.textlength(w, font=f2)
                        d.rounded_rectangle((x - 14, yy - 6, x + bw + 14, yy + f2.size * 1.05), 22, fill=TERRA)
                        d.text((x, yy - 10 * (pop - 1)), w, font=f2, fill=(255, 255, 255))
                    else:
                        d.text((x, yy - 10 * (pop - 1)), w, font=f2, fill=col if st["caption"] == "color" else SAGE_D, stroke_width=6, stroke_fill=STROKE)
                    x += d.textlength(w + " ", font=f2) + (28 if st["caption"] == "box" else 0); wi += 1
                yy += f2.size * 1.15
        frame = fr.convert("RGB")
        if not cover_saved and t >= 1.4:
            frame.save(out.replace(".mp4", "-cover.jpg"), quality=95); cover_saved = True
        ff.stdin.write(frame.tobytes())
    ff.stdin.close(); ff.wait()
    os.replace(out + ".tmp.mp4", out)
    return out, total

def main():
    plan = json.load(open(sys.argv[1])); ids = [a for a in sys.argv[2:] if not a.startswith("--")]
    for p in plan["pins"]:
        if (ids and p["id"] in ids) or (not ids and p.get("type") == "video"):
            o, d = render(p, plan["batch"]); print(f"OK {o} {d:.1f}s")
        if p.get("still_video"):
            print("OK", still_video(p, plan["batch"]))


def still_video(p, batch, seconds=None):
    """Image + music video (user-approved format): the finished pin image, soft fade in/out,
    lo-fi music bed. 2:3 at 1080x1620 (Pinterest/Facebook accept it). Length scales with text."""
    import soundfile as sf
    img = os.path.join(ROOT, "pins", batch, p["id"] + ".jpg")
    out = os.path.join(ROOT, "pins", batch, p["id"] + "-music.mp4")
    n_items = len(p.get("items", [])) or 4
    seconds = seconds or max(10, min(20, 6 + n_items))
    m = music(seconds + 1)[: int(seconds * SR)]
    e = np.ones_like(m); f = int(1.5 * SR); e[:f] = np.linspace(0, 1, f); e[-f:] = np.linspace(1, 0, f)
    tmp = f"/tmp/still_{p['id']}.wav"; sf.write(tmp, m * e * 0.6, SR)
    vf = f"scale=1080:1620:flags=lanczos,format=yuv420p,loop=-1:1,trim=duration={seconds},fade=t=in:st=0:d=0.6,fade=t=out:st={seconds-0.8}:d=0.8"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", img, "-i", tmp, "-vf", vf, "-c:v", "libx264",
                    "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out)
    return out
if __name__ == "__main__":
    main()
