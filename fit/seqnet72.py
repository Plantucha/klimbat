#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# seqnet55.py (= seqnet57.py + --blind-nolabel, run record 55.5) — whole-night sequence model on the stage-lab feature cache (run record 12, v14).
#   python seqnet.py --cache <dir> --cohorts a,b,.. --fold <0..4> [--epochs 14] [--threads 12]
# Reads the SAME harmonised SpO2 features (<cohort>/<id>.spo2h.{json,f32}) and the SAME fold hash as stage-lab.mjs bench,
# trains a non-causal dilated TCN + bidirectional GRU over the entire night, smooths with the same HMM Viterbi, and writes
# <cache>/bench/seqnet-fold-<f>.json in bench's format so `stage-lab.mjs bench --summarize` reports it beside the others.
# Resumable (done job = skip), heartbeat to <cache>/heartbeat.txt, killable at any epoch (nothing partial is written).
import argparse, json, os, sys, time, math
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

K = 4
GROUP_SUBJECTS = False
def fold_of(cohort, nid):
    cohort = cohort.split('.')[0]   # run record 72.2l: 'anphy.ff' is the anphy night on another derivation type, same subject
    if cohort in ('boashb', 'boaspsg'): cohort = 'boas'   # run record 72.2d: the two recordings of one BOAS subject share a fold
    import re as _re
    m = _re.match(r'^(shhs)[12]-(.*)$', nid) or _re.match(r'^(mros)-visit[12]-(.*)$', nid)   # v30: MrOS visits too
    m = m or _re.match(r'^(msl)-(s\d+)_', nid) or _re.match(r'^(aauwss)-(\d+)', nid) or _re.match(r'^(covisleep-T)[12]_(\d+)$', nid)   # v63 (run record 63.4): repeat nights of one subject share a fold
    key = (m.group(1) + m.group(2)) if (GROUP_SUBJECTS and m) else cohort + nid   # == stage-lab.mjs bench
    h = 0
    for ch in key: h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h % 5

def load(cache, cohorts, feat='spo2h', nolabel=False):   # run record 55.5: nolabel = labels discarded at parse (all −1), no label gate
    if '+' in feat:   # v28c (run record 28): "a+b" = the nights cached under EVERY tag, columns side by side, read lazily per batch
        parts = [load(cache, cohorts, f, nolabel) for f in feat.split('+')]
        idx = [{(t['cohort'], t['id']): t for t in p} for p in parts]
        nights, bad = [], 0
        for key, t0 in idx[0].items():
            ts = [d.get(key) for d in idx]
            if any(t is None for t in ts): continue
            if any(t['n'] != t0['n'] or not np.array_equal(t['y'], t0['y']) for t in ts): bad += 1; continue
            nights.append(dict(cohort=t0['cohort'], id=t0['id'], bin=[t['bin'] for t in ts], k=[t['k'] for t in ts], y=t0['y'], n=t0['n']))
        print(f'load {feat}: {len(nights)} nights in every tag ({[len(p) for p in parts]} per tag, {bad} epoch/label mismatches refused)', file=sys.stderr, flush=True)
        for c in cohorts:
            if not any(t['cohort'] == c for t in nights): raise SystemExit(f'seqnet: cohort "{c}" has 0 nights common to {feat} — refusing')
        return nights
    nights = []
    for c in cohorts:
        d = os.path.join(cache, c)
        for f in sorted(os.listdir(d)):
            if not f.endswith(f'.{feat}.json'): continue
            m = json.load(open(os.path.join(d, f)))
            if m.get('skipped'): continue
            # LAZY: keep the path, read the matrix per batch, let it go
            nights.append(dict(cohort=c, id=m['id'], bin=os.path.join(d, f[:-5] + '.f32'), k=m['k'], y=(np.full(m['n'], -1, dtype=np.int64) if nolabel else np.array(m['labels'], dtype=np.int64)), n=m['n']))
    if not nolabel: nights = label_gate(nights)
    for c in cohorts:
        if not any(t['cohort'] == c for t in nights): raise SystemExit(f'seqnet: cohort "{c}" has 0 cached nights for these features — refusing (a silent drop reads as a result)')
    if not nights: raise SystemExit('no cached nights')
    return nights

