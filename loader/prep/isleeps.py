#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# isleeps.py <isleeps dir> <out>
# iSLEEPS, a polysomnography data set of stroke patients (CC BY 4.0). Each SNx.edf is a PSG at 256 Hz with
# 'ECG 2', 'Thorax' (belt), 'SPO2' and 'Pulse'. SNx.xlsx, sheet 'Sleep profile', has rows (Excel serial time,
# stage) every 30 s, stages Wake|N1|N2|N3|N4|REM|Movement|A. The dates are anonymised, so the two files are
# aligned by time of day. The scorer's grid wins: the night starts at the first label row at or after the EDF
# start, and the signals are cut from that instant.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  <id>.resp.f32  <id>.spo2.f64 and <id>.pulse.f64 (1 Hz means; a sample out of range is absent)
# The .json also holds resp_fs and gridOffsetSec. The xlsx is read with the standard library.
# The corpus name "isleeps" in the fits is subjects SN1 to SN40 (the first published copy); "isleeps2" is
# subjects SN41 to SN100 of the later, larger copy, converted by this same script from a folder that holds
# only those 60 subjects.
import sys, os, re, glob, json, zipfile, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
MAP = {'Wake': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'N4': 2, 'REM': 3}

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

def profile(path):
    z = zipfile.ZipFile(path); wb = z.read('xl/workbook.xml').decode()
    names = re.findall(r'<sheet name="([^"]+)"', wb); i = names.index('Sleep profile') + 1
    rels = z.read('xl/_rels/workbook.xml.rels').decode(); rid = re.findall(r'<sheet name="Sleep profile"[^>]*r:id="([^"]+)"', wb)[0]
    target = re.findall(r'Id="%s"[^>]*Target="([^"]+)"' % rid, rels) or re.findall(r'Target="([^"]+)"[^>]*Id="%s"' % rid, rels)
    sheet = 'xl/' + target[0].lstrip('/').replace('xl/', '') if target else f'xl/worksheets/sheet{i}.xml'
    ss = [re.sub('<[^>]+>', '', s) for s in re.findall(r'<si>.*?</si>', z.read('xl/sharedStrings.xml').decode(), re.S)]
    rows = []
    for r in re.findall(r'<row[^>]*>(.*?)</row>', z.read(sheet).decode(), re.S):
        c = {m[0]: (ss[int(m[2])] if m[1] == 's' else m[2]) for m in re.findall(r'<c r="([A-Z]+)\d+"[^>]*?(?: t="(\w+)")?[^>]*>(?:<v>([^<]*)</v>)?', r)}
        rows.append(c)
    rate = next(float(r['B']) for r in rows if r.get('A') == 'Rate [s]')
    data = [(float(r['A']), r.get('B', '')) for r in rows if re.fullmatch(r'\d+\.\d+', r.get('A', '') or '')]
    return rate, data

def onehz(x, fs, lo, hi):
    k = int(round(fs)); x = x[: (len(x) // k) * k].copy(); x[(x < lo) | (x > hi)] = np.nan
    with np.errstate(all='ignore'): return np.nanmean(x.reshape(-1, k), axis=1)

done = 0
for p in sorted(glob.glob(os.path.join(SRC, 'SN*.edf')), key=lambda s: int(re.findall(r'\d+', os.path.basename(s))[0])):
    sid = os.path.basename(p)[:-4]; xl = p[:-4] + '.xlsx'
    if not os.path.exists(xl): print(f'{sid}: no xlsx, skipped'); continue
    sig, t0 = edf(p, ['ECG 2', 'Thorax', 'SPO2', 'Pulse'])
    if sig['ECG 2'] is None: print(f'{sid}: no ECG, skipped'); continue
    rate, data = profile(xl)
    if abs(rate - 30) > 1e-6 or not data: print(f'{sid}: rate {rate} / {len(data)} rows, skipped'); continue
    day = np.floor(data[0][0]); tod = [(s - day) * 86400 for s, _ in data]   # seconds since the first row's midnight
    e0 = t0 if t0 >= tod[0] - 43200 else t0 + 86400                          # EDF start on the same clock (wrap past midnight)
    k0 = next((i for i, t in enumerate(tod) if t >= e0 - 0.5), None)
    if k0 is None: print(f'{sid}: no label row inside the recording, skipped'); continue
    off = tod[k0] - e0; ecg, fs = sig['ECG 2']; s0 = int(round(off * fs)); ep = int(round(30 * fs))
    # labels placed by TIMESTAMP, not by row order: 14 of 40 sheets skip one 30 s row (a 60 s step); a skipped epoch stays −1
    span = int(round((tod[-1] - tod[k0]) / 30)) + 1
    n = min(span, (len(ecg) - s0) // ep)
    if n < 60: print(f'{sid}: {n} epochs, skipped'); continue
    labels = np.full(n, -1, np.int8); gaps = span - (len(data) - k0)
    for t, (_, v) in zip(tod[k0:], data[k0:]):
        e = int(round((t - tod[k0]) / 30))
        if 0 <= e < n: labels[e] = MAP.get(v, -1)
    nid = 'isleeps-' + sid; meta = {'id': nid, 'n': int(n), 'labels': labels.tolist(), 'ecg_fs': fs, 'gridOffsetSec': round(off, 3)}
    ecg[s0: s0 + n * ep].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    if sig['Thorax'] is not None:
        r, rfs = sig['Thorax']; rs = int(round(off * rfs)); r[rs: rs + int(n * 30 * rfs)].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.resp.f32')); meta['resp_fs'] = rfs
    for nm, fn, lo, hi in (('SPO2', 'spo2', 50, 100), ('Pulse', 'pulse', 20, 250)):
        if sig[nm] is not None:
            x, xfs = sig[nm]; xs = int(round(off * xfs)); onehz(x[xs: xs + int(n * 30 * xfs)], xfs, lo, hi).tofile(os.path.join(OUT, f'{nid}.{fn}.f64'))
    meta['source'] = f'iSLEEPS {sid} · {n} epochs · labelled {int((labels >= 0).sum())} · R&K-style N1–N4, one scorer · grid +{off:.1f} s · {gaps} skipped row(s) left unlabelled'
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w')); print(meta['source']); done += 1
print(f'prepared {done} nights -> {OUT}')
