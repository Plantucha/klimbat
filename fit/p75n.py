#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# p75n.py -- run record 75.5k (family F6), 75.N1: a SMALL NET beside the stage formulas of the EEG line. It is not a formula and
#   replaces none; it shows what a sequence model of the formulas' size reaches on the same inputs. LOCAL ONLY.
#   Inputs:   the 38 prepared inputs per 30 s epoch (seqnet72.tensorise: 35 block columns, time_of_night, miss, present),
#             standardised with the mean and deviation of the fit rows of each fit.
#   Variants: g = a bidirectional gated recurrent net, hidden size 14, with a linear head            (4,652 parameters)
#             t = a dilated temporal convolution net, 12 channels, kernel 5, dilations 1..32, residual (4,912 parameters)
#             Both counts are asserted to be at most 5,000 (75.5k).
#   Targets:  lab (cross-entropy on scored epochs), dis (cross-entropy to the teacher's posterior, nights with a teacher
#             file), mix (half of each, scored epochs of nights with a teacher file).
#   Fit:      Adam, a FIXED learning rate and a FIXED number of passes over the fit nights; no early stopping and no
#             choice on held data. Seeds 1, 2, 3; the posterior of a night is the mean of the three seeds' posteriors.
#   Folds:    five outer folds (out-of-fold posteriors of the fit nights) and one fit on all fit names (blind nights).
#   Batches:  several nights per step; the forward pass is exact for any batch (packed sequences for the recurrent net,
#             zeros beyond a night's end at every layer for the convolution net), so a night scored alone gives the same.
#   Blind names are loaded with NO label. No kappa of any kind is computed here.
#   Rule 27: every progress line carries the host memory of this process; --probe times one pass per variant at full
#   size and writes nothing.
import argparse, os, sys, json, time, math, tempfile, hashlib
import numpy as np, torch, torch.nn as nn
sys.path.insert(0, '.')
import px75 as PX, p75 as B   # px75: host() and the list of blind names only; p75: the loader module and the count of block columns
S = B.S; NB = B.NB; NIN = NB + 3; MAXP = 5000; VARIANTS = ('g', 't')

class GRUNet(nn.Module):
    def __init__(self, h=14):
        super().__init__(); self.g = nn.GRU(NIN, h, batch_first=True, bidirectional=True); self.o = nn.Linear(2 * h, 4)
    def forward(self, x, L):   # x: nights x epochs x NIN, zeros beyond a night's end; L: the nights' lengths
        pk = nn.utils.rnn.pack_padded_sequence(x, L.cpu(), batch_first=True, enforce_sorted=False)
        out, _ = nn.utils.rnn.pad_packed_sequence(self.g(pk)[0], batch_first=True, total_length=x.shape[1]); return self.o(out)

