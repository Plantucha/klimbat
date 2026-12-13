# Model card: oximeter

Paper: [Klimbat Oximeter](../papers/oximetry-paper.md), [doi:10.5281/zenodo.24862589](https://doi.org/10.5281/zenodo.24862589).

| | |
|---|---|
| **Models** | Oximeter line: 5 feature networks of 216,068 parameters and 15 raw-seconds networks of 4.5 million, averaged. Oximeter formula: 2,300 coefficients, two passes, no neural network. |
| **Predicts** | The sleep stage of every 30 seconds: wake, light, deep, REM. |
| **Fitted to** | The stages a trained person gave to the same night in a sleep laboratory. |
| **Needs** | Blood oxygen (SpO2, per cent) and pulse rate (per minute), one value a second, for the whole night. |
| **Files** | `formulas/oximeter/`, `networks/` (weights: release archive), input code `features/oximeter/` and `features/seconds/`. |

## Data

**Fit.** Six open corpora: UCD sleep apnoea database, CAP sleep database, iSLEEPS (first release),
COVISleep, AAUWSS, BOAS. Licences and records: [`ATTRIBUTION.md`](../ATTRIBUTION.md). How each was read:
[`loader/CORPORA.md`](../loader/CORPORA.md).

**Test.** 994 nights of 994 people from one clinical sleep laboratory (the labelled half of the
PhysioNet/Computing in Cardiology Challenge 2018), in no fit. Five restricted research cohorts, 14,461
nights, figures of the pool and of each whole cohort only. Paper, Section 2.2.

**Result.** Kappa 0.51 for the line (0.5088, central 95 % 0.4988 to 0.5190, each night scored alone; the
paper of version 0.2.0 gives 0.5104 from a scoring in padded batches) and 0.40 for the formula (0.4018,
0.3920 to 0.4114) on the 994 nights; 0.41 to 0.60 for the line
on the restricted cohorts. Pooled over those five cohorts, each night scored alone (read on 6 December
2026): 0.48 for the line (0.4811, central 95 % 0.4782 to 0.4839) and 0.41 for the formula (0.4061, 0.4033
to 0.4090); the table by cohort is in
[`pre-statements/`](../pre-statements/2026-12-06-restricted-cohorts-oximeter-body.result.md). The 994 nights were scored seven times while the line was built, each time under
a rule written first, so 0.51 is not a clean test of the level. Paper, Sections 4 and 6.

## Preprocessing that the models assume

1. One value a second. A channel at a higher rate is reduced to the median of each second.
2. Blood oxygen outside 50 to 100 % and pulse rate outside 30 to 200 per minute are not measurements: NaN.
3. Blood oxygen passes through an 8 s average before the measurements are taken (`--harmonize`), so
   devices with different internal averaging look alike.
4. The 256 input columns of `features/oximeter/`, with their context columns. The formula reads them
   as they are. The feature network sets NaN to 0, cuts to −8…8 and adds the `miss` column and one flag
   per block ([`networks/README.md`](../networks/README.md)).
5. The feature networks of this line scored the test nights in padded batches. That changes a night's
   output a little; `networks/README.md` says how to repeat it.

Any other preparation gives another input than the one the models were fitted on.

## When the sensor is absent or faulty

Measured on synthetic nights by [`tests/missing_signal.py`](../tests/missing_signal.py):

| Case | What happens |
|---|---|
| No pulse-rate channel, or one that is zero all night | The 120 pulse columns are NaN. The 135 oxygen columns are unchanged, bit for bit. The formula and the feature network still give an output. |
| A drop-out sent as 0 or as a filler value (127 %, 255 per minute) | Read as not measured. Both give the same table. |
| A drop-out of 30 minutes | Inside it every column of the epoch itself is NaN. Columns that describe the neighbouring minutes change near it, and columns scaled by the night's own level change a little everywhere. |
| Blood oxygen measured on less than half of the night | The loader refuses the night and writes the reason. |
| No blood-oxygen channel | The loader refuses the night. |

**The models still name a stage where nothing was measured.** In the test the formula called all 40
epochs inside a drop-out "wake", with a top probability of up to 0.80. It has no evidence there. Treat
an epoch with no measured value as *not scored*. The formula's reference evaluators do that: `stages()` writes `-` for an epoch in which no
column of the epoch itself holds a value ([`formulas/README.md`](../formulas/README.md)). The limit is zero measured values. It is a floor, not a guard: an epoch with part of its inputs missing is still staged. I tested two higher limits, under a quarter and under half of the epoch's own columns measured, on the 994 clinic nights, with the rule fixed before the read ([result](../pre-statements/2026-12-08-not-scored-limit.result.md)). Under half marks about 1 % of the epochs. The kappa on the epochs that stay was not higher but 0.005 lower (0.5034 against 0.5088); the marked epochs were too few to read their own kappa. I recommend no higher limit. This test cannot stand for a consumer recording: the clinic set has few partial drop-outs, and a recording that has many is not in it. The networks module has the same marker: `measured_table()` and `measured_series()` in [`networks/klimbat_nets.py`](../networks/klimbat_nets.py) give the epochs with a measured value, and `stages(p, measured)` writes `-` for the others. The raw-seconds
network has no flag for a missing series at all: an absent series enters as zeros.

## Limits

From the paper, Section 6, and the tests here.

- **Deep sleep is the hardest stage.** The line places deep sleep and REM from 40 to 80 minutes of the
  surrounding night, not from the moment itself.
- **One clinic carries the open test.** The 994 nights are referred patients, one night each, from one
  laboratory: one sensor chain and one scoring practice. That set also guided development (seven reads).
  The restricted cohorts were read later and fewer times and are the cleaner estimate.
- **No home night was tested.** Every test night was recorded in a sleep laboratory. No test here is a
  home night with a consumer ring and a scored EEG beside it.
- **The line is not better than its parts everywhere.** It is worse than its own feature-network member
  on one restricted cohort. On pulse rate taken at the wrist the raw-seconds network harms it; that
  finding rests on one set of 97 nights.
- **Four classes.** Light sleep is not split, and the fit corpora were scored under more than one manual.
- **Cost.** The line needs 20 network passes for a night. The formula needs none.
- **Expect clearly lower agreement at 65 and over and on the nights of men.** Read on 13 December 2026 on five restricted
  cohorts, differences inside cohorts ([apnoea severity](../pre-statements/2026-12-12-kappa-by-apnoea-severity.result.md), [sex and age](../pre-statements/2026-12-13-kappa-by-sex-and-age.result.md)). Nights at 65 and over against nights under 65: −0.067. Women against
  men: +0.053. Apnoea index of 30 and over against under 5: −0.044 (small). Pooled, the line reads 0.59 on nights under
  50 and 0.41 at 75 and over; 0.52 on the nights of women and 0.45 on those of men. Differences between groups, not effects: the older nights and the nights of men also have more apnoea.

## Do not conclude

- **Not a diagnosis**, of sleep apnoea or of anything else. The models read oxygen dips as a clue to the
  stage; they do not count breathing events.
- Not the amount of deep sleep of one night to the minute. Deep sleep is the weakest stage. On the 994 clinic
  nights the oximeter line gives the minutes of deep sleep of a night worse than one number for every night
  (mean error 31.9 minutes against 29.7), and it finds too much (bias +11 minutes;
  [`benchmarks/n3-duration`](../benchmarks/n3-duration/README.md)).
- Not a stage for one single 30 seconds. The output is useful over a night.
- Kappa on these cohorts does not carry over to a population or a sensor that was not tested.
