#!/usr/bin/env python3
# reproduce.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Regenerate what can be regenerated of one paper, and say plainly what cannot.

    python reproducibility/reproduce.py --paper eeg|ecg|oximeter|body [options]

Without options it needs no data and no graphics card. It runs the checks of the repository that need no
data and prints each table and figure of the paper with what it rests on. It ends as failed when a check fails,
when no check could run, or when `--data` was given and no file was compared.

options
  --data DIR      a folder with the open corpora you have, one entry per corpus named by its key
                  (see datasets/manifest.yaml: DIR/hmc, DIR/ucddb, ...). For each corpus of the paper found
                  there: convert it, build its input tables, compare every file with loader/expected/.
  --limit N       with --data: only the first N nights of each corpus (the comparison is per file)
  --tepna DIR     read the beat detector from a checkout of the Tepna suite, not from the copy in features/heart/tepna
  --work DIR      where the prepared nights and tables go (default: reproducibility/work)
  --weights DIR   the unpacked release weights: check every file of MANIFEST.json
  --figures       draw the figures again (needs matplotlib; writes into papers/figs/)
  --report FILE   also write the report as Markdown

Standard library only. The steps it calls need numpy, Node.js 20 or later, and for some corpora wfdb, h5py
or scipy; the network check needs torch. A step whose tool is missing is reported as skipped, not as failed."""
import argparse, hashlib, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LINES = {'eeg': ['eeg'], 'ecg': ['heart'], 'oximeter': ['oximeter'], 'body': ['heart', 'oximeter']}
OUT = []
SKIPPED = []


def say(s=''):
    print(s, flush=True); OUT.append(s)


def load_yaml_json(path):
    return json.loads(''.join(l for l in open(path, encoding='utf-8') if not l.lstrip().startswith('#')))


def have(mod):
    return subprocess.call([sys.executable, '-c', 'import ' + mod], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


def run(title, cmd, needs=()):
    for kind, what in needs:
        if (kind == 'py' and not have(what)) or (kind == 'exe' and not shutil.which(what)):
            say('| %s | skipped: needs %s |' % (title, what)); SKIPPED.append(title); return None
    t = time.time(); r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or [''])[-1][:90]
    say('| %s | %s (%.0f s) %s |' % (title, 'pass' if r.returncode == 0 else '**FAIL**', time.time() - t, last))
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:])
    return r.returncode == 0


def checks(paper, weights):
    say('## 1 Checks that need no data'); say(); say('| check | result |'); say('|---|---|')
    py = sys.executable; res = []
    res.append(run('feature code against known answers', ['node', 'features/check_features.mjs'], [('exe', 'node')]))
    res.append(run('per-second series against known answers', ['node', 'features/seconds/check_seconds.mjs'], [('exe', 'node')]))
    res.append(run('formulas against their stored outputs', [py, 'formulas/check_vectors.py'], [('py', 'numpy')]))
    res.append(run('formulas in JavaScript against the same stored outputs', ['node', 'formulas/check_vectors.mjs'], [('exe', 'node')]))
    res.append(run('absent sensors, drop-outs, filler values', [py, 'tests/missing_signal.py'], [('py', 'numpy'), ('exe', 'node')]))
    if paper == 'eeg' and not weights:
        res.append(run('smallest EEG network against its stored answer', [py, 'networks/check_networks.py'], [('py', 'torch')]))
    if weights:
        res.append(run('every released weight file (checksum, shape, parameter count, one run)', [py, 'networks/check_networks.py', '--weights', weights], [('py', 'torch')]))
    res.append(run('deep-sleep duration benchmark (its own known answers)', [py, 'benchmarks/n3-duration/n3_duration.py', '--selftest'], [('py', 'numpy')]))
    res.append(run('reader of the clinic test set and the copied beat detector (a made-up record)', [py, 'tests/clinic_set_reader.py'], [('py', 'numpy'), ('exe', 'node')]))
    res.append(run('waveform input of the clinic test set (a made-up record)', [py, 'reproducibility/clinic_waves.py', '--selftest'], [('py', 'numpy'), ('py', 'scipy'), ('py', 'torch')]))
    res.append(run('a fit script reads the folder the loader builds (synthetic nights)', [py, 'tests/fit_reads_loader.py'], [('py', 'numpy'), ('py', 'torch'), ('exe', 'node')]))
    res.append(run('time stamps of the pre-statements: signers, file hashes, order (no network)', [py, 'pre-statements/stamp.py', 'verify'], [('exe', 'openssl')]))
    res.append(run('repository: links, licence lines, private paths, paper pages', [py, 'check_repo.py']))
    say(); return [r for r in res if r is not None]


def tables(paper):
    T = load_yaml_json(os.path.join(HERE, 'experiments', 'tables.yaml'))
    say('## 2 The tables and figures of the paper'); say(); say('| item | what | rests on | to regenerate |'); say('|---|---|---|---|')
    for it in T['papers'][paper]: say('| %s | %s | %s | %s |' % (it['item'], it['what'], T['kinds'][it['kind']]['rests_on'], it.get('how') or T['kinds'][it['kind']]['how']))
    say()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def compare(folder, listfile, suffixes=None):
    """Files of `folder` against a sha256 list. Returns (same, different, expected but not built)."""
    if not os.path.exists(listfile): return None
    want = dict((l.split()[1].lstrip('*'), l.split()[0]) for l in open(listfile) if l.strip())
    if suffixes: want = {k: v for k, v in want.items() if k.endswith(suffixes)}
    same = diff = 0
    for name, digest in want.items():
        p = os.path.join(folder, name)
        if os.path.exists(p):
            if sha(p) == digest: same += 1
            else: diff += 1
    return same, diff, len(want) - same - diff


def step(cmd, log):
    with open(log, 'a') as f:
        f.write('\n$ ' + ' '.join(cmd) + '\n'); f.flush()
        return subprocess.call(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)


def corpora(paper, a):
    M = load_yaml_json(os.path.join(HERE, 'datasets', 'manifest.yaml')); E = os.path.join(ROOT, 'loader', 'expected')
    work = os.path.abspath(a.work); os.makedirs(work, exist_ok=True); log = os.path.join(work, 'reproduce.log')
    say('## 3 The open corpora: recording -> prepared night -> input table'); say()
    say('Each file I build is compared with its SHA-256 in `loader/expected/`. "not built" counts files of that list that this run did not make (a corpus cut by `--limit`, or a refused night).'); say()
    say('| corpus | step | same | different | not built |'); say('|---|---|---|---|---|')
    lim = ['--limit', str(a.limit)] if a.limit else []; bad = 0; found = 0; compared = {}; fails = []
    def row(key, what, res):
        nonlocal bad
        if res is None: say('| %s | %s | no checksum list | | |' % (key, what)); return 0
        bad += res[1]; compared[key] = compared.get(key, 0) + res[0] + res[1]
        say('| %s | %s | %d | %s | %d |' % (key, what, res[0], '**%d**' % res[1] if res[1] else '0', res[2])); return res[0] + res[1]
    for key, c in M['corpora'].items():
        wanted = (('heart' in LINES[paper] and c['heart']) or ('oximeter' in LINES[paper] and c['oximeter']) or ('eeg' in LINES[paper] and c['eeg']))
        if not wanted: continue
        src = os.path.join(os.path.abspath(a.data), key)
        if not os.path.exists(src): say('| %s | not in --data: %s | | | |' % (key, c['folder'])); continue
        prep = src; found += 1; compared.setdefault(key, 0)
        if c['prep']:
            prep = os.path.join(work, 'prepared', key); os.makedirs(prep, exist_ok=True)
            rc = step([sys.executable, os.path.join('loader', 'prep', c['prep'][0])] + [x.format(src=src, out=prep) for x in c['prep'][1:]], log)
            row(key, 'prepared night' + ('' if rc == 0 else ' (the script ended with an error, see the log)'), compare(prep, os.path.join(E, 'prepared-%s.sha256' % key)))
            if rc: fails.append('%s: the script that prepares the nights ended with an error' % key)
        jobs = []
        if 'heart' in LINES[paper] and c['heart']: jobs += [(k, key, key, c.get('heart_options', [])) for k in ('h1', 'h2', 'h3')]
        if 'oximeter' in LINES[paper] and c['oximeter']: jobs += [(k, key, key, []) for k in ('o1', 'o2')]
        eeg = os.path.join(work, 'eeg')
        if 'eeg' in LINES[paper] and c['eeg']:
            rc = step([sys.executable, os.path.join('loader', 'prep', c['eeg_prep'][0])] + [x.format(src=src, prep=prep, eeg=eeg) for x in c['eeg_prep'][1:]] + lim, log)
            if rc: fails.append('%s: the script that writes the EEG derivation files ended with an error' % key)
            for folder in sorted(set(v['cohort'] for v in c['eeg'])):
                name = 'boas' if folder == 'boaspsg' else folder
                row(key, 'EEG derivation files of `%s`' % name, compare(os.path.join(eeg, name), os.path.join(E, 'eeg-%s.sha256' % name), ('.f32',)))
            jobs += [(k, v['pool'], v['cohort'], ['--eeg-dir', eeg, '--eeg-deriv', v['deriv']]) for v in c['eeg'] for k in ('e1', 'e2')]
        for k, pool, cohort, extra in jobs:
            t = M['tables'][k]; job = '%s-%s' % (k, pool); cache = os.path.join(work, 'tables', job)
            cmd = ['node', os.path.join('loader', 'build-cache.mjs'), '--cohort', cohort, '--dir', prep, '--cache', cache, '--blocks', t['blocks'], '--tag', t['tag']] + t['options'] + extra + lim
            if t['needs_tepna'] and a.tepna: cmd += ['--tepna', os.path.abspath(a.tepna)]
            rc = step(cmd, log)
            if not row(key, 'table `%s` (`%s`)' % (t['tag'], job), compare(os.path.join(cache, cohort), os.path.join(E, 'table-%s.sha256' % job))) and rc:
                fails.append('%s: the loader ended with an error on table `%s` and no file of it was compared' % (key, job))
    if not found: fails.append('no corpus of this paper is in `--data`: nothing was compared')
    fails += ['%s: the corpus is in `--data` and no file of it was compared' % k for k, v in compared.items() if not v]
    say()
    for f in fails: say('**Failed:** %s.' % f)
    if fails: say()
    say('Log of every command: `%s`.' % os.path.relpath(log, ROOT)); say()
    return bad, len(fails)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--paper', required=True, choices=sorted(LINES)); ap.add_argument('--data'); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--tepna'); ap.add_argument('--work', default=os.path.join(HERE, 'work')); ap.add_argument('--weights')
    ap.add_argument('--figures', action='store_true'); ap.add_argument('--report')
    a = ap.parse_args()
    say('# Reproduction report: the %s paper' % a.paper); say()
    say('Made by `reproducibility/reproduce.py` on %s, Python %s.' % (time.strftime('%Y-%m-%d'), sys.version.split()[0])); say()
    res = checks(a.paper, a.weights); tables(a.paper); bad = fails = 0
    if a.data: bad, fails = corpora(a.paper, a)
    else: say('## 3 The open corpora'); say(); say('Not run: give `--data DIR` to rebuild the input tables from the corpora you have.'); say()
    if a.figures:
        say('## 4 Figures'); say(); say('| step | result |'); say('|---|---|'); run('papers/figs/make_figures.py', [sys.executable, 'papers/figs/make_figures.py'], [('py', 'matplotlib')]); say()
    ok = bool(res) and all(res) and not bad and not fails
    what = 'everything that ran agrees' if ok else ('NO CHECK RAN' if not res else 'SOMETHING DIFFERS OR DID NOT RUN, see above')
    say('**Result: %s.** %d checks ran, %d passed, %d skipped for a missing tool%s%s.' % (what, len(res), sum(res), len(SKIPPED),
        '; %d built files differ from their checksum' % bad if bad else '', '; %d step(s) of the corpus part failed or compared nothing' % fails if fails else ''))
    if a.report: open(a.report, 'w', encoding='utf-8').write('\n'.join(OUT) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