class TCNNet(nn.Module):
    def __init__(self, c=12, k=5, dil=(1, 2, 4, 8, 16, 32)):
        super().__init__(); self.stem = nn.Conv1d(NIN, c, 1); self.bl = nn.ModuleList([nn.Conv1d(c, c, k, padding=d * (k - 1) // 2, dilation=d) for d in dil]); self.o = nn.Conv1d(c, 4, 1)
    def forward(self, x, L):
        m = (torch.arange(x.shape[1], device=x.device)[None, :] < L.to(x.device)[:, None]).to(x.dtype)[:, None, :]   # 1 inside a night, 0 beyond its end
        h = self.stem(x.transpose(1, 2)) * m
        for b in self.bl: h = (h + torch.relu(b(h))) * m   # zeros beyond the end at every layer = the zero padding a night scored alone has
        return self.o(h).transpose(1, 2)

def make(v): return GRUNet() if v == 'g' else TCNNet()
def nparams(net): return sum(p.numel() for p in net.parameters())

def run_net(net, xs, dev):
    """xs: a list of n_i x NIN float32 tensors (standardised). Returns the list of n_i x 4 outputs before the softmax."""
    L = torch.tensor([len(x) for x in xs]); X = torch.zeros((len(xs), int(L.max()), NIN), dtype=torch.float32, device=dev)
    for i, x in enumerate(xs): X[i, :len(x)] = x.to(dev)
    Z = net(X, L); return [Z[i, :len(x)] for i, x in enumerate(xs)]

def night_loss(z, y, q, tg):
    """The summed loss of one night and the number of rows that carry it. z: n x 4 outputs; y: n labels (-1 = not scored); q: n x 4 teacher
    posterior or None. lab: -log p[label] on scored epochs. dis: -(q . log p) on every epoch of a night with a teacher file.
    mix: half of each on the scored epochs of a night with a teacher file."""
    lp = torch.log_softmax(z.double(), -1); m = y >= 0
    if tg == 'lab': return -(lp[m, y[m]]).sum(), int(m.sum())
    if q is None: return lp.sum() * 0.0, 0
    if tg == 'dis': return -(q.double() * lp).sum(), len(y)
    return 0.5 * -(lp[m, y[m]]).sum() + 0.5 * -(q[m].double() * lp[m]).sum(), int(m.sum())

def batch_loss(Z, b, tg):
    """The summed loss of a batch of nights and the rows that carry it, in one step on the device. Z: nights x epochs x 4 outputs (padded);
    b: the nights (y, q on the device). Equal to the sum of night_loss over the nights (self-test); night_loss is the definition."""
    T = Z.shape[1]; dv = Z.device; Y = torch.full((len(b), T), -1, dtype=torch.long, device=dv); Q = torch.zeros((len(b), T, 4), dtype=torch.float64, device=dv)
    V = torch.zeros((len(b), T), dtype=torch.bool, device=dv); hq = torch.zeros(len(b), dtype=torch.bool, device=dv)
    for i, it in enumerate(b):
        n = len(it['y']); Y[i, :n] = it['y']; V[i, :n] = True
        if it['q'] is not None: Q[i, :n] = it['q'].double(); hq[i] = True
    lp = torch.log_softmax(Z.double(), -1); m = Y >= 0; hard = -lp.gather(2, Y.clamp(min=0)[..., None]).squeeze(2); soft = -(Q * lp).sum(2)
    if tg == 'lab': return (hard * m).sum(), int(m.sum())
    if tg == 'dis': w = V & hq[:, None]; return (soft * w).sum(), int(w.sum())
    w = m & hq[:, None]; return (0.5 * hard * w + 0.5 * soft * w).sum(), int(w.sum())

def rows_of(it, tg):
    if tg == 'lab': return int((it['y'] >= 0).sum())
    if it['q'] is None: return 0
    return len(it['y']) if tg == 'dis' else int((it['y'] >= 0).sum())

def stats(items):
    X = torch.cat([it['x'] for it in items]).double(); mu = X.mean(0); sd = X.std(0, unbiased=False); sd = torch.where(sd < 1e-6, torch.ones_like(sd), sd)
    return mu.float(), sd.float()

def train(v, items, tg, seed, passes, lr, batch, dev, mu, sd):
    """One net: the fixed number of passes over the nights that carry rows of the target. Returns the net and the mean loss per row of the first and of the last pass."""
    torch.manual_seed(1000 * seed + (1 if v == 'g' else 2)); net = make(v).to(dev); opt = torch.optim.Adam(net.parameters(), lr=lr); rng = np.random.default_rng(seed)
    # the nights that carry rows of the target, standardised and moved to the device once
    use = [{'x': ((it['x'] - mu) / sd).to(dev), 'y': it['y'].to(dev), 'q': None if it['q'] is None else it['q'].to(dev)} for it in items if rows_of(it, tg) > 0]; first = last = float('nan')
    for ep in range(passes):
        order = rng.permutation(len(use)); tot = 0.0; rows = 0
        for i in range(0, len(order), batch):
            b = [use[j] for j in order[i:i + batch]]; L = torch.tensor([len(it['y']) for it in b])
            Z = net(nn.utils.rnn.pad_sequence([it['x'] for it in b], batch_first=True), L); ls, n = batch_loss(Z, b, tg)
            opt.zero_grad(); (ls / n).backward(); opt.step(); tot += float(ls.detach()); rows += n
        prev = last; last = tot / rows
        if ep == 0: first = last
    return net.eval(), first, last, prev   # prev: the pass before the last (nan with one pass), printed so that a net still falling fast is seen

def predict(nets, x, mu, sd, dev):
    """The posterior of one night: the mean of the nets' posteriors (the seeds)."""
    with torch.no_grad():
        xs = [(x - mu) / sd]; return torch.stack([torch.softmax(run_net(n_, xs, dev)[0].double(), -1) for n_ in nets]).mean(0).cpu().numpy().astype(np.float32)

def code_id():
    h = hashlib.sha256(); d = os.path.dirname(os.path.abspath(__file__))
    for f in ('p75n.py', 'px75.py', 'p75.py', 'seqnet72.py'): h.update(open(os.path.join(d, f), 'rb').read())
    return h.hexdigest()[:16]

def inputs_id(items, blind, extra):
    """One id for what the fits read and score: every fit night's inputs, labels, teacher posterior and fold; every blind night's name, length and inputs; the settings of the fit."""
    h = hashlib.sha256()
    for it in items:
        h.update(it['key'].encode()); h.update(np.ascontiguousarray(it['x'].numpy()).tobytes()); h.update(np.ascontiguousarray(it['y'].numpy()).tobytes()); h.update(bytes([it['fold']]))
        h.update(b'none' if it['q'] is None else np.ascontiguousarray(it['q'].numpy()).tobytes())
    for t in blind: h.update(f"{t['cohort']}~{t['id']}~{t['n']}".encode()); h.update(np.ascontiguousarray(prep(t)).tobytes())
    h.update(extra.encode()); return h.hexdigest()[:16]

def configure(cache, pool):
    S.GROUP_SUBJECTS = True; S.PRESENCE = True; S.BLOCK_PREFIXES = ('eeg.',)
    names = S.names_of(cache, pool[0], 'l72'); S.BLOCK_COLS = [[j for j, nm in enumerate(names) if nm.startswith('eeg.')]]
    if S.BLOCK_COLS[0] != list(range(NB)) or names[NB:] != ['time_of_night']: raise SystemExit('p75n: the cache columns are not 35 of block eeg followed by time_of_night')
    return list(names) + ['miss', 'present']

def prep(t):
    A = S.tensorise(t)
    if A.shape != (t['n'], NIN) or not np.isfinite(A).all(): raise SystemExit('p75n: a night does not have the 38 prepared inputs, or a value is not finite')
    return A.astype(np.float32)

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--cache'); ap.add_argument('--cohorts'); ap.add_argument('--blind-cohorts'); ap.add_argument('--teacher')
    ap.add_argument('--out'); ap.add_argument('--model'); ap.add_argument('--report'); ap.add_argument('--variants', default='g,t'); ap.add_argument('--targets', default='lab,dis,mix'); ap.add_argument('--seeds', default='1,2,3')
    ap.add_argument('--passes', type=int, default=0); ap.add_argument('--lr', type=float, default=3e-3); ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--device', default='cuda'); ap.add_argument('--threads', type=int, default=6); ap.add_argument('--every', type=int, default=1); ap.add_argument('--expect-files', type=int, default=0)
    ap.add_argument('--check-line', default=None); ap.add_argument('--probe', action='store_true'); ap.add_argument('--allow-test-names', action='store_true')
    a = ap.parse_args(argv)
    if a.selftest: return selftest()
    if a.passes < 1: raise SystemExit('p75n: --passes is not given (the number is fixed in the pre-statement)')
    torch.set_num_threads(a.threads); dev = torch.device(a.device)
    if dev.type == 'cuda' and os.environ.get('TEPNA_GPU_MEM_FRACTION'): torch.cuda.set_per_process_memory_fraction(float(os.environ['TEPNA_GPU_MEM_FRACTION']))
    pool, bl = a.cohorts.split(','), a.blind_cohorts.split(','); seeds = [int(s) for s in a.seeds.split(',')]; variants = a.variants.split(',')
    if set(pool) & set(bl): raise SystemExit('p75n: a name is both fit and blind -- refusing')
    for c in pool:
        if c.split('.')[0] in PX.BLIND or c.startswith('isruc') or c.startswith('stages'): raise SystemExit(f'p75n: fit name {c} is a blind name -- refusing')
    if not a.allow_test_names:
        for c in bl:
            if c not in PX.BLIND: raise SystemExit(f'p75n: blind name {c} is not in the list of blind names -- refusing')
    for v in variants:
        if v not in VARIANTS: raise SystemExit(f'p75n: unknown variant {v}')
        if nparams(make(v)) > MAXP: raise SystemExit(f'p75n: variant {v} has more than {MAXP} parameters')
    out = []
    def say(m): out.append(m); print(f'[{time.strftime("%H:%M:%S")}] p75n: {m} · {PX.host()}' + (f' · device peak {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB' if dev.type == 'cuda' else ''), flush=True)
    cols = configure(a.cache, pool)
    nights = S.load(a.cache, pool, 'l72')[::a.every]; blind = S.load(a.cache, bl, 'l72', True)[::a.every]
    if any((t['y'] >= 0).any() for t in blind): raise SystemExit('p75n: a blind night carries a label -- refusing')
    items = []; noteach = 0
    for t in nights:
        x = prep(t); n = t['n']; q = None; p = os.path.join(a.teacher, f"{t['cohort']}~{t['id']}.npy")
        if os.path.exists(p):
            qq = np.load(p).astype(np.float32)
            if qq.shape == (n, 4) and np.isfinite(qq).all() and (qq.sum(1) > 0).all(): q = torch.from_numpy(qq / qq.sum(1, keepdims=True))
        if q is None: noteach += 1
        y = np.asarray(t['y'], np.int64)
        if y.max() > 3: raise SystemExit('p75n: a label above 3')
        items.append({'key': f"{t['cohort']}~{t['id']}", 'cohort': t['cohort'], 'id': t['id'], 'x': torch.from_numpy(x), 'y': torch.from_numpy(y), 'q': q, 'fold': S.fold_of(t['cohort'], t['id'])})
    for it in items:
        if it['q'] is not None and float((it['q'].double().sum(1) - 1).abs().max()) > 1e-5: raise SystemExit('p75n: a row of the teacher target does not sum to 1')
    N = sum(len(it['y']) for it in items)
    say(f'{len(items)} fit nights of {len(pool)} names · {N} epochs · {sum(rows_of(it, "lab") for it in items)} labelled · {noteach} nights without a usable teacher posterior · {NIN} inputs · blind nights {len(blind)} (no label) · variants ' + ', '.join(f'{v} {nparams(make(v))} parameters' for v in variants) + f' · seeds {seeds} · {a.passes} passes · learning rate {a.lr} · {a.batch} nights per step · device {dev}')
    CID = code_id(); IID = inputs_id(items, blind, f'{a.passes}|{a.lr}|{a.batch}|{seeds}'); say(f'code id {CID} · inputs id {IID}')
    if a.probe:
        fit = [it for it in items if it['fold'] != 0]; mu, sd = stats(fit); tg = a.targets.split(',')[0]
        for v in variants:
            t0 = time.time(); train(v, fit, tg, 1, 1, a.lr, a.batch, dev, mu, sd); say(f'probe: variant {v}, one pass over {len(fit)} nights without fold 0, target {tg}: {time.time() - t0:.1f} s')
        say('probe: nothing is written'); return 0
    allok = True
    for v in variants:
        for tg in a.targets.split(','):
            t0 = time.time(); arm = f'F6{v}-{tg}'; od = f'{a.out}-{arm}'; mf = f'{a.model}-{arm}.pt'; jf = f'{a.model}-{arm}.json'; okf = f'{a.model}-{arm}.ok'; tok = True
            have = len(os.listdir(od)) if os.path.isdir(od) else 0; mark = open(okf).read() if os.path.exists(okf) else ''
            if a.expect_files and have == a.expect_files and os.path.exists(mf) and mark.startswith(f'code {CID} inputs {IID} '): say(f'kept: arm {arm} is complete from an earlier start of this same code on these same inputs'); continue
            if have or os.path.exists(mf) or os.path.exists(jf) or mark: raise SystemExit(f'p75n: an output of {arm} exists and the arm is not complete and written by this same code on these same inputs -- refusing (this tool deletes nothing)')
            os.makedirs(od, exist_ok=True); saved = {}
            for f in (0, 1, 2, 3, 4, 'all'):
                t1 = time.time(); fit = [it for it in items if f == 'all' or it['fold'] != f]
                if any(it['fold'] == f for it in fit): raise SystemExit('p75n: a night of the held fold is in the fit')
                mu, sd = stats(fit); nets = []; fl = []
                for s in seeds:
                    net, first, last, prev = train(v, fit, tg, s, a.passes, a.lr, a.batch, dev, mu, sd); nets.append(net); fl.append((first, last, prev)); tok &= bool(math.isfinite(last) and last < first)
                k = 0; per = {}
                if f == 'all':
                    for t in blind:
                        p = predict(nets, torch.from_numpy(prep(t)), mu, sd, dev)
                        if p.shape != (t['n'], 4) or not np.isfinite(p).all(): raise SystemExit('p75n: a bad posterior on a blind night')
                        np.save(os.path.join(od, f"{t['cohort']}~{t['id']}.npy"), p); k += 1; per[t['cohort']] = per.get(t['cohort'], 0) + 1
                    saved = {'variant': v, 'mu': mu, 'sd': sd, 'states': [{kk: vv.cpu() for kk, vv in n_.state_dict().items()} for n_ in nets]}
                else:
                    for it in items:
                        if it['fold'] != f: continue
                        p = predict(nets, it['x'], mu, sd, dev)
                        if not np.isfinite(p).all(): raise SystemExit('p75n: a bad posterior on a fit night')
                        np.save(os.path.join(od, f"{it['key']}.npy"), p); k += 1
                say(f'{arm} {"all names" if f == "all" else "fold " + str(f)}: {sum(rows_of(it, tg) for it in fit)} fit epochs of {sum(1 for it in fit if rows_of(it, tg) > 0)} nights · {len(seeds)} seeds · loss per row, first pass ' + ', '.join(f'{x[0]:.4f}' for x in fl) + ' · pass before the last ' + ', '.join(f'{x[2]:.4f}' for x in fl) + ' · last pass ' + ', '.join(f'{x[1]:.4f}' for x in fl) + f' · {k} nights written' + (' (' + ', '.join(f'{c} {n_}' for c, n_ in sorted(per.items())) + ')' if per else '') + f' · {time.time() - t1:.0f} s')
            torch.save(saved, mf)
            json.dump({'arm': arm, 'kind': 'a small net, not a formula', 'classes': ['wake', 'light', 'deep', 'REM'], 'inputs': cols, 'variant': 'bidirectional gated recurrent net, hidden 14, linear head' if v == 'g' else 'dilated temporal convolution net, 12 channels, kernel 5, dilations 1, 2, 4, 8, 16, 32, residual',
                       'parameters': nparams(make(v)), 'seeds': seeds, 'passes': a.passes, 'learning_rate': a.lr, 'nights_per_step': a.batch, 'target': tg, 'fit_names': a.cohorts,
                       'rule': 'inputs standardised with mu and sd of the model file; posterior = mean over the seeds of softmax(net(inputs)); stage = the class with the largest posterior', 'model_file': os.path.basename(mf)}, open(jf, 'w'))
            nf = len(os.listdir(od)); say(f'{arm} done in {time.time() - t0:.0f} s · {nf} files · {"every net ended below its first-pass loss" if tok else "a net did NOT end below its first-pass loss: no marker written"}')
            if tok: open(okf, 'w').write(f'code {CID} inputs {IID} · {arm}: {6 * len(seeds)} nets, {nf} files, {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
            allok &= tok
            if a.check_line and a.every == 1:
                want = {x for x in os.listdir(a.check_line) if x.endswith('.npy') and x.split('~')[0] in bl}; miss = len(want - set(os.listdir(od)))
                say(f'{arm} against the line folder {os.path.basename(a.check_line)}: {len(want)} blind nights there, {miss} of them without a posterior here')
                if miss: raise SystemExit('p75n: a blind night of the line has no posterior of the net')
    open(a.report, 'w').write('\n'.join(out) + '\n')
    if not allok: raise SystemExit('p75n: a net did not end below its first-pass loss')
    return 0

def selftest():
    import re
    ok = {}; rng = np.random.default_rng(7); torch.set_num_threads(4); torch.manual_seed(3); cpu = torch.device('cpu')
    ok['host line has the form of rule 27'] = re.search(r'host [0-9.]* GB', PX.host()) is not None
    ok['parameter counts: 4,652 (recurrent) and 4,912 (convolution), both at most 5,000'] = nparams(make('g')) == 4652 and nparams(make('t')) == 4912 and max(nparams(make('g')), nparams(make('t'))) <= MAXP
    xs = [torch.randn(n, NIN) for n in (57, 130, 9, 300)]
    for v in VARIANTS:
        net = make(v).eval()
        with torch.no_grad(): tog = run_net(net, xs, cpu); alone = [run_net(net, [x], cpu)[0] for x in xs]
        ok[f'variant {v}: a night scored in a batch of nights of other lengths gives the output of the night scored alone'] = max(float((a_ - b_).abs().max()) for a_, b_ in zip(tog, alone)) < 1e-5
        with torch.no_grad(): rev = run_net(net, [x.flip(0) for x in xs[:1]], cpu)[0].flip(0)
        ok[f'variant {v}: the net reads the order of the epochs (a reversed night gives another output)'] = float((rev - alone[0]).abs().max()) > 1e-4
        x2 = xs[1].clone(); x2[100] += 5.0
        with torch.no_grad(): d = (run_net(net, [x2], cpu)[0] - alone[1]).abs().sum(1)
        ok[f'variant {v}: an epoch sees its neighbours on both sides (a changed epoch moves the output before and after it)'] = float(d[90:100].max()) > 1e-6 and float(d[101:111].max()) > 1e-6
    z = torch.randn(6, 4); y = torch.tensor([0, 3, -1, 2, 1, -1]); q = torch.softmax(torch.randn(6, 4), -1); lp = np.log(np.exp(z.double().numpy()) / np.exp(z.double().numpy()).sum(1, keepdims=True)); m = [0, 1, 3, 4]
    hl = -sum(lp[i, int(y[i])] for i in m); hd = -float((q.double().numpy() * lp).sum()); hm = 0.5 * hl + 0.5 * -float((q.double().numpy()[m] * lp[m]).sum())
    l1, n1 = night_loss(z, y, q, 'lab'); l2, n2 = night_loss(z, y, q, 'dis'); l3, n3 = night_loss(z, y, q, 'mix'); l4, n4 = night_loss(z, y, None, 'dis'); l5, n5 = night_loss(z, y, None, 'mix')
    ok['loss: lab = -log p[label] on scored epochs; dis = -(teacher . log p) on every epoch; mix = half of each on scored epochs; by hand'] = abs(float(l1) - hl) < 1e-9 and n1 == 4 and abs(float(l2) - hd) < 1e-9 and n2 == 6 and abs(float(l3) - hm) < 1e-9 and n3 == 4
    ok['loss: a night without a teacher file carries no row of the dis and mix targets'] = n4 == 0 and n5 == 0 and float(l4) == 0.0 and float(l5) == 0.0
    bn = [{'y': torch.tensor([1, -1, 3, 0, 2, 2, -1]), 'q': torch.softmax(torch.randn(7, 4), -1)}, {'y': torch.tensor([0, 1, -1]), 'q': None}, {'y': torch.tensor([2, 3, 3, -1, 0]), 'q': torch.softmax(torch.randn(5, 4), -1)}]
    Zb = torch.randn(3, 7, 4); eq = True
    for t_ in ('lab', 'dis', 'mix'):
        lb, nb_ = batch_loss(Zb, bn, t_); parts = [night_loss(Zb[i, :len(it['y'])], it['y'], it['q'], t_) for i, it in enumerate(bn)]
        eq &= abs(float(lb) - sum(float(p_[0]) for p_ in parts)) < 1e-9 and nb_ == sum(p_[1] for p_ in parts)
    ok['loss: the batch loss on padded nights equals the sum of the night losses, rows included, for the three targets (one night has no teacher)'] = eq
    it0 = {'y': y, 'q': q}; it1 = {'y': y, 'q': None}
    ok['rows: the row counts of a night agree with the loss (4, 6, 4 with a teacher; 4, 0, 0 without)'] = [rows_of(it0, t_) for t_ in ('lab', 'dis', 'mix')] == [4, 6, 4] and [rows_of(it1, t_) for t_ in ('lab', 'dis', 'mix')] == [4, 0, 0]
    with tempfile.TemporaryDirectory() as Tm:
        names = [f'eeg.c{j:02d}' for j in range(NB)] + ['time_of_night']; nfit = 0
        def night(root, c, i, n=400, flip=False):   # stages in runs of 25 epochs, seen through noise in two inputs; with flip the SAME inputs get the label sequence reversed in time
            r_ = np.random.default_rng(1000 * (ord(c[0]) - 96) + i)
            while True:   # the loader's label gate refuses a night whose sleep is under a fifth light or over half REM
                yl = np.repeat(r_.choice(4, size=n // 25, p=[0.2, 0.5, 0.15, 0.15]), 25); sl = yl[yl > 0]
                if len(sl) and np.mean(sl == 1) >= 0.3 and np.mean(sl == 3) <= 0.4: break
            Xn = r_.normal(size=(n, NB + 1)).astype(np.float32); Xn[:, 0] += yl; Xn[:, 2] -= yl; Xn[:, NB] = np.arange(n) / n
            yl = (yl[::-1] if flip else yl).copy(); yl[:10] = -1
            os.makedirs(os.path.join(root, c), exist_ok=True); b = os.path.join(root, c, f'{c}-{i:03d}.l72')
            json.dump({'id': f'{c}-{i:03d}', 'k': NB + 1, 'n': n, 'labels': yl.tolist(), 'names': names}, open(b + '.json', 'w')); Xn.tofile(b + '.f32')
        def cache(root, flip=None):
            for c in ('aa', 'bb'):
                for i in range(15): night(root, c, i, flip=(flip == (c, i)))
            for i in range(4): night(root, 'zz', i)
        cache(os.path.join(Tm, 'c')); nfit = 30
        os.makedirs(os.path.join(Tm, 'teach'))
        for c in ('aa', 'bb'):
            for i in range(14): np.save(os.path.join(Tm, 'teach', f'{c}~{c}-{i:03d}.npy'), rng.random((400, 4)).astype(np.float32) + 0.1)
        def args(cdir, tag, extra=()): return ['--device', 'cpu', '--cache', cdir, '--teacher', os.path.join(Tm, 'teach'), '--out', os.path.join(Tm, tag + '-proba'), '--model', os.path.join(Tm, tag + '-net'), '--report', os.path.join(Tm, tag + '-rep.txt'), '--threads', '2', '--allow-test-names', '--expect-files', str(nfit + 4), '--passes', '8', '--batch', '8', '--cohorts', 'aa,bb', '--blind-cohorts', 'zz'] + list(extra)
        base = args(os.path.join(Tm, 'c'), 'a')
        try: main(base); e2e = True
        except SystemExit as e: print('end to end stopped:', e); e2e = False
        ok['end to end: the run ends'] = e2e
        if e2e:
            rep = open(os.path.join(Tm, 'a-rep.txt')).read()
            for v in VARIANTS:
                for tg in ('lab', 'dis', 'mix'):
                    fs = os.listdir(os.path.join(Tm, f'a-proba-F6{v}-{tg}')); ok[f'end to end F6{v}-{tg}: one file per fit night and per blind night, model file, description and marker'] = len(fs) == nfit + 4 and all(os.path.exists(os.path.join(Tm, f'a-net-F6{v}-{tg}.{e_}')) for e_ in ('pt', 'json', 'ok'))
            ok['end to end: 36 fit lines (two variants, three targets, five folds and all names), every net below its first-pass loss'] = len(re.findall(r'F6[gt]-(?:lab|dis|mix) (?:fold \d|all names): ', rep)) == 36 and 'did NOT end' not in rep
            pz = np.load(os.path.join(Tm, 'a-proba-F6g-lab', 'zz~zz-001.npy')); ok['end to end: a posterior has four columns that sum to 1'] = pz.shape == (400, 4) and float(np.abs(pz.sum(1) - 1).max()) < 1e-5
            # a blind night from the saved model file alone, by plain code written here
            sv = torch.load(os.path.join(Tm, 'a-net-F6t-mix.pt'), weights_only=False); tz = [n for n in S.load(os.path.join(Tm, 'c'), ['zz'], 'l72', True)][1]; xz = (torch.from_numpy(prep(tz)) - sv['mu']) / sv['sd']; acc = np.zeros((tz['n'], 4))
            for st in sv['states']:
                n_ = make(sv['variant']); n_.load_state_dict(st); n_.eval()
                with torch.no_grad(): zz = n_(xz[None], torch.tensor([len(xz)]))[0].double().numpy()
                e_ = np.exp(zz - zz.max(1, keepdims=True)); acc += e_ / e_.sum(1, keepdims=True)
            ok['end to end: a blind night is reproduced from the model file alone (standardise, three nets, mean of their posteriors)'] = float(np.abs(acc / len(sv['states']) - np.load(os.path.join(Tm, 'a-proba-F6t-mix', f"zz~{tz['id']}.npy"))).max()) < 1e-5
            # the fold masks and the targets: rows each fit prints against rows counted apart from main
            nts = S.load(os.path.join(Tm, 'c'), ['aa', 'bb'], 'l72'); fo = {(t_['cohort'], t_['id']): S.fold_of(t_['cohort'], t_['id']) for t_ in nts}
            hasT = lambda t_: os.path.exists(os.path.join(Tm, 'teach', f"{t_['cohort']}~{t_['id']}.npy"))
            def rows(ex, tg): return sum((int((t_['y'] >= 0).sum()) if tg != 'dis' else t_['n']) for t_ in nts if fo[(t_['cohort'], t_['id'])] not in ex and (tg == 'lab' or hasT(t_)))
            got = lambda pat: int(re.search(pat + r': (\d+) fit epochs', rep).group(1))
            ok['every outer fold of the made-up cache holds a night'] = set(fo.values()) == {0, 1, 2, 3, 4}
            ok['fold masks: every fold fit of every arm has exactly the rows outside its fold, and the all-names fit all rows'] = all(got(f'F6{v}-{tg} fold {f_}') == rows({f_}, tg) for v in VARIANTS for tg in ('lab', 'dis', 'mix') for f_ in range(5)) and all(got(f'F6{v}-{tg} all names') == rows(set(), tg) for v in VARIANTS for tg in ('lab', 'dis', 'mix'))
            ok['targets: the three row counts differ, so the line above can tell the targets apart; a fold fit has fewer rows than the all-names fit'] = len({rows(set(), 'lab'), rows(set(), 'dis'), rows(set(), 'mix')}) == 3 and all(rows({f_}, 'lab') < rows(set(), 'lab') for f_ in range(5))
            # same seeds, same inputs, another output place: the same posteriors (CPU)
            try: main(args(os.path.join(Tm, 'c'), 'b', ['--variants', 'g,t', '--targets', 'lab'])); same = all(np.array_equal(np.load(os.path.join(Tm, f'a-proba-F6{v}-lab', f_)), np.load(os.path.join(Tm, f'b-proba-F6{v}-lab', f_))) for v in VARIANTS for f_ in os.listdir(os.path.join(Tm, 'a-proba-F6g-lab')))
            except SystemExit: same = False
            ok['same seeds and inputs give the same posteriors on a second run (CPU)'] = same
            # the leak test: one fit night gets its label sequence reversed in time (inputs unchanged). Its own out-of-fold posterior comes from nets that never saw it and
            # must not move; the posteriors of a night of ANOTHER fold come from nets that did fit on it and must move.
            kx = ('aa', 3); fx = S.fold_of('aa', 'aa-003'); other = next(t_ for t_ in nts if fo[(t_['cohort'], t_['id'])] != fx); cache(os.path.join(Tm, 'c2'), flip=kx)
            try:
                main(args(os.path.join(Tm, 'c2'), 'l', ['--variants', 'g,t', '--targets', 'lab']))
                own = all(np.array_equal(np.load(os.path.join(Tm, f'a-proba-F6{v}-lab', 'aa~aa-003.npy')), np.load(os.path.join(Tm, f'l-proba-F6{v}-lab', 'aa~aa-003.npy'))) for v in VARIANTS)
                oth = all(not np.array_equal(np.load(os.path.join(Tm, f'a-proba-F6{v}-lab', f"{other['cohort']}~{other['id']}.npy")), np.load(os.path.join(Tm, f'l-proba-F6{v}-lab', f"{other['cohort']}~{other['id']}.npy"))) for v in VARIANTS)
                samefold = [t_ for t_ in nts if fo[(t_['cohort'], t_['id'])] == fx and t_['id'] != 'aa-003']
                sf = all(np.array_equal(np.load(os.path.join(Tm, f'a-proba-F6{v}-lab', f"{t_['cohort']}~{t_['id']}.npy")), np.load(os.path.join(Tm, f'l-proba-F6{v}-lab', f"{t_['cohort']}~{t_['id']}.npy"))) for v in VARIANTS for t_ in samefold)
                bl_ = all(not np.array_equal(np.load(os.path.join(Tm, f'a-proba-F6{v}-lab', 'zz~zz-000.npy')), np.load(os.path.join(Tm, f'l-proba-F6{v}-lab', 'zz~zz-000.npy'))) for v in VARIANTS)
            except SystemExit as e: print('leak test stopped:', e); own = oth = sf = bl_ = False
            ok['leak test: a fit night whose labels are changed keeps its own out-of-fold posterior bit for bit (no net that scores it was fitted on it)'] = own
            ok['leak test: every other night of the same fold keeps its posterior too (their nets did not see the changed night either)'] = sf
            ok['leak test has power: a night of another fold and a blind night get other posteriors (their nets were fitted on the changed night)'] = oth and bl_
            # restart logic
            try: main(base); ok['a second start keeps the six complete arms'] = open(os.path.join(Tm, 'a-rep.txt')).read().count('kept: arm') == 6
            except SystemExit: ok['a second start keeps the six complete arms'] = False
            mk = os.path.join(Tm, 'a-net-F6t-mix.ok'); orig = open(mk).read(); os.remove(mk)
            try: main(base); ok['refused: a complete arm without its marker'] = False
            except SystemExit: ok['refused: a complete arm without its marker'] = True
            ok['the marker names the code id and an inputs id'] = orig.startswith(f'code {code_id()} inputs ') and len(orig.split()[3]) == 16
            open(mk, 'w').write(orig.replace(code_id(), '0' * 16))
            try: main(base); ok['refused: a complete arm whose marker was written by other code'] = False
            except SystemExit: ok['refused: a complete arm whose marker was written by other code'] = True
            open(mk, 'w').write(orig)
            def refused(what, path, change):
                keep = open(path, 'rb').read(); change(path)
                try: main(base); r_ = False
                except SystemExit: r_ = True
                open(path, 'wb').write(keep); ok[f'refused: complete arms after {what}'] = r_
            def bump(path): xa = np.fromfile(path, dtype=np.float32); xa[5000] += 0.5; xa.tofile(path)
            refused('one teacher file changed', os.path.join(Tm, 'teach', 'aa~aa-005.npy'), lambda p_: np.save(p_, rng.random((400, 4)).astype(np.float32) + 0.1))
            refused('one value of one fit night changed', os.path.join(Tm, 'c', 'aa', 'aa-004.l72.f32'), bump)
            refused('one value of one BLIND night changed (same id, same length)', os.path.join(Tm, 'c', 'zz', 'zz-001.l72.f32'), bump)
            try: main(base + ['--passes', '9']); ok['refused: complete arms after the number of passes changed'] = False
            except SystemExit: ok['refused: complete arms after the number of passes changed'] = True
            try: main(base); ok['kept again after everything is put back'] = open(os.path.join(Tm, 'a-rep.txt')).read().count('kept: arm') == 6
            except SystemExit: ok['kept again after everything is put back'] = False
            os.remove(os.path.join(Tm, 'a-proba-F6g-dis', 'aa~aa-003.npy'))
            try: main(base); ok['refused: a partly written arm'] = False
            except SystemExit: ok['refused: a partly written arm'] = True
        for bad, why in ((['--cohorts', 'aa,bb', '--blind-cohorts', 'bb'], 'a name both fit and blind'), (['--cohorts', 'aa,challenge', '--blind-cohorts', 'zz'], 'a blind name as fit name')):
            try: main(args(os.path.join(Tm, 'c'), 'x')[:-4] + bad); ok[f'refused: {why}'] = False
            except SystemExit: ok[f'refused: {why}'] = True
        ay = args(os.path.join(Tm, 'c'), 'y'); ip = ay.index('--passes'); del ay[ip:ip + 2]
        try: main(ay); ok['refused: no number of passes given'] = False
        except SystemExit: ok['refused: no number of passes given'] = True
    for k, v in ok.items(): print(f'{k}: {bool(v)}')
    print('selftest PASS' if all(ok.values()) else 'selftest FAIL'); return 0 if all(ok.values()) else 1

if __name__ == '__main__': sys.exit(main())
