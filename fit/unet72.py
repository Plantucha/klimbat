#!/usr/bin/env python3
# Copyright 2026 Michal Planicka · SPDX-License-Identifier: Apache-2.0
"""unet67.py = unet66.py + --seed (run record 67.2; the validation split and the folds do not depend on the seed).
unet66.py = unet54.py + --blind-nolabel (run record 66.2: blind cohorts are loaded with NO labels, by seqnet63.load; fold
grouping is seqnet63.fold_of; job names say unet66). Everything else is unet54.py — v54u (run record 54): a U-Net in the manner of Vaquerizo-Villar et al. 2025 (Eng Appl Artif Intell
162:112562), REIMPLEMENTED from the paper's text — never called by the paper's model name.

  unet54.py --cache <dir> --fold 0..4 --dropout d --out <dir> --save-proba <dir>            (our protocol, run record 54.3 Q1/Q2)
  unet54.py --cache <dir> --protocol fidelity --dropout d --out <dir> --save-proba <dir>    (their split, run record 54.3)
  unet54.py --selftest

Input: tag `u54` (stage-lab block sec1hz): the oxy1 line's harmonised SpO₂ and device pulse rate, 1 Hz, on the loader's
grid. Per night: z-score each signal over its measured seconds (run record 54.2); an unmeasured second enters as 0 in z units and
is masked out of the loss if both signals are absent there; padded to L = 43 200 s (12 h) for training, nights longer
than 12 h truncated for training and counted. Inference runs the whole night (fully convolutional; padded to a multiple
of 400 s), so every scored epoch gets the model's own output and nothing is filled in.

Network (run record 54.1, run record 54.2): input 1 × N_s × L (N_s = 2); four encoder layers, each [conv block → max-pool (1×5, 1×5, 1×4,
1×4) → dropout]; a conv block = 2 sub-blocks of Conv2d(kernel N_s × 11, 'same') → ReLU → BatchNorm; filters 16, 32,
64, 128, bottleneck 256; decoder per layer [dropout → ConvTranspose2d (1×p, stride 1×p) → concat the matching encoder
conv block → conv block]; output Conv2d(4 filters, kernel N_s × 1) → softmax per second. Per-epoch probability = the
mean of its 30 per-second probabilities; decode = argmax (no CRF: the model's own decode, run record 52.4).
Training (run record 54.1, run record 54.2): Adam 1e-3, batch 8 nights, unweighted cross-entropy over scored, measured seconds; learning
rate halved after 15 epochs without validation-loss improvement, early stop after 45, the lowest-validation-loss weights
kept; at most --max-epochs passes. Validation = 10 % of the training SUBJECTS (sha256 of 'v54u-val:' + subject),
label-free and fixed. Aggregates only in the logs; per-night posteriors go to --save-proba as `<cohort>~<id>.npy`
(n_epochs × 4 float32), the layout paired.py / read52.py / ens46.py read.
"""
import argparse, hashlib, json, math, os, re, sys, time
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as Fn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
EP = 30; L12 = 43200; K = 4; NS = 2; TAG = 'u54'; ROBUST = False   # unet70: set from --ns, --tag, --robust
POOL = ['mesa', 'shhs', 'shhs2', 'ucddb', 'capslpdb', 'cfs', 'mros']; BLIND = ['challenge', 'dreamt', 'isruc']
FID = ['shhs', 'shhs2', 'mesa', 'mros', 'cfs']   # the cohorts we share with the paper (SHHS = both visits)


def subject_of(cohort, nid):   # == paired.py / seqnet grouping
    cohort = cohort.split('.')[0]   # run record 72.2l: 'anphy.ff' is the anphy night on another derivation type, same subject
    if cohort in ('boashb', 'boaspsg'): cohort = 'boas'   # run record 72.2d: the two recordings of one BOAS subject share a fold
    m = re.match(r'^(shhs)[12]-(.*)$', nid) or re.match(r'^(mros)-visit[12]-(.*)$', nid)
    return (m.group(1) + m.group(2)) if m else cohort + nid


