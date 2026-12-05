#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# eeg.py <hmc|isleeps|isleeps2|anphy|surrey|boas> <corpus dir> <prepared dir> <out root> [--limit N]
# One EEG derivation file per night, on the same epoch grid as the prepared night (for boas: the grid of the
# recording; give - as the prepared dir). No label is read. Written to <out root>/<corpus>/ :
#   <id>.fm.f32   frontal electrode against a mastoid or ear   (Float32, own rate; NaN = not measured)
#   <id>.ff.f32   frontal bipolar (left frontal minus right frontal), where both electrodes exist
#   <id>.c.f32    central electrode against a mastoid, where the corpus has no frontal one
#   <id>.json     {id, n, fs, deriv {type: text}, unit, offsetSec, check, finite {type: share}}
# Sample 0 of every file is the start of epoch 0 of the prepared night; the length is n * 30 * fs (padded with
# NaN when the EEG ends early). Self-check per prepared night: the ECG channel, cut at the same offset, must
# equal the prepared <id>.ecg.f32 (largest difference at most 1e-4 of its SD); a night that fails is refused.
# A sample within 0.1 % of the physical range of either physical limit of its channel is not measured.
# <out root> is the --eeg-dir of build-cache.mjs.
import sys, os, glob, json, re, zipfile
import numpy as np

WHAT, SRC, PREP, OUT = sys.argv[1:5]
LIMIT = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10 ** 9
NEAR = 0.001


