# Result: the strap line and the oximeter line as a pair

Written 6 December 2026, 11:25 (UTC). Pre-statement: [`2026-12-06-strap-oximeter-pair.md`](2026-12-06-strap-oximeter-pair.md),
stamped 6 December 2026, 11:11 UTC. Author: Michal Planicka.

The scoring session read the pre-statement in the repository at commit `8703f43` and ran the read once, on
6 December 2026, after the stamps. It reported the three folder hashes of the pre-statement as found. The
check before the figure held for all three (0.5162, 0.5104, 0.5585), so the read did not stop.

## The figures

994 nights, 892,262 scored epochs.

| | Pooled 4-class kappa | Central 95 % over nights drawn again |
|---|---|---|
| **Strap line with oximeter line (the pair)** | **0.5388** | 0.5288 to 0.5489 |
| pair minus body line (0.5585) | -0.0197 | -0.0262 to -0.0140 |
| pair minus strap line (0.5162) | +0.0226 | +0.0189 to +0.0267 |
| pair minus oximeter line (0.5104) | +0.0284 | +0.0238 to +0.0328 |

Kappa per night: lower quartile 0.419, median 0.538, upper quartile 0.641 (993 nights; one night has a
single human class and no kappa). Recall: wake 0.663, light 0.788, deep 0.633, REM 0.606.

## Against the pre-statement

- **Expected:** between 0.53 and 0.55, below the body line and above both members. It fell so.
- **Pair minus body line:** the interval lies wholly below zero. The breathing belt adds to the pair: about
  0.02 of kappa.
- **Pair against its members:** both intervals lie wholly above zero. For a strap wearer the oximeter adds
  0.023, and for an oximeter wearer the strap adds 0.028. The case "no gain shown" did not occur, and the
  framing of the body paper's abstract is not narrowed for that reason.

## What follows, as stated before the read

The figure 0.5388 is printed beside 0.5585 as the figure of a chest strap with an oximeter, and the body
paper's sentence that the pair was not evaluated is replaced. No model changes.

## How it was computed

The reader of the scoring session imports `kappa` and `confusion` from
`reproducibility/evaluation/score.py` of this repository at commit `8703f43`. Nights are drawn again as
`score.py` does it: 2,000 draws of 994 nights with replacement, one fixed seed. All arms use the same drawn
nights, so each difference is paired. The quartiles use the nights that have more than one human class. No
value of a single night left the session.

The printed output of the read:

```
nights 994, scored epochs 892262
## check before the figure
  strap  pooled kappa 0.5162  stored 0.5162  match
  oxi    pooled kappa 0.5104  stored 0.5104  match
  body   pooled kappa 0.5585  stored 0.5585  match
## the pair (strap line + oximeter line, plain mean)
  pooled 4-class kappa 0.5388  (central 95 % over nights drawn again: 0.5288 to 0.5489)
  per-night kappa: quartile 0.419, median 0.538, quartile 0.641  (993 nights)
  recall  wake 0.663  light 0.788  deep 0.633  REM 0.606
## paired differences (same drawn nights)
  pair - body   -0.0197  (central 95 %: -0.0262 to -0.0140)
  pair - strap  +0.0226  (central 95 %: +0.0189 to +0.0267)
  pair - oxi    +0.0284  (central 95 %: +0.0238 to +0.0328)
```
