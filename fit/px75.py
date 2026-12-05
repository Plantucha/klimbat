#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# px75.py -- run record 75.P0, 75.P0a, 75.P0d, 75.P1: arm P1 (linear) of the stage polynomial of ONE open-only line, the oximetry
#   line or the ECG line. CPU only, float64 solver. LOCAL ONLY.
#   Columns per 30 s epoch: exactly the inputs of the line's feature net, in the net's order: the named columns of the saved
#   model (meta 'names'), the missing share, one presence flag per signal block (seqnet63.tensorise). Nothing is added (75.P0d).
#   Model: multinomial logistic regression, L2 on the standardised coefficients, L-BFGS restarted until the largest gradient
#   entry is under --tol (the solver of p75.py). Targets: lab = open labels; dis = the out-of-fold posteriors of the line's
#   feature net (--teacher). Per target: five fold fits (out-of-fold posteriors of the fit names) and one fit on all fit names
#   (coefficient file, posteriors of the blind names).
#   A fit night with every signal block absent carries no input: it gets weight 0 in every fit (as in seqnet63, run record 63.7);
#   its posterior is still written. Blind names are loaded with NO label. No kappa of any kind is computed here.
#   Rule 27: every progress line carries the host memory of this process; --probe stops after the first fold fit's first
#   round at full size and writes nothing.
import argparse, os, sys, json, time, tempfile
import numpy as np, torch
sys.path.insert(0, '.')
import seqnet63 as S

BLIND = ('challenge', 'isruc', 'shhs', 'shhs2', 'mesa', 'cfs', 'mros', 'dreamt')

def host():
    r = h = 0
    for l in open('/proc/self/status'):
        if l.startswith('VmRSS:'): r = int(l.split()[1])
        elif l.startswith('VmHWM:'): h = int(l.split()[1])
    return f'host {r / 1048576:.2f} GB (peak {h / 1048576:.2f})'

def fit(Xt, w, tgt, lam, tol, rounds, iters, note=None):
    """Weighted multinomial logistic fit. Xt: N x D float32, w: N weights (0 = row not fitted), tgt: N x 4 targets (rows sum to 1 where w > 0).
    Returns the formula on the RAW columns (Wr, br), the final loss, the iteration count, the row count and the largest gradient entry."""
    N, D = Xt.shape; sw = float(w.sum(dtype=torch.float64))
    if sw <= 0: raise SystemExit('px75: a fit has no row with weight')
    mu = torch.zeros(D, dtype=torch.float64); ex2 = torch.zeros(D, dtype=torch.float64)
    for i in range(0, N, 50000):
        xc = Xt[i:i + 50000].double(); wc = w[i:i + 50000].double(); mu += wc @ xc; ex2 += wc @ (xc * xc)
    mu = mu / sw; sd = torch.sqrt(torch.clamp(ex2 / sw - mu ** 2, min=0.0)); sd = torch.where(sd < 1e-6, torch.ones(D, dtype=torch.float64), sd)
    idx = torch.nonzero(w > 0).squeeze(1); Z = torch.empty((len(idx), D), dtype=torch.float64)
    for i in range(0, len(idx), 20000): Z[i:i + 20000] = Xt[idx[i:i + 20000]].double().sub_(mu).div_(sd)
    WT = (w[idx, None] * tgt[idx]).double()
    if note: note(f'standardised {len(idx)} rows by {D} columns')
    W = torch.zeros((D, 4), dtype=torch.float64, requires_grad=True); b = torch.zeros(4, dtype=torch.float64, requires_grad=True)
    last = [0.0]; its = 0; g = float('inf')
    def closure():
        opt.zero_grad()
        loss = -(WT * torch.log_softmax(Z @ W + b, -1)).sum() / sw + lam * (W ** 2).sum()
        loss.backward(); last[0] = loss.item(); return loss
    for rd in range(rounds):
        opt = torch.optim.LBFGS([W, b], lr=1.0, max_iter=iters, tolerance_grad=tol, tolerance_change=0.0, history_size=50, line_search_fn='strong_wolfe')
        opt.step(closure); its += opt.state_dict()['state'][0]['n_iter']; closure(); g = max(float(W.grad.abs().max()), float(b.grad.abs().max()))
        if note: note(f'round {rd + 1}: {its} iterations so far, largest gradient entry {g:.2e}, loss {last[0]:.7f}')
        if g <= tol: break
    Wr = (W.detach() / sd[:, None]).float(); br = (b.detach() - (mu / sd) @ W.detach()).float(); del Z, WT
    return Wr, br, last[0], its, int(len(idx)), g

