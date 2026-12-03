#!/usr/bin/env python3
"""'Bold numbered list' pin style (viral 'Peak Pulse'-type posts).

White page, huge rounded black/navy headline, one phrase in a dark/pink pill with yellow text and
burst marks, small heart divider, numbered circles + bar, a colored bold lead phrase then plain text,
thin rule under each row, optional mid "BECAUSE," pill, bottom pill takeaway, brand line at the foot.
Optional big illustration on the right (side_icon) for the 'person/food photo on the side' variant.

Pin fields: headline (top line), pill (highlighted phrase), headline2 (optional line under pill),
items ["Lead | rest", ...] (an item "== TEXT ==" becomes a mid pill), footer ("text [yellow part]"),
note (small grey disclaimer line), side_icon (twemoji code), ltheme: navy | pink | green | purple | teal.
"""
import os, re, html, tempfile, subprocess, shutil
from PIL import Image

SYS = os.path.dirname(os.path.abspath(__file__))
EMOJI_DIR = os.environ.get("EMOJI_DIR", "/home/claude/icons/package")
E = html.escape
LTHEMES = {  # pill/number color, lead text color, rule color, headline color
    "navy":   ("#141B5C", "#2433C9", "#3D49D6", "#141B5C"),
    "pink":   ("#E5195E", "#E5195E", "#F06A95", "#111111"),
    "green":  ("#145A32", "#1E8449", "#52BE80", "#0E2A1A"),
    "purple": ("#4A1B7A", "#7D3CC8", "#A569BD", "#1E0E33"),
    "teal":   ("#0B5563", "#0E7C8C", "#48A9B8", "#0A2E35"),
}

def hl(t):
    return re.sub(r"\[(.+?)\]", r'<span class="y">\1</span>', E(t))

def burst(side, color, s):
    # three little strokes beside the pill
    rot = [-35, 0, 35] if side == "l" else [35, 0, -35]
    return "".join(f'<span class="bs" style="background:{color};transform:rotate({r}deg);top:{int((18 + i * 22) * s)}px"></span>' for i, r in enumerate(rot))