# run record 46 (2026-10-28): a night whose scored sleep is physiologically implausible is a LABEL fault, not a hard night — it is
# neither fitted nor scored. Rule (pre-stated, from the cohort scan): >= 60 scored sleep epochs and REM > 50 % of sleep,
# or light (N1+N2) < 20 % of sleep. Normal adult PSG: REM ~20-25 %, light ~50-60 %. Every cohort but STAGES STNF is at
# 0-2 %; STNF at 12 % + 5 %. Unlabelled nights (all -1) pass. LABEL_GATE=0 in the environment turns it off.
def label_gate(nights):
    if os.environ.get('LABEL_GATE', '1') == '0': return nights
    keep, out = [], {}
    for t in nights:
        s = t['y'][t['y'] > 0]
        bad = len(s) >= 60 and (np.mean(s == 3) > 0.5 or np.mean(s == 1) < 0.2)
        if bad: out[t['cohort']] = out.get(t['cohort'], 0) + 1
        else: keep.append(t)
    if out: print('label gate (run record 46): refused ' + ', '.join(f'{c} {n}' for c, n in sorted(out.items())), file=sys.stderr, flush=True)
    return keep

def names_of(cache, cohort, feat):
    return [nm for f in feat.split('+') for nm in json.load(open(glob_names(cache, cohort, f)))['names']]

def glob_names(cache, cohort, feat):
    d = os.path.join(cache, cohort)
    for f in sorted(os.listdir(d)):   # the first NON-skipped night (a skipped night's JSON carries no names)
        if f.endswith(f'.{feat}.json') and 'names' in json.load(open(os.path.join(d, f))): return os.path.join(d, f)
    raise SystemExit(f'no feature names for {cohort}/{feat}')

PRESENCE = False
KEEP = None
RENORM = None   # run record 57.2 (v57n): 'rank' = each input column, per night, replaced by the probit of its within-night rank over its
                # finite values (ties share their mean rank; a column with < 20 finite values is left as it is) — litstack52's
                # --renorm rank transform (run record 47/run record 52.11), applied AFTER the absence and presence columns are read, so absence
                # still reads as absence; NaN stays NaN until the existing nan → 0 / clip. Off (None) = seqnet.py exactly.
def _rank(X):
    from scipy.stats import rankdata
    from scipy.special import ndtri
    f = np.isfinite(X); nf = f.sum(0)
    R = rankdata(np.where(f, X, np.nan), method='average', axis=0, nan_policy='omit')   # 1-based; NaN where X is not finite
    Z = ndtri((R - 0.5) / np.maximum(nf, 1)[None, :]).astype(np.float32)               # == litstack52 (r0 + 0.5) / n, r0 0-based
    use = nf >= 20
    return np.where(use[None, :] & f, Z, X).astype(np.float32)
BLOCK_PREFIXES = ('spo2.', 'pulse.', 'motion.')
BLOCK_COLS = []   # filled in main() from the feature names (after --drop): column indices per block
def tensorise(t):
    if isinstance(t['bin'], list): X = np.concatenate([np.fromfile(b, dtype=np.float32).reshape(t['n'], k) for b, k in zip(t['bin'], t['k'])], 1)
    else: X = np.fromfile(t['bin'], dtype=np.float32).reshape(t['n'], t['k'])
    if KEEP is not None: X = X[:, KEEP]
    miss = np.isnan(X).mean(1, keepdims=True).astype(np.float32)
    # v20 (run record 16/run record 21): one PRESENCE flag per signal block, so "no sensor" is never the same input as "zero activity"
    pres = np.ones((X.shape[0], len(BLOCK_PREFIXES)), np.float32) * np.array([[0.0 if np.isnan(X[:, cols]).all() else 1.0 for cols in BLOCK_COLS]], np.float32) if BLOCK_COLS else np.zeros((X.shape[0], 0), np.float32)
    if RENORM == 'rank': X = _rank(X)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0); X = np.clip(X, -8, 8)
    return np.concatenate([X, miss, pres], 1)

