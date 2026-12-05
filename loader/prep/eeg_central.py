#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# eeg_central.py <ucddb|capslpdb> <corpus dir> <out root> [--limit N]
# The central EEG derivation (C4-A1) of the two corpora that build-cache.mjs reads from their own files, on the
# epoch grid that build-cache.mjs uses for them. No stage is read: of the annotation files this script takes
# the number of lines (ucddb: one line per epoch) and the clock time of the stage rows (capslpdb: the grid).
# Output as eeg.py: <out root>/<corpus>/<id>.c.f32 (Float32, own rate, NaN = not measured) and <id>.json.
import sys, os, re, json
import numpy as np

WHAT, SRC, OUT = sys.argv[1:4]
LIMIT = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10 ** 9
NEAR = 0.001   # a sample within 0.1 % of the physical range of either limit is not measured
CENTRAL = re.compile(r'^C4-?A1$', re.I)


def fields(Hh, ns):
    g = lambda o, w: [Hh[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
    f = lambda o: [float(x) for x in g(o, 8)]
    return dict(lab=g(0, 16), unit=g(ns * 96, 8), pmin=f(ns * 104), pmax=f(ns * 112), dmin=f(ns * 120), dmax=f(ns * 128), nsamp=[int(x) for x in g(ns * 216, 8)])


class Edf:
    def __init__(s, path):
        with open(path, 'rb') as f:
            h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); s.dur = float(h[244:252]); hl = int(h[184:192])
            t = [int(x) for x in h[176:184].decode('latin-1').split('.')]; s.start = t[0] * 3600 + t[1] * 60 + t[2]
            s.__dict__.update(fields(f.read(ns * 256), ns))
        rec = sum(s.nsamp); have = (os.path.getsize(path) - hl) // 2 // rec
        s.nrec = min(nrec if nrec >= 0 else 10 ** 9, have)
        s.raw = np.memmap(path, '<i2', 'r', offset=hl, shape=(s.nrec, rec))

    def find(s, rx, compact=False):
        for k, l in enumerate(s.lab):
            if rx.search(re.sub(r'\s', '', l) if compact else l): return k
        return -1

    def length(s, k): return s.nrec * s.nsamp[k], s.nsamp[k] / s.dur

    def ch(s, k):
        off = sum(s.nsamp[:k]); d = np.asarray(s.raw[:, off: off + s.nsamp[k]]).reshape(-1)
        x = (d.astype(np.float64) - s.dmin[k]) * ((s.pmax[k] - s.pmin[k]) / (s.dmax[k] - s.dmin[k])) + s.pmin[k]
        lo, hi = min(s.pmin[k], s.pmax[k]), max(s.pmin[k], s.pmax[k]); lim = NEAR * (hi - lo)
        x[(x <= lo + lim) | (x >= hi - lim)] = np.nan
        return x, s.nsamp[k] / s.dur, s.unit[k]


def put(coh, nid, n, fs, x, name, unit, off, check):
    d = os.path.join(OUT, coh); os.makedirs(d, exist_ok=True); L = int(round(n * 30 * fs))
    s0 = int(round(off * fs)); y = np.full(L, np.nan, np.float32); m = max(0, min(L, len(x) - s0)); y[:m] = x[s0: s0 + m]
    y.tofile(os.path.join(d, f'{nid}.c.f32')); fin = round(float(np.isfinite(y).mean()), 4)
    json.dump({'id': nid, 'n': int(n), 'fs': fs, 'deriv': {'c': name}, 'unit': unit, 'offsetSec': off, 'check': check, 'finite': {'c': fin}, 'nearRail': NEAR}, open(os.path.join(d, nid + '.json'), 'w'))
    print(f'{coh} {nid}: n {n} · fs {fs:g} · {name} · unit {unit} · offset {off:g} s · finite {fin}', flush=True)
    return 1


def done(coh, nid): return os.path.exists(os.path.join(OUT, coh, nid + '.json'))


def ucddb():
    k = 0; D = SRC
    for nid in sorted(f[:-4] for f in os.listdir(D) if re.fullmatch(r'ucddb\d+\.rec', f))[:LIMIT]:
        if done('ucddb', nid): k += 1; continue
        e = Edf(f'{D}/{nid}.rec'); c = e.find(CENTRAL, True)
        if c < 0: print(f'ucddb {nid}: SKIPPED, no central derivation ({e.lab})'); continue
        n = sum(1 for l in open(f'{D}/{nid}_stage.txt', encoding='latin-1') if l.strip() != '')   # the line count only
        x, fs, u = e.ch(c)
        k += put('ucddb', nid, n, fs, x, e.lab[c], u, 0.0, 'offset 0: one line per epoch from the record start')
    return k


def cap_grid(e, txt):
    """(n, offsetSec) as the loader places the rows, or a reason. Time and event columns only."""
    r = e.find(re.compile(r'^(spo2|sao2)$', re.I))
    if r < 0: r = e.find(re.compile(r'ecg', re.I))
    if r < 0: return 'no reference channel'
    ln, fs = e.length(r); secs = int(ln // fs) if float(fs).is_integer() else int(np.floor(ln / fs)); col = None; offs = []
    for line in open(txt, encoding='latin-1').read().split('\n'):
        c = line.rstrip('\r').split('\t')
        if col is None:
            if re.match(r'^Sleep Stage', c[0], re.I):
                fi = lambda rx: next((i for i, h in enumerate(c) if re.match(rx, h, re.I)), -1)
                col = (fi(r'^Time'), fi(r'^Event'))
            continue
        t, ev = col
        if t < 0 or ev < 0 or t >= len(c) or ev >= len(c) or not c[ev].startswith('SLEEP-') or not re.fullmatch(r'\d{1,2}[:.]\d\d[:.]\d\d', c[t]): continue
        hh, mm, ss = (int(v) for v in re.split(r'[:.]', c[t])); off = hh * 3600 + mm * 60 + ss - e.start
        if off < -43200: off += 86400
        offs.append(off)
    if not offs: return int(secs // 30), 0.0
    g = min(offs) % 30
    if any(abs(o % 30 - g) > 1e-6 for o in offs): return 'the rows do not share one grid'
    return int((secs - g) // 30), float(g)


def capslpdb():
    k = 0; D = SRC
    for nid in sorted(f[:-4] for f in os.listdir(D) if f.endswith('.edf'))[:LIMIT]:
        if done('capslpdb', nid): k += 1; continue
        e = Edf(f'{D}/{nid}.edf'); c = e.find(CENTRAL, True)
        if c < 0: print(f'capslpdb {nid}: SKIPPED, no central derivation ({[l for l in e.lab if re.search("[CFO][34z]|EEG", l, re.I)]})'); continue
        if not os.path.exists(f'{D}/{nid}.txt'): print(f'capslpdb {nid}: SKIPPED, no annotation file'); continue
        g = cap_grid(e, f'{D}/{nid}.txt')
        if isinstance(g, str): print(f'capslpdb {nid}: REFUSED, {g}'); continue
        x, fs, u = e.ch(c)
        if fs < 100: print(f'capslpdb {nid}: SKIPPED, central derivation at {fs:g} Hz (under 100)'); continue
        k += put('capslpdb', nid, g[0], fs, x, e.lab[c], u, g[1], 'grid = residue of the first stage row against the record start, as the loader')
    return k


n = {'ucddb': ucddb, 'capslpdb': capslpdb}[WHAT]()
print(f'eeg_central {WHAT}: {n} nights written or already there -> {OUT}')
