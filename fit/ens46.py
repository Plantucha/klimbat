#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# ens46.py <out> <blind,cohorts> <fold dir>... — run record 46: merge fold runs into one posterior folder.
# A pool night is in exactly one fold's test set → its file is copied (out-of-fold). A blind-cohort night is scored by
# every fold model → its posteriors are averaged; a blind night not present in EVERY supplied fold is left out and
# counted (run record 46.6: never an ensemble of fewer folds). run record 50 amendment: when every fold file
# carries 'crf_path', the output keeps it — a pool night's as saved, a blind night's by majority vote over the folds
# (a tie goes to the tied class with the highest averaged P). An ungated.txt (blind nights scored outside the label
# gate) in any fold dir is merged into <out>/ungated.txt. Writes plain (n, 4) float32 arrays, or {'P', 'crf_path'}
# dicts when every input has a path. Counts only.
import os, sys, glob, collections
import numpy as np
out, blind, dirs = sys.argv[1], set(sys.argv[2].split(',')), sys.argv[3:]
os.makedirs(out, exist_ok=True)
def load(p):
    a = np.load(p, allow_pickle=True)
    if a.dtype == object:
        d = a.item(); return np.asarray(d['P'], np.float32), (np.asarray(d['crf_path'], np.int8) if 'crf_path' in d else None)
    return np.asarray(a, np.float32), None
def save(name, P, path):
    np.save(os.path.join(out, name), {'P': P, 'crf_path': path} if path is not None else P)
seen = collections.defaultdict(list); ungated = set()
for d in dirs:
    for p in glob.glob(os.path.join(d, '*.npy')): seen[os.path.basename(p)].append(p)
    if os.path.exists(os.path.join(d, 'ungated.txt')): ungated |= {l.strip() for l in open(os.path.join(d, 'ungated.txt')) if l.strip()}
n_pool = n_blind = n_dup = n_part = n_path = 0
for name, ps in seen.items():
    coh = name.split('~', 1)[0]
    if coh in blind:
        if len(ps) != len(dirs): n_part += 1; continue   # run record 46.6 (an audit finding): never an ensemble of fewer folds
        arrs = [load(p) for p in ps]
        if len({a.shape for a, _ in arrs}) > 1: sys.exit(f'ens46: fold posteriors of one blind night differ in shape {sorted({a.shape for a, _ in arrs})} — refusing')
        Pm = np.mean([a for a, _ in arrs], 0); path = None
        if all(c is not None for _, c in arrs):
            paths = np.stack([c for _, c in arrs]).astype(np.int64)                      # (folds, n)
            cnt = np.stack([(paths == k).sum(0) for k in range(Pm.shape[1])], 1)         # (n, K) votes
            top = cnt == cnt.max(1, keepdims=True)
            path = np.argmax(np.where(top, Pm, -1.0), 1).astype(np.int8); n_path += 1   # majority; ties → highest mean P among the tied
        save(name, Pm, path); n_blind += 1
    else:
        n_dup += len(ps) > 1; P, path = load(ps[0]); save(name, P, path); n_pool += 1; n_path += path is not None
if ungated: open(os.path.join(out, 'ungated.txt'), 'w').write('\n'.join(sorted(ungated)) + '\n')
print(f'ens46: {n_pool} pool nights (out-of-fold; {n_dup} seen in >1 fold), {n_blind} blind nights averaged over all {len(dirs)} folds, '
      f'{n_part} blind nights left out (not in every fold), {n_path} nights with a CRF path, {len(ungated)} ungated listed -> {out}')
if n_dup: sys.exit('ens46: a pool night appears in more than one fold — folds are not disjoint, refusing')
