#!/usr/bin/env python3
# clinic_waves.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The waveform input of the heart and strap lines on the open clinic test set.

    python reproducibility/clinic_waves.py --dir <folder> --out <folder> [--limit N]
    python reproducibility/clinic_waves.py --selftest

--dir    the folder `training` of the PhysioNet/Computing in Cardiology Challenge 2018: one folder per record
         with <id>.hea and <id>.mat. Of a record only these two files are opened. No annotation file is opened,
         so this script reads no human stage.
--out    <id>.npy is written per record: epochs x 3840 in half precision. This is the folder that
         `clinic_lines.py --waves` reads. The 994 records take about 7 GB.
--limit  the first N records by name (a trial)

What it does. The ECG lead is read in the units of the file (the scale does not matter, see below). The count
of epochs is the count of whole 30 s epochs of the record, as in loader/build-cache.mjs; samples after the
last whole epoch are dropped. `klimbat_nets.prepare_wave` then resamples to 128 samples a second, removes
the drift below 0.5 Hz, divides by the night's 99th percentile of the absolute value and cuts to [-4, 4].
The result is rounded once, from double to half precision, because that is the form the waveform networks
read in the scoring of the papers.

A record with no ECG lead, or with under one epoch, is left out and counted. A file that exists is not
written again. Needs numpy and scipy. One record is in memory at a time (under 1 GB). Not a medical device."""
import os, re, struct, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'networks'))
EPOCH_S = 30


def read_ecg(folder, nid):
    """(the ECG lead as float64 in file units, samples a second) or None when the record has no lead named ECG."""
    hea = open(os.path.join(folder, nid, nid + '.hea'), encoding='latin-1').read().strip().split('\n')
    _, nsig, fs, nsamp = hea[0].split()[:4]; nsig = int(nsig); fs = float(fs); nsamp = int(nsamp)
    rows = [k for k, l in enumerate(hea[1:1 + nsig]) if re.search(r'\sECG$', l.strip())]
    if not rows: return None
    if len(rows) != 1: raise SystemExit('%s: %d leads named ECG; exactly one is needed' % (nid, len(rows)))
    p = os.path.join(folder, nid, nid + '.mat')
    with open(p, 'rb') as f: off = 20 + struct.unpack('<i', f.read(20)[16:20])[0]
    if os.path.getsize(p) < off + nsamp * nsig * 2: raise SystemExit('%s: the signal file is shorter than its header says' % nid)
    x = np.memmap(p, '<i2', 'r', offset=off, shape=(nsamp, nsig))[:, rows[0]].astype(np.float64)
    return x, fs


def wave_of(folder, nid):
    """epochs x 3840 in half precision, or None (no ECG lead, or under one epoch)."""
    import klimbat_nets as N
    r = read_ecg(folder, nid)
    if r is None: return None
    x, fs = r; ep = int(round(fs * EPOCH_S)); n = len(x) // ep
    if n < 1: return None
    return N.prepare_wave(x[:n * ep], fs, n, dtype=np.float16)


def selftest():
    """A made-up record of 5 epochs and 250 extra samples, 200 samples a second, three leads; no annotation file exists."""
    ok = True
    def chk(name, cond):
        nonlocal ok; ok = ok and bool(cond); print('%s: %s' % (name, bool(cond)))
    with tempfile.TemporaryDirectory() as d:
        nid = 'tr03-0001'; os.mkdir(os.path.join(d, nid)); fs = 200; ns = 5 * 30 * fs + 250; rng = np.random.default_rng(3)
        t = np.arange(ns) / fs; ecg = (800 * np.sin(2 * np.pi * 1.1 * t) + 300 * t / t[-1] + rng.normal(0, 20, ns)).astype('<i2')
        sig = np.stack([rng.integers(-50, 50, ns).astype('<i2'), ecg, rng.integers(-50, 50, ns).astype('<i2')], 1)
        name = b'val\0'; hdr = struct.pack('<5i', 30, 3, ns, 0, len(name))
        open(os.path.join(d, nid, nid + '.mat'), 'wb').write(hdr + name + sig.tobytes())
        open(os.path.join(d, nid, nid + '.hea'), 'w').write('%s 3 %d %d\n%s.mat 16+24 1/uV 16 0 0 0 0 F3-M2\n%s.mat 16+24 1/mV 16 0 0 0 0 ECG\n%s.mat 16+24 1/uV 16 0 0 0 0 CHEST\n' % (nid, fs, ns, nid, nid, nid))
        x, f = read_ecg(d, nid); chk('the ECG lead is the second column, in file units', f == fs and np.array_equal(x, ecg.astype(np.float64)))
        w = wave_of(d, nid); chk('5 epochs x 3840, half precision', w.shape == (5, 3840) and w.dtype == np.float16)
        chk('cut to [-4, 4] and scaled by the 99th percentile', float(np.abs(w).max()) <= 4 and 0.9 < float(np.percentile(np.abs(w.astype(np.float64)), 99)) < 1.1)
        chk('the drift is removed (mean near 0)', abs(float(w.astype(np.float64).mean())) < 0.02)
        open(os.path.join(d, nid, nid + '.hea'), 'w').write('%s 1 %d %d\n%s.mat 16+24 1/uV 16 0 0 0 0 F3-M2\n' % (nid, fs, ns, nid))
        chk('a record with no ECG lead gives nothing', wave_of(d, nid) is None)
    print('selftest: %s' % ('PASS' if ok else 'FAIL')); return 0 if ok else 1


def main():
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if '--selftest' in a: return selftest()
    src, out = opt('--dir'), opt('--out')
    if not (src and out): print(__doc__); return 2
    ids = sorted(d for d in os.listdir(src) if re.fullmatch(r'tr\d\d-\d{4}', d)); limit = int(opt('--limit', '0'))
    if not ids: raise SystemExit('no record folder (trNN-NNNN) in %s' % src)
    if limit: ids = ids[:limit]
    os.makedirs(out, exist_ok=True); written = had = left = 0
    for i, nid in enumerate(ids):
        p = os.path.join(out, nid + '.npy')
        if os.path.exists(p): had += 1
        else:
            w = wave_of(src, nid)
            if w is None: left += 1
            else:
                with open(p + '.tmp', 'wb') as f: np.save(f, w)
                os.replace(p + '.tmp', p); written += 1
        if (i + 1) % 50 == 0 or i + 1 == len(ids): print('%d of %d records' % (i + 1, len(ids)), flush=True)
    print('records %d: written %d, already there %d, left out (no ECG lead or under one epoch) %d' % (len(ids), written, had, left))
    if written + had == 0: print('FAILED: no record gave a wave file'); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
