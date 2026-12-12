#!/usr/bin/env python3
# check_networks.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Load every released weight file into its network and run it once.

Usage: python networks/check_networks.py [--weights <folder with MANIFEST.json>]

Without --weights it checks the smallest EEG network only: that one is in this repository, with a synthetic
known answer. With --weights it also checks, for every file of the manifest: the checksum, that the weights fit
the network exactly, the parameter count, and that a seeded random night gives finite posteriors that sum to 1.
No recording is involved. Needs numpy and torch."""
import argparse, hashlib, json, os, sys

sys.dont_write_bytecode = True
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import klimbat_nets as N


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def small_net():
    nets, mean, spread = N.load_small_net(os.path.join(HERE, "small-net", "small-net.safetensors"))
    fx = json.load(open(os.path.join(HERE, "small-net", "small-net-fixture.json")))
    p = N.small_net_posterior(nets, mean, spread, np.array(fx["inputs"], np.float32))
    diff = float(np.abs(p - np.array(fx["expected_posterior"])).max())
    want = [s if isinstance(s, int) else [c.lower() for c in fx["classes"]].index(s.lower()) for s in fx["expected_stage"]]
    same = [int(k) for k in p.argmax(1)] == want
    ok = diff <= fx["tolerance_abs"] and same
    print("smallest EEG network: %d epochs, largest difference to the stored posterior %.1e, stages %s  %s"
          % (len(p), diff, "equal" if same else "DIFFER", "ok" if ok else "FAIL"))
    return ok


def one(path, m, cfg, rng):
    member = m["member"]
    if member.startswith("feature-net"):
        net = N.load_feature_net(path, cfg); k = len(cfg["inputs"])
        t = rng.standard_normal((200, k)).astype(np.float32); t[rng.random((200, k)) < 0.05] = np.nan
        p = N.posterior(net, N.prepare_inputs(t, cfg["input_block_columns"]))
    elif member == "waveform-net":
        net = N.load_wave_net(path); p = N.posterior(net, rng.standard_normal((40, N.WAVE_EP)).astype(np.float32))
    elif member.startswith("raw-"):
        net = N.load_raw_net(path); p = N.raw_posterior(net, rng.standard_normal((net.ns, 40 * 30)).astype(np.float32))
    else:
        nets, mean, spread = N.load_small_net(path); net = None
        p = N.small_net_posterior(nets, mean, spread, rng.standard_normal((60, len(mean))).astype(np.float32))
        return bool(np.isfinite(p).all() and np.allclose(p.sum(1), 1, atol=1e-5)), sum(q.numel() for n in nets for q in n.parameters()) + 2 * len(mean)
    return bool(np.isfinite(p).all() and np.allclose(p.sum(1), 1, atol=1e-5)), sum(q.numel() for q in net.parameters())


def marker():
    """The "not scored" marker on made-up inputs: an epoch with no measured value of its own gets "-"."""
    rng = np.random.default_rng(3); n = 40; gap = slice(10, 20)
    names = ["a.x", "a.y", "a.x@±2ep", "a.x-ctx", "a.coverage@60s", "time_of_night", "a.meas"]
    T = rng.normal(size=(n, len(names))).astype(np.float32); T[gap, :2] = np.nan; T[gap, 6] = 0.0     # the neighbour, context, coverage, time and measured-share columns keep a value
    T[25, 0] = np.nan                                                                 # one value of two missing: still measured
    mt = N.measured_table(T, names)
    S = rng.normal(size=(2, n * 30)); S[:, gap.start * 30:gap.stop * 30] = np.nan; S[0, 25 * 30:26 * 30] = np.nan
    ms = N.measured_series(S); mw = N.measured_series(S[0], per_epoch=30)
    p = rng.random((n, 4)); plain = N.stages(p); marked = N.stages(p, mt)
    want = np.ones(n, bool); want[gap] = False; one = want.copy(); one[25] = False
    ok = (bool((mt == want).all()) and bool((ms == want).all()) and bool((mw == one).all()) and "-" not in plain
          and all((c == "-") == (not w) for c, w in zip(marked, want)) and all(c == d for c, d, w in zip(marked, plain, want) if w)
          and N.stages(p, mt | ms) == marked and bool(N.measured_series(N.scale_plain(S[0].copy()))[25] == False))
    try: N.stages(p, mt[:-1]); ok = False
    except ValueError: pass
    print("not-scored marker: 10 of 40 epochs without a measured value are marked, the others keep their stage  %s" % ("ok" if ok else "FAIL"))
    return ok


def minutes():
    """Minutes of deep sleep on a made-up posterior: the count and the summed probability."""
    p = np.tile(np.array([[0.4, 0.3, 0.2, 0.1]]), (100, 1)); p[:20] = [0.1, 0.1, 0.7, 0.1]
    m = np.ones(100, bool); m[:10] = False; m[90:] = False
    ok = (N.deep_minutes(p) == 10.0 and abs(N.deep_minutes(p, summed=True) - 0.5 * (20 * 0.7 + 80 * 0.2)) < 1e-9
          and N.deep_minutes(p, m) == 5.0 and abs(N.deep_minutes(p, m, summed=True) - 0.5 * (10 * 0.7 + 70 * 0.2)) < 1e-9
          and N.deep_minutes(np.eye(4)[[2] * 30 + [1] * 30], summed=True) == N.deep_minutes(np.eye(4)[[2] * 30 + [1] * 30]) == 15.0)
    try: N.deep_minutes(p, m[:-1]); ok = False
    except ValueError: pass
    print("minutes of deep sleep: the count and the summed probability on a made-up night, with and without unscored epochs  %s" % ("ok" if ok else "FAIL"))
    return ok


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--weights", default=None); a = ap.parse_args()
    torch.manual_seed(0); bad = 0 if small_net() else 1
    bad += 0 if marker() else 1
    bad += 0 if minutes() else 1
    if a.weights:
        whole = json.load(open(os.path.join(a.weights, "MANIFEST.json"))); man = whole["files"]; by = {}
        for c in whole.get("configs", []):   # the description file of each folder
            if sha(os.path.join(a.weights, c["file"])) != c["sha256"]: print("FAIL", c["file"], "checksum"); bad += 1
        print("%-16s %-46s files %2d" % ("all", "config.json, checksum", len(whole.get("configs", []))))
        for m in man:
            path = os.path.join(a.weights, m["file"]); rng = np.random.default_rng(0)
            cfg = json.load(open(os.path.join(os.path.dirname(path), "config.json")))
            ok_sum = sha(path) == m["sha256"]
            ok_run, nparam = one(path, m, cfg, rng)
            ok = ok_sum and ok_run and nparam == m["parameters"]
            b = by.setdefault((m["line"], m["member"]), [0, 0]); b[0] += 1; b[1] += not ok; bad += not ok
            if not ok: print("FAIL", m["file"], "checksum", ok_sum, "run", ok_run, "parameters", nparam, m["parameters"])
        for (line, member), (n, nb) in by.items():
            print("%-16s %-46s files %2d  %s" % (line, member, n, "ok" if not nb else "%d FAILED" % nb))
    n_files = len(man) if a.weights else 0
    if a.weights and not n_files: print("FAIL the manifest lists no weight file"); bad += 1
    print("networks examined: the smallest EEG network" + (" and the %d weight files of the manifest" % n_files if a.weights else " only (give --weights to examine the release files)"))
    print("all checks passed" if not bad else "%d check(s) FAILED" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
