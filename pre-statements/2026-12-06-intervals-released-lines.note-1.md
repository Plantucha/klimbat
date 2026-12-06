# Note 1 to the pre-statement "intervals and per-night quartiles of the released stagers"

Written 6 December 2026, 11:25 (UTC), before the read. Author: Michal Planicka. This note adds to
[`2026-12-06-intervals-released-lines.md`](2026-12-06-intervals-released-lines.md); that text is unchanged.

Before running, the scoring session asked three questions about the text. No figure of this read exists
yet. My answers, which bind the read:

1. **Two figures that `score.py` does not print.** The share of nights with kappa below 0.2 and the interval
   of each class recall are computed by the scoring session with the functions of `score.py` (`kappa`,
   `confusion`) and with the same drawn nights as the interval of the pooled kappa: 2,000 draws of 994 nights
   with replacement, the fixed seed of `score.py`. The share of nights below 0.2 uses the nights that have a
   kappa in `score.py`, that is the nights with more than one human class.
2. **File form.** The stored posteriors are not in the file form that `score.py` reads from disk. The
   session imports the functions of `score.py` and repeats the steps of its `main()`, as in the read of the
   strap and oximeter pair. No adapter files are needed.
3. **The check before the figures.** Each stager's pooled kappa must equal the two digits printed in the
   README and the four digits of the first run of the deep-sleep benchmark (5 December 2026). If either
   differs, that stager stops as a wrong folder.

**The EEG formula.** The scoring session holds no kappa of single nights from its earlier read of the EEG
formula. By the rule of the pre-statement, the EEG formula gets no interval and no quartiles, and the paper
will say so.
