#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# p75d.py -- run record 75.5 part 2, family F4 (second pass), targets lab, dis and mix. EEG line. LOCAL ONLY.
#   The design matrix lives on the device (float32); the fits are convex, float64, with loss and gradient summed over
#   chunks of rows, so host memory does not grow with the number of epochs (lesson of 75.5s).
#   Same nights, folds, labels, teacher files and output layout as p75b.py / p75c.py. Blind names are loaded with NO label.
#   No kappa of any kind is computed here.
#   First pass:  one multinomial fit on the columns named by --first (p2: the control's 739; f2: these plus the lags and
#                differences of the twelve named columns, no selection).
#   Second pass: the same columns plus 55 columns made from the first pass's posteriors of the same night: the posterior
#                at lags -2 to +2, its means over +-5 and +-10 epochs, its means over the 20, 40 and 80 minutes before and
#                after the epoch (each side apart, the epoch itself left out), and the minutes since the last epoch the
#                first pass called deep, REM and wake (75.5, 75.5j, 75.5l).
#   Nesting:     a night's first-pass posterior always comes from a first-pass fit that did not hold that night's fold.
#                For the outer fold f, a fit night of fold g gets it from the fit without folds f and g; a night of fold f
#                from the fit without fold f. For the all-names fit, a night of fold g from the fit without g; a blind
#                night from the fit on all names. 16 first-pass fits per target (the pairs are symmetric).
import argparse, os, sys, json, time, math, itertools
import numpy as np, torch
sys.path.insert(0, '.')
import p75 as B, p75b as P
S = B.S; NB = B.NB
LAM = 1e-4; CH = 65536; WB = (40, 80, 160); NQ = 55
QN = [f'p{k:+d}.{c}' for k in (-2, -1, 0, 1, 2) for c in 'WLDR'] + [f'pm{h}.{c}' for h in (5, 10) for c in 'WLDR'] + \
     [f'before{w // 2}m.{c}' for w in WB for c in 'WLDR'] + [f'after{w // 2}m.{c}' for w in WB for c in 'WLDR'] + ['min_since.D', 'min_since.R', 'min_since.W']

def pfeat(p):
    p = p.astype(np.float64); n = len(p); i = np.arange(n); c = np.concatenate([np.zeros((1, 4)), np.cumsum(p, 0)])
    out = [p[np.clip(i + k, 0, n - 1)] for k in (-2, -1, 0, 1, 2)]   # at the ends of a night the edge epoch is repeated
    for h in (5, 10):
        lo = np.maximum(i - h, 0); hi = np.minimum(i + h + 1, n); out.append((c[hi] - c[lo]) / (hi - lo)[:, None])
    for w in WB:   # the w epochs before, the epoch itself left out; with no epoch before, the epoch's own posterior
        lo = np.maximum(i - w, 0); k = i - lo; out.append(np.where(k[:, None] > 0, (c[i] - c[lo]) / np.maximum(k, 1)[:, None], p))
    for w in WB:   # the w epochs after
        hi = np.minimum(i + w, n - 1); k = hi - i; out.append(np.where(k[:, None] > 0, (c[hi + 1] - c[i + 1]) / np.maximum(k, 1)[:, None], p))
    a = p.argmax(1); ms = []
    for cl in (2, 3, 0):   # deep, REM, wake; before the first such epoch: minutes since the start of the night; cap 120
        last = np.maximum.accumulate(np.where(a == cl, i, -1)); ms.append(np.minimum(np.where(last >= 0, i - last, i + 1) * 0.5, 120.0))
    return np.concatenate(out + [np.stack(ms, 1)], 1).astype(np.float32)

def stats(Bk, ridx, wr):
    D = Bk.shape[1]; mu = torch.zeros(D, dtype=torch.float64, device=Bk.device); e2 = torch.zeros_like(mu)
    for i in range(0, len(ridx), CH):
        x = Bk[ridx[i:i + CH]].double(); w = wr[i:i + CH]; mu += w @ x; e2 += w @ (x * x)
    sw = float(wr.sum()); mu = mu / sw; sd = torch.sqrt(torch.clamp(e2 / sw - mu ** 2, min=0.0)); sd = torch.where(sd < 1e-6, torch.ones_like(sd), sd)
    return mu, sd, sw

