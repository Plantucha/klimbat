# Small sleep stagers from open data

Tepna reads sleep recordings from consumer devices: a ring oximeter, a chest strap, an EEG headband. It needed a sleep-stage classifier that runs inside a single HTML page and on small embedded devices, with no server and no licence fee. I did not find one that was open, small and tested on nights the models had never seen, so I built my own. It may be useful to others, so the models, the code and the full record of how they were made are here.

This work stands on other people's work. I fitted every model here on recordings that research groups and clinics chose to publish under open licences. Without them there would be nothing to release. I also learned from published stagers and from openly licensed pretrained weights, which served as references and yardsticks. Each paper cites them, and the end of this page lists the corpora.

**This is research software. It is not a medical device. Do not use it for diagnosis.**

## How to read the numbers

A stager gives one stage for every 30 seconds of a night: wake, light sleep, deep sleep or REM. I compare it with the stages a trained person gave to the same night in a sleep laboratory.

The score is **kappa**: agreement beyond chance. 0 means no better than chance, 1 means full agreement.

Unless a line says otherwise, the scores on this page come from **994 clinic nights that no model had seen**. A separate session, which built no model, read each score once. The next paragraph names the exceptions.

The scoring session scored the clinic set more than once while I built the oximeter and body lines (seven reads for the oximeter line). A rule written first governed each read. The papers list every read.

## The models

There are two kinds of model.

- A **network** is a small neural network. It gives the best scores.
- A **formula** is a table of numbers and a few lines of arithmetic. It scores lower, but you can print it, check it by hand and compute it on the smallest device.
- A **line** is one model, or the average of several models. The papers call an average an ensemble.

### From EEG (a headband or any one or two EEG channels)

**EEG network line: kappa 0.71.** The average of two networks. The first reads 35 measurements of each 30 seconds (for example, the power of slow waves and of sleep spindles). It has about 200,000 parameters. The second reads the raw signal and is large, 13 million parameters.

This line is the most accurate one here, and it is not the small one. It is the reference for the small models.

**EEG formula: kappa 0.68.** 6,716 coefficients, in two passes. The first pass scores each 30 seconds from its measurements. The second pass corrects that score by looking at the neighbouring minutes. No neural network.

**Smallest EEG network.** 4,652 parameters, a 65-kilobyte file, on the same 35 measurements. It has one blind score: 0.70 on the same 994 clinic nights. On a different cohort (730 nights from one research study) it scored 0.78. That cohort is not blind for it, because the pretrained model behind its teacher had seen part of it. The clinic nights had been used to score the other EEG models before.

### From the heart (ECG and a breathing belt, or a chest strap)

**Heart line: kappa 0.54.** Reads the time between heartbeats, the breathing movement and the ECG waveform. It uses how the heart rate varies over 1 to 5 minutes, how heart and breathing move together, and sudden rises in heart rate.

**Strap line: kappa 0.52.** The same idea without the breathing belt: heartbeat times and the ECG waveform, as a chest strap records them.

**Heart formula: kappa 0.43.** The same two-pass form as the EEG formula, on the heart measurements.

The released heart models are refits on twelve open corpora. The experiments listed under what did not work used thirteen.

### From a finger or ring oximeter

**Oximeter line: kappa 0.51.** Reads two numbers each second: blood oxygen and pulse rate. It is the average of two networks. One uses 256 measurements (for example, oxygen dips and the rhythm of the pulse rate). The other uses the raw seconds. It uses 40 to 80 minutes around each moment to place deep sleep and REM.

**Oximeter formula: kappa 0.40.** 2,300 coefficients in two passes, on the same two numbers.

### Heart and oximeter together

**Body line: kappa 0.56.** The plain average of the earlier heart line (kappa 0.53, the heart line before I added its waveform network) and the oximeter line. No extra model. It adds about 0.03 over that heart member alone.

## Why small

- The formulas are 2,300 to 14,668 numbers.
- The small networks have from 4,652 to about 220,000 parameters.
- One model is not small: the raw-signal EEG network (13 million parameters). It is kept as a reference.
- Each small model runs in a browser from one HTML file, or on an embedded board. Nothing needs a server.

The price of small is accuracy. Large published stagers that read the full pulse wave or many laboratory channels score higher. Each paper says by how much.

## What did not work

