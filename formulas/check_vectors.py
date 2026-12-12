#!/usr/bin/env python3
# check_vectors.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Run each formula's reference evaluator on its synthetic night and compare with the stored output.

Usage: python formulas/check_vectors.py
       python formulas/check_vectors.py --write-not-scored   # after a vector file was made again
Needs numpy only. Exit code 0 when every case matches.

The key not_scored of a vector file holds, for each model, the letters of stages() on the stored night and on the
stored night with epochs 10 to 19 emptied. --write-not-scored writes that key from the Python evaluators and changes
no other byte of the file."""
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
WRITE = "--write-not-scored" in sys.argv[1:]


def write_not_scored(path, table):
    """Put the key not_scored at the end of a vector file and leave every other byte as it is."""
    t = open(path, encoding="utf-8").read(); end = t[len(t.rstrip()):]; t = t.rstrip()
    k = t.rfind(',"not_scored":')
    if k >= 0: t = t[:k] + "}"
    if not t.endswith("}"): raise SystemExit(path + ": not a JSON object")
    open(path, "w", encoding="utf-8").write(t[:-1] + ',"not_scored":' + json.dumps(table, separators=(",", ":")) + "}" + end)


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
        v = json.load(open(os.path.join(d, "vectors", "features-synthetic.json"))); table = {}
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
            # epochs 10 to 19 with no measured value (a coverage column or a measured-share column holds 0 there, a true value):
            # they are marked, and beside them only the epochs that the stored night marks itself
            Fb = night(v, None)
            if line == "eeg" and Fb.shape[1] == mod.NB:
                Fb = np.concatenate([Fb, (np.arange(len(Fb)) / len(Fb))[:, None].astype(np.float32)], 1)
            sb = mod.stages(m, Fb)
            F = night(v, None); F[10:20, :] = np.nan
            F[10:20, [j for j, n in enumerate(m["inputs"]["names"]) if ("coverage" in n or n.endswith(".meas")) and "@±" not in n and "-ctx" not in n]] = 0.0
            if line == "eeg" and F.shape[1] == mod.NB:
                F = np.concatenate([F, (np.arange(len(F)) / len(F))[:, None].astype(np.float32)], 1)
            s, s0 = mod.stages(m, F), mod.stages(m, F, mark_not_scored=False)
            want_s = "".join("-" if (10 <= e < 20 or sb[e] == "-") else c for e, c in enumerate(s0))
            ok = s == want_s and "-" not in s0
            table[m["id"]] = {"stored_night": sb, "epochs_10_to_19_empty": s}
            if not WRITE:  # the stored known answer of the marking
                ok = ok and v.get("not_scored", {}).get(m["id"]) == table[m["id"]]
            bad += not ok
            print("%-8s %-36s %-17s epochs %3d  marked %d of 10, %d elsewhere (the stored night marks %d)  %s" % (line, m["id"], "not_scored", len(s), s[10:20].count("-"), (s[:10] + s[20:]).count("-"), (sb[:10] + sb[20:]).count("-"), "ok" if ok else "FAIL"))
            if line == "eeg":
                # the stored night as the feature code wrote it: in a drop-out every EEG column is empty and eeg.meas holds 0 or a small share
                F = night(v, None); j = m["inputs"]["names"].index("eeg.meas"); rest = [k for k in range(mod.NB) if k != j]
                gap = ~np.isfinite(F[:, rest]).any(1)
                if F.shape[1] == mod.NB:
                    F = np.concatenate([F, (np.arange(len(F)) / len(F))[:, None].astype(np.float32)], 1)
                s = mod.stages(m, F)
                ok = int(gap.sum()) >= 2 and bool(np.isfinite(F[gap, j]).all()) and all((c == "-") == bool(g) for c, g in zip(s, gap))
                bad += not ok
                print("%-8s %-36s %-17s epochs %3d  marked %d of %d drop-out epochs, %d elsewhere  %s" % (line, m["id"], "stored_drop_out", len(s), sum(c == "-" for c, g in zip(s, gap) if g), int(gap.sum()), sum(c == "-" for c, g in zip(s, gap) if not g), "ok" if ok else "FAIL"))
        if WRITE and not bad:
            write_not_scored(os.path.join(d, "vectors", "features-synthetic.json"), table); print("%-8s not_scored written for %d model(s)" % (line, len(table)))
    print("all cases match" if not bad else "%d case(s) FAILED" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
