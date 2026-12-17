# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Checks on the repository itself, not on the models. Usage: python check_repo.py

1. every relative link and image of every Markdown file points to a file that exists, and its anchor to a heading;
2. every code file carries a licence line and parses (Python) ;
3. no file holds a path of a private machine;
4. the HTML pages of the papers are what papers/build_html.py makes from the Markdown source;
5. the requirement files and the workflows name the same versions."""
import ast, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def files():
    out = []
    for d, ds, fs in os.walk(ROOT):
        # not the repository: hidden folders (but the workflows), caches, and a virtual environment under any name
        ds[:] = [x for x in ds if x not in ("__pycache__", "node_modules", "venv", "env")
                 and not (x.startswith(".") and x != ".github")
                 and not os.path.exists(os.path.join(d, x, "pyvenv.cfg"))]
        out += [os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/") for f in fs]
    return sorted(out)


def anchors(path):
    t = open(path, encoding="utf-8").read()
    return {re.sub(r"[^a-z0-9 _\-]", "", h.lower()).strip().replace(" ", "-") for h in re.findall(r"^#+ +(.*)$", t, flags=re.M)}


def main():
    bad = 0; F = files(); n_links = 0
    for f in [x for x in F if x.endswith(".md")]:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        for m in re.finditer(r"\]\(([^)\s]+)\)", t):
            u = m.group(1)
            if re.match(r"^(https?:|mailto:)", u): continue
            n_links += 1; path, _, frag = u.partition("#")
            tgt = os.path.normpath(os.path.join(ROOT, os.path.dirname(f), path)) if path else os.path.join(ROOT, f)
            if not os.path.exists(tgt): print("broken link  %s -> %s" % (f, u)); bad += 1
            elif frag and tgt.endswith(".md") and frag not in anchors(tgt): print("no such heading  %s -> %s" % (f, u)); bad += 1
    print("links: %d relative links checked" % n_links)
    code = [x for x in F if x.endswith((".py", ".mjs", ".js"))]
    for f in code:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        if "SPDX-License-Identifier" not in t: print("no licence line  %s" % f); bad += 1
        if f.endswith(".py"):
            try: ast.parse(t)
            except SyntaxError as e: print("does not parse  %s: %s" % (f, e)); bad += 1
    print("code: %d files have a licence line; the Python files parse" % len(code))
    private = re.compile(r"/home/[a-z]|/srv/[a-z]|/mnt/[a-z]|[A-Z]:\\\\Users|192\.168\.\d")
    n_text = 0
    for f in F:
        if f.endswith((".png", ".safetensors", ".pdf")) or f == "check_repo.py": continue
        n_text += 1
        for k, line in enumerate(open(os.path.join(ROOT, f), encoding="utf-8", errors="replace"), 1):
            if private.search(line): print("private path  %s:%d" % (f, k)); bad += 1
    print("paths: %d text files hold no path of a private machine" % n_text)
    cff = open(os.path.join(ROOT, "CITATION.cff"), encoding="utf-8").read(); n_cff = 0
    for name in ("eeg", "ecg", "oximetry", "body"):
        x = open(os.path.join(ROOT, "papers", name + "-paper.md"), encoding="utf-8").read()
        title = x.split("\n", 1)[0].lstrip("# ").strip()
        d = re.search(r"DOI of this paper, all versions: \[(10\.5281/zenodo\.\d+)\]", x)
        for what, ok in (("title", 'title: "%s"' % title in cff), ("DOI", bool(d) and "doi: %s\n" % d.group(1) in cff)):
            n_cff += 1
            if not ok: print("citation file  the %s of the %s paper is not in CITATION.cff" % (what, name)); bad += 1
    v = re.search(r"^version: (\d+)\.(\d+)\.(\d+)$", cff, re.M)
    try: tags = subprocess.check_output(["git", "-C", ROOT, "tag", "--list", "v*"], stderr=subprocess.DEVNULL).decode().split()
    except Exception: tags = []
    tv = [tuple(int(k) for k in g.groups()) for g in (re.match(r"^v(\d+)\.(\d+)\.(\d+)$", x) for x in tags) if g]
    n_cff += 1
    if not v: print("citation file  no version line"); bad += 1
    elif tv and tuple(int(k) for k in v.groups()) < max(tv): print("citation file  version is older than the newest tag"); bad += 1
    if not tv: print("citation: note  this clone has no version tag (a shallow clone has none): the version of CITATION.cff was not compared with a tag")
    print("citation: %d facts of CITATION.cff checked against the papers and the tags" % n_cff)
    rc = subprocess.call([sys.executable, os.path.join(ROOT, "papers", "build_html.py"), "--check"])
    bad += rc != 0
    pins = set()
    for f in ("requirements.txt", "requirements-full.txt"):
        with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
            pins |= {ln.strip() for ln in fh if "==" in ln and not ln.startswith("#")}
    installed = set()
    for f in [x for x in F if x.startswith(".github/workflows/") and x.endswith(".yml")]:
        with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
            installed |= set(re.findall(r"pip install ([A-Za-z0-9_.\-]+==[0-9.]+)", fh.read()))
    for pin in sorted(pins ^ installed):
        print("version %s is in %s only" % (pin, "the requirement files" if pin in pins else "a workflow")); bad += 1
    print("all checks passed" if not bad else "%d check(s) FAILED" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
