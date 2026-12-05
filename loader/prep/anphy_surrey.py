#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# anphy_surrey.py <anphy|surrey> <corpus dir> <out>
# Two CC0 sets of healthy adults, ECG only.
#   anphy   ANPHY-Sleep. 29 zips, each with one EDF+C (94 signals, 1000 Hz, 1 s records) and one txt of rows
#           "<stage>\t<start s>\t30" from the EDF start; stages W N1 N2 N3 R, and L (lights on) = not scored.
#           ECG = ECG1 - ECG2, read record by record from the zip, averaged four to one to 250 Hz.
#   surrey  Surrey cEEGrid sleep data set (OpenNeuro ds005207). 20 nights with PSG: EEGLAB .set header and
#           .fdt (Float32, time-major; 'ECG II' as named in channels.tsv, 256 Hz); *PSGScoring_events.tsv rows
#           (onset s, duration, staging): 1 Wake, 2 REM, 3 N1, 4 N2, 5 N3, 6 A, 7 Movement, 8 Artefact,
#           9 Unscored. Needs scipy.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  the ECG lead, Float32
import sys, os, re, glob, json, zipfile, numpy as np
WHAT, SRC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True)

def write(nid, ecg, fs, labels, note):
    ep = int(round(30 * fs)); n = min(len(labels), len(ecg) // ep)
    if n < 60: print(f'{nid}: {n} epochs, skipped'); return 0
    labels = np.asarray(labels[:n], np.int8); x = np.asarray(ecg[: n * ep], np.float32)
    if not np.isfinite(x).all() or float(x.std()) == 0: print(f'{nid}: ECG not finite or flat, skipped'); return 0
    x.tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    c = [int((labels == k).sum()) for k in (0, 1, 2, 3)]
    meta = {'id': nid, 'n': int(n), 'labels': labels.tolist(), 'ecg_fs': fs, 'gridOffsetSec': 0.0,
            'source': f'{note} · {n} epochs · labelled {int((labels >= 0).sum())} · W/light/deep/REM {c}'}
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w')); print(meta['source'], flush=True); return 1

def anphy():
    M = {'W': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'R': 3}; done = 0
    for zp in sorted(glob.glob(f'{SRC}/EPCTL*.zip')):
        sid = re.findall(r'EPCTL\d+', os.path.basename(zp))[0]; nid = 'anphy-' + sid
        if os.path.exists(os.path.join(OUT, nid + '.json')): done += 1; continue
        z = zipfile.ZipFile(zp); e = [n for n in z.namelist() if n.lower().endswith('.edf')]; t = [n for n in z.namelist() if n.lower().endswith('.txt')]
        if len(e) != 1 or len(t) != 1: print(f'{sid}: {len(e)} edf / {len(t)} txt, skipped'); continue
        rows = [r.split('\t') for r in z.read(t[0]).decode('latin-1').replace('\r', '\n').split('\n') if r.strip()]
        if all(len(r) >= 3 and float(r[1]) == i + 1 for i, r in enumerate(rows)):  # EPCTL08: column 2 = 1-based epoch number
            rows = [[r[0], str(i * 30), r[2]] for i, r in enumerate(rows)]; print(f'{sid}: epoch-numbered label rows, row i -> {30}*(i-1) s')
        if any(len(r) < 3 or float(r[2]) != 30 or float(r[1]) % 30 for r in rows): print(f'{sid}: a label row is not on the 30 s grid, skipped'); continue
        lab = np.full(int(max(float(r[1]) for r in rows) // 30) + 1, -1, np.int8)
        for r in rows: lab[int(float(r[1]) // 30)] = M.get(r[0].strip(), -1)
        with z.open(e[0]) as f:
            h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); H = f.read(ns * 256)
            g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
            names = g(0, 16); o = ns * 104; pmin = [float(x) for x in g(o, 8)]; pmax = [float(x) for x in g(o + ns * 8, 8)]
            dmin = [float(x) for x in g(o + ns * 16, 8)]; dmax = [float(x) for x in g(o + ns * 24, 8)]; nsamp = [int(x) for x in g(ns * 216, 8)]
            if 'ECG1' not in names or 'ECG2' not in names or dur != 1: print(f'{sid}: no ECG1/ECG2 or record {dur} s, skipped'); continue
            k1, k2 = names.index('ECG1'), names.index('ECG2'); fs = nsamp[k1]
            if fs != 1000 or nsamp[k2] != fs: print(f'{sid}: ECG at {fs} Hz, skipped'); continue
            rec = sum(nsamp) * 2; o1, o2 = sum(nsamp[:k1]) * 2, sum(nsamp[:k2]) * 2
            sc = lambda k: (pmax[k] - pmin[k]) / (dmax[k] - dmin[k])
            out = np.empty(nrec * 250, np.float32); got = 0
            for i in range(nrec):
                b = f.read(rec)
                if len(b) < rec: break
                a = (np.frombuffer(b, '<i2', fs, o1) - dmin[k1]) * sc(k1) + pmin[k1]; c = (np.frombuffer(b, '<i2', fs, o2) - dmin[k2]) * sc(k2) + pmin[k2]
                out[i * 250: (i + 1) * 250] = (a - c).reshape(250, 4).mean(1); got = i + 1
        done += write(nid, out[: got * 250], 250.0, lab, f'ANPHY-Sleep {sid} · ECG1-ECG2 1000->250 Hz · {got} of {nrec} records · AASM, L rows unlabelled')
    return done

def surrey():
    import scipy.io as sio
    M = {1: 0, 2: 3, 3: 1, 4: 1, 5: 2}; done = 0; R = SRC
    for st in sorted(glob.glob(f'{R}/sub-*/ses-*/eeg/*acq-PSG_eeg.set')):
        base = st[: -len('_eeg.set')]; sid = re.findall(r'sub-\d+', os.path.basename(st))[0]; ses = re.findall(r'ses-\d+', os.path.basename(st))[0]
        nid = f'surrey-{sid}' + ('' if ses == 'ses-001' else '-' + ses); sc = base + 'Scoring_events.tsv'; ch = base + '_channels.tsv'; fd = base + '_eeg.fdt'
        if not (os.path.exists(sc) and os.path.exists(ch) and os.path.exists(fd)): print(f'{nid}: scoring, channels or fdt missing, skipped'); continue
        m = sio.loadmat(st, squeeze_me=True, variable_names=['srate', 'nbchan', 'pnts']); fs, nb, pn = float(m['srate']), int(m['nbchan']), int(m['pnts'])
        names = [l.split('\t')[0] for l in open(ch).read().split('\n')[1:] if l.strip()]
        if len(names) != nb or 'ECG II' not in names or os.path.getsize(fd) != nb * pn * 4: print(f'{nid}: {len(names)} names / {nb} channels / fdt {os.path.getsize(fd)} bytes, skipped'); continue
        ecg = np.array(np.memmap(fd, '<f4', 'r', shape=(pn, nb))[:, names.index('ECG II')])
        rows = [l.split('\t') for l in open(sc).read().split('\n')[1:] if l.strip()]
        if any(float(r[0]) % 30 for r in rows): print(f'{nid}: a scoring row is not on the 30 s grid, skipped'); continue
        lab = np.full(int(max(float(r[0]) for r in rows) // 30) + 1, -1, np.int8)
        for r in rows: lab[int(float(r[0]) // 30)] = M.get(int(float(r[2])), -1)
        done += write(nid, ecg, fs, lab, f'Surrey cEEGrid {sid} {ses} · ECG II {fs:g} Hz · AASM')
    return done

n = {'anphy': anphy, 'surrey': surrey}[WHAT](); print(f'prepared {n} nights -> {OUT}')
