#!/usr/bin/env python3
"""Build reports/SMX-WP-2026-01_<LANG>.pdf from reports/SMX-WP-2026-01_<LANG>.md.

Usage: python3 scripts/build_paper.py [en|el ...]     (default: both)
Needs Chromium (headless print to PDF) and poppler's pdfinfo. Fonts: the bundled JetBrains Mono in assets/fonts.
The Markdown reader below handles only what the papers use: front matter, ## headings, paragraphs, lists,
tables, images, **bold**, `code` and [links](url).
"""
import html, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP, FONTS = ROOT / "reports", ROOT / "assets" / "fonts"
e = html.escape


def inline(t):
    parts = re.split(r"(`[^`]+`)", t)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{e(p[1:-1])}</code>")
            continue
        p = e(p, quote=False)
        p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
        p = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', p)
        out.append(p)
    return "".join(out)


def body(md):
    lines, out, i = md.splitlines(), [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        if ln.startswith("## "):
            title = ln[3:]
            cls = ' class="appendix"' if re.match(r"(Appendix|Παράρτημα) ", title) else ""
            out.append(f"<h2{cls}>{inline(title)}</h2>"); i += 1; continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", ln)
        if m:
            src = (REP / m[2]).resolve().as_uri()
            out.append(f'<figure><img src="{src}" alt="{e(m[1])}"><figcaption>{e(m[1])}</figcaption></figure>'); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, rest = rows[0], [r for r in rows[2:]]
            t = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rest)
            out.append(t + "</tbody></table>"); continue
        if re.match(r"(- |\d+\. )", ln):
            tag = "ol" if ln[0].isdigit() else "ul"; items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i])); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(## |\||- |\d+\. |!\[)", lines[i]):
            para.append(lines[i]); i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(out)


CSS = """
:root{--paper:#111513;--ink:#eef0e8;--muted:#bcc6bd;--line:#303a32;--accent:#c2f66d;--panel:#1b231d}
@page{size:A4;margin:14mm 15mm 15mm;background:#111513;
 @bottom-left{content:"%(foot)s";font-family:'JB';font-size:6.6pt;color:#a0aba2;letter-spacing:.06em}
 @bottom-right{content:counter(page) " / " counter(pages);font-family:'JB';font-size:6.6pt;color:#a0aba2}}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html{background:var(--paper)}
body{margin:0;background:var(--paper);color:#d8ddd2;font-family:'JB',monospace;font-size:8.2pt;line-height:1.55;font-variant-ligatures:none}
a{color:var(--accent);text-decoration:none}
b{color:var(--ink)}
code{font-family:inherit;font-size:.92em;background:var(--panel);border:.4pt solid var(--line);padding:0 .8mm;border-radius:.5mm;color:var(--ink)}
.top{border-bottom:.6pt solid var(--line);padding-bottom:6mm;margin-bottom:6mm}
.mark{font-weight:700;font-size:10pt;color:var(--muted)}
.mark i{font-style:normal;color:var(--accent)}
.series{margin-top:5mm;font-size:6.8pt;letter-spacing:.2em;text-transform:uppercase;color:var(--accent)}
h1{margin:2.5mm 0 0;font-size:22pt;line-height:1.1;letter-spacing:-.03em;color:var(--ink)}
.sub{margin-top:2.5mm;font-size:10pt;color:var(--muted)}
.meta{margin-top:4mm;display:flex;flex-wrap:wrap;gap:2mm 6mm;font-size:7.2pt;color:#a0aba2}
.meta b{color:var(--ink);font-weight:500}
h2{margin:7mm 0 3mm;font-size:11pt;color:var(--ink);letter-spacing:-.01em;border-left:1.6pt solid var(--accent);padding-left:3mm;break-after:avoid}
h2.appendix{break-before:page}
p{margin:0 0 2.4mm}
ul,ol{margin:0 0 2.6mm;padding-left:5mm}
li{margin-bottom:1mm}
table{width:100%%;border-collapse:collapse;margin:1mm 0 3.5mm;font-size:7.1pt;line-height:1.4;break-inside:auto}
th{text-align:left;color:var(--accent);font-weight:700;border-bottom:.8pt solid var(--line);padding:1.2mm 1.6mm}
td{border-bottom:.4pt solid var(--line);padding:1.1mm 1.6mm;vertical-align:top}
tr{break-inside:avoid}
tbody tr:nth-child(even) td{background:#151b17}
figure{margin:2mm 0 4mm;break-inside:avoid}
figure img{width:100%%;display:block;border:.5pt solid var(--line)}
figcaption{margin-top:1.2mm;font-size:6.9pt;color:#a0aba2}
"""


def build(lang):
    src = (REP / f"SMX-WP-2026-01_{lang.upper()}.md").read_text()
    fm, md = re.match(r"---\n(.*?)\n---\n(.*)", src, re.S).groups()
    meta = dict(l.split(": ", 1) for l in fm.splitlines())
    face = "".join(f"@font-face{{font-family:'JB';font-weight:{w};font-style:normal;src:url('{(FONTS / f'JetBrainsMono-{n}.ttf').as_uri()}')}}"
                   for w, n in ((400, "Regular"), (500, "Medium"), (700, "Bold")))
    foot = f"{meta['id']} · {meta['author']} · lefteros.com"
    lab = {"en": ("Author", "Published", "Document"), "el": ("Συγγραφέας", "Δημοσίευση", "Έγγραφο")}[lang]
    doc = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>{e(meta['title'])} ({meta['id']})</title>
<style>{face}{CSS % {'foot': foot}}</style></head><body>
<header class="top"><div class="mark">lefteros<i>_</i></div><div class="series">{e(meta['series'])}</div>
<h1>{e(meta['title'])}</h1>
<div class="meta"><span>{lab[0]}: <a href="https://github.com/Somnius"><b>{e(meta['author'])}</b></a></span><span>{lab[1]}: <b>{e(meta['date'])}</b></span><span>{lab[2]}: <b>{meta['id']}</b></span>
<span><a href="https://lefteros.com">lefteros.com</a></span><span><a href="https://github.com/Somnius/Local-LLM-Coding-Benchmark">github.com/Somnius/Local-LLM-Coding-Benchmark</a></span><span>DOI: <a href="https://doi.org/10.5281/zenodo.25418234"><b>10.5281/zenodo.25418234</b></a></span></div></header>
{body(md)}
</body></html>"""
    build_dir = REP / "build"; build_dir.mkdir(exist_ok=True)
    h = build_dir / f"{meta['id']}_{lang.upper()}.html"; h.write_text(doc)
    pdf = REP / f"{meta['id']}_{lang.upper()}.pdf"
    subprocess.run(["nice", "-n", "10", "chromium", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", h.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pages = [l for l in subprocess.check_output(["pdfinfo", str(pdf)]).decode().splitlines() if l.startswith("Pages")][0]
    print(pdf.name, pages.split()[-1], "pages")


if __name__ == "__main__":
    for lang in (sys.argv[1:] or ["en", "el"]):
        build(lang)