def post(x, Wr, br): return torch.softmax(x @ Wr + br, -1).numpy().astype(np.float32)

def configure(model, cache, feat, pool, bl):
    """Sets seqnet63 so that tensorise() gives the inputs of the saved line model. Returns the column names of those inputs."""
    m = torch.load(model, map_location='cpu', weights_only=False)['meta']
    if m.get('features', feat) != feat: raise SystemExit(f"px75: the model was fitted on features {m.get('features')}, not {feat}")
    if sorted(m['cohorts'].split(',')) != sorted(pool): raise SystemExit('px75: the fit names are not the fit names of the saved line model -- refusing')
    ref = S.names_of(cache, pool[0], feat)
    for c in list(pool) + list(bl):
        if S.names_of(cache, c, feat) != ref: raise SystemExit(f'px75: the cache columns of {c} differ from those of {pool[0]} -- refusing')
    S.KEEP = [ref.index(x) for x in m['names']]; S.PRESENCE = m['presence']; S.BLOCK_PREFIXES = tuple(m['block_prefixes']); S.BLOCK_COLS = m['block_cols']; S.RENORM = None; S.GROUP_SUBJECTS = True
    if not (S.PRESENCE and S.BLOCK_COLS): raise SystemExit('px75: the saved line model has no presence flags; this tool expects them')
    return list(m['names']) + ['miss'] + [f'present.{p}' for p in m['block_prefixes']]

