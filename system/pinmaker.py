#!/usr/bin/env python3
"""Daily Health Guide pin maker.

Usage:  python3 system/pinmaker.py plans/<batch>.json [--no-video] [--fb]
Reads a plan (list of pins), renders:
  pins/<batch>/<id>.jpg         1000x1500 Pinterest image (2:3)
  pins/<batch>/<id>.mp4         1080x1920 video pin (type=video)
  pins/<batch>/manifest.json    public URLs + UTM links + copy (for Buffer + Sheet)
  out/<batch>/contact.jpg       one-image preview of the whole batch (approval)
  out/<batch>/facebook/*.jpg    1080x1350 Facebook versions (--fb)
Templates: tips | signs | myth | fact | teaser
"""
import json, sys, os, subprocess, shutil, html, tempfile
from urllib.parse import urlencode
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS = os.path.join(ROOT, "system")
CFG = json.load(open(os.path.join(SYS, "config.json")))
E = html.escape

CSS = """
@font-face{font-family:Lora;src:url(file://%(sys)s/fonts/Lora.ttf)}
@font-face{font-family:SS3;src:url(file://%(sys)s/fonts/SourceSans3.ttf)}
@page{size:%(w)spx %(h)spx;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:SS3;color:#2A3A2E}
.pg{width:%(w)spx;height:%(h)spx;position:relative;overflow:hidden;page-break-after:always;background:#FAF6EE}
.band{position:absolute;left:0;right:0;top:0;height:%(band)spx;background:#3F5744}
.leaf{position:absolute;right:-120px;top:-120px;width:420px;height:420px;border-radius:50%%;background:#56735B;opacity:.55}
.dot{position:absolute;left:-90px;bottom:-90px;width:300px;height:300px;border-radius:50%%;background:#EADFCB}
.in{position:absolute;left:%(pad)spx;right:%(pad)spx;top:%(pad)spx;bottom:%(pad)spx}
.kick{display:inline-block;background:#C8734F;color:#fff;font-weight:800;letter-spacing:3px;font-size:%(k)spx;padding:10px 24px;border-radius:40px;text-transform:uppercase}
.h{font-family:Lora;font-weight:700;color:#fff;font-size:%(hs)spx;line-height:1.08;margin-top:26px}
.sub{color:#E9EFE6;font-size:%(ss)spx;margin-top:16px;line-height:1.3}
.body{position:absolute;left:0;right:0;top:%(bodytop)spx}
.it{display:block;margin-bottom:%(gap)spx;font-size:%(is)spx;line-height:1.25;font-weight:600;padding-left:%(ip)spx;position:relative;min-height:%(n)spx}
.n{position:absolute;left:0;top:-4px;width:%(n)spx;height:%(n)spx;border-radius:50%%;background:#3F5744;color:#fff;text-align:center;line-height:%(n)spx;font-weight:800;font-size:%(nf)spx}
.ck{background:#C8734F}
.it small{display:block;font-weight:400;color:#5B6B5E;font-size:%(sm)spx;margin-top:4px}
.box{border-radius:22px;padding:30px 34px;margin-bottom:28px}
.myth{background:#F3E4DB;border:3px solid #C8734F}
.fact{background:#E4ECE2;border:3px solid #3F5744}
.lab{font-weight:800;letter-spacing:4px;font-size:%(k)spx;margin-bottom:10px}
.myth .lab{color:#A9532F}.fact .lab{color:#3F5744}
.bt{font-size:%(sm)spx;line-height:1.35;font-weight:600;font-size:calc(%(sm)spx * 1.3)}
.big{font-family:Lora;font-weight:700;font-size:%(fs)spx;line-height:1.2;color:#2A3A2E}
.big em{color:#C8734F;font-style:normal}
.src{color:#6B776D;font-size:%(sm)spx;margin-top:22px}
.foot{position:absolute;left:%(pad)spx;right:%(pad)spx;bottom:%(pad)spx}
.cta{display:block;background:#C8734F;color:#fff;font-weight:800;text-align:center;font-size:%(cs)spx;padding:22px 10px;border-radius:18px}
.brand{text-align:center;color:#5B6B5E;font-size:%(sm)spx;margin-top:16px;letter-spacing:1px}
.brand b{color:#3F5744}
.cover{position:absolute;right:%(pad)spx;width:%(cw)spx;box-shadow:0 20px 40px rgba(0,0,0,.25);border-radius:6px}
"""

