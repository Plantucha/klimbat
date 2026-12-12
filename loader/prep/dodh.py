#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# dodh.py <dodh dir> <out>
# Dreem Open Dataset, healthy volunteers (DOD-H). Each .h5 holds /signals/emg/ECG (250 Hz, one lead) and
# /hypnogram (one value per 30 s epoch: 0 W, 1 N1, 2 N2, 3 N3, 4 REM, -1 not scored; the published consensus
# of five scorers). No blood oxygen. Needs h5py.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  the ECG lead, Float32, 250 Hz
import sys, os, glob, json, numpy as np, h5py
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); MAP = {0: 0, 1: 1, 2: 1, 3: 2, 4: 3}; done = 0; seen = {}
for p in sorted(glob.glob(os.path.join(SRC, '*.h5'))):
    sid = os.path.basename(p)[:-3]
    with h5py.File(p, 'r') as f:
        if 'signals/emg/ECG' not in f: print(f'{sid}: no ECG, skipped'); continue
        ecg = f['signals/emg/ECG'][:].astype(np.float32); hyp = f['hypnogram'][:]; fs = int(f['signals/emg'].attrs.get('fs', 250))
    n = min(len(hyp), len(ecg) // (30 * fs))
    if n < 60: print(f'{sid}: only {n} epochs, skipped'); continue
    labels = np.array([MAP.get(int(v), -1) for v in hyp[:n]], np.int8); nid = 'dodh-' + sid[:8]
    if nid in seen: sys.exit(f'{nid}: the files {seen[nid]} and {sid} share the first eight characters; the short id would give one the labels of the other')
    seen[nid] = sid
    ecg[: n * 30 * fs].tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    json.dump({'id': nid, 'n': n, 'labels': labels.tolist(), 'ecg_fs': fs, 'source': f'DOD-H {sid} · {n} epochs · labelled {int((labels >= 0).sum())} · consensus of 5 scorers'}, open(os.path.join(OUT, nid + '.json'), 'w'))
    print(f'{sid[:8]}: {n} epochs, labelled {int((labels >= 0).sum())}, ecg finite {np.isfinite(ecg).mean():.3f}, |ecg| median {np.median(np.abs(ecg)):.4f} mV'); done += 1
print(f'prepared {done} nights -> {OUT}')