def fields(Hh, ns):
    g = lambda o, w: [Hh[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
    f = lambda o: [float(x) for x in g(o, 8)]
    return dict(lab=g(0, 16), unit=g(ns * 96, 8), pmin=f(ns * 104), pmax=f(ns * 112), dmin=f(ns * 120), dmax=f(ns * 128), nsamp=[int(x) for x in g(ns * 216, 8)])


class Edf:
    def __init__(s, path):
        with open(path, 'rb') as f:
            h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); s.dur = float(h[244:252]); hl = int(h[184:192])
            s.__dict__.update(fields(f.read(ns * 256), ns))
        rec = sum(s.nsamp); have = (os.path.getsize(path) - hl) // 2 // rec
        s.nrec = min(nrec if nrec > 0 else 10 ** 9, have)
        s.raw = np.memmap(path, '<i2', 'r', offset=hl, shape=(s.nrec, rec))
        s.seconds = s.nrec * s.dur

    def ch(s, name, rails=True):
        k = s.lab.index(name); off = sum(s.nsamp[:k]); d = np.asarray(s.raw[:, off: off + s.nsamp[k]]).reshape(-1)
        x = (d.astype(np.float64) - s.dmin[k]) * ((s.pmax[k] - s.pmin[k]) / (s.dmax[k] - s.dmin[k])) + s.pmin[k]
        if rails:   # a sample within 0.1 % of the physical range of either physical limit is not measured (the digital rails are inside that band)
            lo, hi = min(s.pmin[k], s.pmax[k]), max(s.pmin[k], s.pmax[k]); lim = NEAR * (hi - lo)
            x[(x <= lo + lim) | (x >= hi - lim)] = np.nan
        return x, s.nsamp[k] / s.dur, s.unit[k]


def same(a, ref):
    """the existing ECG file against a fresh cut: None when equal, else a short reason"""
    if len(a) < len(ref): return f'cut {len(a)} samples, file {len(ref)}'
    sd = float(np.std(ref)) or 1.0; d = float(np.max(np.abs(a[: len(ref)].astype(np.float32) - ref)))
    return None if d <= 1e-4 * sd else f'max diff {d:.3g} against SD {sd:.3g}'


def put(coh, nid, n, fs, sigs, deriv, unit, off, check):
    d = os.path.join(OUT, coh); os.makedirs(d, exist_ok=True); L = int(round(n * 30 * fs)); fin = {}
    for t, x in sigs.items():
        y = np.full(L, np.nan, np.float32); m = min(L, len(x)); y[:m] = x[:m]
        y.tofile(os.path.join(d, f'{nid}.{t}.f32')); fin[t] = round(float(np.isfinite(y).mean()), 4)
    json.dump({'id': nid, 'n': int(n), 'fs': fs, 'deriv': deriv, 'unit': unit, 'offsetSec': off, 'check': check, 'finite': fin, 'nearRail': NEAR}, open(os.path.join(d, nid + '.json'), 'w'))
    print(f'{coh} {nid}: n {n} · fs {fs:g} · {deriv} · unit {unit} · finite {fin} · {check}', flush=True)
    return 1


def metas(prep):
    out = []
    for j in sorted(glob.glob(os.path.join(prep, '*.json'))):
        m = json.load(open(j)); m.pop('labels', None)   # the labels are not needed here and are not kept
        if m.get('ecg_fs') and os.path.exists(j[:-5] + '.ecg.f32'): out.append((j[:-5], m))
    return out[:LIMIT]


def done(coh, nid): return os.path.exists(os.path.join(OUT, coh, nid + '.json'))


def hmc():
    k = 0
    for base, m in metas(PREP):
        nid = m['id']; sid = nid[len('hmc-'):]
        if done('hmc', nid): k += 1; continue
        e = Edf(f'{SRC}/{sid}.edf'); ecg, fe, _ = e.ch('ECG', rails=False)
        bad = same(ecg, np.fromfile(base + '.ecg.f32', np.float32))
        if bad: print(f'hmc {nid}: REFUSED, ECG check: {bad}'); continue
        x, fs, u = e.ch('EEG F4-M1')
        k += put('hmc', nid, m['n'], fs, {'fm': x}, {'fm': 'F4-M1'}, u, 0.0, 'ECG cut equals the prepared file at offset 0')
    return k


def isleeps(coh, src, prep, want):
    k = 0
    for base, m in metas(prep):
        nid = m['id']; sid = re.search(r'(SN\d+)$', nid).group(1)
        if done(coh, nid): k += 1; continue
        e = Edf(os.path.join(src, sid + '.edf')); ecg, fe, _ = e.ch('ECG 2', rails=False); ref = np.fromfile(base + '.ecg.f32', np.float32)
        s00 = int(round(m.get('gridOffsetSec', 0.0) * fe)); hit = None; why = None
        for s0 in (s00, s00 - 1, s00 + 1):
            if s0 < 0: continue
            why = same(ecg[s0:], ref)
            if why is None: hit = s0; break
        if hit is None: print(f'{coh} {nid}: REFUSED, ECG check: {why}'); continue
        sigs, der, u, fs = {}, {}, '', None
        for t, alts in want:
            name = next((a for a in alts if a in e.lab), None)
            if name is None: continue
            x, f, u = e.ch(name)
            if fs not in (None, f): print(f'{coh} {nid}: {name} at {f} Hz beside {fs} Hz, left out'); continue
            fs = f; sigs[t] = x[int(round(hit / fe * f)):]; der[t] = name.replace(':', '-')
        if not sigs: print(f'{coh} {nid}: none of {[w[1] for w in want]} in the file ({e.lab[:8]}), skipped'); continue
        k += put(coh, nid, m['n'], fs, sigs, der, u, round(hit / fe, 4), f'ECG cut equals the prepared file at sample {hit}')
    return k


def anphy():
    k = 0
    for base, m in metas(PREP):
        nid = m['id']; sid = nid[len('anphy-'):]
        if done('anphy', nid): k += 1; continue
        zp = glob.glob(f'{SRC}/{sid}*.zip'); z = zipfile.ZipFile(zp[0]); en = [n for n in z.namelist() if n.lower().endswith('.edf')][0]
        ref = np.fromfile(base + '.ecg.f32', np.float32)
        with z.open(en) as f:
            h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); F = fields(f.read(ns * 256), ns); lab = [l[:-4] if l.endswith('-Ref') else l for l in F['lab']]
            need = ['ECG1', 'ECG2', 'F4', 'F3', 'TP9']   # TP9 = the left mastoid site of the 10-10 system; the file has no M1 label
            miss = [c for c in need if c not in lab]
            if miss: print(f'anphy {nid}: channels {miss} not in the file ({[l for l in lab if l[:1] in "MA"][:8]}), skipped'); continue
            ix = {c: lab.index(c) for c in need}
            if any(F['nsamp'][i] != 1000 for i in ix.values()): print(f'anphy {nid}: a channel is not at 1000 Hz, skipped'); continue
            rec = sum(F['nsamp']) * 2; o = {c: sum(F['nsamp'][:i]) * 2 for c, i in ix.items()}
            sc = {c: (F['pmax'][i] - F['pmin'][i]) / (F['dmax'][i] - F['dmin'][i]) for c, i in ix.items()}
            lo = {c: min(F['pmin'][i], F['pmax'][i]) + NEAR * abs(F['pmax'][i] - F['pmin'][i]) for c, i in ix.items()}; hi = {c: max(F['pmin'][i], F['pmax'][i]) - NEAR * abs(F['pmax'][i] - F['pmin'][i]) for c, i in ix.items()}
            ecg = np.empty(nrec * 250, np.float32); fm = np.empty(nrec * 250, np.float32); ff = np.empty(nrec * 250, np.float32); got = 0
            for i in range(nrec):
                b = f.read(rec)
                if len(b) < rec: break
                v = {}
                for c in need:
                    d = np.frombuffer(b, '<i2', 1000, o[c]); x = (d - F['dmin'][ix[c]]) * sc[c] + F['pmin'][ix[c]]
                    if c[:3] != 'ECG': x = np.where((x <= lo[c]) | (x >= hi[c]), np.nan, x)
                    v[c] = x
                s = slice(i * 250, (i + 1) * 250)   # 1000 -> 250 Hz by the mean of four, as the prepared ECG; a rail sample voids its group
                ecg[s] = (v['ECG1'] - v['ECG2']).reshape(250, 4).mean(1); fm[s] = (v['F4'] - v['TP9']).reshape(250, 4).mean(1); ff[s] = (v['F3'] - v['F4']).reshape(250, 4).mean(1); got = i + 1
        bad = same(ecg[: got * 250], ref)
        if bad: print(f'anphy {nid}: REFUSED, ECG check: {bad}'); continue
        k += put('anphy', nid, m['n'], 250.0, {'fm': fm[: got * 250], 'ff': ff[: got * 250]}, {'fm': 'F4-TP9', 'ff': 'F3-F4'}, F['unit'][ix['F4']], 0.0,
                 'ECG cut equals the prepared file at offset 0; 1000 -> 250 Hz by the mean of four')
    return k


