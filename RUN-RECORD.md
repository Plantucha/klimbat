# Run record

Every run of this work had its question and its rule written down before the run. The paragraphs of that
record have numbers, and the code in this repository points to them: a comment that says "run record 72.2b"
means paragraph 72.2b.

This file has two parts.

1. **Results.** The run ledgers are in the papers, in each Appendix A. They list every run that decided
   something, with its date, its question, its result and its outcome. Runs that failed their rule are in
   the same tables as runs that passed.
2. **Choices.** The table below gives, for every paragraph that the code points to, what that paragraph
   fixed and why.

| Ledger | Where |
|---|---|
| EEG | [`papers/eeg-paper.md`](papers/eeg-paper.md), Appendix A |
| Heart and strap | [`papers/ecg-paper.md`](papers/ecg-paper.md), Appendix A |
| Oximeter | [`papers/oximetry-paper.md`](papers/oximetry-paper.md), Appendix A |
| Body | [`papers/body-paper.md`](papers/body-paper.md), Appendix A |

The full lab notebook is not published. It also holds material that I may not share (recordings under data
use agreements, private recordings) and working notes of no use to a reader. The paragraph numbers here are
the numbers of that notebook, so the gaps in the numbering are real.

## How a run was done

- The question, the nights, the code and the pass rule were written before the run. A change after that was
  written as a dated amendment, before the next number was read.
- The corpora that no fit saw were loaded without their labels. A separate scoring step, which did no
  fitting, read each result once. The clinic set was scored for more than one result; the papers list
  the reads up to 3 December 2026 in their Appendix A, and the folders `pre-statements` and
  `benchmarks/n3-duration` hold the texts of the later ones.
- A run that failed its rule was recorded and not repeated with another setting until it passed.

## Choices the code points to

### Inputs and data

| Paragraph | Date | What it fixed | Why |
|---|---|---|---|
| 6 | 2026-09-27 | Every oximeter goes through one "virtual oximeter": one value a second, a centred 8 s mean, whole percent. | Staging across laboratories failed on oximetry. Oximeters differ in averaging, resolution and sampling, and the inputs were learning the device. |
| 16, 21 | 2026-09-30, 10-04 | One presence flag for each block of inputs. | A night with no sensor must not look the same as a night with no activity. |
| 25 | 2026-10-18 | The heart-rate-variability inputs, computed from a beat series with a quality value per beat. | The first heart inputs. |
| 26 | 2026-10-18 | Change inputs: differences of five variability series, each backward, forward and against the mean of the 10 epochs before. | The first block gave change over time as one centred difference only. |
| 28 | 2026-10-19 | Two input tables can be read side by side (`a+b`). Only nights that have both are kept, and a night whose epoch count or labels differ between the two is refused. | To give one network the inputs of two blocks without a new copy on disk. |
| 35 | 2026-10-20 | Breathing inputs from a chest effort signal, scaled per night. | Breathing is irregular in REM and slow and regular in deep sleep, the two stages the heart inputs find hardest. |
| 46 | 2026-10-28 | A full check of every column of every tool against the format of every corpus, then every line run again. A night whose scored sleep is not plausible is treated as a label fault and refused. | Inconsistencies between corpus formats had been found. I chose to run everything again on correct data over a set of small repairs. |
| 52.8 | 2026-10-31 | The scoring grid of each corpus was checked against the start of its recording. Where a corpus has nights with an offset grid, the loader applies the offset. | Some corpora score on a grid that does not start with the recording. Without the check, labels and signal are shifted against each other by up to 29 s. |
| 63.4 | 2026-11-12 | Folds are grouped by person also in three corpora that hold several nights of one person. | The inner fold picks the best pass. One person on both sides of a fold would bias that pick. |
| 63.7 | 2026-11-12 | A fit night in which every block of the line is absent is not a fit night. | Such nights have labels and no input. The check also confirmed that absent signals are `NaN` in the tables and never zero. |
| 70 | 2026-11-15 | The three per-second series of the heart line: heart rate, beat amplitude, chest effort. | On the oximeter line the mean of a feature network and a raw-seconds network was better than the feature network alone. This asks the same for the heart. |
| 72.2b | 2026-11-15 | The constants of the EEG event detectors, read at their published sources, and the per-second band powers (2 s window, 0.5 Hz bins, six bands). | Built and checked on synthetic signals only, before any recording was opened. |
| 72.2c | 2026-11-15 | One EEG file per night and derivation. A sample at the digital rail is not measured. Every prepared night is checked against an existing file of the same night. | To be sure the EEG is cut at the same sample as the labels. |
| 72.2d | 2026-11-15 | The result of the conversion (653 nights), a rule for samples near the rail, and the fold rule. | Written before any EEG fit. |
| 72.2l | 2026-11-16 | A night enters the fit once for each derivation it has. A second derivation of a corpus gets a suffix (`.ff`, `.fm2`, `.c`). | Frontal headbands do not record the laboratory's standard derivation. The fit should see the same sleep through more than one electrode pair. |
| 72.4 | 2026-11-15 | The 35 EEG inputs per epoch: band powers, slow-wave share, spindle count and density, alpha share, Hjorth parameters, spectral edge, eye-movement count, power at 30 to 45 Hz. | The inputs of the EEG feature network and, later, of the EEG formula. |
| 72.10 | 2026-11-15 | A revision after a wider literature read. Among its points: the per-second series need no calibrated unit, because a scale factor is one constant per night and the per-night scaling removes it. | A dry headband does not give trustworthy microvolts. |

### Networks

