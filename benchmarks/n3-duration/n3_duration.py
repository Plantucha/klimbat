#!/usr/bin/env python3
# n3_duration.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The deep-sleep duration benchmark: how well does a stager give the minutes of deep sleep (N3) of a night?

    python benchmarks/n3-duration/n3_duration.py <tables dir> <output dir> [--tag TAG] [--summed] [--against <output dir 2>]
    python benchmarks/n3-duration/n3_duration.py --selftest

<tables dir>   input tables as loader/build-cache.mjs writes them; only <id>.<tag>.json is read, for its labels
<output dir>   the stager's output: <id>.stages.txt (letters W L D R) or <id>.post.f32 (n rows of 4 probabilities)
--summed       the stager's minutes of deep sleep = 0.5 x the sum of its deep probability over the scored epochs,
               not 0.5 x the count of deep epochs. Needs <id>.post.f32. This is how the EEG network line reports
               its minutes. Sleep minutes stay a count. It does not apply to the stager of --against.
--against      a second stager on the same nights: prints the paired difference of the absolute errors

Kappa asks whether each 30 seconds has the right stage. This asks another question: is the night's total right?
A stager can have a fair kappa and still give every night about the same amount of deep sleep.

The protocol (which nights, which numbers, how to read them) is in README.md beside this file and was written
before any run. Only pooled figures are printed, never a value of one night. Needs numpy. Not a medical device."""
import glob, json, os, sys
import numpy as np

MIN_SCORED = 240      # a night needs 2 hours of scored epochs
DRAWS = 2000


def night_counts(lab, pred):
    """Epoch counts of one night on the epochs that have a human stage: human deep, stager deep, human sleep, stager sleep."""
    m = lab >= 0; l = lab[m]; p = pred[m]
    return int(m.sum()), int((l == 2).sum()), int((p == 2).sum()), int((l > 0).sum()), int((p > 0).sum())


def spearman(a, b):
    def rank(x):
        o = np.argsort(x, kind='stable'); r = np.empty(len(x)); xs = x[o]; i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and xs[j + 1] == xs[i]: j += 1
            r[o[i:j + 1]] = (i + j) / 2.0; i = j + 1
        return r
    ra, rb = rank(np.asarray(a, float)), rank(np.asarray(b, float))
    if ra.std() == 0 or rb.std() == 0: return float('nan')
    return float(np.corrcoef(ra, rb)[0, 1])


def metrics(h, s, hs=None, ss=None, seed=1):
    """h, s: minutes of deep sleep per night, human and stager. hs, ss: minutes of sleep per night (for the share).
    Returns a dict of pooled figures."""
    h = np.asarray(h, float); s = np.asarray(s, float); d = s - h; n = len(h); r = np.random.RandomState(seed)
    mae = float(np.abs(d).mean()); const = float(np.abs(h - np.median(h)).mean())
    boot = lambda f: np.percentile([f(r.randint(0, n, n)) for _ in range(DRAWS)], [2.5, 97.5])
    lo, hi = boot(lambda i: np.abs(d[i]).mean())
    slope = float(np.polyfit((h + s) / 2, d, 1)[0]) if np.ptp((h + s) / 2) > 0 else float('nan')
    out = dict(nights=n, human_median=float(np.median(h)), human_q1=float(np.percentile(h, 25)), human_q3=float(np.percentile(h, 75)),
               stager_median=float(np.median(s)), bias=float(d.mean()), sd=float(d.std(ddof=1)) if n > 1 else float('nan'),
               mae=mae, mae_lo=float(lo), mae_hi=float(hi), medae=float(np.median(np.abs(d))), mae_constant=const,
               skill=1 - mae / const if const > 0 else float('nan'), spearman=spearman(h, s), slope=slope,
               within15=float((np.abs(d) <= 15).mean()), within30=float((np.abs(d) <= 30).mean()),
               missed=float(((s == 0) & (h >= 20)).mean()), invented=float(((h == 0) & (s >= 20)).mean()), stager_zero=float((s == 0).mean()), human_zero=float((h == 0).mean()))
    out['loa_lo'] = out['bias'] - 1.96 * out['sd']; out['loa_hi'] = out['bias'] + 1.96 * out['sd']
    if hs is not None:
        hs = np.asarray(hs, float); ss = np.asarray(ss, float); ok = (hs > 0) & (ss > 0)
        ds = 100 * (s[ok] / ss[ok] - h[ok] / hs[ok]); out['share_bias'] = float(ds.mean()); out['share_mae'] = float(np.abs(ds).mean()); out['share_nights'] = int(ok.sum())
    return out


def report(m, name='stager'):
    print('%s: %d nights' % (name, m['nights']))
    print('  deep sleep by the human scorer   median %.0f min (quartiles %.0f to %.0f); no deep sleep on %.1f %% of nights' % (m['human_median'], m['human_q1'], m['human_q3'], 100 * m['human_zero']))
    print('  deep sleep by the stager         median %.0f min; no deep sleep on %.1f %% of nights' % (m['stager_median'], 100 * m['stager_zero']))
    print('  mean absolute error              %.1f min (central 95 %% over nights drawn again: %.1f to %.1f); median %.1f min' % (m['mae'], m['mae_lo'], m['mae_hi'], m['medae']))
    print('  the same for a constant guess    %.1f min (every night given the median of the human scorer)' % m['mae_constant'])
    print('  skill against the constant       %+.3f (1 = no error, 0 = no better than the constant, below 0 = worse)' % m['skill'])
    print('  rank correlation over nights     %.3f (Spearman)' % m['spearman'])
    print('  bias, stager minus human         %+.1f min; 95 %% limits of agreement %+.1f to %+.1f min' % (m['bias'], m['loa_lo'], m['loa_hi']))
    print('  slope of the difference on the mean  %+.3f (0 = the error does not depend on the amount)' % m['slope'])
    print('  nights within 15 min / 30 min    %.1f %% / %.1f %%' % (100 * m['within15'], 100 * m['within30']))
    print('  human 20 min or more, stager none  %.1f %% of nights; human none, stager 20 min or more  %.1f %%' % (100 * m['missed'], 100 * m['invented']))
    if 'share_mae' in m: print('  deep share of sleep              bias %+.1f points, mean absolute error %.1f points (%d nights with sleep in both)' % (m['share_bias'], m['share_mae'], m['share_nights']))


def paired(h, s1, s2, seed=1):
    h, s1, s2 = (np.asarray(x, float) for x in (h, s1, s2)); e = np.abs(s2 - h) - np.abs(s1 - h); n = len(h); r = np.random.RandomState(seed)
    b = np.percentile([e[r.randint(0, n, n)].mean() for _ in range(DRAWS)], [2.5, 97.5])
    print('second minus first, mean absolute error: %+.1f min (central 95 %% over nights drawn again: %+.1f to %+.1f)' % (e.mean(), b[0], b[1]))
    print('  the second is %s' % ('better' if b[1] < 0 else 'worse' if b[0] > 0 else 'not told apart from the first by this rule'))


def read(tables, out, tag, summed=False):
    rows = {}
    for f in sorted(glob.glob(os.path.join(tables, '*.%s.json' % tag if tag else '*.json'))):
        meta = json.load(open(f))
        if 'skipped' in meta: continue
        nid = meta['id']; lab = np.array(meta['labels'], np.int64)
        ps = os.path.join(out, nid + '.stages.txt'); pp = os.path.join(out, nid + '.post.f32')
        P = np.fromfile(pp, '<f4').reshape(-1, 4) if os.path.exists(pp) else None
        if summed and P is None and os.path.exists(ps): raise SystemExit('--summed needs the probabilities (<id>.post.f32); a stages file holds none')
        if os.path.exists(ps) and not summed: pred = np.array(['WLDR'.index(c) for c in open(ps).read().strip()], np.int64)
        elif P is not None: pred = P.argmax(1)
        else: continue
        if len(pred) != len(lab): raise SystemExit('a night has %d epochs in the output and %d in the table' % (len(pred), len(lab)))
        c = night_counts(lab, pred)
        if summed: c = c[:2] + (float(P[lab >= 0, 2].sum()),) + c[3:]     # deep epochs of the stager: the summed probability
        if c[0] >= MIN_SCORED: rows[nid] = c
    return rows


def selftest():
    r = np.random.RandomState(3); bad = 0
    def check(ok, text):
        nonlocal bad
        bad += not ok; print('  %-4s %s' % ('ok' if ok else 'FAIL', text))
    lab = np.array([0] * 100 + [1] * 300 + [2] * 120 + [3] * 80 + [-1] * 50); pred = lab.copy(); pred[400:460] = 1; pred[lab == -1] = 2
    c = night_counts(lab, pred)
    check(c == (600, 120, 60, 500, 500), 'one night: 600 scored epochs, 120 deep by the human and 60 by the stager; unscored epochs are not counted')
    h = np.clip(r.normal(70, 30, 400), 0, None).round(); m = metrics(h, h)
    check(m['mae'] == 0 and abs(m['skill'] - 1) < 1e-12 and abs(m['spearman'] - 1) < 1e-12, 'a perfect stager: error 0, skill 1, rank correlation 1')
    m = metrics(h, np.full(len(h), np.median(h)))
    check(abs(m['skill']) < 1e-12 and np.isnan(m['spearman']), 'the constant guess: skill 0, no rank correlation')
    m = metrics(h, h + 10)
    check(abs(m['bias'] - 10) < 1e-9 and abs(m['mae'] - 10) < 1e-9 and m['sd'] < 1e-9 and abs(m['spearman'] - 1) < 1e-12, 'ten minutes too many on every night: bias 10, error 10, rank correlation 1')
    m = metrics(h, 0.5 * h)
    check(m['slope'] < -0.5 and m['bias'] < 0, 'half of the true amount: a negative slope of the difference on the mean')
    m = metrics(np.array([0, 0, 40, 40.]), np.array([0, 30, 0, 40.]))
    check(m['missed'] == 0.25 and m['invented'] == 0.25 and m['within15'] == 0.5, 'missed and invented deep sleep are counted per night')
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        json.dump({'id': 'x', 'labels': [int(v) for v in lab]}, open(os.path.join(d, 'x.json'), 'w'))
        P = np.tile(np.array([[0.3, 0.3, 0.25, 0.15]], '<f4'), (len(lab), 1)); P[:40] = [0, 0, 1, 0]; P.tofile(os.path.join(d, 'x.post.f32'))
        cc = read(d, d, None)['x']; cs = read(d, d, None, True)['x']
        check(cc[2] == 40 and cs[2] == 40 + 0.25 * 560 and cc[:2] == cs[:2] and cc[3:] == cs[3:], 'the summed probability: 180 epochs where the count gives 40; the human counts and the sleep counts do not move')
    check(abs(spearman([1, 2, 3, 4], [10, 20, 20, 5]) - np.corrcoef([0, 1, 2, 3], [1, 2.5, 2.5, 0])[0, 1]) < 1e-12, 'ties get the mean rank')
    print('every check holds' if not bad else '%d check(s) FAILED' % bad); return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    if len(a) < 2: print(__doc__); return 2
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    tag = opt('--tag', None); R = read(a[0], a[1], tag, '--summed' in a)
    if len(R) < 2: print('fewer than two nights with %d scored epochs: nothing to pool' % MIN_SCORED); return 1
    ids = sorted(R); col = lambda R_, k: np.array([R_[i][k] for i in ids]) * 0.5
    report(metrics(col(R, 1), col(R, 2), col(R, 3), col(R, 4)))
    other = opt('--against', None)
    if other:
        R2 = read(a[0], other, tag); ids = sorted(set(R) & set(R2)); print('paired on %d nights' % len(ids))
        report(metrics(col(R2, 1), col(R2, 2), col(R2, 3), col(R2, 4)), 'second stager'); paired(col(R, 1), col(R, 2), col(R2, 2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
