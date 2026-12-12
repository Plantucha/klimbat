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