def h01(tag, s):   # a fixed, label-free number in [0, 1) per subject
    return int(hashlib.sha256(f'{tag}:{s}'.encode()).hexdigest()[:8], 16) / 2 ** 32


def zs(x):   # per-night z over measured seconds; unmeasured stay NaN here
    f = np.isfinite(x)
    if f.sum() < 600: return np.full_like(x, np.nan)
    m, s = x[f].mean(), x[f].std()
    return (x - m) / (s if s > 1e-6 else 1.0)


def rzs(x):   # unet70 --robust: per-night (x − median) / (1.4826 · MAD) over measured seconds, clipped to ±6; unmeasured stay NaN
    f = np.isfinite(x)
    if f.sum() < 600: return np.full_like(x, np.nan)
    m = np.median(x[f]); d = 1.4826 * np.median(np.abs(x[f] - m))
    if not d > 1e-9: d = x[f].std()
    return np.clip((x - m) / (d if d > 1e-9 else 1.0), -6.0, 6.0)


def prep(t):
    """One night → (sig float16 [2, n*30], ok bool [n*30], y int8 [n]). NaN kept until batching."""
    X = np.fromfile(t['bin'], np.float32).reshape(t['n'], t['k'])
    if t['k'] < NS * EP: raise SystemExit(f"unet70: night {t['id']} has {t['k']} columns, under {NS} x {EP}")
    z = rzs if ROBUST else zs   # series c = columns c*30 … c*30+29 of the tag (sec1hz: SpO2, pulse; sec1hz-e: heart rate, beat amplitude, belt)
    sig = np.stack([z(X[:, c * EP:(c + 1) * EP].reshape(-1).astype(np.float64)) for c in range(NS)]).astype(np.float16)
    ok = np.isfinite(sig).any(0)
    return sig, ok, t['y'].astype(np.int8)


def block(ci, co, d=None):
    return nn.Sequential(nn.Conv2d(ci, co, (NS, 11), padding='same'), nn.ReLU(), nn.BatchNorm2d(co),
                         nn.Conv2d(co, co, (NS, 11), padding='same'), nn.ReLU(), nn.BatchNorm2d(co))


class UNet(nn.Module):
    F = [16, 32, 64, 128]; POOLS = [5, 5, 4, 4]; BOT = 256

    def __init__(self, dropout, width=1.0):   # run record 54.7 Q4: width scales every filter count (1 = the paper's net)
        super().__init__()
        self.F = [max(1, round(f * width)) for f in UNet.F]; self.BOT = max(1, round(UNet.BOT * width))
        self.enc = nn.ModuleList(); ci = 1
        for f in self.F: self.enc.append(block(ci, f)); ci = f
        self.bot = block(ci, self.BOT); self.drop = nn.Dropout(dropout)
        self.up = nn.ModuleList(); self.dec = nn.ModuleList(); ci = self.BOT
        for f, p in zip(reversed(self.F), reversed(self.POOLS)):
            self.up.append(nn.ConvTranspose2d(ci, f, (1, p), stride=(1, p))); self.dec.append(block(2 * f, f)); ci = f
        self.out = nn.Conv2d(ci, K, (NS, 1))

    def forward(self, x):   # x: B × 1 × 2 × L, L a multiple of 400
        skips = []
        for b, p in zip(self.enc, self.POOLS):
            x = b(x); skips.append(x); x = self.drop(Fn.max_pool2d(x, (1, p)))
        x = self.bot(x)
        for u, d, s in zip(self.up, self.dec, reversed(skips)):
            x = d(torch.cat([u(self.drop(x)), s], 1))
        return self.out(x)[:, :, 0, :]   # B × 4 × L logits per second


