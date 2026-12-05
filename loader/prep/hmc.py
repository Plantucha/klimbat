#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# hmc.py <recordings dir> <out>
# Haaglanden Medisch Centrum sleep staging database (PhysioNet hmc-sleep-staging, CC BY 4.0).
# Each SNxxx.edf is a PSG with one ECG lead (label 'ECG'). SNxxx_sleepscoring.txt has rows
# "Date, Time, Recording onset, Duration, Annotation, Linked channel"; the 30 s rows 'Sleep stage W|N1|N2|N3|R'
# (AASM, one scorer) are the labels, with the onset in seconds from the EDF start. No blood oxygen, no belt.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  the ECG lead, Float32, at its own rate
# The EDF reader is in this file (header and one channel).
import sys, os, glob, json, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
MAP = {'W': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'R': 3}

def edf_channel(path, want):
    with open(path, 'rb') as f:
        h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); hl = int(h[184:192])
        H = f.read(ns * 256); g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
        lab = g(0, 16); o = ns * 16 + ns * 80 + ns * 8
        pmin = [float(x) for x in g(o, 8)]; pmax = [float(x) for x in g(o + ns * 8, 8)]
        dmin = [float(x) for x in g(o + ns * 16, 8)]; dmax = [float(x) for x in g(o + ns * 24, 8)]
        nsamp = [int(x) for x in g(o + ns * 32 + ns * 80, 8)]
        if want not in lab: return None, None
        k = lab.index(want); rec = sum(nsamp); f.seek(hl)
        raw = np.frombuffer(f.read(), dtype='<i2')
        nrec = min(nrec if nrec > 0 else 10 ** 9, len(raw) // rec); raw = raw[: nrec * rec].reshape(nrec, rec)
        off = sum(nsamp[:k]); x = raw[:, off: off + nsamp[k]].reshape(-1).astype(np.float64)
        gain = (pmax[k] - pmin[k]) / (dmax[k] - dmin[k]); x = (x - dmin[k]) * gain + pmin[k]
        return x.astype(np.float32), nsamp[k] / dur

done = 0
for p in sorted(glob.glob(os.path.join(SRC, 'SN[0-9][0-9][0-9].edf'))):
    sid = os.path.basename(p)[:-4]; st = os.path.join(SRC, sid + '_sleepscoring.txt')
    if not os.path.exists(st): print(f'{sid}: no scoring file, skipped'); continue
    ecg, fs = edf_channel(p, 'ECG')
    if ecg is None: print(f'{sid}: no ECG channel, skipped'); continue
    rows = []
    for line in open(st, encoding='latin-1').read().splitlines()[1:]:
        c = [v.strip() for v in line.split(',')]
        if len(c) >= 5 and c[4].startswith('Sleep stage ') and abs(float(c[3]) - 30) < 1e-6: rows.append((float(c[2]), c[4][12:]))
    n = int(min(len(ecg) // int(round(30 * fs)), (max(o for o, _ in rows) // 30 + 1) if rows else 0))
    if n < 60: print(f'{sid}: only {n} epochs, skipped'); continue
    labels = np.full(n, -1, np.int8)
    for o, s in rows:
        e = int(round(o / 30))
        if 0 <= e < n and abs(o - 30 * e) < 1: labels[e] = MAP.get(s, -1)
    nid = 'hmc-' + sid
    ecg[: n * int(round(30 * fs))].tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    json.dump({'id': nid, 'n': n, 'labels': labels.tolist(), 'ecg_fs': fs, 'source': f'HMC {sid} · {n} epochs · labelled {int((labels >= 0).sum())} · AASM, one scorer'},
              open(os.path.join(OUT, nid + '.json'), 'w'))
    print(f'{sid}: {n} epochs, labelled {int((labels >= 0).sum())}, fs {fs:g}, ecg finite {np.isfinite(ecg).mean():.3f}, |ecg| median {np.median(np.abs(ecg)):.4f}'); done += 1
print(f'prepared {done} nights -> {OUT}')
