# Model card: heart

Paper: [Klimbat Heart](../papers/ecg-paper.md), [doi:10.5281/zenodo.24862579](https://doi.org/10.5281/zenodo.24862579).

| | |
|---|---|
| **Models** | Heart line: 5 feature networks of 222,596 parameters, 15 raw-seconds networks of 6.7 million and 15 waveform networks of 250,916. Strap line: 5 feature networks of 216,388 parameters and the same 15 waveform networks; it reads no breathing belt. Heart formula: 14,668 coefficients, two passes, no neural network. |
| **Predicts** | The sleep stage of every 30 seconds: wake, light, deep, REM. |
| **Fitted to** | The stages a trained person gave to the same night in a sleep laboratory. |
| **Needs** | One ECG lead for the whole night. The heart line and the formula also read a chest breathing belt. The strap line does not. |
| **Files** | `formulas/heart/`, `networks/` (weights: release archive), input code `features/heart/` and `features/seconds/`. |

## Data

**Fit.** Twelve open corpora, 630 nights: Haaglanden HMC, DOD-H, MIT-BIH polysomnographic database, UCD
sleep apnoea database, CAP sleep database, iSLEEPS (both releases), COVISleep, Mobile sleep lab, AAUWSS,
ANPHY-Sleep, Surrey cEEGrid. Licences and records: [`ATTRIBUTION.md`](../ATTRIBUTION.md). How each was
read: [`loader/CORPORA.md`](../loader/CORPORA.md).

**Test.** 994 nights of 994 people from one clinical sleep laboratory (the labelled half of the
PhysioNet/Computing in Cardiology Challenge 2018), in no fit. Five restricted research cohorts (14,492
nights, in no fit) were read after the release, on 7 December 2026; pooled figures. Paper, Sections 2 and 4.

**Result.** On the 994 nights, each night scored alone, with the central 95 % over nights drawn again: heart
line kappa 0.54 (0.5357, 0.5255 to 0.5462), strap line 0.51 (0.5140, 0.5039 to 0.5246), formula 0.43
(0.4303, 0.4194 to 0.4413). The paper of version 0.2.0 gives 0.5375 and 0.5162 for the two lines, from a
scoring in padded batches; scored alone they read 0.002 lower
([`pre-statements/`](../pre-statements/2026-12-06-nights-scored-alone.result.md)).

**On five restricted research cohorts the waveform networks do not help.** Read on 7 December 2026, each
night scored alone, 14,492 nights: heart line kappa 0.54 (0.5417, central 95 % 0.5388 to 0.5446), the heart
line without its waveform networks 0.56 (0.5584), strap line 0.49 (0.4930, 0.4899 to 0.4959). Paired, the
heart line is 0.0166 below the line without the waveform networks (0.0149 to 0.0183 below), and below it on
every cohort. On the four cohorts other than MrOS (10,571 nights, read once on 8 December 2026) it is 0.0072
below (0.0054 to 0.0092 below). In 23.5 % of the scored epochs the recordings gave no beat interval; on the other epochs the
three figures are 0.57, 0.60 and 0.53. For recordings like these, use the heart line without its waveform
networks. A look at the leads without labels found no defect of the signal and no cause. A second look found
that the beat detector behind the feature tables discards good beats on a part of the MrOS nights, so the
MrOS figure of the line without waveform networks is a lower bound (note 2, in the same folder). A repaired beat
quality step, read on 9 December 2026 with the released weights, raises that figure from 0.4919 to 0.5058 and
lowers no figure of any cohort by more than 0.0002. It is a loader option, `--beat-step repaired`
([result](../pre-statements/2026-12-08-beat-quality-step-repair.result.md)). Result and note of 7 December:
[`pre-statements/2026-12-07-restricted-cohorts-heart-strap.result.md`](../pre-statements/2026-12-07-restricted-cohorts-heart-strap.result.md),
[note 1](../pre-statements/2026-12-07-restricted-cohorts-heart-strap.note-1.md).

## Preprocessing that the models assume

1. **Beats.** The feature code starts from a series of heartbeat times. The fits took them from one ECG
   lead with the ECG engine of the Tepna suite, a Pan-Tompkins detector. A copy of it is in
   `features/heart/tepna/`, and `features/heart/beats.excerpt.mjs` gives the version and the call. A beat is used when its signal quality index is 0.3 or more and its interval spans no gap.
   Another detector gives other beats, and so another input.
2. **Feature networks and formula.** The 261 heart columns of `features/heart/`, and for the heart line
   the breathing columns. The formula reads them as they are. The network sets NaN to 0, cuts to −8…8
   and adds the `miss` column and one flag per block.
3. **Waveform network.** One ECG lead resampled to 128 Hz, high-pass at 0.5 Hz, divided by the night's
   99th percentile of the absolute value, cut to −4…4 (`prepare_wave`).
4. **Raw-seconds network.** Heart rate, beat amplitude and chest effort, one value a second, scaled per
   night.
5. The feature networks scored the test nights in padded batches; see
   [`networks/README.md`](../networks/README.md).

## When the sensor is absent or faulty

| Case | What happens |
|---|---|
| No ECG lead, or fewer than 10 beats found | The loader refuses the night for the heart tables and writes the reason. |
| No beats for 30 minutes | Inside the gap every heart column of the epoch itself is NaN, except the coverage columns, which say how much of the window had usable beats. No other column becomes zero. Checked by [`tests/missing_signal.py`](../tests/missing_signal.py) on a synthetic beat series. |
| No breathing belt | The breathing columns are NaN and the block flag is 0. For the raw-seconds network an absent series enters as zeros and has no flag; a night without the belt belongs to the **strap line**. |
| An ECG stored at a rate that is not a whole number | Refused, never rounded. Eight nights of one fit corpus are stored at 199.7 or 199.9 Hz; the fit rounded them to 200 Hz, a time error of up to 0.15 %. `loader/CORPORA.md` says how to repeat that. |

As with every model here, the output still names a stage where nothing was measured. Treat an epoch
with no measured value as not scored. The formula's reference evaluators do that: `stages()` writes `-` for
an epoch in which no heart or breathing column of the epoch itself holds a value
([`formulas/README.md`](../formulas/README.md)). The coverage columns do not count, because 0 is a true value
there. The limit is zero measured values. It is a floor, not a guard: an epoch with part of its inputs missing is still staged. I tested two higher limits, under a quarter and under half of the epoch's own columns measured, on the 994 clinic nights, with the rule fixed before the read ([result](../pre-statements/2026-12-08-not-scored-limit.result.md)). Under half marks about 4 % of the epochs, in the table of the heart line's feature networks and in that of the strap line. The kappa on the epochs that stay was not higher but lower, by 0.008 and 0.011, and the marked epochs still score 0.40 and 0.45 against 0.51 on all epochs. I recommend no higher limit. This test cannot stand for a consumer recording: the clinic set has few partial drop-outs, and a recording that has many is not in it. The networks module has the same marker: `measured_table()` and `measured_series()` in [`networks/klimbat_nets.py`](../networks/klimbat_nets.py) give the epochs with a measured value, and `stages(p, measured)` writes `-` for the others. For the ECG lead of the waveform network the check reads the lead as recorded; a recorder that stores a number during a drop-out is not seen as one.

## Limits

From the paper, Section 6.

- **Deep sleep is the weak class** of the heart line (recall 0.55).
- **The strap line is not a strap recording.** It is a clinic ECG read without the belt. No home-recorded
  chest-strap night with scored stages was available.
- One clinic set carries the estimate: referred patients, one night each.
- **The gain of the waveform networks is a clinic-set gain.** On five restricted cohorts the line is 0.017
  below itself without them (above).
- The ECG lead differs between the corpora; no analysis per lead was made.
- The waveform network is small and its settings were a first guess.
- The formula's gain over its earlier version is small, and it is weaker on one apnoea corpus.
- Four classes only.
- **Expect clearly lower agreement at 65 and over, and on severe apnoea with a strap.** Read on 13 December 2026 on five
  restricted cohorts, differences inside cohorts ([apnoea severity](../pre-statements/2026-12-12-kappa-by-apnoea-severity.result.md), [sex and age](../pre-statements/2026-12-13-kappa-by-sex-and-age.result.md)). Nights at 65 and over against nights under 65: heart line
  −0.052, strap line −0.068. Apnoea index of 30 and over against under 5: heart line −0.043 (small), strap line −0.053.
  Women against men: heart line +0.032, strap line +0.049 (both small). Pooled, the heart line reads 0.65 on nights under 50
  and 0.47 at 75 and over; the strap line 0.61 and 0.41. Differences between groups, not effects: the older nights and the nights of men also have more apnoea.

## Do not conclude

- **Not a diagnosis**, and not a reading of the heart: the models were not built to find arrhythmia or
  any other heart condition.
- Not the amount of deep sleep of one night to the minute. On the 994 clinic nights the heart and strap lines
  give the minutes of deep sleep of a night no better than one number for every night (mean error 28.9 and
  29.7 minutes against 29.7; [`benchmarks/n3-duration`](../benchmarks/n3-duration/README.md)).
- Not a stage for one single 30 seconds. The output is useful over a night.
- A score on clinic recordings is not a score on a consumer chest strap at home.