def build(p, w, h, tmp):
    s = w / 1000.0
    dark, lead, rule, ink = LTHEMES.get(p.get("ltheme", "navy"), LTHEMES["navy"])
    items = p["items"]; n = len([i for i in items if not i.startswith("==")])
    side = p.get("side_icon")
    right = int(270 * s) if side else int(56 * s)
    head_lines = 1 + (1 if p.get("headline2") else 0)
    hs = int(min(96 * s, 0.90 * w / (max(len(p["headline"]), 8) * 0.64)))
    ps = int(min(92 * s, 0.74 * w / (max(len(p["pill"]), 8) * 0.66)))
    top_block = int((60 + hs / s * 1.05 + ps / s * 1.35 + (hs / s if p.get("headline2") else 0) + 70) * s)
    foot_block = int((175 if p.get("footer") else 70) * s) + (int(34 * s) if p.get("note") else 0)
    avail = h - top_block - foot_block
    rows = len(items)
    row_h = avail / rows
    fs = int(min(40 * s, row_h * (0.34 if n > 10 else 0.30), (w - right - 140 * s) / (16 if side else 21)))
    num = int(min(row_h * 0.62, 70 * s))
    img = ""
    if side:
        import cairosvg
        pth = f"{tmp}/side.png"
        cairosvg.svg2png(url=os.path.join(EMOJI_DIR, f"{side}.svg"), write_to=pth, output_width=600, output_height=600)
        img = f'<img class="side" src="file://{pth}">'
    rows_html = ""
    k = 0
    for it in items:
        if it.startswith("=="):
            rows_html += f'<div class="row mid" style="height:{row_h}px"><span class="ln"></span><span class="mp">{E(it.strip("= "))}</span><span class="ln"></span></div>'
            continue
        k += 1
        ld, _, rest = it.partition("|")
        txt = (f'<b style="color:{lead}">{E(ld.strip())}</b> {E(rest.strip())}' if rest.strip() else E(ld.strip()))
        rows_html += (f'<div class="row" style="height:{row_h}px"><span class="num">{k}</span><span class="bar"></span>'
                      f'<span class="tx">{txt}</span></div>')
    css = f"""
@font-face{{font-family:PB;src:url(file://{SYS}/fonts/Poppins-Bold.ttf)}}
@font-face{{font-family:PM;src:url(file://{SYS}/fonts/Poppins-Medium.ttf)}}
@page{{size:{w}px {h}px;margin:0}} *{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{w}px;height:{h}px;background:#fff;position:relative;overflow:hidden;font-family:PM;color:#111}}
.top{{position:absolute;left:0;right:0;top:{int(50*s)}px;text-align:center}}
.h1{{font-family:PB;font-size:{hs}px;line-height:1.02;color:{ink};letter-spacing:-1px;text-transform:uppercase}}
.pillw{{position:relative;display:inline-block;margin-top:{int(10*s)}px}}
.pill{{display:inline-block;background:{dark};color:#FFEB1A;font-family:PB;font-size:{ps}px;line-height:1.15;padding:{int(4*s)}px {int(40*s)}px {int(8*s)}px;border-radius:{int(80*s)}px;text-transform:uppercase;letter-spacing:-0.5px}}
.bs{{position:absolute;width:{int(34*s)}px;height:{int(9*s)}px;border-radius:{int(5*s)}px}}
.bl{{position:absolute;left:-{int(50*s)}px;top:0;width:{int(40*s)}px;height:100%}} .br{{position:absolute;right:-{int(50*s)}px;top:0;width:{int(40*s)}px;height:100%}}
.h2{{font-family:PB;font-size:{hs}px;line-height:1.05;color:{ink};text-transform:uppercase;margin-top:{int(6*s)}px}}
.div{{margin:{int(16*s)}px auto 0;width:{int(640*s)}px;height:{int(30*s)}px;position:relative}}
.div:before,.div:after{{content:"";position:absolute;top:{int(14*s)}px;width:{int(280*s)}px;height:{int(4*s)}px;background:{rule};border-radius:3px}}
.div:before{{left:0}} .div:after{{right:0}}
.heart{{position:absolute;left:50%;top:0;margin-left:-{int(15*s)}px;width:{int(30*s)}px;color:{dark};font-size:{int(30*s)}px;line-height:1;text-align:center}}
.list{{position:absolute;left:{int(56*s)}px;right:{right}px;top:{top_block}px}}
.row{{position:relative;border-bottom:{max(1,int(2*s))}px solid {rule}55;display:block}}
.num{{position:absolute;left:0;top:50%;width:{num}px;height:{num}px;margin-top:-{num//2}px;border-radius:50%;background:{dark};color:#fff;font-family:PB;font-size:{int(num*0.56)}px;line-height:{num}px;text-align:center}}
.bar{{position:absolute;left:{num+int(14*s)}px;top:50%;width:{max(3,int(5*s))}px;height:{int(row_h*0.5)}px;margin-top:-{int(row_h*0.25)}px;background:{dark};border-radius:3px}}
.tx{{position:absolute;left:{num+int(34*s)}px;right:0;top:50%;transform:translateY(-50%);font-size:{fs}px;line-height:1.22}}
.tx b{{font-family:PB;font-weight:normal}}
.mid{{border-bottom:none;text-align:center}} .mid .mp{{position:relative;top:50%;transform:translateY(-50%);display:inline-block;background:{dark};color:#FFEB1A;font-family:PB;font-size:{int(fs*1.6)}px;padding:{int(2*s)}px {int(36*s)}px;border-radius:{int(60*s)}px}}
.mid .ln{{position:relative;top:50%;display:inline-block;width:{int(180*s)}px;height:{int(4*s)}px;background:{rule};margin:0 {int(16*s)}px;vertical-align:middle}}
.side{{position:absolute;right:{int(14*s)}px;top:{int(top_block+avail*0.22)}px;width:{int(250*s)}px}}
.fp{{position:absolute;left:{int(60*s)}px;right:{int(60*s)}px;bottom:{int(80*s)+(int(34*s) if p.get("note") else 0)}px;text-align:center}}
.fp span.p{{display:inline-block;background:{dark};color:#fff;font-family:PB;font-size:{int(min(44, 1900/max(len(p.get("footer","x")),20))*s)}px;padding:{int(10*s)}px {int(40*s)}px;border-radius:{int(60*s)}px;line-height:1.2}}
.y{{color:#FFEB1A}}
.note{{position:absolute;left:{int(50*s)}px;right:{int(50*s)}px;bottom:{int(78*s)}px;text-align:center;color:#555;font-size:{int(19*s)}px}}
.brand{{position:absolute;left:0;right:0;bottom:{int(26*s)}px;text-align:center;font-family:PB;font-size:{int(22*s)}px;letter-spacing:{int(5*s)}px;color:#111}}
.brand:before,.brand:after{{content:"";display:inline-block;width:{int(150*s)}px;height:{int(4*s)}px;background:{rule};vertical-align:middle;margin:0 {int(20*s)}px;border-radius:3px}}
"""
    top = (f'<div class="top"><div class="h1">{E(p["headline"])}</div>'
           f'<div class="pillw"><span class="bl">{burst("l", dark, s)}</span><span class="pill">{E(p["pill"])}</span><span class="br">{burst("r", dark, s)}</span></div>'
           + (f'<div class="h2">{E(p["headline2"])}</div>' if p.get("headline2") else "")
           + '<div class="div"><span class="heart">&#9825;</span></div></div>')
    foot = (f'<div class="fp"><span class="p">{hl(p["footer"])}</span></div>' if p.get("footer") else "")
    note = f'<div class="note">{E(p["note"])}</div>' if p.get("note") else ""
    brand = f'<div class="brand">{E(p.get("brand", "DAILY HEALTH GUIDE"))}</div>'
    return f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{top}<div class="list">{rows_html}</div>{img}{foot}{note}{brand}</body></html>'

def make(p, outs):
    from weasyprint import HTML
    tmp = tempfile.mkdtemp()
    for path, w, h, sc in outs:
        open(f"{tmp}/l.html", "w").write(build(p, w, h, tmp))
        HTML(f"{tmp}/l.html").write_pdf(f"{tmp}/l.pdf")
        subprocess.run(["pdftoppm", "-r", str(96 * 3), "-png", "-singlefile", f"{tmp}/l.pdf", f"{tmp}/l"], check=True)
        Image.open(f"{tmp}/l.png").convert("RGB").resize((int(w * sc), int(h * sc)), Image.LANCZOS).save(path, quality=95, subsampling=0)
    shutil.rmtree(tmp)
