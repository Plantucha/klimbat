#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# p75b.py -- run record 75.5 / 75.5b / 75.5g, stage B part 1: families F2 and F7 of the EEG polynomial. CPU only. LOCAL ONLY.
#   Fit names, blind names, cache, targets (lab = open labels, dis = out-of-fold posteriors of proba-v72-L), folds and the
#   L2 penalty are those of p75.py (the converged control F1). Blind names are loaded with NO label. No kappa is computed here.
#   F2  = the 109 columns of P1 + lags (-2, -1, +1, +2 epochs) and two first differences of 12 named columns (72 columns)
#         + products of two 5-epoch means among those 12 columns (78 candidates), selected by a group penalty (one group
#         = the four class coefficients of a product; every single term is always in the model, so a product never enters
#         without its two single terms), then refitted without the group penalty. Three penalty strengths: g30, g10, g03.
#   F7  = P1 + a low-rank quadratic form over the 109 standardised columns. own: per class sum_r s_r (z.v_kr)^2 with fixed
#         signs s = +,-,+,-..; shared: sum_r a_kr (z.v_r)^2. Ranks 4, 8, 16. Not convex: several random starts, lowest loss kept.
import argparse, os, sys, json, time, math
import numpy as np, torch
sys.path.insert(0, '.')
import p75 as B
S = B.S; NB = B.NB
F2N = ['eeg.lp.delta', 'eeg.lp.theta', 'eeg.lp.alpha', 'eeg.lp.sigma', 'eeg.lp.beta', 'eeg.hj.mob', 'eeg.sef95', 'eeg.ev.sw', 'eeg.ev.spd', 'eeg.ev.eye', 'eeg.ev.hf', 'eeg.r.delta_beta']   # 75.5g, fixed before any fit
LAGS = (-2, -1, 1, 2); FRACS = (('g30', 0.30), ('g10', 0.10), ('g03', 0.03)); RANKS = (4, 8, 16); MODES = ('own', 'shared')

def extra(x1, idx):
    L = x1[:, idx].astype(np.float32); n = len(L); i = np.arange(n)
    def sh(k): return L[np.clip(i + k, 0, n - 1)]   # at the ends of a night the edge epoch is repeated
    m5 = x1[:, NB + 3 + np.asarray(idx)]; iu = np.triu_indices(len(idx))
    return np.concatenate([sh(k) for k in LAGS] + [L - sh(-1), sh(1) - L], 1).astype(np.float32), (m5[:, iu[0]] * m5[:, iu[1]]).astype(np.float32)

def stats(Xc, w):
    sw = float(w.sum(dtype=torch.float64)); D = Xc.shape[1]; mu = torch.zeros(D, dtype=torch.float64); ex2 = torch.zeros(D, dtype=torch.float64)
    for i in range(0, len(w), 50000):
        xc = Xc[i:i + 50000].double(); wc = w[i:i + 50000].double(); mu += wc @ xc; ex2 += wc @ (xc * xc)
    mu = mu / sw; sd = torch.sqrt(torch.clamp(ex2 / sw - mu ** 2, min=0.0)); sd = torch.where(sd < 1e-6, torch.ones(D, dtype=torch.float64), sd)
    return mu, sd, sw

def zmat(Xc, idx, mu, sd):
    Z = torch.empty((len(idx), Xc.shape[1]), dtype=torch.float64)
    for i in range(0, len(idx), 20000): Z[i:i + 20000] = Xc[idx[i:i + 20000]].double().sub_(mu).div_(sd)
    return Z

def minimise(params, lossfn, tol, iters, rounds):
    last = [0.0]; its = 0; g = float('inf')
    def closure():
        opt.zero_grad(); loss = lossfn(); loss.backward(); last[0] = loss.item(); return loss
    for rd in range(rounds):
        opt = torch.optim.LBFGS(params, lr=1.0, max_iter=iters, tolerance_grad=tol, tolerance_change=0.0, history_size=50, line_search_fn='strong_wolfe')
        opt.step(closure); its += opt.state_dict()['state'][0]['n_iter']; closure(); g = max(float(p.grad.abs().max()) for p in params)
        if g <= tol: break
    return last[0], its, g

def ce(logits, WT, sw): return -(WT * torch.log_softmax(logits, -1)).sum() / sw

