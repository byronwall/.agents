"""Render a resume PDF for the markup artifact.

Usage: <venv>/bin/python -I extract.py resume.pdf OUTDIR

Stacks every page top to bottom into one tall image, with a gray band
between pages, so notes can point at any page.
Writes OUTDIR/page.png (2x, phone numbers and emails blanked) and
OUTDIR/lines.json (page size, line boxes, redaction box, wraps).
Prints every line with its index (notes point at these indices) and
every wrapped item with the word count of its last line.
Needs PyMuPDF (pip install pymupdf).
"""
import json, pathlib, re, sys
import pymupdf

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
BULLETS = tuple("•●▪◦‣–-*")
DANGLE = 3  # a last line with this many words or fewer dangles
GAP = 24  # points of gray between stacked pages

pdf, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(pdf)
tops, y = [], 0
for p in doc:
    tops.append(y)
    y += p.rect.height + GAP
W, H = max(p.rect.width for p in doc), y - GAP

# Find contact strings on every page before redaction, so their lines can be left out.
secrets = set()
for p in doc:
    text = p.get_text()
    secrets |= set(EMAIL.findall(text)) | set(m.group(0) for m in PHONE.finditer(text))

# Collect lines in stacked coordinates, then blank the contact strings.
# Some PDFs (Chrome print) draw bullets as small filled shapes, not text:
# collect those as markers.
lines, rects, marks = [], [], []
for pi, p in enumerate(doc):
    dy = tops[pi]
    for d in p.get_drawings():
        r = d["rect"]
        if d.get("fill") and 1 < r.width < 6 and 1 < r.height < 6 and abs(r.width - r.height) < 1:
            marks.append((r.x1, (r.y0 + r.y1) / 2 + dy))
    for bi, b in enumerate(p.get_text("dict")["blocks"]):
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t and not any(s in t for s in secrets):
                x0, y0, x1, y1 = l["bbox"]
                sz = max(s["size"] for s in l["spans"] if s["text"].strip())
                lines.append({"t": t, "b": [round(v, 1) for v in (x0, y0 + dy, x1, y1 + dy)], "blk": (pi, bi), "sz": sz})
    found = [r for s in secrets for r in p.search_for(s)]
    for r in found:
        p.add_redact_annot(r, fill=(1, 1, 1))
        rects.append(pymupdf.Rect(r.x0, r.y0 + dy, r.x1, r.y1 + dy))
    if found:
        p.apply_redactions()
lines.sort(key=lambda l: (round(l["b"][1]), l["b"][0]))
for l in lines:
    x0, y0, _, y1 = l["b"]
    l["glyph"] = l["t"].startswith(BULLETS)
    l["mark"] = any(x0 - 20 < mx <= x0 and y0 < my < y1 for mx, my in marks)
    l["bullet"] = l["glyph"] or l["mark"]

redact = None
if rects:
    u = rects[0]
    for r in rects[1:]:
        u |= r
    redact = [round(v, 1) for v in u]

# Stack the pages onto one tall page and render it.
sheet = pymupdf.open()
p = sheet.new_page(width=W, height=H)
for pi, src in enumerate(doc):
    dy = tops[pi]
    if pi:
        p.draw_rect(pymupdf.Rect(0, dy - GAP, W, dy), color=None, fill=(0.88, 0.88, 0.88))
    p.show_pdf_page(pymupdf.Rect(0, dy, src.rect.width, dy + src.rect.height), doc, pi)

scale = 2
pix = p.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
pix.save(out / "page.png")

# Wraps: a line continues the one above when it sits in the same block, just
# below it, has the same type size (a smaller "Stack:" line is not a wrap),
# does not start a new bullet, and is either under a bullet's text (indented
# past a text glyph, or aligned with the text after a drawn marker) or
# follows a paragraph line that ran to the right edge.
right = max(l["b"][2] for l in lines)
head_of = {}
for i, l in enumerate(lines):
    above = [j for j in range(i) if lines[j]["b"][1] < l["b"][1] - 2 and lines[j]["b"][0] < l["b"][2]]
    if not above:
        continue
    j = above[-1]
    prev, head = lines[j], lines[head_of.get(j, j)]
    if (l["blk"] != prev["blk"] or l["bullet"] or l["b"][1] - prev["b"][3] > 4
            or abs(l["sz"] - head["sz"]) > 0.5):
        continue
    indented = (head["glyph"] and l["b"][0] > head["b"][0] + 2) or (head["mark"] and abs(l["b"][0] - head["b"][0]) < 2)
    para = not head["bullet"] and prev["b"][2] > right - 70 and abs(l["b"][0] - prev["b"][0]) < 2
    if indented or para:
        head_of[i] = head_of.get(j, j)

last = {}
for i, h in head_of.items():
    last[h] = max(last.get(h, i), i)
wraps = [{"head": h, "tail": t, "words": len(lines[t]["t"].split())} for h, t in sorted(last.items())]

json.dump({
    "page": {"w": p.rect.width, "h": p.rect.height, "pw": pix.width, "ph": pix.height},
    "lines": [{"t": l["t"], "b": l["b"]} for l in lines],
    "redact": redact,
    "wraps": wraps,
}, open(out / "lines.json", "w"))

for i, l in enumerate(lines):
    print(f"[{i:2}] y={l['b'][1]:5.1f} x={l['b'][0]:5.1f} | {l['t'][:100]}")
print(f"\n{len(doc)} page(s) stacked; redacted {len(rects)} contact strings")
print(f"{len(wraps)} wrapped items:")
for w in wraps:
    flag = "  DANGLING" if w["words"] <= DANGLE else ""
    print(f"  lines {w['head']}-{w['tail']}: {w['words']} words on the last line{flag}")
