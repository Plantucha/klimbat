#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# wave95.py -- run record 95.6 (arm A1 of the body-signal push): a stage net on the heart WAVEFORM.
# The present "raw" heart nets read a 1 Hz series; this net reads the ECG itself, 128 Hz, 30 s epochs, end to end:
# a small convolution encoder per epoch (one vector per epoch), then the SAME sequence head, fold hash, inner-validation rule and
# posterior format as seqnet63.py (imported, not copied). Open corpora with a stored waveform only. No blind cohort is named.
#   wave95.py selftest
#   wave95.py prep --cohorts a,b            label-free: prepared waveform -> <WC>/<cohort>~<id>.npy (float16, epochs x 3840)
#   wave95.py fit  --cohorts a,b --fold k --seed 1 --save-proba DIR [--passes 24] [--device cuda]
# The night list, labels and epoch counts are those of the feature arm: seqnet63.load(cache, cohorts, 'ecg2r+rsp').
import argparse, json, os, sys, time, math
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seqnet63 as S

FS = 128; EP = 30 * FS; K = 4
PREP = './scratch/prep'; WC = './scratch/wave95'; CACHE = './cache'
CROP = 384; NB = 4; CHUNK = 512

def say(s): print(f'[{time.strftime("%H:%M:%S")}] wave95: {s}', flush=True)

