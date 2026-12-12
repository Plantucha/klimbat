#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""eeg_stage_ref.py -- reference evaluator for a model file of schema tepna.stage-formula/1 (numpy only).

Input: a night as an n x 36 matrix of per-epoch values (30 s epochs): the 35 columns of feature block `eeg` in the order of
the model file's inputs.names, then time_of_night = i / n. NaN = not measured. Output: n x 4 posteriors in the order of
the model file's `classes`; the stage of an epoch is the class with the largest posterior.

The model file names its design blocks and its passes; this evaluator knows every block and pass kind the lab has fitted,
so a later model is a new file and no new code:
  design blocks   linear109, lagdiff72, products630, end_of_night38
  pass kinds      softmax (multinomial logistic), tree (three binary formulas); a second pass takes the 55 posterior columns
"""
import json, math, sys
import numpy as np

NB = 35                      # block columns
NAMED = ['eeg.lp.delta', 'eeg.lp.theta', 'eeg.lp.alpha', 'eeg.lp.sigma', 'eeg.lp.beta', 'eeg.hj.mob', 'eeg.sef95', 'eeg.ev.sw', 'eeg.ev.spd', 'eeg.ev.eye', 'eeg.ev.hf', 'eeg.r.delta_beta']
LAGS = (-2, -1, 1, 2)

def prepare(F):
    """n x 36 with NaN -> n x 38 float32: values with NaN and infinities set to 0 and cut to [-8, 8]; miss = the share of the epoch's 36
    values that are NaN; present = 1 if any block value of the night is measured, else 0."""
    F = np.asarray(F, np.float32); miss = np.isnan(F).mean(1, keepdims=True).astype(np.float32)
    pres = np.full((len(F), 1), 0.0 if np.isnan(F[:, :NB]).all() else 1.0, np.float32)
    X = np.clip(np.nan_to_num(F, nan=0.0, posinf=0.0, neginf=0.0), -8, 8)
    return np.concatenate([X, miss, pres], 1)

def linear109(A):
    """38 prepared inputs + centred 5-epoch and 21-epoch means of the 35 block columns (windows cut at the ends of the night) + hours since
    the start (epoch index / 120, capped at 10)."""
    Z = A[:, :NB].astype(np.float64); n = len(Z); c = np.concatenate([np.zeros((1, NB)), np.cumsum(Z, 0)]); i = np.arange(n)
    def roll(w):
        lo = np.maximum(i - w // 2, 0); hi = np.minimum(i + w // 2 + 1, n); return (c[hi] - c[lo]) / (hi - lo)[:, None]
    m5, m21 = roll(5), roll(21); tt = np.minimum(i / 120.0, 10.0)[:, None]
    return np.concatenate([A, m5, m21, tt], 1).astype(np.float32), m5

def products630(m5):
    iu = np.triu_indices(NB); return (m5[:, iu[0]] * m5[:, iu[1]]).astype(np.float32)    # pairs (i, j), i <= j, row by row

def lagdiff72(x1, idx):
    """The twelve named columns at lags -2, -1, +1, +2 (the edge epoch repeated at the ends), then value minus previous, then next minus value."""
    L = x1[:, idx].astype(np.float32); n = len(L); i = np.arange(n); sh = lambda k: L[np.clip(i + k, 0, n - 1)]
    return np.concatenate([sh(k) for k in LAGS] + [L - sh(-1), sh(1) - L], 1).astype(np.float32)

def end_of_night38(x1, idx):
    """See the model file's field end_of_night_columns for the rule in words."""
    n = len(x1); out = np.zeros((n, 38)); sig = x1[:, NB + 1] < 0.5
    if not sig.any(): return out.astype(np.float32)
    v = x1[:, NB + 3 + np.asarray(idx)].astype(np.float64)
    for j in range(len(idx)):
        ref = np.sort(v[sig, j]); out[:, 3 * j] = (np.searchsorted(ref, v[:, j], 'left') + np.searchsorted(ref, v[:, j], 'right')) / (2.0 * len(ref))
        p10, p90 = np.percentile(ref, [10, 90]); out[:, 3 * j + 1] = v[:, j] - p10; out[:, 3 * j + 2] = v[:, j] - p90
    d = x1[:, NB + 3 + NB + idx[0]].astype(np.float64); e = int(np.flatnonzero(sig)[np.argmax(d[sig])]); h = np.clip((np.arange(n) - e) / 120.0, -10.0, 10.0)
    out[:, 36] = h; out[:, 37] = np.abs(h); return out.astype(np.float32)

