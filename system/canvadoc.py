#!/usr/bin/env python3
"""Build Canva scripts .docx in the user's Final Script format: real Word bullets, every bullet exactly 2 lines, no em dashes."""
import copy, sys, json, docx
TEMPLATE = "/mnt/user-data/uploads/Organized/01_Final_Scripts/Final Script 151-200.docx"
MAXL, MINL = 46, 22

def check(s):
    errs = []
    for b in s["bullets"]:
        l1, l2 = b
        for l in (l1, l2):
            if not (MINL <= len(l) <= MAXL): errs.append(f"len {len(l)}: {l}")
            if any(c in l for c in "—–→"): errs.append(f"dash: {l}")
    if not 8 <= len(s["bullets"]) <= 12: errs.append("bullet count")
    return errs

def build(scripts, out):
    d = docx.Document(TEMPLATE)
    body = d.element.body
    paras = d.paragraphs
    bullet = next(p for p in paras if p.text.startswith("The best blood purifying vegetable"))
    btemplate = copy.deepcopy(bullet._p)
    for p in list(paras): body.remove(p._p)
    sect = body.sectPr
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls, qn
    numbering = d.part.numbering_part.element
    absn = parse_xml(f'<w:abstractNum {nsdecls("w")} w:abstractNumId="99"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2022"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="540" w:hanging="360"/></w:pPr><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/></w:rPr></w:lvl></w:abstractNum>')
    first_num = numbering.find(qn("w:num"))
    (first_num.addprevious(absn) if first_num is not None else numbering.append(absn))
    numbering.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="99"><w:abstractNumId w:val="99"/></w:num>'))
    numpr = btemplate.find(qn("w:pPr")).find(qn("w:numPr"))
    numpr.find(qn("w:numId")).set(qn("w:val"), "99")
    try: numpr.find(qn("w:ilvl")).set(qn("w:val"), "0")
    except Exception: pass
    def newp(text="", bold=False, tpl=None):
        if tpl is None:
            p = d.add_paragraph()
        else:
            el = copy.deepcopy(tpl)
            for ch in list(el):
                if ch.tag.endswith('}r'): el.remove(ch)
            sect.addprevious(el); p = docx.text.paragraph.Paragraph(el, d._body)
        if text:
            r = p.add_run(text); r.bold = bold or None
        return p
    for s in scripts:
        e = check(s)
        if e: raise SystemExit("FORMAT ERRORS:\n" + "\n".join(e))
        newp(f"Heading {s['n']}: {s['heading']}", True)
        newp(f"Script {s['n']}:", True)
        newp(s["title"][0] + "\n" + s["title"][1], True)
        for l1, l2 in s["bullets"]: newp(l1 + "\n" + l2, False, btemplate)
        newp(s["follow"])
        newp(f"Caption {s['n']}:", True)
        newp(s["caption"])
        newp("")
    d.save(out)

if __name__ == "__main__":
    data = json.load(open(sys.argv[1])); build(data, sys.argv[2]); print("saved", sys.argv[2])