| Paragraph | Date | What it fixed | Why |
|---|---|---|---|
| 12 | 2026-09-29 | The feature network: dilated convolutions that reach about two hours, then a recurrent layer over the whole night. One tenth of each fit fold is held out to choose the pass; the test fold is never used for that. | Earlier models classified epoch by epoch and could not read the structure of the night. |
| 46.6 | 2026-10-29 | Two repairs. (1) With a separate list of fit corpora the fold number was ignored, so five "folds" were one fit; this was found by a code audit and repaired. (2) A night is never scored by fewer fold models than the others. | Both errors make a result look more stable than it is. |
| 47, 57.2 | 2026-10-28, 11-07 | An option to replace each input, per night, by its rank within the night (`--renorm rank`). | Aimed at differences between nights. It is an option of the scripts. |
| 48 | 2026-10-28 | An option to start a fit from saved weights (`--init`, `--lr`). | For a transfer test from heart inputs to pulse-wave inputs. The released models do not use it. |
| 54, 54.1 | 2026-11-01 | The raw-seconds network. It follows the published design of Vaquerizo-Villar et al. (Eng Appl Artif Intell 2025;162:112562), written again from the text of the paper. | It was the best published result for the two oximeter signals, and I wanted to know what it does on open data. |
| 54.2 | 2026-11-01 | What the paper does not state, fixed before any number: two sub-blocks per block; 16, 32, 64, 128 filters and 256 at the bottom; Adam at 0.001; 8 nights per batch; plain cross-entropy on scored, measured seconds; dropout chosen from 0.1, 0.25, 0.5 on the inner validation split. | A reader must be able to tell the paper's choices from mine. |
| 54.3 | 2026-11-01 | Its inputs (the same harmonised series the feature line reads, one value a second), its folds and its reads. | So that both kinds of network see the same nights and seconds. |
| 54.7 | 2026-11-03 | A width option that scales every filter count. | For a size ladder. The released networks have full width. |
| 52.4 | 2026-10-30 | How results are reported: development on the fit corpora only; the unseen corpora reported and never used for a choice; the model's own decoding; intervals from a bootstrap over people; each corpus first, the pool second; per-class figures beside kappa. | Binding for every later run. |
| 52.11 | 2026-11-02 | The design of the fit runs, frozen before their first number. | So that no setting could follow a result. |
| 55.5 | 2026-11-03 | The fit set is every corpus whose licence allows a published model. Corpora without such a licence are never fitted and are loaded without labels (`--blind-nolabel`). | Models fitted on open data can be published. The other corpora then serve as nights that no fit saw. |
| 66.2 | 2026-11-14 | The oximeter line as the plain mean of a feature network and a raw-seconds network, equal weight, nothing fitted. An unseen night is scored by all five fold models. | A mean with no fitted weight cannot be tuned to the test nights. |
| 67.2 | 2026-11-14 | A seed option for the raw-seconds network. The folds and the validation split do not depend on the seed. | The gain of 66 was confirmed on new seeds before it was kept. |
| 72 | 2026-11-15 | The EEG line: a rule stager with no fitted constant, and a network fitted on open corpora. | Written before any EEG fit, read or number. |
| 95.6 | 2026-11-30 | The waveform network: the ECG at 128 Hz, a small encoder per epoch, then the sequence part of the feature network. | The other heart networks read beat inputs or a per-second series. This asks whether the waveform carries more. |
| 99.1 | 2026-12-02 | The heart models fitted again on twelve corpora in place of thirteen (630 of 686 nights). Nothing else changed. | One corpus has no stated data terms, so models fitted on it could not be released under an open licence. This was a licence decision, not a search for a better score. |
| 99.4 | 2026-12-03 | A tool that scores nights with a saved network and does no fit. It first scores the network's own held-out nights and compares them with the stored posteriors. | The strap networks had no posteriors on the unseen nights, and a second fit would have given other networks than the released ones. |

### Formulas

| Paragraph | Date | What it fixed | Why |
|---|---|---|---|
| 72.3, 72.2f | 2026-11-15 | A rule stager that follows the scoring manual epoch by epoch with published detector constants. No constant is fitted. | To see how far the manual alone goes on a headband. It missed its rule (EEG ledger, run 72.11) and was not adopted. |
| 72.2c | 2026-11-15 | See "Inputs and data". | |
| 73.2 | 2026-11-17 | A polynomial in place of the network: the network's own inputs, their means over 5 and 21 epochs, and the time since the start of the night. Each column is centred and scaled on the fit nights. | Its coefficients are fitted numbers like a network's weights, but there are few of them and the arithmetic is plain. |
| 75, 75.5 | 2026-11-17 | Six families of small EEG stagers, one candidate each, one read on unseen nights. | The first polynomial was about 0.05 below the networks. Fitting it to a network's posterior had gained almost nothing; what was missing was order and direction in time. |
| 75.5k | 2026-11-21 | The two-pass form for all three lines: a first pass per epoch, then a second pass that also reads the first pass's posterior around the epoch. | The feature network and the polynomial read the same inputs. The network has about two hours of context, the polynomial had about ten minutes. |
| 91.1 | 2026-11-29 | A low-rank second-order form for the heart and oximeter formulas. | Both formulas were well below their networks (0.10 and 0.07). The EEG formula had taken its first clear gain from this form. |
| 91.3 | 2026-11-29 | The two-pass form with the low-rank form as its first pass, at one rank per line, and only for a line where a rank passed its rule. | Written before the result of 91.1 was read, so that the rank could not follow the result. |
| 50 | 2026-10-30 | How fold results are merged when the fold files also hold a decoded stage path: a fit night keeps the path of its own fold; an unseen night takes the majority over the folds. | The script that merges folds (`ens46.py`) points to this paragraph. The released lines use the mean posterior and no decoded path. |