def fit_linear(Z, WT, sw, lam, tol, iters, rounds):
    W = torch.zeros((Z.shape[1], 4), dtype=torch.float64, requires_grad=True); b = torch.zeros(4, dtype=torch.float64, requires_grad=True)
    loss, its, g = minimise([W, b], lambda: ce(Z @ W + b, WT, sw) + lam * (W ** 2).sum(), tol, iters, rounds)
    return W.detach(), b.detach(), loss, its, g

def group_select(Z, WT, sw, lam, nl, Wl, bl, n_it):
    """Proximal gradient with momentum on [linear nl | products]; group penalty on each product's four class coefficients.
    Returns, per strength, the indices (within the product block) of the products whose group is not zero."""
    D = Z.shape[1]; wrow = WT.sum(1); Za = torch.cat([Z, torch.ones((len(Z), 1), dtype=torch.float64)], 1)
    Cm = (Za.T @ (Za * wrow[:, None])) / sw; v = torch.ones(D + 1, dtype=torch.float64) / math.sqrt(D + 1)
    for _ in range(60): v = Cm @ v; lmax = float(v.norm()); v = v / lmax
    Lc = 0.5 * lmax + 2 * lam; del Za, Cm
    def grad(W, b):
        R = wrow[:, None] * torch.softmax(Z @ W + b, -1) - WT; return (Z.T @ R) / sw + 2 * lam * W, R.sum(0) / sw
    W = torch.zeros((D, 4), dtype=torch.float64); W[:nl] = Wl; b = bl.clone(); G, _ = grad(W, b); gmax = float(G[nl:].norm(dim=1).max()); out = {}
    for name, fr in FRACS:
        lg = fr * gmax; y, yb, t = W.clone(), b.clone(), 1.0
        for _ in range(n_it):
            G, gb = grad(y, yb); Wn = y - G / Lc; rn = Wn[nl:].norm(dim=1, keepdim=True)
            Wn[nl:] = Wn[nl:] * torch.clamp(1 - (lg / Lc) / torch.clamp(rn, min=1e-300), min=0.0); bn = yb - gb / Lc
            tn = (1 + math.sqrt(1 + 4 * t * t)) / 2; y = Wn + ((t - 1) / tn) * (Wn - W); yb = bn + ((t - 1) / tn) * (bn - b); W, b, t = Wn, bn, tn
        out[name] = torch.nonzero(W[nl:].norm(dim=1) > 0).squeeze(1).tolist()
    return out, gmax

def lr_logits(Z, W, b, V, A, sg, mode):
    if mode == 'own': Q = (Z @ V.reshape(-1, V.shape[-1]).T).reshape(len(Z), 4, -1); q = (Q * Q * sg).sum(-1)
    else: Q = Z @ V.T; q = (Q * Q) @ A.T
    return Z @ W + b + q

def fit_lowrank(Z, WT, sw, lam, rank, mode, starts, tol, iters, rounds, seed):
    D = Z.shape[1]; sg = torch.tensor([1.0 if r % 2 == 0 else -1.0 for r in range(rank)], dtype=torch.float64); best = None; losses = []
    for s in range(starts):
        gen = torch.Generator().manual_seed(1000 * seed + 10 * rank + s)
        W = torch.zeros((D, 4), dtype=torch.float64, requires_grad=True); b = torch.zeros(4, dtype=torch.float64, requires_grad=True)
        if mode == 'own': V = (0.05 * torch.randn((4, rank, D), generator=gen, dtype=torch.float64)).requires_grad_(True); A = None; params = [W, b, V]
        else:
            V = (0.05 * torch.randn((rank, D), generator=gen, dtype=torch.float64)).requires_grad_(True); A = (0.05 * torch.randn((4, rank), generator=gen, dtype=torch.float64)).requires_grad_(True); params = [W, b, V, A]
        def mk(W, b, V, A, params): return lambda: ce(lr_logits(Z, W, b, V, A, sg, mode), WT, sw) + lam * sum((p ** 2).sum() for p in params if p is not b)
        fn = mk(W, b, V, A, params); loss, its, g = minimise(params, fn, tol, iters, 1); losses.append(loss)   # 75.5h: every start gets one round
        if best is None or loss < best[0]: best = (loss, its, g, W, b, V, A, params, fn)
    loss, its, g, W, b, V, A, params, fn = best
    if g > tol and rounds > 1: loss, i2, g = minimise(params, fn, tol, iters, rounds - 1); its += i2   # ... and only the best start is continued
    return (loss, its, g, W.detach(), b.detach(), V.detach(), None if A is None else A.detach(), sg, losses)