def dims(w, h):
    s = w / 1000.0
    tall = h / w >= 1.7
    band = int(h * (0.30 if not tall else 0.38))
    return dict(sys=SYS, w=w, h=h, band=band, pad=int(64 * s), k=int(30 * s), hs=int(84 * s), ss=int(38 * s),
                bodytop=band + int(50 * s), gap=int(34 * s), is_=0, ip=int(100 * s), n=int(72 * s), nf=int(36 * s),
                sm=int(30 * s), fs=int(72 * s), cs=int(40 * s), cw=int(360 * s))

PIN_THEMES = {
    "sage":  {},
    "navy":  {"#3F5744": "#1F2A44", "#C8734F": "#E8963A", "#FAF6EE": "#F7F4EF", "#2A3A2E": "#1B2238", "#56735B": "#33416A", "#EADFCB": "#E9E4D8", "#E9EFE6": "#DCE2F2", "#E4ECE2": "#E3E8F3", "#F3E4DB": "#F8E9D8", "#A9532F": "#B86A1E", "#5B6B5E": "#5A6378"},
    "plum":  {"#3F5744": "#4B2E4F", "#C8734F": "#E07A5F", "#FAF6EE": "#FBF5F3", "#2A3A2E": "#3A2340", "#56735B": "#6A4570", "#EADFCB": "#F1DCD6", "#E9EFE6": "#EBDDEE", "#E4ECE2": "#EFE4F0", "#F3E4DB": "#FBE3DC", "#A9532F": "#B4523A", "#5B6B5E": "#6B5A70"},
    "teal":  {"#3F5744": "#1D5C63", "#C8734F": "#F4A259", "#FAF6EE": "#F5FAF8", "#2A3A2E": "#123B40", "#56735B": "#2C7A82", "#EADFCB": "#DDEFEA", "#E9EFE6": "#D7EEF0", "#E4ECE2": "#DFF1EE", "#F3E4DB": "#FCEBDA", "#A9532F": "#C27420", "#5B6B5E": "#4E6E70"},
}
THEME = "sage"

def css(w, h, items=5):
    d = dims(w, h)
    s = w / 1000.0
    d["is"] = int((48 if items <= 4 else 44 if items <= 5 else 38) * s)
    d.pop("is_")
    out_css = None
    if h / w < 1.4:
        d["is"] = int(d["is"] * 0.9); d["gap"] = int(d["gap"] * 0.8)
    c = CSS % d
    for a, b in PIN_THEMES.get(THEME, {}).items():
        c = c.replace(a, b)
    return c

def utm(url, p):
    q = urlencode({"utm_source": "pinterest", "utm_medium": p.get("type", "image") == "video" and "video" or "pin",
                   "utm_campaign": p["ebook"], "utm_content": p["id"]})
    return url + ("&" if "?" in url else "?") + q

def foot(p):
    cta = p.get("cta") or (CFG["ebooks"][p["ebook"]].get("cta") or ("Get the free guide →" if p["ebook"] != "profile" else "Free health guides → link"))
    return f'<div class="foot"><div class="cta">{E(cta)}</div><div class="brand"><b>{E(CFG["brand"])}</b> · {E(CFG["author"])}</div></div>'

def head(p):
    sub = f'<div class="sub">{E(p["sub"])}</div>' if p.get("sub") else ""
    return (f'<div class="band"></div><div class="leaf"></div><div class="dot"></div><div class="in">'
            f'<span class="kick">{E(p.get("kicker",""))}</span><div class="h">{E(p["headline"])}</div>{sub}')