def to128(x, fs):
    """Label-free: non-finite -> 0, polyphase resample to 128 Hz (zero phase), 0.5 Hz high-pass (zero phase),
    divide by the night's 99th percentile of |x|, clip to +-4."""
    from scipy.signal import resample_poly, butter, sosfiltfilt
    from fractions import Fraction
    x = np.nan_to_num(np.asarray(x, np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    fr = Fraction(FS) / Fraction(repr(float(fs)))   # exact for a rate with decimals (199.7 Hz -> 1280/1997)
    y = resample_poly(x, fr.numerator, fr.denominator) if fr != 1 else x
    y = sosfiltfilt(butter(2, 0.5, 'highpass', fs=FS, output='sos'), y)
    q = float(np.percentile(np.abs(y), 99))
    return np.clip(y / q, -4, 4) if q > 0 else y

def cut(y, n):
    """Epoch i = samples [i*EP, (i+1)*EP). The stored signals start on the stage grid and last exactly 30 n seconds;
    a resampled length within one second of n*EP is trimmed or zero-padded, anything else is refused."""
    need = n * EP
    if abs(len(y) - need) > FS: raise ValueError(f'length {len(y)} against {need}')
    if len(y) < need: y = np.concatenate([y, np.zeros(need - len(y))])
    return y[:need].reshape(n, EP)

OPEN = './open-datasets'; EDFC = {'ucddb': ('.rec', r'^ecg$'), 'capslpdb': ('.edf', r'ecg')}
def prep_dir(c):
    for d in (os.path.join(PREP, f'{c}-prep'), os.path.join('.', f'{c}-prep')):
        if os.path.isdir(d): return d
    raise SystemExit(f'wave95: no prepared folder for {c}')

def edf_header(path):
    with open(path, 'rb') as f:
        h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); hl = int(h[184:192]); t = h[176:184].decode()
        H = f.read(ns * 256)
    g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
    o = ns * (16 + 80 + 8); fl = lambda k: [float(x) for x in g(o + ns * 8 * k, 8)]
    nsamp = [int(x) for x in g(o + ns * 32 + ns * 80, 8)]; rec = sum(nsamp); have = (os.path.getsize(path) - hl) // (2 * rec)
    return dict(path=path, startSec=int(t[0:2]) * 3600 + int(t[3:5]) * 60 + int(t[6:8]), nrec=have if nrec < 0 else min(nrec, have), dur=dur, hl=hl,
                lab=g(0, 16), pmin=fl(0), pmax=fl(1), dmin=fl(2), dmax=fl(3), nsamp=nsamp, rec=rec)

def edf_column(h, rx):
    import re
    ks = [i for i, l in enumerate(h['lab']) if re.search(rx, l, re.I)]
    if not ks: return None, None
    k = ks[0]; off = sum(h['nsamp'][:k]); mm = np.memmap(h['path'], dtype='<i2', mode='r', offset=h['hl'], shape=(h['nrec'], h['rec']))
    x = np.array(mm[:, off: off + h['nsamp'][k]]).reshape(-1).astype(np.float64); del mm
    if h['dmax'][k] != h['dmin'][k]: x = (x - h['dmin'][k]) * (h['pmax'][k] - h['pmin'][k]) / (h['dmax'][k] - h['dmin'][k]) + h['pmin'][k]
    return x, h['nsamp'][k] / h['dur']

def grid_offset(lines, startSec):
    """The stage grid of a CAP scoring text against the EDF start, the rule of the lab loader (run record 52.8): the residue modulo
    30 s of the earliest SLEEP- row. Reads row TIMES only, never a stage code. None when the rows disagree or there is none."""
    import re
    col = None; offs = []
    for line in lines:
        c = line.split('\t')
        if col is None:
            if re.match(r'^Sleep Stage', c[0], re.I):
                f = lambda rx: next((i for i, hname in enumerate(c) if re.match(rx, hname, re.I)), -1); col = (f(r'^Time'), f(r'^Event'))
            continue
        t, ev = col
        if t < 0 or ev < 0 or t >= len(c) or ev >= len(c) or not c[ev].startswith('SLEEP-') or not re.match(r'^\d{1,2}[:.]\d\d[:.]\d\d$', c[t]): continue
        hh, mm, ss = map(int, re.split(r'[:.]', c[t])); off = hh * 3600 + mm * 60 + ss - startSec
        if off < -43200: off += 86400
        offs.append(off)
    if not offs: return None
    g = min(offs) % 30
    return g if all(o % 30 == g for o in offs) else None

def edf_wave(c, nid, n):
    """ucddb: epochs count from the recording start. capslpdb: from the grid offset. Returns the n*30 s of ECG on the stage grid
    (zero-padded at the end when the lead is shorter), its rate, and the seconds padded."""
    ext, rx = EDFC[c]; h = edf_header(os.path.join(OPEN, c, nid + ext)); x, fs = edf_column(h, rx)
    if x is None: raise ValueError('no heart lead')
    g = 0
    if c == 'capslpdb':
        g = grid_offset(open(os.path.join(OPEN, c, nid + '.txt'), encoding='latin-1').read().splitlines(), h['startSec'])
        if g is None: raise ValueError('no grid')
    a = int(round(g * fs)); need = int(round(n * 30 * fs)); seg = x[a:a + need]; short = need - len(seg)
    if short > 0: seg = np.concatenate([seg, np.zeros(short)])
    return seg, fs, max(0, short) / fs

def nights_of(cohorts):
    S.GROUP_SUBJECTS = True
    return S.load(CACHE, cohorts, 'ecg2r+rsp')

def prep(cohorts):
    os.makedirs(WC, exist_ok=True)
    for c in cohorts:
        done = bad = 0; worst = 0.0; padn = 0; padmax = 0.0
        for t in nights_of([c]):
            out = os.path.join(WC, f"{c}~{t['id']}.npy")
            if os.path.exists(out): done += 1; continue
            try:
                if c in EDFC:
                    x, fs, short = edf_wave(c, str(t['id']), int(t['n'])); padn += int(short > 1); padmax = max(padmax, short)
                else:
                    stem = os.path.join(prep_dir(c), str(t['id'])); m = json.load(open(stem + '.json')); fs = float(m['ecg_fs'])
                    if int(m['n']) != int(t['n']): bad += 1; continue
                    x = np.fromfile(stem + '.ecg.f32', dtype=np.float32)
                worst = max(worst, float(1 - np.isfinite(x).mean())); e = cut(to128(x, fs), int(t['n']))
            except (ValueError, OSError): bad += 1; continue
            np.save(out + '.tmp.npy', e.astype(np.float16)); os.replace(out + '.tmp.npy', out); done += 1
        say(f'prep {c}: {done} nights cached, {bad} refused, largest non-finite share {worst:.4f}' + (f', {padn} nights padded at the end by more than 1 s (longest {padmax:.0f} s)' if c in EDFC else ''))

class Enc(nn.Module):
    def __init__(self, ch=64):
        super().__init__()
        def cb(i, o, k, st): return nn.Sequential(nn.Conv1d(i, o, k, stride=st, padding=k // 2), nn.GroupNorm(8, o), nn.GELU())
        self.net = nn.Sequential(cb(1, 16, 9, 4), cb(16, 32, 7, 4), cb(32, 64, 7, 4), cb(64, 64, 5, 2)); self.fc = nn.Linear(128, ch)
    def forward(self, x):                       # x: N x EP -> N x ch
        h = self.net(x.unsqueeze(1)); return self.fc(torch.cat([h.mean(-1), h.amax(-1)], 1))

class WaveNet(nn.Module):
    def __init__(self): super().__init__(); self.enc = Enc(); self.seq = S.SeqNet(64)
    def forward(self, x):                       # x: B x T x EP -> B x T x K logits
        B, T, _ = x.shape; flat = x.reshape(B * T, -1); pad = (-B * T) % CHUNK   # whole chunks only: one input shape for the encoder
        if pad: flat = torch.cat([flat, flat.new_zeros(pad, flat.shape[1])], 0)
        e = torch.cat([self.enc(flat[i:i + CHUNK]) for i in range(0, B * T + pad, CHUNK)], 0)[:B * T]
        return self.seq(e.reshape(B, T, -1))

def wave(t): return np.load(os.path.join(WC, f"{t['cohort']}~{t['id']}.npy"), mmap_mode='r')

def fit(a):
    S.GROUP_SUBJECTS = True
    cohorts = a.cohorts.split(','); nights = nights_of(cohorts)
    miss = [t for t in nights if not os.path.exists(os.path.join(WC, f"{t['cohort']}~{t['id']}.npy"))]
    if miss and a.allow_missing < 0: raise SystemExit(f'wave95: {len(miss)} listed night(s) have no cached waveform -- refusing (a silent drop reads as a result)')
    if miss:   # --allow-missing N: exactly N nights without a waveform are named in the pre-statement and left out, stated in the log
        if len(miss) != a.allow_missing: raise SystemExit(f'wave95: {len(miss)} night(s) without a waveform, {a.allow_missing} allowed -- refusing')
        gone = {id(t) for t in miss}; nights = [t for t in nights if id(t) not in gone]; say(f'{len(miss)} listed night(s) without a waveform left out, as allowed')
    rng = np.random.default_rng(a.seed); torch.manual_seed(a.seed)
    test = [t for t in nights if S.fold_of(t['cohort'], t['id']) == a.fold]; train = [t for t in nights if S.fold_of(t['cohort'], t['id']) != a.fold]
    rng.shuffle(train); nval = max(50, len(train) // 10); val, fitn = train[:nval], train[nval:]
    if not fitn or not test: raise SystemExit('wave95: empty fit or test list')
    say(f'fold {a.fold}: train {len(fitn)} / inner-val {len(val)} / test {len(test)} nights')
    logT, logPrior = S.transitions(train)
    dev = torch.device(a.device); model = WaveNet().to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-2)
    spp = math.ceil(len(fitn) / NB); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=a.passes * spp, pct_start=0.15)
    def predict(items):
        model.eval(); out = {}
        with torch.no_grad():
            for t in items:
                x = torch.from_numpy(np.asarray(wave(t), dtype=np.float32)).unsqueeze(0).to(dev)
                out[id(t)] = torch.softmax(model(x), -1)[0].cpu().numpy()
        return out
    def val_kappa():
        P = predict(val); return S.kappa(sum(S.confusion(t['y'], S.viterbi(P[id(t)], logT, logPrior)) for t in val))
    best, best_state = -1, None
    for ep in range(a.passes):
        model.train(); tot = 0.0; nb = 0; order = rng.permutation(len(fitn))
        for i in range(0, len(order), NB):
            sel = [fitn[j] for j in order[i:i + NB]]; T = min(CROP, max(t['n'] for t in sel))
            X = np.zeros((len(sel), T, EP), np.float32); Y = np.full((len(sel), T), -1, np.int64)
            for b, t in enumerate(sel):
                s0 = int(rng.integers(0, max(1, t['n'] - T + 1))); m = min(T, t['n'] - s0)
                X[b, :m] = wave(t)[s0:s0 + m]; Y[b, :m] = t['y'][s0:s0 + m]
            loss = F.cross_entropy(model(torch.from_numpy(X).to(dev)).reshape(-1, K), torch.from_numpy(Y).to(dev).reshape(-1), ignore_index=-1)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); tot += loss.item(); nb += 1
        vk = val_kappa(); say(f'pass {ep + 1}/{a.passes} loss {tot / nb:.4f} inner-val kappa {vk:.4f}')
        if vk > best: best, best_state = vk, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state); P = predict(test); os.makedirs(a.save_proba, exist_ok=True)
    for t in test:
        if P[id(t)].shape != (t['n'], K) or not np.isfinite(P[id(t)]).all(): raise SystemExit('wave95: bad posterior')
        np.save(os.path.join(a.save_proba, f"{t['cohort']}~{t['id']}.npy"), P[id(t)].astype(np.float16))
    if a.save_model: torch.save({'state': best_state, 'meta': {'cohorts': a.cohorts, 'fold': a.fold, 'seed': a.seed, 'passes': a.passes}}, a.save_model)
    say(f'done: {len(test)} held-out nights written (exit 0)')

