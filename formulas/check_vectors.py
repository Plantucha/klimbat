#!/usr/bin/env python3
# check_vectors.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Run each formula's reference evaluator on its synthetic night and compare with the stored output.

Usage: python formulas/check_vectors.py
Needs numpy only. Exit code 0 when every case matches."""
import glob, importlib.util, json, os, sys

sys.dont_write_bytecode = True
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {
    "eeg": {None: None},
    "heart": {"full": None, "no_effort_series": (261, 356), "no_beats": (0, 260)},
    "oximeter": {"full": None, "no_pulse": (135, 255), "no_spo2": (0, 135)},
}
LIMIT = 1e-6


def night(v, drop):
    F = np.array([[np.nan if x is None else x for x in r] for r in v["features"]], np.float32)
    if drop:
        F[:, drop[0]:drop[1]] = np.nan
    return F


def main():
    bad = 0
    for line, cases in CASES.items():
        d = os.path.join(HERE, line)
        ref = glob.glob(os.path.join(d, "*_stage_ref.py"))[0]
        spec = importlib.util.spec_from_file_location(line + "_ref", ref)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        v = json.load(open(os.path.join(d, "vectors", "features-synthetic.json")))
        for mf in sorted(glob.glob(os.path.join(d, "*.json"))):
            m = json.load(open(mf))
            for name, drop in cases.items():
                want = v["expected"][m["id"]] if name is None else v["expected"][m["id"]][name]
                F = night(v, drop)
                if line == "eeg" and F.shape[1] == mod.NB:  # the EEG formula takes the position in the night as one more column
                    F = np.concatenate([F, (np.arange(len(F)) / len(F))[:, None].astype(np.float32)], 1)
                p = mod.evaluate(m, F)
                diff = float(np.abs(p - np.array(want["posterior"])).max())
                stages = "".join("WLDR"[k] for k in p.argmax(1))
                ok = diff <= LIMIT and stages == want["stages"]
                bad += not ok
                print("%-8s %-36s %-17s epochs %3d  largest difference %.1e  %s" % (line, m["id"], name or "full", len(p), diff, "ok" if ok else "FAIL"))
            # epochs 10 to 19 with no measured value (a coverage column holds 0 there, a true value): they are marked, no other epoch is
            F = night(v, None); F[10:20, :] = np.nan
            F[10:20, [j for j, n in enumerate(m["inputs"]["names"]) if "coverage" in n and "@±" not in n and "-ctx" not in n]] = 0.0
            if line == "eeg" and F.shape[1] == mod.NB:
                F = np.concatenate([F, (np.arange(len(F)) / len(F))[:, None].astype(np.float32)], 1)
            s, s0 = mod.stages(m, F), mod.stages(m, F, mark_not_scored=False)
            ok = s[10:20] == "-" * 10 and "-" not in s0 and s[:10] + s[20:] == s0[:10] + s0[20:]
            bad += not ok
            print("%-8s %-36s %-17s epochs %3d  marked %d of 10, %d elsewhere  %s" % (line, m["id"], "not_scored", len(s), s[10:20].count("-"), (s[:10] + s[20:]).count("-"), "ok" if ok else "FAIL"))
    print("all cases match" if not bad else "%d case(s) FAILED" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