def page(p, w, h):
    t = p["template"]
    if t in ("tips", "signs"):
        rows = ""
        for i, it in enumerate(p["items"], 1):
            main, _, small = it.partition("|")
            mark = f'<span class="n">{i}</span>' if t == "tips" else '<span class="n ck">✓</span>'
            sm = f"<small>{E(small.strip())}</small>" if small else ""
            rows += f'<div class="it">{mark}{E(main.strip())}{sm}</div>'
        body = f'<div class="body">{rows}</div>'
    elif t == "myth":
        body = (f'<div class="body"><div class="box myth"><div class="lab">MYTH</div><div class="bt">{E(p["myth"])}</div></div>'
                f'<div class="box fact"><div class="lab">FACT</div><div class="bt">{E(p["fact"])}</div></div>'
                f'<div class="src">Source: {E(p.get("source",""))}</div></div>')
    elif t == "fact":
        txt = E(p["fact"]).replace("[", "<em>").replace("]", "</em>")
        note = E(p["note"]) if p.get("note") else "Source: " + E(p.get("source", ""))
        bs, ns = ("font-size:%dpx" % int(w * 0.105), "font-size:%dpx;margin-top:30px" % int(w * 0.045)) if p.get("note") else ("", "")
        body = f'<div class="body"><div class="big" style="{bs}">{txt}</div><div class="src" style="{ns}">{note}</div></div>'
    elif t == "teaser":
        cov = CFG["ebooks"][p["ebook"]].get("cover")
        img = f'<img class="cover" style="top:{int(h*0.42)}px" src="file://{SYS}/{cov}">' if cov else ""
        rows = "".join(f'<div class="it" style="padding-left:0;width:47%"><span style="color:#C8734F">●</span> {E(x)}</div>' for x in p["items"])
        body = f'<div class="body">{rows}</div>{img}'
    else:
        raise SystemExit("unknown template " + t)
    return f'<div class="pg">{head(p)}{body}</div>{foot(p)}</div>'

def render(pages_html, w, h, n_items, outs, sup=3, scale=1.5):
    doc = f"<html><head><meta charset=\"utf-8\"><style>{css(w, h, n_items)}</style></head><body>{''.join(pages_html)}</body></html>"
    tmp = tempfile.mkdtemp()
    open(f"{tmp}/a.html", "w").write(doc)
    from weasyprint import HTML
    HTML(f"{tmp}/a.html").write_pdf(f"{tmp}/a.pdf")
    subprocess.run(["pdftoppm", "-r", str(96 * sup), "-png", f"{tmp}/a.pdf", f"{tmp}/p"], check=True)
    pngs = sorted(f for f in os.listdir(tmp) if f.startswith("p") and f.endswith(".png"))
    for f, out in zip(pngs, outs):
        Image.open(f"{tmp}/{f}").convert("RGB").resize((int(w * scale), int(h * scale)), Image.LANCZOS).save(out, quality=95, subsampling=0)
    shutil.rmtree(tmp)

def video(p, out):
    """Hook frame + one frame per item + CTA frame, gentle zoom, silent audio."""
    W, H = 1080, 1920
    frames = [dict(p, items=[])]
    if p["template"] in ("tips", "signs"):
        for i, it in enumerate(p["items"], 1):
            main, _, small = it.partition("|")
            frames.append(dict(p, template="fact", kicker=f'{p.get("kicker","")} · {i}/{len(p["items"])}',
                               fact=f"[{i}.] {main.strip()}", note=small.strip() or " "))
    else:
        frames.append(p)
    tmp = tempfile.mkdtemp()
    imgs = [f"{tmp}/f{i}.jpg" for i in range(len(frames))]
    hook = []
    for fr in frames:
        hook.append(page(fr, W, H))
    render(hook, W, H, 1, imgs, sup=2, scale=1.2)
    segs = []
    for i, img in enumerate(imgs):
        d = 2.2 if i == 0 else 2.8
        seg = f"{tmp}/s{i}.mp4"
        fl = f"scale=1296:2304:flags=lanczos,zoompan=z='min(zoom+0.0007,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(d*30)}:s={W}x{H}:fps=30,format=yuv420p"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", img, "-vf", fl, "-t", str(d), "-c:v", "libx264",
                        "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", f"{tmp}/t.mp4"], check=True)
        os.rename(f"{tmp}/t.mp4", seg)
        segs.append(seg)
    open(f"{tmp}/l.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-f", "lavfi",
                    "-i", "anullsrc=r=44100:cl=stereo", "-shortest", "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart", out], check=True)
    shutil.copy(imgs[0], out.replace(".mp4", "-cover.jpg"))
    shutil.rmtree(tmp)

