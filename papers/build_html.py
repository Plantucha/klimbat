# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Render the four papers (Markdown, the source) as HTML pages in the layout of the Tepna preprints.

Usage: python papers/build_html.py           writes papers/html/<name>.html and the front page index.html
       python papers/build_html.py --check   exit 1 if a page on disk differs from what the source gives

No library is needed. The converter knows only the Markdown that the papers use: headings, paragraphs, bullet
and numbered lists, tables, images, code spans and fences, bold, italic, links. It stops if it meets a line
it does not know, so a page is never silently wrong."""
import html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAPERS = ["eeg-paper", "ecg-paper", "oximetry-paper", "body-paper"]


def link(u):
    if re.match(r"^(https?:|mailto:|#)", u): return u
    m = re.match(r"^([a-z]+-paper)\.md(#.*)?$", u)
    if m: return m.group(1) + ".html" + (m.group(2) or "")
    return "../" + u


def inline(s):
    out = []
    for k, part in enumerate(re.split(r"(`[^`]+`)", s)):
        if k % 2: out.append("<code>" + html.escape(part[1:-1], quote=False) + "</code>"); continue
        t = html.escape(part, quote=False)
        t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (link(m.group(2)), m.group(1)), t)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"\*(?=\S)([^*]+?)(?<=\S)\*", r"<em>\1</em>", t)
        out.append(t)
    return "".join(out)


def cells(row):
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def convert(md, name):
    L = md.split("\n"); i = 0; n = len(L); body = []; title = None; front = []; section = ""; in_abs = False
    def close_abs():
        nonlocal in_abs
        if in_abs: body.append("</div>"); in_abs = False
    while i < n:
        s = L[i]
        if not s.strip(): i += 1; continue
        m = re.match(r"^(#{1,3}) +(.*)$", s)
        if m:
            lvl, t = len(m.group(1)), m.group(2).strip(); i += 1
            if lvl == 1:
                if title is not None: sys.exit("%s: a second title" % name)
                title = t; continue
            close_abs(); section = t
            if lvl == 2 and t == "Abstract":
                body.append('<div class="abstract" id="abstract">\n<h2>Abstract</h2>'); in_abs = True
            else:
                body.append('<h%d class="%s" id="%s">%s</h%d>' % (lvl, "sec" if lvl == 2 else "sub", slug(t), inline(t), lvl))
            continue
        if s.startswith("```"):
            j = i + 1
            while j < n and not L[j].startswith("```"): j += 1
            body.append('<pre class="eqn">' + html.escape("\n".join(L[i + 1:j]), quote=False) + "</pre>"); i = j + 1; continue
        m = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)\s*$", s)
        if m:
            j = i + 1
            while j < n and not L[j].strip(): j += 1
            cap = ""
            if j < n and re.match(r"^\*\*Figure ", L[j]): cap = "<figcaption>" + inline(L[j].strip()) + "</figcaption>"; i = j
            body.append('<figure><img src="%s" alt="%s">%s</figure>' % (link(m.group(2)), html.escape(m.group(1)), cap)); i += 1; continue
        if s.startswith("|"):
            j = i
            while j < n and L[j].startswith("|"): j += 1
            rows = [cells(r) for r in L[i:j]]
            if len(rows) < 2 or not all(re.match(r"^:?-+:?$", c) for c in rows[1]): sys.exit("%s line %d: a table without its rule line" % (name, i + 1))
            h = "<thead><tr>" + "".join("<th>%s</th>" % inline(c) for c in rows[0]) + "</tr></thead>"
            b = "".join('<tr%s>' % (' class="hi"' if r and r[0].startswith("**") else "") + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in rows[2:])
            body.append('<div class="tblwrap"><table class="data">%s<tbody>%s</tbody></table></div>' % (h, b)); i = j; continue
        m = re.match(r"^(- |\d+\. )", s)
        if m:
            ordered = m.group(1) != "- "; items = []
            while i < n and L[i].strip():
                m2 = re.match(r"^(- |(\d+)\. )(.*)$", L[i])
                if m2 and (m2.group(1) != "- ") == ordered: items.append([m2.group(2), m2.group(3)])
                elif L[i].startswith("  ") and items: items[-1][1] += " " + L[i].strip()
                else: break
                i += 1
            if ordered:
                cls = ' class="refs"' if section == "References" else ""
                body.append("<ol%s>" % cls + "".join('<li value="%s">%s</li>' % (v, inline(t)) for v, t in items) + "</ol>")
            else:
                body.append("<ul>" + "".join("<li>%s</li>" % inline(t) for _, t in items) + "</ul>")
            continue
        if re.match(r"^(-{3,}|\*{3,})\s*$", s): i += 1; continue
        if re.match(r"^(>|\t| {4})", s): sys.exit("%s line %d: a kind of line this converter does not know: %s" % (name, i + 1, s[:40]))
        j = i; para = []
        while j < n and L[j].strip() and not re.match(r"^(#{1,3} |\||```|- |\d+\. |!\[)", L[j]): para.append(L[j].strip()); j += 1
        text = inline(" ".join(para)); i = j
        if title is not None and not body and not in_abs: front.append(text); continue
        cls = ' class="tbl-cap"' if re.match(r"^<b>Table ", text) else ""
        body.append("<p%s>%s</p>" % (cls, text))
    close_abs()
    if title is None or not front: sys.exit("%s: no title or no author line" % name)
    page = "\n".join(body)
    left = re.findall(r"\*\*|\]\(|^\|", re.sub(r"<(code|pre)[^>]*>.*?</\1>", "", page, flags=re.S), flags=re.M)
    if left: sys.exit("%s: %d Markdown marks were left in the page" % (name, len(left)))
    return TEMPLATE % {"file": name, "title_text": html.escape(re.sub(r"[*`]", "", title)), "title": inline(title), "byline": front[0],
                       "meta": "".join('<p class="meta">%s</p>' % t for t in front[1:]) or '<p class="meta">Source of this page: <a href="../%s.md">%s.md</a></p>' % (name, name),
                       "body": page}


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head>
<!--
  %(file)s.html: Klimbat. Made by papers/build_html.py from papers/%(file)s.md. Do not edit this file.
  Copyright 2026 Michal Planicka. Text and figures: CC BY 4.0.
-->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%(title_text)s (Klimbat preprint)</title>
<link rel="stylesheet" href="paper.css">
</head>
<body>
<div class="sheet">
<a class="toplink" href="../../index.html">&larr; Klimbat</a>
<div class="banner">Klimbat Working Preprint &middot; not peer-reviewed</div>
<h1 class="title">%(title)s</h1>
<p class="byline">%(byline)s</p>
%(meta)s
%(body)s
<p class="footer">Klimbat, a byproduct project of Tepna. Not a medical device: these models and formulas do not diagnose or treat any condition. Research and personal use only. &copy; 2026 Michal Planicka. Text and figures under CC BY 4.0.</p>
</div>
</body></html>
"""