def absent(x, nb): return bool(x[0, -nb:].sum() == 0)   # every signal block of the night is absent (the flags are constant over a night)

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--line'); ap.add_argument('--model'); ap.add_argument('--features'); ap.add_argument('--expect-inputs', type=int)
    ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts'); ap.add_argument('--teacher'); ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report')
    ap.add_argument('--check-line', default=None)   # the line's stored blind folder: every night in it must get a posterior here
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--iters', type=int, default=300); ap.add_argument('--lam', type=float, default=1e-4)
    ap.add_argument('--tol', type=float, default=1e-6); ap.add_argument('--rounds', type=int, default=40)
    ap.add_argument('--every', type=int, default=1)   # dry run only: every k-th night
    ap.add_argument('--probe', action='store_true'); ap.add_argument('--allow-test-names', action='store_true')   # the second flag is for the self-test's made-up cache only
    a = ap.parse_args(argv)
    if a.selftest: return selftest()
    torch.set_num_threads(a.threads); torch.manual_seed(1)
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('px75: a name is both fit and blind -- refusing')
    for c in pool:
        if c.split('.')[0] in BLIND or c.startswith('isruc') or c.startswith('stages'): raise SystemExit(f'px75: fit name {c} is a blind name -- refusing')
    if not a.allow_test_names:
        for c in bl:
            if c not in BLIND: raise SystemExit(f'px75: blind name {c} is not in the list of blind names -- refusing')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {a.line}: {m} · {host()}', flush=True)
    cols = configure(a.model, a.cache, a.features, pool, bl); D = len(cols); nb = len(S.BLOCK_PREFIXES)
    if D != a.expect_inputs: raise SystemExit(f'px75: the line has {D} inputs, {a.expect_inputs} expected (75.P0a)')
    nights = S.load(a.cache, pool, a.features)[::a.every]; blind = S.load(a.cache, bl, a.features, True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('px75: a blind night carries a label -- refusing')
    N = sum(t['n'] for t in nights)
    X = np.zeros((N, D), np.float32); Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); use = np.ones(N, bool); fold = np.zeros(N, np.int8)
    span = []; r = 0; noteach = 0; nabs = 0
    for t in nights:
        x = S.tensorise(t); n = t['n']
        if x.shape != (n, D) or not np.isfinite(x).all(): raise SystemExit('px75: a fit night does not have the expected inputs')
        X[r:r + n] = x; Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        if absent(x, nb): use[r:r + n] = False; nabs += 1
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all() and (q.sum(1) > 0).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        span.append((r, r + n)); r += n
    if Y.max() > 3: raise SystemExit('px75: a label above 3')
    say(f'{len(nights)} fit nights of {len(pool)} names · {N} epochs · {int((Y >= 0).sum())} labelled · {nabs} nights with every signal block absent (weight 0) · {noteach} nights without a usable teacher posterior · {D} columns · blind nights {len(blind)} (no label)')
    say('columns by ending: ' + ', '.join(f'{k} {v}' for k, v in sorted({e: sum(1 for c in cols if (c.split("@")[-1] if "@" in c else "plain") == e) for e in {(c.split("@")[-1] if "@" in c else "plain") for c in cols}}.items())[:40]))
    Xt = torch.from_numpy(X); lab = torch.from_numpy((Y >= 0) & use); OH = torch.zeros((N, 4)); OH[torch.from_numpy(Y >= 0), torch.from_numpy(Y)[torch.from_numpy(Y >= 0)]] = 1.0
    TG = {'lab': OH, 'dis': torch.from_numpy(T)}; VAL = {'lab': lab.float(), 'dis': torch.from_numpy(has & use).float()}
    foldt = torch.from_numpy(fold.astype(np.int64)); GR = []
    if a.probe:
        Wr, br, loss, it, rows, g = fit(Xt, VAL['lab'] * (foldt != 0).float(), TG['lab'], a.lam, a.tol, 1, 20, say)
        say(f'probe: one round of 20 iterations at full size on fold 0, {rows} rows; nothing is written'); return 0
    for tg in ('lab', 'dis'):
        od = f'{a.out}-P1-{tg}'; os.makedirs(od, exist_ok=True); t0 = time.time()
        if os.listdir(od): raise SystemExit(f'px75: the output folder {od} is not empty -- refusing')
        for f in range(5):
            w = VAL[tg] * (foldt != f).float(); Wr, br, loss, it, rows, g = fit(Xt, w, TG[tg], a.lam, a.tol, a.rounds, a.iters, say); GR.append(g); k = 0
            with torch.no_grad():
                for t, (r0, r1) in zip(nights, span):
                    if S.fold_of(t['cohort'], t['id']) != f: continue
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), post(Xt[r0:r1], Wr, br)); k += 1
            say(f'P1-{tg} fold {f}: {rows} fit epochs · {it} iterations · largest gradient entry {g:.2e} ({"converged" if g <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {k} nights written out-of-fold')
        nfit = len(os.listdir(od))
        if nfit != len(nights): raise SystemExit(f'px75: {nfit} out-of-fold files for {len(nights)} fit nights')
        Wr, br, loss, it, rows, g = fit(Xt, VAL[tg], TG[tg], a.lam, a.tol, a.rounds, a.iters, say); GR.append(g); k = 0; per = {}
        with torch.no_grad():
            for t in blind:
                x = S.tensorise(t)
                if x.shape != (t['n'], D): raise SystemExit('px75: a blind night does not have the expected inputs')
                p = post(torch.from_numpy(x), Wr, br)
                if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('px75: a bad posterior on a blind night')
                np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1; per[t['cohort']] = per.get(t['cohort'], 0) + 1
        json.dump({'arm': f'{a.line}-P1-{tg}', 'classes': ['wake', 'light', 'deep', 'REM'], 'columns': cols, 'W': Wr.numpy().astype(float).round(8).tolist(), 'b': br.numpy().astype(float).round(8).tolist(),
                   'rule': 'stage = argmax over classes of (columns . W + b); columns = the inputs of the line model named in "model", as seqnet63.tensorise gives them (NaN to 0, clipped to -8..8, missing share, presence flags)',
                   'model': os.path.basename(a.model), 'fit_names': a.cohorts, 'lam': a.lam, 'iterations': it, 'final_loss': loss, 'largest_gradient_entry': g, 'tolerance': a.tol, 'converged': bool(g <= a.tol)}, open(f'{a.coef}-P1-{tg}.json', 'w'))
        say(f'P1-{tg} all names: {rows} fit epochs · {it} iterations · largest gradient entry {g:.2e} ({"converged" if g <= a.tol else "NOT converged"}) · final loss {loss:.7f} · {4 * (D + 1)} coefficients · {k} blind nights written (' + ', '.join(f'{c} {v}' for c, v in sorted(per.items())) + f') · {len(os.listdir(od))} files · {time.time() - t0:.0f} s')
        if a.check_line and a.every == 1:
            want = {f for f in os.listdir(a.check_line) if f.endswith('.npy') and f.split('~')[0] in bl}; got = set(os.listdir(od)); miss = len(want - got)
            say(f'P1-{tg} against the line folder {os.path.basename(a.check_line)}: {len(want)} blind nights there, {miss} of them without a posterior here, {len({f for f in got if f.split("~")[0] in bl} - want)} here and not there')
            if miss: raise SystemExit('px75: a blind night of the line has no posterior of the polynomial')
    say(f'convergence: {sum(1 for g in GR if g <= a.tol)} of {len(GR)} fits under the tolerance {a.tol:g}; largest gradient entry over all fits {max(GR):.2e}')
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if any(g > a.tol for g in GR): raise SystemExit('px75: a fit did not reach the tolerance')
    return 0

