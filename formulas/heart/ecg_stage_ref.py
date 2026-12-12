#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""ecg_stage_ref.py -- reference evaluator for the ECG-line model file of schema tepna.stage-formula/1 (numpy only).

Input: a night as an n x 357 matrix of per-epoch values (30 s epochs), the columns of the model file's inputs.names in that
order. NaN = not measured. Output: n x 4 posteriors in the order of the model file's `classes`; the stage of an epoch is
the class with the largest posterior.

Kinds this file knows (the ECG line's fits so far):
  design blocks   inputs (the prepared inputs as they are)
  pass kinds      softmax (multinomial logistic); lowrank-softmax (z = (columns - mean) / spread; logit_k = z . W[:, k] + b[k] +
                  sum over r of signs[r] * (z . V[k][r])^2; then softmax); a pass with posterior_columns "pfeat55" takes 55 more columns, made
                  from the posterior of the pass before it over the whole night
"""
import json, sys
import numpy as np

# Columns that held no value in any fit night (the coherence columns of the heart formula). Their weights are zero or
# close to it. A value there is read as not measured, so it cannot move the absent share of an epoch or count as a
# measurement of the epoch.
NEVER_MEASURED = 'resp.coh.'

def prepare(F, blocks):
    """n x k with NaN -> n x (k + 1 + number of blocks), float32: values with NaN and infinities set to 0 and cut to [-8, 8];
    miss = the share of the epoch's k values that are NaN; one flag per block: 1 if any value of that block is measured
    anywhere in the night, else 0 (the same value on every epoch)."""
    F = np.asarray(F, np.float32); miss = np.isnan(F).mean(1, keepdims=True).astype(np.float32)
    pres = np.array([[0.0 if np.isnan(F[:, b['first']:b['first'] + b['count']]).all() else 1.0 for b in blocks]], np.float32) * np.ones((len(F), 1), np.float32)
    X = np.clip(np.nan_to_num(F, nan=0.0, posinf=0.0, neginf=0.0), -8, 8)
    return np.concatenate([X, miss, pres], 1)

def pfeat55(p):
    """55 columns from a posterior over the night (n x 4): p at lags -2..+2 (edge epoch repeated); means over +-5 and +-10 epochs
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
    if list(model['design']) != ['inputs']: raise SystemExit(f"unknown design {model['design']}")
    F = np.array(F, np.float32)
    if F.shape[1] != len(model['inputs']['names']): raise SystemExit('the night does not have the columns of inputs.names')
    F[:, [j for j, n in enumerate(model['inputs']['names']) if n.startswith(NEVER_MEASURED)]] = np.nan
    X = prepare(F, model['inputs']['blocks']); p = None
    for ps in model['passes']:
        if ps['kind'] not in ('softmax', 'lowrank-softmax'): raise SystemExit(f"unknown pass kind {ps['kind']}")
        cols = X if not ps.get('posterior_columns') else np.concatenate([X, pfeat55(p.astype(np.float32))], 1)   # the posterior rounds to 32-bit first
        if cols.shape[1] != len(ps['columns']): raise SystemExit('column count of a pass does not match the design')
        if list(ps['columns'][:len(model['inputs']['names'])]) != list(model['inputs']['names']): raise SystemExit('the first columns of a pass are not inputs.names in their order')
        z = cols.astype(np.float64)
        if ps['kind'] == 'lowrank-softmax':
            z = (z - np.asarray(ps['mean'], np.float64)) / np.asarray(ps['spread'], np.float64)
            q = np.einsum('nd,krd->nkr', z, np.asarray(ps['V'], np.float64))          # V: classes x rank x columns
            low = (q * q * np.asarray(ps['signs'], np.float64)).sum(-1)
        else: low = 0.0
        p = softmax(z @ np.asarray(ps['W'], np.float64) + np.asarray(ps['b'], np.float64) + low)
    return p

def night_of(v, drop=None):
    F = np.array([[np.nan if x is None else x for x in r] for r in v['features']], np.float32)
    if drop: F[:, drop[0]:drop[1]] = np.nan
    return F

def measured(model, F):
    """One True or False per epoch: True when the epoch has at least one measured value of its own. A column of the epoch
    itself has no '@±' and no '-ctx' in its name and is not time_of_night. A coverage column does not count: 0 is a true
    value there. The same holds for a column that gives the measured share of the epoch (name ends in '.meas'). A column
    that no fit night measured (NEVER_MEASURED) does not count either."""
    own = [j for j, n in enumerate(model['inputs']['names']) if '@±' not in n and '-ctx' not in n and n != 'time_of_night' and 'coverage' not in n and not n.endswith('.meas') and not n.startswith(NEVER_MEASURED)]
    return np.isfinite(np.asarray(F, np.float32)[:, own]).any(1)

def stages(model, F, mark_not_scored=True):
    """One letter per epoch: W, L, D, R, and '-' for an epoch with no measured value of its own (not scored). The posterior
    of evaluate() is not changed and has a row for every epoch. mark_not_scored=False gives a stage in every epoch, as the
    papers scored the nights."""
    p = evaluate(model, F); s = ['WLDR'[k] for k in p.argmax(1)]
    if mark_not_scored: s = [c if ok else '-' for c, ok in zip(s, measured(model, F))]
    return ''.join(s)

if __name__ == '__main__':
    m = json.load(open(sys.argv[1])); v = json.load(open(sys.argv[2])); write = len(sys.argv) > 3 and sys.argv[3] == '--write'
    cases = {'full': None, 'no_effort_series': (261, 356), 'no_beats': (0, 260)}; exp = {}
    for name, drop in cases.items():
        p = evaluate(m, night_of(v, drop)); st = ''.join('WLDR'[k] for k in p.argmax(1))
        exp[name] = {'posterior': [[round(float(x), 7) for x in r] for r in p], 'stages': st}
        want = v.get('expected', {}).get(m['id'], {}).get(name)
        print(name, 'epochs', len(p), 'stages', st[:60] + '...', '' if want is None else 'largest difference to the stored posterior %.2e' % float(np.abs(p - np.array(want['posterior'])).max()))
    if write:
        v.setdefault('expected', {})[m['id']] = exp; json.dump(v, open(sys.argv[2], 'w'), separators=(',', ':')); print('expected written for', m['id'])
