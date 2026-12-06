#!/usr/bin/env python3
# fit_reads_loader.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""A fit script reads the table folder that the loader builds.

    python tests/fit_reads_loader.py

Every night here is synthetic: made in this file from a random number generator, no person behind it.
80 short oximeter nights are written as recording files, go through the real loader (loader/build-cache.mjs),
and the folder it builds is given to the script that fitted the oximeter feature networks (fit/seqnet63.py),
with the options of fit/README.md and one pass over the nights.

The test says that the two ends fit together: the script finds the nights, takes the columns the loader
named, fits, and writes a model and one table of probabilities for each held-out night. It says nothing
about how good a model is: the nights carry no sleep.
Needs Python 3 with numpy and PyTorch, and Node.js 20 or later. Exit code 0 when every check holds."""
import atexit, json, os, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NIGHTS = 80                 # the fit script sets 50 nights aside for its own check, so it needs more than that
N_EP = 240; SECS = N_EP * 30   # a night of 2 hours
TAG = 'oxy1'

bad = 0
def check(ok, text):
    global bad
    bad += not ok; print('  %-4s %s' % ('ok' if ok else 'FAIL', text))


def write_recording(path, chans):
    """A minimal EDF file: one sample a second for each channel, two decimals."""
    ns = len(chans); f = lambda s, n: str(s).ljust(n)[:n].encode('ascii')
    h = f('0', 8) + f('X X X X', 80) + f('Startdate X X X X', 80) + f('01.01.01', 8) + f('22.00.00', 8) + f(256 * (1 + ns), 8) + f('', 44) + f(SECS, 8) + f(1, 8) + f(ns, 4)
    for w, vals in ((16, [c[0] for c in chans]), (80, [''] * ns), (8, ['%'] * ns), (8, ['-327.68'] * ns), (8, ['327.67'] * ns), (8, ['-32768'] * ns),
                    (8, ['32767'] * ns), (80, [''] * ns), (8, ['1'] * ns), (32, [''] * ns)):
        for v in vals: h += f(v, w)
    open(path, 'wb').write(h + np.stack([np.round(c[1] * 100).astype('<i2') for c in chans], 1).tobytes())


def night(seed):
    """Two series and a stage for each epoch. Corpus codes: 0 wake, 1 REM, 3 light, 4 deep."""
    r = np.random.RandomState(seed); t = np.arange(SECS)
    codes = np.array(([0] * 20 + [3] * 60 + [4] * 30 + [3] * 30 + [1] * 40 + [3] * 40 + [0] * 20)[:N_EP]); codes = np.roll(codes, r.randint(0, 20))
    spo2 = np.round(95 + 1.5 * np.sin(2 * np.pi * t / 5400 + seed) + np.cumsum(r.randn(SECS)) * 0.02 - 4 * (r.rand(SECS) < 0.01))
    pulse = np.round(60 + 6 * np.sin(2 * np.pi * t / 5400 + 1 + seed) + 2 * np.sin(2 * np.pi * t / 20) + r.randn(SECS))
    return np.clip(spo2, 80, 100), np.clip(pulse, 40, 120), codes


def main():
    tmp = tempfile.mkdtemp(prefix='klimbat-fit-'); atexit.register(shutil.rmtree, tmp, True)
    src = os.path.join(tmp, 'src'); cache = os.path.join(tmp, 'cache'); os.makedirs(src)
    ids = ['ucddb%03d' % (100 + i) for i in range(NIGHTS)]
    for i, k in enumerate(ids):
        spo2, pulse, codes = night(i)
        write_recording(os.path.join(src, k + '.rec'), [('SpO2', spo2), ('Pulse', pulse)])
        open(os.path.join(src, k + '_stage.txt'), 'w').write('\n'.join(str(c) for c in codes) + '\n')

    print('loader: %d synthetic recording files -> table folder' % NIGHTS)
    r = subprocess.run(['node', os.path.join(ROOT, 'loader', 'build-cache.mjs'), '--cohort', 'ucddb', '--dir', src, '--cache', cache,
                        '--blocks', 'spo2,pulse', '--tag', TAG, '--harmonize'], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-2000:]); check(False, 'the loader ran'); return
    metas = {k: json.load(open(os.path.join(cache, 'ucddb', '%s.%s.json' % (k, TAG)))) for k in ids}
    check(not any('skipped' in m for m in metas.values()), 'the loader made a table for every night')
    names = metas[ids[0]]['names']
    check(all(m['names'] == names and m['n'] == N_EP for m in metas.values()), 'every table has the same %d columns and %d epochs' % (len(names), N_EP))

    print('fit script: fit/seqnet63.py on that folder, the oximeter options of fit/README.md, one pass, fold 0')
    proba = os.path.join(tmp, 'proba'); model = os.path.join(tmp, 'model.pt')
    r = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'fit', 'seqnet63.py'), '--cache', cache, '--cohorts', 'ucddb', '--fold', '0', '--epochs', '1',
                        '--threads', '2', '--seed', '1', '--group-subjects', '--presence', '--class-weight', 'none', '--device', 'cpu',
                        '--features', TAG, '--drop', '^m[ob]', '--blocks', 'spo2,pulse', '--save-proba', proba, '--save-model', model], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-3000:]); check(False, 'the fit script ran'); return
    check(True, 'the fit script ran to its end')

    sys.path.insert(0, os.path.join(ROOT, 'fit'))
    import seqnet63 as S
    S.GROUP_SUBJECTS = True
    held = [k for k in ids if S.fold_of('ucddb', k) == 0]
    check(0 < len(held) < NIGHTS - 50, 'fold 0 holds %d of the %d nights out; the others are fitted' % (len(held), NIGHTS))
    files = sorted(os.listdir(proba)) if os.path.isdir(proba) else []
    check(files == sorted('ucddb~%s.npy' % k for k in held), 'it wrote one table of probabilities for each held-out night and for no other')
    ok = True
    for f in files:
        p = np.load(os.path.join(proba, f)).astype(np.float64)
        ok = ok and p.shape == (N_EP, 4) and bool(np.isfinite(p).all()) and bool(np.allclose(p.sum(1), 1, atol=2e-3))
    check(ok and bool(files), 'each has %d rows of four probabilities that sum to 1' % N_EP)

    import torch
    ck = torch.load(model, map_location='cpu', weights_only=False)   # a file this test wrote a moment ago
    meta = ck['meta']; kept = [n for n in names if not (n.startswith('mo') or n.startswith('mb'))]
    check(meta['names'] == kept, 'the saved model lists the %d columns the loader named, in the loader\'s order' % len(kept))
    check(meta['block_prefixes'] == ['spo2.', 'pulse.'] and [len(c) for c in meta['block_cols']] == [sum(n.startswith('spo2.') for n in kept), sum(n.startswith('pulse.') for n in kept)],
          'it found the two signal blocks by the loader\'s column names: %d oxygen and %d pulse columns' % tuple(len(c) for c in meta['block_cols']))
    width = int(ck['state']['stem.weight'].shape[1])
    check(width == len(kept) + 3, 'the network\'s first layer takes %d inputs: the %d columns, the share of them not measured, and one presence flag for each block' % (width, len(kept)))
    res = json.load(open(os.path.join(cache, 'bench-' + TAG, 'seqnet-pres[drop ^m[ob]]-fold-0.json')))
    check(len(res['out']) == len(held) and all(int(np.sum(o['conf'])) == N_EP for o in res['out']), 'its result file counts every scored epoch of every held-out night')


if __name__ == '__main__':
    main()
    print('fit_reads_loader: ' + ('all checks hold' if not bad else '%d check(s) FAILED' % bad))
    sys.exit(1 if bad else 0)