INDEX = """<!DOCTYPE html>
<html lang="en"><head>
<!--
  index.html: Klimbat, the front page of the site. Made by papers/build_html.py from README.md and the papers.
  Do not edit this file. Copyright 2026 Michal Planicka. Text: CC BY 4.0.
-->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Klimbat: small sleep stagers from open data</title>
<link rel="stylesheet" href="papers/html/paper.css">
</head>
<body>
<div class="sheet">
<a class="toplink" href="https://github.com/Plantucha/klimbat">github.com/Plantucha/klimbat &rarr;</a>
<div class="banner">Klimbat &middot; a byproduct project of Tepna</div>
<h1 class="title">Klimbat: small sleep stagers from open data</h1>
<p class="byline">Michal Planicka (ORCID 0009-0008-3501-3596), Tepna project</p>
<p class="meta"><em>Klimbat is the Czech word for "to nod off".</em></p>
<div class="abstract">
<p>Klimbat reads one night of EEG, heart or oximeter signal and names the sleep stage of every 30 seconds. Every released model was fitted on openly licensed recordings only and scored on 994 clinic nights that no model had seen. The models, the code and the full record of how they were made, the failed ideas included, are in the <a href="https://github.com/Plantucha/klimbat">repository</a>.</p>
</div>
<h2 class="sec" id="papers">The papers</h2>
<ul>%(papers)s</ul>
<h2 class="sec" id="models">The models</h2>
%(table)s
<p>Kappa is Cohen's kappa against the human scorers, four classes (wake, light, deep, REM), on the 994 unseen clinic nights. The <a href="https://github.com/Plantucha/klimbat#readme">README</a> says how to read the numbers.</p>
<h2 class="sec" id="files">Code and weights</h2>
<ul><li><a href="https://github.com/Plantucha/klimbat">The repository</a>: formulas, feature code, network code, fit scripts, the run record and the checks.</li><li><a href="https://github.com/Plantucha/klimbat/releases">The weight files</a>: 101 files in four archives.</li><li>Archived with a DOI: <a href="https://doi.org/10.5281/zenodo.24862629">10.5281/zenodo.24862629</a> (code, formulas and weights).</li><li>Code under Apache-2.0. Weights, coefficient tables, papers and figures under CC BY 4.0.</li></ul>
<p class="footer">Klimbat, a byproduct project of <a href="https://github.com/Plantucha/Tepna">Tepna</a>. Not a medical device: these models and formulas do not diagnose or treat any condition. Research and personal use only. &copy; 2026 Michal Planicka.</p>
</div>
</body></html>
"""


