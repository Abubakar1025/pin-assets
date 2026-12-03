#!/usr/bin/env python3
"""Story reel renderer (modern style for senior audiences).

Plan JSON: {"batch": "...", "reels": [ {
   "id": "eyes-story", "voice": "am_michael", "speed": 0.92,
   "scenes": [ {"image": "path.jpg", "vo": "spoken line", "top": "optional big top text", "badge": "optional 1/3"} ],
   "end_text": "optional big text on last scene" } ]}

Look: full-bleed AI scene images with slow camera moves, soft cross-fades, big clean captions
(white, thick outline, active word in yellow, 2-4 words at a time, placed above the Facebook UI zone),
calm male voiceover, gentle music bed that ducks under the voice, light whooshes on scene changes.
"""
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reelmaker as rm  # reuse tts, music, sfx

W, H, FPS, SR = 1080, 1920, 30, rm.SR
FONT_CAP = os.path.join(HERE, "fonts", "Poppins-Bold.ttf")
FONT_TOP = FONT_CAP
FONT_VF = os.path.join(HERE, "fonts", "Montserrat-VF.ttf")
YELLOW, WHITE, BLACK = (255, 214, 10), (255, 255, 255), (0, 0, 0)
CAP_Y = 1180          # centre line of captions (keeps clear of Facebook bottom UI)
XF = 0.35             # cross-fade seconds


def fnt(path, size):
    return ImageFont.truetype(path, size)


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def camera(img, t_local, dur, idx, ZW=1240, ZH=2204):
    """img is pre-scaled to ZW x ZH. Slow push-in with a small drift; direction alternates by scene."""
    p = ease(t_local / max(dur, 0.1))
    zoom = 1.0 + 0.10 * p
    cw, ch = W / (ZW / 1240) / zoom * (ZW / 1240), H / zoom
    # simple: crop window size in zoomed image coordinates
    cw, ch = ZW / (1.0 + 0.0) / zoom * (W / ZW) * (ZW / W), ZH / zoom
    cw = ZW / zoom; ch = ZH / zoom
    drift = [(-1, 0), (1, 0), (0, -1), (0, 1)][idx % 4]
    cx = ZW / 2 + drift[0] * (ZW - cw) / 2 * (p * 2 - 1) * 0.8
    cy = ZH / 2 + drift[1] * (ZH - ch) / 2 * (p * 2 - 1) * 0.8
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return img.crop(tuple(int(v) for v in box)).resize((W, H), Image.BILINEAR)


def vignette():
    y, x = np.ogrid[:H, :W]
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H * 0.45) / (H * 0.62)) ** 2)
    a = np.clip((d - 0.75) / 0.6, 0, 1) ** 1.6 * 110
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def bottom_scrim():
    a = np.zeros((H, 1), np.float32)
    y0 = int(H * 0.52)
    ramp = np.linspace(0, 1, H - y0) ** 1.4 * 150
    a[y0:, 0] = ramp
    a = np.repeat(a, W, axis=1)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im


