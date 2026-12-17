#!/usr/bin/env python3
# build_pdf.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Print the four paper pages of papers/html/ to PDF files with a Chrome or Chromium program, headless.

    python papers/build_html.py            # first: the pages from the Markdown sources
    python papers/build_pdf.py OUT_DIR     # then: OUT_DIR/klimbat-<name>-paper.pdf, one file per paper

The PDF files of the paper records were printed this way, with no header and no footer of the browser. The files in
papers/pdf/ are a printing of the pages as they are in this repository. Two
printings of one page can differ in their bytes, because the program writes the time of the printing into the file.
A relative link of a page is printed as a link to the repository; a file that still holds a link to a file of the
printing machine is not kept.
Exit code 0 when every file was written."""
import os, re, shutil, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PAPERS = ('eeg', 'ecg', 'oximetry', 'body')
SITE = 'https://github.com/Plantucha/klimbat/blob/main/'


def for_print(text):
    """The page with every relative link made a link to the repository. The browser prints a relative link as a link
    to a file of the machine that prints, with the names of its folders in it."""
    def fix(m):
        if re.match(r'^(https?:|mailto:|#)', m.group(2)): return m.group(0)
        return m.group(1) + SITE + os.path.normpath(os.path.join('papers', 'html', m.group(2))).replace(os.sep, '/') + '"'
    return re.sub(r'(<a\b[^>]*?\bhref=")([^"]*)"', fix, text)


def file_links(pdf):
    """Count of link targets of a PDF file that name a file of a machine, in its plain bytes and in its packed streams."""
    b = open(pdf, 'rb').read(); parts = [b]
    for m in re.finditer(rb'stream\r?\n', b):
        try: parts.append(zlib.decompress(b[m.end():b.find(b'endstream', m.end())]))
        except Exception: pass
    return sum(len(re.findall(rb'/URI\s*\(file:', x)) for x in parts)


def main(a):
    if len(a) != 1: print(__doc__); return 2
    chrome = next((p for p in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'chrome')) if p), None)
    if not chrome: print('build_pdf: no Chrome or Chromium program was found'); return 1
    out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True); bad = 0
    for p in PAPERS:
        page = os.path.join(HERE, 'html', p + '-paper.html'); pdf = os.path.join(out, 'klimbat-' + p + '-paper.pdf')
        if not os.path.exists(page): print('build_pdf: no page ' + page + ' (run build_html.py first)'); bad += 1; continue
        tmp = os.path.join(HERE, 'html', '.print-' + p + '-paper.html')      # beside the page: its figures and its style sheet are found
        open(tmp, 'w', encoding='utf-8').write(for_print(open(page, encoding='utf-8').read()))
        try:
            with tempfile.TemporaryDirectory() as prof:
                subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--user-data-dir=' + prof, '--no-pdf-header-footer',
                                '--print-to-pdf=' + pdf, 'file://' + tmp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        finally:
            os.remove(tmp)
        ok = os.path.exists(pdf) and os.path.getsize(pdf) > 10000
        if ok and file_links(pdf): print('  FAIL  ' + os.path.basename(pdf) + ' holds a link to a file of this machine'); os.remove(pdf); bad += 1; continue
        bad += not ok
        print(('  ok    ' if ok else '  FAIL  ') + os.path.basename(pdf) + ((' %d bytes' % os.path.getsize(pdf)) if ok else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
