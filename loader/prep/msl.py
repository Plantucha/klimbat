#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# msl.py <mobile-sleep-lab dir> <out> [max nights]
# Mobile Sleep Lab (CC BY 4.0): 15 healthy adults, two nights in a conventional sleep laboratory and two in a
# mobile one. Each <rec>.EDF is a 14-channel PSG with 'ECG' (no belt, no blood oxygen). SleepStaging.csv is
# one wide sheet with five columns per recording [rec, Epoch_number, Start_time, Sleep_stage WK|N1|N2|N3|REM,
# blank]. Epochs are placed by their time stamp against the EDF start, never by row order.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  the ECG lead, Float32, at its own rate
import sys, os, csv, json, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
os.makedirs(OUT, exist_ok=True)
MAP = {'WK': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'REM': 3}

def edf(path, want):
    with open(path, 'rb') as f:
        h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); hl = int(h[184:192])
        H = f.read(ns * 256); g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
        lab = g(0, 16); o = ns * 16 + ns * 80 + ns * 8
        pmin, pmax = [float(x) for x in g(o, 8)], [float(x) for x in g(o + ns * 8, 8)]
        dmin, dmax = [float(x) for x in g(o + ns * 16, 8)], [float(x) for x in g(o + ns * 24, 8)]
        nsamp = [int(x) for x in g(o + ns * 32 + ns * 80, 8)]; rec = sum(nsamp); f.seek(hl)
        raw = np.frombuffer(f.read(), dtype='<i2'); nrec = min(nrec, len(raw) // rec); raw = raw[: nrec * rec].reshape(nrec, rec)
        t = h[176:184].decode(); t0 = int(t[0:2]) * 3600 + int(t[3:5]) * 60 + int(t[6:8])
        out = {}
        for w in want:
            if w not in lab: out[w] = None; continue
            k = lab.index(w); off = sum(nsamp[:k]); x = raw[:, off: off + nsamp[k]].reshape(-1).astype(np.float64)
            out[w] = ((x - dmin[k]) * (pmax[k] - pmin[k]) / (dmax[k] - dmin[k]) + pmin[k], nsamp[k] / dur)
        return out, t0

rows = list(csv.reader(open(os.path.join(SRC, 'SleepStaging.csv'), encoding='utf-8-sig')))
hdr = rows[0]; recs = [(i, h) for i, h in enumerate(hdr) if h.startswith('s0')]
if len(set(h for _, h in recs)) != len(recs): sys.exit('SleepStaging.csv names a recording twice; each is needed exactly once')
done = 0; unknown = {}
for i, rid in recs[:MAX]:
    p = os.path.join(SRC, rid + '.EDF')
    if not os.path.exists(p): print(f'{rid}: no EDF, skipped'); continue
    data = []
    for r in rows[1:]:
        if len(r) > i + 3 and r[i + 2] and r[i + 3]:
            hh, mm, ss = (int(x) for x in r[i + 2].split(':')); data.append((hh * 3600 + mm * 60 + ss, r[i + 3]))
    if not data: print(f'{rid}: no label rows, skipped'); continue
    sig, t0 = edf(p, ['ECG'])
    if sig['ECG'] is None: print(f'{rid}: no ECG, skipped'); continue
    ecg, fs = sig['ECG']; ep = int(round(30 * fs))
    tod = [t if t >= data[0][0] - 1 or t >= 43200 else t + 86400 for t, _ in data]          # roll rows past midnight
    tod = [t + 86400 if t < tod[0] - 43200 else t for t in tod]
    e0 = t0 if t0 >= tod[0] - 43200 else t0 + 86400
    k0 = next((k for k, t in enumerate(tod) if t >= e0 - 0.5), None)
    if k0 is None: print(f'{rid}: no label row inside the recording, skipped'); continue
    off = tod[k0] - e0; s0 = int(round(off * fs))
    span = int(round((tod[-1] - tod[k0]) / 30)) + 1
    n = min(span, (len(ecg) - s0) // ep)
    if n < 60: print(f'{rid}: {n} epochs, skipped'); continue
    labels = np.full(n, -1, np.int8)
    for t, (_, v) in zip(tod[k0:], data[k0:]):
        e = int(round((t - tod[k0]) / 30))
        if v not in MAP: unknown[v] = unknown.get(v, 0) + 1
        if 0 <= e < n: labels[e] = MAP.get(v, -1)
    nid = 'msl-' + rid
    meta = {'id': nid, 'n': int(n), 'labels': labels.tolist(), 'ecg_fs': fs, 'gridOffsetSec': round(off, 3)}
    ecg[s0: s0 + n * ep].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    meta['source'] = f'Mobile Sleep Lab {rid} · {n} epochs · labelled {int((labels >= 0).sum())} · AASM · grid +{off:.1f} s · ECG {fs:g} Hz'
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w')); print(meta['source']); done += 1
print(f'prepared {done} nights -> {OUT}; unknown stage labels {unknown}')