def selftest():
    import re
    ok = {}; torch.manual_seed(3); rng = np.random.default_rng(3); torch.set_num_threads(4)
    N, D = 30000, 5; scale = np.array([1.0, 20.0, 0.05, 3.0, 1.0]); off = np.array([0.0, 100.0, -2.0, 0.5, 7.0])
    Zs = rng.normal(size=(N, D)); X = (Zs * scale + off).astype(np.float32); Wt = rng.normal(size=(D, 4)) * 1.5; bt = np.array([0.3, 0.6, -0.4, -0.2])
    lg = Zs @ Wt + bt; Pt = np.exp(lg - lg.max(1, keepdims=True)); Pt /= Pt.sum(1, keepdims=True); y = np.array([rng.choice(4, p=p) for p in Pt])
    OH = torch.zeros((N, 4)); OH[torch.arange(N), torch.from_numpy(y)] = 1.0; Xt = torch.from_numpy(X); w1 = torch.ones(N)
    Wr, br, loss, it, rows, g = fit(Xt, w1, OH, 1e-7, 1e-6, 40, 300); P = post(Xt, Wr, br)
    ok['planted formula, hard labels: gradient under tolerance'] = g <= 1e-6
    ok['planted formula, hard labels: posterior on average within 0.01 of the truth, nowhere more than 0.15'] = float(np.abs(P - Pt).mean()) < 0.01 and float(np.abs(P - Pt).max()) < 0.15
    ok['planted formula, hard labels: same stage on 97 % of epochs'] = float((P.argmax(1) == Pt.argmax(1)).mean()) > 0.97
    Ws, bs, *_ = fit(Xt, w1, torch.from_numpy(Pt.astype(np.float32)), 1e-9, 1e-7, 40, 300); Ps = post(Xt, Ws, bs)
    ok['planted formula, soft targets: posterior within 0.01 of the truth'] = float(np.abs(Ps - Pt).max()) < 0.01
    w0 = torch.ones(N); w0[::3] = 0.0; Xg = Xt.clone(); Xg[::3] = 1e6; keep = w0 > 0
    Wa, ba, *_ = fit(Xg, w0, OH, 1e-4, 1e-8, 40, 300); Wb, bb, *_ = fit(Xt[keep], torch.ones(int(keep.sum())), OH[keep], 1e-4, 1e-8, 40, 300)
    ok['rows with weight 0 do not move the fit'] = float((Wa - Wb).abs().max()) < 1e-4 and float((ba - bb).abs().max()) < 1e-4
    Xc = torch.cat([Xt, torch.ones(N, 1)], 1); Wc, bc, *_ = fit(Xc, w1, OH, 1e-4, 1e-6, 40, 300)
    ok['a constant column gives finite coefficients'] = bool(torch.isfinite(Wc).all() and torch.isfinite(bc).all())
    ok['host line has the form of rule 27'] = re.search(r'host [0-9.]* GB', host()) is not None
    ok['absent(): all flags 0 is absent, one flag 1 is not'] = absent(np.array([[1.0, 0.2, 0.0, 0.0]]), 2) and not absent(np.array([[1.0, 0.2, 0.0, 1.0]]), 2)
    try: fit(Xt, torch.zeros(N), OH, 1e-4, 1e-6, 1, 5); ok['a fit with no weight is refused'] = False
    except SystemExit: ok['a fit with no weight is refused'] = True
    # end to end on a made-up cache: 2 fit names, 1 blind name, 3 named columns in 2 blocks + time
    with tempfile.TemporaryDirectory() as Tm:
        names = ['spo2.a', 'spo2.b', 'pulse.a', 'junk.z', 'time_of_night']; kept = ['spo2.a', 'spo2.b', 'pulse.a', 'time_of_night']; nfit = 0
        def night(c, i, n=300, gone=False):
            Xn = rng.normal(size=(n, 5)).astype(np.float32); yl = rng.choice(4, size=n, p=[0.2, 0.5, 0.15, 0.15]); Xn[:, 0] += yl; Xn[:, 2] -= yl
            if gone: Xn[:, :3] = np.nan
            os.makedirs(os.path.join(Tm, 'c', c), exist_ok=True); b = os.path.join(Tm, 'c', c, f'{c}-{i:03d}.tagx')
            json.dump({'id': f'{c}-{i:03d}', 'k': 5, 'n': n, 'labels': yl.tolist(), 'names': names}, open(b + '.json', 'w')); Xn.tofile(b + '.f32')
        for c in ('aa', 'bb'):
            for i in range(12): night(c, i, gone=(c == 'bb' and i == 0)); nfit += 1
        for i in range(4): night('zz', i)
        os.makedirs(os.path.join(Tm, 'teach'));
        for c in ('aa', 'bb'):
            for i in range(11): q = rng.random((300, 4)).astype(np.float32) + 0.1; np.save(os.path.join(Tm, 'teach', f'{c}~{c}-{i:03d}.npy'), q)
        mp = os.path.join(Tm, 'm.pt'); torch.save({'meta': {'names': kept, 'block_prefixes': ['spo2.', 'pulse.'], 'block_cols': [[0, 1], [2]], 'presence': True, 'cohorts': 'bb,aa', 'features': 'tagx'}}, mp)
        base = ['--line', 'T', '--model', mp, '--features', 'tagx', '--expect-inputs', '7', '--cache', os.path.join(Tm, 'c'), '--teacher', os.path.join(Tm, 'teach'), '--out', os.path.join(Tm, 'proba'), '--coef', os.path.join(Tm, 'coef'), '--report', os.path.join(Tm, 'rep.txt'), '--threads', '2', '--allow-test-names']
        try: main(base + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); e2e = True
        except SystemExit as e: print('end to end stopped:', e); e2e = False
        ok['end to end: the run ends'] = e2e
        if e2e:
            for tg in ('lab', 'dis'):
                fs = os.listdir(os.path.join(Tm, f'proba-P1-{tg}')); ok[f'end to end {tg}: one file per fit night and per blind night'] = len(fs) == nfit + 4 and len(set(fs)) == len(fs)
                o = json.load(open(os.path.join(Tm, f'coef-P1-{tg}.json'))); ok[f'end to end {tg}: coefficient file has 7 columns, the junk column is not among them'] = o['columns'] == kept + ['miss', 'present.spo2.', 'present.pulse.'] and np.array(o['W']).shape == (7, 4) and o['converged']
                p = np.load(os.path.join(Tm, f'proba-P1-{tg}', 'aa~aa-003.npy')); ok[f'end to end {tg}: a posterior is n x 4 and sums to 1'] = p.shape == (300, 4) and bool(np.allclose(p.sum(1), 1, atol=1e-5))
            rep = open(os.path.join(Tm, 'rep.txt')).read(); ok['end to end: the night with no signal is counted as absent'] = '1 nights with every signal block absent' in rep; ok['end to end: one night per name has no teacher'] = '2 nights without a usable teacher' in rep
            # a label fit must find the planted relation: column spo2.a rises with the stage number
            o = json.load(open(os.path.join(Tm, 'coef-P1-lab.json'))); Wl = np.array(o['W']); ok['end to end lab: the planted column orders the stages'] = bool(Wl[0, 0] < Wl[0, 1] < Wl[0, 2] < Wl[0, 3])
        for bad, why in ((['--cohorts', 'aa,bb', '--blind-cohorts', 'bb'], 'a name both fit and blind'), (['--cohorts', 'aa,challenge', '--blind-cohorts', 'zz'], 'a blind name as fit name'), (['--cohorts', 'aa', '--blind-cohorts', 'zz'], 'a fit list that is not the model list')):
            try: main(base + bad); ok[f'refused: {why}'] = False
            except SystemExit: ok[f'refused: {why}'] = True
        try: main([x for x in base if x != '--allow-test-names'] + ['--cohorts', 'aa,bb', '--blind-cohorts', 'zz']); ok['refused: a blind name outside the list'] = False
        except SystemExit: ok['refused: a blind name outside the list'] = True
    for k, v in ok.items(): print(f'{k}: {bool(v)}')
    print('selftest PASS' if all(ok.values()) else 'selftest FAIL'); return 0 if all(ok.values()) else 1

if __name__ == '__main__': sys.exit(main())