def surrey():
    import scipy.io as sio
    k = 0; R = SRC
    for base, m in metas(PREP):
        nid = m['id']
        if done('surrey', nid): k += 1; continue
        mm = re.fullmatch(r'surrey-(sub-\d+)(?:-(ses-\d+))?', nid); sub, ses = mm.group(1), mm.group(2) or 'ses-001'
        st = glob.glob(f'{R}/{sub}/{ses}/eeg/*acq-PSG_eeg.set')
        if len(st) != 1: print(f'surrey {nid}: {len(st)} .set files, skipped'); continue
        b = st[0][: -len('_eeg.set')]; s = sio.loadmat(st[0], squeeze_me=True, variable_names=['srate', 'nbchan', 'pnts']); fs, nb, pn = float(s['srate']), int(s['nbchan']), int(s['pnts'])
        names = [l.split('\t')[0] for l in open(b + '_channels.tsv').read().split('\n')[1:] if l.strip()]
        fn = next((a for a in ('F4:A1', 'F4:M1') if a in names), None)
        if len(names) != nb or fn is None: print(f'surrey {nid}: no F4:A1 or F4:M1 among {nb} channels, skipped'); continue
        mem = np.memmap(b + '_eeg.fdt', '<f4', 'r', shape=(pn, nb))
        bad = same(np.array(mem[:, names.index('ECG II')]), np.fromfile(base + '.ecg.f32', np.float32))
        if bad: print(f'surrey {nid}: REFUSED, ECG check: {bad}'); continue
        k += put('surrey', nid, m['n'], fs, {'fm': np.array(mem[:, names.index(fn)])}, {'fm': fn.replace(':', '-')}, 'uV', 0.0, 'ECG cut equals the prepared file at offset 0; file rate (EEG stored upsampled from 128 Hz)')
    return k


def boas():
    k = 0
    subs = sorted((d for d in os.listdir(SRC) if re.fullmatch(r'sub-\d+', d)), key=lambda d: int(d[4:]))[:LIMIT]
    for sub in subs:
        b = f'{SRC}/{sub}/eeg/{sub}_task-Sleep_acq-'
        if not os.path.exists(b + 'psg_eeg.edf'): continue
        if not done('boas', sub):
            e = Edf(b + 'psg_eeg.edf'); f4, fs, u = e.ch('PSG_F4'); f3, _, _ = e.ch('PSG_F3'); n = int(e.seconds // 30)
            k += put('boas', sub, n, fs, {'fm': f4, 'ff': f3 - f4}, {'fm': 'F4-M1', 'ff': 'F3-F4'}, u, 0.0, 'offset 0: the events file counts from the record start')
        if os.path.exists(b + 'headband_eeg.edf') and not done('boashb', sub):
            e = Edf(b + 'headband_eeg.edf'); h1, fs, u = e.ch('HB_1'); h2, _, _ = e.ch('HB_2'); n = int(e.seconds // 30)
            put('boashb', sub, n, fs, {'fm': h1, 'fm2': h2, 'ff': h1 - h2}, {'fm': 'HB_1-M1', 'fm2': 'HB_2-M1', 'ff': 'HB_1-HB_2'}, u, 0.0, 'offset 0: same row count and duration as the PSG file')
    return k


n = {'hmc': hmc, 'anphy': anphy, 'surrey': surrey, 'boas': boas,
     'isleeps': lambda: isleeps('isleeps', SRC, PREP, [('c', ('C4:M1', 'C4:A1'))]),
     'isleeps2': lambda: isleeps('isleeps2', SRC, PREP, [('fm', ('F4:M1', 'F4:A1')), ('c', ('C4:M1', 'C4:A1'))])}[WHAT]()
print(f'eeg {WHAT}: {n} nights written or already there -> {OUT}')
