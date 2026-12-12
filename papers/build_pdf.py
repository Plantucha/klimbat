#!/usr/bin/env python3
# build_pdf.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Print the four paper pages of papers/html/ to PDF files with a Chrome or Chromium program, headless.

    python papers/build_html.py            # first: the pages from the Markdown sources
    python papers/build_pdf.py OUT_DIR     # then: OUT_DIR/klimbat-<name>-paper.pdf, one file per paper

The PDF files of the paper records were printed this way, with no header and no footer of the browser. Two
printings of one page can differ in their bytes, because the program writes the time of the printing into the file.
Exit code 0 when every file was written."""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PAPERS = ('eeg', 'ecg', 'oximetry', 'body')


def main(a):
    if len(a) != 1: print(__doc__); return 2
    chrome = next((p for p in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'chrome')) if p), None)
    if not chrome: print('build_pdf: no Chrome or Chromium program was found'); return 1
    out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True); bad = 0
    for p in PAPERS:
        page = os.path.join(HERE, 'html', p + '-paper.html'); pdf = os.path.join(out, 'klimbat-' + p + '-paper.pdf')
        if not os.path.exists(page): print('build_pdf: no page ' + page + ' (run build_html.py first)'); bad += 1; continue
        with tempfile.TemporaryDirectory() as prof:
            subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-first-run', '--user-data-dir=' + prof, '--no-pdf-header-footer',
                            '--print-to-pdf=' + pdf, 'file://' + page], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        ok = os.path.exists(pdf) and os.path.getsize(pdf) > 10000; bad += not ok
        print(('  ok    ' if ok else '  FAIL  ') + os.path.basename(pdf) + ((' %d bytes' % os.path.getsize(pdf)) if ok else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