def batch(items, L):
    """items: list of (sig, ok, y). Returns x [B,1,2,L], target [B,L] (−1 = not in the loss)."""
    B = len(items); x = np.zeros((B, 1, NS, L), np.float32); tg = np.full((B, L), -1, np.int64)
    for i, (sig, ok, y) in enumerate(items):
        n = min(sig.shape[1], L); s = np.nan_to_num(sig[:, :n].astype(np.float32), nan=0.0)
        x[i, 0, :, :n] = s; ys = np.repeat(y.astype(np.int64), EP)[:n]; ys[~ok[:n]] = -1; tg[i, :n] = ys
    return torch.from_numpy(x), torch.from_numpy(tg)


def epoch_proba(model, sig, dev):
    n = sig.shape[1]; L = int(math.ceil(n / 400.0) * 400)
    x = np.zeros((1, 1, NS, L), np.float32); x[0, 0, :, :n] = np.nan_to_num(sig.astype(np.float32), nan=0.0)
    with torch.no_grad():
        p = torch.softmax(model(torch.from_numpy(x).to(dev)), 1)[0, :, :n].float().cpu().numpy()   # 4 × n seconds
    ne = n // EP
    return p[:, :ne * EP].reshape(K, ne, EP).mean(2).T.astype(np.float32)   # n_epochs × 4


def kappa(M):
    n = M.sum()
    if n == 0: return float('nan')
    po = np.trace(M) / n; pe = (M.sum(0) * M.sum(1)).sum() / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')


def conf(y, p):
    ok = y >= 0
    return np.bincount(y[ok].astype(np.int64) * K + p[ok], minlength=K * K).reshape(K, K)