def fitg(Bs, ridx, WT, sw, lam, mu, sd, tol, iters, rounds, W0=None, b0=None):
    # minimises  -(WT . log_softmax(Z W + b)).sum() / sw + lam (W^2).sum()  with Z = ([Bs] - mu) / sd on rows ridx; gradient by hand, in chunks
    dev = WT.device; D = sum(b_.shape[1] for b_ in Bs)
    W = (torch.zeros((D, 4), dtype=torch.float64, device=dev) if W0 is None else W0.clone()).requires_grad_(True)
    b = (torch.zeros(4, dtype=torch.float64, device=dev) if b0 is None else b0.clone()).requires_grad_(True)
    rs = WT.sum(1, keepdim=True); last = [0.0]
    def closure():
        with torch.no_grad():
            G = torch.zeros_like(W); gb = torch.zeros_like(b); L = torch.zeros((), dtype=torch.float64, device=dev)
            for i in range(0, len(ridx), CH):
                c = ridx[i:i + CH]; Z = (torch.cat([b_[c].double() for b_ in Bs], 1) - mu) / sd
                ls = torch.log_softmax(Z @ W + b, -1); wt = WT[i:i + CH]; L -= (wt * ls).sum(); R = ls.exp() * rs[i:i + CH] - wt; G += Z.T @ R; gb += R.sum(0)
            loss = L / sw + lam * (W ** 2).sum(); W.grad = G / sw + 2.0 * lam * W; b.grad = gb / sw; last[0] = float(loss)
        return loss
    its = 0; g = float('inf')
    for rd in range(rounds):
        opt = torch.optim.LBFGS([W, b], lr=1.0, max_iter=iters, tolerance_grad=tol, tolerance_change=0.0, history_size=50, line_search_fn='strong_wolfe')
        opt.step(closure); its += opt.state_dict()['state'][0]['n_iter']; closure(); g = max(float(W.grad.abs().max()), float(b.grad.abs().max()))
        if g <= tol: break
    return W.detach(), b.detach(), last[0], its, g

def raw(W, b, mu, sd): return W / sd[:, None], b - (mu / sd) @ W   # coefficients on the unscaled columns
def excl(f, g): return frozenset([g]) if f == 'all' or g == f else frozenset([f, g])   # folds left out of the first-pass fit that serves a night of fold g under outer fold f

