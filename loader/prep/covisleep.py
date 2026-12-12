#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# covisleep.py <covisleep dir> <out> [max nights]
# COVISLEEP, a sleep data set on long COVID and chronic insomnia (CC BY 4.0). raw_edfs.zip holds <id>_PSG.edf
# with 'ECG', 'Inductance Thora' (belt), 'Saturation' (blood oxygen; 'SpO2 B-B' as fallback) and 'Pulse'.
# annotations.zip holds cleaned_csv/<id>_Hypnogramme.csv with a time and a stage per row (Wake|N1|N2|N3|REM;
# the French word for wake occurs too). Both zips are read in place. Epochs are placed by time of day against
# the EDF start (the scorer's grid wins, as in isleeps.py); an epoch with no row stays -1.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  <id>.resp.f32  <id>.spo2.f64 and <id>.pulse.f64 (1 Hz means; a sample out of range is absent)
import sys, os, io, csv, json, zipfile, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
os.makedirs(OUT, exist_ok=True)
MAP = {'Wake': 0, 'Éveil': 0, 'Eveil': 0, '?veil': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'REM': 3}

def edf(f, want):
    h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); hl = int(h[184:192])
    H = f.read(ns * 256); g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
    lab = g(0, 16); o = ns * 16 + ns * 80 + ns * 8
    pmin, pmax = [float(x) for x in g(o, 8)], [float(x) for x in g(o + ns * 8, 8)]
    dmin, dmax = [float(x) for x in g(o + ns * 16, 8)], [float(x) for x in g(o + ns * 24, 8)]
    nsamp = [int(x) for x in g(o + ns * 32 + ns * 80, 8)]; rec = sum(nsamp); f.read(hl - 256 - ns * 256)
    raw = np.frombuffer(f.read(), dtype='<i2'); nrec = min(nrec, len(raw) // rec); raw = raw[: nrec * rec].reshape(nrec, rec)
    t = h[176:184].decode(); t0 = int(t[0:2]) * 3600 + int(t[3:5]) * 60 + int(t[6:8])
    out = {}
    for w in want:
        k = next((i for i, l in enumerate(lab) if l in w), None)   # want = tuple of accepted labels, first match in order
        if k is None: out[w[0]] = None; continue
        k = next(lab.index(c) for c in w if c in lab)
        off = sum(nsamp[:k]); x = raw[:, off: off + nsamp[k]].reshape(-1).astype(np.float64)
        out[w[0]] = ((x - dmin[k]) * (pmax[k] - pmin[k]) / (dmax[k] - dmin[k]) + pmin[k], nsamp[k] / dur)
    return out, t0

def onehz(x, fs, lo, hi):
    k = int(round(fs)); x = x[: (len(x) // k) * k].copy(); x[(x < lo) | (x > hi)] = np.nan
    with np.errstate(all='ignore'): return np.nanmean(x.reshape(-1, k), axis=1)

ze = zipfile.ZipFile(os.path.join(SRC, 'raw_edfs.zip')); za = zipfile.ZipFile(os.path.join(SRC, 'annotations.zip'))
hyp = {}
for m in za.namelist():
    if not m.endswith('_Hypnogramme.csv'): continue
    k = m.split('/')[-1][:-16]
    if k in hyp: sys.exit(f'{k}: two hypnogram files ({hyp[k]} and {m}); exactly one is needed')
    hyp[k] = m
done = 0; unknown = {}; seen = set()
for m in sorted(n for n in ze.namelist() if n.endswith('_PSG.edf'))[:MAX]:
    sid = m.split('/')[-1][:-8]
    if sid in seen: sys.exit(f'{sid}: two recordings of this name in raw_edfs.zip; exactly one is needed')
    seen.add(sid)
    if sid not in hyp: print(f'{sid}: no hypnogram, skipped'); continue
    rows = list(csv.reader(io.StringIO(za.read(hyp[sid]).decode('utf-8', 'replace'))))
    hdr = rows[0]; ti, si = hdr.index('Time'), hdr.index('Sleep Stage'); data = []
    for r in rows[1:]:
        if len(r) <= max(ti, si) or not r[ti]: continue
        hh, mm, ss = (int(x) for x in r[ti].split(' ')[-1].split(':')); v = r[si].replace('�', 'É')
        data.append((hh * 3600 + mm * 60 + ss, v))
    if not data: print(f'{sid}: no label rows, skipped'); continue
    with ze.open(m) as f:
        sig, t0 = edf(io.BytesIO(f.read()), [('ECG',), ('Inductance Thora',), ('Saturation', 'SpO2 B-B'), ('Pulse',)])
    if sig['ECG'] is None: print(f'{sid}: no ECG, skipped'); continue
    tod = [t for t, _ in data]; tod = [t + 86400 if t < tod[0] - 43200 else t for t in tod]   # roll rows past midnight
    e0 = t0 if t0 >= tod[0] - 43200 else t0 + 86400
    k0 = next((k for k, t in enumerate(tod) if t >= e0 - 0.5), None)
    if k0 is None: print(f'{sid}: no label row inside the recording, skipped'); continue
    off = tod[k0] - e0; ecg, fs = sig['ECG']; s0 = int(round(off * fs)); ep = int(round(30 * fs))
    span = int(round((tod[-1] - tod[k0]) / 30)) + 1
    n = min(span, (len(ecg) - s0) // ep)
    if n < 60: print(f'{sid}: {n} epochs, skipped'); continue
    labels = np.full(n, -1, np.int8)
    for t, (_, v) in zip(tod[k0:], data[k0:]):
        e = int(round((t - tod[k0]) / 30))
        if v and v not in MAP: unknown[v] = unknown.get(v, 0) + 1
        if 0 <= e < n: labels[e] = MAP.get(v, -1)
    nid = 'covisleep-' + sid
    meta = {'id': nid, 'n': int(n), 'labels': labels.tolist(), 'ecg_fs': fs, 'gridOffsetSec': round(off, 3)}
    ecg[s0: s0 + n * ep].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    if sig['Inductance Thora'] is not None:
        r, rfs = sig['Inductance Thora']; rs = int(round(off * rfs))
        r[rs: rs + int(n * 30 * rfs)].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.resp.f32')); meta['resp_fs'] = rfs
    for nm, fn, lo, hi in (('Saturation', 'spo2', 50, 100), ('Pulse', 'pulse', 20, 250)):
        if sig[nm] is not None:
            x, xfs = sig[nm]; xs = int(round(off * xfs))
            onehz(x[xs: xs + int(n * 30 * xfs)], xfs, lo, hi).tofile(os.path.join(OUT, f'{nid}.{fn}.f64'))
    have = ','.join(k for k in ('Inductance Thora', 'Saturation', 'Pulse') if sig[k] is not None)
    meta['source'] = f'COVISLEEP {sid} · {n} epochs · labelled {int((labels >= 0).sum())} · AASM · grid +{off:.1f} s · ECG {fs:g} Hz · {have}'
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w')); print(meta['source']); done += 1
print(f'prepared {done} nights -> {OUT}; unknown stage labels {unknown}')
