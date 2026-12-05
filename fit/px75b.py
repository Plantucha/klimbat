#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# px75b.py -- run record 75.5k (all three lines), 75.5n (width rule), 75.P4: family F4, the second pass, for ONE open-only line
#   (oximetry or ECG), targets lab, dis and mix. Convex fits in float64 on the device given, loss and gradient summed over
#   chunks of rows (the fit of p75d.py, imported). LOCAL ONLY.
#   First pass:  the linear formula of px75.py (arm P1): the inputs of the line's feature net and nothing else.
#   Second pass: the same columns plus the 55 posterior columns of p75d.py (pfeat, imported unchanged): the first pass's
#                posterior at lags -2 to +2, its means over +-5 and +-10 epochs, its means over the 20, 40 and 80 minutes
#                before and after the epoch (each side apart, the epoch left out), and the minutes since the last epoch the
#                first pass called deep, REM and wake.
#   Nesting (p75d.excl, imported): a night's first-pass posterior always comes from a first-pass fit that did not hold that
#                night's fold. For the outer fold f, a fit night of fold g gets it from the fit without folds f and g; a night
#                of fold f from the fit without fold f. For the all-names fit, a night of fold g from the fit without g; a
#                blind night from the fit on all names. 16 first-pass fits and 6 second-pass fits per target.
#   A fit night with every signal block absent has weight 0 in every fit (px75.py); its posterior is still written.
#   Blind names are loaded with NO label. No kappa of any kind is computed here.
#   Rule 27: every progress line carries the host memory of this process; --probe runs one first-pass and one second-pass
#   fit of the first target at full size with one short round each and writes nothing.
import argparse, os, sys, json, time, itertools, tempfile
import numpy as np, torch
sys.path.insert(0, '.')
import px75 as PX, p75d as Dm
S = PX.S; LAM = 1e-4; CH = Dm.CH; NQ = Dm.NQ

def code_id():
    """One id for the code that makes a target: a convergence marker written by other code never keeps a target."""
    import hashlib
    h = hashlib.sha256(); d = os.path.dirname(os.path.abspath(__file__))
    for f in ('px75b.py', 'px75.py', 'p75d.py', 'seqnet63.py'): h.update(open(os.path.join(d, f), 'rb').read())
    return h.hexdigest()[:16]

def inputs_id(X, Y, T, has, use, fold, model, blind):
    """One id for what the fits read: the design matrix, labels, teacher targets, masks, folds, the line model file and the list of blind nights."""
    import hashlib
    h = hashlib.sha256(); xa = X.cpu().numpy()
    for i in range(0, len(xa), 65536): h.update(np.ascontiguousarray(xa[i:i + 65536]).tobytes())
    for arr in (Y, T, has, use, fold): h.update(np.ascontiguousarray(arr).tobytes())
    h.update(open(model, 'rb').read()); h.update('|'.join(f"{t['cohort']}~{t['id']}~{t['n']}" for t in blind).encode())
    return h.hexdigest()[:16]

def targets(OH, Tt, lab, hast, uset):
    """The three targets and their row weights. lab: one-hot labels on labelled rows; dis: the teacher's posterior on rows of a night with a
    teacher file; mix: half of each on rows that have both. A night with every signal block absent (uset False) has weight 0 everywhere."""
    TG = {'lab': OH, 'dis': Tt, 'mix': 0.5 * OH + 0.5 * Tt}
    VAL = {'lab': (lab & uset).double(), 'dis': (hast & uset).double(), 'mix': (lab & hast & uset).double()}
    return TG, VAL