def infer(a):
    """Label-free: every <name>.npy (epochs x 3840) of --wave-dir -> the mean posterior of the listed models. Loads no label."""
    dev = torch.device(a.device); nets = []
    for p in a.models.split(','):
        m = WaveNet(); m.load_state_dict(torch.load(p, map_location='cpu', weights_only=True)['state'], strict=True); nets.append(m.to(dev).eval())
    os.makedirs(a.save_proba, exist_ok=True); done = 0
    for f in sorted(os.listdir(a.wave_dir)):
        if not f.endswith('.npy') or os.path.exists(os.path.join(a.save_proba, f)): continue
        x = np.load(os.path.join(a.wave_dir, f), mmap_mode='r')
        if x.ndim != 2 or x.shape[1] != EP: raise SystemExit(f'wave95 infer: {f} is not epochs x {EP}')
        with torch.no_grad():
            xt = torch.from_numpy(np.asarray(x, dtype=np.float32)).unsqueeze(0).to(dev); P = sum(torch.softmax(m(xt), -1)[0] for m in nets) / len(nets)
        P = P.cpu().numpy()
        if not np.isfinite(P).all(): raise SystemExit('wave95 infer: bad posterior')
        np.save(os.path.join(a.save_proba, f), P.astype(np.float16)); done += 1
    say(f'infer: {done} nights written with {len(nets)} model(s) (exit 0)')

