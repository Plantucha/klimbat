# Model card: EEG

Paper: [Klimbat EEG](../papers/eeg-paper.md), [doi:10.5281/zenodo.24862550](https://doi.org/10.5281/zenodo.24862550).

| | |
|---|---|
| **Models** | EEG network line: 25 feature networks of 201,924 parameters and 15 raw-signal networks of 13.1 million, averaged. EEG formula: 6,716 coefficients, two passes, no neural network. Smallest EEG network: three networks of 4,652 parameters, averaged, one 59-kilobyte file. |
| **Predicts** | The sleep stage of every 30 seconds: wake, light, deep, REM. |
| **Fitted to** | The stages a trained person gave to the same night in a sleep laboratory. |
| **Needs** | One EEG derivation for the whole night (one channel against a reference, or the difference of two channels). |
| **Files** | `formulas/eeg/`, `networks/` and `networks/small-net/` (large weights: release archive), input code `features/eeg/` and `features/seconds/`. |

## Data

**Fit.** Eight open corpora: Haaglanden HMC, CAP sleep database, UCD sleep apnoea database, BOAS
(laboratory and headband recordings of the same nights), ANPHY-Sleep, Surrey cEEGrid, iSLEEPS (both
releases). Some corpora enter with more than one derivation of the same night. Licences and records:
[`ATTRIBUTION.md`](../ATTRIBUTION.md). How each was read: [`loader/CORPORA.md`](../loader/CORPORA.md).
The smallest network also learned from the outputs of a teacher built on an openly licensed pretrained
encoder, which its authors pretrained on restricted cohorts.

**Test.** 994 nights of 994 people from one clinical sleep laboratory (the labelled half of the
PhysioNet/Computing in Cardiology Challenge 2018), in no fit. Headband recordings of one device model,
128 recordings, scored out of fold. Restricted research cohorts, figures of whole cohorts only. Paper,
Sections 2 and 4.

**Result.** On the 994 nights: network line kappa 0.71, formula 0.68, smallest network 0.70.

## Preprocessing that the models assume

1. One derivation at the recording's own rate, built by `loader/prep/eeg.py` or `eeg_central.py`. The fit
   pooled nights from 128 to 512 Hz. The channel choice per corpus is in those files and in
   `loader/CORPORA.md`. A sample within 0.1 % of a physical limit of its channel is not measured.
2. The 35 EEG columns of `features/eeg/` per 30 seconds: log power in six bands with the night's median
   subtracted, the spread of each, band shares and ratios, spectral measures, and counts of slow waves,
   spindles, eye movements and arousals; then the position in the night. No column depends on the unit of
   the signal. An epoch needs 15 measured seconds for a spectral value.
3. The formula reads the columns as they are. The feature network sets NaN to 0, cuts to −8…8 and adds
   the `miss` column and the presence flag. The smallest network standardises with its stored mean and
   spread.
4. The raw-signal network reads the log power in six bands, one value a second, scaled per night.

Several inputs are taken against the night's own median. The models were fitted on whole nights; a
recording of an hour or two was not tested.
## When the signal is absent or faulty

- An epoch whose signal is missing has NaN in its columns. **It still receives a stage.** The paper
  states it for the formula: an epoch with half of its inputs missing still gets a stage, and the second
  pass spreads it over up to 160 neighbours on each side. The blind test charges this to the formula.
- Only samples at the limits of the channel's range are taken as not measured. A loose electrode usually
  gives a signal, not a gap, and the models stage it.
- The formula's reference evaluators can mark an epoch in which no EEG column holds a value as not scored
  (`stages()`, the letter `-`; [`formulas/README.md`](../formulas/README.md)). An epoch with only some
  columns missing is still staged. The networks module has the same marker: `measured_table()` and `measured_series()` in [`networks/klimbat_nets.py`](../networks/klimbat_nets.py) give the epochs with a measured value, and `stages(p, measured)` writes `-` for the others.

## The figures of a sleep report

Read on 13 December 2026 on the 994 clinic nights, from the stored outputs of the scoring in padded batches. The read was stated and time-stamped before it ran ([text](../pre-statements/2026-12-13-night-statistics-clinic-set.md), [result](../pre-statements/2026-12-13-night-statistics-clinic-set.result.md)); protocol and script are in [`benchmarks/night-statistics`](../benchmarks/night-statistics/README.md). Each figure is counted on the epochs that carry a human stage. Sleep onset is the first epoch of sleep, with no rule of persistence. The constant guess gives every night one number, the median of the human scorer.

**The EEG network line** (kappa of the same files 0.7132).

| Quantity | Human median | Mean absolute error (central 95 %) | Constant guess | Against the guess | Bias (95 % limits of agreement) | Rank correlation |
|---|---|---|---|---|---|---|
| Total sleep time, min | 379.0 | 22.1 (20.5 to 23.8) | 52.2 | below | −11.5 (−75.7 to +52.7) | 0.900 |
| Sleep efficiency, points | 85.3 | 4.9 (4.6 to 5.3) | 9.8 | below | −2.5 (−16.8 to +11.7) | 0.868 |
| Sleep onset latency, min | 3.5 | 9.6 (8.6 to 10.7) | 6.7 | above | +7.8 (−28.4 to +44.0) | 0.603 |
| Wake after sleep onset, min | 59.5 | 18.8 (17.3 to 20.4) | 40.4 | below | +3.7 (−56.3 to +63.7) | 0.851 |
| REM latency, min | 133.2 | 29.1 (25.7 to 32.5) | 70.2 | below | +3.4 (−117.2 to +124.0) | 0.787 |
| REM sleep, min | 56.5 | 11.6 (10.7 to 12.4) | 27.0 | below | +0.6 (−34.0 to +35.3) | 0.862 |
| Light sleep, min | 261.0 | 34.6 (32.7 to 36.7) | 49.7 | below | +0.5 (−92.4 to +93.4) | 0.685 |

In plain words: the EEG network line does not know the sleep onset latency of a single night better than one number for every night.

Table of confusions, in per cent of the epochs of each human stage:

| Human scorer | the EEG network line: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 85.5 | 13.6 | 0.1 | 0.8 | 0.855 | 0.747 | 0.797 |
| light | 8.3 | 85.6 | 2.9 | 3.3 | 0.856 | 0.854 | 0.855 |
| deep | 0.6 | 38.3 | 61.0 | 0.1 | 0.610 | 0.807 | 0.695 |
| REM | 2.1 | 12.4 | 0.1 | 85.4 | 0.854 | 0.845 | 0.850 |

**The smallest EEG network** (kappa of the same files 0.7015).

| Quantity | Human median | Mean absolute error (central 95 %) | Constant guess | Against the guess | Bias (95 % limits of agreement) | Rank correlation |
|---|---|---|---|---|---|---|
| Total sleep time, min | 379.0 | 26.0 (24.2 to 27.8) | 52.2 | below | −19.5 (−85.3 to +46.3) | 0.883 |
| Sleep efficiency, points | 85.3 | 5.8 (5.4 to 6.2) | 9.8 | below | −4.3 (−18.7 to +10.1) | 0.858 |
| Sleep onset latency, min | 3.5 | 10.4 (9.1 to 11.7) | 6.7 | above | +8.4 (−34.4 to +51.2) | 0.598 |
| Wake after sleep onset, min | 59.5 | 21.2 (19.7 to 22.8) | 40.4 | below | +11.1 (−49.2 to +71.4) | 0.849 |
| REM latency, min | 133.5 | 30.7 (27.2 to 34.6) | 70.5 | below | −0.1 (−125.7 to +125.5) | 0.748 |
| REM sleep, min | 56.5 | 13.3 (12.3 to 14.4) | 27.0 | below | +4.2 (−37.2 to +45.7) | 0.830 |
| Light sleep, min | 261.0 | 52.3 (49.9 to 55.0) | 49.7 | above | −42.9 (−142.7 to +56.8) | 0.664 |

In plain words: the smallest EEG network does not know the sleep onset latency or the minutes of light sleep of a single night better than one number for every night.

Table of confusions, in per cent of the epochs of each human stage:

| Human scorer | the smallest EEG network: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 88.9 | 9.8 | 0.2 | 1.0 | 0.889 | 0.714 | 0.792 |
| light | 10.2 | 75.6 | 9.8 | 4.4 | 0.756 | 0.906 | 0.824 |
| deep | 0.7 | 12.0 | 87.1 | 0.2 | 0.871 | 0.635 | 0.734 |
| REM | 2.7 | 10.6 | 0.4 | 86.4 | 0.864 | 0.806 | 0.834 |

## Limits

From the paper, Section 6.

- **A frontal headband under-reports deep sleep.** Counted without labels on the fit corpora that carry
  both views, the feature network's median predicted deep share of sleep is 0.0 % on the headband's
  frontal pair against 4.1 % on its main view, and 62 % of those nights are at 1 % or under. Name the
  derivation with every headband result.
- **The headband evidence is one device model**, 128 recordings, out of fold.
- One clinic set carries the estimate: referred patients, one night each.
- The clinic set had been scored for the other EEG models before the smallest network was scored on it.
  Its second figure (0.78 on 730 nights of one research cohort) is not blind: the pretrained model behind
  its teacher had seen part of that cohort.
- A deep-sleep correction passed two small tests (60 and 97 nights) and failed the one large test (730
  nights). It is not adopted. Every figure that rests on fewer than a hundred nights deserves the same
  caution.
- Four classes only.
- **In-bed recordings only.** Every fit night and every test night above was recorded in bed. On
  recordings that hold the day as well, the formula called 31 % of the expert's wake epochs light and the
  smallest network 22 % (paper, Section 4.8). Cut such a recording to the time in bed before a model reads
  it. No step that finds the time in bed is released here.

## Do not conclude

- **Not a diagnosis.** The models do not look for seizures, for a sleep disorder or for any other
  condition.
- Little deep sleep in a frontal-headband hypnogram is not evidence of little deep sleep.
- Not a stage for one single 30 seconds, and not N1 against N2.
- Not the amount of deep sleep of one night to the minute. On the 994 clinic nights the EEG network line has a
  mean error of 22.3 minutes from the summed probability of deep sleep, which is how that line reports the
  minutes, and 23.3 from the count of deep epochs. The smallest EEG network has 27.2 from the count, which is
  what it reports. One number for every night has 29.7
  ([`benchmarks/n3-duration`](../benchmarks/n3-duration/README.md)).
- A score on laboratory EEG is not a score on a dry-electrode headband at home.
- Not the time to fall asleep of one night. On the 994 clinic nights the EEG network line and smallest EEG network give the sleep onset latency of a night worse than one number for every night (mean error 9.6 and 10.4 minutes against 6.7; [`benchmarks/night-statistics`](../benchmarks/night-statistics/README.md)).