def main():
    global POOL, BLIND, NS, TAG, ROBUST
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', required=True); ap.add_argument('--fold', type=int, default=None); ap.add_argument('--protocol', default='ours', choices=['ours', 'fidelity'])
    ap.add_argument('--dropout', type=float, required=True); ap.add_argument('--out', required=True); ap.add_argument('--save-proba', default=None)
    ap.add_argument('--max-epochs', type=int, default=300); ap.add_argument('--batch', type=int, default=8); ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--smoke', type=int, default=0, help='use only N nights per cohort and 2 epochs (NOT full size)')
    ap.add_argument('--amp', action='store_true', help='bf16 autocast on the GPU')
    ap.add_argument('--tag', default='u54', help='feature tag to read (u54 = sec1hz, e70 = sec1hz-e)'); ap.add_argument('--ns', type=int, default=2, help='input series = the first NS x 30 columns of the tag'); ap.add_argument('--robust', action='store_true', help='median/MAD scaling clipped to +-6 instead of mean/std')
    ap.add_argument('--width', type=float, default=1.0, help='run record 54.7 Q4 size ladder: filter counts × width (0.5, 0.25); 1 = full size')
    ap.add_argument('--blind-nolabel', action='store_true'); ap.add_argument('--seed', type=int, default=0); ap.add_argument('--pool-cohorts', default=','.join(POOL)); ap.add_argument('--blind-cohorts', default=','.join(BLIND))
    a = ap.parse_args(); POOL, BLIND = a.pool_cohorts.split(','), a.blind_cohorts.split(','); torch.set_num_threads(a.threads); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    NS, TAG, ROBUST = a.ns, a.tag, a.robust
    import seqnet72 as S
    S.GROUP_SUBJECTS = True
    dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    name = f"unet72-{TAG}-s{a.seed}-{a.protocol}-{'f%d' % a.fold if a.protocol == 'ours' else 'fid'}-d{a.dropout:g}" + ('' if a.width == 1 else f'-w{a.width:g}'); os.makedirs(a.out, exist_ok=True)
    log = lambda m: print(f'[{time.strftime("%H:%M:%S")}] {name}: {m}', file=sys.stderr, flush=True)
    if os.path.exists(os.path.join(a.out, name + '.json')): print('already done'); return
    cohorts = POOL + BLIND if a.protocol == 'ours' else FID
    nights = (S.load(a.cache, POOL, TAG) + S.load(a.cache, BLIND, TAG, True)) if (a.blind_nolabel and a.protocol == 'ours') else S.load(a.cache, cohorts, TAG)
    if a.blind_nolabel and any(int((t['y'] >= 0).sum()) for t in nights if t['cohort'] in BLIND): raise SystemExit('unet66: a blind night carries a label — refusing')
    if a.smoke:
        keep, cnt = [], {}
        for t in nights:
            if cnt.get(t['cohort'], 0) < a.smoke: keep.append(t); cnt[t['cohort']] = cnt.get(t['cohort'], 0) + 1
        nights = keep; a.max_epochs = 2
    if a.protocol == 'ours':
        if a.fold not in range(5): raise SystemExit('unet54: --fold 0..4 with --protocol ours')
        test = [t for t in nights if t['cohort'] in BLIND or S.fold_of(t['cohort'], t['id']) == a.fold]
        trv = [t for t in nights if t['cohort'] in POOL and S.fold_of(t['cohort'], t['id']) != a.fold]
    else:   # their protocol: per database >= 50 % of subjects held out for test, the rest training / validation
        test = [t for t in nights if h01('v54u-fid-test', subject_of(t['cohort'], t['id'])) < 0.5]
        trv = [t for t in nights if h01('v54u-fid-test', subject_of(t['cohort'], t['id'])) >= 0.5]
    val = [t for t in trv if h01('v54u-val', subject_of(t['cohort'], t['id'])) < 0.10]
    train = [t for t in trv if h01('v54u-val', subject_of(t['cohort'], t['id'])) >= 0.10]
    if a.smoke and not val: val, train = trv[::3], [t for i, t in enumerate(trv) if i % 3]   # smoke only: too few subjects for a 10 % split
    if not train or not val or not test: raise SystemExit(f'unet54: {len(train)} train / {len(val)} val / {len(test)} test nights — refusing')
    if {subject_of(t['cohort'], t['id']) for t in train} & {subject_of(t['cohort'], t['id']) for t in test}: raise SystemExit('unet54: a subject is in train and test — refusing')
    t0 = time.time(); P = {id(t): prep(t) for t in train + val + test}
    long_n = sum(1 for t in train if t['n'] * EP > L12)
    log(f'device {dev}; {len(train)} train / {len(val)} val / {len(test)} test nights; {long_n} training nights > 12 h truncated; prep {time.time() - t0:.0f} s')
    model = UNet(a.dropout, a.width).to(dev); opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    log(f'{sum(p.numel() for p in model.parameters()) / 1e6:.2f} M parameters')
    best, best_ep, bad_lr, hist, state = float('inf'), -1, 0, [], None
    amp = torch.autocast(device_type=dev.type, dtype=torch.bfloat16) if (a.amp and dev.type == 'cuda') else torch.autocast(device_type='cpu', enabled=False)

    def loss_over(items, train_mode):
        model.train(train_mode); tot, n = 0.0, 0
        order = rng.permutation(len(items)) if train_mode else np.arange(len(items))
        for i in range(0, len(items), a.batch):
            x, tg = batch([P[id(items[j])] for j in order[i:i + a.batch]], L12); x, tg = x.to(dev), tg.to(dev)
            with torch.set_grad_enabled(train_mode), amp:
                lo = Fn.cross_entropy(model(x).float(), tg, ignore_index=-1, reduction='sum'); m = int((tg >= 0).sum())
            if train_mode and m:
                opt.zero_grad(); (lo / m).backward(); opt.step()
            tot += lo.item(); n += m
        return tot / max(n, 1)

    for ep in range(a.max_epochs):
        te = time.time(); tl = loss_over(train, True); vl = loss_over(val, False)
        hist.append({'epoch': ep, 'train_loss': round(tl, 5), 'val_loss': round(vl, 5), 'lr': opt.param_groups[0]['lr'], 's': round(time.time() - te, 1)})
        if vl < best - 1e-6:
            best, best_ep, bad_lr = vl, ep, 0; state = {k: v.detach().clone().cpu() for k, v in model.state_dict().items()}
        else:
            bad_lr += 1
            if bad_lr >= 15:
                for g in opt.param_groups: g['lr'] *= 0.5
                bad_lr = 0
        log(f'epoch {ep}: train {tl:.4f} val {vl:.4f} (best {best:.4f} @ {best_ep}) lr {opt.param_groups[0]["lr"]:.2e} {time.time() - te:.0f} s')
        if ep - best_ep >= 45: log('early stop (45 epochs without validation improvement)'); break
    model.load_state_dict(state); model.eval()
    torch.save(state, os.path.join(a.out, name + '.pt'))
    if a.save_proba: os.makedirs(a.save_proba, exist_ok=True)
    per = {}
    for t in test:
        p = epoch_proba(model, P[id(t)][0], dev); y = t['y'][:len(p)].astype(np.int64)
        if len(p) != t['n']: log(f'length mismatch on one night ({len(p)} vs {t["n"]}) — not saved'); continue
        if a.save_proba: np.save(os.path.join(a.save_proba, f"{t['cohort']}~{t['id']}.npy"), p)
        per.setdefault(t['cohort'], np.zeros((K, K), np.int64)); per[t['cohort']] += conf(y, p.argmax(1))
    res = {c: round(float(kappa(M)), 4) for c, M in sorted(per.items())}
    pool = [c for c in res if c not in BLIND]
    out = {'job': name, 'protocol': a.protocol, 'fold': a.fold, 'dropout': a.dropout, 'best_val_loss': round(best, 5), 'best_epoch': best_ep,
           'epochs_run': len(hist), 'history': hist, 'kappa_per_cohort_argmax': res,
           'kappa_pool_argmax': round(float(kappa(sum(per[c] for c in pool))), 4) if pool else None,
           'n_train': len(train), 'n_val': len(val), 'n_test': len(test), 'train_nights_truncated': long_n, 'smoke': bool(a.smoke), 'width': a.width,
           'max_gpu_mem_gb': round(torch.cuda.max_memory_allocated() / 2 ** 30, 2) if dev.type == 'cuda' else None}
    json.dump(out, open(os.path.join(a.out, name + '.json'), 'w'), indent=1)
    log(f'done: per-cohort κ (argmax, fold-level, NOT the read) {res}')


