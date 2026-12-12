#!/usr/bin/env python3
# clinic_lines.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""From input tables and the released weight files to the posteriors of a line, one night at a time.

    python reproducibility/clinic_lines.py --tables <folder> --weights <folder> --out <folder>
                                           [--lines LINE,LINE,...] [--waves <folder>] [--limit N] [--members]

--tables   one folder of input tables as loader/build-cache.mjs writes them: <id>.<tag>.json and <id>.<tag>.f32.
           Tags read: oxy1 and u54 (oximeter line); ecg2r, rsp and e70 (heart line); ecg2r (strap line);
           l72 and g72 (EEG network line); l72 (EEG formula and smallest EEG network).
--weights  the unpacked release archives, the folder that holds MANIFEST.json. A member is the mean of ALL its
           weight files: the script stops when a folder does not hold exactly the files that MANIFEST.json lists
           for it. It does not check their checksums; `networks/check_networks.py --weights` does.
--out      one folder per line is written into it: <out>/<line>/<id>.post.f32, Float32, epochs x 4
           (wake, light, deep, REM). This is the form that evaluation/score.py reads.
--lines    of: oximeter, body, heart, strap, eeg, eeg-formula, eeg-small. Without the option every line is
           formed whose tables are in --tables. A line named here that is not formed, and a line with no night
           written, give exit code 1.
--waves    a folder of <id>.npy, epochs x 3840: one ECG lead after networks/klimbat_nets.prepare_wave. The heart
           and strap lines need it; clinic_waves.py makes it for the clinic set. Without it these two lines
           are not formed.
--limit    the first N nights by name (a trial)
--members  also write the mean of each member (feature networks, raw-seconds networks, waveform networks) to
           <out>/members/<member>/, to compare a member with the table of networks/README.md

What it does. Every network scores each night ALONE (klimbat_nets.posterior and raw_posterior). A member is the
plain mean of its files; a line is formed as networks/README.md says:
    oximeter (F + R) / 2        heart (M + W) / 2 with M = (F + R) / 2
    strap    (F + W) / 2        body  (M + O) / 2, O = the oximeter line
    eeg      (F + R) / 2, F = the 25 feature networks on table l72, R = the 15 raw-signal networks on table g72
    eeg-formula   the closed-form stager formulas/eeg/eeg-two-pass-f4-mix-2026-11-24.json on table l72
    eeg-small     the smallest EEG network networks/small-net/small-net.safetensors on table l72
So the figures to compare are those of nights scored alone
(pre-statements/2026-12-06-nights-scored-alone.result.md), not the batched figures of the first tables.

The EEG formula and the smallest EEG network are files of this repository; they need no release archive.
An epoch with no measured EEG gets a posterior as every other epoch does: this script marks nothing as not
scored. `stages()` of the evaluators does that.

This script reads no human stage: of a table's .json it parses only the part before "labels". It computes no
score. The last lines it prints are the score.py commands. A night that lacks a table of the line, or whose
tables disagree on the number of epochs, is left out and counted.

