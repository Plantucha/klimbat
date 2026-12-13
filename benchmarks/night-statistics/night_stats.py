#!/usr/bin/env python3
# night_stats.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The night-statistics benchmark: the figures of a sleep report, and the table of confusions.

    python benchmarks/night-statistics/night_stats.py <tables dir> <output dir> [--tag TAG] [--nights N] [--kappa K]
    python benchmarks/night-statistics/night_stats.py --selftest

<tables dir>   input tables as loader/build-cache.mjs writes them; only <id>.<tag>.json is read, for its labels
<output dir>   the output of ONE stager: for each night either <id>.stages.txt (letters W L D R) or
               <id>.post.f32 (n rows of 4 probabilities). A night with both files is refused.
--nights N     refuse to give a figure unless exactly N nights are pooled
--kappa K      refuse to give a figure unless the pooled kappa equals K to four decimals

Kappa asks whether each 30 seconds has the right stage. A sleep report prints other things: how long the person
slept, how long it took to fall asleep, how much wake came after that, when the first REM sleep came. This tool
measures how well a stager gives each of them for one night, and it prints the pooled table of confusions with
recall, precision and F1 of each class. The minutes of deep sleep have their own benchmark (benchmarks/n3-duration).

The protocol (which nights, which numbers, how to read them) is in README.md beside this file and was written
before any run. Only pooled figures are printed, never a value of one night. Needs numpy. Not a medical device."""
import glob, json, os, sys
import numpy as np

MIN_SCORED = 240      # a night needs 2 hours of scored epochs
DRAWS = 2000
CLASSES = ('wake', 'light', 'deep', 'REM')
QUANT = (('tst', 'total sleep time, min'), ('eff', 'sleep efficiency, points'), ('sol', 'sleep onset latency, min'),
         ('waso', 'wake after sleep onset, min'), ('reml', 'REM latency, min'), ('rem', 'REM sleep, min'), ('light', 'light sleep, min'))
NAN = float('nan')


def quantities(s):
    """s: the stages of the scored epochs of one night, in order (0 wake, 1 light, 2 deep, 3 REM). Returns a dict.
    Time is counted in scored epochs: an epoch without a human stage is not part of the night for either side."""
    s = np.asarray(s); n = len(s)
    if n == 0: raise ValueError('a night without a scored epoch has no quantities')
    sl = s > 0; rem = s == 3
    q = dict(tst=0.5 * float(sl.sum()), eff=100.0 * float(sl.mean()), rem=0.5 * float(rem.sum()), light=0.5 * float((s == 1).sum()))
    if sl.any():
        on = int(np.argmax(sl)); q['sol'] = 0.5 * on; q['waso'] = 0.5 * float((~sl[on:]).sum())
        q['reml'] = 0.5 * (int(np.argmax(rem)) - on) if rem.any() else NAN
    else:
        q['sol'] = 0.5 * n; q['waso'] = NAN; q['reml'] = NAN     # no sleep: the latency is the whole night; the other two do not exist
    return q


def confusion(lab, pred):
    """4 x 4 counts on the epochs that have a human stage: row = human, column = stager."""
    m = lab >= 0; C = np.zeros((4, 4), np.int64); np.add.at(C, (lab[m], pred[m]), 1); return C


def kappa(C):
    C = np.asarray(C, float); n = C.sum()
    if n == 0: return NAN
    po = np.trace(C) / n; pe = float((C.sum(0) * C.sum(1)).sum()) / n ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else NAN


def spearman(a, b):
    def rank(x):
        o = np.argsort(x, kind='stable'); r = np.empty(len(x)); xs = x[o]; i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and xs[j + 1] == xs[i]: j += 1
            r[o[i:j + 1]] = (i + j) / 2.0; i = j + 1
        return r
    ra, rb = rank(np.asarray(a, float)), rank(np.asarray(b, float))
    if ra.std() == 0 or rb.std() == 0: return NAN
    return float(np.corrcoef(ra, rb)[0, 1])


def metrics(h, s, seed=1):
    """h, s: one quantity per night, human and stager. Nights where either side has no value are left out and counted."""
    h = np.asarray(h, float); s = np.asarray(s, float); ok = ~(np.isnan(h) | np.isnan(s))
    out = dict(given=len(h), human_only=int((~np.isnan(h) & np.isnan(s)).sum()), stager_only=int((np.isnan(h) & ~np.isnan(s)).sum()),
               neither=int((np.isnan(h) & np.isnan(s)).sum()))
    h = h[ok]; s = s[ok]; n = len(h); out['nights'] = n
    if n < 2: return out
    d = s - h; r = np.random.RandomState(seed)
    lo, hi = np.percentile([np.abs(d[r.randint(0, n, n)]).mean() for _ in range(DRAWS)], [2.5, 97.5])
    mae = float(np.abs(d).mean()); const = float(np.abs(h - np.median(h)).mean()); sd = float(d.std(ddof=1))
    out.update(human_median=float(np.median(h)), human_q1=float(np.percentile(h, 25)), human_q3=float(np.percentile(h, 75)), stager_median=float(np.median(s)),
               bias=float(d.mean()), loa_lo=float(d.mean() - 1.96 * sd), loa_hi=float(d.mean() + 1.96 * sd), mae=mae, mae_lo=float(lo), mae_hi=float(hi),
               mae_constant=const, skill=1 - mae / const if const > 0 else NAN, spearman=spearman(h, s))
    return out


def report(rows, counts, want_nights=None, want_kappa=None):
    """rows: {night id: (human quantities, stager quantities, confusion)}; counts: what read() counted.
    Prints pooled figures only. Returns 0, or 1 when a check fails; then no figure of a quantity is printed."""
    ids = sorted(rows)
    print('%d tables: %d nights pooled; %d left out with under %d scored epochs; %d marked by the loader as not built'
          % (counts['tables'], len(ids), counts['short'], MIN_SCORED, counts['skipped']))
    print('outputs read: %d stage files, %d probability files' % (counts['stages'], counts['probabilities']))
    if len(ids) + counts['short'] + counts['skipped'] != counts['tables']:
        print('the counts do not add up to the tables: no figure is given'); return 1
    if want_nights is not None and len(ids) != want_nights:
        print('%d nights were asked for and %d are pooled: no figure is given' % (want_nights, len(ids))); return 1
    if len(ids) < 2:
        print('fewer than two nights are pooled: no figure is given'); return 1
    C = sum(rows[i][2] for i in ids); n = C.sum(); k = kappa(C)
    print('kappa, four classes, pooled over %d epochs: %.4f' % (n, k))
    if want_kappa is not None and '%.4f' % k != '%.4f' % want_kappa:
        print('the kappa asked for is %.4f: these are not the expected files, and no figure is given' % want_kappa); return 1
    print('table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs')
    for j, name in enumerate(CLASSES):
        row = C[j].sum(); col = C[:, j].sum(); rec = C[j, j] / row if row else NAN; pre = C[j, j] / col if col else NAN
        f1 = 2 * rec * pre / (rec + pre) if rec + pre > 0 else NAN
        print('  %-5s %s   recall %.3f  precision %.3f  F1 %.3f  share %.1f %%' % (name, ' '.join('%5.1f' % (100.0 * C[j, i] / row if row else NAN) for i in range(4)), rec, pre, f1, 100.0 * row / n))
    for key, name in QUANT:
        m = metrics([rows[i][0][key] for i in ids], [rows[i][1][key] for i in ids])
        print('%s: %d nights (a value by the human only on %d, by the stager only on %d, by neither on %d)' % (name, m['nights'], m['human_only'], m['stager_only'], m['neither']))
        if m['nights'] < 2: print('  fewer than two nights with a value on both sides: no figure'); continue
        print('  human median %.1f (quartiles %.1f to %.1f); stager median %.1f' % (m['human_median'], m['human_q1'], m['human_q3'], m['stager_median']))
        print('  mean absolute error %.1f (central 95 %% over nights drawn again: %.1f to %.1f); for a constant guess %.1f; skill %+.3f' % (m['mae'], m['mae_lo'], m['mae_hi'], m['mae_constant'], m['skill']))
        print('  bias, stager minus human %+.1f; 95 %% limits of agreement %+.1f to %+.1f; rank correlation %.3f' % (m['bias'], m['loa_lo'], m['loa_hi'], m['spearman']))
    return 0


def read(tables, out, tag):
    """Returns (rows, counts). Stops with a message, and without a figure, on anything that would change the set of nights
    silently or that could come from another stager: a night without an output file, a night with both kinds of file,
    two tables of one night, a length that does not fit, a stage that is not 0 to 3 or a negative whole number."""
    rows = {}; seen = set(); c = dict(tables=0, skipped=0, short=0, stages=0, probabilities=0); missing = 0
    for f in sorted(glob.glob(os.path.join(tables, '*.%s.json' % tag if tag else '*.json'))):
        meta = json.load(open(f)); c['tables'] += 1; nid = meta.get('id')
        if nid is not None:
            if nid in seen: raise SystemExit('two tables hold the same night: give --tag')
            seen.add(nid)
        if 'skipped' in meta: c['skipped'] += 1; continue
        nid = meta['id']; raw = meta['labels']
        if not all(type(v) is int for v in raw): raise SystemExit('a table holds a stage that is not a whole number')
        lab = np.array(raw, np.int64)
        ps = os.path.join(out, nid + '.stages.txt'); pp = os.path.join(out, nid + '.post.f32'); hs = os.path.exists(ps); hp = os.path.exists(pp)
        if hs and hp: raise SystemExit('a night has a stage file and a probability file in the output folder: refused, one of them may be of another stager')
        if not hs and not hp: missing += 1; continue
        if hs:
            t = open(ps).read().strip()
            if any(ch not in 'WLDR' for ch in t): raise SystemExit('a stage file holds a letter that is not W, L, D or R')
            pred = np.array(['WLDR'.index(ch) for ch in t], np.int64); c['stages'] += 1
        else:
            P = np.fromfile(pp, '<f4')
            if P.size % 4 or not np.isfinite(P).all(): raise SystemExit('a probability file is not rows of 4 finite numbers')
            pred = P.reshape(-1, 4).argmax(1); c['probabilities'] += 1
        if len(pred) != len(lab): raise SystemExit('a night has %d epochs in the output and %d in the table' % (len(pred), len(lab)))
        m = lab >= 0
        if lab[m].max(initial=0) > 3: raise SystemExit('a table holds a stage above 3')
        if int(m.sum()) >= MIN_SCORED: rows[nid] = (quantities(lab[m]), quantities(pred[m]), confusion(lab, pred))
        else: c['short'] += 1
    if missing: raise SystemExit('%d of %d tables with stages have no output file of the stager: no figure is given, a stager is not graded on the nights it chose' % (missing, c['tables'] - c['skipped']))
    return rows, c


def selftest():
    import tempfile, io, contextlib
    bad = 0
    def check(ok, text):
        nonlocal bad
        bad += not ok; print('  %-4s %s' % ('ok' if ok else 'FAIL', text))
    def refuses(fn):
        try: fn()
        except SystemExit as e: return isinstance(e.code, str)
        return False
    def put(d, nid, lab, kind='post', pred=None, tag=None, skipped=False):
        meta = {'id': nid, 'skipped': 'no stages'} if skipped else {'id': nid, 'labels': [v if isinstance(v, float) else int(v) for v in lab]}
        json.dump(meta, open(os.path.join(d, nid + ('.%s' % tag if tag else '') + '.json'), 'w'))
        if skipped or kind is None: return
        p = np.where(np.asarray(lab) < 0, 0, np.asarray(lab)).astype(int) if pred is None else np.asarray(pred)
        if kind in ('post', 'both'):
            P = np.zeros((len(p), 4), '<f4'); P[np.arange(len(p)), p] = 1; P.tofile(os.path.join(d, nid + '.post.f32'))
        if kind in ('stages', 'both'): open(os.path.join(d, nid + '.stages.txt'), 'w').write(''.join('WLDR'[v] for v in p) + '\n')
    def run(R, c, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): rc = report(R, c, **kw)
        return rc, buf.getvalue()
    s = np.array([0] * 20 + [1] * 100 + [0] * 10 + [2] * 60 + [3] * 40 + [0] * 30 + [1] * 40)
    q = quantities(s)
    check(q['tst'] == 120 and q['sol'] == 10 and q['waso'] == 20 and q['reml'] == 85 and q['rem'] == 20 and q['light'] == 70 and abs(q['eff'] - 80) < 1e-9,
          'one night of 300 epochs: sleep 120 min, onset after 10, wake after onset 20, first REM 85 min after onset, efficiency 80')
    q = quantities(np.zeros(100, int))
    check(q['tst'] == 0 and q['sol'] == 50 and np.isnan(q['waso']) and np.isnan(q['reml']), 'a night without sleep: latency = the whole night, no wake after onset, no REM latency')
    q = quantities(np.array([1] * 50 + [2] * 50))
    check(q['sol'] == 0 and q['waso'] == 0 and np.isnan(q['reml']) and q['eff'] == 100, 'sleep from the first epoch and no REM: latency 0, no REM latency')
    q = quantities(np.array([0] * 4 + [3] * 6))
    check(q['reml'] == 0 and q['sol'] == 2, 'REM as the first sleep epoch: REM latency 0')
    try: quantities(np.array([], int)); ok = False
    except ValueError: ok = True
    check(ok, 'a night without a scored epoch is refused')
    lab = np.concatenate([s, [-1] * 25]); pred = lab.copy(); pred[lab == -1] = 3; pred[20:40] = 0
    C = confusion(lab, pred)
    check(C.sum() == 300 and C[1, 0] == 20 and C[1, 1] == 120 and C[3, 3] == 40, 'confusions: 300 scored epochs, 20 light epochs called wake; unscored epochs are not counted')
    check(abs(kappa(np.diag([5, 6, 7, 8])) - 1) < 1e-12 and abs(kappa(np.full((4, 4), 3))) < 1e-12, 'kappa: 1 for full agreement, 0 for a table without association')
    check(abs(kappa(np.array([[20, 5], [10, 15]])) - 0.4) < 1e-12, 'kappa of a 2 x 2 table by hand: 0.4')
    r = np.random.RandomState(5); h = np.clip(r.normal(380, 60, 300), 0, None).round(); m = metrics(h, h + 12)
    check(abs(m['bias'] - 12) < 1e-9 and abs(m['mae'] - 12) < 1e-9 and abs(m['spearman'] - 1) < 1e-12 and m['nights'] == 300, 'twelve minutes too many on every night: bias 12, error 12, rank correlation 1')
    m = metrics(h, np.full(len(h), np.median(h)))
    check(abs(m['skill']) < 1e-12, 'the constant guess: skill 0')
    m = metrics([1, 2, NAN, 4, NAN], [1, NAN, 3, 5, NAN])
    check(m['nights'] == 2 and m['human_only'] == 1 and m['stager_only'] == 1 and m['neither'] == 1, 'a night without a value on one side is left out and counted')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab); put(d, 'y', lab, pred=np.roll(np.where(lab < 0, 0, lab), 4))
        R, c = read(d, d, None); rc, t = run(R, c)
        check(rc == 0 and len(R) == 2 and R['x'][1] == R['x'][0] and 'total sleep time' in t and 'REM latency' in t and 'x' not in [w for l in t.split('\n') for w in l.split()],
              'two nights read from probability files; the report prints every quantity and no name of a night')
        check('2 tables: 2 nights pooled; 0 left out' in t and 'outputs read: 0 stage files, 2 probability files' in t, 'the report says how the tables divide and which kind of file was read')
        k = kappa(sum(R[i][2] for i in R))
        rc1, t1 = run(R, c, want_nights=3); rc2, t2 = run(R, c, want_kappa=k + 0.0002); rc3, t3 = run(R, c, want_nights=2, want_kappa=k)
        check(rc1 == 1 and 'total sleep time' not in t1 and rc2 == 1 and 'total sleep time' not in t2 and rc3 == 0 and 'total sleep time' in t3,
              'another number of nights or another kappa than asked for: status 1 and no figure of a quantity')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab, kind='stages'); put(d, 'y', lab, kind='stages', pred=np.roll(np.where(lab < 0, 0, lab), 4))
        R2, c2 = read(d, d, None)
        check(c2['stages'] == 2 and c2['probabilities'] == 0 and R2['x'][1] == R['x'][1] and (R2['y'][2] == R['y'][2]).all() and R2['y'][1] == R['y'][1], 'stage files give the same figures as probability files of the same stages')
        put(d, 'z', lab, kind='both')
        check(refuses(lambda: read(d, d, None)), 'a night with both kinds of file is refused')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab); put(d, 'y', lab); put(d, 'z', lab, kind=None)
        check(refuses(lambda: read(d, d, None)), 'a night without an output file stops the run')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab); put(d, 'y', lab); put(d, 'u', lab[:100]); put(d, 'v', lab, skipped=True)
        R3, c3 = read(d, d, None); rc, t = run(R3, c3)
        check(rc == 0 and len(R3) == 2 and c3['short'] == 1 and c3['skipped'] == 1 and '4 tables: 2 nights pooled; 1 left out with under 240 scored epochs; 1 marked' in t,
              'a night under 240 scored epochs and a table marked as not built are left out, counted and printed')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab); put(d, 'y', lab, pred=np.zeros(len(lab) - 1, int))
        check(refuses(lambda: read(d, d, None)), 'an output of another length than the table is refused')
    with tempfile.TemporaryDirectory() as d:
        l4 = lab.copy(); l4[5] = 4; put(d, 'x', l4, pred=np.zeros(len(lab), int))
        check(refuses(lambda: read(d, d, None)), 'a stage above 3 in a table is refused')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', [float(v) + 0.5 for v in lab], pred=np.zeros(len(lab), int))
        check(refuses(lambda: read(d, d, None)), 'a stage that is not a whole number is refused')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab, tag='a'); put(d, 'y', lab, tag='a'); put(d, 'x', lab, tag='b', kind=None)
        Ra, ca = read(d, d, 'a')
        check(len(Ra) == 2 and ca['tables'] == 2 and refuses(lambda: read(d, d, None)), '--tag reads the tables of one tag only; two tables of one night without it are refused')
    with tempfile.TemporaryDirectory() as d:
        nd = np.where(lab == 2, 1, lab); put(d, 'x', nd); put(d, 'y', nd)
        Rn, cn = read(d, d, None); rc, t = run(Rn, cn)
        check(rc == 0 and any(l.strip().startswith('deep') and 'recall nan' in l for l in t.split('\n')), 'a class without an epoch prints nan, not a figure')
    with tempfile.TemporaryDirectory() as d:
        nr = np.where(lab == 3, 1, lab); put(d, 'x', nr, pred=np.where(lab < 0, 0, lab)); put(d, 'y', nr, pred=np.where(lab < 0, 0, lab)); put(d, 'w', lab)
        Rr, cr = read(d, d, None); rc, t = run(Rr, cr)
        check(rc == 0 and 'REM latency, min: 1 nights (a value by the human only on 0, by the stager only on 2, by neither on 0)' in t and 'fewer than two nights with a value on both sides' in t,
              'a quantity with fewer than two nights still prints its counts')
    with tempfile.TemporaryDirectory() as d:
        put(d, 'x', lab, tag='a'); put(d, 'y', lab, tag='a'); put(d, 'x', lab, tag='b', skipped=True)
        check(refuses(lambda: read(d, d, None)), 'a table marked as not built and a built table of one night are refused together')
        old = sys.argv
        try:
            rcs = []
            for extra in (['--kappa', 'nan'], ['--nights', 'many'], ['--kappa']):
                sys.argv = ['night_stats.py', d, d, '--tag', 'a'] + extra
                with contextlib.redirect_stdout(io.StringIO()): rcs.append(main())
        finally: sys.argv = old
        check(rcs == [2, 2, 2], 'a kappa that is no number, a number of nights that is no number, an option without a value: status 2, nothing read')
    print('every check holds' if not bad else '%d check(s) FAILED' % bad); return 1 if bad else 0


def main():
    a = sys.argv[1:]
    if '--selftest' in a: return selftest()
    opt = {}
    for name in ('--tag', '--nights', '--kappa'):
        if name in a:
            i = a.index(name)
            if i + 1 >= len(a): print(__doc__); return 2
            opt[name] = a[i + 1]; del a[i:i + 2]
    if len(a) != 2: print(__doc__); return 2
    try:
        nights = int(opt['--nights']) if '--nights' in opt else None; want = float(opt['--kappa']) if '--kappa' in opt else None
    except ValueError: print(__doc__); return 2
    if want is not None and not np.isfinite(want): print(__doc__); return 2     # a kappa that is no number would pass any comparison
    R, c = read(a[0], a[1], opt.get('--tag'))
    return report(R, c, nights, want)


if __name__ == '__main__':
    sys.exit(main())
