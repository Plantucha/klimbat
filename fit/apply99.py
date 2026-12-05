#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""apply99.py -- run record 99.4: score never-fitted nights with ONE saved fold model of seqnet63.py, with no fit.

seqnet63.py scores blind nights only inside a fit (--blind-cohorts). This tool does the same scoring step from a saved model:
  1. It rebuilds the input layout from the model's own record (features, dropped columns, presence blocks) and refuses when the
     cache gives another layout.
  2. CHECK: it scores the model's held-out fit nights (the fold the model did not see) alone, as the fit did, and compares them
     with the posteriors the fit stored. Above --tol it stops and writes nothing.
  3. It scores the list [held-out fit nights] + [blind nights] in batches of 32 in load order, which is what seqnet63.py does
     with --blind-cohorts (the net's output for a night depends a little on the padded length of its batch), and writes the
     blind nights only.
Blind nights are loaded with NO label (the loader discards labels at parse); the tool refuses a blind night that carries one.
It computes no agreement with any label. It never prints the model's record of its inner validation.
"""
import argparse, os, re, sys, time
import numpy as np, torch
import seqnet63 as S


def predict(model, items, dev):
    model.eval(); out = {}
    with torch.no_grad():
        for sel, X, _ in S.batches(items, 32, None):
            P = torch.softmax(model(X.to(dev)), -1).cpu().numpy()
            for b, s in enumerate(sel): out[id(s)] = P[b, :s['n']]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True); ap.add_argument('--cache', required=True)
    ap.add_argument('--stored', required=True, help='folder with the out-of-fold posteriors the fit stored for this model')
    ap.add_argument('--blind-cohorts', default=None); ap.add_argument('--out', default=None)
    ap.add_argument('--check-only', action='store_true', help='step 2 only; no blind night is loaded')
    ap.add_argument('--no-group-subjects', action='store_true'); ap.add_argument('--tol', type=float, default=2e-3)
    ap.add_argument('--device', default='cuda'); ap.add_argument('--threads', type=int, default=6)
    a = ap.parse_args()
    if not a.check_only and not (a.blind_cohorts and a.out): raise SystemExit('apply99: --blind-cohorts and --out are needed unless --check-only')
    if a.out and os.path.exists(a.out): raise SystemExit('apply99: the output folder exists -- refusing (this tool deletes nothing)')
    torch.set_num_threads(a.threads); dev = torch.device(a.device)
    def say(m): print(f'[{time.strftime("%H:%M:%S")}] apply99: {m}', flush=True)
    ck = torch.load(a.model, map_location='cpu', weights_only=True); m = ck['meta']
    pool = m['cohorts'].split(','); fold = int(m['fold']); feat = m['features']
    bl = [] if a.check_only else a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('apply99: a name is both a fit name of the model and blind -- refusing')
    S.PRESENCE = bool(m['presence']); S.BLOCK_PREFIXES = tuple(m['block_prefixes']); S.GROUP_SUBJECTS = not a.no_group_subjects; S.RENORM = None
    nights = S.load(a.cache, pool, feat)
    names_all = S.names_of(a.cache, nights[0]['cohort'], feat); keep_names = names_all
    if m['drop']:
        rx = re.compile(m['drop']); keep = [j for j, nm in enumerate(names_all) if not rx.search(nm)]
        S.KEEP = keep; keep_names = [names_all[j] for j in keep]
    if keep_names != m['names']: raise SystemExit(f"apply99: the cache gives {len(keep_names)} columns that are not the model's {len(m['names'])} -- refusing")
    if S.PRESENCE:
        S.BLOCK_COLS = [[j for j, nm in enumerate(keep_names) if nm.startswith(pre)] for pre in S.BLOCK_PREFIXES]
        if S.BLOCK_COLS != m['block_cols']: raise SystemExit("apply99: the presence blocks are not the model's -- refusing")
    held = [t for t in nights if S.fold_of(t['cohort'], t['id']) == fold]
    if not held: raise SystemExit('apply99: no held-out fit night')
    kin = S.tensorise(held[0]).shape[1]; model = S.SeqNet(kin).to(dev); model.load_state_dict(ck['state'], strict=True)
    say(f'model {os.path.basename(a.model)} · fold {fold} · {len(pool)} fit names · features {feat} · {len(keep_names)} columns, {kin} inputs · {len(nights)} fit nights, {len(held)} held out · device {dev}')
    # step 2: the check against the stored out-of-fold posteriors
    P = predict(model, held, dev); worst = 0.0; same = 0; tot = 0; missing = 0
    for t in held:
        f = os.path.join(a.stored, f"{t['cohort']}~{t['id']}.npy")
        if not os.path.exists(f): missing += 1; continue
        q = np.load(f).astype(np.float32); p = P[id(t)].astype(np.float16).astype(np.float32)
        if q.shape != p.shape: raise SystemExit('apply99: a stored posterior has another shape -- refusing')
        worst = max(worst, float(np.abs(p - q).max())); same += int((p.argmax(1) == q.argmax(1)).sum()); tot += len(p)
    say(f'check: {len(held) - missing} of {len(held)} held-out nights found in the stored folder · largest difference {worst:.2e} (limit {a.tol:.0e}) · same stage on {same} of {tot} epochs')
    if missing or worst > a.tol: raise SystemExit('apply99: the model does not reproduce its stored posteriors -- nothing is written')
    if a.check_only: say('check only: done'); return 0
    # step 3: the blind nights, batched behind the held-out nights as in the fit tool
    blind = S.load(a.cache, bl, feat, True)
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('apply99: a blind night carries a label -- refusing')
    for t in blind:
        if S.tensorise(t).shape[1] != kin: raise SystemExit('apply99: a blind night does not have the expected inputs')
    P2 = predict(model, held + blind, dev)
    move = max(float(np.abs(P2[id(t)] - P[id(t)]).max()) for t in held)
    os.makedirs(a.out); per = {}
    for t in blind:
        p = P2[id(t)]
        if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('apply99: a bad posterior on a blind night')
        np.save(os.path.join(a.out, f"{t['cohort']}~{t['id']}.npy"), p.astype(np.float16)); per[t['cohort']] = per.get(t['cohort'], 0) + 1
    say(f'blind nights written: ' + ' '.join(f'{c} {n}' for c, n in sorted(per.items())) + f' · the held-out nights of the last shared batch moved by at most {move:.2e} when batched with blind nights')
    return 0


if __name__ == '__main__': sys.exit(main())
