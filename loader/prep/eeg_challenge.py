#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# eeg_challenge.py <folder "training" of the set> <out root> [--limit N] [--shard i --shards N]
# The frontal-to-mastoid EEG of the open clinic test set (PhysioNet/Computing in Cardiology Challenge 2018), one
# file per night, on the epoch grid of the loader's reader `challenge`. Conversion only.
# Of each record the header (.hea) and the signal file (.mat) are the ONLY files opened: no stage file is read.
# Written to <out root>/challenge/ :
#   <id>.fm.f32   F4-M1, or F3-M2 where the record has no F4-M1 (Float32, the record's rate; NaN = not measured)
#   <id>.json     {id, n, fs, deriv {fm: channel name}, unit, offsetSec, check, finite {fm: share}, baseline_from,
#                  samples_after_last_epoch}; written last, and it is what marks a night as done
# Sample 0 is the start of epoch 0; n = whole 30 s epochs of the record, from the header; the length is n * 30 * fs.
# A sample within 0.1 % of the 16-bit range of either limit is not measured (the format states no other range).
# A record without an oximeter row is skipped, as the loader has no night for it. <out root> is the --eeg-dir of
# build-cache.mjs (with --eeg-deriv fm). Needs numpy.
import sys, os, re, json, struct
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
LIMIT = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 10 ** 9
SHARD = int(sys.argv[sys.argv.index('--shard') + 1]) if '--shard' in sys.argv else 0      # --shard i --shards N: every N-th record from the i-th,
SHARDS = int(sys.argv[sys.argv.index('--shards') + 1]) if '--shards' in sys.argv else 1   # so that N processes can share the work
NEAR = 0.001


def convert(nid):
    """Returns a text that says why the record is not written, or None after writing it."""
    L = open(f'{SRC}/{nid}/{nid}.hea').read().strip().split('\n'); h = L[0].split(); ns = int(h[1]); fs = float(h[2]); N = int(h[3])
    rows = [l.split() for l in L[1:1 + ns]]; names = [r[-1] for r in rows]
    if 'SaO2' not in names: return 'SKIPPED, no oximeter row (the loader has no night)'
    c = names.index('F4-M1') if 'F4-M1' in names else names.index('F3-M2') if 'F3-M2' in names else -1
    if c < 0: return 'SKIPPED, no frontal-to-mastoid row'
    if any(r[1] != '16+24' for r in rows): return 'REFUSED, a row is not 16-bit with a 24-byte offset'
    if abs(fs * 30 - round(fs * 30)) > 1e-9: return f'REFUSED, {fs:g} samples a second do not give whole samples in 30 s'
    m = re.fullmatch(r'([0-9.eE+-]+)(?:\((-?\d+)\))?/(\S+)', rows[c][2])
    if not m: return f'REFUSED, gain field {rows[c][2]}'
    gain = float(m[1]); base = float(m[2]) if m[2] else float(rows[c][4]); unit = m[3]
    if not gain > 0: return f'REFUSED, gain {gain:g}'
    p = f'{SRC}/{nid}/{nid}.mat'
    with open(p, 'rb') as f: typ, mr, mc, im, nl = struct.unpack('<5i', f.read(20))
    # the header rows state a 24-byte offset: the 20 bytes of the matrix header and a name of 4. Another name length is refused.
    if typ != 30 or mr != ns or mc != N or im != 0 or nl != 4 or os.path.getsize(p) < 20 + nl + 2 * ns * N:
        return f'REFUSED, matrix header {typ} {mr}x{mc} name {nl} against {ns}x{N} name 4'
    d = np.asarray(np.memmap(p, '<i2', 'r', offset=20 + nl, shape=(N, ns))[:, c]).astype(np.float64)
    x = (d - base) / gain; lim = NEAR * 65535.0
    x[(d <= -32768 + lim) | (d >= 32767 - lim)] = np.nan
    n = N // int(round(fs * 30)); Lw = int(round(n * 30 * fs))
    y = np.full(Lw, np.nan, np.float32); k = max(0, min(Lw, len(x))); y[:k] = x[:k]
    o = os.path.join(OUT, 'challenge'); os.makedirs(o, exist_ok=True)
    y.tofile(os.path.join(o, f'{nid}.fm.f32.part')); os.replace(os.path.join(o, f'{nid}.fm.f32.part'), os.path.join(o, f'{nid}.fm.f32'))
    fin = round(float(np.isfinite(y).mean()), 4)
    with open(os.path.join(o, nid + '.json.part'), 'w') as f:
        json.dump({'id': nid, 'n': int(n), 'fs': fs, 'deriv': {'fm': names[c]}, 'unit': unit, 'offsetSec': 0.0,
                   'check': 'offset 0; n = whole 30 s epochs of the record, from the header', 'finite': {'fm': fin},
                   'baseline_from': 'gain field' if m[2] else 'ADC zero field', 'samples_after_last_epoch': int(N - Lw)}, f)
    os.replace(os.path.join(o, nid + '.json.part'), os.path.join(o, nid + '.json'))   # whole or absent: a kill leaves no half description
    print(f'challenge {nid}: n {n} · fs {fs:g} · {names[c]} · unit {unit} · finite {fin} · after the last epoch {N - Lw} samples', flush=True)
    return None


if __name__ == '__main__':
    k = 0
    ids = sorted(d for d in os.listdir(SRC) if re.fullmatch(r'tr\d\d-\d{4}', d))[:LIMIT]
    for nid in ids[SHARD::SHARDS]:
        if os.path.exists(os.path.join(OUT, 'challenge', nid + '.json')): k += 1; continue
        try: why = convert(nid)
        except Exception as e: why = f'REFUSED, the record could not be read ({type(e).__name__})'
        if why: print(f'challenge {nid}: {why}', flush=True)
        else: k += 1
    print(f'eeg challenge: {k} nights written or already there -> {OUT}')
