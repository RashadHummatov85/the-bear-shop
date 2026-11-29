"""Turn docs/source/*.md into docs/*.pdf (Markdown -> HTML -> Microsoft Edge 'print to PDF').

Usage: python tools/build_pdfs.py [name ...]
Needs: pip install markdown, and Microsoft Edge (or Chrome) installed.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "source"
OUT = ROOT / "docs"

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]

CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #161412; }
.cover { border-bottom: 3px solid #B42318; padding-bottom: 10px; margin-bottom: 18px; }
.cover .brand { color: #B42318; font-weight: bold; letter-spacing: .08em; font-size: 9pt; }
.cover h1 { font-size: 22pt; margin: 4px 0 2px; border: 0; page-break-before: avoid; }
.cover .sub { color: #5C5650; font-size: 11pt; }
.cover .meta { color: #8C857E; font-size: 9pt; margin-top: 6px; }
h1 { font-size: 15pt; color: #161412; border-bottom: 1px solid #E8E3DD; padding-bottom: 3px; margin-top: 22px; }
h2 { font-size: 12.5pt; margin-top: 16px; }
h3 { font-size: 11pt; }
h1, h2, h3 { page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.6pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #F7F5F2; text-align: left; }
th, td { border: 1px solid #DDD6CE; padding: 3px 5px; vertical-align: top; }
img { max-width: 100%; max-height: 225mm; display: block; margin: 8px auto; page-break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #F7F5F2; padding: 0 2px; }
blockquote { border-left: 3px solid #FDB022; margin: 8px 0; padding: 2px 12px; color: #5C5650; }
p { margin: 5px 0 7px; }
li { margin: 2px 0; }
.wide table { font-size: 7.6pt; }
td:first-child { white-space: nowrap; }
"""


def front_matter(text):
    meta = {}
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip().strip('"')
        text = text[m.end():]
    return meta, text


def to_html(md_path):
    meta, body = front_matter(md_path.read_text(encoding="utf-8").replace("\r\n", "\n"))
    body = re.sub(r"<!-- /?AUTO:\w+ -->\n?", "", body)
    html = markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists"])
    # images are relative to the .md file; make them absolute for the browser
    html = re.sub(r'src="([^":]+)"', lambda m: 'src="%s"' % (md_path.parent / m.group(1)).resolve().as_uri(), html)
    wide = " wide" if md_path.stem.startswith(("03", "04")) else ""
    return """<!doctype html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style></head>
<body class="%s"><div class="cover"><div class="brand">THE BEAR · SOFTWARE ENGINEERING PROJECT</div>
<h1>%s</h1><div class="sub">%s</div><div class="meta">Rashad Hummatov · December 2026 ·
github.com/RashadHummatov85/the-bear-shop</div></div>%s</body></html>""" % (
        meta.get("title", md_path.stem), CSS, wide, meta.get("title", md_path.stem).replace("THE BEAR – ", ""),
        meta.get("subtitle", ""), html)


def print_pdf(html, pdf):
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if browser is None:
        raise SystemExit("Edge or Chrome not found")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--user-data-dir=" + str(Path(tmp) / "profile"),
                        "--print-to-pdf=" + str(pdf), page.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


if __name__ == "__main__":
    names = sys.argv[1:]
    for md in sorted(SRC.glob("*.md")):
        if names and md.stem not in names:
            continue
        pdf = OUT / (md.stem + ".pdf")
        print_pdf(to_html(md), pdf)
        print("%-28s %8d bytes" % (pdf.name, pdf.stat().st_size))
