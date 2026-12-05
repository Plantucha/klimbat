#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# px75c.py -- run record 91.1: family F7 (low-rank second order, one factor set per class) for ONE open-only line (oximetry or ECG).
#   The form of 75.5b / p75b.py ("own"): per class k, logit_k = z.w_k + b_k + sum_r s_r (z.v_kr)^2 with fixed signs s = +,-,+,-..
#   over ALL standardised inputs z of the line's feature net (the columns of arm P1, px75.py). One pass. Ranks given by --ranks.
#   Not convex: --starts random starts of one round each, the lowest loss is continued (75.5h). L2 penalty 1e-4 on w and v.
#   Fit names, loader, targets, folds, the weight-0 rule for a night with every signal block absent: those of px75b.py (imported).
#   Out-of-fold posteriors for every fit night (five fold fits), blind nights from the all-names fit, loaded with NO label.
#   No kappa of any kind is computed here. This tool deletes nothing and refuses an output folder that exists. LOCAL ONLY.
import argparse, os, sys, json, time, hashlib
import numpy as np, torch
sys.path.insert(0, '.')
import px75 as PX, px75b as PB, p75d as Dm, p75b as F
S = PX.S; LAM = 1e-4

def code_id():
    h = hashlib.sha256(); d = os.path.dirname(os.path.abspath(__file__))
    for f in ('px75c.py', 'px75b.py', 'px75.py', 'p75d.py', 'p75b.py', 'seqnet63.py'): h.update(open(os.path.join(d, f), 'rb').read())
    return h.hexdigest()[:16]

def lr_logits(Z, W, b, V, sg):
    Q = (Z @ V.reshape(-1, V.shape[-1]).T).reshape(len(Z), 4, -1); return Z @ W + b + (Q * Q * sg).sum(-1)

def fit_lowrank(Z, WT, sw, lam, rank, starts, tol, iters, rounds, seed):
    D = Z.shape[1]; dev = Z.device; sg = torch.tensor([1.0 if r % 2 == 0 else -1.0 for r in range(rank)], dtype=torch.float64, device=dev); best = None; losses = []
    for s in range(starts):
        gen = torch.Generator().manual_seed(1000 * seed + 10 * rank + s)
        W = torch.zeros((D, 4), dtype=torch.float64, device=dev, requires_grad=True); b = torch.zeros(4, dtype=torch.float64, device=dev, requires_grad=True)
        V = (0.05 * torch.randn((4, rank, D), generator=gen, dtype=torch.float64)).to(dev).requires_grad_(True); params = [W, b, V]
        def mk(W, b, V): return lambda: F.ce(lr_logits(Z, W, b, V, sg), WT, sw) + lam * ((W ** 2).sum() + (V ** 2).sum())
        fn = mk(W, b, V); loss, its, g = F.minimise(params, fn, tol, iters, 1); losses.append(loss)
        if best is None or loss < best[0]: best = (loss, its, g, W, b, V, params, fn)
    loss, its, g, W, b, V, params, fn = best
    if g > tol and rounds > 1: loss, i2, g = F.minimise(params, fn, tol, iters, rounds - 1); its += i2
    return loss, its, g, W.detach(), b.detach(), V.detach(), sg, losses

