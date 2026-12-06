#!/usr/bin/env python3
# missing_signal.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""What the chain does when a sensor is absent, drops out, or sends a filler value.

    python tests/missing_signal.py

Every night here is synthetic: made in this file from a random number generator, no person behind it.
The oximeter nights are written as recording files and go through the real loader (loader/build-cache.mjs),
then through the oximeter formula. The heart nights are beat series and go through the heart feature code.

The rule under test: a value that was not measured is NaN in the table, never zero and never a filler.
Needs Python 3 with numpy, and Node.js 20 or later. Exit code 0 when every check holds."""
import atexit, importlib.util, json, os, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode = True
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N_EP = 480; SECS = N_EP * 30          # a night of 4 hours
GAP = (6000, 7800)                    # a drop-out of 30 minutes, seconds from the start
E0, E1 = GAP[0] // 30, GAP[1] // 30   # the epochs it covers
EDGE = 10                             # the longest window is 600 s: 10 epochs each side
CORE = slice(E0 + EDGE, E1 - EDGE)    # epochs whose every window lies inside the drop-out
TAIL = int(SECS * 0.6)                # the sensor comes off for good at 60 % of the night

bad = 0
def check(ok, text):
    global bad
    bad += not ok; print('  %-4s %s' % ('ok' if ok else 'FAIL', text))


def series():
    t = np.arange(SECS); r = np.random.RandomState(7)
    spo2 = np.round(95 + 1.5 * np.sin(2 * np.pi * t / 5400) + np.cumsum(r.randn(SECS)) * 0.02 - 4 * (r.rand(SECS) < 0.01))
    pulse = np.round(60 + 6 * np.sin(2 * np.pi * t / 5400 + 1) + 2 * np.sin(2 * np.pi * t / 20) + r.randn(SECS))
    return np.clip(spo2, 80, 100), np.clip(pulse, 40, 120)


def write_recording(path, chans):
    """A minimal EDF file: one sample a second for each channel, two decimals."""
    ns = len(chans); f = lambda s, n: str(s).ljust(n)[:n].encode('ascii')
    h = f('0', 8) + f('X X X X', 80) + f('Startdate X X X X', 80) + f('01.01.01', 8) + f('22.00.00', 8) + f(256 * (1 + ns), 8) + f('', 44) + f(SECS, 8) + f(1, 8) + f(ns, 4)
    for w, vals in ((16, [c[0] for c in chans]), (80, [''] * ns), (8, ['%'] * ns), (8, ['-327.68'] * ns), (8, ['327.67'] * ns), (8, ['-32768'] * ns), (8, ['32767'] * ns), (80, [''] * ns), (8, ['1'] * ns), (32, [''] * ns)):
        for v in vals: h += f(v, w)
    open(path, 'wb').write(h + np.stack([np.round(c[1] * 100).astype('<i2') for c in chans], 1).tobytes())


def cut(x, value, a, b):
    y = x.copy(); y[a:b] = value; return y


def same_bits(a, b):
    return bool((np.ascontiguousarray(a).view('<u4') == np.ascontiguousarray(b).view('<u4')).all())


def oximeter(tmp):
    print('oximeter: recording file -> loader -> table -> formula')
    src = os.path.join(tmp, 'src'); cache = os.path.join(tmp, 'cache'); os.makedirs(src)
    spo2, pulse = series()
    nights = {  # the loader reads this corpus layout: <id>.rec with channels SpO2 and Pulse, <id>_stage.txt
        'ucddb901': [('SpO2', spo2), ('Pulse', pulse)],                                            # complete
        'ucddb902': [('SpO2', spo2)],                                                              # no pulse channel
        'ucddb903': [('SpO2', spo2), ('Pulse', pulse * 0)],                                        # pulse channel all zero
        'ucddb904': [('SpO2', cut(spo2, 0, *GAP)), ('Pulse', cut(pulse, 0, *GAP))],                # drop-out sent as 0
        'ucddb905': [('SpO2', cut(spo2, 127, *GAP)), ('Pulse', cut(pulse, 255, *GAP))],            # drop-out sent as a filler
        'ucddb906': [('SpO2', cut(spo2, 0, TAIL, SECS)), ('Pulse', cut(pulse, 0, TAIL, SECS))],    # sensor off for the last 40 %
        'ucddb907': [('SpO2', spo2 * 0), ('Pulse', pulse)],                                        # oxygen channel all zero
        'ucddb908': [('Pulse', pulse)],                                                            # no oxygen channel
    }
    for k, ch in nights.items():
        write_recording(os.path.join(src, k + '.rec'), ch)
        open(os.path.join(src, k + '_stage.txt'), 'w').write('\n'.join(['2'] * N_EP) + '\n')
    r = subprocess.run(['node', os.path.join(ROOT, 'loader', 'build-cache.mjs'), '--cohort', 'ucddb', '--dir', src, '--cache', cache,
                        '--blocks', 'spo2,pulse', '--tag', 'oxy1', '--harmonize'], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); check(False, 'the loader ran'); return
    M, T = {}, {}
    for k in nights:
        M[k] = json.load(open(os.path.join(cache, 'ucddb', k + '.oxy1.json')))
        if 'skipped' not in M[k]: T[k] = np.fromfile(os.path.join(cache, 'ucddb', k + '.oxy1.f32'), '<f4').reshape(M[k]['n'], M[k]['k'])
    names = M['ucddb901']['names']; full = T['ucddb901']
    is_pulse = np.array([n.startswith('pulse.') for n in names]); is_spo2 = np.array([n.startswith('spo2.') for n in names])
    base = np.array([('@±' not in n and '-ctx' not in n and n != 'time_of_night') for n in names])   # a column of the epoch itself, not of its neighbours
    measured = lambda X: np.isfinite(X[:, base]).any(1)                                             # an epoch with at least one measured value

    check(len(names) == 256 and is_spo2.sum() == 135 and is_pulse.sum() == 120, 'a complete night gives 256 columns: 135 oxygen, 120 pulse, the position in the night')
    check(bool(measured(full).all()), 'a complete night has a measured value in every epoch')
    for k, what in (('ucddb902', 'no pulse channel'), ('ucddb903', 'a pulse channel that is zero all night')):
        check(k in T and bool(np.isnan(T[k][:, is_pulse]).all()), what + ': every pulse column is NaN')
        check(k in T and same_bits(T[k][:, is_spo2], full[:, is_spo2]), what + ': the oxygen columns are those of the complete night, bit for bit')
    check('ucddb904' in T and 'ucddb905' in T and same_bits(T['ucddb904'], T['ucddb905']), 'a drop-out sent as 0 and one sent as a filler (127 %, 255 /min) give the same table: neither is read as a value')
    X = T['ucddb904']
    check(bool(np.isnan(X[CORE][:, base]).all()), 'inside the drop-out every column of the epoch itself is NaN (%d columns, epochs %d to %d)' % (base.sum(), CORE.start, CORE.stop - 1))
    check(not measured(X)[CORE].any() and bool(measured(X)[:E0 - EDGE].all()) and bool(measured(X)[E1 + EDGE:].all()), 'so "no measured value in the epoch" finds the drop-out, and no epoch away from it')
    out = np.r_[0:E0 - EDGE, E1 + EDGE:N_EP]
    check(bool((np.isnan(X[out][:, base]) == np.isnan(full[out][:, base])).all()), 'away from the drop-out, a column is measured exactly where it is in the complete night')
    X6 = T.get('ucddb906')
    check(X6 is not None and bool(np.isnan(X6[TAIL // 30 + EDGE:][:, base]).all()) and bool(measured(X6)[:TAIL // 30 - EDGE].all()), 'sensor off for the last 40 %: the night is kept, the tail is NaN, the part before it is measured')
    check('skipped' in M['ucddb907'] and 'SpO2 valid 0 %' in M['ucddb907']['skipped'], 'an oxygen channel that is zero all night: the night is refused, with the reason written ("%s")' % M['ucddb907'].get('skipped'))
    check('skipped' in M['ucddb908'], 'no oxygen channel: the night is refused ("%s")' % M['ucddb908'].get('skipped'))

    d = os.path.join(ROOT, 'formulas', 'oximeter'); model = json.load(open(os.path.join(d, 'oxy-two-pass-f4-dis-2026-11-24.json')))
    spec = importlib.util.spec_from_file_location('oxy_ref', os.path.join(d, 'oxy_stage_ref.py')); ref = importlib.util.module_from_spec(spec); spec.loader.exec_module(ref)
    col = {n: j for j, n in enumerate(names)}; ix = [col[n] for n in model['inputs']['names']]
    P = {k: ref.evaluate(model, X[:, ix]) for k, X in T.items()}
    check(all(np.isfinite(p).all() and np.allclose(p.sum(1), 1, atol=1e-5) for p in P.values()), 'the formula gives four probabilities that sum to 1 for every epoch of every night, also where nothing was measured')
    F = full[:, ix].copy(); F[:, [j for j, n in enumerate(model['inputs']['names']) if n.startswith('pulse.')]] = np.nan
    check(bool((ref.evaluate(model, F) == P['ucddb902']).all()), 'a night with no pulse channel gets the same output as the complete night with its pulse columns set to NaN')
    p = P['ucddb904'][CORE]; st = ''.join('WLDR'[k] for k in p.argmax(1))
    print('  note the formula still names a stage inside the drop-out: here "%s" for all %d epochs, top probability %.2f to %.2f.' % (''.join(sorted(set(st))), len(st), p.max(1).min(), p.max(1).max()))
    print('       It has no evidence there. stages() of the reference evaluators marks such an epoch "-", not scored.')
    s = ref.stages(model, T['ucddb904'][:, ix]); s0 = ref.stages(model, T['ucddb904'][:, ix], mark_not_scored=False)
    check(set(s[CORE.start:CORE.stop]) == {'-'} and '-' not in s[:E0 - EDGE] + s[E1 + EDGE:] and '-' not in s0,
          'stages() marks every epoch inside the drop-out as not scored, none away from it; with mark_not_scored=False it names a stage in every epoch')


def heart(tmp):
    print('heart: beat series -> feature code')
    js = r"""