class Block(nn.Module):
    def __init__(self, ch, dil, k=5, p=0.1):
        super().__init__(); self.c1 = nn.Conv1d(ch, ch, k, padding=dil * (k - 1) // 2, dilation=dil); self.c2 = nn.Conv1d(ch, ch, 1)
        self.n = nn.GroupNorm(8, ch); self.d = nn.Dropout(p)
    def forward(self, x): return x + self.c2(self.d(F.gelu(self.n(self.c1(x)))))

class SeqNet(nn.Module):
    def __init__(self, kin, ch=64):
        super().__init__(); self.stem = nn.Conv1d(kin, ch, 1)
        self.blocks = nn.Sequential(*[Block(ch, d) for d in (1, 2, 4, 8, 16, 32)])   # receptive field ~253 epochs (~2 h)
        self.gru = nn.GRU(ch, ch, batch_first=True, bidirectional=True); self.out = nn.Linear(2 * ch, K)
    def forward(self, x):                      # x: B x T x kin
        h = self.blocks(self.stem(x.transpose(1, 2))).transpose(1, 2)
        h, _ = self.gru(h); return self.out(h)  # B x T x K logits

AUG_CROP = 0.0   # run record 46: training-only — with this probability a night loses a random share of its leading wake (protocol invariance:
                 # the pool's first hour is 80 % wake, DREAMT's tables start near sleep onset). Never applied to val/test.
def batches(items, bs, rng):
    idx = rng.permutation(len(items)) if rng is not None else np.arange(len(items))
    for i in range(0, len(idx), bs):
        sel = [items[j] for j in idx[i:i + bs]]
        cut = [int(rng.integers(0, max(1, int(np.argmax(s['y'] > 0))))) if (rng is not None and AUG_CROP > 0 and (s['y'] > 0).any() and rng.random() < AUG_CROP) else 0 for s in sel]
        T = max(s['n'] - c for s, c in zip(sel, cut)); Fs = [tensorise(s)[c:] for s, c in zip(sel, cut)]; kin = Fs[0].shape[1]
        X = np.zeros((len(sel), T, kin), np.float32); Y = np.full((len(sel), T), -1, np.int64)
        for b, (s, c) in enumerate(zip(sel, cut)): X[b, :s['n'] - c] = Fs[b]; Y[b, :s['n'] - c] = s['y'][c:]
        yield sel, torch.from_numpy(X), torch.from_numpy(Y)

def transitions(nights):
    T = np.ones((K, K)); cnt = np.ones(K)
    for t in nights:
        y = t['y']; ok = (y[:-1] >= 0) & (y[1:] >= 0); np.add.at(T, (y[:-1][ok], y[1:][ok]), 1); cnt += np.bincount(y[y >= 0], minlength=K)
    return np.log(T / T.sum(1, keepdims=True)), np.log(cnt / cnt.sum())

def viterbi(P, logT, logPrior):
    n = len(P); D = np.log(P + 1e-9) - logPrior; B = np.zeros((n, K), np.int64); D[0] += logPrior  # first epoch: posterior itself
    for t in range(1, n):
        v = D[t - 1][:, None] + logT; B[t] = v.argmax(0); D[t] += v.max(0)
    p = np.zeros(n, np.int64); p[-1] = D[-1].argmax()
    for t in range(n - 1, 0, -1): p[t - 1] = B[t, p[t]]
    return p

def confusion(y, p):
    M = np.zeros((K, K)); ok = y >= 0; np.add.at(M, (y[ok], p[ok]), 1); return M
def kappa(M):
    n = M.sum(); po = np.trace(M) / n; pe = (M.sum(1) * M.sum(0)).sum() / n ** 2; return (po - pe) / (1 - pe)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); ap.add_argument('--cohorts', required=True); ap.add_argument('--fold', type=int, required=True)
    ap.add_argument('--epochs', type=int, default=14); ap.add_argument('--threads', type=int, default=12); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--train-cohorts', default=None); ap.add_argument('--test-cohorts', default=None)   # v15b: cross-cohort mode (clean model)
    ap.add_argument('--blind-cohorts', default=None)   # run record 46.6: grouped folds on --cohorts; these cohorts are scored by every fold model and never fitted
    ap.add_argument('--tag', default='seqnet'); ap.add_argument('--save-proba', default=None); ap.add_argument('--features', default='spo2h'); ap.add_argument('--drop', default=None); ap.add_argument('--group-subjects', action='store_true'); ap.add_argument('--presence', action='store_true')
    ap.add_argument('--class-weight', default='none', choices=['sqrt','log','inv','none','quarter'])
    ap.add_argument('--aug-crop-wake', type=float, default=0.0)   # run record 46
    ap.add_argument('--init', default=None); ap.add_argument('--lr', type=float, default=2e-3)   # run record 48: warm start (transfer) and its learning rate
    ap.add_argument('--blocks', default=None)   # v28e: presence-block prefixes, comma list (default: the oxy1 tuple, so oxy1 inputs are unchanged)
    ap.add_argument('--save-model', default=None); ap.add_argument('--device', default='cpu')   # 2026-10-20: 'cuda' = the Radeon under the ROCm build   # port: torch.save of the best state + meta (names, blocks, logT/logPrior) for seqnet_export.py   # v27/v27b (2026-10-12): uniform is the measured default (0.649 vs sqrt 0.608, two seeds); sqrt kept as an arm
    ap.add_argument('--renorm', default='none', choices=['none', 'rank'])   # run record 57.2 (v57n)
    ap.add_argument('--blind-nolabel', action='store_true')   # run record 55.5 (v55): blind/test cohorts loaded with no labels
    a = ap.parse_args()
    if a.renorm == 'rank': globals()['RENORM'] = 'rank'; a.tag = a.tag + '-rank'
    globals()['PRESENCE'] = a.presence
    globals()['AUG_CROP'] = a.aug_crop_wake
    if a.blocks: globals()['BLOCK_PREFIXES'] = tuple(p if p.endswith('.') else p + '.' for p in a.blocks.split(','))
    if a.presence: a.tag = a.tag + '-pres'
    globals()["GROUP_SUBJECTS"] = a.group_subjects
    if a.drop: a.tag = a.tag + '[drop ' + a.drop + ']'   # v17 ablation: the job name carries what was dropped
    torch.set_num_threads(a.threads); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    outdir = os.path.join(a.cache, 'bench' if a.features == 'spo2h' else 'bench-' + a.features); os.makedirs(outdir, exist_ok=True); job = f'{a.tag}-fold-{a.fold}' if a.train_cohorts is None else f'{a.tag}-{a.train_cohorts.replace(",", "+")}-to-{a.test_cohorts}'; outp = os.path.join(outdir, job + '.json')
    def beat(msg):
        line = f'[{time.strftime("%H:%M:%S")}] bench {job}: {msg}'; print(line, file=sys.stderr, flush=True)
        try: open(os.path.join(a.cache, 'heartbeat.txt'), 'a').write(line + '\n')
        except OSError: pass
    if os.path.exists(outp): print(f'bench {job}: already done (resumable skip)'); return
    if a.blind_cohorts is not None:   # run record 46.6 (an audit finding): --train-cohorts ignored --fold, so five "folds" were one fit
        if a.train_cohorts or a.test_cohorts: raise SystemExit('seqnet: --blind-cohorts replaces --train-cohorts/--test-cohorts')
        pool, bl = a.cohorts.split(','), a.blind_cohorts.split(',')
        if set(pool) & set(bl): raise SystemExit(f'seqnet: cohort(s) {sorted(set(pool) & set(bl))} both pool and blind — refusing')
        nights = load(a.cache, pool, a.features); blind = load(a.cache, bl, a.features, a.blind_nolabel)
        train = [t for t in nights if fold_of(t['cohort'], t['id']) != a.fold]; test = [t for t in nights if fold_of(t['cohort'], t['id']) == a.fold] + blind
        nights = nights + blind
    elif a.train_cohorts is None:
        nights = load(a.cache, a.cohorts.split(','), a.features)
        train = [t for t in nights if fold_of(t['cohort'], t['id']) != a.fold]; test = [t for t in nights if fold_of(t['cohort'], t['id']) == a.fold]
    else:
        train = load(a.cache, a.train_cohorts.split(','), a.features); test = load(a.cache, a.test_cohorts.split(','), a.features, a.blind_nolabel); nights = train + test
    names_all = names_of(a.cache, nights[0]['cohort'], a.features); keep_names = names_all
    if a.drop:
        import re as _re; rx = _re.compile(a.drop); keep = [j for j, nm in enumerate(names_all) if not rx.search(nm)]
        global KEEP; KEEP = keep; keep_names = [names_all[j] for j in keep]
    if PRESENCE:
        global BLOCK_COLS; BLOCK_COLS = [[j for j, nm in enumerate(keep_names) if nm.startswith(pre)] for pre in BLOCK_PREFIXES]
    if PRESENCE and BLOCK_COLS:   # v63 (run record 63.7): a FIT night with every signal block of the line absent carries no input -> not a training night; test and blind nights are never dropped
        _nb = len(BLOCK_PREFIXES); _n0 = len(train); train = [t for t in train if tensorise(t)[0, -_nb:].sum() > 0]
        if len(train) != _n0: beat(f'63.7: {_n0 - len(train)} fit night(s) with no signal block present left out of training')
    rng.shuffle(train); nval = max(50, len(train) // 10); val, fit = train[:nval], train[nval:]
    beat(f'train {len(fit)} / inner-val {len(val)} / test {len(test)} nights')
    logT, logPrior = transitions(train)
    cnt = np.ones(K)
    for t in fit: cnt += np.bincount(t['y'][t['y'] >= 0], minlength=K)
    # class weights: sqrt = (N/n_c)^0.5 (v1–v25 default) · log = ln(N/n_c) (Dip 2026, NeuroSleepNet) · inv = N/n_c · none;
    # every arm is normalised to mean 1 so the loss scale (and the OneCycle lr regime) is unchanged across arms
    ratio = cnt.sum() / cnt
    wv = {'sqrt': ratio ** 0.5, 'log': np.log(ratio), 'inv': ratio, 'none': np.ones(K), 'quarter': ratio ** 0.25}[a.class_weight]
    w = torch.tensor(wv, dtype=torch.float32); w = w / w.mean(); DEV = torch.device(a.device); w = w.to(DEV)
    beat(f'class-weight {a.class_weight}: ' + ' '.join(f'{x:.2f}' for x in w.tolist()))
    model = SeqNet(tensorise(fit[0]).shape[1]).to(DEV)
    if a.init:   # run record 48: the pretrained weights; refuses a different input width (the column layouts must be identical)
        ck = torch.load(a.init, map_location='cpu', weights_only=False)
        if ck['meta']['names'] != keep_names: raise SystemExit(f"seqnet --init: column layout differs from the pretrained model ({len(ck['meta']['names'])} vs {len(keep_names)} names) — refusing")
        model.load_state_dict(ck['state'], strict=True); beat(f'init: warm start from {os.path.basename(a.init)} ({len(keep_names)} columns, layout identical)')
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-2)
    steps = a.epochs * math.ceil(len(fit) / 16); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.15)
    def predict(items):
        model.eval(); out = {}
        with torch.no_grad():
            for sel, X, _ in batches(items, 32, None):
                P = torch.softmax(model(X.to(DEV)), -1).cpu().numpy()
                for b, s in enumerate(sel): out[id(s)] = P[b, :s['n']]
        return out
    def val_kappa():
        P = predict(val); M = sum(confusion(t['y'], viterbi(P[id(t)], logT, logPrior)) for t in val); return kappa(M)
    best, best_state = -1, None
    for ep in range(a.epochs):
        model.train(); tot = 0; nb = 0
        for sel, X, Y in batches(fit, 16, rng):
            loss = F.cross_entropy(model(X.to(DEV)).reshape(-1, K), Y.to(DEV).reshape(-1), weight=w, ignore_index=-1)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); tot += loss.item(); nb += 1
        vk = val_kappa(); beat(f'epoch {ep + 1}/{a.epochs} loss {tot / nb:.4f} inner-val kappa {vk:.4f}')
        if vk > best: best, best_state = vk, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state); P = predict(test); out = []
    if a.save_model:
        torch.save({'state': best_state, 'meta': {'names': keep_names, 'block_prefixes': list(BLOCK_PREFIXES), 'block_cols': BLOCK_COLS, 'presence': PRESENCE,
                    'drop': a.drop, 'class_weight': a.class_weight, 'tag': a.tag, 'fold': a.fold, 'features': a.features, 'cohorts': a.cohorts, 'blind_cohorts': a.blind_cohorts,
                    'logT': logT.tolist(), 'logPrior': logPrior.tolist(), 'inner_val_kappa': float(best)}}, a.save_model)
        beat(f'saved model → {a.save_model}')
    if a.save_proba:
        os.makedirs(a.save_proba, exist_ok=True)
        for t in test: np.save(os.path.join(a.save_proba, f"{t['cohort']}~{t['id']}.npy"), P[id(t)].astype(np.float16))
    for t in test:
        p = viterbi(P[id(t)], logT, logPrior); h = t['n'] // 2; ys = np.roll(t['y'], -h)
        out.append(dict(cohort=t['cohort'], conf=confusion(t['y'], p).tolist(), shift=confusion(ys, p).tolist()))
    json.dump(dict(job=job, model=a.tag, innerValKappa=round(best, 4), out=out), open(outp, 'w'))
    beat(f'done (best inner-val kappa {best:.4f})')

if __name__ == '__main__': main()
