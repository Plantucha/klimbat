#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# slpdb.py <slpdb dir> <out>
# MIT-BIH Polysomnographic Database (PhysioNet slpdb). Each record has an ECG (250 Hz), on most an effort belt
# ('Resp (chest|abdominal|abdomen|sum)') and on some blood oxygen ('SO2'). The '.st' annotations give one note
# per 30 s epoch; its first token W|1|2|3|4|R|MT is the stage (Rechtschaffen and Kales, one scorer). Needs wfdb.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  <id>.resp.f32 (the belt, when present)  <id>.spo2.f64 (1 Hz mean, when present)
# A signal that is absent stays absent (no file).
import sys, os, json, numpy as np, wfdb
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
MAP = {'W': 0, '1': 1, '2': 1, '3': 2, '4': 2, 'R': 3}; done = 0
RECS = [l.strip() for l in open(os.path.join(SRC, 'RECORDS')) if l.strip()]
if len(set(RECS)) != len(RECS): sys.exit('RECORDS names a record twice; each record is needed exactly once')
for rec in RECS:
    p = os.path.join(SRC, rec); r = wfdb.rdrecord(p); fs = float(r.fs); names = [s.strip() for s in r.sig_name]
    if 'ECG' not in names: print(f'{rec}: no ECG, skipped'); continue
    a = wfdb.rdann(p, 'st'); ep = int(round(30 * fs)); sig = r.p_signal
    n = int(sig.shape[0] // ep)
    labels = np.full(n, -1, np.int8)
    for s, note in zip(a.sample, a.aux_note):
        e = int(s // ep); tok = (note or '').split()
        if tok and 0 <= e < n: labels[e] = MAP.get(tok[0], -1)
    if n < 60 or (labels >= 0).sum() < 60: print(f'{rec}: {n} epochs, {(labels >= 0).sum()} labelled, skipped'); continue
    nid = 'slpdb-' + rec; meta = {'id': nid, 'n': n, 'labels': labels.tolist(), 'ecg_fs': fs}
    sig[: n * ep, names.index('ECG')].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    belt = next((k for k, nm in enumerate(names) if nm.startswith('Resp (') and any(w in nm for w in ('chest', 'abdom', 'sum'))), None)
    if belt is not None:
        sig[: n * ep, belt].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.resp.f32')); meta['resp_fs'] = fs
    if 'SO2' in names:
        s = sig[: n * ep, names.index('SO2')].astype(np.float64); s[(s < 50) | (s > 100)] = np.nan   # out-of-range = absent, never clipped
        k = int(round(fs)); np.nanmean(s[: (len(s) // k) * k].reshape(-1, k), axis=1).tofile(os.path.join(OUT, f'{nid}.spo2.f64'))
    meta['source'] = f"SLPDB {rec} · {n} epochs · labelled {int((labels >= 0).sum())} · R&K, one scorer · belt {names[belt] if belt is not None else 'none'} · SpO2 {'yes' if 'SO2' in names else 'no'}"
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w'))
    print(meta['source']); done += 1
print(f'prepared {done} nights -> {OUT}')
