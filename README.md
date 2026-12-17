<!--
  README.md — Klimbat: small sleep stagers from open data
  Copyright 2026 Michal Planicka
  SPDX-License-Identifier: Apache-2.0
-->

<div align="center">

# Klimbat — small sleep stagers from open data

### Read one night of EEG, heart or oximeter signal → name the sleep stage of every 30 seconds.
**Fitted on open recordings. Scored on 994 clinic nights that no model had seen.**

[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-2a6fdb?style=for-the-badge)](LICENSE)
[![Weights and papers: CC BY 4.0](https://img.shields.io/badge/weights_·_papers-CC_BY_4.0-2a6fdb?style=for-the-badge)](LICENSE-CC-BY-4.0.txt)
[![Not a medical device](https://img.shields.io/badge/not_a-medical_device-b3261e?style=for-the-badge)](DISCLAIMER.md)

[![Fitted on open recordings](https://img.shields.io/badge/fitted_on-open_recordings-1f8a5b)](ATTRIBUTION.md)
[![Blind test](https://img.shields.io/badge/blind_test-994_unseen_clinic_nights-1f8a5b)](#how-to-read-the-numbers)
[![Failures published](https://img.shields.io/badge/failed_ideas-published_too-8a5cf6)](#what-did-not-work)
![Papers](https://img.shields.io/badge/papers-4-555)
[![Checks](https://github.com/Plantucha/klimbat/actions/workflows/check.yml/badge.svg)](https://github.com/Plantucha/klimbat/actions/workflows/check.yml)
[![Built with Claude Code](https://img.shields.io/badge/built_with-Claude_Code-D97757?logo=anthropic&logoColor=white)](https://claude.com/claude-code)

A byproduct project of **[Tepna](https://tepna.net)**  ·  [github.com/Plantucha/Tepna](https://github.com/Plantucha/Tepna)  ·  [doi:10.5281/zenodo.22068939](https://doi.org/10.5281/zenodo.22068939)

**The papers as pages: [plantucha.github.io/klimbat](https://plantucha.github.io/klimbat/)**

</div>

## Quick start

```bash
git clone https://github.com/Plantucha/klimbat && cd klimbat
python check_repo.py            # the repository checks itself: no recording and no weight file needed
python examples/one_night.py    # one public night (29 MB): signal, then table, then one stage per 30 s
node examples/my_night.mjs night.csv   # a night of your own oximeter (time, SpO2, pulse): one stage per 30 s
```

The example needs Python 3 with numpy, and Node.js 20 or later. No GPU and no account. The formulas and the
smallest EEG network are in the repository. The other weights are six files on the
[latest release](https://github.com/Plantucha/klimbat/releases/latest): four archives, `MANIFEST.json` and
`SHA256SUMS`.
`python reproducibility/fetch_weights.py --kind strap` downloads one archive, checks it and unpacks it.
`examples/my_night.mjs` needs Node.js alone. It runs the oximeter formula, which was tested on the oximeters of
sleep laboratories and on no consumer device; the head of the file says what to expect.
The versions that the checks run with are in `requirements.txt` (numpy) and in `requirements-full.txt`
(with SciPy and PyTorch, for the networks).

**Before you rely on it:**

- **There is no demo page here.** The repository holds models and reference code. The JavaScript evaluator
  of the formulas is the one piece a page can use as it is.
  To try a stager on your own recording in a browser, see the apps of [Tepna](https://tepna.net). Its
  oximeter app carries the oximeter formula of this repository (the same 2,300 numbers), its EEG app
  carries the EEG formula under the same id, and its heart app carries an earlier fit of the heart formula.
  The apps are separate code: the figures of this repository are for the files in this repository.
- **"Small" is true of a part.** The formulas, the 59-kilobyte EEG network and the strap line are small. The
  most accurate lines average in raw-signal networks of 4.5 to 13.1 million parameters
  ([Small is the point](#small-is-the-point)).
- **A finished night only.** Every model needs the whole recording. There is no live variant.
- **In-bed recordings only.** Every model was fitted on recordings made in bed, and every headline figure is from such recordings. The models do not
  handle wake outside the sleep period: on 153 open recordings that hold a day and a night, the EEG formula
  called 31 % of the wake epochs light sleep ([EEG paper](papers/eeg-paper.md), Section 4.8). Cut a longer
  recording to the time in bed first.
- **The test nights were scored more than once.** The headline figures are somewhat optimistic, and I give
  no correction ([How to read the numbers](#how-to-read-the-numbers)).

---

Tepna reads sleep recordings from consumer devices: a ring oximeter, a chest strap, an EEG headband.
It needed a **sleep-stage classifier** that runs inside a **single HTML page** and on small embedded
devices, with **no server and no licence fee**. I did not find one that was open, small and tested on
nights the models had never seen, so I built my own and named it **Klimbat**, Czech for *to nod off*. It may be useful to others, so the models, the
code and the full record of how they were made are here.

This work stands on other people's work. I fitted every model here on recordings that research groups
and clinics chose to publish under **open licences**. Without them there would be nothing to release.
I also learned from published stagers and from openly licensed pretrained weights, which served as
references and yardsticks. Each paper cites them, and [Thanks](#thanks) lists the corpora.

What **holds** is released as a model. What **failed** is reported with the same care:
see [What did not work](#what-did-not-work).

**This is research software. It is not a medical device. Do not use it for diagnosis.**

---

## How to read the numbers

A stager gives one stage for every 30 seconds of a night: **wake, light sleep, deep sleep or REM**. I
compare it with the stages a trained person gave to the same night in a sleep laboratory.

The score is **kappa**: agreement beyond chance. 0 means no better than chance, 1 means full agreement.

Unless a line says otherwise, the scores on this page come from **994 clinic nights that no model was
fitted on**. A separate session, which built no model, read the scores. Blind here means that no fit loaded
a label of these nights. It does not mean that the nights were scored once.

The scoring session scored the clinic set more than once while I built the oximeter and body lines
(seven reads for the oximeter line). A rule written first governed each read, and the papers list every
read. A figure chosen after several reads is somewhat optimistic, and I give no correction for it. The reads of the clinic set for this release are final, and the scoring session plans no further read of this set.

---

## The models

There are two kinds of model, and one word for a set of them.

| Word | Means |
|---|---|
| **network** | A small neural network. It gives the best scores. |
| **formula** | A table of numbers and a few lines of arithmetic. It scores lower, but you can print it, check it by hand and compute it on the smallest device. |
| **line** | One model, or the average of several models. The papers call an average an ensemble. |

| Model | Signal | Device | Size | Kappa |
|---|---|---|---|---|
| **EEG network line** | one or two EEG channels | headband · laboratory EEG | 40 files: 25 feature networks of 201,924 parameters and 15 raw-signal networks of 13.1 million | **0.71** (0.70 to 0.72) |
| **EEG formula** | one or two EEG channels | headband · laboratory EEG | 6,716 coefficients, two passes | **0.68** (no interval) |
| **Smallest EEG network** | one or two EEG channels | headband · laboratory EEG | three networks of 4,652 parameters, averaged; one 59-kilobyte file | **0.70** (0.69 to 0.71; one blind score) |
| **Heart line** | heartbeat times · breathing movement · ECG waveform | ECG and a breathing belt | 35 files: 5 feature networks of 222,596 parameters, 15 waveform networks of 250,916 and 15 raw-seconds networks of 6.7 million | **0.54** (0.53 to 0.55) |
| **Strap line** | heartbeat times · ECG waveform | chest strap | 20 files: 5 feature networks of 216,388 parameters and the 15 waveform networks | **0.51** (0.50 to 0.52) |
| **Heart formula** | the heart measurements | ECG and a breathing belt | 14,668 coefficients, two passes | **0.43** (0.42 to 0.44) |
| **Oximeter line** | blood oxygen · pulse rate, once a second | finger or ring oximeter | 20 files: 5 feature networks of 216,068 parameters and 15 raw-seconds networks of 4.5 million | **0.51** (0.50 to 0.52) |
| **Oximeter formula** | blood oxygen · pulse rate, once a second | finger or ring oximeter | 2,300 coefficients, two passes | **0.40** (0.39 to 0.41) |
| **Body line** | heart and oximeter together | ECG with a breathing belt, and an oximeter | no extra model: a plain average | **0.56** (0.55 to 0.57) |
| **Strap line with oximeter line** | the two lines together | chest strap and an oximeter | no extra model: a plain average | **0.54** (0.53 to 0.55) |

The range after a kappa is the central 95 % over nights drawn again. The EEG formula has none: the
scoring session reads it on these nights no further. The figures of the heart, strap, oximeter and body lines
are for nights scored one at a time, as a user scores them. The papers of version 0.2.0 printed these four
lines from a scoring in padded batches, which reads 0.002 to 0.003 higher (0.5375, 0.5162, 0.5104, 0.5585
against 0.5357, 0.5140, 0.5088, 0.5551). The strap line with the oximeter line read 0.5388 in batches and
reads 0.5373 for nights scored alone. The texts written before these reads, with time stamps, and their
results are in [`pre-statements/`](pre-statements/).

### From EEG

**EEG network line: kappa 0.71.** The average of two networks. The first reads 35 measurements of each
30 seconds (for example, the power of slow waves and of sleep spindles). It has about 200,000
parameters. The second reads the raw signal and is large, 13 million parameters. This line is the most
accurate one here, and it is not the small one. It is the **reference** for the small models.

**EEG formula: kappa 0.68.** 6,716 coefficients, in two passes. The first pass scores each 30 seconds
from its measurements. The second pass corrects that score by looking at the neighbouring minutes. No
neural network.

**Smallest EEG network.** Three networks of 4,652 parameters each, averaged (13,956 in all; the file also stores the mean and spread of the inputs, 76 numbers, so it holds 14,032 numbers), in one 59-kilobyte file, on the same 35 measurements. It has
**one blind score: 0.70** on the same 994 clinic nights. On a different cohort (730 nights from one
research study) it scored 0.78. That cohort is **not blind** for it, because the pretrained model
behind its teacher had seen part of it. The clinic nights had been used to score the other EEG models
before.

### From the heart

**Heart line: kappa 0.54.** Reads the time between heartbeats, the breathing movement and the ECG
waveform. It uses how the heart rate varies over 1 to 5 minutes, how heart and breathing move
together, and sudden rises in heart rate.

**Strap line: kappa 0.51.** The same idea without the breathing belt: heartbeat times and the ECG
waveform, as a chest strap records them.

**The waveform networks did not carry to five restricted research cohorts.** On 14,492 nights that no
model was fitted on, the heart line scores kappa 0.54 (0.5417, central 95 % 0.5388 to 0.5446). Without its
waveform networks it scores 0.56 (0.5584). Paired, the heart line is 0.0166 lower (0.0149 to 0.0183
lower), and it is lower on every cohort. Without the nights of the
MrOS cohort (the other four cohorts, 10,571 nights) it is 0.0072 lower (0.0054 to 0.0092
lower). The strap line scores 0.49 (0.4930, 0.4899 to 0.4959). On the
clinic nights the waveform networks added; on recordings like these the heart line without them is the
better stager. I expected a gain and wrote that down before the read. A look at the leads without labels
found no defect of the signal and no cause. The read, what I expected and the look are in
[`pre-statements/`](pre-statements/2026-12-07-restricted-cohorts-heart-strap.result.md)
([note 1](pre-statements/2026-12-07-restricted-cohorts-heart-strap.note-1.md)). A second look, at the beat
detector behind the feature member, found that it discards good beats on a part of the MrOS nights, so the
MrOS figure of the feature member is a lower bound: 0.4919, and 0.5058 with the repaired step that is
described under the feature code below
([note 2](pre-statements/2026-12-07-restricted-cohorts-heart-strap.note-2.md)).

**Beside a published heart-rate stager, on the same nights.** One openly licensed published stager reads
an ECG lead as the strap line does: SleepECG 1.0.0 with its shipped classifier. I ran it as shipped on
12,429 nights of four restricted cohorts that neither it nor any model here was fitted on, and the scoring
session scored all on three classes (wake, non-REM, REM).

| Kappa, three classes | Pool | SHHS visit 1 | SHHS visit 2 | MrOS | CFS |
|---|---|---|---|---|---|
| Heart line (ECG and belt) | 0.5867 | 0.6667 | 0.5906 | 0.4833 | 0.7556 |
| Strap line (ECG only) | 0.5302 | 0.6346 | 0.5492 | 0.3989 | 0.7099 |
| Published stager, with start time, age and sex | 0.5058 | 0.4345 | 0.5734 | 0.5431 | 0.4607 |
| Published stager, with the start time only | 0.5079 | 0.4387 | 0.5707 | 0.5449 | 0.4763 |
| Strap line minus stager | +0.0244 (+0.0189 to +0.0297) | +0.2001 | −0.0242 | −0.1441 | +0.2492 |
| Heart line minus stager | +0.0810 (+0.0756 to +0.0862) | +0.2323 | +0.0172 | −0.0597 | +0.2949 |

| Recall / precision, pool | wake | non-REM | REM |
|---|---|---|---|
| Heart line | 0.604 / 0.946 | 0.959 / 0.699 | 0.511 / 0.819 |
| Strap line | 0.533 / 0.946 | 0.955 / 0.672 | 0.495 / 0.753 |
| Published stager, with start time, age and sex | 0.867 / 0.640 | 0.662 / 0.798 | 0.400 / 0.702 |
| Published stager, with the start time only | 0.862 / 0.644 | 0.668 / 0.796 | 0.402 / 0.691 |

By the rule written before the read, the strap line is not worse than the stager on the pool, and it is
better. **Do not read that as a ranking.** Two limits are as large as the result. On its authors' own test
nights the stager reached kappa 0.55 in my run against the 0.70 of its documentation, so I may feed it
worse than its authors do; I gave it beats from its own detector, and its own reader takes annotated beat
times. And the cohorts disagree: the stager is clearly better than both lines in MrOS and clearly worse in
SHHS visit 1 and CFS. The lines here call sleep too often; the stager calls wake too often. Text, result and
a look at the feeding without labels:
[`pre-statements/`](pre-statements/2026-12-13-published-heart-stager-same-nights.result.md)
([note 1](pre-statements/2026-12-13-published-heart-stager-same-nights.note-1.md)).

**Heart formula: kappa 0.43.** The same two-pass form as the EEG formula, on the heart measurements.

The released heart models are refits on **twelve open corpora**. The experiments listed under what did
not work used thirteen.

### From a finger or ring oximeter

**Oximeter line: kappa 0.51.** Reads two numbers each second: blood oxygen and pulse rate. It is the
average of two networks. One uses 256 measurements (for example, oxygen dips and the rhythm of the
pulse rate). The other uses the raw seconds. It uses 40 to 80 minutes around each moment to place deep
sleep and REM.

**Oximeter formula: kappa 0.40.** 2,300 coefficients in two passes, on the same two numbers.

### Heart and oximeter together

**Body line: kappa 0.56.** The plain average of the earlier heart line (kappa 0.53, the heart line
before I added its waveform network) and the oximeter line. No extra model. It adds about 0.03 over
that heart member alone. That gain was measured in the batched scoring, on the 994 clinic nights.

**The gain did not carry to five restricted research cohorts.** On 14,453 nights that no model was fitted
on, the body line scores kappa 0.56 (0.5581, central 95 % 0.5551 to 0.5611) and its heart member alone
scores the same (0.5584 on its 14,492 nights). Paired, the body line is 0.0025 lower (0.0009 to 0.0041
lower). It is higher on three cohorts and lower on two, by 0.046 on one of them, where the oximeter line
is far below the heart member. A wearer of both devices should not count on the average being the better
of the two. The read and what I expected of it are in
[`pre-statements/`](pre-statements/2026-12-06-restricted-cohorts-oximeter-body.result.md).

**Strap line with oximeter line: kappa 0.54.** The plain average of the strap line and the oximeter line:
what a chest strap and a finger or ring oximeter give together. It is 0.02 below the body line, which
also reads a breathing belt, and 0.02 to 0.03 above each of its two members.

### What the stages give for a sleep report

**The sleep time of a night: every model beats one number for all nights. The time to fall asleep: none
does.** A sleep report shows more than stages: how long the sleep of the night was, how long it took to fall
asleep, how much wake there was in the night. On the 994 clinic nights I counted seven such figures from the
stages of each model and from those of the human scorer. The table gives the mean error of one night. Its
first row is the error of one number for every night (the median of the human scorer).

| Model | Total sleep time, min | Sleep efficiency, points | Time to fall asleep, min | Wake in the night, min | Time to first REM, min | REM sleep, min | Light sleep, min |
|---|---|---|---|---|---|---|---|
| *one number for every night* | *52.2* | *9.8* | *6.7* | *40.4* | *68.7 to 70.6* | *27.0* | *49.7* |
| EEG network line | 22.1 | 4.9 | 9.6 ‡ | 18.8 | 29.1 | 11.6 | 34.6 |
| smallest EEG network | 26.0 | 5.8 | 10.4 ‡ | 21.2 | 30.7 | 13.3 | 52.3 ‡ |
| heart line | 35.3 | 7.9 | 12.5 ‡ | 29.2 | 52.4 | 22.7 | 51.7 † |
| strap line | 34.1 | 7.6 | 9.6 ‡ | 30.7 | 56.6 | 21.9 | 52.9 ‡ |
| heart formula | 47.8 | 10.7 ‡ | 12.5 ‡ | 42.3 † | 79.3 ‡ | 30.5 ‡ | 51.0 † |
| oximeter line | 35.5 | 7.9 | 10.7 ‡ | 32.2 | 55.8 | 23.4 | 51.3 † |
| oximeter formula | 42.8 | 9.6 † | 10.3 ‡ | 38.4 † | 65.6 | 28.9 ‡ | 51.1 † |
| body line | 41.2 | 9.1 | 14.6 ‡ | 33.1 | 49.8 | 21.8 | 48.4 † |
| formula body line | 41.5 | 9.3 † | 10.7 ‡ | 37.1 | 66.7 † | 28.8 ‡ | 49.2 † |

† not apart from one number for every night; ‡ worse than it; no mark: better. Read on 13 December 2026,
stated and time-stamped before it ran. [`benchmarks/night-statistics`](benchmarks/night-statistics/README.md)
has the protocol, the intervals, the bias and the tables of confusions.

- The time to fall asleep runs from the first scored epoch to the first epoch of sleep. The median night of
  the human scorer has 3.5 minutes, so one number is hard to beat on these nights. Every model calls the
  onset late.
- Without EEG the models find too little REM sleep (9 to 23 minutes a night), and each stage is mostly
  mistaken for light sleep.
- One clinic, referred patients, one night each. The figures do not carry over to healthy sleepers at home.

---

## Small is the point

| What | Size |
|---|---|
| The formulas | 2,300 to 14,668 numbers |
| The small networks | 4,652 to about 250,000 parameters each |
| The networks that are not small | the raw-signal networks: 13.1 million parameters for EEG, 6.7 million in the heart line, 4.5 million in the oximeter line |

Each small model is small enough to run in a browser from **one HTML file**, or on an embedded board, with no
server. This repository holds the models and their reference code; it does not hold such a page.
For the three formulas it holds an evaluator in plain JavaScript with no dependency
([`formulas/stage_ref.mjs`](formulas/stage_ref.mjs)), so a page does not have to port the arithmetic.

Every model stages a **finished night**. It needs the whole recording before it gives the first stage, and
there is no variant for live use.

A **line** is heavier than one model. It averages networks fitted on five folds and several seeds, and
the EEG, heart and oximeter lines each include raw-signal networks. The formulas, the smallest EEG
network and the strap line have none.

The price of small is accuracy. Large published stagers that read the full pulse wave or many
laboratory channels score higher. Each paper says by how much.

---

## What did not work

I report failures with the same care as results. Each idea had its pass rule written down before the
run. Several looked good on my own data and then failed on unseen nights. **That gap is the main
lesson of the project.**

| Idea | What happened |
|---|---|
| **A ring alone, with the heartbeat taken from the finger pulse** | A ring has no ECG, so I took heartbeat times from the pulse wave of the finger sensor and fed them to the heart network. On 66 open nights it gained 0.08. On 2,029 unseen nights it lost 0.02 against the oximeter network alone. A check without labels showed why: the pulse wave matched 98.8 % of ECG beats on the open nights but 94.1 % on the unseen ones. |
| **One network on all body signals** | I gave one network the heart, belt and oximeter inputs together. It scored 0.04 below the plain average of the two separate stagers. Few open recordings carry every signal, so the joint network had little to learn from. In a second try the network learned from every night, with one group of signals hidden at random during the fit, so that it can stage from whatever is present. With both signals it then equalled the plain average, and with the oximeter alone it equalled the oximeter network. With the heart alone it lost 0.015. Not adopted. |
| **A learned way to combine the stagers** | I fitted a small model to weigh the stagers' outputs. It gave no gain over the plain average. |
| **A richer oximeter formula** | I let the formula use products of its inputs in a compact form. It gained 0.025 on my own data and lost 0.003 on unseen nights. |
| **A pretrained clinical-ECG model as the heart stager** | I used an openly licensed model, which others trained on short hospital ECGs, as a fixed front end with a small sleep model on top. It scored 0.39 alone and lowered the heart line when mixed in. Its makers built it for a different task; the result says nothing against the model itself. |
| **Pulse-wave beats in the heart formula** | I gave the formula beats from the finger pulse in place of ECG beats. It lost 0.04 to 0.05, mostly in recognising wake. |
| **A deep-sleep correction for the EEG network** | The EEG network finds too little deep sleep on some nights. A correction raised its deep-sleep amount on nights where a heart-based estimate disagreed. It gained 0.058 on 60 nights of one clinic. On 730 unseen nights it changed nothing (−0.002): it found more of the true deep sleep but also called more light sleep deep. Not adopted. |
| **One number to repair the deep-sleep amount of the EEG formula** | The formula finds too little deep sleep on some clinics. I raised its deep-sleep score by one factor (1.25) and read 175 nights of four open corpora that the formula was not fitted on. The error of the deep-sleep minutes did not fall (−0.7 minutes, interval spans zero). Two corpora had too little deep sleep and gained; one had too much and one was right, and both got worse. One number moves every clinic the same way. Not adopted. |
| **Loss terms for the amount of deep sleep, smallest EEG network** | I added terms to the fit that reward the right amount of deep sleep and sharper stage boundaries. The best variant lowered the error of the deep-sleep minutes by 0.55 minutes where the rule asked for 1.0, on my own data. Not adopted, and not sent to unseen nights. |
| **The first EEG formula on a frontal headband** | It scored 0.36 where the rule asked for 0.50. Frontal electrodes show much less deep sleep than laboratory electrodes, and the formula had not been built for that. |
| **More recordings in the heart fit** | Adding three more open corpora, and later the public clinic nights, gave gains too small for the rule, or a small loss. Not adopted. |

### Known weak points

- Deep sleep is the hardest stage for every model without EEG. Of the minutes of deep sleep of one night the heart, strap and formula lines know no more than one number for every night, the oximeter line knows less, and the body line a little more ([`benchmarks/n3-duration`](benchmarks/n3-duration/README.md)).
- The time to fall asleep. No model here, with EEG or without, gives the sleep onset latency of a single night better than one number for every night; every model calls the onset late, by 4 to 13 minutes on average. Only the EEG network line knows the minutes of light sleep of a night better than one number ([`benchmarks/night-statistics`](benchmarks/night-statistics/README.md)).
- A frontal headband under-reports deep sleep.
- Scores fall with age, with apnoea and on the nights of men. Inside five restricted cohorts, nights at 65 and over score 0.047 to 0.068 below nights under 65, nights with severe apnoea (index of 30 and over) 0.043 to 0.053 below nights with an index under 5, and the nights of men 0.032 to 0.053 below those of women, for the heart, strap, oximeter and body lines alike. Pooled, the heart line reads 0.65 on nights under 50 and 0.47 at 75 and over; the oximeter line 0.59 and 0.41. These are differences between groups, not effects ([apnoea severity](pre-statements/2026-12-12-kappa-by-apnoea-severity.result.md), [sex and age](pre-statements/2026-12-13-kappa-by-sex-and-age.result.md)).
- Every model stages a finished night. None works on a live signal.
- No figure here is for a consumer ring or chest strap. The heart, strap, oximeter and body lines were tested on the sensors of sleep studies and on one research wrist device.
- The repository holds no page that runs the models; it holds what such a page needs.
- The clinic test set was scored more than once, and the smallest EEG network's second cohort is not blind for it.
- One person built and scored everything here. No other group has repeated a figure yet.
- The MrOS figures of the heart feature member are a lower bound, because the beat detector discards good beats there. A repaired step raises the feature member from 0.4919 to 0.5058; the released step stays the default.

Each paper has a limitations section and a full list of runs, failed runs included.

---

## The papers

| # | Paper | Subject | DOI |
|---|---|---|---|
| 1 | [**EEG**](papers/eeg-paper.md) | A small network and a formula for one or two EEG channels. | [10.5281/zenodo.24862550](https://doi.org/10.5281/zenodo.24862550) |
| 2 | [**Heart**](papers/ecg-paper.md) | Staging from an ECG lead and a breathing belt, and from a chest strap. | [10.5281/zenodo.24862579](https://doi.org/10.5281/zenodo.24862579) |
| 3 | [**Oximeter**](papers/oximetry-paper.md) | Staging from blood oxygen and pulse rate at one sample a second. | [10.5281/zenodo.24862589](https://doi.org/10.5281/zenodo.24862589) |
| 4 | [**Body**](papers/body-paper.md) | What a device gains when it has both heart and oximeter. | [10.5281/zenodo.24862625](https://doi.org/10.5281/zenodo.24862625) |

Each paper opens with a summary in plain words and a short list of terms.

---

## What is in this repository

What is needed to check the work, and to run a released model on your own signal.
[`reproducibility/README.md`](reproducibility/README.md) says what a reader can and cannot make again.

| Folder | What it holds | Check it |
|---|---|---|
| [`papers/`](papers/) | The four papers and their figures. Each has a run ledger with the failed runs in it. The Markdown files are the source; [`papers/html/`](papers/html/) holds the same papers as pages in the preprint layout, made by `papers/build_html.py`. `papers/build_pdf.py` prints those pages to PDF files. | `python check_repo.py` [`papers/pdf/`](papers/pdf/) holds each page printed as a PDF file, by `papers/build_pdf.py`; a new printing differs in its bytes, not in its text. |
| [`formulas/`](formulas/) | The three formulas as plain files of numbers, with a reference evaluator in Python and one in JavaScript. | `python formulas/check_vectors.py`, `node formulas/check_vectors.mjs` |
| [`features/`](features/) | The code that turns a night of signal into the inputs of the models. Plain JavaScript, no dependency. | `node features/check_features.mjs` |
| [`networks/`](networks/) | The definitions of the networks, a loader for the weight files, and the smallest EEG network itself. | `python networks/check_networks.py` |
| [`fit/`](fit/) | The scripts that made every model, and the command of each. | |
| [`loader/`](loader/) | From the files a corpus publishes to the input tables of the fits: one conversion script per corpus, the table builder, a page on every corpus, and checksums of what I got. | `sha256sum -c loader/expected/…` |
| [`examples/`](examples/) | One public recording, one command, one prediction, checked against stored checksums. | `python examples/one_night.py` |
| [`tests/`](tests/) | What the chain does when a sensor is absent, drops out or sends a filler value. That a fit script reads the folder the loader builds. The reader of the clinic test set, on a made-up record. | `python tests/missing_signal.py` · `python tests/fit_reads_loader.py` · `python tests/clinic_set_reader.py` |
| [`model-cards/`](model-cards/) | One page per model family: what it predicts, what it needs, where it fails, what not to conclude. | |
| [`reproducibility/`](reproducibility/) | What can be made again, at five levels of cost, and what cannot. The corpus manifest, the data licences, a scorer, and one command per paper. | `python reproducibility/reproduce.py --paper eeg` |
| [`benchmarks/`](benchmarks/) | The deep-sleep duration benchmark: protocol, script and the first run on the released models. The night-statistics benchmark (the figures of a sleep report and the tables of confusions): protocol, script and the first run on the released models. | `python benchmarks/n3-duration/n3_duration.py --selftest`, `python benchmarks/night-statistics/night_stats.py --selftest` |
| [`pre-statements/`](pre-statements/) | The pre-statements of the scoring reads from 6 December 2026 on, each with time stamps that can be checked, and their results. | `python pre-statements/stamp.py verify` |
| [`RUN-RECORD.md`](RUN-RECORD.md) | What each numbered choice in the code fixed, and why. | |

Every check runs on synthetic signals. No recording is needed and none is included. Only the example in `examples/` downloads one public recording (29 MB).

The large weight files are release files, not part of the repository: 101 weight files and the 9 configuration files beside them, about 1.5 gigabytes.
They are attached to the [release page](https://github.com/Plantucha/klimbat/releases) as four archives, one for each kind of signal. Unpack the four into one folder beside `MANIFEST.json`.
The code, the formulas and the same weight files are also archived with a DOI: [10.5281/zenodo.24862629](https://doi.org/10.5281/zenodo.24862629). Each DOI on this page names all versions of its record and opens the newest one.
`MANIFEST.json` lists each with its checksum, and `SHA256SUMS` holds the checksums of the four archives and of `MANIFEST.json`:
`sha256sum -c SHA256SUMS` in the folder of the downloads checks them.
`python reproducibility/fetch_weights.py --kind eeg` (or `heart`, `oximeter`, `strap`, `all`) does the download, the two checks and the unpacking for one kind of signal.

The loader that reads each published corpus into the form the fit scripts expect is in [`loader/`](loader/).
I ran it again on every night of every open corpus and compared each table with the one the fit had read;
[`loader/expected/README.md`](loader/expected/README.md) gives the result for each table and every difference.
For the clinic test set this comparison is complete: I built the seven tables of all 994 nights without the labels and
compared them with the tables the scoring read. 994 of 994 nights are equal in every cell, for each table, and the
EEG series are equal in every sample (5,515,476,000 samples). The loader refused no night, and no count of this
comparison is open ([`loader/CORPORA.md`](loader/CORPORA.md)).

The beat detector is here as well. The heart code starts from a series of beats, and
[`features/heart/tepna/`](features/heart/tepna/README.md) holds the four files of Tepna that find them, in the
version the fits and the scoring ran, so the heart tables can be built from this repository alone.
`features/heart/beats.excerpt.mjs` shows how the detector was called. One limit of it is known: its beat quality
step discards good beats on a part of the MrOS nights. A repaired step was written down before its read
([`pre-statements/2026-12-08-beat-quality-step-repair.md`](pre-statements/2026-12-08-beat-quality-step-repair.md))
and read on 9 December 2026 under the released feature networks. No set fell by more than 0.003, so it is in
the loader as an option, `--beat-step repaired`, for the heart feature tables
([result](pre-statements/2026-12-08-beat-quality-step-repair.result.md)). The released step stays the default.

---

## Method, in four rules

- **Open recordings only.** I fitted the models on openly licensed recordings only.
- **The builder never sees the answers.** The session that built the models never saw the human stages
  of a test night. A separate session, which built nothing, read each result once.
- **The rule comes before the run.** Every experiment had its question and its pass rule written before
  it ran. Each paper's run ledger names the few exceptions.
- **Restricted cohorts are test sets only.** Restricted research cohorts served as test sets only,
  under their data-use agreements. I publish no per-night value of those cohorts.

---

## Thanks

I fitted the models on these open corpora. Thank you to the people who recorded, scored and published
them.

- Haaglanden HMC sleep staging database
- DOD-H, the Dreem Open Dataset of healthy adults
- MIT-BIH polysomnographic database
- UCD sleep apnoea database
- CAP sleep database
- iSLEEPS, first and second release
- COVISleep
- Mobile sleep lab
- AAUWSS wearable sleep study
- ANPHY-Sleep
- Surrey cEEGrid sleep data set
- BOAS, the Bitbrain Open Access Sleep dataset

The test nights are the labelled recordings of "You Snooze, You Win", the PhysioNet/Computing in
Cardiology Challenge 2018.

The licence and data record of each corpus are in [`ATTRIBUTION.md`](ATTRIBUTION.md). The full
citations are in the reference lists of the papers. If you use these models, please cite the corpora
as well as the papers.

---

## Licences

| What | Licence |
|---|---|
| **Code** | Apache License 2.0 ([`LICENSE`](LICENSE)) |
| **Network weights and formula coefficients** | Creative Commons Attribution 4.0, CC BY 4.0 ([`LICENSE-CC-BY-4.0.txt`](LICENSE-CC-BY-4.0.txt)) |
| **Papers and figures** | CC BY 4.0 |
| **Attribution** | [`ATTRIBUTION.md`](ATTRIBUTION.md) lists every corpus behind the weights, with its licence and the citation it asks for. |

I release only weights fitted on open recordings. No private or restricted recording was loaded to fit
them. One qualification: the small EEG net learned in part from the outputs of an openly licensed
pretrained model, which its authors trained on restricted cohorts.

---

## Notice

**Not a medical device.** These models and formulas do not diagnose or treat any condition and are not
FDA or CE cleared. They are for research and personal use only. See [`DISCLAIMER.md`](DISCLAIMER.md).

© 2026 Michal Planicka ([ORCID 0009-0008-3501-3596](https://orcid.org/0009-0008-3501-3596)). Klimbat, a byproduct
project of Tepna. Concept, architecture, algorithms. Code: Apache-2.0. Weights, coefficient tables, papers and
figures: CC BY 4.0. ◈ Made in Asheville, NC.