def selftest():
    torch.manual_seed(3); ok = True
    def line(m, v):
        nonlocal ok; ok &= bool(v); print(f'selftest {m}: {bool(v)}')
    Z = torch.randn((50, 7), dtype=torch.float64); W = torch.randn((7, 4), dtype=torch.float64); b = torch.randn(4, dtype=torch.float64); V = torch.randn((4, 6, 7), dtype=torch.float64)
    sg = torch.tensor([1.0, -1.0] * 3, dtype=torch.float64)
    line('the logits equal those of p75b.lr_logits (own) to 1e-12', float((lr_logits(Z, W, b, V, sg) - F.lr_logits(Z, W, b, V, None, sg, 'own')).abs().max()) < 1e-12)
    ref = Z @ W + b + torch.stack([sum(sg[r] * (Z @ V[k, r]) ** 2 for r in range(6)) for k in range(4)], 1)
    line('the logits equal the formula written out term by term to 1e-12', float((lr_logits(Z, W, b, V, sg) - ref).abs().max()) < 1e-12)
    N = 6000; Z = torch.randn((N, 5), dtype=torch.float64); y = ((Z[:, 0] * Z[:, 1] > 0).long() + 2 * (Z[:, 2] ** 2 > 1).long()); WT = torch.zeros((N, 4), dtype=torch.float64); WT[torch.arange(N), y] = 1.0
    Wl, bl, ll, _, _ = F.fit_linear(Z, WT, float(N), LAM, 1e-6, 200, 3); lo, its, g, W, b, V, sg, ls = fit_lowrank(Z, WT, float(N), LAM, 4, 3, 1e-6, 200, 3, 1)
    acc_l = float(((Z @ Wl + bl).argmax(1) == y).double().mean()); acc_q = float((lr_logits(Z, W, b, V, sg).argmax(1) == y).double().mean())
    line(f'a rule made of a product and a square: the linear fit cannot learn it (accuracy {acc_l:.3f} below 0.5), the low-rank fit does (accuracy {acc_q:.3f} above 0.9)', acc_l < 0.5 and acc_q > 0.9)
    line(f'the low-rank loss {lo:.4f} is below half the linear loss {ll:.4f}', lo < 0.5 * ll)
    lo2 = fit_lowrank(Z, WT, float(N), LAM, 4, 3, 1e-6, 200, 3, 1)[0]; line('the same seed gives the same loss twice', abs(lo - lo2) < 1e-9)
    print('selftest PASS' if ok else 'selftest FAIL'); return 0 if ok else 1

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--line'); ap.add_argument('--model'); ap.add_argument('--features'); ap.add_argument('--expect-inputs', type=int)
    ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts'); ap.add_argument('--teacher'); ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report')
    ap.add_argument('--target', default='lab'); ap.add_argument('--ranks', default='8,16,32'); ap.add_argument('--device', default='cpu'); ap.add_argument('--threads', type=int, default=6)
    ap.add_argument('--iters', type=int, default=300); ap.add_argument('--rounds', type=int, default=4); ap.add_argument('--starts', type=int, default=3); ap.add_argument('--tol', type=float, default=1e-6)
    ap.add_argument('--probe', action='store_true'); ap.add_argument('--every', type=int, default=1)
    a = ap.parse_args(argv)
    if a.selftest: return selftest()
    torch.set_num_threads(a.threads); torch.manual_seed(1); dev = torch.device(a.device); tg = a.target
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('px75c: a name is both fit and blind -- refusing')
    for c in pool:
        if c.split('.')[0] in PX.BLIND or c.startswith('isruc') or c.startswith('stages'): raise SystemExit(f'px75c: fit name {c} is a blind name -- refusing')
    for c in bl:
        if c not in PX.BLIND: raise SystemExit(f'px75c: blind name {c} is not in the list of blind names -- refusing')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {a.line}: {m} · {PX.host()}' + (f' · device peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB' if dev.type == 'cuda' else ''), flush=True)
    cols = PX.configure(a.model, a.cache, a.features, pool, bl); D = len(cols); nb = len(S.BLOCK_PREFIXES)
    if D != a.expect_inputs: raise SystemExit(f'px75c: the line has {D} inputs, {a.expect_inputs} expected (75.P0a)')
    nights = S.load(a.cache, pool, a.features)[::a.every]; blind = S.load(a.cache, bl, a.features, True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('px75c: a blind night carries a label -- refusing')
    N = sum(t['n'] for t in nights); X = torch.empty((N, D), dtype=torch.float32, device=dev)
    Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); use = np.ones(N, bool); fold = np.zeros(N, np.int8); span = []; r = 0; noteach = 0; nabs = 0
    for t in nights:
        x = S.tensorise(t); n = t['n']
        if x.shape != (n, D) or not np.isfinite(x).all(): raise SystemExit('px75c: a fit night does not have the expected inputs')
        X[r:r + n] = torch.from_numpy(x).to(dev); Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        if PX.absent(x, nb): use[r:r + n] = False; nabs += 1
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all() and (q.sum(1) > 0).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    if Y.max() > 3: raise SystemExit('px75c: a label above 3')
    say(f'{len(nights)} fit nights of {len(pool)} names · {N} epochs · {int((Y >= 0).sum())} labelled · {nabs} nights with every signal block absent (weight 0) · {noteach} nights without a usable teacher posterior · {D} columns · target {tg} · ranks {a.ranks} · blind nights {len(blind)} (no label) · device {dev}')
    uset = torch.from_numpy(use).to(dev); lab = torch.from_numpy(Y >= 0).to(dev); OH = torch.zeros((N, 4), device=dev); OH[lab, torch.from_numpy(Y).to(dev)[lab]] = 1.0; Tt = torch.from_numpy(T).to(dev); hast = torch.from_numpy(has).to(dev)
    TG, VAL = PB.targets(OH, Tt, lab, hast, uset); foldt = torch.from_numpy(fold.astype(np.int64)).to(dev)
    nfold = [S.fold_of(t['cohort'], t['id']) for t in nights]; CID = code_id(); IID = PB.inputs_id(X, Y, T, has, use, fold, a.model, blind); say(f'code id {CID} · inputs id {IID}')
    def rows_w(E):
        w = VAL[tg].clone()
        for e in E: w = w * (foldt != e).double()
        ridx = torch.nonzero(w > 0).squeeze(1); return ridx, w[ridx], (w[ridx, None] * TG[tg][ridx].double())
    def zrows(ridx, mu, sd): return (X[ridx].double() - mu) / sd
    if a.probe:
        rk = int(a.ranks.split(',')[-1]); ridx, wr, WT = rows_w(frozenset([0])); mu, sd, sw = Dm.stats(X, ridx, wr); Z = zrows(ridx, mu, sd); t0 = time.time()
        loss, its, g, *_ = fit_lowrank(Z, WT, sw, LAM, rk, 1, a.tol, 10, 1, 1); dt = time.time() - t0
        say(f'probe: rank {rk}, without fold 0, {len(ridx)} rows, one start, {its} iterations in {dt:.1f} s = {dt / max(its, 1):.2f} s per iteration · loss {loss:.5f} · smallest column spread {float(sd.min()):.3e}; nothing is written'); return 0
    allfit = True
    for rk in [int(x) for x in a.ranks.split(',')]:
        t0 = time.time(); arm = f'F7o{rk}-{tg}'; od = f'{a.out}-{arm}'; cf = f'{a.coef}-{arm}.json'; okf = f'{a.coef}-{arm}.ok'
        if os.path.exists(od) or os.path.exists(cf) or os.path.exists(okf): raise SystemExit(f'px75c: an output of {arm} exists -- refusing (this tool deletes nothing)')
        os.makedirs(od); gmax = 0.0
        for f in (0, 1, 2, 3, 4, 'all'):
            t1 = time.time(); E = frozenset() if f == 'all' else frozenset([f]); ridx, wr, WT = rows_w(E); mu, sd, sw = Dm.stats(X, ridx, wr)
            if not bool((sd > 0).all()): raise SystemExit('px75c: a column has no spread on the fit rows')
            Z = zrows(ridx, mu, sd); loss, its, g, W, b, V, sg, ls = fit_lowrank(Z, WT, sw, LAM, rk, a.starts, a.tol, a.iters, a.rounds, 1); del Z; gmax = max(gmax, g); k = 0; per = {}
            with torch.no_grad():
                if f == 'all':
                    for t in blind:
                        x = S.tensorise(t)
                        if x.shape != (t['n'], D): raise SystemExit('px75c: a blind night does not have the expected inputs')
                        p = torch.softmax(lr_logits((torch.from_numpy(x).to(dev).double() - mu) / sd, W, b, V, sg), -1).cpu().numpy().astype(np.float32)
                        if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('px75c: a bad posterior on a blind night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1; per[t['cohort']] = per.get(t['cohort'], 0) + 1
                else:
                    for t, (r0, r1), g_ in zip(nights, span, nfold):
                        if g_ != f: continue
                        p = torch.softmax(lr_logits((X[r0:r1].double() - mu) / sd, W, b, V, sg), -1).cpu().numpy().astype(np.float32)
                        if not np.isfinite(p).all(): raise SystemExit('px75c: a bad posterior on a fit night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
            say(f'{arm} {"all names" if f == "all" else "without fold " + str(f)}: {len(ridx)} fit epochs · {its} iterations · largest gradient entry {g:.2e} · final loss {loss:.7f} · start losses ' + ' '.join(f'{x:.5f}' for x in ls) + f' · {4 * (D + 1) + 4 * rk * D} coefficients · {k} nights written' + (' (' + ', '.join(f'{c} {v}' for c, v in sorted(per.items())) + ')' if per else '') + f' · {time.time() - t1:.0f} s')
            if f == 'all':
                c = lambda x: x.cpu().numpy().round(8).tolist()
                json.dump({'arm': f'{a.line}-{arm}', 'classes': ['wake', 'light', 'deep', 'REM'], 'model': os.path.basename(a.model), 'columns': cols, 'mean': c(mu), 'spread': c(sd), 'W': c(W), 'b': c(b), 'V': c(V), 'signs': c(sg),
                           'rule': 'z = (columns - mean) / spread; logit_k = z . W[:, k] + b[k] + sum over r of signs[r] * (z . V[k][r])^2; stage = argmax over classes; columns = the inputs of the line model named in "model", as seqnet63.tensorise gives them',
                           'lam': LAM, 'fit_names': a.cohorts, 'target': tg, 'rank': rk, 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'start_losses': ls, 'coefficients': 4 * (D + 1) + 4 * rk * D}, open(cf, 'w'))
        nf = len(os.listdir(od)); say(f'{arm} done in {time.time() - t0:.0f} s · {nf} files · largest gradient entry over its six fits {gmax:.2e}')
        open(okf, 'w').write(f'code {CID} inputs {IID} · {arm}: six fits, {nf} files, largest gradient entry {gmax:.2e}, {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
    open(a.report, 'w').write('\n'.join(out) + '\n'); return 0

if __name__ == '__main__': sys.exit(main())
