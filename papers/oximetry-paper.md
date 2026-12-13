# Klimbat Oximeter: sleep staging from a finger oximeter with models fitted on openly licensed data only

Michal Planicka (ORCID 0009-0008-3501-3596), Tepna project

*Klimbat, the name of this set of small sleep stagers, is the Czech word for "to nod off".*

DOI of this paper, all versions: [10.5281/zenodo.24862589](https://doi.org/10.5281/zenodo.24862589). Code, formulas and network weights: [10.5281/zenodo.24862629](https://doi.org/10.5281/zenodo.24862629). This is version 10, of 13 December 2026, and it goes with version 0.4.5 of the code; the earlier versions are listed on the page of that DOI.

## Summary in plain words

A finger or ring oximeter stores two numbers each second through the night: blood oxygen and pulse rate. I asked how well sleep stages can be read from those two numbers alone, using only recordings that anyone may download and reuse.

On 994 clinic nights that my models had never seen, the best model agrees with human scorers at kappa 0.51 (four stages). A much simpler stager, a table of 2,300 numbers with no neural network, reaches 0.40. I also report four ideas that looked promising and failed when tested on unseen nights. I show why the network beats the table: it uses 40 to 80 minutes of the surrounding night to place deep sleep and REM.

## Terms used in this paper

- **Ensemble.** A finished stager: one model, or the average of a few models, that gives a stage for every 30 s of a night.
- **Four classes.** Wake, light sleep (N1 and N2), deep sleep (N3) and REM. N1 is not given apart: it is the stage on which human scorers agree least (kappa 0.24 in a meta-analysis [17]), and most sleep trackers for home use report these four classes.
- **Kappa.** Cohen's kappa: agreement with the human scorer beyond chance; 0 is chance, 1 is full agreement.
- **Fit side, out of fold.** Scores on the open recordings used for fitting, each night scored by a model that did not see that person. These figures guided choices and are not estimates.
- **Blind.** Scores on recordings that no model saw, evaluated once per question by a separate scoring session that fitted nothing. These are the estimates.
- **Closed-form stager, formula.** A stager that is a table of coefficients and a fixed piece of arithmetic, with no neural network.
- **Run.** One pre-stated experiment; the number in brackets after a figure points to its row in the run ledger (Appendix A).

## Abstract

*Background.* A finger oximeter records oxygen saturation and pulse rate once per second through the night. Stagers that read these two series exist, but the strong ones were fitted on cohorts whose data-use agreements bar redistribution, so neither the data nor the fit can be repeated by a reader.

*Methods.* I fitted four-class sleep stagers (wake, light, deep, REM) on six openly licensed corpora only, about 320 nights. One model reads 256 hand-made features per 30-second epoch through a whole-night network; a second reads the raw one-second series; the ensemble is their equal-weight mean. Beside the networks I fitted a closed-form stager: a two-pass formula of 2,300 coefficients. Every rule of adoption was written before its run. No test cohort took part in any fit: the session that built the models never loaded a test label, and a separate scoring session, which fitted nothing, scored each prediction once per pre-stated question.

*Results.* On 994 nights of a public clinical cohort that took no part in any fit, the network ensemble scores Cohen's kappa 0.5088 with each night scored alone, as a user scores it (central 95 % over nights drawn again 0.4988 to 0.5190). The first scoring, in padded batches, gave 0.510 (central 95 % of subject subsets 0.483 to 0.537). That cohort was scored more than once while the ensemble was built, each time under a rule written first, so it is not a clean test of the level. On five restricted cohorts, 14,461 nights, it scores 0.41 to 0.60. The formula scores 0.402 on the same 994 nights. A wrist device is a different problem: about 0.30 for the feature network and the ensemble, and 0.16 for the raw-seconds network. Four attempts to raise the ensemble failed blind or out of fold and are reported: a richer formula family, more open nights, the finger pulse wave as a heart source, and a fitted fusion.

*Conclusions.* Open data alone carry a finger-oximeter stager to kappa 0.51 on an unseen clinic. A formula that can be printed in a table reaches about four fifths of that kappa (0.40 against 0.51). The gap between the two is context: the networks place deep sleep and REM from 40 to 80 minutes of surrounding night.

## 1. Introduction

Sleep staging in the laboratory rests on the electroencephalogram. Outside the laboratory the common overnight sensor is far simpler: a finger or ring oximeter that reports oxygen saturation (SpO2) and pulse rate at 1 Hz. Both series move with the sleep stage. Pulse rate and its variability follow autonomic balance, which differs between non-REM and REM sleep; saturation follows breathing, which is steadier in deep sleep and irregular in REM. Staging from these series cannot match an EEG, but a four-class hypnogram of moderate agreement is useful where no EEG exists. Two examples are screening for sleep-disordered breathing, where events must be related to sleep and not to time in bed, and long home series.

Earlier work shows that a finger sensor carries stages. A convolutional and recurrent network on the pulse wave of a finger oximeter, fitted on 894 diagnostic recordings of patients with suspected sleep apnoea, reached a four-class kappa of 0.54 [1]. The same group later scored stages and respiratory events together from the pulse wave and SpO2 of 877 recordings, with a five-stage accuracy of 69 % [2]. An end-to-end network on the raw pulse wave, fitted on two restricted research databases with 2,374 patients, reports a median four-class kappa of 0.75 on a held-out part and 0.74 on an external database after transfer learning [3]. All three read the pulse waveform, sampled many times a second, and all three were fitted on clinic archives or restricted cohorts. Nearest to my input is a network on pulse-oximetry signals of apnoea patients across age groups [4], also fitted on restricted cohorts. Later work of this line trained one network on several sources at once, so that it holds its score on data it has not met; its abstract reports up to 21 % more kappa on external data than two earlier models [20]. A home system built on that network was validated in 53 patients with suspected sleep apnoea, with a kappa of 0.75 for three classes (wake, REM and non-REM) [21]. A model trained on public datasets reports a four-class kappa of 0.68 on 68 nights of a wrist device [22]. These three also read the pulse wave. For the saturation series itself, a set of 44 oximetry biomarkers with an open toolbox has been published [23]; its subject is the diagnosis of sleep apnoea and not the sleep stage. My input is poorer by design, the two 1 Hz numbers a consumer ring or a recording oximeter stores, and my fit is open.

Two things limit what a reader can do with the published stagers of this kind. First, the large cohorts with oximetry and scored sleep are held under data-use agreements. A model fitted on them cannot be released with its data, and a figure quoted for it cannot be reproduced without the same agreements. Second, the best models are networks whose weights explain nothing; a clinician or a device maker who wants to know why an epoch was called REM has no answer.

This paper takes both limits as design rules.

1. **Open data only in the fit.** Every model here is fitted on corpora with an open licence (CC0, CC BY 4.0 or ODC-By 1.0). The restricted cohorts are used once each, as blind tests.
2. **Blind evaluations by a second party.** The session that prepared data and fitted models never loaded a label of a test cohort. A separate scoring session scored each prediction folder once, after the model hashes were checked against the training record.
3. **Rules before runs.** Each run's adoption rule, its expected result and its limits were written down before the run. Expectations that turned out wrong are reported as such.
4. **A formula beside the network.** For the same input I fit a closed-form stager whose every coefficient can be printed, and I read it blind on the same nights.

The contribution is a set of measured answers. How far do open data carry an oximetry stager on an unseen clinic? How much of that survives in a formula? Which obvious improvements fail when tested blind? And what is it that the network uses and the formula lacks?

### 1.1 Relation to my earlier work

An earlier working draft of this study (October 2026) described an oximeter stager fitted on restricted research cohorts, about 14,700 nights, and tested on the public clinic cohort. This paper replaces that claim. Every model here is fitted on openly licensed nights only, the restricted cohorts are test sets, and no figure of the earlier restricted-fit models is quoted as a result. What is kept from the earlier work is method: the harmonisation of clinic signals to what a ring oximeter stores (Section 3.1), the feature definitions (Section 3.2; all 256 inputs of the present network come from the earlier feature list) and the decoding. The earlier tree learner and its larger feature set are not used.

## 2. Data and licences

### 2.1 Corpora in the fit

Six open corpora with overnight oximetry and sleep stages scored from a simultaneous sleep-laboratory recording (Table 1). Nights with an oximetry series, as loaded: iSLEEPS 37, UCD 25, CAP 103, BOAS 64, COVISleep 78 (of 89; eleven carry no oximeter), AAUWSS 14; 321 in all. Night counts are per signal as loaded: each paper keeps the nights that carry its own signal, so the count of one cohort or corpus can differ by a few nights between the companion papers. The list is the one stored with the fitted feature network.

Subjects and scoring, as each record states them:

- iSLEEPS, 100 recordings of 100 stroke patients, scored by the 2017 manual according to its data paper [5];
- the UCD database, 25 overnight recordings of 25 subjects, scored by one technologist under the Rechtschaffen and Kales rules;
- the CAP database, 108 recordings (16 of healthy subjects, 92 of patients), Rechtschaffen and Kales rules;
- COVISleep, 93 patients with one night each in its record (89 nights are in the set used here), scored by sleep physicians under the AASM rules (version not stated);
- AAUWSS, 13 subjects, one rater, AASM rules (version not stated) [6];
- BOAS, 128 nights, each laboratory recording annotated independently by three scorers under the AASM rules (the 2015 edition), the label being the stage given by at least two of them, with a fourth scorer deciding where all three differed.

Two of the six corpora were thus scored under the older rules and four under the newer ones. The mapping to four classes is given below, and a stager fitted on both carries a mixture of the two conventions for deep sleep.

**Table 1. Corpora in the fit of the oximetry ensemble.**

| corpus | population | licence | identifier |
|---|---|---|---|
| iSLEEPS, first release | stroke patients, sleep clinic | CC BY 4.0 | doi:10.5281/zenodo.14873844 |
| UCD sleep apnoea database | suspected sleep apnoea | ODC-By 1.0 | doi:10.13026/C26C7D |
| CAP sleep database | mixed sleep disorders and healthy | ODC-By 1.0 | doi:10.13026/C2VC79 |
| BOAS | healthy adults, sleep laboratory | CC0 | doi:10.18112/openneuro.ds005555.v1.1.3 |
| COVISleep | chronic insomnia, long-COVID study | CC BY 4.0 | doi:10.5281/zenodo.10527276 |
| AAUWSS | adults, wearable sleep study | CC BY 4.0 | doi:10.5281/zenodo.16919071 |

Each licence was checked at its record. Stages scored under the older eight-stage manual were mapped to four classes: wake; light (N1, N2; stages 1 and 2); deep (N3; stages 3 and 4); REM. One mapping function serves every corpus; movement time, artefact and unscored epochs carry no label and enter neither a fit nor a score.

### 2.2 Blind test cohorts

**The public test cohort.** The labelled half of the data of "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 [7]: 994 nights of 994 subjects from one clinical sleep laboratory, 892,262 scored epochs (run 64.6). Its licence is open (ODC-By 1.0), so a reader can repeat the evaluation. It was in no fit of this ensemble. It was evaluated several times as the ensemble was developed (section 6).

**Restricted cohorts.** Five community and clinical cohorts of a restricted research archive [8], 14,461 nights (Table 4), and one credentialed wrist-device set of 97 nights. They are held under data-use agreements, were never in a fit of this ensemble, and are reported as figures of the pool and of each whole cohort only, with no value of a night.

## 3. Methods

### 3.1 Input

Two series at 1 Hz per night: SpO2 in per cent and the device's pulse rate in beats per minute. No pulse waveform, no motion, no clock time. Samples that the device marks invalid, and values outside physiological limits, are treated as not measured. The limits, from the feature tool: SpO2 below 50 % or above 100 %, and pulse rate below 30 or above 200 beats per minute, count as implausible. A desaturation event that holds a sample below 50 % or a step above 4 % per second is voided as an artefact.

Harmonisation: SpO2 is reduced to an 8-second moving mean at 1 Hz in whole per cent, which is what a recording ring oximeter stores (one byte per second per signal). Pulse rate is the oximeter's own 1 Hz rate where the recording has one. Otherwise it is 60/RR from ECG beats (detector after Pan and Tompkins [9]; sensitivity and positive predictivity at least 99 % on three public beat databases) with a 4-second mean. Each feature is standardised within its own night: its median over the night is subtracted and the result is divided by its interquartile range. I confirmed this on the stored feature arrays of three nights of an open cohort (median 0.000 and interquartile range 1.000 in every column examined). The quality columns and the time of night are not standardised. The level of a night (a low mean SpO2, a fast pulse) is therefore not an input: the stager reads change within the night.

Feature sources: desaturation events by the 3 % criterion [10] (detectors differ [11]); pulse-rate band powers [4]; pulse-rate statistics on the 1 Hz device rate, which are not heart-rate variability in the sense of the Task Force [12]; cardiopulmonary coupling [13]. Decoding is by the Viterbi algorithm over scaled likelihoods [14].

### 3.2 Feature network

Per 30-second epoch, 256 named features of the two series (Appendix B). For each series: the mean, the standard deviation, the range between the 10th and 90th percentiles, the slope and the median absolute deviation, over windows of 60, 120, 300 and 600 seconds. For SpO2 also, over ten minutes: the count of desaturations of 3 % or more, the share of time inside one, the largest drop and the lag-one autocorrelation; and the log power of the series in three bands between 0.005 and 0.1 Hz, where periodic breathing shows. For pulse rate also: the log power in four bands between 0.004 and 0.40 Hz. Each of these 51 quantities enters in five forms: as computed, as its mean over 2, 10 and 30 epochs each side, and as a context form over 30 epochs. The position of the epoch in the night is the last feature. The share of missing input in the epoch and two flags saying which series are present bring the input to 259 columns (counted from the column list of the saved model).

The network reads the whole night at once: a non-causal dilated temporal convolution stack followed by a bidirectional recurrent layer and a linear read-out to four classes. Inside the fit, the pass that is kept is chosen on held-out fit nights after a hidden-Markov smoothing of the posterior with Viterbi decoding [14]. The stored posterior is the network's own, without that smoothing, and the stage of an epoch is the largest posterior. A 1x1 convolution maps the 259 inputs to 64 channels. Six residual blocks follow, each a dilated convolution of width 5 (dilations 1, 2, 4, 8, 16, 32; group normalisation, GELU, dropout 0.1) and a 1x1 convolution, for a receptive field of about two hours. The recurrent layer has width 64. The network has 216,068 parameters. It was fitted for 14 passes over the fit nights with uniform class weights (run 64.1). The optimiser is AdamW with weight decay 0.01 and a one-cycle learning-rate schedule that peaks at 0.002 after 15 % of the steps; a step is 16 nights and gradients are clipped at norm 1. Five fits that differ only in the random seed are averaged.

*How the unseen nights were scored, and a weakness of it.* The feature networks scored the unseen nights in batches of 32. The list of nights was the test corpora one after another, the public clinic set last, and inside a corpus the records in the order of their names. Each batch was padded with rows of zeros, on every input column and the presence flags too, to the length of its longest night. The padding changes the network's output for the other nights of the batch, because the normalisation layers and the recurrent layer also read the padded rows. I found this after the scoring. A night's output depends only on the padded length of its batch, not on which nights share the batch. The clinic nights are 617 to 1,140 epochs long (median 929). They fell into 32 batches padded to between 998 and 1,140 epochs; the first of these also held 27 nights of the corpus scored just before, so it holds 5 clinic nights. The release lists the padded length of every batch (`networks/scoring-batches.json`) and has a function that scores one night at a given padded length. Scored that way, one feature network gives the stored posteriors on all 994 clinic nights: largest difference 0.0002, another stage on 54 of 919,246 epochs. Scored alone, a night gets another stage on 1.9 % of its epochs from that network (no label was read for either count). The file covers the public clinic set only. Every feature-network figure in this paper is from the batched scoring. The kappa of nights scored alone was measured after the first version of this paper, on 6 December 2026: every line reads 0.002 to 0.003 lower than in batches (Section 4.8). The raw-seconds network scores each night alone and has no such effect.

### 3.3 Raw-seconds network

A U-shaped convolutional network after a published design [4] reads the two 1 Hz series of the whole night directly. Each series is centred and scaled per night. The network gives a class posterior per second, and the posterior of a 30-second epoch is the mean of its seconds. One fitted network has 4,495,892 parameters. Dropout is 0.5. It is fitted on five subject-grouped folds of the fit nights; ten per cent of the training subjects, chosen by a label-free hash, stop the fit early. A test night is scored by all five fold models and the posteriors are averaged (run 66.2). Three such runs with different seeds are averaged (run 67.8).

### 3.4 The ensemble

The ensemble for finger, ring and clinic oximeters is the equal-weight mean of the two networks' posteriors. No weight is fitted. It is 20 weight files: 5 feature networks of 216,068 parameters and 15 raw-seconds networks of 4,495,892, so the ensemble is not a small model even though its feature network is. For a wrist device the ensemble is the feature network alone (section 4.3). The device class is known before a night is staged, so the routing needs no label (run 67.1).

### 3.5 Closed-form stager

A multinomial logistic formula in two passes. The first pass is linear in the 259 inputs.

The second pass is linear in the same inputs and in 55 columns made from the first pass's posteriors of the same night:

- the posteriors of the two epochs before and after;
- their means over 5 and 10 epochs each side;
- their means over the 20, 40 and 80 minutes before and after the epoch, each side apart;
- the minutes since the first pass last called deep sleep, REM and wake.

This gives the formula the context that a per-epoch model lacks. A night's first-pass posteriors always come from a first-pass fit that did not hold that night. The fit target of the adopted variant is the feature network's out-of-fold posterior (a teacher [15]), not the label. The adopted formula has 2,300 coefficients (1,040 in the first pass, 1,260 in the second) (run 75.P4). Both passes are convex fits with an L2 penalty. The penalty is 1e-4 on the standardised coefficients; the solver is L-BFGS in double precision, restarted until the largest gradient entry is at most 1e-6 (run 75.P1, kept in run 75.P4). Three variants that differ in the target (teacher, label, mixed) were fitted; one was picked on the fit side before the blind evaluation.

### 3.6 Protocol

- **Folds** are grouped by subject. A subject's nights are never split between fit and held-out sides.
- **Fit-side figures** (out-of-fold on the fit corpora) select between variants. They are never quoted as estimates.
- **Blind evaluations.** For each evaluation, the fitting session writes the model hashes and the prediction folders; the scoring session checks the hashes, loads the labels, and scores once.
- **Pre-statement.** Each run has a written rule (the difference required, on which nights, with which interval), an expectation, and its limits, recorded before the run starts.
- **One-shot runs.** A run that crashes is restarted once under a fixed rule; an evaluation is never repeated.

### 3.7 Statistics

Agreement is Cohen's kappa [16] over all epochs of a cohort, four classes, at the largest posterior. Differences between two models on the same nights use a paired bootstrap over subjects, 1,000 resamples, 95 % percentile interval; the smallest p this allows is 0.001. The stability of the public-cohort figure is shown by 2,000 random subsets of 134 subjects (run 68.4). Every figure scores every epoch that carries a human stage. The released code can mark an epoch with no measured value as not scored; no figure of this paper applies that marker. On the clinic set, at three limits fixed before the read (no column of the epoch itself measured, under a quarter, under half), the marker would remove up to 1.1 % of the epochs and change the kappa by 0.000 to −0.005; it would raise no figure. **Many tests.** This paper reports many pre-stated tests on few test sets. Each interval is a 95 % interval for its own test, and I apply no correction for the number of tests. Among so many tests some intervals will exclude zero by chance, so a difference that passes its rule narrowly should be read with that in mind. The run ledger (Appendix A) lets a reader count the tests.

## 4. Results

### 4.1 The network ensemble on the public cohort

**Table 2. Public test cohort, 994 nights, four classes.**

| model | kappa | 2.5 % to 97.5 % of subject subsets | run |
|---|---|---|---|
| feature network, one seed (mean of five seeds, SD) | 0.454 (0.003) | | 64.6 |
| feature network, five seeds averaged | 0.475 | 0.447 to 0.501 | 68.4 |
| raw-seconds network, three runs | 0.473 | | 67.8 |
| **ensemble: mean of the two** | **0.510** | 0.483 to 0.537 | 68.4 |
| closed-form stager, 2,300 coefficients | 0.402 | | 75.P4 |
| first open-only formula | 0.374 | | 75.O1 |

Averaging seeds adds 0.02 to the feature network. The raw-seconds network alone equals it. Their mean adds a further 0.036 (paired: the ensemble against the feature network, confirmed on new seeds of the raw network at +0.033, interval +0.028 to +0.037) (run 67.8). The two networks err differently, and that, not either network's size, is where the gain comes from. Across 2,000 subsets of 134 subjects the ensemble's lowest figure is 0.458. Per-class figures are in Table 3.

**Table 3. Per-class figures on the 994 clinic nights.**

| model | kappa | per-night kappa, quartile / median / quartile | recall W / L / D / R | precision W / L / D / R |
|---|---|---|---|---|
| oximetry network ensemble | 0.5104 | 0.382 / 0.510 / 0.616 | 0.696 / 0.738 / 0.642 / 0.576 | 0.622 / 0.772 / 0.531 / 0.676 |
| closed-form oximetry stager | 0.4018 | 0.286 / 0.394 / 0.504 | 0.565 / 0.704 / 0.604 / 0.437 | 0.528 / 0.728 / 0.486 / 0.522 |
| body ensemble (heart + oximetry networks), thirteen heart corpora | 0.5603 | 0.439 / 0.565 / 0.661 | 0.818 / 0.758 / 0.584 / 0.616 | 0.596 / 0.794 / 0.639 / 0.800 |
| formula body ensemble, thirteen heart corpora | 0.4626 | 0.340 / 0.462 / 0.563 | 0.646 / 0.760 / 0.573 / 0.461 | 0.562 / 0.740 / 0.567 / 0.693 |
| body ensemble, released (heart member refitted on twelve corpora) | 0.5585 | not computed | 0.8188 / 0.7611 / 0.5760 / 0.6070 | 0.5945 / 0.7914 / 0.6459 / 0.8054 |
| formula body ensemble, released | 0.4614 | not computed | 0.6497 / 0.7581 / 0.5774 / 0.4524 | 0.5599 / 0.7398 / 0.5664 / 0.6881 |

These figures come from one descriptive evaluation by the scoring session, made after the models were fixed, under its own written rule: 994 clinic nights per line, no length or label mismatch. The evaluation selected nothing. W wake, L light, D deep, R REM. Rows marked released are the models refitted on twelve corpora, each evaluated once in run 99; their per-night quartiles were not computed in that evaluation; Section 4.8 prints per-night quartiles from the later read.

The oximetry ensemble is the most even of the body-signal models across classes. Its deep-sleep recall, 0.64, is the highest of any ensemble in the table, at the lowest deep precision (0.53): it calls deep sleep generously. The closed-form stager keeps the deep recall (0.60) and loses REM (0.44 against 0.58) and wake. With the heart network added, wake recall rises from 0.70 to 0.82 and REM precision from 0.68 to 0.80.


![per-class](figs/perclass-fig.png)

**Figure 1. Recall (circles) and precision (squares) per class on the 994 unseen clinic nights, for seven of the released models and means.** Deep sleep and REM are the hard classes for the models without EEG; the heart formula loses most in REM recall. The points are those of the batched scoring of the per-class table; for nights scored alone a point moves by 0.006 at most.

### 4.2 Restricted cohorts

**Table 4. Blind evaluations on restricted cohorts (run 67.8).**

| cohort | nights | feature network | network ensemble |
|---|---|---|---|
| Sleep Heart Health Study, visit 1 | 5,136 | 0.523 | 0.540 |
| Sleep Heart Health Study, visit 2 | 2,650 | 0.478 | 0.487 |
| Osteoporotic Fractures in Men Study | 3,916 | 0.411 | 0.422 |
| Multi-Ethnic Study of Atherosclerosis | 2,029 | 0.424 | 0.410 |
| Cleveland Family Study | 730 | 0.543 | 0.596 |

The ensemble is above the feature network on four cohorts and below it on one: on the multi-ethnic cohort the raw-seconds network alone is weak (0.349) and pulls the mean down by 0.013 (from the unrounded values). I do not know the cause; that cohort's oximeter and its sampling are the first things to examine. A user of that device class could be worse off with the ensemble than with the feature network alone, and the ensemble has no guard for it.

*Pooled, and each night scored alone (added 6 December 2026).* Table 4 gives no pooled figure and comes from the scoring in padded batches. After the release the scoring session read the released ensemble once more on the same 14,461 nights (11,182 persons), under a text that was time-stamped and published first (repository, folder `pre-statements/`). The interval is the central 95 % over persons drawn again 2,000 times inside each study. In batches the pool reads 0.4792 (0.4763 to 0.4821). With each night scored alone, as a user scores it, it reads 0.4811 (0.4782 to 0.4839): 0.5400 and 0.4872 on the two visits of the Sleep Heart Health Study, 0.4264 on the Osteoporotic Fractures in Men Study, 0.4116 on the Multi-Ethnic Study of Atherosclerosis and 0.5974 on the Cleveland Family Study. Alone is higher than batched by 0.0019 (0.0017 to 0.0020), the opposite direction to the clinic set (Section 4.8). The figure to quote for the released ensemble on these cohorts is 0.48. The companion body paper reports what this ensemble adds to a heart ensemble on the same nights: nothing on the pool, and a loss on the multi-ethnic cohort.

*By apnoea severity, sex and age (added 13 December 2026).* Two further reads on the same nights and the same stored outputs ask whether the pooled figures hide a dependence on the sleeper. Each was stated in a text that was time-stamped before the read (repository, folder `pre-statements/`, `2026-12-12-kappa-by-apnoea-severity` and `2026-12-13-kappa-by-sex-and-age`). Every difference is taken inside a cohort, and the cohorts are then averaged with their nights as weights; the interval is the central 95 % over persons drawn again 2,000 times. Nights with an apnoea-hypopnoea index of 30 and over against nights under 5: −0.0444 (−0.0537 to −0.0357). Women against men, on the four cohorts that enrolled both: +0.0529 (+0.0466 to +0.0589); I had expected a difference inside ±0.03. Nights at 65 and over against nights from 18 to under 65, on the four cohorts that hold both: −0.0667 (−0.0726 to −0.0609), larger in size than the −0.01 to −0.06 that I had expected. Pooled over the five cohorts the ensemble falls from 0.5945 on nights under 50 to 0.4141 at 75 and over; that pooled fall mixes age with cohort. These are differences between groups, not effects of apnoea, sex or age: inside a cohort the older nights and the nights of men also have more apnoea, and I made no joint model. Disturbed sleep and older sleep are also harder for the human scorer, so a part of each difference can be disagreement of the reference with itself.

### 4.3 A wrist device is a different problem

On 97 nights of a wrist-worn device the feature network scores 0.312, the ensemble 0.303 and the raw-seconds network alone 0.158 (run 67.8). Pulse rate from the wrist under motion and a different saturation sensor are not the finger problem with noise added. The ensemble therefore routes a wrist device to the feature network and claims nothing for it: this one small set is also where the routing rule came from.

### 4.4 The closed-form stager

The first open-only formula, per-epoch with short context, scores 0.374. A linear formula on the network's own 259 inputs scores 0.354, below it (difference -0.020, interval -0.028 to -0.011) (run 75.P3a): the inputs were not what the formula lacked. The two-pass formula, with its long second-pass window and the network as teacher, scores 0.402. That is +0.028 over the first formula (interval +0.019 to +0.036) and 0.073 below the feature network (interval -0.080 to -0.066) (run 75.P4).

On the five restricted cohorts the released closed-form stager was read once, on 6 December 2026, in the read described in Section 4.2: 0.4061 pooled over 14,461 nights (0.4033 to 0.4090). By cohort it scores 0.4538 and 0.4075 on the two visits of the Sleep Heart Health Study, 0.3619 on the Osteoporotic Fractures in Men Study, 0.3638 on the Multi-Ethnic Study of Atherosclerosis and 0.4803 on the Cleveland Family Study. That is 0.075 below the ensemble on the same nights. On the clinic set the distance is 0.108 (0.5104 against 0.402, in the batched scoring).

The pick rule deserves a sentence. Three variants were fitted and one was picked on the fit side before the blind evaluation. On the blind nights the other two read higher (0.411 and 0.408). I kept the pick: taking another after the evaluation would be a choice made on the test set. The three variants lie within 0.010 of each other, inside the band in which the fit-side order carries no information.

### 4.5 Four things that gave no improvement

1. **A richer formula.** A low-rank second-order family (per class a linear part plus signed squared projections, rank 8) gained +0.025 on the fit side with an interval clear of zero. It lost 0.003 blind with zero inside the interval (runs 91 to 93).
2. **More open nights.** Adding one large open clinic corpus, 285 recordings, to the fit lowered the out-of-fold score on the existing nights by 0.036 (run 95.2a). More nights of another clinic and device are not more of the same data.
3. **The finger pulse wave as a heart source.** An oximeter that streams its pulse waveform could feed a heart-rhythm model. Held out on two open corpora (66 nights) this added +0.079 to the oximetry network. Blind on 2,029 nights of a restricted cohort it subtracted 0.016, interval clear of zero (runs 96.1a, 96.2a). Label-free checks explain the reversal. On the open nights 98.8 % of ECG beats had their pulse beat; on the blind cohort 94.1 % at the median and 84 % or fewer on a quarter of the nights. The fit-side nights had passed a clipping gate that refused a third of their corpus and none of a blind sample (runs 96.3 to 96.4a). A held-out test on corpora of one laboratory family did not predict another sensor chain.
4. **A fitted fusion.** A fitted combination of member posteriors did not beat their plain mean (run 95.5a).

### 4.6 What a second signal adds

On the same 2,029 blind nights a heart model fed from the ECG adds +0.033 to the oximetry network (0.457 against 0.424) (run 96.2a). On the public cohort the equal-weight mean of the oximetry network and an open-only ECG network scores 0.560, against 0.510 and 0.530 for the two alone (run 95.3b). With the heart network refitted for release it scores 0.5585 (run 99.1f). A second signal helps; today it has to be an ECG.

### 4.7 Context

**Table 5. Share of its own whole-night calls that a network keeps when it sees only a window around the epoch (label-free).**

| window each side | REM | deep |
|---|---|---|
| 5 minutes | 0.07 | 0.20 |
| 20 minutes | 0.31 | 0.41 |
| 40 minutes | 0.71 | 0.69 |
| 80 minutes | 0.85 | 0.83 |

With five minutes of context the oximetry network makes 7 % of the REM calls it makes with the whole night. It needs 40 to 80 minutes to recover most of them. The first formula saw minutes; the second pass of the present formula exists to give it the rest. The limit of this diagnostic: the network was fitted on whole nights, so a cut window is an input it never met.

![context](figs/context-fig.png)

**Figure 2. How much night a network uses.** Share of its own whole-night REM and deep-sleep calls that a network keeps when it sees only a window around the epoch (label-free; the heart network and the oximetry network).

### 4.8 Nights scored alone, and intervals (added 6 December 2026)

Each read below was stated in a text written first; the text was time-stamped and published before the scoring session ran the read (repository, folder `pre-statements/`, with the results as they fell). The interval is the central 95 % of the pooled kappa over nights drawn again 2,000 times. The per-night figures use the 993 nights that have more than one human class. No read of this section selected a model, a member or a setting: each reports a figure of models fixed before it.

*Every night scored alone.* The five feature networks scored each of the 994 clinic nights by itself, with the public network code and the released weight files, and the ensemble was formed again as released. No label was read to make these posteriors. The scoring session then read the ensemble once.

| | In padded batches (the figure of this paper) | Each night alone | Central 95 % of the alone figure | Alone minus batched (central 95 %) |
|---|---|---|---|---|
| network ensemble | 0.5104 | 0.5088 | 0.4988 to 0.5190 | −0.0016 (−0.0021 to −0.0010) |

Before the read I expected a difference within 0.005 and no common direction. The size held. The direction did not: this ensemble, and the heart, strap and body ensembles of the companion papers, all read lower when a night is scored alone, each with an interval wholly below zero. The figure of this paper was therefore higher than what the released files give for a single night, by 0.002. I did not examine why the padding raised kappa. The figure to quote for the released ensemble is 0.5088. Scored alone, kappa per night has the quartiles 0.380, 0.508 and 0.614.

The comparisons inside this paper were made within the batched scoring, and I did not repeat them.

*Intervals of the batched figures.* Network ensemble 0.5104 (0.5003 to 0.5206), drawn over nights; the range in the abstract (0.483 to 0.537) is over subsets of subjects and is wider by its construction. Closed-form stager 0.4018 (0.3920 to 0.4114). The closed-form stager is no network and has no batch. Its kappa per night has the quartiles 0.286, 0.394 and 0.504, and 13 % of its nights lie below 0.2, against 5 % for the ensemble. A score that predicts, for one recording, how well a stager will agree with the experts has been built for staging from sleep-laboratory signals; it explained 42 % of the variance of the measured agreement [25]. I have no such score for the models of this paper.

### 4.9 The figures of a sleep report (added 13 December 2026)

Kappa asks whether each 30 seconds has the right stage. A sleep report gives other figures: the sleep time of the night, the time to fall asleep, the wake in the night, the time to the first REM sleep. One read gives the error of seven such figures on the 994 clinic nights, and the table of confusions. It was stated in a text that was time-stamped before the scoring session ran it (repository, `pre-statements/2026-12-13-night-statistics-clinic-set.md`, with the result beside it; protocol and script in `benchmarks/night-statistics`). No model ran: the read used the stored outputs of 5 December 2026, from the scoring in padded batches. Each quantity is counted on the epochs that carry a human stage, for the human scorer and for the model alike. Sleep onset is the first epoch of sleep, with no rule of persistence. The error is the mean absolute error over nights, with the central 95 % over nights drawn again 2,000 times. The constant guess gives every night one number, the median of the human scorer. The read selected no model.

| Quantity | Human median | Constant guess | network ensemble: error (central 95 %) | closed-form stager: error (central 95 %) |
|---|---|---|---|---|
| Total sleep time, min | 379.0 | 52.2 | 35.5 (33.3 to 37.8) | 42.8 (40.4 to 45.2) |
| Sleep efficiency, points | 85.3 | 9.8 | 7.9 (7.4 to 8.4) | 9.6 (9.1 to 10.2) † |
| Sleep onset latency, min | 3.5 | 6.7 | 10.7 (9.8 to 11.7) ‡ | 10.3 (9.4 to 11.2) ‡ |
| Wake after sleep onset, min | 59.5 | 40.4 | 32.2 (30.2 to 34.3) | 38.4 (36.2 to 40.6) † |
| REM latency, min | 132.0 to 133.5 | 70.5 to 70.6 | 55.8 (50.8 to 60.6) | 65.6 (60.7 to 70.4) |
| REM sleep, min | 56.5 | 27.0 | 23.4 (22.0 to 24.8) | 28.9 (27.4 to 30.6) ‡ |
| Light sleep, min | 261.0 | 49.7 | 51.3 (48.7 to 53.9) † | 51.1 (48.8 to 53.7) † |

† not apart from the constant guess (the interval of the error holds the error of the guess); ‡ above it, that is worse than the guess (the whole interval lies above). No mark: below the guess. REM latency is counted on the nights that have REM sleep by both sides.

| Quantity | network ensemble: bias (95 % limits of agreement) | network ensemble: rank correlation | closed-form stager: bias (95 % limits of agreement) | closed-form stager: rank correlation |
|---|---|---|---|---|
| Total sleep time, min | −9.5 (−106.8 to +87.9) | 0.708 | −5.6 (−118.0 to +106.8) | 0.596 |
| Sleep efficiency, points | −2.0 (−23.8 to +19.8) | 0.597 | −1.2 (−26.5 to +24.2) | 0.384 |
| Sleep onset latency, min | +7.7 (−25.0 to +40.5) | 0.400 | +3.8 (−31.0 to +38.5) | 0.269 |
| Wake after sleep onset, min | +1.7 (−88.6 to +92.1) | 0.588 | +1.8 (−100.8 to +104.4) | 0.429 |
| REM latency, min | −13.8 (−196.1 to +168.4) | 0.494 | −14.9 (−208.4 to +178.6) | 0.416 |
| REM sleep, min | −8.6 (−70.9 to +53.6) | 0.531 | −9.6 (−83.6 to +64.5) | 0.298 |
| Light sleep, min | −11.6 (−138.7 to +115.4) | 0.400 | −8.5 (−135.0 to +118.1) | 0.304 |

Bias is the model minus the human scorer; the limits of agreement are the mean ± 1.96 SD of that difference.

The network ensemble is not below the constant guess for the sleep onset latency (above) and the minutes of light sleep (not apart). The closed-form stager is not below the constant guess for the sleep efficiency (not apart), the sleep onset latency (above), the wake after sleep onset (not apart), the minutes of REM sleep (above) and the minutes of light sleep (not apart).

Both models are below the constant guess for the total sleep time, with errors of 35.5 and 42.8 minutes on nights whose median is 379 minutes of sleep. No model of the release, with EEG or without, is below the guess for the sleep onset latency. The human median is 3.5 minutes on these nights, so one number is hard to beat, and both models call the onset late. The closed-form stager is below the guess for the total sleep time and the REM latency only.

Before the read I wrote what I expected. Two guesses failed for the models of this paper. I expected too little wake after sleep onset; the bias is +1.7 and +1.8 minutes. I expected the recall of deep sleep to be the lowest of the four classes; for both models REM sleep is lowest (0.576 and 0.437). Four guesses held: the range of the error of the total sleep time (30 to 55 minutes), the REM latency as the quantity with the widest limits of agreement and a rank correlation under 0.5, deep sleep that is lost mostly to light sleep (33 and 36 % of the deep epochs), and wake that is mistaken mostly for light sleep.

Confusions of the network ensemble, in per cent of the epochs of each human stage:

| Human scorer | network ensemble: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 69.6 | 25.2 | 1.3 | 3.9 | 0.696 | 0.622 | 0.657 |
| light | 10.7 | 73.8 | 10.5 | 5.0 | 0.738 | 0.772 | 0.755 |
| deep | 1.9 | 33.3 | 64.2 | 0.6 | 0.642 | 0.531 | 0.582 |
| REM | 8.2 | 32.5 | 1.7 | 57.6 | 0.576 | 0.676 | 0.622 |

Confusions of the closed-form stager, in per cent of the epochs of each human stage:

| Human scorer | closed-form stager: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 56.5 | 32.5 | 4.2 | 6.8 | 0.565 | 0.528 | 0.546 |
| light | 11.9 | 70.4 | 10.9 | 6.8 | 0.704 | 0.728 | 0.716 |
| deep | 2.7 | 35.8 | 60.4 | 1.1 | 0.604 | 0.486 | 0.539 |
| REM | 13.3 | 40.7 | 2.3 | 43.7 | 0.437 | 0.522 | 0.476 |

The limits of this read: one scoring of one night is not the truth, and scorers differ most at sleep onset; the nights come from one clinic; and these nights were scored for kappa several times while the models were built, although no model was chosen by a quantity of this read.

## 5. Discussion

**How far open data go.** About 320 open nights carry a finger-oximeter stager to kappa 0.51 on an unseen clinic, and to 0.41 to 0.60 on five further cohorts (0.48 pooled over their 14,461 nights). The start of this programme, the same kind of network on an earlier open set, scored 0.438 (run 55). The rise came from three more open corpora, from averaging seeds, and from averaging two networks that err differently. None of these needed restricted data.

**What the range means.** The spread across cohorts (0.41 to 0.60) is larger than any gain reported here. It follows the cohort: age, apnoea burden and the oximeter. A single figure for "oximetry staging" does not exist; a paper should report the cohort beside the kappa.

**Formula and network.** The formula reaches 0.40 with 2,300 printable coefficients, the network 0.47 to 0.51 with weights. The context diagnostic says what separates them, and the failed richer family says what does not: more per-epoch flexibility bought nothing blind. For a device maker the formula has properties the network lacks. It can be shipped as a table, audited line by line, and run without a numerical library.

**Fit-side gains that vanish.** Three of the four failures in section 4.5 looked like gains before the blind evaluation. All three were tested on held-out nights of the same corpora, or of corpora of the same laboratory family. The lesson I take is about the test, not about the ideas: a held-out fold measures what happens on more nights of these clinics. The question a user asks is about another clinic and another sensor.

**Table 6. Published stagers that read a finger sensor (figures as their abstracts state them).**

| ref | input | fit data | test design | classes | figure |
|---|---|---|---|---|---|
| [1] | finger pulse wave | 894 clinic recordings, suspected sleep apnoea | within the same clinic data | 4 | kappa 0.54 (accuracy 68.5 %) |
| [2] | finger pulse wave and SpO2 | 877 clinic recordings, suspected sleep apnoea | within the same clinic data | 5 | accuracy 69 % |
| [3] | raw pulse wave | two restricted research databases, 2,374 patients | held-out part; external database after transfer learning | 4 | median kappa 0.75; 0.74 external |
| this work, network ensemble | 1 Hz SpO2 and pulse rate | about 320 open nights, six corpora | unseen clinic, 994 nights | 4 | kappa 0.510 |
| this work, closed-form stager | the same | the same | the same | 4 | kappa 0.402 |

The rows differ in three ways at once: the input (a waveform against two 1 Hz numbers), the size and kind of the fit (hundreds to thousands of clinic nights against about 320 open ones), and the test (inside the fitted population against a clinic never met). I cannot say from this table how much of the distance each accounts for. My pooled figure on restricted cohorts that were never fitted (Section 4.2) is the nearest thing I have to a like-for-like scale.

**The ceiling: agreement between human scorers.** Two trained scorers do not agree fully. A meta-analysis of eleven studies gives an overall five-stage kappa of 0.76 (95 % interval 0.71 to 0.81), with 0.57 for deep sleep and 0.69 for REM [17]. A 72-recording study under the current manual gives the same 0.76 [18]. When six, nine and twelve scorers scored the same recordings, all of them agreed on 46 %, 38 % and 32 % of the epochs [24]. In a programme with more than 2,500 scorers agreement with the majority score averaged 82.6 % and fell to 67.4 % for deep sleep, where telling N2 from N3 was the particular difficulty [19]. These are five-stage figures and mine are four-class, so they are a scale and not a target. They also say where to expect trouble: deep sleep is the stage on which humans agree least after N1, and it is the weak class of the heart and EEG ensembles of the companion papers. The oximetry ensemble is weakest on REM.

## 6. Limitations

Six limits bear on how these figures should be read.

First, the public cohort is not a clean test of the level of this ensemble. It was read seven times as the ensemble was built (run 71.5). Those reads guided development; the reads of section 4.8 came after the release and selected nothing. Each evaluation had its rule written first, and the seed-confirmed difference of section 4.1 is protected by that rule; but the level, 0.510, is the figure of a cohort that guided development. The restricted cohorts were read later and fewer times, and they are the cleaner estimate. The public cohort also comes from one clinic, so it measures one sensor chain and one scoring practice.

Second, the ensemble is not better than its parts everywhere. It is worse than its own feature-network member on one restricted cohort (section 4.2). On pulse rate taken at the wrist the raw-seconds network harms it, and the routing of wrist devices to the feature network rests on one set of 97 nights.

Third, the output has four classes. Light sleep is not split, and the fit corpora were scored under more than one manual; the mapping to four classes hides part of that difference, not all of it.

Fourth, cost and setting. The ensemble needs five passes of the feature network and fifteen of the raw-seconds network per night. And no test here is a home night with a consumer ring and a simultaneous scored EEG: every test signal comes from the oximeter of a sleep study or, in one set, from a research wrist device.

Fifth, the minutes of deep sleep. Kappa does not say how well a model measures the amount of deep sleep of a night. On the clinic set the ensemble's count has a mean absolute error of 31.9 minutes a night (central 95 % 30.2 to 33.6) and the closed-form stager's 33.5 (31.9 to 35.2); one constant guess for every night has 29.7. For the amount of deep sleep of a night both are worse than the constant (folder `benchmarks/n3-duration` of the release; batched outputs, run of 5 December 2026).

Sixth, no independent repetition. One person, working with AI assistance, fitted and scored everything in this paper. The scoring session is kept apart from the fitting session by procedure and by records, not by a second institution. No other group has yet repeated a figure of this paper; the release holds what a repetition needs.

## 7. Reproducibility

Every fit corpus is open and listed with its licence and identifier in Table 1. The closed-form stager can be released whole as a coefficient table with a reference implementation; a seeded synthetic test vector reproduces the fit's stored posteriors within 4e-7 (run 93.1). The network weights are fitted on open data only and can be released under the fit corpora's attribution terms. At publication the coefficient tables, the fitting and scoring code and the fitted network weights are released under open licences. Code is under Apache-2.0; weights, coefficient tables, text and figures are under CC BY 4.0. The attribution notice each fit corpus asks for goes with them. The code that reads each corpus into the common form is in the folder `loader` of the release, from version 0.2.0. Only weights fitted on open corpora are released, none that met a private recording. No recording, no per-night value and nothing from a restricted cohort is released. Nothing is released before publication. The run ledger, including every variant that failed, is Appendix A. It lists the reads up to 3 December 2026; the texts of the later reads are in the folders `pre-statements` and `benchmarks/n3-duration` of the release.

## Acknowledgements

This work exists because other people recorded, scored and shared their data openly. I thank the creators and the participants of: iSLEEPS, first release; UCD sleep apnoea database; CAP sleep database; BOAS, the Bitbrain Open Access Sleep dataset; COVISleep; AAUWSS wearable sleep study; and of the PhysioNet/Computing in Cardiology Challenge 2018 data, on which the blind estimate is read. Each is cited in the references and listed with its licence in Table 1. The restricted research cohorts were used under their data-use agreements and are acknowledged in the wording those agreements ask for.

**Restricted cohorts, used for verification only.** No model in this paper was fitted on these cohorts. They were used as a blind test. Only figures of the pool and of each whole cohort are printed, and no value of a night. The data came from the National Sleep Research Resource (NSRR): the Sleep Heart Health Study (SHHS), visits 1 and 2, Multi-Ethnic Study of Atherosclerosis (MESA), sleep exam, Osteoporotic Fractures in Men Study (MrOS), sleep visit and the Cleveland Family Study (CFS). I thank the participants and the investigators.

Citations: Zhang GQ, Cui L, Mueller R, Tao S, Kim M, Rueschman M, Mariani S, Mobley D, Redline S. The National Sleep Research Resource: towards a sleep data commons. J Am Med Inform Assoc. 2018;25(10):1351-1358. doi:10.1093/jamia/ocy064 · Quan SF, et al. The Sleep Heart Health Study: design, rationale, and methods. Sleep. 1997;20(12):1077-85. Dataset doi:10.25822/ghy8-ks59 · Chen X, Wang R, Zee P, Lutsey PL, Javaheri S, Alcántara C, Jackson CL, Williams MA, Redline S. Racial/ethnic differences in sleep disturbances: the Multi-Ethnic Study of Atherosclerosis (MESA). Sleep. 2015;38(6):877-88. doi:10.5665/sleep.4732. Dataset doi:10.25822/n7hq-c406 · Blackwell T, Yaffe K, Ancoli-Israel S, Redline S, Ensrud KE, Stefanick ML, Laffan A, Stone KL; Osteoporotic Fractures in Men Study Group. Associations between sleep architecture and sleep-disordered breathing and cognition in older community-dwelling men: the Osteoporotic Fractures in Men Sleep Study. J Am Geriatr Soc. 2011;59(12):2217-25. doi:10.1111/j.1532-5415.2011.03731.x. Dataset doi:10.25822/kc27-0425 · Redline S, Tishler PV, Tosteson TD, Williamson J, Kump K, Browner I, Ferrette V, Krejci P. The familial aggregation of obstructive sleep apnea. Am J Respir Crit Care Med. 1995;151(3 Pt 1):682-7. doi:10.1164/ajrccm/151.3_Pt_1.682. Dataset doi:10.25822/jmyx-mz90

Funding statements, as each cohort asks: The Sleep Heart Health Study (SHHS) was supported by National Heart, Lung, and Blood Institute cooperative agreements U01HL53916 (University of California, Davis), U01HL53931 (New York University), U01HL53934 (University of Minnesota), U01HL53937 and U01HL64360 (Johns Hopkins University), U01HL53938 (University of Arizona), U01HL53940 (University of Washington), U01HL53941 (Boston University), and U01HL63463 (Case Western Reserve University). The Multi-Ethnic Study of Atherosclerosis (MESA) Sleep Ancillary study was funded by NIH-NHLBI Association of Sleep Disorders with Cardiovascular Health Across Ethnic Groups (RO1 HL098433). MESA is supported by NHLBI funded contracts HHSN268201500003I, N01-HC-95159, N01-HC-95160, N01-HC-95161, N01-HC-95162, N01-HC-95163, N01-HC-95164, N01-HC-95165, N01-HC-95166, N01-HC-95167, N01-HC-95168 and N01-HC-95169 from the National Heart, Lung, and Blood Institute, and by cooperative agreements UL1-TR-000040, UL1-TR-001079, and UL1-TR-001420 funded by NCATS. The National Heart, Lung, and Blood Institute provided funding for the ancillary MrOS Sleep Study, "Outcomes of Sleep Disorders in Older Men," under the following grant numbers: R01 HL071194, R01 HL070848, R01 HL070847, R01 HL070842, R01 HL070841, R01 HL070837, R01 HL070838, and R01 HL070839. The Cleveland Family Study (CFS) was supported by grants from the National Institutes of Health (HL46380, M01 RR00080-39, T32-HL07567, RO1-46380). The National Sleep Research Resource was supported by the National Heart, Lung, and Blood Institute (R24 HL114473, 75N92019R002, 75N92025R00007).

## Declarations

- **Authorship.** One author, Michal Planicka.
- **Not a medical device.** These models and formulas do not diagnose or treat any condition and are not FDA or CE cleared. They are for research and personal use only. © 2026 Michal Planicka; text and figures under CC BY 4.0.
- **Use of AI.** The analysis code, the runs and the drafting of this text were done with AI assistance under the author's direction. The author set the questions and the rules, made every decision recorded in the run ledger, and is responsible for the content. No AI system is an author.
- **Competing interests.** None declared.
- **Funding.** The work had no outside funding.
- **Ethics.** I collected no data for this work. It is a secondary analysis of recordings that their creators published for reuse, or that a research resource provides under a data-use agreement. Approval by an ethics board and the consent of the participants were matters for the creators of each corpus, whose publications are cited. I held no key to the identity of any participant and made no attempt to identify one.

## References

1. Korkalainen H, et al. Deep learning enables sleep staging from photoplethysmogram for patients with suspected sleep apnea. Sleep. 2020;43(11):zsaa098. doi:10.1093/sleep/zsaa098
2. Huttunen R, Leppanen T, Duce B, et al. A comparison of signal combinations for deep learning-based simultaneous sleep staging and respiratory event detection. IEEE Trans Biomed Eng 2023;70(5):1704-1714. doi:10.1109/TBME.2022.3225268
3. Kotzen K, Charlton PH, Salabi S, et al. SleepPPG-Net: a deep learning algorithm for robust sleep staging from continuous photoplethysmography. IEEE J Biomed Health Inform 2023;27(2):924-932. doi:10.1109/JBHI.2022.3225363
4. Vaquerizo-Villar F, et al. An explainable deep learning approach for sleep staging in sleep apnea patients across all age subgroups from pulse oximetry signals. Eng Appl Artif Intell. 2025;162:112562. doi:10.1016/j.engappai.2025.112562
5. Maiti S, Sharma SK, Mythirayee S, Rajendran S, Bapi RS. Polysomnography dataset for sleep analysis in ischemic stroke patients. Sci Data 2026;13(1). doi:10.1038/s41597-026-06747-w
6. Djanian S, Nielsen TD, Nielsen SH, Bruun A. Towards real-time sleep stage classification: a deep learning approach leveraging PPG and ECG. Physiol Meas 2026. doi:10.1088/1361-6579/ae5458 (the citation that the record of the wearable sleep study asks for)
7. Ghassemi MM, Moody BE, Lehman LH, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018. Comput Cardiol (2010) 2018;45. doi:10.22489/cinc.2018.049
8. Zhang GQ, et al. The National Sleep Research Resource. J Am Med Inform Assoc. 2018;25(10):1351-1358. doi:10.1093/jamia/ocy064
9. Pan J, Tompkins WJ. A real-time QRS detection algorithm. IEEE Trans Biomed Eng. 1985;32(3):230-236. doi:10.1109/TBME.1985.325532
10. Berry RB, et al. Rules for scoring respiratory events in sleep. J Clin Sleep Med. 2012;8(5):597-619. doi:10.5664/jcsm.2172
11. Terrill PI. A review of approaches for analysing obstructive sleep apnoea-related patterns in pulse oximetry data. Respirology. 2020;25(5):475-485. doi:10.1111/resp.13635
12. Task Force. Heart rate variability: standards of measurement, physiological interpretation and clinical use. Circulation. 1996;93(5):1043-1065. doi:10.1161/01.CIR.93.5.1043
13. Thomas RJ, et al. An electrocardiogram-based technique to assess cardiopulmonary coupling during sleep. Sleep. 2005;28(9):1151-1161. doi:10.1093/sleep/28.9.1151
14. Rabiner LR. A tutorial on hidden Markov models. Proc IEEE. 1989;77(2):257-286. doi:10.1109/5.18626
15. Hinton G, Vinyals O, Dean J. Distilling the knowledge in a neural network. arXiv:1503.02531. 2015.
16. Cohen J. A coefficient of agreement for nominal scales. Educ Psychol Meas. 1960;20(1):37-46. doi:10.1177/001316446002000104
17. Lee YJ, Lee JY, Cho JH, Choi JH. Interrater reliability of sleep stage scoring: a meta-analysis. J Clin Sleep Med 2022;18(1):193-202. doi:10.5664/jcsm.9538
18. Danker-Hopfe H, Anderer P, Zeitlhofer J, et al. Interrater reliability for sleep scoring according to the Rechtschaffen & Kales and the new AASM standard. J Sleep Res 2009;18(1):74-84. doi:10.1111/j.1365-2869.2008.00700.x
19. Rosenberg RS, Van Hout S. The American Academy of Sleep Medicine inter-scorer reliability program: sleep stage scoring. J Clin Sleep Med 2013;9(1):81-87. doi:10.5664/jcsm.2350
20. Attia S, Shani Hershkovich R, Tabakhov A, Ang A, Oksenberg A, Tauman R, Behar JA. SleepPPG-Net2: deep learning generalization for sleep staging from photoplethysmography. Physiol Meas 2025;46(12). doi:10.1088/1361-6579/ae1a34
21. Attia S, Oksenberg A, Levy J, et al. Clinical validation of artificial intelligence algorithms for the diagnosis of adult obstructive sleep apnea and sleep staging from oximetry and photoplethysmography-SleepAI. J Sleep Res 2026;35(1):e70093. doi:10.1111/jsr.70093
22. Constantin L, Horvath CM, Baty F, et al. Towards long-term sleep staging via wearable reflective photoplethysmography. Sleep 2026;49(3). doi:10.1093/sleep/zsaf246
23. Levy J, Alvarez D, Rosenberg AA, Alexandrovich A, Del Campo F, Behar JA. Digital oximetry biomarkers for assessing respiratory function: standards of measurement, physiological interpretation, and clinical use. NPJ Digit Med 2021;4(1):1. doi:10.1038/s41746-020-00373-5
24. Bakker JP, Ross M, Cerny A, et al. Scoring sleep with artificial intelligence enables quantification of sleep stage ambiguity: hypnodensity based on multiple expert scorers and auto-scoring. Sleep 2023;46(2):zsac154. doi:10.1093/sleep/zsac154
25. Ganglberger W, Nasiri S, Sun H, et al. Refining sleep staging accuracy: transfer learning coupled with scorability models. Sleep 2024;47(11):zsae202. doi:10.1093/sleep/zsae202

## Appendix A. Run ledger, including the failed variants

Every row had its rule written and recorded before the run. Blind evaluations were made once each by the scoring session.

| run | date | question | result | outcome |
|---|---|---|---|---|
| 54.9 | 2026-11-09 | a published U-Net design, reimplemented, as a comparator (fitted on restricted cohorts: history, it counts for nothing here) | the published figures were not reproduced; on the pool 0.687 against 0.714 for the feature network of that time | comparator only |
| 55 | 2026-11-10 | the first feature network fitted on open corpora only | 0.4383 blind | the starting point |
| 63.9 | 2026-11-12 | three more open corpora in the fit, two of them with oximetry | 0.4533, +0.0150 (+0.0089 to +0.0213); restricted pool +0.0167 | adopted |
| 64.6 | 2026-11-14 | the mean of five seeds | 0.4746; single seeds near 0.45 | adopted |
| 66.8 | 2026-11-14 | a raw-seconds network averaged with the feature network | 0.5133 against 0.4746, +0.0387 (+0.0339 to +0.0438); restricted pool +0.0186 | adopted |
| 67.8 | 2026-11-14 | the same on new seeds of the raw-seconds network; a wrist set read beside it | +0.0326 (+0.0278 to +0.0371); the ensemble scores 0.5104; wrist set 0.312 for the feature network, 0.303 for the ensemble | **line adopted** for finger, ring and clinic oximeters; wrist devices go to the feature network |
| 65.4, 68.4 | 2026-11-14 | the public-cohort figure on 2,000 subsets of 134 subjects | ensemble: median 0.510, 2.5th percentile 0.483, minimum 0.458 | descriptive |
| 69.10 | 2026-11-15 | a second expansion of the fit set | wrist set +0.0043 (0.3167 against 0.3124, 97 nights, point rule) | adopted for wrist devices only |
| 71.5 | 2026-11-15 | the newer feature network with the raw-seconds network of 67 | +0.0048 (0.5152 against 0.5104; +0.0032 to +0.0065); guard +0.0023 | not adopted: both clauses missed by a small margin |
| 75.P0 | 2026-11-19 | a closed formula for this signal, in the sense of the EEG formula: columns, degree, teacher and adoption rule fixed before any fit | none (pre-statement; the teacher is the feature network's out-of-fold posterior, written the same day) | plan |
| 75.P3 | 2026-11-23 | first pass alone, linear in the inputs: which fit target, by the fit names only | selection only, no estimate | teacher target carried to the blind evaluation, label target beside it |
| 75.P3a | 2026-11-23 | first pass alone against the earlier open-only formula | 0.3540 against 0.3743, -0.0202 (-0.0279 to -0.0114); label target 0.3594, -0.0149 (-0.0226 to -0.0066) | not adopted; a single pass loses to the earlier formula |
| 75.P4, 75.P5 | 2026-11-23, 2026-11-24 | a second pass over the first pass's posteriors of the same night; the pick among three fit targets by the fit names only | selection only, no estimate | the teacher-target variant picked |
| 75.P6 | 2026-11-24 | the pick against the earlier open-only formula | 0.4018 against 0.3743, +0.0275 (+0.0194 to +0.0361); against the feature network of that time 0.4746, -0.0728 (-0.0798 to -0.0661). The two variants not picked scored 0.4075 and 0.4106 beside it | **closed-form stager adopted**, 2,300 coefficients; the pick stayed as pre-stated although both other variants read higher, since taking one would be a choice on the blind set |
| 91.2 to 91.5 | 2026-11-29 | a low-rank second-order family for the formula (rank 8) | +0.025 on the fit side; −0.003 blind with zero inside the interval | not adopted |
| 93.1 | 2026-11-29 | hand-off of the formula as a coefficient table | a seeded synthetic vector reproduces the stored posteriors within 4e-7 | done |
| 95.2a | 2026-11-30 | one large open clinic corpus (285 recordings) added to the fit | −0.036 out of fold on the existing nights | corpus not used |
| 95.5a | 2026-11-30 | a fitted fusion of member posteriors | no gain over the plain mean | closed |
| 96.1a to 96.4a | 2026-12-01 | the finger pulse wave as a heart source | +0.079 on 66 held-out open nights; −0.016 blind on 2,029 nights | closed |

Row 71.5 is the reason the limitations name seven evaluations of the public cohort: both parts of that pair had been seen on the test sets before the choice.

## Appendix B. The 256 features

Each quantity below enters in five forms (as computed; mean over 2, 10 and 30 epochs each side; a context form over 30 epochs), except the last row.

| series | quantity | windows | count |
|---|---|---|---|
| SpO2 | mean, standard deviation, 10th-to-90th percentile range, slope, median absolute deviation | 60, 120, 300, 600 s | 20 |
| SpO2 | count of desaturations of 3 % or more; share of time in desaturation; largest drop; lag-one autocorrelation | 10 min | 4 |
| SpO2 | log power, 0.005 to 0.02 Hz, 0.02 to 0.05 Hz, 0.05 to 0.1 Hz | | 3 |
| pulse rate | mean, standard deviation, 10th-to-90th percentile range, slope, median absolute deviation | 60, 120, 300, 600 s | 20 |
| pulse rate | log power, 0.004 to 0.02 Hz, 0.01 to 0.04 Hz, 0.04 to 0.15 Hz, 0.18 to 0.40 Hz | | 4 |
| | position of the epoch in the night (one form) | | 1 |

51 quantities in five forms, and one more: 256.
