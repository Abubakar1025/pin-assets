#!/usr/bin/env python3
"""Pre-publish QA for a plan. Exit code 1 if any ERROR.

Usage: python3 system/qa.py plans/<batch>.json
Checks every pin: spelling (all visible text + title + description), doubled words, number in the
headline vs item count, numbering, missing fields, title length, banned health claims, missing
sources on health facts/lists, duplicate pin ids, and that rendered files exist and are full size.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANNED = [r"\bcures?\b", r"\breverse[sd]?\b", r"\bunclog", r"\brebuild", r"\bdetox", r"\bguarantee", r"\bmiracle",
          r"\bmelts? (belly )?fat", r"\bheals?\b", r"\bkills? (cancer|virus)", r"\bdoctors hate", r"\bnever get sick"]
ALLOW = set("""gumroad pinterest utm abu bakar kefir omega curcumin bromelain capsaicin melatonin hippocampus cdc nih
harvard mayo fiber cushioned overthinking pkt twemoji grams carb carbs snack snacks scrolling kettle dopamine cortisol
infographic ebook ebooks probiotic probiotics prebiotic prebiotics multivitamin multivitamins b12 d3 hydrated hydration lally ok vs am pm journaling tv grandkids prediabetes chia steadi nhlbi naproxen nsaid acc bp dash aha
""".split())

def words(t):
    return re.findall(r"[A-Za-z][A-Za-z'\-]*[A-Za-z]|[A-Za-z]", t)

def texts(p):
    out = [p.get(k, "") for k in ("headline", "headline2", "pill", "sub", "kicker", "fact", "myth", "footer", "note", "sticker", "cta", "title", "desc", "alt")]
    out += [x.split("|")[0] + " " + (x.split("|")[1] if "|" in x else "") for x in p.get("items", [])]
    return [re.sub(r"[\[\]=]", " ", t or "") for t in out]

def main():
    from spellchecker import SpellChecker
    sp = SpellChecker()
    plan = json.load(open(sys.argv[1])); errs, warns = [], []
    ids = [p["id"] for p in plan["pins"]]
    if len(ids) != len(set(ids)): errs.append("duplicate pin ids")
    for p in plan["pins"]:
        pid = p["id"]; allt = " ".join(texts(p))
        for k in ("board", "ebook", "template", "date", "time", "title", "desc"):
            if not p.get(k): errs.append(f"{pid}: missing {k}")
        if len(p.get("title", "")) > 100: errs.append(f"{pid}: title over 100 chars")
        bad = [w for w in sp.unknown([x for w in words(allt) for x in w.lower().strip("'-").split('-') if x]) if w not in ALLOW and not w.isdigit()]
        if bad: errs.append(f"{pid}: check spelling -> {sorted(set(bad))}")
        for m in re.finditer(r"\b(\w+) \1\b", allt, re.I): errs.append(f"{pid}: doubled word '{m.group(0)}'")
        for b in BANNED:
            if re.search(b, allt, re.I): errs.append(f"{pid}: risky health claim '{re.search(b, allt, re.I).group(0)}'")
        items = [i for i in p.get("items", []) if not i.startswith("==")]
        m = re.match(r"\s*(\d+)\b", re.sub(r"[\[\]]", "", p.get("headline", "") + " " + p.get("pill", "")))
        if m and items and int(m.group(1)) != len(items): errs.append(f"{pid}: headline says {m.group(1)} but has {len(items)} items")
        if p["template"] in ("fact", "myth", "grid", "list") and p["board"] not in ("psychology",) and not (p.get("source") or p.get("note")):
            warns.append(f"{pid}: no source/note line")
        for ext in ([".jpg"] + ([".mp4"] if p.get("type") == "video" else []) + (["-music.mp4"] if p.get("still_video") else [])):
            f = os.path.join(ROOT, "pins", plan["batch"], pid + ext)
            if not os.path.exists(f): errs.append(f"{pid}: missing file {ext}")
            elif ext == ".jpg":
                from PIL import Image
                if Image.open(f).size[0] < 1500: errs.append(f"{pid}: image below 1500px wide")
    for e in errs: print("ERROR", e)
    for w in warns: print("WARN ", w)
    print("QA PASS" if not errs else f"QA FAIL ({len(errs)} errors)")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