import { nightFeatures } from '%s';
import { writeFileSync } from 'node:fs';
const N = %d, SECS = N * 30, GAP = [%d, %d];
let s = 12345; const rnd = () => ((s = (s * 1103515245 + 12345) %% 2147483648) / 2147483648);
const t = []; let x = 0.5;
while (x < SECS) { t.push(x); x += 1.0 + 0.08 * Math.sin(2 * Math.PI * x / 4.2) + 0.05 * Math.sin(2 * Math.PI * x / 60) + 0.02 * (rnd() - 0.5); }
const mk = (keep) => { const tt = t.filter(keep); const nn = tt.map((v, i) => (i ? (v - tt[i - 1]) * 1000 : NaN));
  return { t: Float64Array.from(tt), nn: Float64Array.from(nn), ok: Uint8Array.from(nn, (v) => (v > 300 && v < 2000 ? 1 : 0)), amp: Float64Array.from(tt, (v) => 1 + 0.2 * Math.sin(2 * Math.PI * v / 4.2)) }; };
const night = (ecg) => ({ nEpochs: N, labels: new Int8Array(N), signals: ecg ? { ecg } : {} });
const blocks = ['ecg-hrv', 'ecg-delta'], out = {};
const cases = { full: mk(() => true), gap: mk((v) => v < GAP[0] || v >= GAP[1]), none: null };
for (const [k, e] of Object.entries(cases)) { const F = nightFeatures(night(e), blocks); out.names = F.names; writeFileSync(process.argv[2] + '/' + k + '.f32', Buffer.from(F.X.buffer)); }
writeFileSync(process.argv[2] + '/names.json', JSON.stringify(out.names));
""" % (os.path.join(ROOT, 'loader', 'build-cache.mjs').replace('\\', '/'), N_EP, GAP[0], GAP[1])
    if os.name == 'nt': js = js.replace("from '%s'" % os.path.join(ROOT, 'loader', 'build-cache.mjs').replace('\\', '/'), "from 'file:///%s'" % os.path.join(ROOT, 'loader', 'build-cache.mjs').replace('\\', '/'))
    p = os.path.join(tmp, 'heart.mjs'); open(p, 'w').write(js); out = os.path.join(tmp, 'heart'); os.makedirs(out)
    r = subprocess.run(['node', p, out], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); check(False, 'the heart feature code ran'); return
    names = json.load(open(os.path.join(out, 'names.json'))); k = len(names)
    T = {c: np.fromfile(os.path.join(out, c + '.f32'), '<f4').reshape(N_EP, k) for c in ('full', 'gap', 'none')}
    base = np.array([('@±' not in n and '-ctx' not in n and n != 'time_of_night') for n in names]); tn = names.index('time_of_night')
    rest = np.arange(k) != tn
    check(k == 261, 'the heart blocks give 261 columns, the last one the position in the night')
    check(bool(np.isnan(T['none'][:, rest]).all()), 'no beat series: every heart column is NaN')
    check(float(np.isfinite(T['full'][:, base]).mean()) > 0.9, 'a complete beat series: over 90 %% of the cells of the epoch itself are measured (%.1f %%)' % (100 * np.isfinite(T['full'][:, base]).mean()))
    cov = np.array(['coverage' in n for n in names])       # coverage is the share of the window with usable beats: 0 is a true value there
    g = T['gap'][CORE]
    check(bool(np.isnan(g[:, base & ~cov]).all()), '30 minutes with no beats: inside it every column of the epoch itself is NaN, except the coverage columns')
    check(bool((g[:, base & ~cov] == 0).sum() == 0), 'and none of them is zero')
    out_ = np.r_[0:E0 - EDGE, E1 + EDGE:N_EP]
    check(bool((np.isnan(T['gap'][out_][:, base]) == np.isnan(T['full'][out_][:, base])).all()), 'away from the gap, a column is measured exactly where it is in the complete night')


def main():
    tmp = tempfile.mkdtemp(prefix='klimbat-missing-'); atexit.register(shutil.rmtree, tmp, True)
    oximeter(tmp); heart(tmp)
    print('every check holds' if not bad else '%d check(s) FAILED' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
