#!/usr/bin/env python3
# score.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Score a stager against the human stages: the figures the papers print.

    python reproducibility/evaluation/score.py <tables dir> <output dir> [--tag TAG] [--seed 1] [--draws 2000]

<tables dir>   a folder of input tables as loader/build-cache.mjs writes them; only <id>.<tag>.json is read,
               for its labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored)
<output dir>   the stager's output for the same nights, one of
                 <id>.stages.txt   one letter per epoch: W L D R
                 <id>.post.f32     Float32, n rows of four probabilities (wake, light, deep, REM)

Prints, over the epochs that have a human stage:
  kappa               Cohen's kappa of all epochs of all nights taken together, four classes
  95 % interval       the central 95 % of that kappa over nights drawn again with replacement
                      (the papers draw persons; that is the same where each person has one night)
  per-night kappa     lower quartile, median, upper quartile (nights with one human class are left out)
  recall, precision   per class
  the confusion table rows = human stage, columns = stager

Needs numpy. This is my reading of the definitions in the papers, written for this repository; the figures in
the papers came from the scoring session's own code. Not a medical device."""
import glob, json, os, sys
import numpy as np

NAMES = ['wake', 'light', 'deep', 'REM']


def kappa(C):
    n = C.sum()
    if n == 0: return float('nan')
    po = np.trace(C) / n; pe = (C.sum(0) * C.sum(1)).sum() / n ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else float('nan')


def confusion(lab, pred):
    C = np.zeros((4, 4), np.int64); m = lab >= 0
    np.add.at(C, (lab[m], pred[m]), 1); return C


def read_night(tables, out, base):
    meta = json.load(open(os.path.join(tables, base + '.json')))
    if 'skipped' in meta: return None
    nid = meta['id']; lab = np.array(meta['labels'], np.int64)
    ps = os.path.join(out, nid + '.stages.txt'); pp = os.path.join(out, nid + '.post.f32')
    if os.path.exists(ps):
        s = open(ps).read().strip(); odd = sorted(set(s) - set('WLDR'))
        if odd: raise SystemExit('%s: the stages file holds %s; this script scores the letters W L D R only' % (nid, ' '.join(repr(c) for c in odd)))
        pred = np.array(['WLDR'.index(c) for c in s], np.int64)
    elif os.path.exists(pp): pred = np.fromfile(pp, '<f4').reshape(-1, 4).argmax(1)
    else: return None
    if len(pred) != len(lab): raise SystemExit('%s: %d epochs in the output, %d in the table' % (nid, len(pred), len(lab)))
    return nid, confusion(lab, pred)


def main():
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    if len(a) < 2: print(__doc__); return 2
    tables, out = a[0], a[1]; tag = opt('--tag', None); seed = int(opt('--seed', 1)); draws = int(opt('--draws', 2000))
    files = sorted(glob.glob(os.path.join(tables, '*.%s.json' % tag if tag else '*.json')))
    got = {}; twice = 0
    for f in files:
        r = read_night(tables, out, os.path.basename(f)[:-5])
        if r is None: continue
        if r[0] in got: twice += 1; continue
        got[r[0]] = r[1]
    if twice: print('note: %d tables belong to a night that another table already gave; each night is counted once (name a --tag to choose the table)' % twice)
    Cs = list(got.values())
    if not Cs: print('no night has both a table and an output'); return 1
    Cs = np.stack(Cs); C = Cs.sum(0)
    print('nights %d, scored epochs %d' % (len(Cs), C.sum()))
    if len(Cs) > 1:
        r = np.random.RandomState(seed); ks = [kappa(Cs[r.randint(0, len(Cs), len(Cs))].sum(0)) for _ in range(draws)]
        print('kappa %.4f   (central 95 %% over nights drawn again: %.4f to %.4f)' % (kappa(C), np.nanpercentile(ks, 2.5), np.nanpercentile(ks, 97.5)))
    else: print('kappa %.4f   (one night: no interval)' % kappa(C))
    pn = np.array([kappa(c) for c in Cs if (c.sum(1) > 0).sum() > 1]); pn = pn[np.isfinite(pn)]
    if len(pn): print('per-night kappa: quartile %.3f, median %.3f, quartile %.3f  (%d nights)' % (np.percentile(pn, 25), np.percentile(pn, 50), np.percentile(pn, 75), len(pn)))
    with np.errstate(invalid='ignore', divide='ignore'):
        rec = np.diag(C) / C.sum(1); pre = np.diag(C) / C.sum(0)
    print('recall     ' + '  '.join('%s %.3f' % (n, v) for n, v in zip(NAMES, rec)))
    print('precision  ' + '  '.join('%s %.3f' % (n, v) for n, v in zip(NAMES, pre)))
    print('confusion (rows: human, columns: stager)')
    for i in range(4): print('  %-6s' % NAMES[i] + ''.join('%9d' % v for v in C[i]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
