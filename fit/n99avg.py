# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# n99avg.py <cache> <blind,cohorts> -- run record 99.1: EU3 = mean of the three raw-seconds seeds; EDU3 = (ED + EU3) / 2, on the blind
# cohorts of the raw net. The averaging block of v70.sh without its label reads. Loads no label. One label-free line: how often the new
# EDU3 gives the same stage as the stored thirteen-corpus EDU3 on a Challenge epoch.
import sys, os, glob, shutil, numpy as np
C, bl = sys.argv[1], sys.argv[2].split(',')
O = f'{C}/proba-v99-ED-ens5'; U = [f'{C}/proba-v99-EU-s{s}' for s in (0, 1, 2)]
OUT = {k: f'{C}/proba-v99-{k}' for k in ('EDU3', 'EU3')}
for d in OUT.values(): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
def ld(p):
    a = np.load(p, allow_pickle=True); return np.asarray(a.item()['P'] if a.dtype == object else a, np.float64)
n = miss = bad = 0; per = {}
for f in sorted(glob.glob(O + '/*.npy')):
    k = os.path.basename(f); c = k.split('~')[0]
    if c not in bl: continue
    g = [os.path.join(u, k) for u in U]
    if not all(os.path.exists(x) for x in g): miss += 1; continue
    a = ld(f); u = [ld(x) for x in g]
    if any(x.shape != a.shape for x in u) or a.shape[1] != 4 or not all(np.isfinite(x).all() for x in u + [a]): bad += 1; continue
    u3 = (u[0] + u[1] + u[2]) / 3
    np.save(os.path.join(OUT['EU3'], k), u3.astype(np.float32)); np.save(os.path.join(OUT['EDU3'], k), ((a + u3) / 2).astype(np.float32))
    n += 1; per[c] = per.get(c, 0) + 1
per = {c: v for c, v in per.items() if c in ('challenge', 'shhs', 'shhs2', 'mesa', 'cfs', 'mros')}
print(f'n99avg: {n} blind nights written, {miss} missing from a raw-net seed, {bad} shape or finite mismatches; {dict(sorted(per.items()))}')
assert miss + bad <= 0.01 * (n + miss + bad), 'above the 1 % floor'
for new, oldd in (('proba-v99-ED-ens5', 'proba-v70-EDc-ens5'), ('proba-v99-EDU3', 'proba-v70-EDU3')):
    s = t = 0
    for f in glob.glob(f'{C}/{new}/challenge~*.npy'):
        g = f'{C}/{oldd}/' + os.path.basename(f)
        if not os.path.exists(g): continue
        a, b = ld(f).argmax(1), ld(g).argmax(1)
        if len(a) != len(b): continue
        s += int((a == b).sum()); t += len(a)
    print(f'n99avg: {new} against {oldd}: same stage on {s / max(t, 1):.4f} of {t} Challenge epochs (label-free)')
