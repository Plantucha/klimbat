#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# p75.py -- run record 75.5 stage A (family F1): p73.py with a solver that runs to a gradient tolerance, in float64. CPU only. LOCAL ONLY.
#   Same columns, same targets, same penalty, same folds as p73.py. The objective is strictly convex (L2 on every standardised
#   coefficient), so the minimum is unique: a converged fit is THE fit of that arm. Known answer: the P1-lab coefficients of 73
#   (which did converge) must be reproduced.
#   columns per 30 s epoch: the 38 inputs of the feature net (seqnet72.tensorise) + the centred 5-epoch and 21-epoch means
#   of the 35 block columns + hours since the start (capped at 10) = 109.  P1 = linear in the 109.  P2 = P1 + the 630
#   products of two 5-epoch means.  Multinomial logistic regression, L2 on the standardised coefficients, L-BFGS to
#   convergence.  Targets: lab = open labels, dis = the out-of-fold posteriors of proba-v72-L.
#   Per arm: five fold fits (out-of-fold posteriors of the fit names) + one fit on all fit names (coefficient file,
#   posteriors of the blind names).  Blind names are loaded with NO label.  No kappa of any kind is computed here.
import argparse, os, sys, json, time
import numpy as np, torch
sys.path.insert(0, '.')
import seqnet72 as S