def selftest():
    ok = True; torch.manual_seed(3); rng = np.random.default_rng(3)
    q = pfeat(np.tile(np.array([[0.1, 0.2, 0.3, 0.4]]), (300, 1))); k = bool(q.shape == (300, NQ) and np.abs(q[:, :52].reshape(300, 13, 4) - np.array([0.1, 0.2, 0.3, 0.4])).max() < 1e-6); ok &= k; print('a constant posterior gives constant lag and mean columns, 55 columns:', k)
    p = rng.dirichlet(np.ones(4), 400); p2 = p.copy(); p2[250:] = rng.dirichlet(np.ones(4), 150); a_, b_ = pfeat(p), pfeat(p2); bef = list(range(28, 40)) + [52, 53, 54]; aft = list(range(40, 52))
    k = bool(np.array_equal(a_[:250, bef], b_[:250, bef]) and not np.array_equal(a_[200:250, aft], b_[200:250, aft])); ok &= k
    p3 = p.copy(); p3[:100] = rng.dirichlet(np.ones(4), 100); c_ = pfeat(p3); k2 = bool(np.array_equal(a_[100:, aft], c_[100:, aft]) and not np.array_equal(a_[100:140, 28:40], c_[100:140, 28:40])); ok &= k2
    print('before-columns and minutes-since ignore later epochs:', k, '· after-columns ignore earlier epochs:', k2)
    m = np.full((10, 4), 0.0); m[:, 1] = 1.0; m[3] = [0, 0, 1, 0]; m[6] = [1, 0, 0, 0]; z = pfeat(m)[:, 52:]
    k = bool(np.allclose(z[:, 0], [0.5, 1, 1.5, 0, 0.5, 1, 1.5, 2, 2.5, 3]) and np.allclose(z[:, 2], [0.5, 1, 1.5, 2, 2.5, 3, 0, 0.5, 1, 1.5]) and np.allclose(z[:, 1], 0.5 * np.arange(1, 11))); ok &= k; print('minutes since deep, REM, wake on a known night:', k)
    w = np.zeros((6, 4)); w[:, 0] = 1; w[2] = [0, 1, 0, 0]; z = pfeat(w); k = bool(abs(z[3, 28 + 1] - 1 / 3) < 1e-6 and abs(z[1, 40 + 1] - 1 / 4) < 1e-6 and z[0, 28] == 1.0); ok &= k; print('before and after means leave the epoch out:', k)
    k = all(g in excl(f, g) for f in (0, 1, 2, 3, 4, 'all') for g in range(5)) and all(f in excl(f, g) for f in range(5) for g in range(5)) and len({excl(f, g) for f in (0, 1, 2, 3, 4, 'all') for g in range(5)}) == 15; ok &= k; print('nesting: every serving fit leaves out the night\'s fold and the outer fold; 15 such fits:', k)
    X = torch.randn(4000, 12); Q = torch.randn(4000, 3); Zf = torch.cat([X, Q], 1); y = (Zf[:, :4] + 0.5 * torch.randn(4000, 4)).argmax(1); WT = torch.zeros(4000, 4, dtype=torch.float64); WT[torch.arange(4000), y] = 1.0; WT[:500] *= 0.0; WT[500:900] = 0.25
    ridx = torch.nonzero(WT.sum(1) > 0).squeeze(1); wr = torch.ones(len(ridx), dtype=torch.float64); mx, sx, sw = stats(X, ridx, wr); mq, sq, _ = stats(Q, ridx, wr); mu = torch.cat([mx, mq]); sd = torch.cat([sx, sq])
    W1, b1, l1, _, g1 = fitg([X, Q], ridx, WT[ridx], sw, 1e-4, mu, sd, 1e-8, 300, 20)
    Zs = (Zf[ridx].double() - mu) / sd; W2, b2, l2, _, _ = P.fit_linear(Zs, WT[ridx], sw, 1e-4, 1e-8, 300, 20)
    k = bool((W1 - W2).abs().max() < 1e-5 and abs(l1 - l2) < 1e-9 and g1 <= 1e-8); ok &= k; print('chunked hand-gradient fit equals the autograd fit (soft and hard rows, two blocks):', k, f'(largest coefficient difference {float((W1 - W2).abs().max()):.1e})')
    Wr, br = raw(W1, b1, mu, sd); k = bool((Zf.double() @ Wr + br - (((Zf.double() - mu) / sd) @ W1 + b1)).abs().max() < 1e-9); ok &= k; print('unscaled coefficients give the same logits:', k)
    if torch.cuda.is_available():
        d = torch.device('cuda'); Wg = fitg([X.to(d), Q.to(d)], ridx.to(d), WT[ridx].to(d), sw, 1e-4, mu.to(d), sd.to(d), 1e-8, 300, 20)[0].cpu(); k = bool((Wg - W1).abs().max() < 1e-6); ok &= k; print('device fit equals cpu fit:', k, f'({float((Wg - W1).abs().max()):.1e})')
    print('selftest', 'PASS' if ok else 'FAIL'); return ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts')
    ap.add_argument('--teacher'); ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report'); ap.add_argument('--first', default='p2', choices=('p2', 'f2')); ap.add_argument('--targets', default='lab,dis,mix')
    ap.add_argument('--device', default='cuda'); ap.add_argument('--threads', type=int, default=6); ap.add_argument('--iters', type=int, default=500); ap.add_argument('--rounds', type=int, default=40); ap.add_argument('--tol', type=float, default=1e-6)
    ap.add_argument('--every', type=int, default=1); ap.add_argument('--check', action='store_true')
    a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(1)
    if a.selftest: sys.exit(0 if selftest() else 1)
    dev = torch.device(a.device)
    if dev.type == 'cuda' and os.environ.get('TEPNA_GPU_MEM_FRACTION'): torch.cuda.set_per_process_memory_fraction(float(os.environ['TEPNA_GPU_MEM_FRACTION']))
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('p75d: a name is both fit and blind -- refusing')
    S.GROUP_SUBJECTS = True; S.PRESENCE = True; S.BLOCK_PREFIXES = ('eeg.',)
    nights = S.load(a.cache, pool, 'l72')[::a.every]; blind = S.load(a.cache, bl, 'l72', True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('p75d: a blind night carries a label -- refusing')
    names = S.names_of(a.cache, nights[0]['cohort'], 'l72')
    S.BLOCK_COLS = [[j for j, nm in enumerate(names) if nm.startswith('eeg.')]]
    if S.BLOCK_COLS[0] != list(range(NB)) or names[NB:] != ['time_of_night']: raise SystemExit('p75d: the cache columns are not 35 of block eeg followed by time_of_night')
    en = names[:NB]; idx = [en.index(x) for x in P.F2N]; iu = B.IU
    cols1 = list(names) + ['miss', 'present'] + [f'm5.{x}' for x in en] + [f'm21.{x}' for x in en] + ['hours']
    cols2 = [f'm5.{en[i]}*m5.{en[j]}' for i, j in zip(*iu)]
    colsl = [f'lag{k:+d}.{x}' for k in P.LAGS for x in P.F2N] + [f'diff_back.{x}' for x in P.F2N] + [f'diff_fwd.{x}' for x in P.F2N]
    cols = cols1 + (colsl if a.first == 'f2' else []) + cols2; D = len(cols)
    if len(cols1) != 109 or len(cols2) != 630 or len(colsl) != 72: raise SystemExit('p75d: column counts')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {m}', flush=True)
    def row(t):
        x1, x2 = B.design(t)
        if a.first == 'f2': r = np.concatenate([x1, P.extra(x1, idx)[0], x2], 1)
        else: r = np.concatenate([x1, x2], 1)
        if r.shape[1] != D or not np.isfinite(r).all(): raise SystemExit('p75d: design shape or a value that is not finite')
        return r
    N = sum(t['n'] for t in nights); X = torch.empty((N, D), dtype=torch.float32, device=dev); Q = torch.zeros((N, NQ), dtype=torch.float32, device=dev)
    Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); fold = np.zeros(N, np.int8); span = []; r = 0; noteach = 0
    for t in nights:
        n = t['n']; X[r:r + n] = torch.from_numpy(row(t)).to(dev); Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    say(f'{len(nights)} fit nights · {N} epochs · {int((Y >= 0).sum())} labelled · {noteach} nights without a usable teacher posterior · first pass {a.first}: {D} columns · second pass {D + NQ} columns · blind nights {len(blind)} (no label) · device {dev}')
    lab = torch.from_numpy(Y >= 0).to(dev); OH = torch.zeros((N, 4), device=dev); OH[lab, torch.from_numpy(Y).to(dev)[lab]] = 1.0; Tt = torch.from_numpy(T).to(dev); hast = torch.from_numpy(has).to(dev)
    TG = {'lab': OH, 'dis': Tt, 'mix': 0.5 * OH + 0.5 * Tt}; VAL = {'lab': lab.double(), 'dis': hast.double(), 'mix': (lab & hast).double()}; foldt = torch.from_numpy(fold.astype(np.int64)).to(dev)
    nfold = [S.fold_of(t['cohort'], t['id']) for t in nights]
    def note(arm, what, nfit, its, g, loss, ncoef, tail=''):
        say(f'{arm} {what}: {nfit} fit epochs · {its} iterations · largest gradient entry {g:.2e} ({"converged" if g <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {ncoef} coefficients{tail}'); return g <= a.tol
    def rows_w(tg, E):
        w = VAL[tg].clone()
        for e in E: w = w * (foldt != e).double()
        ridx = torch.nonzero(w > 0).squeeze(1); return ridx, w[ridx], (w[ridx, None] * TG[tg][ridx].double())
    def post1(Wr, br, x): return torch.softmax(x.double() @ Wr + br, -1)
    allok = True; first_tg = a.targets.split(',')[0]
    for tg in a.targets.split(','):
        t0 = time.time(); arm = f'F4-{tg}'; M = {}; PO = {}
        order = [frozenset()] + [frozenset([f]) for f in range(5)] + [frozenset(c) for c in itertools.combinations(range(5), 2)]
        for E in order:
            ridx, wr, WT = rows_w(tg, E); mu, sd, sw = stats(X, ridx, wr); warm = M.get(frozenset([min(E)])) if len(E) == 2 else M.get(frozenset())
            W, b, loss, its, g = fitg([X], ridx, WT, sw, LAM, mu, sd, a.tol, a.iters, a.rounds, *((warm[2], warm[3]) if warm else (None, None)))
            allok &= note(arm, f'first pass without folds {sorted(E) if E else "none"}', len(ridx), its, g, loss, 4 * (D + 1)); Wr, br = raw(W, b, mu, sd); M[E] = (Wr, br, W, b)
            if a.check and tg == first_tg and not E:
                sub = ridx[::16].cpu(); Xc = X[sub.to(dev)].cpu(); rc = torch.arange(len(sub)); Wc, bc, lc, _, _ = fitg([Xc], rc, WT[::16].cpu(), float(wr[::16].sum()), LAM, mu.cpu(), sd.cpu(), a.tol, a.iters, a.rounds)
                Wd, bd, ld, _, _ = fitg([X], ridx[::16], WT[::16], float(wr[::16].sum()), LAM, mu, sd, a.tol, a.iters, a.rounds); Zc = (Xc.double() - mu.cpu()) / sd.cpu()
                agree = float(((Zc @ Wc + bc).argmax(1) == (Zc @ Wd.cpu() + bd.cpu()).argmax(1)).float().mean()); say(f'device check, first pass of {arm} on every 16th fit epoch: same stage on {agree:.5f} of {len(sub)} epochs · loss device {ld:.9f}, cpu {lc:.9f} · largest coefficient difference {float((Wd.cpu() - Wc).abs().max()):.2e}')
                if agree < 0.999: raise SystemExit('p75d: device check below 0.999 -- stopping')
                del Xc, Zc
            if E:
                po = torch.zeros((N, 4), dtype=torch.float32, device=dev); m = torch.zeros(N, dtype=torch.bool, device=dev)
                for e in E: m |= foldt == e
                ii = torch.nonzero(m).squeeze(1)
                with torch.no_grad():
                    for i in range(0, len(ii), CH): po[ii[i:i + CH]] = post1(Wr, br, X[ii[i:i + CH]]).float()
                PO[E] = po
        say(f'{arm}: 16 first-pass fits done in {time.time() - t0:.0f} s')
        for f in (0, 1, 2, 3, 4, 'all'):
            t1 = time.time()
            for (r0, r1), g_ in zip(span, nfold):
                E = excl(f, g_)
                if g_ not in E or (f != 'all' and f not in E): raise SystemExit('p75d: nesting broken')
                Q[r0:r1] = torch.from_numpy(pfeat(PO[E][r0:r1].cpu().numpy())).to(dev)
            if not bool(torch.isfinite(Q).all()): raise SystemExit('p75d: a posterior column is not finite')
            E0 = frozenset() if f == 'all' else frozenset([f]); ridx, wr, WT = rows_w(tg, E0); mx, sx, sw = stats(X, ridx, wr); mq, sq, _ = stats(Q, ridx, wr); mu = torch.cat([mx, mq]); sd = torch.cat([sx, sq])
            W0 = torch.cat([M[E0][2], torch.zeros((NQ, 4), dtype=torch.float64, device=dev)]); W, b, loss, its, g = fitg([X, Q], ridx, WT, sw, LAM, mu, sd, a.tol, a.iters, a.rounds, W0, M[E0][3])
            Wr, br = raw(W, b, mu, sd); od = f'{a.out}-{arm}'; os.makedirs(od, exist_ok=True); k = 0
            with torch.no_grad():
                if f == 'all':
                    W1r, b1r = M[frozenset()][0], M[frozenset()][1]
                    for t in blind:
                        x = torch.from_numpy(row(t)).to(dev); q = torch.from_numpy(pfeat(post1(W1r, b1r, x).cpu().numpy())).to(dev); p = torch.softmax(torch.cat([x, q], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)
                        if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit(f'p75d: bad posterior for a blind night of {t["cohort"]}')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
                else:
                    for t, (r0, r1), g_ in zip(nights, span, nfold):
                        if g_ != f: continue
                        p = torch.softmax(torch.cat([X[r0:r1], Q[r0:r1]], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)
                        if not np.isfinite(p).all(): raise SystemExit('p75d: bad posterior for a fit night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
            allok &= note(arm, f'second pass, {"all names" if f == "all" else "fold " + str(f)}', len(ridx), its, g, loss, 4 * (D + 1) + 4 * (D + NQ + 1), f' (both passes) · {k} nights written · {time.time() - t1:.0f} s' + (f' · device peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB' if dev.type == 'cuda' else ''))
            if f == 'all':
                W1r, b1r = M[frozenset()][0].cpu(), M[frozenset()][1].cpu()
                json.dump({'arm': arm, 'classes': ['wake', 'light', 'deep', 'REM'], 'first_pass': {'columns': cols, 'W': W1r.numpy().round(8).tolist(), 'b': b1r.numpy().round(8).tolist()},
                           'second_pass': {'columns': cols + QN, 'W': Wr.cpu().numpy().round(8).tolist(), 'b': br.cpu().numpy().round(8).tolist()},
                           'rule': 'p = softmax(first-pass columns . W1 + b1) per epoch; the 55 posterior columns from p over the night; stage = argmax over classes of (second-pass columns . W2 + b2)',
                           'posterior_columns': 'lags -2..+2; means over +-5 and +-10 epochs; means over the 40, 80, 160 epochs before and after, epoch left out; minutes (cap 120) since the last epoch with first-pass argmax deep, REM, wake',
                           'lam': LAM, 'fit_names': a.cohorts, 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'converged': bool(g <= a.tol), 'coefficients': 4 * (D + 1) + 4 * (D + NQ + 1)}, open(f'{a.coef}-{arm}.json', 'w'))
        del M, PO
        if dev.type == 'cuda': torch.cuda.empty_cache()
        say(f'{arm} done in {time.time() - t0:.0f} s')
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if not allok: raise SystemExit('p75d: a fit did not converge')

if __name__ == '__main__': main()