def pfeat55(p):
    """55 columns from a first-pass posterior over the night (n x 4): p at lags -2..+2 (edge epoch repeated); means over +-5 and +-10 epochs
    (cut at the ends); means over the 40, 80, 160 epochs before, the epoch left out (none before: p itself); the same after; minutes (cap 120)
    since the last epoch, the epoch included, whose largest class is deep, REM, wake (none yet: (i + 1) / 2)."""
    p = p.astype(np.float64); n = len(p); i = np.arange(n); c = np.concatenate([np.zeros((1, 4)), np.cumsum(p, 0)])
    out = [p[np.clip(i + k, 0, n - 1)] for k in (-2, -1, 0, 1, 2)]
    for h in (5, 10):
        lo = np.maximum(i - h, 0); hi = np.minimum(i + h + 1, n); out.append((c[hi] - c[lo]) / (hi - lo)[:, None])
    for w in (40, 80, 160):
        lo = np.maximum(i - w, 0); k = i - lo; out.append(np.where(k[:, None] > 0, (c[i] - c[lo]) / np.maximum(k, 1)[:, None], p))
    for w in (40, 80, 160):
        hi = np.minimum(i + w, n - 1); k = hi - i; out.append(np.where(k[:, None] > 0, (c[hi + 1] - c[i + 1]) / np.maximum(k, 1)[:, None], p))
    a = p.argmax(1); ms = []
    for cl in (2, 3, 0):
        last = np.maximum.accumulate(np.where(a == cl, i, -1)); ms.append(np.minimum(np.where(last >= 0, i - last, i + 1) * 0.5, 120.0))
    return np.concatenate(out + [np.stack(ms, 1)], 1).astype(np.float32)

def softmax(z):
    z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)

def evaluate(model, F):
    if model.get('schema') != 'tepna.stage-formula/1': raise SystemExit('unknown schema')
    names = model['inputs']['names']; idx = [names.index(x) for x in NAMED]
    A = prepare(F); x1, m5 = linear109(A); parts = []
    for blk in model['design']:
        if blk == 'linear109': parts.append(x1)
        elif blk == 'lagdiff72': parts.append(lagdiff72(x1, idx))
        elif blk == 'products630': parts.append(products630(m5))
        elif blk == 'end_of_night38': parts.append(end_of_night38(x1, idx))
        else: raise SystemExit(f'unknown design block {blk}')
    X = np.concatenate(parts, 1).astype(np.float32); p = None
    for ps in model['passes']:
        cols = X if not ps.get('posterior_columns') else np.concatenate([X, pfeat55(p.astype(np.float32))], 1)
        if cols.shape[1] != len(ps['columns']): raise SystemExit('column count of a pass does not match the design')
        if list(ps['columns'][:len(model['inputs']['names'])]) != list(model['inputs']['names']): raise SystemExit('the first columns of a pass are not inputs.names in their order')
        if ps['kind'] == 'softmax': p = softmax(cols.astype(np.float64) @ np.asarray(ps['W'], np.float64) + np.asarray(ps['b'], np.float64))
        elif ps['kind'] == 'tree':
            s = 1.0 / (1.0 + np.exp(-(cols.astype(np.float64) @ np.asarray(ps['D'], np.float64) + np.asarray(ps['c'], np.float64))))
            p = np.stack([s[:, 0], (1 - s[:, 0]) * (1 - s[:, 1]) * s[:, 2], (1 - s[:, 0]) * (1 - s[:, 1]) * (1 - s[:, 2]), (1 - s[:, 0]) * s[:, 1]], 1)
        else: raise SystemExit(f'unknown pass kind {ps["kind"]}')
    return p

def measured(model, F):
    """One True or False per epoch: True when the epoch has at least one measured value of its own. A column of the epoch
    itself has no '@±' and no '-ctx' in its name and is not time_of_night. A coverage column does not count: 0 is a true
    value there. The same holds for a column that gives the measured share of the epoch (name ends in '.meas')."""
    own = [j for j, n in enumerate(model['inputs']['names']) if '@±' not in n and '-ctx' not in n and n != 'time_of_night' and 'coverage' not in n and not n.endswith('.meas')]
    return np.isfinite(np.asarray(F, np.float32)[:, own]).any(1)

def stages(model, F, mark_not_scored=True):
    """One letter per epoch: W, L, D, R, and '-' for an epoch with no measured value of its own (not scored). The posterior
    of evaluate() is not changed and has a row for every epoch. mark_not_scored=False gives a stage in every epoch, as the
    papers scored the nights."""
    p = evaluate(model, F); s = ['WLDR'[k] for k in p.argmax(1)]
    if mark_not_scored: s = [c if ok else '-' for c, ok in zip(s, measured(model, F))]
    return ''.join(s)

if __name__ == '__main__':
    m = json.load(open(sys.argv[1])); v = json.load(open(sys.argv[2]))
    F = np.array([[np.nan if x is None else x for x in r] for r in v['features']], np.float32); n = len(F)
    F = np.concatenate([F, (np.arange(n) / n)[:, None].astype(np.float32)], 1) if F.shape[1] == NB else F
    p = evaluate(m, F); want = np.array(v['expected'][m['id']]['posterior']) if 'expected' in v and m['id'] in v['expected'] else None
    print('epochs', n, 'stages', ''.join('WLDR'[k] for k in p.argmax(1)))
    if want is not None: print('largest difference to the stored posterior', float(np.abs(p - want).max()))
