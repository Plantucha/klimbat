#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# px75d.py -- run record 91.3: family F8 = the two-pass form of 75.P4 with the low-rank form F7 (px75c.py) as its FIRST pass.
#   One line, one target, ONE rank (the pick of the fit-side read of 91.2). Second pass: linear over the line's inputs and the 55
#   posterior columns of the first pass, as px75b.py.
#   Nesting as px75b.py: the posterior columns of a night of fold g, used in the second-pass fit that leaves out fold f, come from a
#   first-pass fit that left out BOTH f and g. The fits that left out one fold or none are NOT repeated: their posteriors are the
#   stored files of px75c.py (out-of-fold for every fit night, all-names for the blind nights), accepted only when the marker of that
#   run carries the inputs id computed here. New here: the ten first-pass fits that leave out a PAIR of folds (cold starts, the same
#   seeds and settings as px75c.py), and six second-pass fits.
#   No kappa of any kind is computed here. This tool deletes nothing and refuses an output that exists. LOCAL ONLY.
import argparse, os, sys, json, time, hashlib, itertools
import numpy as np, torch
sys.path.insert(0, '.')
import px75 as PX, px75b as PB, px75c as PC, p75d as Dm
S = PX.S; LAM = 1e-4; NQ = len(Dm.QN); CH = 65536

def code_id():
    h = hashlib.sha256(); d = os.path.dirname(os.path.abspath(__file__))
    for f in ('px75d.py', 'px75c.py', 'px75b.py', 'px75.py', 'p75d.py', 'p75b.py', 'p75.py', 'seqnet63.py'): h.update(open(os.path.join(d, f), 'rb').read())
    return h.hexdigest()[:16]

PAIRS = [frozenset(c) for c in itertools.combinations(range(5), 2)]

def pick(f, g, P1, PP):
    """The first-pass posterior that serves a night of fold g under outer fold f ('all' or 0..4): the stored out-of-fold one when one fold
    is left out, the pair fit's when two are. Returns (tensor, folds left out)."""
    E = Dm.excl(f, g)
    if g not in E or (f != 'all' and f not in E): raise SystemExit('px75d: nesting broken')
    if len(E) == 1: return P1, E
    if E not in PP: raise SystemExit('px75d: no first-pass fit leaves out the two folds asked for')
    return PP[E], E