def contact(paths, labels, out):
    tw, th, cols = 300, 450, 5
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * (th + 40) + 12), "white")
    dr = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(os.path.join(SYS, "fonts/SourceSans3.ttf"), 20)
    except Exception:
        f = None
    for i, (pth, lab) in enumerate(zip(paths, labels)):
        x, y = 12 + (i % cols) * (tw + 12), 12 + (i // cols) * (th + 40)
        sheet.paste(Image.open(pth).convert("RGB").resize((tw, th)), (x, y))
        dr.text((x, y + th + 6), lab[:30], fill="black", font=f)
    sheet.save(out, quality=85)

def main():
    plan_path = sys.argv[1]
    plan = json.load(open(plan_path))
    batch = plan["batch"]
    pdir = os.path.join(ROOT, "pins", batch)
    odir = os.path.join(ROOT, "out", batch)
    os.makedirs(pdir, exist_ok=True); os.makedirs(odir, exist_ok=True)
    want_video = "--no-video" not in sys.argv
    pins = plan["pins"]
    global THEME
    import hashlib
    for p in pins:
        THEME = p.get("theme") or list(PIN_THEMES)[int(hashlib.md5(p["id"].encode()).hexdigest(), 16) % len(PIN_THEMES)]
        n = len(p.get("items", [])) or 3
        out = os.path.join(pdir, p["id"] + ".jpg")
        if p["template"] in ("grid", "list"):
            sys.path.insert(0, SYS); import gridmaker, listmaker
            mk = gridmaker if p["template"] == "grid" else listmaker
            outs = [(out, 1000, 1500, 1.5)]
            if "--fb" in sys.argv:
                os.makedirs(os.path.join(odir, "facebook"), exist_ok=True)
                fb = (1080, 1080) if p["template"] == "grid" else (1080, 1512)
                outs.append((os.path.join(odir, "facebook", p["id"] + ".jpg"), fb[0], fb[1], 1.5))
            mk.make(p, outs)
            continue
        render([page(p, 1000, 1500)], 1000, 1500, n, [out])
        if "--fb" in sys.argv:
            os.makedirs(os.path.join(odir, "facebook"), exist_ok=True)
            render([page(p, 1080, 1350)], 1080, 1350, n, [os.path.join(odir, "facebook", p["id"] + ".jpg")])
        if p.get("type") == "video" and want_video:
            video(p, os.path.join(pdir, p["id"] + ".mp4"))
    man = []
    for p in pins:
        eb = CFG["ebooks"][p["ebook"]]
        base = CFG["public_base"] + f"/pins/{batch}/{p['id']}"
        man.append({"id": p["id"], "date": p["date"], "time": p["time"], "board": CFG["boards"][p["board"]]["name"],
                    "boardServiceId": CFG["boards"][p["board"]]["id"], "type": p.get("type", "image"),
                    "image": base + ".jpg", "video": base + ".mp4" if p.get("type") == "video" else None,
                    "video_cover": base + "-cover.jpg" if p.get("type") == "video" else None,
                    "title": p["title"], "description": p["desc"], "alt": p.get("alt", p["title"]),
                    "link": utm(eb["free_url"], p), "ebook": p["ebook"]})
    json.dump(man, open(os.path.join(pdir, "manifest.json"), "w"), indent=1)
    contact([os.path.join(pdir, p["id"] + ".jpg") for p in pins], [f'{p["date"][5:]} {p["time"]} {p["board"]}' for p in pins],
            os.path.join(odir, "contact.jpg"))
    print(f"OK {len(pins)} pins -> pins/{batch}  preview -> out/{batch}/contact.jpg")

if __name__ == "__main__":
    main()
