#!/usr/bin/env python3
"""'Viral infographic grid' pin style (the user's proven Facebook format).

Navy brush-stroke header with big condensed uppercase headline ([words] = yellow highlight),
numbered pastel tiles with a colored label, one-line detail and a colorful illustration,
navy footer punchline + handwritten yellow sticker. Used by pinmaker.py when template == "grid".

Pin fields: headline, items ["Label | detail | twemoji-code", ...] (4-12), footer ("text [highlight]"),
sticker ("Save this pin!"), note (handwritten side note), icon (twemoji for header), source,
gtheme: navy | forest | plum | charcoal (header/footer color), cols (optional).
"""
import os, html, re, tempfile, subprocess, shutil
from PIL import Image

SYS = os.path.dirname(os.path.abspath(__file__))
EMOJI_DIR = os.environ.get("EMOJI_DIR", "/home/claude/icons/package")
E = html.escape
GTHEMES = {"navy": ("#14213D", "#FFE14D"), "forest": ("#1E4D2B", "#FFE14D"), "plum": ("#3B1F4A", "#FFD23F"), "charcoal": ("#22262E", "#FFE14D")}
PASTEL = ["#E3F0FB", "#FDF0DC", "#FCE3E6", "#E6F4E4", "#EEE6F8", "#DFF3F3"]
STRONG = ["#1F5FA8", "#D9822B", "#C0392B", "#2E8B57", "#6A3FA0", "#138D90"]

def hl(text, color):
    return re.sub(r"\[(.+?)\]", lambda m: f'<span style="color:{color}">{m.group(1)}</span>', E(text))

def emoji_png(code, size, tmp):
    import cairosvg
    out = f"{tmp}/{code}_{size}.png"
    if not os.path.exists(out):
        cairosvg.svg2png(url=os.path.join(EMOJI_DIR, f"{code}.svg"), write_to=out, output_width=size, output_height=size)
    return out

