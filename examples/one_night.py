#!/usr/bin/env python3
# one_night.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""One public recording, one command, one prediction that anyone can reproduce.

    python examples/one_night.py

What it does, step by step:
  1. original recording   Downloads record ucddb002 of the St. Vincent's University Hospital / University College
                          Dublin Sleep Apnea Database from PhysioNet (two files, 29 MB, Open Data Commons
                          Attribution licence) into examples/data/, and checks their SHA-256.
  2. model input          Runs loader/build-cache.mjs on it: blood oxygen and pulse rate, one value a second,
                          become a table with one row per 30 s epoch and 256 columns.
  3. model output         Runs the oximeter formula (formulas/oximeter/) on the table: one stage per epoch.
  4. check                Compares the SHA-256 of the table and of the stage string with the values stored below.

Needs Python 3 with numpy, and Node.js 20 or later. No GPU. No account.
The recording is one of the nights the formula was fitted on. So this run shows that the chain can be repeated
bit for bit. It does not show how well the formula stages a night it has not seen; the papers do that.
Not a medical device."""
import hashlib, importlib.util, json, os, subprocess, sys, urllib.request

sys.dont_write_bytecode = True
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, 'data'); CACHE = os.path.join(HERE, 'cache')
BASE = 'https://physionet.org/files/ucddb/1.0.0/'
REC = 'ucddb002'
FILES = {  # the original recording: file -> SHA-256
    'ucddb002.rec': '4c0d875242cbf7a9053384e711f7997b1053991e49925cfda1bc70ac37015d36',
    'ucddb002_stage.txt': '9b05084ffce64a2f406df42ca9b2ccb0766bdecdd20771ece2a1e4ba686d5b6c',
}
EXPECT = {'epochs': '748', 'table': '08c7f8b8d82e7481ee7d40b8c54324d4945e564c5199e14de033f682d7496cc3', 'stages': '15eef61c0c38471644767c6bcc06be86223864f65322ca92665f7ebfd687241f'}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main():
    os.makedirs(DATA, exist_ok=True); bad = 0
    print('1. original recording')
    for name, want in FILES.items():
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            print('   downloading', BASE + name); urllib.request.urlretrieve(BASE + name, p + '.part'); os.replace(p + '.part', p)
        got = sha(p); ok = got == want; bad += not ok
        print('   %-20s sha256 %s  %s' % (name, got[:16], 'ok' if ok else 'DIFFERENT from the stored one'))
    if bad: print('The recording is not the one this example was made with. Stopped.'); return 1

    print('2. model input (loader/build-cache.mjs)')
    out = os.path.join(CACHE, 'ucddb')
    for f in (REC + '.oxy1.f32', REC + '.oxy1.json'):
        if os.path.exists(os.path.join(out, f)): os.remove(os.path.join(out, f))
    subprocess.run(['node', os.path.join(ROOT, 'loader', 'build-cache.mjs'), '--cohort', 'ucddb', '--dir', DATA, '--cache', CACHE,
                    '--blocks', 'spo2,pulse', '--tag', 'oxy1', '--harmonize'], check=True)
    meta = json.load(open(os.path.join(out, REC + '.oxy1.json')))
    if 'skipped' in meta: print('   the loader did not accept the night:', meta['skipped']); return 1
    tb = os.path.join(out, REC + '.oxy1.f32'); X = np.fromfile(tb, '<f4').reshape(meta['n'], meta['k'])
    print('   %d epochs x %d columns, %.1f %% of the cells measured' % (meta['n'], meta['k'], 100 * np.isfinite(X).mean()))

    print('3. model output (the oximeter formula)')
    d = os.path.join(ROOT, 'formulas', 'oximeter')
    model = json.load(open(os.path.join(d, 'oxy-two-pass-f4-dis-2026-11-24.json')))
    spec = importlib.util.spec_from_file_location('oxy_ref', os.path.join(d, 'oxy_stage_ref.py')); ref = importlib.util.module_from_spec(spec); spec.loader.exec_module(ref)
    col = {nm: j for j, nm in enumerate(meta['names'])}
    F = X[:, [col[nm] for nm in model['inputs']['names']]]          # the formula names its inputs; take them by name
    p = ref.evaluate(model, F); stages = ''.join('WLDR'[k] for k in p.argmax(1))
    open(os.path.join(HERE, 'ucddb002.stages.txt'), 'w').write(stages + '\n')
    hours = lambda ch: stages.count(ch) / 120.0
    print('   wake %.2f h, light %.2f h, deep %.2f h, REM %.2f h  (written to examples/ucddb002.stages.txt)' % (hours('W'), hours('L'), hours('D'), hours('R')))
    lab = np.array(meta['labels']); scored = lab >= 0
    print('   the human scorer: wake %.2f h, light %.2f h, deep %.2f h, REM %.2f h; the same stage on %.0f %% of the scored epochs'
          % tuple([(lab == k).sum() / 120.0 for k in range(4)] + [100 * (p.argmax(1)[scored] == lab[scored]).mean()]))
    by_class = ['%s %.0f %%' % (nm, 100 * (p.argmax(1)[lab == k] == k).mean()) for k, nm in enumerate(('wake', 'light', 'deep', 'REM')) if (lab == k).any()]
    print('   of the scorer\'s epochs of each stage, the share to which the formula gives that stage: ' + ', '.join(by_class))
    print('   (this night was in the fit, so these shares say nothing about an unseen night. On 994 unseen clinic nights\n'
          '    the shares are wake 57 %, light 70 %, deep 60 %, REM 44 %: oximetry paper, Table 3. REM is the weak class,\n'
          '    and one night can fall far from the average of many)')

    print('4. check')
    got = {'epochs': str(meta['n']), 'table': sha(tb), 'stages': hashlib.sha256(stages.encode()).hexdigest()}
    for k in ('epochs', 'table', 'stages'):
        ok = got[k] == EXPECT[k]
        print('   %-7s %s  %s' % (k, got[k][:16], 'ok' if ok else 'DIFFERENT (stored: %s)' % EXPECT[k][:16]))
    if got['stages'] != EXPECT['stages']: print('The stages differ from the stored ones.'); return 1
    if got['table'] != EXPECT['table']:
        print('The stages are the same; the table differs in some bits (another version of Node.js can do that).'); return 0
    print('reproduced: the same table and the same stages, bit for bit'); return 0


if __name__ == '__main__':
    sys.exit(main())