def pfeat_ref(p):
    """The 55 posterior columns written a second time, epoch by epoch, for the self-test only (p75d.pfeat is the one the tool uses)."""
    p = np.asarray(p, np.float64); n = len(p); a = p.argmax(1); out = np.zeros((n, NQ))
    for i in range(n):
        r = [p[min(max(i + k, 0), n - 1)] for k in (-2, -1, 0, 1, 2)]                                   # lags; at the ends the edge epoch is repeated
        r += [p[max(i - h, 0):min(i + h + 1, n)].mean(0) for h in (5, 10)]                               # centred means
        r += [p[max(i - w, 0):i].mean(0) if i > 0 else p[i] for w in (40, 80, 160)]                      # the w epochs before; none before: the epoch itself
        r += [p[i + 1:min(i + w, n - 1) + 1].mean(0) if i < n - 1 else p[i] for w in (40, 80, 160)]      # the w epochs after; none after: the epoch itself
        ms = []
        for cl in (2, 3, 0):
            last = [j for j in range(i + 1) if a[j] == cl]; ms.append(min(((i - last[-1]) if last else (i + 1)) * 0.5, 120.0))
        out[i] = np.concatenate(r + [np.array(ms)])
    return out

def second(x, W1r, b1r, Wr, br):
    """Posterior of one night from the stored formula only: x is n x D (float32, on the device), W1r/b1r the first pass and
    Wr/br the second pass, both on the raw columns."""
    p1 = torch.softmax(x.double() @ W1r + b1r, -1).float(); q = torch.from_numpy(Dm.pfeat(p1.cpu().numpy())).to(x.device)   # float32, as the stored first-pass posterior of a fit night
    return torch.softmax(torch.cat([x, q], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--line'); ap.add_argument('--model'); ap.add_argument('--features'); ap.add_argument('--expect-inputs', type=int)
    ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts'); ap.add_argument('--teacher'); ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report')
    ap.add_argument('--check-line', default=None); ap.add_argument('--targets', default='lab,dis,mix'); ap.add_argument('--expect-files', type=int, default=0)
    ap.add_argument('--device', default='cpu'); ap.add_argument('--threads', type=int, default=6); ap.add_argument('--iters', type=int, default=500); ap.add_argument('--rounds', type=int, default=40); ap.add_argument('--tol', type=float, default=1e-6)
    ap.add_argument('--every', type=int, default=1); ap.add_argument('--probe', action='store_true'); ap.add_argument('--allow-test-names', action='store_true')
    ap.add_argument('--trace', default=None)   # self-test only: saves the first target's first-pass coefficients per fit and the posterior columns of one night per fold pair
    a = ap.parse_args(argv)
    if a.selftest: return selftest()
    torch.set_num_threads(a.threads); torch.manual_seed(1); dev = torch.device(a.device)
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('px75b: a name is both fit and blind -- refusing')
    for c in pool:
        if c.split('.')[0] in PX.BLIND or c.startswith('isruc') or c.startswith('stages'): raise SystemExit(f'px75b: fit name {c} is a blind name -- refusing')
    if not a.allow_test_names:
        for c in bl:
            if c not in PX.BLIND: raise SystemExit(f'px75b: blind name {c} is not in the list of blind names -- refusing')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {a.line}: {m} · {PX.host()}' + (f' · device peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB' if dev.type == 'cuda' else ''), flush=True)
    cols = PX.configure(a.model, a.cache, a.features, pool, bl); D = len(cols); nb = len(S.BLOCK_PREFIXES)
    if D != a.expect_inputs: raise SystemExit(f'px75b: the line has {D} inputs, {a.expect_inputs} expected (75.P0a)')
    nights = S.load(a.cache, pool, a.features)[::a.every]; blind = S.load(a.cache, bl, a.features, True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('px75b: a blind night carries a label -- refusing')   # cannot fire with this loader (it discards the labels at parse); kept against a change of the loader
    N = sum(t['n'] for t in nights); X = torch.empty((N, D), dtype=torch.float32, device=dev); Q = torch.zeros((N, NQ), dtype=torch.float32, device=dev)
    Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); use = np.ones(N, bool); fold = np.zeros(N, np.int8); span = []; r = 0; noteach = 0; nabs = 0
    for t in nights:
        x = S.tensorise(t); n = t['n']
        if x.shape != (n, D) or not np.isfinite(x).all(): raise SystemExit('px75b: a fit night does not have the expected inputs')
        X[r:r + n] = torch.from_numpy(x).to(dev); Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        if PX.absent(x, nb): use[r:r + n] = False; nabs += 1
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all() and (q.sum(1) > 0).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    if Y.max() > 3: raise SystemExit('px75b: a label above 3')
    say(f'{len(nights)} fit nights of {len(pool)} names · {N} epochs · {int((Y >= 0).sum())} labelled · {nabs} nights with every signal block absent (weight 0) · {noteach} nights without a usable teacher posterior · first pass {D} columns · second pass {D + NQ} columns · blind nights {len(blind)} (no label) · device {dev}')
    uset = torch.from_numpy(use).to(dev); lab = torch.from_numpy(Y >= 0).to(dev); OH = torch.zeros((N, 4), device=dev); OH[lab, torch.from_numpy(Y).to(dev)[lab]] = 1.0; Tt = torch.from_numpy(T).to(dev); hast = torch.from_numpy(has).to(dev)
    TG, VAL = targets(OH, Tt, lab, hast, uset); foldt = torch.from_numpy(fold.astype(np.int64)).to(dev)
    nfold = [S.fold_of(t['cohort'], t['id']) for t in nights]; allok = True; CID = code_id(); IID = inputs_id(X, Y, T, has, use, fold, a.model, blind)
    say(f'code id {CID} · inputs id {IID}'); TR = {'M': {}, 'Q': {}} if a.trace else None; tg0 = a.targets.split(',')[0]
    def note(arm, what, nfit, its, g, loss, ncoef, tail=''):
        say(f'{arm} {what}: {nfit} fit epochs · {its} iterations · largest gradient entry {g:.2e} ({"converged" if g <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {ncoef} coefficients{tail}'); return g <= a.tol
    def rows_w(tg, E):
        w = VAL[tg].clone()
        for e in E: w = w * (foldt != e).double()
        ridx = torch.nonzero(w > 0).squeeze(1); return ridx, w[ridx], (w[ridx, None] * TG[tg][ridx].double())
    if a.probe:
        tg = a.targets.split(',')[0]; ridx, wr, WT = rows_w(tg, frozenset([0])); mu, sd, sw = Dm.stats(X, ridx, wr); W, b, loss, its, g = Dm.fitg([X], ridx, WT, sw, LAM, mu, sd, a.tol, 20, 1)
        say(f'probe: first pass without fold 0, {len(ridx)} rows, 20 iterations'); Wr, br = Dm.raw(W, b, mu, sd)
        for (r0, r1) in span: Q[r0:r1] = torch.from_numpy(Dm.pfeat(torch.softmax(X[r0:r1].double() @ Wr + br, -1).cpu().numpy())).to(dev)
        mq, sq, _ = Dm.stats(Q, ridx, wr); Dm.fitg([X, Q], ridx, WT, sw, LAM, torch.cat([mu, mq]), torch.cat([sd, sq]), a.tol, 20, 1)
        say('probe: posterior columns of every fit night and one second-pass fit of 20 iterations at full size; nothing is written'); return 0
    for tg in a.targets.split(','):
        t0 = time.time(); arm = f'F4-{tg}'; od = f'{a.out}-{arm}'; cf = f'{a.coef}-{arm}.json'; okf = f'{a.coef}-{arm}.ok'; M = {}; PO = {}; tok = True
        have = len(os.listdir(od)) if os.path.isdir(od) else 0
        # kept only with the marker that every fit of the target converged: a target of a start that failed on convergence is never kept
        mark = open(okf).read() if os.path.exists(okf) else ''
        if a.expect_files and have == a.expect_files and os.path.exists(cf) and mark.startswith(f'code {CID} inputs {IID} '): say(f'kept: target {tg} is complete and converged from an earlier start of this same code on these same inputs'); continue
        if have or os.path.exists(cf) or mark: raise SystemExit(f'px75b: an output of {arm} exists and the target is not complete, converged and written by this same code on these same inputs -- refusing (this tool deletes nothing)')
        os.makedirs(od, exist_ok=True)
        order = [frozenset()] + [frozenset([f]) for f in range(5)] + [frozenset(c) for c in itertools.combinations(range(5), 2)]
        for E in order:
            ridx, wr, WT = rows_w(tg, E); mu, sd, sw = Dm.stats(X, ridx, wr); warm = M.get(frozenset([min(E)])) if len(E) == 2 else M.get(frozenset())
            W, b, loss, its, g = Dm.fitg([X], ridx, WT, sw, LAM, mu, sd, a.tol, a.iters, a.rounds, *((warm[2], warm[3]) if warm else (None, None)))
            tok &= note(arm, f'first pass without folds {sorted(E) if E else "none"}', len(ridx), its, g, loss, 4 * (D + 1)); Wr, br = Dm.raw(W, b, mu, sd); M[E] = (Wr, br, W, b)
            if TR is not None and tg == tg0: TR['M'][tuple(sorted(E))] = (Wr.cpu().numpy(), br.cpu().numpy())
            if E:
                po = torch.zeros((N, 4), dtype=torch.float32, device=dev); m = torch.zeros(N, dtype=torch.bool, device=dev)
                for e in E: m |= foldt == e
                ii = torch.nonzero(m).squeeze(1)
                with torch.no_grad():
                    for i in range(0, len(ii), CH): po[ii[i:i + CH]] = torch.softmax(X[ii[i:i + CH]].double() @ Wr + br, -1).float()
                PO[E] = (po, E)   # the posterior and the folds its fit left out, kept together and compared at every use
        say(f'{arm}: 16 first-pass fits done in {time.time() - t0:.0f} s')
        for f in (0, 1, 2, 3, 4, 'all'):
            t1 = time.time()
            for ni, ((r0, r1), g_) in enumerate(zip(span, nfold)):
                E = Dm.excl(f, g_)
                if g_ not in E or (f != 'all' and f not in E): raise SystemExit('px75b: nesting broken')
                po_, made = PO[E]
                if made != E: raise SystemExit('px75b: a first-pass posterior does not come from the fit that leaves out the folds asked for')
                Q[r0:r1] = torch.from_numpy(Dm.pfeat(po_[r0:r1].cpu().numpy())).to(dev)
                if TR is not None and tg == tg0 and (str(f), g_) not in TR['Q']: TR['Q'][(str(f), g_)] = (ni, Q[r0:r1].cpu().numpy().copy())   # self-test only: one night per pair of outer fold and night fold
            if not bool(torch.isfinite(Q).all()): raise SystemExit('px75b: a posterior column is not finite')
            E0 = frozenset() if f == 'all' else frozenset([f]); ridx, wr, WT = rows_w(tg, E0); mx, sx, sw = Dm.stats(X, ridx, wr); mq, sq, _ = Dm.stats(Q, ridx, wr); mu = torch.cat([mx, mq]); sd = torch.cat([sx, sq])
            W0 = torch.cat([M[E0][2], torch.zeros((NQ, 4), dtype=torch.float64, device=dev)]); W, b, loss, its, g = Dm.fitg([X, Q], ridx, WT, sw, LAM, mu, sd, a.tol, a.iters, a.rounds, W0, M[E0][3])
            Wr, br = Dm.raw(W, b, mu, sd); k = 0; per = {}
            with torch.no_grad():
                if f == 'all':
                    W1r, b1r = M[frozenset()][0], M[frozenset()][1]
                    for t in blind:
                        x = S.tensorise(t)
                        if x.shape != (t['n'], D): raise SystemExit('px75b: a blind night does not have the expected inputs')
                        p = second(torch.from_numpy(x).to(dev), W1r, b1r, Wr, br)
                        if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('px75b: a bad posterior on a blind night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1; per[t['cohort']] = per.get(t['cohort'], 0) + 1
                else:
                    for t, (r0, r1), g_ in zip(nights, span, nfold):
                        if g_ != f: continue
                        p = torch.softmax(torch.cat([X[r0:r1], Q[r0:r1]], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)
                        if not np.isfinite(p).all(): raise SystemExit('px75b: a bad posterior on a fit night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
            tok &= note(arm, f'second pass, {"all names" if f == "all" else "fold " + str(f)}', len(ridx), its, g, loss, 4 * (D + 1) + 4 * (D + NQ + 1), f' (both passes) · {k} nights written' + (' (' + ', '.join(f'{c} {v}' for c, v in sorted(per.items())) + ')' if per else '') + f' · {time.time() - t1:.0f} s')
            if f == 'all':
                c = lambda x: x.cpu().numpy().round(8).tolist()
                json.dump({'arm': f'{a.line}-{arm}', 'classes': ['wake', 'light', 'deep', 'REM'], 'model': os.path.basename(a.model), 'first_pass': {'columns': cols, 'W': c(M[frozenset()][0]), 'b': c(M[frozenset()][1])},
                           'second_pass': {'columns': cols + Dm.QN, 'W': c(Wr), 'b': c(br)},
                           'rule': 'p = softmax(first-pass columns . W1 + b1) per epoch; the 55 posterior columns from p over the night; stage = argmax over classes of (second-pass columns . W2 + b2); columns = the inputs of the line model named in "model", as seqnet63.tensorise gives them',
                           'posterior_columns': 'in this order, four classes each: p at lags -2, -1, 0, +1, +2 (at the ends of the night the edge epoch is repeated); mean of p over +-5 and over +-10 epochs (cut at the ends); mean of p over the 40, 80, 160 epochs before, the epoch left out (with no epoch before: p of the epoch itself); the same after; then three columns: minutes (cap 120) since the last epoch, the epoch included, with first-pass argmax deep, REM, wake (none yet: minutes since the start, counted from 0.5). p is rounded to float32 before these columns are made',
                           'lam': LAM, 'fit_names': a.cohorts, 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'converged': bool(g <= a.tol), 'coefficients': 4 * (D + 1) + 4 * (D + NQ + 1)}, open(cf, 'w'))
        nf = len(os.listdir(od)); say(f'{arm} done in {time.time() - t0:.0f} s · {nf} files · {"all 22 fits converged" if tok else "a fit did NOT converge: no marker written"}')
        if tok: open(okf, 'w').write(f'code {CID} inputs {IID} · {arm}: 22 fits converged, {nf} files, {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
        allok &= tok
        if TR is not None and tg == tg0: torch.save(TR, a.trace)
        if a.check_line and a.every == 1:
            want = {x for x in os.listdir(a.check_line) if x.endswith('.npy') and x.split('~')[0] in bl}; miss = len(want - set(os.listdir(od)))
            say(f'{arm} against the line folder {os.path.basename(a.check_line)}: {len(want)} blind nights there, {miss} of them without a posterior here')
            if miss: raise SystemExit('px75b: a blind night of the line has no posterior of the polynomial')
        del M, PO
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if not allok: raise SystemExit('px75b: a fit did not converge')
    return 0

def selftest():
    import re
    ok = {}; rng = np.random.default_rng(7); torch.set_num_threads(4)
    ok['the imported second-pass parts pass their own self-test (posterior columns, nesting, chunked fit)'] = bool(Dm.selftest())
    ok['host line has the form of rule 27'] = re.search(r'host [0-9.]* GB', PX.host()) is not None
    x = torch.randn(200, 5); W1 = torch.randn(5, 4, dtype=torch.float64); b1 = torch.randn(4, dtype=torch.float64); W2 = torch.randn(5 + NQ, 4, dtype=torch.float64) * 0.3; b2 = torch.randn(4, dtype=torch.float64)
    p1 = torch.softmax(x.double() @ W1 + b1, -1).float().numpy(); ref = torch.softmax(torch.cat([x.double(), torch.from_numpy(Dm.pfeat(p1)).double()], 1) @ W2 + b2, -1).numpy()
    sec = second(x, W1, b1, W2, b2); ok['second(): first pass, posterior columns, second pass, in that order'] = float(np.abs(sec - ref).max()) < 1e-6
    ok['second() is bit-equal to the same steps with a float32 first-pass posterior'] = bool(np.array_equal(sec, ref.astype(np.float32)))
    pr = rng.dirichlet(np.ones(4), 400); pr[150:190] = [0.05, 0.05, 0.85, 0.05]; pr[300:330] = [0.05, 0.05, 0.05, 0.85]
    ok['the posterior columns equal their second implementation, written in plain loops'] = float(np.abs(Dm.pfeat(pr.astype(np.float32)) - pfeat_ref(pr.astype(np.float32))).max()) < 1e-5
    refq = torch.softmax(torch.cat([x.double(), torch.from_numpy(pfeat_ref(p1))], 1) @ W2 + b2, -1).numpy()
    ok['second() equals a hand computation that uses the second implementation of the columns'] = float(np.abs(sec - refq).max()) < 1e-5
    with tempfile.TemporaryDirectory() as Tm:
        names = ['spo2.a', 'spo2.b', 'pulse.a', 'junk.z', 'time_of_night']; kept = ['spo2.a', 'spo2.b', 'pulse.a', 'time_of_night']; nfit = 0
        def night(c, i, n=400, gone=False):   # stages come in runs of 25 epochs; the inputs see the stage through heavy noise, so the neighbours carry information
            yl = np.repeat(rng.choice(4, size=n // 25, p=[0.2, 0.5, 0.15, 0.15]), 25); Xn = rng.normal(size=(n, 5)).astype(np.float32) * 2.0; Xn[:, 0] += yl; Xn[:, 2] -= yl
            yl = yl.copy(); yl[:10] = -1   # ten unscored epochs per night, so that the rows of the lab, dis and mix fits all differ
            if gone: Xn[:, :3] = np.nan
            os.makedirs(os.path.join(Tm, 'c', c), exist_ok=True); b = os.path.join(Tm, 'c', c, f'{c}-{i:03d}.tagx')
            json.dump({'id': f'{c}-{i:03d}', 'k': 5, 'n': n, 'labels': yl.tolist(), 'names': names}, open(b + '.json', 'w')); Xn.tofile(b + '.f32')
        for c in ('aa', 'bb'):
            for i in range(15): night(c, i, gone=(c == 'bb' and i == 0)); nfit += 1
        for i in range(4): night('zz', i)
        os.makedirs(os.path.join(Tm, 'teach'))
        for c in ('aa', 'bb'):
            for i in range(14): np.save(os.path.join(Tm, 'teach', f'{c}~{c}-{i:03d}.npy'), rng.random((400, 4)).astype(np.float32) + 0.1)
        mp = os.path.join(Tm, 'm.pt'); torch.save({'meta': {'names': kept, 'block_prefixes': ['spo2.', 'pulse.'], 'block_cols': [[0, 1], [2]], 'presence': True, 'cohorts': 'bb,aa', 'features': 'tagx'}}, mp)
        base = ['--line', 'T', '--model', mp, '--features', 'tagx', '--expect-inputs', '7', '--cache', os.path.join(Tm, 'c'), '--teacher', os.path.join(Tm, 'teach'), '--out', os.path.join(Tm, 'proba'), '--coef', os.path.join(Tm, 'coef'), '--report', os.path.join(Tm, 'rep.txt'), '--threads', '2', '--allow-test-names', '--expect-files', str(nfit + 4), '--trace', os.path.join(Tm, 'trace.pt')]
        try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); e2e = True
        except SystemExit as e: print('end to end stopped:', e); e2e = False
        ok['end to end: the run ends'] = e2e
        if e2e:
            rep = open(os.path.join(Tm, 'rep.txt')).read()
            for tg in ('lab', 'dis', 'mix'):
                fs = os.listdir(os.path.join(Tm, f'proba-F4-{tg}')); ok[f'end to end {tg}: one file per fit night and per blind night'] = len(fs) == nfit + 4
                o = json.load(open(os.path.join(Tm, f'coef-F4-{tg}.json'))); ok[f'end to end {tg}: coefficient file has 7 first-pass and 62 second-pass columns'] = len(o['first_pass']['columns']) == 7 and np.array(o['second_pass']['W']).shape == (7 + NQ, 4) and o['converged']
            ok['end to end: 48 first-pass and 18 second-pass fits, all converged'] = rep.count('first pass without folds') == 48 and rep.count('second pass, ') == 18 and 'NOT converged' not in rep
            ok['end to end: the night with no signal is counted as absent'] = '1 nights with every signal block absent' in rep
            l1 = float(re.search(r'F4-lab first pass without folds none: .*final loss ([0-9.]+)', rep).group(1)); l2 = float(re.search(r'F4-lab second pass, all names: .*final loss ([0-9.]+)', rep).group(1))
            ok['end to end lab: the second pass fits the planted runs better than the first pass'] = l2 < l1 - 0.05
            o = json.load(open(os.path.join(Tm, 'coef-F4-lab.json'))); t = [n for n in S.load(os.path.join(Tm, 'c'), ['zz'], 'tagx', True)][0]; xb = torch.from_numpy(S.tensorise(t))
            tw = lambda k1, k2: torch.tensor(o[k1][k2], dtype=torch.float64)
            pj = torch.softmax(xb.double() @ tw('first_pass', 'W') + tw('first_pass', 'b'), -1).float().numpy()   # no call of second() or of p75d.pfeat on this side
            pb = torch.softmax(torch.cat([xb.double(), torch.from_numpy(pfeat_ref(pj))], 1) @ tw('second_pass', 'W') + tw('second_pass', 'b'), -1).numpy()
            ok['end to end lab: a blind night is reproduced from the coefficient file by a second implementation'] = float(np.abs(pb - np.load(os.path.join(Tm, 'proba-F4-lab', f"zz~{t['id']}.npy"))).max()) < 1e-5
            # the fold masks of main: the row count each fit prints must be the labelled rows of the usable nights OUTSIDE the folds it leaves out
            nts = S.load(os.path.join(Tm, 'c'), ['aa', 'bb'], 'tagx'); fo = {(t_['cohort'], t_['id']): S.fold_of(t_['cohort'], t_['id']) for t_ in nts}
            def rows(ex): return sum(int((t_['y'] >= 0).sum()) for t_ in nts if fo[(t_['cohort'], t_['id'])] not in ex and not PX.absent(S.tensorise(t_), 2))
            got = lambda pat: int(re.search(pat + r': (\d+) fit epochs', rep).group(1))
            ok['every outer fold of the made-up cache holds a night'] = set(fo.values()) == {0, 1, 2, 3, 4}
            ok['fold masks: each second-pass fold fit has exactly the rows outside its fold'] = all(got(f'F4-lab second pass, fold {f_}') == rows({f_}) for f_ in range(5)) and got('F4-lab second pass, all names') == rows(set())
            ok['fold masks: each first-pass fit has exactly the rows outside the folds it leaves out'] = all(got(r'F4-lab first pass without folds \[' + ', '.join(map(str, e_)) + r'\]') == rows(set(e_)) for e_ in ([0], [3], [0, 1], [2, 4])) and got('F4-lab first pass without folds none') == rows(set())
            ok['fold masks: a fold fit has fewer rows than the all-names fit'] = all(rows({f_}) < rows(set()) for f_ in range(5))
            # the targets: rows of the dis and mix fits, counted apart from main (a night counts for dis with a teacher file and a signal; for mix its labelled epochs)
            hasT = lambda t_: os.path.exists(os.path.join(Tm, 'teach', f"{t_['cohort']}~{t_['id']}.npy"))
            def rows_t(ex, labelled): return sum((int((t_['y'] >= 0).sum()) if labelled else t_['n']) for t_ in nts if hasT(t_) and fo[(t_['cohort'], t_['id'])] not in ex and not PX.absent(S.tensorise(t_), 2))
            ok['targets: the dis fits have exactly the rows of the nights with a teacher file'] = got('F4-dis second pass, all names') == rows_t(set(), False) and got('F4-dis second pass, fold 1') == rows_t({1}, False)
            ok['targets: the mix fits have exactly the labelled rows of the nights with a teacher file'] = got('F4-mix second pass, all names') == rows_t(set(), True) and got('F4-mix second pass, fold 1') == rows_t({1}, True)
            ok['targets: the three row counts differ, so the lines above can tell the targets apart'] = len({rows(set()), rows_t(set(), False), rows_t(set(), True)}) == 3
            # the provenance of the posterior columns: one night per pair (outer fold, night fold), recomputed from the stored first-pass fit that the nesting rule names
            tr = torch.load(os.path.join(Tm, 'trace.pt'), weights_only=False); sm = lambda z: np.exp(z - z.max(1, keepdims=True)) / np.exp(z - z.max(1, keepdims=True)).sum(1, keepdims=True)
            right = True; power = 0
            for (fs, g_), (ni, q) in tr['Q'].items():
                f_ = fs if fs == 'all' else int(fs); want = (g_,) if f_ in ('all', g_) else tuple(sorted((f_, g_)))
                xn = S.tensorise(nts[ni]).astype(np.float64); Wn, bn = tr['M'][want]; right &= float(np.abs(pfeat_ref(sm(xn @ Wn + bn).astype(np.float32)) - q).max()) < 1e-4
                if f_ != 'all' and f_ != g_: Wl, bl_ = tr['M'][(g_,)]; power += float(np.abs(pfeat_ref(sm(xn @ Wl + bl_).astype(np.float32)) - q).max()) > 1e-3
            ok['nesting: 30 pairs traced, the columns of each night come from the fit without the outer fold and the night fold'] = len(tr['Q']) == 30 and right
            ok['nesting: the test has power (columns from the fit that leaves out the night fold only are different) on at least 15 of 20 pairs'] = power >= 15
            TGt, VALt = targets(torch.eye(4)[[0, 1, 2, 3]], torch.full((4, 4), 0.25), torch.tensor([True, True, False, True]), torch.tensor([True, False, True, True]), torch.tensor([True, True, True, False]))
            ok['targets(): mix is half label and half teacher; weights lab, dis, mix as defined; a night without signal has weight 0'] = bool(torch.equal(TGt['mix'], 0.5 * torch.eye(4) + 0.125) and VALt['lab'].tolist() == [1, 1, 0, 0] and VALt['dis'].tolist() == [1, 0, 1, 0] and VALt['mix'].tolist() == [1, 0, 0, 0] and torch.allclose(TGt['mix'].sum(1), torch.ones(4)))
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['a second start keeps the three complete targets'] = open(os.path.join(Tm, 'rep.txt')).read().count('kept: target') == 3
            except SystemExit: ok['a second start keeps the three complete targets'] = False
            mk = os.path.join(Tm, 'coef-F4-mix.ok'); ok['every target wrote its convergence marker'] = all(os.path.exists(os.path.join(Tm, f'coef-F4-{tg}.ok')) for tg in ('lab', 'dis', 'mix'))
            orig = open(mk).read(); os.remove(mk)
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['refused: a complete target without its convergence marker'] = False
            except SystemExit: ok['refused: a complete target without its convergence marker'] = True
            good = orig; ok['the marker names the code id and an inputs id'] = orig.startswith(f'code {code_id()} inputs ') and len(orig.split()[3]) == 16
            open(mk, 'w').write(orig.replace(code_id(), '0' * 16))
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['refused: a complete target whose marker was written by other code'] = False
            except SystemExit: ok['refused: a complete target whose marker was written by other code'] = True
            open(mk, 'w').write(good)
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['a marker of this same code keeps the target again'] = open(os.path.join(Tm, 'rep.txt')).read().count('kept: target') == 3
            except SystemExit: ok['a marker of this same code keeps the target again'] = False
            tf = os.path.join(Tm, 'teach', 'aa~aa-005.npy'); keepb = open(tf, 'rb').read(); np.save(tf, rng.random((400, 4)).astype(np.float32) + 0.1)
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['refused: complete targets after an input changed (one teacher file)'] = False
            except SystemExit: ok['refused: complete targets after an input changed (one teacher file)'] = True
            open(tf, 'wb').write(keepb)
            os.remove(os.path.join(Tm, 'proba-F4-dis', 'aa~aa-003.npy'))
            try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['refused: a partly written target'] = False
            except SystemExit: ok['refused: a partly written target'] = True
        for bad, why in ((['--cohorts', 'aa,bb', '--blind-cohorts', 'bb'], 'a name both fit and blind'), (['--cohorts', 'aa,challenge', '--blind-cohorts', 'zz'], 'a blind name as fit name')):
            try: main(base + bad); ok[f'refused: {why}'] = False
            except SystemExit: ok[f'refused: {why}'] = True
    for k, v in ok.items(): print(f'{k}: {bool(v)}')
    print('selftest PASS' if all(ok.values()) else 'selftest FAIL'); return 0 if all(ok.values()) else 1

if __name__ == '__main__': sys.exit(main())