def selftest():
    torch.manual_seed(7); rng = np.random.default_rng(7); ok = True
    # (a) the lag builder on a ramp
    x1 = np.zeros((6, 2 * NB + 40), np.float32); x1[:, 3] = np.arange(6); lg, pr = extra(x1, [3])
    want = np.stack([np.clip(np.arange(6) + k, 0, 5) for k in LAGS] + [np.arange(6) - np.clip(np.arange(6) - 1, 0, 5), np.clip(np.arange(6) + 1, 0, 5) - np.arange(6)], 1)
    a = bool(np.array_equal(lg, want.astype(np.float32))); print(f'selftest lags and differences on a ramp, ends repeated: {"ok" if a else "WRONG"}'); ok &= a
    # (b) the group selection finds two planted products among 15 candidates
    n = 30000; Zl = torch.from_numpy(rng.standard_normal((n, 6))); iu = np.triu_indices(5); Pp = Zl[:, iu[0]] * Zl[:, iu[1]]; Pp = (Pp - Pp.mean(0)) / Pp.std(0)
    Wt = torch.zeros((21, 4), dtype=torch.float64); Wt[:6] = torch.from_numpy(rng.standard_normal((6, 4))); planted = [2, 9]; Wt[6 + 2] = torch.tensor([2.0, -2.0, 0.0, 0.0], dtype=torch.float64); Wt[6 + 9] = torch.tensor([0.0, 2.0, -2.0, 1.0], dtype=torch.float64)
    Zf = torch.cat([Zl, Pp], 1); y = torch.distributions.Categorical(logits=Zf @ Wt).sample(); WT = torch.nn.functional.one_hot(y, 4).double()
    Wl, bl, _, _, _ = fit_linear(Zl, WT, float(n), 1e-4, 1e-6, 300, 5); sel, _ = group_select(Zf, WT, float(n), 1e-4, 6, Wl, bl, 300)
    a = set(planted) <= set(sel['g10']) and len(sel['g30']) <= 4 and set(sel['g30']) <= set(sel['g10']) | set(planted); print(f'selftest group selection: planted products {planted}; kept at g30 {sel["g30"]}, g10 {sel["g10"]}, g03 {len(sel["g03"])} of 15: {"ok" if a else "WRONG"}'); ok &= a
    # (c) the low-rank form recovers a planted rank-2 quadratic: held-out loss near the generating model, far under the linear fit
    n = 40000; Z = torch.from_numpy(rng.standard_normal((2 * n, 10))); Vt = torch.from_numpy(0.6 * rng.standard_normal((4, 2, 10))); sg = torch.tensor([1.0, -1.0], dtype=torch.float64); Wt = torch.from_numpy(0.5 * rng.standard_normal((10, 4))); bt = torch.zeros(4, dtype=torch.float64)
    lt = lr_logits(Z, Wt, bt, Vt, None, sg, 'own'); y = torch.distributions.Categorical(logits=lt).sample(); OH = torch.nn.functional.one_hot(y, 4).double()
    tr, te = slice(0, n), slice(n, 2 * n); true = float(ce(lt[te], OH[te], float(n)))
    Wl, bl, _, _, _ = fit_linear(Z[tr], OH[tr], float(n), 1e-5, 1e-6, 300, 5); lin = float(ce(Z[te] @ Wl + bl, OH[te], float(n)))
    for mode, rank in (('own', 2), ('shared', 8)):
        loss, its, g, W, b, V, A, sg2, ls = fit_lowrank(Z[tr], OH[tr], float(n), 1e-5, rank, mode, 3, 1e-6, 300, 5, 1)
        got = float(ce(lr_logits(Z[te], W, b, V, A, sg2, mode), OH[te], float(n))); a = got < true + 0.25 * (lin - true)
        print(f'selftest low-rank {mode} rank {rank}: held-out loss {got:.4f} · generating model {true:.4f} · linear fit {lin:.4f} · closes {(lin - got) / (lin - true):.2f} of the gap: {"ok" if a else "WRONG"}'); ok &= a
    print('selftest p75b:', 'PASS' if ok else 'FAIL'); return ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts')
    ap.add_argument('--teacher'); ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report'); ap.add_argument('--families', default='F2,F7')
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--iters', type=int, default=500); ap.add_argument('--rounds', type=int, default=40); ap.add_argument('--tol', type=float, default=1e-6)
    ap.add_argument('--lr-rounds', type=int, default=3); ap.add_argument('--lr-tol', type=float, default=1e-5); ap.add_argument('--starts', type=int, default=3); ap.add_argument('--prox-iters', type=int, default=400)
    ap.add_argument('--lam', type=float, default=1e-4); ap.add_argument('--every', type=int, default=1)
    a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(1)
    if a.selftest: sys.exit(0 if selftest() else 1)
    fams = a.families.split(','); pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('p75b: a name is both fit and blind -- refusing')
    S.GROUP_SUBJECTS = True; S.PRESENCE = True; S.BLOCK_PREFIXES = ('eeg.',)
    nights = S.load(a.cache, pool, 'l72')[::a.every]; blind = S.load(a.cache, bl, 'l72', True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('p75b: a blind night carries a label -- refusing')
    names = S.names_of(a.cache, nights[0]['cohort'], 'l72')
    S.BLOCK_COLS = [[j for j, nm in enumerate(names) if nm.startswith('eeg.')]]
    if S.BLOCK_COLS[0] != list(range(NB)) or names[NB:] != ['time_of_night']: raise SystemExit('p75b: the cache columns are not 35 of block eeg followed by time_of_night')
    en = names[:NB]; idx = [en.index(x) for x in F2N]; iu = np.triu_indices(len(idx))
    cols1 = list(names) + ['miss', 'present'] + [f'm5.{x}' for x in en] + [f'm21.{x}' for x in en] + ['hours']
    colsL = [f'lag{k:+d}.{x}' for k in LAGS for x in F2N] + [f'dprev.{x}' for x in F2N] + [f'dnext.{x}' for x in F2N]
    colsP = [f'm5.{F2N[i]}*m5.{F2N[j]}' for i, j in zip(*iu)]; D1, DL, DP = len(cols1), len(colsL), len(colsP); cols = cols1 + colsL + colsP; DA = D1 + DL + DP
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {m}', flush=True)
    def row(t):
        x1, _ = B.design(t); lg, pr = extra(x1, idx); return np.concatenate([x1, lg, pr], 1)
    N = sum(t['n'] for t in nights); X = np.zeros((N, DA), np.float32); Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); fold = np.zeros(N, np.int8)
    span = []; r = 0; noteach = 0
    for t in nights:
        n = t['n']; X[r:r + n] = row(t); Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    say(f'{len(nights)} fit nights · {N} epochs · {int((Y >= 0).sum())} labelled · {noteach} nights without a usable teacher posterior · columns: P1 {D1}, lags and differences {DL}, product candidates {DP} · blind nights {len(blind)} (no label) · families {fams}')
    Xt = torch.from_numpy(X); OH = torch.zeros((N, 4)); lab = torch.from_numpy(Y >= 0); OH[lab, torch.from_numpy(Y)[lab]] = 1.0
    TG = {'lab': OH, 'dis': torch.from_numpy(T)}; VAL = {'lab': lab.float(), 'dis': torch.from_numpy(has).float()}; foldt = torch.from_numpy(fold.astype(np.int64))
    BX = {}   # blind design rows, built once per night on demand
    def bx(t):
        k = (t['cohort'], t['id'])
        if k not in BX: BX[k] = torch.from_numpy(row(t))
        return BX[k]
    def write(od, f, predict):
        os.makedirs(od, exist_ok=True); k = 0
        with torch.no_grad():
            if f == 'all':
                for t in blind:
                    p = predict(bx(t))
                    if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit(f'p75b: bad posterior for a blind night of {t["cohort"]}')
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
            else:
                for t, (r0, r1) in zip(nights, span):
                    if S.fold_of(t['cohort'], t['id']) != f: continue
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), predict(Xt[r0:r1])); k += 1
        return k
    def raw(W, b, mu, sd): return (W / sd[:, None]).float(), (b - (mu / sd) @ W).float()
    for tg in ('lab', 'dis'):
        for f in (0, 1, 2, 3, 4, 'all'):
            w = VAL[tg] if f == 'all' else VAL[tg] * (foldt != f).float(); ridx = torch.nonzero(w > 0).squeeze(1); WT = (w[ridx, None] * TG[tg][ridx]).double(); t0 = time.time()
            mu, sd, sw = stats(Xt, w); Z = zmat(Xt, ridx, mu, sd)
            if 'F2' in fams:
                nl = D1 + DL; Wl, bl_, loss, its, g = fit_linear(Z[:, :nl], WT, sw, a.lam, a.tol, a.iters, a.rounds)
                sel, gmax = group_select(Z, WT, sw, a.lam, nl, Wl, bl_, a.prox_iters)
                for name, _ in FRACS:
                    keep = list(range(nl)) + [nl + j for j in sel[name]]; kt = torch.tensor(keep)
                    W, b, loss, its, g = fit_linear(Z[:, kt], WT, sw, a.lam, a.tol, a.iters, a.rounds); Wr, br = raw(W, b, mu[kt], sd[kt])
                    k = write(f'{a.out}-F2-{name}-{tg}', f, lambda x, Wr=Wr, br=br, kt=kt: torch.softmax(x[:, kt] @ Wr + br, -1).numpy().astype(np.float32))
                    say(f'F2-{name}-{tg} {"all names" if f == "all" else "fold " + str(f)}: {len(ridx)} fit epochs · {len(sel[name])} of {DP} products kept · {its} iterations · largest gradient entry {g:.2e} ({"converged" if g <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {4 * (len(keep) + 1)} coefficients · {k} nights written')
                    if f == 'all':
                        json.dump({'arm': f'F2-{name}-{tg}', 'classes': ['wake', 'light', 'deep', 'REM'], 'columns': [cols[j] for j in keep], 'W': Wr.numpy().astype(float).round(8).tolist(), 'b': br.numpy().astype(float).round(8).tolist(),
                                   'rule': 'stage = argmax over classes of (columns . W + b)', 'fit_names': a.cohorts, 'lam': a.lam, 'group_strength': name, 'products_kept': [colsP[j] for j in sel[name]], 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'converged': bool(g <= a.tol)}, open(f'{a.coef}-F2-{name}-{tg}.json', 'w'))
            if 'F7' in fams:
                Z1 = Z[:, :D1].contiguous(); mu1, sd1 = mu[:D1], sd[:D1]
                for mode in MODES:
                    for rank in RANKS:
                        loss, its, g, W, b, V, A, sg, ls = fit_lowrank(Z1, WT, sw, a.lam, rank, mode, a.starts, a.lr_tol, a.iters, a.lr_rounds, 1)
                        def pred(x, W=W, b=b, V=V, A=A, sg=sg, mode=mode): return torch.softmax(lr_logits((x[:, :D1].double() - mu1) / sd1, W, b, V, A, sg, mode), -1).numpy().astype(np.float32)
                        cfg = f'{mode}{rank}'; k = write(f'{a.out}-F7-{cfg}-{tg}', f, pred); ncoef = 4 * (D1 + 1) + (4 * rank * D1 if mode == 'own' else rank * D1 + 4 * rank)
                        say(f'F7-{cfg}-{tg} {"all names" if f == "all" else "fold " + str(f)}: {len(ridx)} fit epochs · {its} iterations (best of {a.starts} starts after one round; their losses {" ".join(f"{x:.5f}" for x in ls)}) · largest gradient entry {g:.2e} · final loss {loss:.7f} · {ncoef} coefficients · {k} nights written')
                        if f == 'all':
                            json.dump({'arm': f'F7-{cfg}-{tg}', 'classes': ['wake', 'light', 'deep', 'REM'], 'columns': cols1, 'mean': mu1.tolist(), 'sd': sd1.tolist(), 'W': W.tolist(), 'b': b.tolist(), 'V': V.tolist(), 'A': None if A is None else A.tolist(), 'signs': sg.tolist(), 'mode': mode, 'rank': rank,
                                       'rule': 'z = (columns - mean) / sd; own: logit_k = z.W_k + b_k + sum_r signs_r (z.V_kr)^2; shared: logit_k = z.W_k + b_k + sum_r A_kr (z.V_r)^2; stage = argmax', 'fit_names': a.cohorts, 'lam': a.lam, 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'start_losses': ls}, open(f'{a.coef}-F7-{cfg}-{tg}.json', 'w'))
            del Z; say(f'{tg} {"all names" if f == "all" else "fold " + str(f)} done in {time.time() - t0:.0f} s')
    open(a.report, 'w').write('\n'.join(out) + '\n')

if __name__ == '__main__': main()