def vf(size, wght=900):
    f = ImageFont.truetype(FONT_VF, size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f


def draw_caption(base, words, active, pop, accent):
    """words: list of (text, is_key). Sentence case, soft shadow, thin outline, active word pops in accent colour."""
    size = 104
    d = ImageDraw.Draw(base)
    while True:
        f = vf(size)
        text = " ".join(w[0] for w in words)
        if d.textlength(text, font=f) <= 960 or size <= 60: break
        size -= 4
    sp = d.textlength(" ", font=f) * 1.25
    widths = [d.textlength(w[0], font=f) for w in words]
    total = sum(widths) + sp * (len(words) - 1)
    LW, LH = 1080, 300
    layer = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    sh = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
    x = (LW - total) / 2; y = 90
    for i, (w, key) in enumerate(words):
        col = accent if (i == active or key) else WHITE
        scale = 1.0 + (0.14 * (1 - ease(pop)) + 0.06) if i == active else 1.0
        wl = Image.new("RGBA", (int(widths[i]) + 80, 230), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wl)
        wd.text((40, 40), w, font=f, fill=col, stroke_width=6, stroke_fill=(10, 10, 20, 255))
        sd = ImageDraw.Draw(sh)
        sd.text((x + 0, y + 10), w, font=f, fill=(0, 0, 0, 200), stroke_width=10, stroke_fill=(0, 0, 0, 200))
        if scale != 1.0:
            wl = wl.resize((int(wl.width * scale), int(wl.height * scale)), Image.BICUBIC)
            ox = (wl.width - (int(widths[i]) + 80)) / 2; oy = (wl.height - 230) / 2
        else: ox = oy = 0
        layer.alpha_composite(wl, (max(0, int(x - 40 - ox)), max(0, int(y - 40 - oy))))
        x += widths[i] + sp
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    sh.alpha_composite(layer)
    k = 0.90 + 0.10 * ease(pop)
    if k < 0.999: sh = sh.resize((int(LW * k), int(LH * k)), Image.BICUBIC)
    base.alpha_composite(sh, ((W - sh.width) // 2, CAP_Y - sh.height // 2))


def draw_top(base, text, alpha, accent, y=190, size=78):
    """Hook label: white bold text on a rounded accent-tinted card."""
    if not text or alpha <= 0.01: return
    f = vf(size, 900)
    d0 = ImageDraw.Draw(base)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d0.textlength(t, font=f) <= 800 or not cur: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    lh = int(size * 1.2); pad = 34
    bw = int(max(d0.textlength(l, font=f) for l in lines)) + pad * 2
    bh = lh * len(lines) + pad
    layer = Image.new("RGBA", (W, bh + 20), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0 = (W - bw) // 2
    ld.rounded_rectangle([x0, 0, x0 + bw, bh], radius=34, fill=accent + (235,))
    for i, ln in enumerate(lines):
        tw = ld.textlength(ln, font=f)
        ld.text(((W - tw) / 2, pad // 2 + i * lh - 4), ln, font=f, fill=(20, 20, 30) if sum(accent) > 450 else WHITE)
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(layer, (0, y + int((1 - alpha) * -30)))


def _wt_unused(): pass


def word_times(text, start, dur):
    ws = text.split()
    wt = []
    for w in ws:
        base = len(re.sub(r"\W", "", w)) + 1.5
        if w.endswith((".", "?", "!")): base += 3
        elif w.endswith(","): base += 1.6
        wt.append(base)
    tot = sum(wt); acc = 0; out = []
    for w, x in zip(ws, wt):
        out.append((start + dur * acc / tot, w)); acc += x
    return out


def chunk(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or w[1][0].endswith((".", "?", "!", ",")):
            out.append(cur); cur = []
    if cur:
        if out and len(cur) == 1 and len(out[-1]) < 3: out[-1] += cur
        else: out.append(cur)
    return out


def render(r, batch, root):
    voice, speed = r.get("voice", "am_michael"), r.get("speed", 0.92)
    scenes = r["scenes"]
    raw = [s["vo"] for s in scenes]
    lines = [l.replace("*", "") for l in raw]
    clips = rm.tts(lines, voice, speed)
    accent = tuple(r.get("accent", (255, 196, 0)))
    gap, t = 0.30, 0.25
    segs = []
    for i, c in enumerate(clips):
        d = len(c) / SR
        segs.append({"start": t, "vo": t + 0.05, "dur": d, "end": t + 0.05 + d + gap})
        t = segs[-1]["end"]
    total = t + 0.9
    segs[-1]["end"] = total
    # ---- audio ----
    N = int(total * SR) + SR
    vo = np.zeros(N, np.float32); fx = np.zeros(N, np.float32)
    def add(buf, s, at, g=1.0):
        a = int(at * SR); e = min(N, a + len(s)); buf[a:e] += s[: e - a] * g
    for sg, c in zip(segs, clips): add(vo, c / (np.abs(c).max() + 1e-6) * 0.9, sg["vo"])
    for sg in segs[1:]: add(fx, rm.sfx_whoosh(), sg["start"] - 0.12, 0.28)
    add(fx, rm.sfx_ding(), segs[-1]["start"] + 0.1, 0.5)
    m = rm.music(N / SR + 1)[:N]
    venv = np.convolve(np.abs(vo), np.ones(2400) / 2400, mode="same")
    duck = 1 - 0.72 * np.clip(venv / (venv.max() + 1e-6) * 3, 0, 1)
    mix = vo + fx + m * 0.10 * duck
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    tmp = f"/tmp/story_{r['id']}"; os.makedirs(tmp, exist_ok=True)
    import soundfile as sf
    sf.write(f"{tmp}/a.wav", mix[: int(total * SR)], SR)
    # ---- images ----
    ZW, ZH = 1240, 2204
    imgs = []
    for s in scenes:
        p = s["image"] if os.path.isabs(s["image"]) else os.path.join(root, s["image"])
        imgs.append(cover(Image.open(p).convert("RGB"), ZW, ZH))
    vig, scrim = vignette(), bottom_scrim()
    # caption chunks
    allw = []
    for i, sg in enumerate(segs):
        for (st, w), rw in zip(word_times(lines[i], sg["vo"], sg["dur"]), raw[i].split()): allw.append((st, (w, "*" in rw)))
    chunks = chunk(allw)
    # ---- render ----
    out = os.path.join(root, "pins", batch, r["id"] + ".mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", f"{tmp}/a.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    nf = int(total * FPS)
    TR = ["zoom", "slide", "fade", "zoom", "slide", "fade"]
    for fi in range(nf):
        tt = fi / FPS
        si = max([i for i, sg in enumerate(segs) if sg["start"] - (XF if i else 0) <= tt] or [0])
        sg = segs[si]
        dur_i = sg["end"] - sg["start"] + (XF if si < len(segs) - 1 else 0)
        frame = camera(imgs[si], tt - sg["start"], dur_i, si).convert("RGBA")
        if si > 0:
            k = (tt - (sg["start"] - XF)) / XF
            if k < 1:
                prev = camera(imgs[si - 1], tt - segs[si - 1]["start"], segs[si - 1]["end"] - segs[si - 1]["start"] + XF, si - 1).convert("RGBA")
                e = ease(k); kind = scenes[si].get("tr", TR[si % len(TR)])
                if kind == "slide":
                    out_f = prev.copy(); out_f.alpha_composite(frame, (int(W * (1 - e)), 0)); frame = out_f
                elif kind == "zoom":
                    z = 1.25 - 0.25 * e
                    zi = frame.resize((int(W * z), int(H * z)), Image.BILINEAR)
                    zi = zi.crop(((zi.width - W) // 2, (zi.height - H) // 2, (zi.width - W) // 2 + W, (zi.height - H) // 2 + H))
                    frame = Image.blend(prev, zi, e)
                else:
                    frame = Image.blend(prev, frame, e)
        frame.alpha_composite(vig); frame.alpha_composite(scrim)
        sc = scenes[si]
        if sc.get("top"):
            a_ = ease((tt - sg["start"]) / 0.35) * (1 - ease((tt - (sg["end"] - 0.3)) / 0.3))
            draw_top(frame, sc["top"], a_, accent)
        if si == len(scenes) - 1 and r.get("end_text"):
            draw_top(frame, r["end_text"], ease((tt - sg["start"] - 0.5) / 0.4), accent, y=300, size=70)
        cur = None
        for ch in chunks:
            if ch[0][0] <= tt: cur = ch
            else: break
        if cur and tt < segs[-1]["end"] - 0.2:
            act = max(i for i, w in enumerate(cur) if w[0] <= tt)
            wstart = cur[act][0]
            draw_caption(frame, [w[1] for w in cur], act, (tt - wstart) / 0.14, accent)
        # progress bar (retention cue)
        pw = int(W * min(1, tt / total))
        ImageDraw.Draw(frame).rectangle([0, 0, pw, 10], fill=accent + (255,))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    os.replace(out + ".tmp.mp4", out)
    return out, total


def main():
    plan_path = sys.argv[1]
    plan = json.load(open(plan_path))
    root = os.path.dirname(os.path.dirname(os.path.abspath(plan_path)))
    ids = [a for a in sys.argv[2:] if not a.startswith("--")]
    for r in plan["reels"]:
        if ids and r["id"] not in ids: continue
        o, d = render(r, plan["batch"], root); print(f"OK {o} {d:.1f}s")

if __name__ == "__main__":
    main()
