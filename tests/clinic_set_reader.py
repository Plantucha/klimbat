#!/usr/bin/env python3
# clinic_set_reader.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The reader of the open clinic test set, on a made-up record.

    python tests/clinic_set_reader.py

The record here is synthetic: made in this file, no person behind it. It is written in the file layout of
the PhysioNet/Computing in Cardiology Challenge 2018 (a header, a signal file of 16-bit integers, an
annotation file in the MIT format with the stage words), and goes through the real loader
(loader/build-cache.mjs --cohort challenge).

Checked: the stage of every epoch, the rounding of a stage change that is not on an epoch border, an epoch
before the first stage word, text annotations that are not stages, a long time step in the annotation file,
the option --no-labels, and that the pulse columns come from the ECG lead through the copied beat detector.
Needs Python 3 with numpy, and Node.js 20 or later. Exit code 0 when every check holds."""
import atexit, json, os, shutil, struct, subprocess, sys, tempfile

sys.dont_write_bytecode = True
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FS = 200; N_EP = 40; N = FS * 30 * N_EP          # 20 minutes
ID = 'tr03-0001'
# (epoch where the stage begins, word in the file). 5.4 and 14.6 are not on an epoch border: they round to 5 and 15.
STAGES = [(2, 'W'), (5.4, 'N1'), (8, 'N2'), (14.6, 'N3'), (25, 'R'), (33, 'W')]
CLASS = {'W': 0, 'N1': 1, 'N2': 1, 'N3': 2, 'R': 3}

bad = 0
def check(ok, text):
    global bad
    bad += not ok; print('  %-4s %s' % ('ok' if ok else 'FAIL', text))


def expected():
    y = np.full(N_EP, -1); edges = [int(round(e)) for e, _ in STAGES] + [N_EP]
    for k, (_, w) in enumerate(STAGES): y[edges[k]:edges[k + 1]] = CLASS[w]
    return y


def write_record(d):
    os.makedirs(d)
    t = np.arange(N) / FS; r = np.random.RandomState(3)
    spo2 = 95 + 1.5 * np.sin(2 * np.pi * t / 600) + 0.2 * r.randn(N)                      # per cent
    beat = np.zeros(N); beat[(np.arange(FS // 2, N, FS))] = 1.0                             # one beat a second
    ecg = np.convolve(beat, np.hanning(9), 'same') * 900 + 15 * r.randn(N)
    chest = 400 * np.sin(2 * np.pi * t / 4)
    gain, base = 655.35, -32768                                                            # SaO2 = (value - base) / gain
    ch = [('F3-M2', r.randn(N) * 50, '1/uV'), ('SaO2', spo2 * gain + base, '%.2f(%d)/%%' % (gain, base)), ('CHEST', chest, '1/uV'), ('ECG', ecg, '1000/mV')]
    with open(os.path.join(d, ID + '.hea'), 'w') as f:
        f.write('%s %d %d %d\n' % (ID, len(ch), FS, N))
        for name, _, g in ch: f.write('%s.mat 16+24 %s 16 0 0 0 0 %s\n' % (ID, g, name))
    x = np.stack([np.clip(np.round(c[1]), -32768, 32767).astype('<i2') for c in ch], 1)   # sample by sample, one value per channel
    with open(os.path.join(d, ID + '.mat'), 'wb') as f:
        f.write(struct.pack('<5i', 30, len(ch), N, 0, 4) + b'val\0' + x.tobytes())         # MAT version 4 header, then the integers
    # annotation file, MIT format: 16-bit words of (code << 10 | time step); code 59 = a long step, code 63 = text of the entry before
    anns = [(int(e * 30 * FS), w) for e, w in STAGES] + [(int(3.2 * 30 * FS), '(arousal_rera'), (int(3.5 * 30 * FS), 'arousal_rera)'), (int(20 * 30 * FS), '(resp_hypopnea')]
    out = b''; last = 0
    for s, text in sorted(anns):
        step = s - last; last = s
        if step > 1023: out += struct.pack('<H', 59 << 10) + struct.pack('<HH', step >> 16, step & 0xffff); step = 0
        out += struct.pack('<H', (22 << 10) | step)
        b = text.encode('ascii'); out += struct.pack('<H', (63 << 10) | len(b)) + b + (b'\0' if len(b) % 2 else b'')
    open(os.path.join(d, ID + '.arousal'), 'wb').write(out + b'\0\0')


def build(src, cache, *more):
    r = subprocess.run(['node', os.path.join(ROOT, 'loader', 'build-cache.mjs'), '--cohort', 'challenge', '--dir', src, '--cache', cache,
                        '--blocks', 'spo2,pulse', '--tag', 'oxy1', '--harmonize', *more], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:])
    p = os.path.join(cache, 'challenge', ID + '.oxy1')
    if r.returncode or not os.path.exists(p + '.f32'):
        e = os.path.join(cache, 'challenge', ID + '.err')
        if os.path.exists(e): print(open(e).read()[:600])
        return None, None
    m = json.load(open(p + '.json')); return m, np.fromfile(p + '.f32', '<f4').reshape(m['n'], m['k'])


def main():
    tmp = tempfile.mkdtemp(prefix='klimbat-clinic-'); atexit.register(shutil.rmtree, tmp, True)
    src = os.path.join(tmp, 'src'); write_record(os.path.join(src, ID))
    print('a made-up record in the layout of the clinic set -> loader')
    m, X = build(src, os.path.join(tmp, 'a'))
    check(m is not None, 'the loader read the record')
    if m is None: return
    y = np.array(m['labels']); want = expected()
    check(m['n'] == N_EP and len(y) == N_EP, 'the night has %d epochs of 30 s' % N_EP)
    check(bool((y == want).all()), 'every epoch has the stage of the last stage word before it (wake 0, N1 and N2 light 1, N3 deep 2, R REM 3)')
    check(bool((y[:2] == -1).all()), 'an epoch before the first stage word is not scored')
    check(y[5] == 1 and y[4] == 0 and y[15] == 2 and y[14] == 1, 'a stage change inside an epoch moves to the nearest epoch border')
    check(y[3] == 0 and y[20] == 2, 'text annotations that are not stage words (breathing events, arousals) change no stage')
    names = m['names']; sp = np.array([n.startswith('spo2.') for n in names]); pu = np.array([n.startswith('pulse.') for n in names])
    check(bool(np.isfinite(X[:, sp]).any()), 'the oxygen columns hold values: the gain and baseline of the header were applied (a wrong scale leaves them empty)')
    check(bool(np.isfinite(X[:, pu]).any()), 'the pulse columns hold values: the beats came from the ECG lead through the copied detector')
    m2, X2 = build(src, os.path.join(tmp, 'b'), '--no-labels')
    check(m2 is not None and all(v == -1 for v in m2['labels']), 'with --no-labels every epoch is "not scored"')
    check(m2 is not None and X2.tobytes() == X.tobytes(), 'and the table is the same, byte for byte: the labels do not enter it')
    os.remove(os.path.join(src, ID, ID + '.arousal'))
    m3, _ = build(src, os.path.join(tmp, 'c'), '--no-labels')
    check(m3 is not None, 'with --no-labels the stage file is not opened: the record is read when that file is absent')


if __name__ == '__main__':
    main()
    print('clinic_set_reader: ' + ('all checks hold' if not bad else '%d check(s) FAILED' % bad))
    sys.exit(1 if bad else 0)