def selftest():
    m = UNet(0.25); x = torch.zeros(2, 1, NS, 4000)
    assert m(x).shape == (2, K, 4000), m(x).shape
    sig = np.random.default_rng(0).normal(size=(NS, 95 * EP)).astype(np.float16)
    p = epoch_proba(m.eval(), sig, torch.device('cpu')); assert p.shape == (95, K) and np.allclose(p.sum(1), 1, atol=1e-3)
    x, tg = batch([(sig, np.ones(sig.shape[1], bool), np.zeros(95, np.int8))], 4000); assert tg[0, 95 * EP:].eq(-1).all() and tg[0, :95 * EP].eq(0).all()
    assert subject_of('shhs2', 'shhs2-1') == subject_of('shhs', 'shhs1-1')
    z = zs(np.r_[np.full(700, 90.0) + np.arange(700) % 3, [np.nan] * 5]); assert np.isnan(z[-1]) and abs(np.nanmean(z)) < 1e-9
    for w, lo, hi in ((0.5, 0.9, 1.4), (0.25, 0.2, 0.4)):
        mw = UNet(0.25, w); n = sum(p_.numel() for p_ in mw.parameters()) / 1e6
        assert mw(torch.zeros(1, 1, NS, 4000)).shape == (1, K, 4000) and lo < n < hi, (w, n)
        print(f'width {w:g}: {n:.2f} M parameters')
    print(f'unet54 selftest ok ({sum(p_.numel() for p_ in m.parameters()) / 1e6:.2f} M parameters)')


if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest(); sys.exit(0)
    main()