def index_page():
    """The front page: the table of models as README.md has it, and the titles of the papers."""
    L = open(os.path.join(HERE, "..", "README.md"), encoding="utf-8").read().split("\n")
    at = [k for k, s in enumerate(L) if s.startswith("| Model | Signal |")]
    if len(at) != 1: sys.exit("index: the table of models was not found once in README.md")
    j = at[0]
    while j < len(L) and L[j].startswith("|"): j += 1
    rows = [cells(r) for r in L[at[0]:j]]
    h = "<thead><tr>" + "".join("<th>%s</th>" % inline(c) for c in rows[0]) + "</tr></thead>"
    b = "".join("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in rows[2:])
    table = '<div class="tblwrap"><table class="data">%s<tbody>%s</tbody></table></div>' % (h, b)
    if "](" in table or "**" in table: sys.exit("index: Markdown marks were left in the table")
    items = []
    for name in PAPERS:
        md = open(os.path.join(HERE, name + ".md"), encoding="utf-8").read()
        t = [s for s in md.split("\n") if s.startswith("# ")][0][2:].strip()
        m = re.search(r"^DOI of this paper(?:, all versions)?: \[(10\.[^\]]+)\]", md, flags=re.M)
        if not m: sys.exit("index: %s has no DOI line" % name)
        items.append('<li><a href="papers/html/%s.html">%s</a> <a href="https://doi.org/%s">doi:%s</a></li>' % (name, inline(t), m.group(1), m.group(1)))
    return INDEX % {"papers": "".join(items), "table": table}


def main():
    check = "--check" in sys.argv[1:]; out = os.path.join(HERE, "html"); os.makedirs(out, exist_ok=True); bad = 0
    page = index_page(); p = os.path.join(HERE, "..", "index.html")
    if check:
        same = os.path.exists(p) and open(p, encoding="utf-8").read() == page
        print("%-16s %s" % ("index", "up to date" if same else "DIFFERS from its source")); bad += not same
    else:
        open(p, "w", encoding="utf-8", newline="\n").write(page); print("wrote index.html (%d bytes)" % len(page.encode("utf-8")))
    for name in PAPERS:
        page = convert(open(os.path.join(HERE, name + ".md"), encoding="utf-8").read(), name); p = os.path.join(out, name + ".html")
        if check:
            same = os.path.exists(p) and open(p, encoding="utf-8").read() == page
            print("%-16s %s" % (name, "up to date" if same else "DIFFERS from its source")); bad += not same
        else:
            open(p, "w", encoding="utf-8", newline="\n").write(page); print("wrote html/%s.html (%d bytes)" % (name, len(page.encode("utf-8"))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