def build(p, w, h, tmp):
    s = w / 1000.0
    dark, yel = GTHEMES.get(p.get("gtheme", "navy"), GTHEMES["navy"])
    items = p["items"]; n = len(items)
    cols = p.get("cols") or (2 if n <= 6 and h / w > 1.2 else 3)
    if n > 9 and h / w > 1.2: cols = 3
    if h / w <= 1.2 and n > 9: cols = 4
    rows = -(-n // cols)
    head_h = int((330 if h / w > 1.2 else 250) * s)
    foot_h = int((170 if h / w > 1.2 else 140) * s)
    pad = int(28 * s); gap = int(16 * s)
    if p.get("sub"): pad_top = pad + int(22 * s)
    else: pad_top = pad
    grid_h = h - head_h - foot_h - pad - pad_top - int(26 * s)
    tile_h = (grid_h - gap * (rows - 1)) / rows
    tile_w = (w - 2 * pad - gap * (cols - 1)) / cols
    em = int(min(tile_h * (0.46 if h / w > 1.2 else 0.34), tile_w * 0.5))
    lab = int(min(34 * s, tile_w / 9.5)) if cols == 3 else int(min(40 * s, tile_w / 10))
    det = int(lab * 0.72)
    hlen = len(re.sub(r"[\[\]]", "", p["headline"]))
    hs = int(p.get("hsize", min(92, 2900 / max(hlen, 20))) * s * (0.85 if h / w <= 1.2 else 1))
    jag = "polygon(0% 6%, 4% 0%, 18% 4%, 33% 0%, 50% 5%, 67% 1%, 82% 5%, 96% 0%, 100% 7%, 99% 93%, 95% 100%, 80% 95%, 64% 100%, 48% 96%, 31% 100%, 15% 95%, 3% 100%, 0% 92%)"
    css = f"""
@font-face{{font-family:Anton;src:url(file://{SYS}/fonts/Anton-Regular.ttf)}}
@font-face{{font-family:Archivo;src:url(file://{SYS}/fonts/ArchivoBlack-Regular.ttf)}}
@font-face{{font-family:SS3;src:url(file://{SYS}/fonts/SourceSans3.ttf)}}
@font-face{{font-family:Caveat;src:url(file://{SYS}/fonts/Caveat-Bold.ttf)}}
@page{{size:{w}px {h}px;margin:0}} *{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{w}px;height:{h}px;background:#FBF8F2;font-family:SS3;position:relative;overflow:hidden}}
.head{{position:absolute;left:{int(10*s)}px;right:{int(10*s)}px;top:{int(10*s)}px;height:{head_h}px;background:{dark};clip-path:{jag}}}
.ht{{position:absolute;left:{int(48*s)}px;right:{int(230*s)}px;top:{int(34*s)}px;font-family:Anton;color:#fff;font-size:{hs}px;line-height:1.02;text-transform:uppercase;letter-spacing:0.5px}}
.hicon{{position:absolute;right:{int(40*s)}px;top:{int(26*s)}px;width:{int((150 if h/w>1.2 else 110)*s)}px}}
.note{{position:absolute;right:{int(26*s)}px;top:{int(200*s if h/w>1.2 else 150*s)}px;width:{int(210*s)}px;font-family:Caveat;color:{yel};font-size:{int(34*s)}px;line-height:1;transform:rotate(-7deg);text-align:center}}
.grid{{position:absolute;left:{pad}px;top:{head_h+pad_top}px;width:{w-2*pad}px}}
.t{{position:absolute;border-radius:{int(18*s)}px;overflow:hidden}}
.num{{position:absolute;left:{int(14*s)}px;top:{int(14*s)}px;width:{int(56*s)}px;height:{int(56*s)}px;border-radius:50%;color:#fff;font-family:Anton;font-size:{int(34*s)}px;text-align:center;line-height:{int(56*s)}px;border:{int(3*s)}px solid #fff}}
.lab{{position:absolute;left:{int(80*s)}px;right:{int(12*s)}px;top:{int(14*s)}px;font-family:Archivo;font-size:{lab}px;line-height:1.08}}
.det{{font-family:SS3;font-weight:600;color:#2B2F36;font-size:{det}px;line-height:1.15;margin-top:{int(5*s)}px}}
.em{{position:absolute;width:{em}px;height:{em}px;left:50%;margin-left:-{em//2}px;bottom:{int(12*s)}px}}
.sub{{position:absolute;left:{int(60*s)}px;top:{head_h-int(36*s)}px;background:{yel};color:{dark};font-family:Anton;font-size:{int(40*s)}px;padding:{int(6*s)}px {int(26*s)}px;transform:rotate(-1.5deg);text-transform:uppercase;letter-spacing:1px;box-shadow:0 {int(4*s)}px {int(10*s)}px rgba(0,0,0,.25)}}
.src{{position:absolute;left:{pad}px;right:{pad}px;bottom:{foot_h+int(12*s)}px;color:#7A7F87;font-size:{int(17*s)}px;text-align:center}}
.foot{{position:absolute;left:{int(10*s)}px;right:{int(10*s)}px;bottom:{int(10*s)}px;height:{foot_h}px;background:{dark};clip-path:{jag}}}
.ft{{position:absolute;left:{int(44*s)}px;right:{int(300*s)}px;top:50%;transform:translateY(-50%);font-family:Anton;color:#fff;font-size:{int(min(54 if h/w>1.2 else 46, 1150/max(1,len(re.sub(r'[\[\]]','',p.get('footer','x'))))) * s)}px;line-height:1.05;text-transform:uppercase}}
.stk{{position:absolute;right:{int(30*s)}px;bottom:{int(foot_h*0.22)}px;width:{int(250*s)}px;background:{yel};color:#1B1B1B;font-family:Caveat;font-size:{int(42*s)}px;line-height:1;text-align:center;padding:{int(14*s)}px {int(10*s)}px;transform:rotate(-5deg);box-shadow:0 {int(6*s)}px {int(14*s)}px rgba(0,0,0,.35)}}
"""
    tiles = ""
    for i, it in enumerate(items):
        parts = [x.strip() for x in it.split("|")]
        label, detail = parts[0], parts[1] if len(parts) > 1 else ""
        code = parts[2] if len(parts) > 2 else p.get("icon", "1f33f")
        r, c = divmod(i, cols)
        x, y = c * (tile_w + gap), r * (tile_h + gap)
        bg, st = PASTEL[i % 6], STRONG[i % 6]
        img = emoji_png(code, em * 2, tmp)
        tiles += (f'<div class="t" style="left:{x}px;top:{y}px;width:{tile_w}px;height:{tile_h}px;background:{bg};border:{int(2*s)}px solid {st}33">'
                  f'<div class="num" style="background:{st}">{i+1}</div>'
                  f'<div class="lab" style="color:{st}">{E(label)}<div class="det">{E(detail)}</div></div>'
                  f'<img class="em" src="file://{img}"></div>')
    icon = f'<img class="hicon" src="file://{emoji_png(p["icon"], 300, tmp)}">' if p.get("icon") else ""
    note = f'<div class="note">{E(p["note"])}</div>' if p.get("note") else ""
    src = f'<div class="src">Sources: {E(p["source"])}. Educational only, not medical advice.</div>' if p.get("source") else ""
    body = (f'<div class="head"><div class="ht">{hl(p["headline"], yel)}</div>{icon}{note}</div>'
            f'<div class="grid">{tiles}</div>{src}'
            + (f'<div class="sub">{E(p["sub"])}</div>' if p.get("sub") else "") +
            f'<div class="foot"><div class="ft">{hl(p.get("footer", "Small habits. [Big difference.]"), yel)}</div>'
            f'<div class="stk">{E(p.get("sticker", "Save this pin!"))}</div></div>')
    return f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'

def make(p, outs):
    """outs: list of (path, w, h, out_scale)."""
    from weasyprint import HTML
    tmp = tempfile.mkdtemp()
    for path, w, h, sc in outs:
        open(f"{tmp}/g.html", "w").write(build(p, w, h, tmp))
        HTML(f"{tmp}/g.html").write_pdf(f"{tmp}/g.pdf")
        subprocess.run(["pdftoppm", "-r", str(96 * 3), "-png", "-singlefile", f"{tmp}/g.pdf", f"{tmp}/g"], check=True)
        Image.open(f"{tmp}/g.png").convert("RGB").resize((int(w * sc), int(h * sc)), Image.LANCZOS).save(path, quality=95, subsampling=0)
    shutil.rmtree(tmp)