NB = 35; IU = np.triu_indices(NB)
def design(t):
    A = S.tensorise(t)
    if A.shape[1] != NB + 3: raise SystemExit(f"p75: night {t['id']} has {A.shape[1]} inputs, {NB + 3} expected")   # 73.2b: 35 block columns, time_of_night, miss, present
    Z = A[:, :NB].astype(np.float64); n = len(Z); c = np.concatenate([np.zeros((1, NB)), np.cumsum(Z, 0)]); i = np.arange(n)
    def roll(w):
        lo = np.maximum(i - w // 2, 0); hi = np.minimum(i + w // 2 + 1, n); return (c[hi] - c[lo]) / (hi - lo)[:, None]
    m5, m21 = roll(5), roll(21); tt = np.minimum(i / 120.0, 10.0)[:, None]
    X1 = np.concatenate([A, m5, m21, tt], 1).astype(np.float32)
    return X1, (m5[:, IU[0]] * m5[:, IU[1]]).astype(np.float32)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', required=True); ap.add_argument('--cohorts', required=True); ap.add_argument('--blind-cohorts', required=True)
    ap.add_argument('--teacher', required=True); ap.add_argument('--out', required=True)   # --out: folder prefix; arm name is appended
    ap.add_argument('--coef', required=True); ap.add_argument('--report', required=True)
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--iters', type=int, default=300); ap.add_argument('--lam', type=float, default=1e-4)
    ap.add_argument('--every', type=int, default=1)   # dry run only: every k-th night
    ap.add_argument('--tol', type=float, default=1e-6); ap.add_argument('--rounds', type=int, default=40)   # 75.5: largest gradient entry; L-BFGS restarts of --iters each
    ap.add_argument('--ka-coef', default=None)   # the P1-lab coefficient file of 73: known answer
    a = ap.parse_args()
    torch.set_num_threads(a.threads); torch.manual_seed(1)
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('p75: a name is both fit and blind -- refusing')
    S.GROUP_SUBJECTS = True; S.PRESENCE = True; S.BLOCK_PREFIXES = ('eeg.',)
    nights = S.load(a.cache, pool, 'l72')[::a.every]; blind = S.load(a.cache, bl, 'l72', True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('p75: a blind night carries a label -- refusing')
    names = S.names_of(a.cache, nights[0]['cohort'], 'l72')
    S.BLOCK_COLS = [[j for j, nm in enumerate(names) if nm.startswith('eeg.')]]
    if S.BLOCK_COLS[0] != list(range(NB)) or names[NB:] != ['time_of_night']: raise SystemExit(f'p75: the cache columns are not 35 of block eeg followed by time_of_night: {len(names)} names')
    en = names[:NB]
    cols1 = list(names) + ['miss', 'present'] + [f'm5.{x}' for x in en] + [f'm21.{x}' for x in en] + ['hours']
    cols2 = cols1 + [f'm5.{en[i]}*m5.{en[j]}' for i, j in zip(*IU)]
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {m}', flush=True)
    N = sum(t['n'] for t in nights); D1, D2 = len(cols1), len(cols2)
    X = np.zeros((N, D2), np.float32); Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); fold = np.zeros(N, np.int8)
    span = []; r = 0; noteach = 0
    for t in nights:
        x1, x2 = design(t); n = t['n']; X[r:r + n, :D1] = x1; X[r:r + n, D1:] = x2; Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    say(f'{len(nights)} fit nights · {N} epochs · {int((Y >= 0).sum())} labelled · {noteach} nights without a usable teacher posterior · columns P1 {D1}, P2 {D2} · blind nights {len(blind)} (no label)')
    Xt = torch.from_numpy(X); OH = torch.zeros((N, 4)); lab = torch.from_numpy(Y >= 0); OH[lab, torch.from_numpy(Y)[lab]] = 1.0
    TG = {'lab': OH, 'dis': torch.from_numpy(T)}; VAL = {'lab': lab.float(), 'dis': torch.from_numpy(has).float()}
    foldt = torch.from_numpy(fold.astype(np.int64))
    def fit(D, w, tgt):
        Xd = Xt[:, :D]; sw = float(w.sum(dtype=torch.float64)); mu = torch.zeros(D, dtype=torch.float64); ex2 = torch.zeros(D, dtype=torch.float64)
        for i in range(0, N, 50000):   # audit73p round 1 #2: the sums over all epochs are taken in float64
            xc = Xd[i:i + 50000].double(); wc = w[i:i + 50000].double(); mu += wc @ xc; ex2 += wc @ (xc * xc)
        mu = mu / sw; sd = torch.sqrt(torch.clamp(ex2 / sw - mu ** 2, min=0.0)); sd = torch.where(sd < 1e-6, torch.ones(D, dtype=torch.float64), sd)
        idx = torch.nonzero(w > 0).squeeze(1); Z = torch.empty((len(idx), D), dtype=torch.float64)   # 75.5: standardised once, float64, only the rows that carry weight
        for i in range(0, len(idx), 20000): Z[i:i + 20000] = Xd[idx[i:i + 20000]].double().sub_(mu).div_(sd)   # audit75a #1: filled in chunks, no second full-size copy
        WT = (w[idx, None] * tgt[idx]).double()
        W = torch.zeros((D, 4), dtype=torch.float64, requires_grad=True); b = torch.zeros(4, dtype=torch.float64, requires_grad=True)
        last = [0.0]; its = 0; g = float('inf')
        def closure():
            opt.zero_grad()
            loss = -(WT * torch.log_softmax(Z @ W + b, -1)).sum() / sw + a.lam * (W ** 2).sum()
            loss.backward(); last[0] = loss.item(); return loss
        for rd in range(a.rounds):   # L-BFGS with a strong-Wolfe line search, restarted until the largest gradient entry is under --tol
            opt = torch.optim.LBFGS([W, b], lr=1.0, max_iter=a.iters, tolerance_grad=a.tol, tolerance_change=0.0, history_size=50, line_search_fn='strong_wolfe')
            opt.step(closure); its += opt.state_dict()['state'][0]['n_iter']; closure(); g = max(float(W.grad.abs().max()), float(b.grad.abs().max()))
            if g <= a.tol: break
        Wr = (W.detach() / sd[:, None]).float(); br = (b.detach() - (mu / sd) @ W.detach()).float(); del Z, WT   # the formula on the raw columns
        GR.append(g); return Wr, br, last[0], its, int(len(idx))
    GR = []
    def post(x, Wr, br): return torch.softmax(x @ Wr + br, -1).numpy().astype(np.float32)
    for arm, D, cols in (('P1', D1, cols1), ('P2', D2, cols2)):
        for tg in ('lab', 'dis'):
            od = f'{a.out}-{arm}-{tg}'; os.makedirs(od, exist_ok=True); t0 = time.time()
            for f in range(5):
                w = VAL[tg] * (foldt != f).float(); Wr, br, loss, it, rows = fit(D, w, TG[tg]); k = 0
                with torch.no_grad():
                    for t, (r0, r1) in zip(nights, span):
                        if S.fold_of(t['cohort'], t['id']) != f: continue
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), post(Xt[r0:r1, :D], Wr, br)); k += 1
                say(f'{arm}-{tg} fold {f}: {rows} fit epochs · {it} iterations · largest gradient entry {GR[-1]:.2e} ({"converged" if GR[-1] <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {k} nights written out-of-fold')
            Wr, br, loss, it, rows = fit(D, VAL[tg], TG[tg]); k = 0
            with torch.no_grad():
                for t in blind:
                    x1, x2 = design(t); x = torch.from_numpy(np.concatenate([x1, x2], 1)[:, :D]); p = post(x, Wr, br)
                    if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit(f"p75: bad posterior for {t['id']}")
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
            json.dump({'arm': f'{arm}-{tg}', 'classes': ['wake', 'light', 'deep', 'REM'], 'columns': cols, 'W': Wr.numpy().astype(float).round(8).tolist(), 'b': br.numpy().astype(float).round(8).tolist(),
                       'rule': 'stage = argmax over classes of (columns . W + b); columns as written in run record 73.2', 'fit_names': a.cohorts, 'lam': a.lam, 'iterations': it, 'final_loss': loss, 'largest_gradient_entry': GR[-1], 'tolerance': a.tol, 'converged': bool(GR[-1] <= a.tol)},
                      open(f'{a.coef}-{arm}-{tg}.json', 'w'))
            if arm == 'P1' and tg == 'lab' and a.ka_coef and a.every == 1:   # known answer: the converged P1-lab fit of 73
                o = json.load(open(a.ka_coef))
                if o['columns'] != cols: raise SystemExit('p75: the columns of the known-answer file differ -- refusing')
                Wo = torch.tensor(o['W'], dtype=torch.float32); bo = torch.tensor(o['b'], dtype=torch.float32); same = tot = 0; worst = 0.0
                with torch.no_grad():
                    for r0, r1 in span:
                        pn = post(Xt[r0:r1, :D], Wr, br); po = post(Xt[r0:r1, :D], Wo, bo); same += int((pn.argmax(1) == po.argmax(1)).sum()); tot += r1 - r0; worst = max(worst, float(np.abs(pn - po).max()))
                say(f'known answer P1-lab against the coefficients of 73: same stage on {same} of {tot} epochs ({same / tot:.5f}) · largest posterior difference {worst:.4f} · final loss {loss:.7f} against {o["final_loss"]:.7f} of 73')
                if same / tot < 0.995 or worst > 0.05 or loss > o['final_loss'] + 1e-6: raise SystemExit('p75: the known answer FAILED (same stage under 0.995, a posterior more than 0.05 apart, or a higher loss than 73)')
                say('known answer P1-lab: PASS')
            say(f'{arm}-{tg} all names: {rows} fit epochs · {it} iterations · largest gradient entry {GR[-1]:.2e} ({"converged" if GR[-1] <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {4 * (D + 1)} coefficients · {k} blind nights written · {len(os.listdir(od))} files in {os.path.basename(od)} · {time.time() - t0:.0f} s')
    say(f'convergence: {sum(1 for g in GR if g <= a.tol)} of {len(GR)} fits under the tolerance {a.tol:g}; largest gradient entry over all fits {max(GR):.2e}')
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if any(g > a.tol for g in GR): raise SystemExit('p75: a fit did not reach the tolerance -- the control is not converged (audit75a #3)')

if __name__ == '__main__': main()