def second_blind(x, p1, Wr, br):
    """A blind night: x = prepared inputs (n x D, float32), p1 = stored all-names first-pass posterior (n x 4, float32)."""
    q = torch.from_numpy(Dm.pfeat(p1)).to(x.device); return torch.softmax(torch.cat([x, q], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)

def selftest():
    ok = True
    def line(m, v):
        nonlocal ok; ok &= bool(v); print(f'selftest {m}: {bool(v)}')
    line('ten pairs of folds, each once', len(PAIRS) == 10 and len(set(PAIRS)) == 10)
    P1 = 'stored'; PP = {E: E for E in PAIRS}; good = True
    for f in (0, 1, 2, 3, 4, 'all'):
        for g in range(5):
            src, E = pick(f, g, P1, PP)
            if f == 'all' or f == g: good &= src == 'stored' and E == frozenset([g])
            else: good &= src == frozenset([f, g]) and E == frozenset([f, g])
    line('every night gets a first-pass posterior whose fit left out its own fold and the outer fold', good)
    try: pick(0, 1, P1, {}); bad = False
    except SystemExit: bad = True
    line('a missing pair fit is refused', bad)
    rng = np.random.default_rng(5); n, D = 300, 6; x = torch.from_numpy(rng.normal(size=(n, D)).astype(np.float32)); p1 = rng.dirichlet(np.ones(4), n).astype(np.float32)
    Wr = torch.from_numpy(rng.normal(size=(D + NQ, 4))); br = torch.from_numpy(rng.normal(size=4)); got = second_blind(x, p1, Wr, br)
    z = np.concatenate([x.numpy(), Dm.pfeat(p1)], 1).astype(np.float64) @ Wr.numpy() + br.numpy(); z -= z.max(1, keepdims=True); ref = np.exp(z) / np.exp(z).sum(1, keepdims=True)
    line('the blind-night posterior equals the formula written out in numpy to 1e-6', float(np.abs(got - ref).max()) < 1e-6)
    line('the posterior columns are 55 per epoch and finite', Dm.pfeat(p1).shape == (n, NQ) and bool(np.isfinite(Dm.pfeat(p1)).all()))
    Z = torch.randn((40, 7), dtype=torch.float64); W = torch.randn((7, 4), dtype=torch.float64); b = torch.randn(4, dtype=torch.float64); V = torch.randn((4, 4, 7), dtype=torch.float64); sg = torch.tensor([1.0, -1.0, 1.0, -1.0], dtype=torch.float64)
    ref = Z @ W + b + torch.stack([sum(sg[r] * (Z @ V[k, r]) ** 2 for r in range(4)) for k in range(4)], 1)
    line('the first-pass logits (imported) equal the formula written out term by term to 1e-12', float((PC.lr_logits(Z, W, b, V, sg) - ref).abs().max()) < 1e-12)
    print('selftest PASS' if ok else 'selftest FAIL'); return 0 if ok else 1

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--line'); ap.add_argument('--model'); ap.add_argument('--features'); ap.add_argument('--expect-inputs', type=int)
    ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts'); ap.add_argument('--teacher'); ap.add_argument('--first'); ap.add_argument('--first-coef')
    ap.add_argument('--out'); ap.add_argument('--coef'); ap.add_argument('--report'); ap.add_argument('--target', default='lab'); ap.add_argument('--rank', type=int)
    ap.add_argument('--device', default='cpu'); ap.add_argument('--threads', type=int, default=6); ap.add_argument('--iters', type=int, default=300); ap.add_argument('--rounds', type=int, default=4); ap.add_argument('--starts', type=int, default=3)
    ap.add_argument('--iters2', type=int, default=500); ap.add_argument('--rounds2', type=int, default=40); ap.add_argument('--tol', type=float, default=1e-6); ap.add_argument('--every', type=int, default=1)
    a = ap.parse_args(argv)
    if a.selftest: return selftest()
    torch.set_num_threads(a.threads); torch.manual_seed(1); dev = torch.device(a.device); tg = a.target; rk = a.rank
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
    if set(pool) & set(bl): raise SystemExit('px75d: a name is both fit and blind -- refusing')
    for c in pool:
        if c.split('.')[0] in PX.BLIND or c.startswith('isruc') or c.startswith('stages'): raise SystemExit(f'px75d: fit name {c} is a blind name -- refusing')
    for c in bl:
        if c not in PX.BLIND: raise SystemExit(f'px75d: blind name {c} is not in the list of blind names -- refusing')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] {a.line}: {m} · {PX.host()}' + (f' · device peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB' if dev.type == 'cuda' else ''), flush=True)
    arm1 = f'F7o{rk}-{tg}'; d1 = f'{a.first}-{arm1}'; c1 = f'{a.first_coef}-{arm1}.json'; ok1 = f'{a.first_coef}-{arm1}.ok'
    arm = f'F8o{rk}-{tg}'; od = f'{a.out}-{arm}'; cf = f'{a.coef}-{arm}.json'; okf = f'{a.coef}-{arm}.ok'
    for p in (d1, c1, ok1):
        if not os.path.exists(p): raise SystemExit(f'px75d: the first pass of px75c is not there: {os.path.basename(p)}')
    if os.path.exists(od) or os.path.exists(cf) or os.path.exists(okf): raise SystemExit(f'px75d: an output of {arm} exists -- refusing (this tool deletes nothing)')
    cols = PX.configure(a.model, a.cache, a.features, pool, bl); D = len(cols); nb = len(S.BLOCK_PREFIXES)
    if D != a.expect_inputs: raise SystemExit(f'px75d: the line has {D} inputs, {a.expect_inputs} expected (75.P0a)')
    nights = S.load(a.cache, pool, a.features)[::a.every]; blind = S.load(a.cache, bl, a.features, True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('px75d: a blind night carries a label -- refusing')
    N = sum(t['n'] for t in nights); X = torch.empty((N, D), dtype=torch.float32, device=dev); Q = torch.zeros((N, NQ), dtype=torch.float32, device=dev); P1 = torch.zeros((N, 4), dtype=torch.float32, device=dev)
    Y = np.full(N, -1, np.int64); T = np.zeros((N, 4), np.float32); has = np.zeros(N, bool); use = np.ones(N, bool); fold = np.zeros(N, np.int8); span = []; r = 0; noteach = 0; nabs = 0
    for t in nights:
        x = S.tensorise(t); n = t['n']
        if x.shape != (n, D) or not np.isfinite(x).all(): raise SystemExit('px75d: a fit night does not have the expected inputs')
        X[r:r + n] = torch.from_numpy(x).to(dev); Y[r:r + n] = t['y']; fold[r:r + n] = S.fold_of(t['cohort'], t['id'])
        if PX.absent(x, nb): use[r:r + n] = False; nabs += 1
        p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            q = np.load(p).astype(np.float32)
            if q.shape == (n, 4) and np.isfinite(q).all() and (q.sum(1) > 0).all(): T[r:r + n] = q / q.sum(1, keepdims=True); has[r:r + n] = True
            else: noteach += 1
        else: noteach += 1
        p1 = np.load(os.path.join(d1, f"{t['cohort']}~{t['id']}.npy"))   # the stored out-of-fold first-pass posterior of this night (px75c)
        if p1.shape != (n, 4) or p1.dtype != np.float32 or not np.isfinite(p1).all(): raise SystemExit('px75d: a stored first-pass posterior of a fit night is not n x 4 float32')
        P1[r:r + n] = torch.from_numpy(p1).to(dev); span.append((r, r + n)); r += n
    if Y.max() > 3: raise SystemExit('px75d: a label above 3')
    say(f'{len(nights)} fit nights of {len(pool)} names · {N} epochs · {int((Y >= 0).sum())} labelled · {nabs} nights with every signal block absent (weight 0) · {noteach} nights without a usable teacher posterior · {D} columns · target {tg} · rank {rk} · blind nights {len(blind)} (no label) · device {dev}')
    uset = torch.from_numpy(use).to(dev); lab = torch.from_numpy(Y >= 0).to(dev); OH = torch.zeros((N, 4), device=dev); OH[lab, torch.from_numpy(Y).to(dev)[lab]] = 1.0; Tt = torch.from_numpy(T).to(dev); hast = torch.from_numpy(has).to(dev)
    TG, VAL = PB.targets(OH, Tt, lab, hast, uset); foldt = torch.from_numpy(fold.astype(np.int64)).to(dev)
    nfold = [S.fold_of(t['cohort'], t['id']) for t in nights]; CID = code_id(); IID = PB.inputs_id(X, Y, T, has, use, fold, a.model, blind); say(f'code id {CID} · inputs id {IID}')
    mark = open(ok1).read()
    if a.every == 1 and f' inputs {IID} ' not in mark: raise SystemExit('px75d: the stored first pass was not made on these inputs (its marker carries another inputs id) -- refusing')
    FP = json.load(open(c1))
    if FP.get('rank') != rk or FP.get('target') != tg or FP.get('columns') != cols: raise SystemExit('px75d: the first-pass coefficient file is not this rank, target and column list')
    # the stored all-names first pass against its own coefficient file, on the first blind night (the file rounds to 8 decimals)
    t = blind[0]; x = torch.from_numpy(S.tensorise(t)).to(dev).double(); f64 = lambda v: torch.tensor(v, dtype=torch.float64, device=dev)
    pj = torch.softmax(PC.lr_logits((x - f64(FP['mean'])) / f64(FP['spread']), f64(FP['W']), f64(FP['b']), f64(FP['V']), f64(FP['signs'])), -1).cpu().numpy(); dj = float(np.abs(pj - np.load(os.path.join(d1, f"{t['cohort']}~{t['id']}.npy"))).max())
    say(f'stored first pass: marker accepted{"" if a.every == 1 else " (NOT checked: a thinned dry run)"} · a blind night recomputed from the coefficient file differs by {dj:.1e}')
    if dj > 1e-4: raise SystemExit('px75d: the stored all-names posterior is not the one of the coefficient file')
    def rows_w(E):
        w = VAL[tg].clone()
        for e in E: w = w * (foldt != e).double()
        ridx = torch.nonzero(w > 0).squeeze(1); return ridx, w[ridx], (w[ridx, None] * TG[tg][ridx].double())
    os.makedirs(od); t0 = time.time(); PP = {}; gmax = 0.0
    for E in PAIRS:
        t1 = time.time(); ridx, wr, WT = rows_w(E); mu, sd, sw = Dm.stats(X, ridx, wr)
        if not bool((sd > 0).all()): raise SystemExit('px75d: a column has no spread on the fit rows')
        Z = (X[ridx].double() - mu) / sd; loss, its, g, W, b, V, sg, ls = PC.fit_lowrank(Z, WT, sw, LAM, rk, a.starts, a.tol, a.iters, a.rounds, 1); del Z; gmax = max(gmax, g)
        po = torch.zeros((N, 4), dtype=torch.float32, device=dev); m = torch.zeros(N, dtype=torch.bool, device=dev)
        for e in E: m |= foldt == e
        ii = torch.nonzero(m).squeeze(1)
        with torch.no_grad():
            for i in range(0, len(ii), CH): po[ii[i:i + CH]] = torch.softmax(PC.lr_logits((X[ii[i:i + CH]].double() - mu) / sd, W, b, V, sg), -1).float()
        PP[E] = po; del W, b, V
        say(f'{arm} first pass without folds {sorted(E)}: {len(ridx)} fit epochs · {its} iterations · largest gradient entry {g:.2e} · final loss {loss:.7f} · start losses ' + ' '.join(f'{x:.5f}' for x in ls) + f' · {time.time() - t1:.0f} s')
    say(f'{arm}: ten pair fits done in {time.time() - t0:.0f} s'); tok = True; n1 = 4 * (D + 1) + 4 * rk * D
    for f in (0, 1, 2, 3, 4, 'all'):
        t1 = time.time()
        for (r0, r1), g_ in zip(span, nfold):
            src, E = pick(f, g_, P1, PP); Q[r0:r1] = torch.from_numpy(Dm.pfeat(src[r0:r1].cpu().numpy())).to(dev)
        if not bool(torch.isfinite(Q).all()): raise SystemExit('px75d: a posterior column is not finite')
        E0 = frozenset() if f == 'all' else frozenset([f]); ridx, wr, WT = rows_w(E0); mx, sx, sw = Dm.stats(X, ridx, wr); mq, sq, _ = Dm.stats(Q, ridx, wr); mu = torch.cat([mx, mq]); sd = torch.cat([sx, sq])
        W, b, loss, its, g = Dm.fitg([X, Q], ridx, WT, sw, LAM, mu, sd, a.tol, a.iters2, a.rounds2); Wr, br = Dm.raw(W, b, mu, sd); k = 0; per = {}
        with torch.no_grad():
            if f == 'all':
                for t in blind:
                    x = S.tensorise(t); p1 = np.load(os.path.join(d1, f"{t['cohort']}~{t['id']}.npy"))
                    if x.shape != (t['n'], D) or p1.shape != (t['n'], 4) or p1.dtype != np.float32: raise SystemExit('px75d: a blind night does not have the expected inputs or first pass')
                    p = second_blind(torch.from_numpy(x).to(dev), p1, Wr, br)
                    if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('px75d: a bad posterior on a blind night')
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1; per[t['cohort']] = per.get(t['cohort'], 0) + 1
            else:
                for t, (r0, r1), g_ in zip(nights, span, nfold):
                    if g_ != f: continue
                    p = torch.softmax(torch.cat([X[r0:r1], Q[r0:r1]], 1).double() @ Wr + br, -1).cpu().numpy().astype(np.float32)
                    if not np.isfinite(p).all(): raise SystemExit('px75d: a bad posterior on a fit night')
                    np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1
        conv = g <= a.tol; tok &= conv
        say(f'{arm} second pass, {"all names" if f == "all" else "fold " + str(f)}: {len(ridx)} fit epochs · {its} iterations · largest gradient entry {g:.2e} ({"converged" if conv else "NOT converged"}) · final loss {loss:.7f} · {n1 + 4 * (D + NQ + 1)} coefficients (both passes) · {k} nights written' + (' (' + ', '.join(f'{c} {v}' for c, v in sorted(per.items())) + ')' if per else '') + f' · {time.time() - t1:.0f} s')
        if f == 'all':
            c = lambda v: v.cpu().numpy().round(8).tolist()
            json.dump({'arm': f'{a.line}-{arm}', 'classes': ['wake', 'light', 'deep', 'REM'], 'model': os.path.basename(a.model), 'first_pass': FP, 'second_pass': {'columns': cols + Dm.QN, 'W': c(Wr), 'b': c(br)},
                       'rule': 'first pass: the low-rank form of first_pass.rule gives p per epoch; the 55 posterior columns from p (rounded to 32-bit) over the night; stage = argmax over classes of (second-pass columns . W + b)',
                       'lam': LAM, 'fit_names': a.cohorts, 'target': tg, 'rank': rk, 'iterations': its, 'final_loss': loss, 'largest_gradient_entry': g, 'converged': bool(conv), 'coefficients': n1 + 4 * (D + NQ + 1)}, open(cf, 'w'))
    nf = len(os.listdir(od)); say(f'{arm} done in {time.time() - t0:.0f} s · {nf} files · largest gradient entry over the ten pair fits {gmax:.2e} · {"all six second-pass fits converged" if tok else "a second-pass fit did NOT converge: no marker written"}')
    if tok: open(okf, 'w').write(f'code {CID} inputs {IID} · {arm}: ten pair fits and six second-pass fits, {nf} files, {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if not tok: raise SystemExit('px75d: a second-pass fit did not converge')
    return 0

if __name__ == '__main__': sys.exit(main())
