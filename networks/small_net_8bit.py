#!/usr/bin/env python3
# small_net_8bit.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""The smallest EEG network with 8-bit weights against the released file: size, time, agreement of stages.

    python networks/small_net_8bit.py [<folder of l72 tables> ...]

Each weight tensor is rounded to 8 bits with one scale per tensor; the arithmetic stays in floating point.
A folder holds <id>.l72.json and <id>.l72.f32 as loader/build-cache.mjs writes them. The script reads no human
stage: of a table it parses the text before the labels only. It compares two versions of one model and gives
no accuracy.
"""
import sys, os, glob, json, time, copy
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'reproducibility'), os.path.join(HERE, '..', 'formulas', 'eeg')]
import klimbat_nets as N, clinic_lines as C, eeg_stage_ref as EF


def rounded(nets, bits=8):
    """A copy of the nets with every tensor rounded to `bits` bits; also the bytes of the weights and the number of tensors."""
    q = copy.deepcopy(nets); top = 2 ** (bits - 1) - 1; nbytes = 0; tensors = 0
    for n in q:
        st = n.state_dict()
        for k, v in st.items():
            s = float(v.abs().max()) / top or 1.0
            st[k].copy_(torch.clamp(torch.round(v / s), -top, top) * s); nbytes += v.numel() * bits // 8; tensors += 1
    return q, nbytes, tensors


def kappa(a, b):
    m = np.zeros((4, 4)); np.add.at(m, (a, b), 1); n = m.sum(); po = np.trace(m) / n; pe = (m.sum(0) * m.sum(1)).sum() / n / n
    return (po - pe) / (1 - pe)


def main():
    torch.set_num_threads(1)
    path = os.path.join(HERE, 'small-net', 'small-net.safetensors'); nets, mean, spread = N.load_small_net(path)
    post = lambda ns, x: N.small_net_posterior(ns, mean, spread, x)
    q, nbytes, tensors = rounded(nets); extra = 4 * (mean.size + spread.size)
    print('released file: %d bytes' % os.path.getsize(path))
    print('8-bit weights: %d bytes of weights + %d scales of 4 bytes + %d bytes of input mean and spread = %d bytes'
          % (nbytes, tensors, extra, nbytes + 4 * tensors + extra))
    fx = json.load(open(os.path.join(HERE, 'small-net', 'small-net-fixture.json'), encoding='utf-8'))
    X = np.asarray(fx['inputs'], np.float32); pf, pq = post(nets, X), post(q, X)
    print('stored night (%d synthetic epochs): largest difference of a posterior %.4f, stages equal %d of %d'
          % (len(X), np.abs(pf - pq).max(), int((pf.argmax(1) == pq.argmax(1)).sum()), len(X)))
    formula = json.load(open(os.path.join(HERE, '..', 'formulas', 'eeg', C.FORMULA), encoding='utf-8'))
    names = list(formula['inputs']['names']) + ['time_of_night']
    A = []; B = []; d = []; left = 0
    for folder in sys.argv[1:]:
        for j in sorted(glob.glob(os.path.join(folder, '*.l72.json'))):
            t = C.table(folder, os.path.basename(j)[:-len('.l72.json')], 'l72')
            if t is None or list(t[1]) != names: left += 1; continue
            x = EF.prepare(t[0]); a, b = post(nets, x).argmax(1), post(q, x).argmax(1)
            A.append(a); B.append(b); d.append(0.5 * (int((b == 2).sum()) - int((a == 2).sum())))
    if A:
        a, b = np.concatenate(A), np.concatenate(B); d = np.asarray(d)
        print('%d nights, %d epochs, %d tables left out' % (len(A), len(a), left))
        print('  stages equal %.3f %% of epochs; kappa between the two versions %.4f' % (100 * (a == b).mean(), kappa(a, b)))
        print('  minutes of deep sleep, 8-bit minus released: mean %+.2f, mean absolute %.2f, largest %.1f' % (d.mean(), np.abs(d).mean(), np.abs(d).max()))
    elif sys.argv[1:]:
        print('no l72 table read in the folders given'); return 1
    x = np.random.default_rng(1).normal(0, 1, (960, 38)).astype(np.float32); ts = []
    for _ in range(30):
        t0 = time.perf_counter(); post(nets, x); ts.append(time.perf_counter() - t0)
    print('time for a night of 960 epochs, three nets, one thread: median %.1f ms' % (1e3 * np.median(ts)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