I report failures with the same care as results. Each idea had its pass rule written down before the run. Several looked good on my own data and then failed on unseen nights. That gap is the main lesson of the project.

**A ring alone, with the heartbeat taken from the finger pulse.** A ring has no ECG, so I took heartbeat times from the pulse wave of the finger sensor and fed them to the heart network. On 66 open nights it gained 0.08. On 2,029 unseen nights it lost 0.02 against the oximeter network alone. A check without labels showed why: the pulse wave matched 98.8 % of ECG beats on the open nights but 94.1 % on the unseen ones.

**One network on all body signals.** I gave one network the heart, belt and oximeter inputs together. It scored 0.04 below the plain average of the two separate stagers. Few open recordings carry every signal, so the joint network had little to learn from.

**A learned way to combine the stagers.** I fitted a small model to weigh the stagers' outputs. It gave no gain over the plain average.

**A richer oximeter formula.** I let the formula use products of its inputs in a compact form. It gained 0.025 on my own data and lost 0.003 on unseen nights.

**A pretrained clinical-ECG model as the heart stager.** I used an openly licensed model, which others trained on short hospital ECGs, as a fixed front end with a small sleep model on top. It scored 0.39 alone and lowered the heart line when mixed in. Its makers built it for a different task; the result says nothing against the model itself.

**Pulse-wave beats in the heart formula.** I gave the formula beats from the finger pulse in place of ECG beats. It lost 0.04 to 0.05, mostly in recognising wake.

**A deep-sleep correction for the EEG network.** The EEG network finds too little deep sleep on some nights. A correction raised its deep-sleep amount on nights where a heart-based estimate disagreed. It gained 0.058 on 60 nights of one clinic. On 730 unseen nights it changed nothing (−0.002): it found more of the true deep sleep but also called more light sleep deep. Not adopted.

**The first EEG formula on a frontal headband.** It scored 0.36 where the rule asked for 0.50. Frontal electrodes show much less deep sleep than laboratory electrodes, and the formula had not been built for that.

**More recordings in the heart fit.** Adding three more open corpora, and later the public clinic nights, gave gains too small for the rule, or a small loss. Not adopted.

### Known weak points

- Deep sleep is the hardest stage for every model without EEG.
- A frontal headband under-reports deep sleep.
- Scores fall in older and sicker cohorts.

Each paper has a limitations section and a full list of runs, failed runs included.

## The papers

1. **EEG.** A small network and a formula for one or two EEG channels.
2. **Heart.** Staging from an ECG lead and a breathing belt, and from a chest strap.
3. **Oximeter.** Staging from blood oxygen and pulse rate at one sample a second.
4. **Body.** What a device gains when it has both heart and oximeter.

Each paper opens with a summary in plain words and a short list of terms.

## How it was tested

- I fitted the models on openly licensed recordings only.
- The session that built the models never saw the human stages of a test night. A separate session, which built nothing, read each result once.
- Every experiment had its question and its pass rule written before it ran. Each paper's run ledger names the few exceptions.
- Restricted research cohorts served as test sets only, under their data-use agreements. I publish no per-night value of those cohorts.

## Thanks

I fitted the models on these open corpora. Thank you to the people who recorded, scored and published them.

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

The test nights are the labelled recordings of "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018.

The licence and data record of each corpus are in `ATTRIBUTION.md`. The full citations are in the reference lists of the papers. If you use these models, please cite the corpora as well as the papers.

## Licences

- **Code:** Apache License 2.0.
- **Network weights and formula coefficients:** Creative Commons Attribution 4.0 (CC BY 4.0).
- **Papers and figures:** CC BY 4.0.
- **Attribution:** `ATTRIBUTION.md` lists every corpus behind the weights, with its licence and the citation it asks for.

I release only weights fitted on open recordings. No private or restricted recording was loaded to fit them. One qualification: the small EEG net learned in part from the outputs of an openly licensed pretrained model, which its authors trained on restricted cohorts.

## Notice

**Not a medical device.** These models and formulas do not diagnose or treat any condition and are not FDA or CE cleared. They are for research and personal use only.

© 2026 Michal Planicka, Tepna project. Concept, architecture, algorithms. Code: Apache-2.0. Weights, coefficient tables, papers and figures: CC BY 4.0. Made in Asheville, NC.
