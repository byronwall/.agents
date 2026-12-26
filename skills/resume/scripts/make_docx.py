"""Make a resume in Word, with a PDF preview beside it.

Usage: python3 make_docx.py resume.json out.docx [body_pt] [margin_in]

Needs python-docx. The preview uses LibreOffice, or Chrome if that is missing.
"""
import html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

src, out = sys.argv[1:3]
pt = float(sys.argv[3]) if len(sys.argv) > 3 else 12
margin = float(sys.argv[4]) if len(sys.argv) > 4 else 0.75
if pt < 11 or margin < 0.75:
    sys.exit("Keep text at 11 pt or more and margins at 0.75 in or more. Cut a line instead.")
if Path(out).exists():
    sys.exit(f"{out} already exists. Choose a new name.")

data = json.loads(Path(src).read_text(encoding="utf-8"))
doc = Document()
page = doc.sections[0]
page.page_width, page.page_height = Inches(8.5), Inches(11)
page.left_margin = page.right_margin = page.top_margin = page.bottom_margin = Inches(margin)

for name in ("Normal", "List Bullet"):
    st = doc.styles[name]
    st.font.name, st.font.size = "Times New Roman", Pt(pt)
    st.paragraph_format.space_before = st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1


def para(*runs, style=None, size=None, center=False, before=0):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_before = Pt(before)
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text, bold in runs:
        r = p.add_run(text)
        r.bold = bold
        if size:
            r.font.size = Pt(size)
    return p


para((data["name"], True), size=pt + 6, center=True)
para((data["contact"], False), center=True)
if data.get("summary"):
    para((data["summary"], False), center=True, before=3)

for sec in data["sections"]:
    p = para((sec["title"], True), size=pt + 1, before=6)
    p.paragraph_format.keep_with_next = True
    line = OxmlElement("w:pBdr")
    edge = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "4"), ("space", "1"), ("color", "auto")):
        edge.set(qn(f"w:{k}"), v)
    line.append(edge)
    p._p.get_or_add_pPr().insert_element_before(line, "w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc")
    for item in sec["items"]:
        if item.get("head"):
            runs = [(item["head"], True)]
            if item.get("role"):
                runs.append((" | " + item["role"], False))
            if item.get("right"):
                runs.append(("\t" + item["right"], False))
            p = para(*runs)
            p.paragraph_format.tab_stops.add_tab_stop(Inches(8.5 - 2 * margin), WD_TAB_ALIGNMENT.RIGHT)
        if item.get("note"):
            para((item["note"], False))
        for b in item.get("bullets", []):
            para((b, False), style="List Bullet")

doc.save(out)
print(f"Saved {out}")



def preview_html():
    e = html.escape
    h = [f"<style>@page{{size:letter;margin:{margin}in}}*{{margin:0;padding:0}}"
         f"body{{font:{pt}pt/1.15 'Times New Roman',serif}}h1,.c{{text-align:center}}h1{{font-size:{pt + 6}pt}}"
         f"h2{{font-size:{pt + 1}pt;margin-top:6pt;border-bottom:.5pt solid}}"
         ".r{display:flex;justify-content:space-between}ul{padding-left:.25in}</style>",
         f"<h1>{e(data['name'])}</h1><p class=c>{e(data['contact'])}</p><p class=c>{e(data.get('summary', ''))}</p>"]
    for sec in data["sections"]:
        h.append(f"<h2>{e(sec['title'])}</h2>")
        for it in sec["items"]:
            if it.get("head"):
                role = " | " + e(it["role"]) if it.get("role") else ""
                h.append(f"<p class=r><span><b>{e(it['head'])}</b>{role}</span><span>{e(it.get('right', ''))}</span></p>")
            if it.get("note"):
                h.append(f"<p>{e(it['note'])}</p>")
            if it.get("bullets"):
                h.append("<ul>" + "".join(f"<li>{e(b)}</li>" for b in it["bullets"]) + "</ul>")
    return "<!doctype html><meta charset=utf-8>" + "".join(h)


pdf = Path(out).resolve().with_suffix(".pdf")
office = shutil.which("soffice") or shutil.which("libreoffice")
mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
chrome = next((c for n in ("google-chrome", "chromium", "chrome", mac) if (c := shutil.which(n))), None)
if pdf.exists():
    sys.exit(f"Preview skipped: {pdf} already exists.")
with tempfile.TemporaryDirectory() as tmp:
    if office:
        cmd = [office, "--headless", "--convert-to", "pdf", "--outdir", str(pdf.parent), out]
    elif chrome:
        page_html = Path(tmp) / "r.html"
        page_html.write_text(preview_html(), encoding="utf-8")
        cmd = [chrome, "--headless", "--use-mock-keychain", "--password-store=basic", f"--user-data-dir={tmp}/p",
               "--no-pdf-header-footer", f"--print-to-pdf={pdf}", page_html.as_uri()]
    else:
        sys.exit("Page count NOT checked: no LibreOffice or Chrome. Open the file in Word.")
    try:
        subprocess.run(cmd, capture_output=True, timeout=60)
    except subprocess.TimeoutExpired:
        pass
if not pdf.exists():
    sys.exit("Page count NOT checked: the preview failed. Open the file in Word.")
pages = len(re.findall(rb"/Type\s*/Page\b", pdf.read_bytes()))
print(f"Preview {pdf}: {pages} page(s)" + ("" if office else ", approximate. Confirm in Word."))