def selftest():
    ok = True
    def chk(name, c):
        nonlocal ok; ok = ok and bool(c); print(('PASS ' if c else 'FAIL ') + name)
    for fs in (200.0, 250.0, 256.0, 500.0, 128.0, 199.7, 199.9):
        secs = 120; tt = np.arange(int(round(secs * fs))) / fs; x = np.sin(2 * np.pi * 10 * tt); k0 = int(47.25 * fs); x[k0] += 2.5 * fs / FS   # the spike stays under the clip
        y = to128(x, fs); f = np.fft.rfftfreq(len(y), 1 / FS); pk = f[np.argmax(np.abs(np.fft.rfft(y - y.mean())))]
        chk(f'resample {fs:.1f} Hz: length {len(y)} = {secs * FS}', abs(len(y) - secs * FS) <= 1)
        chk(f'resample {fs:.0f} Hz: 10 Hz stays 10 Hz ({pk:.2f})', abs(pk - 10) < 0.1)
        chk(f'resample {fs:.1f} Hz: a spike at {k0 / fs:.3f} s stays there ({np.argmax(np.abs(y)) / FS:.3f} s)', abs(np.argmax(np.abs(y)) / FS - k0 / fs) <= 1.5 / FS)
        chk(f'resample {fs:.0f} Hz: clipped to 4 and finite', np.isfinite(y).all() and np.abs(y).max() <= 4)
    y = np.repeat(np.arange(7), EP).astype(float); e = cut(y, 7)
    chk('cut: row i holds epoch i only', all((e[i] == i).all() for i in range(7)) and e.shape == (7, EP))
    chk('cut: one missing second is padded', cut(y[:-FS], 7).shape == (7, EP))
    try: cut(y[:-2 * FS], 7); chk('cut: two missing seconds are refused', False)
    except ValueError: chk('cut: two missing seconds are refused', True)
    x = np.sin(np.arange(4000) / 9.0); x[100:120] = np.nan; chk('non-finite samples become finite', np.isfinite(to128(x, 128.0)).all())
    torch.manual_seed(0); m = WaveNet(); X = torch.randn(2, 5, EP); o = m(X)
    chk(f'net: output {tuple(o.shape)} = (2, 5, 4)', tuple(o.shape) == (2, 5, K))
    o.sum().backward(); chk('net: every weight has a gradient', all(p.grad is not None for p in m.parameters()))
    m.eval()
    with torch.no_grad():
        X2 = X.clone(); X2[0, 3] += 1.0; d = (m(X2) - m(X)).abs().sum(-1)
    chk('net: night 1 does not change when night 0 changes', float(d[1].max()) == 0.0)
    chk('net: night 0 changes', float(d[0].max()) > 0)
    hd = ['x', 'Sleep Stage\tPosition\tTime [hh:mm:ss]\tEvent\tDuration[s]\tLocation']
    rows = lambda ts: hd + [f'S2\tSupine\t{t}\tSLEEP-S2\t30\tx' for t in ts] + ['S2\tSupine\t22:10:05\tMCAP-A1\t4\tx']
    chk('grid: rows on the EDF grid give 0', grid_offset(rows(['22:10:00', '22:10:30']), 22 * 3600 + 9 * 60) == 0)
    chk('grid: rows 7 s off give 7', grid_offset(rows(['22:10:07', '22:10:37']), 22 * 3600 + 9 * 60) == 7)
    chk('grid: past midnight', grid_offset(rows(['00:00:12', '00:00:42']), 23 * 3600 + 59 * 60) == 12)
    chk('grid: rows that disagree give none', grid_offset(rows(['22:10:07', '22:10:40']), 22 * 3600 + 9 * 60) is None)
    chk('grid: dotted times are read', grid_offset(rows(['22.10.07']), 22 * 3600 + 9 * 60) == 7)
    import tempfile, types
    with tempfile.TemporaryDirectory() as td:
        torch.save({'state': m.state_dict(), 'meta': {}}, td + '/m.pt'); np.save(td + '/a~n1.npy', X[0].numpy().astype(np.float16)); os.makedirs(td + '/w'); os.replace(td + '/a~n1.npy', td + '/w/a~n1.npy')
        infer(types.SimpleNamespace(device='cpu', models=td + '/m.pt', save_proba=td + '/o', wave_dir=td + '/w'))
        with torch.no_grad(): ref = torch.softmax(m(torch.from_numpy(X[0].numpy().astype(np.float16).astype(np.float32)).unsqueeze(0)), -1)[0].numpy()
        chk('infer: a saved model gives the same posterior', np.abs(np.load(td + '/o/a~n1.npy').astype(np.float32) - ref).max() < 2e-3)
    S.GROUP_SUBJECTS = True
    chk('folds: two nights of one subject share a fold', S.fold_of('aauwss', 'aauwss-13_1') == S.fold_of('aauwss', 'aauwss-13_2'))
    print(f'parameters: encoder {sum(p.numel() for p in m.enc.parameters())}, sequence head {sum(p.numel() for p in m.seq.parameters())}')
    print('SELFTEST ' + ('PASS' if ok else 'FAIL')); return 0 if ok else 1

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest': sys.exit(selftest())
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['prep', 'fit', 'infer']); ap.add_argument('--cohorts', default='')
    ap.add_argument('--allow-missing', type=int, default=-1); ap.add_argument('--save-model', default=None); ap.add_argument('--models', default=None); ap.add_argument('--wave-dir', default=None)
    ap.add_argument('--fold', type=int, default=0); ap.add_argument('--seed', type=int, default=1); ap.add_argument('--passes', type=int, default=24)
    ap.add_argument('--save-proba', default=None); ap.add_argument('--device', default='cpu'); a = ap.parse_args()
    if a.mode == 'prep': prep(a.cohorts.split(','))
    elif a.mode == 'infer':
        if not (a.models and a.wave_dir and a.save_proba): raise SystemExit('wave95 infer: --models, --wave-dir and --save-proba are required')
        infer(a)
    else:
        if not a.save_proba: raise SystemExit('wave95 fit: --save-proba is required')
        fit(a)