Needs numpy and torch. On a processor a night takes a few seconds for all four lines and the 994 clinic nights
under an hour; it held about 7 GB of memory in my trial. Not a medical device."""
import glob, json, os, re, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'networks'))

LINES = ('oximeter', 'body', 'heart', 'strap', 'eeg', 'eeg-formula', 'eeg-small')
NEEDS = {'oximeter': ('O',), 'body': ('M', 'O'), 'heart': ('M', 'W'), 'strap': ('S', 'W'), 'eeg': ('E',), 'eeg-formula': ('EX',), 'eeg-small': ('ES',)}
TAGS = {'O': ('oxy1', 'u54'), 'M': ('ecg2r', 'rsp', 'e70'), 'S': ('ecg2r',), 'W': (), 'E': ('l72', 'g72'), 'EX': ('l72',), 'ES': ('l72',)}
TAG_OF_LINE = {'oximeter': 'oxy1', 'body': 'ecg2r', 'heart': 'ecg2r', 'strap': 'ecg2r', 'eeg': 'l72', 'eeg-formula': 'l72', 'eeg-small': 'l72'}
# the series of a per-second table, in the order the networks read them
SERIES = {'u54': ('spo2', 'pulse'), 'e70': ('ihr', 'ramp', 'resp'), 'g72': ('delta', 'theta', 'alpha', 'sigma', 'beta', 'gamma')}
FORMULA = 'eeg-two-pass-f4-mix-2026-11-24.json'


def head(path):
    """The .json of a table without its human stages: the text before "labels" is all that is parsed."""
    s = open(path, encoding='utf-8').read(); i = s.find(',"labels"')
    if i < 0:
        m = json.loads(s)
        if 'labels' in m: raise SystemExit('%s: "labels" is not where the loader writes it; refusing to parse it' % path)
        return m
    return json.loads(s[:i] + '}')


def table(folder, nid, tag):
    """(values n x k with NaN = not measured, names) or None when the night has no table of this tag."""
    j = os.path.join(folder, '%s.%s.json' % (nid, tag))
    if not os.path.exists(j): return None
    m = head(j)
    if m.get('skipped'): return None
    X = np.fromfile(j[:-5] + '.f32', '<f4')
    if X.size != m['n'] * m['k']: raise SystemExit('%s: %d values, expected %d x %d' % (j, X.size, m['n'], m['k']))
    return X.reshape(m['n'], m['k']), m['names']


def feature_input(folder, nid, tags, config):
    """The tables of the tags side by side, the dropped columns removed, checked against the inputs of config.json."""
    parts = [table(folder, nid, t) for t in tags]
    if any(p is None for p in parts): return None
    if len({len(p[0]) for p in parts}) != 1: return None
    X = np.concatenate([p[0] for p in parts], 1); names = [n for p in parts for n in p[1]]
    drop = config.get('dropped_input_pattern')
    keep = [i for i, n in enumerate(names) if not (drop and re.search(drop, n))]
    if [names[i] for i in keep] != config['inputs']:
        raise SystemExit('night %s: the columns of %s are not the inputs of config.json (%d against %d)' % (nid, '+'.join(tags), len(keep), len(config['inputs'])))
    return X[:, keep]


def series(folder, nid, tag, count, scale):
    """The first `count` per-second series of a per-second table, each scaled per night. Returns (count x seconds, epochs)."""
    t = table(folder, nid, tag)
    if t is None: return None
    X = t[0]
    if X.shape[1] < count * 30: raise SystemExit('night %s: table %s has %d columns, under %d x 30' % (nid, tag, X.shape[1], count))
    want = ['sec.%s.s%02d' % (nm, k) for nm in SERIES[tag][:count] for k in range(30)]
    if len(SERIES[tag]) < count or list(t[1][:len(want)]) != want:
        raise SystemExit('night %s: the first %d columns of table %s are not the series %s, second by second' % (nid, count * 30, tag, ', '.join(SERIES[tag][:count])))
    return np.stack([scale(X[:, c * 30:(c + 1) * 30].reshape(-1).astype(np.float64)) for c in range(count)]), len(X)


def main():
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    tables, weights, out = opt('--tables'), opt('--weights'), opt('--out')
    if not (tables and weights and out): print(__doc__); return 2
    import torch
    import klimbat_nets as N
    torch.set_num_threads(int(opt('--threads', '4')))
    waves = opt('--waves'); limit = int(opt('--limit', '0')); members = '--members' in a
    lines = [l for l in opt('--lines', ','.join(LINES)).split(',') if l]; asked = '--lines' in a; not_formed = []
    for l in lines:
        if l not in LINES: raise SystemExit('unknown line "%s"; the lines are %s' % (l, ', '.join(LINES)))
    if not waves:
        left = [l for l in lines if 'W' in NEEDS[l]]; lines = [l for l in lines if 'W' not in NEEDS[l]]
        if left: print('no --waves folder: not formed: %s' % ', '.join(left)); not_formed += left
    have = {t for k in TAGS for t in TAGS[k] if glob.glob(os.path.join(tables, '*.%s.json' % t))}
    left = [l for l in lines if any(t not in have for k in NEEDS[l] for t in TAGS[k])]; lines = [l for l in lines if l not in left]
    if left: print('--tables holds no table of a tag they need: not formed: %s' % ', '.join(left)); not_formed += left
    need = {p for l in lines for p in NEEDS[l]}
    if not lines: print('nothing to form'); return 1

    if not os.path.exists(os.path.join(weights, 'MANIFEST.json')): raise SystemExit('no MANIFEST.json in %s: it says which weight files a member has' % weights)
    listed = [m['file'] for m in json.load(open(os.path.join(weights, 'MANIFEST.json'), encoding='utf-8'))['files']]

    def files(sub):
        f = sorted(glob.glob(os.path.join(weights, sub, '*.safetensors')))
        want = sorted(os.path.basename(p) for p in listed if os.path.dirname(p) == sub)
        if not want: raise SystemExit('MANIFEST.json lists no weight file in %s' % sub)
        if [os.path.basename(p) for p in f] != want:
            raise SystemExit('%s holds %d weight files; MANIFEST.json lists %d, and not the same names. A member is the mean of all its files: unpack the whole archive'
                             % (os.path.join(weights, sub), len(f), len(want)))
        return f
    cfg = lambda sub: json.load(open(os.path.join(weights, sub, 'config.json'), encoding='utf-8'))
    feat = lambda sub: (cfg(sub), [N.load_feature_net(p, cfg(sub)) for p in files(sub)])
    raw = lambda sub: [N.load_raw_net(p) for p in files(sub)]
    nets = {}
    if 'O' in need: nets['oF'] = feat('oximeter/feature-net'); nets['oR'] = raw('oximeter/raw-seconds-net')
    if 'M' in need: nets['hF'] = feat('heart/feature-net'); nets['hR'] = raw('heart/raw-seconds-net')
    if 'S' in need: nets['sF'] = feat('strap/feature-net')
    if 'W' in need: nets['W'] = [N.load_wave_net(p) for p in files('heart/waveform-net')]
    if 'E' in need: nets['eF'] = feat('eeg/feature-net'); nets['eR'] = raw('eeg/raw-signal-net')
    if 'EX' in need or 'ES' in need:
        sys.path.insert(0, os.path.join(HERE, '..', 'formulas', 'eeg'))
        import eeg_stage_ref as EF
        formula = json.load(open(os.path.join(HERE, '..', 'formulas', 'eeg', FORMULA), encoding='utf-8'))
        if [c.lower() for c in formula['classes']] != ['wake', 'light', 'deep', 'rem']: raise SystemExit('the classes of %s are not wake, light, deep, REM in this order' % FORMULA)
        eeg_names = list(formula['inputs']['names']) + ['time_of_night']
    if 'ES' in need: small = N.load_small_net(os.path.join(HERE, '..', 'networks', 'small-net', 'small-net.safetensors'))
    print('weight files loaded: ' + ', '.join('%s %d' % (k, len(v[1]) if isinstance(v, tuple) else len(v)) for k, v in sorted(nets.items())))

    ids = sorted({os.path.basename(f).split('.')[0] for f in glob.glob(os.path.join(tables, '*.json'))})
    if limit: ids = ids[:limit]
    for l in lines: os.makedirs(os.path.join(out, l), exist_ok=True)
    mean = lambda ps: np.mean(np.stack(ps), 0)

    def F(key, tags, nid):
        c, ns = nets[key]; X = feature_input(tables, nid, tags, c)
        if X is None: return None
        x = N.prepare_inputs(X, c['input_block_columns']) if c['presence_flags'] else None
        if x is None: raise SystemExit('config of %s has no presence flags: not a released feature network' % key)
        return mean([N.posterior(n, x) for n in ns])

    def R(key, tag, count, scale, nid):
        s = series(tables, nid, tag, count, scale)
        if s is None: return None
        return mean([N.raw_posterior(n, s[0]) for n in nets[key]])

    def W(nid):
        p = os.path.join(waves, nid + '.npy')
        if not os.path.exists(p): return None
        x = np.load(p, mmap_mode='r')
        if x.ndim != 2 or x.shape[1] != N.WAVE_EP: raise SystemExit('%s is not epochs x %d' % (p, N.WAVE_EP))
        x = np.asarray(x, np.float32); return mean([N.posterior(n, x) for n in nets['W']])

    def E36(nid):   # table l72 as the formula and the smallest network read it: the 35 EEG columns, then the position in the night
        t = table(tables, nid, 'l72')
        if t is None: return None
        if list(t[1]) != eeg_names: raise SystemExit('night %s: the columns of table l72 are not the inputs of %s' % (nid, FORMULA))
        return t[0]

    def pair(p, q):   # the plain mean of two members, or None when one is absent or their lengths differ
        return None if p is None or q is None or len(p) != len(q) else (p + q) / 2

    written = {l: 0 for l in lines}; left_out = {l: 0 for l in lines}; why = {}; t0 = time.time()
    for i, nid in enumerate(ids):
        part = {}; mem = {}
        if 'O' in need:
            mem['oximeter-F'] = F('oF', ['oxy1'], nid); mem['oximeter-R'] = R('oR', 'u54', 2, N.scale_plain, nid)
            part['O'] = pair(mem['oximeter-F'], mem['oximeter-R'])
        if 'M' in need:
            mem['heart-F'] = F('hF', ['ecg2r', 'rsp'], nid); mem['heart-R'] = R('hR', 'e70', 3, N.scale_robust, nid)
            part['M'] = pair(mem['heart-F'], mem['heart-R'])
        if 'S' in need: part['S'] = mem['strap-F'] = F('sF', ['ecg2r'], nid)
        if 'W' in need: part['W'] = mem['waveform'] = W(nid)
        if 'E' in need:
            mem['eeg-F'] = F('eF', ['l72'], nid); mem['eeg-R'] = R('eR', 'g72', 6, N.scale_robust, nid)
            part['E'] = pair(mem['eeg-F'], mem['eeg-R'])
        if 'EX' in need or 'ES' in need: X36 = E36(nid)
        if 'EX' in need: part['EX'] = None if X36 is None else np.asarray(EF.evaluate(formula, X36), np.float32)
        if 'ES' in need: part['ES'] = None if X36 is None else N.small_net_posterior(small[0], small[1], small[2], EF.prepare(X36))
        if members:
            for k, P in mem.items():
                if P is None: continue
                os.makedirs(os.path.join(out, 'members', k), exist_ok=True); P.astype('<f4').tofile(os.path.join(out, 'members', k, nid + '.post.f32'))
        for l in lines:
            p, q = (part[NEEDS[l][0]], part[NEEDS[l][-1]])
            P = p if len(NEEDS[l]) == 1 else pair(p, q)
            if P is None:
                miss = [t for k in NEEDS[l] for t in TAGS[k] if not os.path.exists(os.path.join(tables, '%s.%s.json' % (nid, t)))]
                r = 'no table ' + ', '.join(miss) if miss else 'a refused table, tables of unequal length, or no wave file'
                left_out[l] += 1; why[(l, r)] = why.get((l, r), 0) + 1; continue
            if not np.isfinite(P).all(): raise SystemExit('night %s, line %s: a posterior is not finite' % (nid, l))
            P.astype('<f4').tofile(os.path.join(out, l, nid + '.post.f32')); written[l] += 1
        if (i + 1) % 10 == 0 or i + 1 == len(ids): print('%d of %d nights, %.0f s' % (i + 1, len(ids), time.time() - t0), flush=True)
    for l in lines: print('line %-8s nights written %d, left out %d' % (l, written[l], left_out[l]))
    for (l, r), n in sorted(why.items()): print('  left out of %s, %d nights: %s' % (l, n, r))
    print('to score (this script read no human stage):')
    for l in lines:
        print('  python reproducibility/evaluation/score.py %s %s --tag %s' % (tables, os.path.join(out, l), TAG_OF_LINE[l]))
    empty = [l for l in lines if not written[l]]
    if empty: print('FAILED: no night written for: %s' % ', '.join(empty)); return 1
    if asked and not_formed: print('FAILED: named with --lines and not formed: %s' % ', '.join(not_formed)); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
