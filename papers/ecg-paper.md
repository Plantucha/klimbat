# Klimbat Heart: sleep staging from one ECG lead, fitted on open data only: a network, a chest-strap version and a closed-form stager

Michal Planicka (ORCID 0009-0008-3501-3596), Tepna project

*Klimbat, the name of this set of small sleep stagers, is the Czech word for "to nod off".*

DOI of this paper, all versions: [10.5281/zenodo.24862579](https://doi.org/10.5281/zenodo.24862579). Code, formulas and network weights: [10.5281/zenodo.24862629](https://doi.org/10.5281/zenodo.24862629). This is version 11, of 14 December 2026, and it goes with version 0.4.6 of the code; the earlier versions are listed on the page of that DOI.

## Summary in plain words

A chest strap or an adhesive patch can record the heart's electrical signal (ECG) for weeks at home. I asked how well sleep stages can be read from that one signal, using only recordings that anyone may download and reuse.

On 994 clinic nights that my models had never seen, the best model agrees with human scorers at kappa 0.54 when a breathing belt is worn as well. From the ECG alone, as a chest strap gives it, the figure is 0.51. A published network trained on about sixteen times as many restricted nights scores 0.55 on the same clinic's nights. A much simpler stager, a table of numbers with no neural network, reaches 0.43. I also report seven ideas that failed their tests, among them two pretrained models and two attempts to add more training nights.

## Terms used in this paper

- **Ensemble.** A finished stager: one model, or the average of a few models, that gives a stage for every 30 s of a night.
- **Net.** A small neural network.
- **Four classes.** Wake, light sleep (N1 and N2), deep sleep (N3) and REM. N1 is not given apart: it is the stage on which human scorers agree least (kappa 0.24 in a meta-analysis [16]), and most sleep trackers for home use report these four classes.
- **Kappa.** Cohen's kappa: agreement with the human scorer beyond chance; 0 is chance, 1 is full agreement.
- **Fit side, out of fold.** Scores on the open recordings used for fitting, each night scored by a model that did not see that person. These figures guided choices and are not estimates.
- **Blind.** Scores on recordings that no model saw, evaluated once per question by a separate scoring session that fitted nothing. These are the estimates.
- **Closed-form stager, formula.** A stager that is a table of coefficients and a fixed piece of arithmetic, with no neural network.
- **Posterior.** The four probabilities (one per stage) that a model gives to a 30 s epoch.
- **Run.** One pre-stated experiment; the run numbers in the tables point to rows of the run ledger (Appendix A).

## Abstract

**Background.** Published heart-signal sleep stagers are mostly fitted on thousands of nights of restricted research cohorts and tested inside the same data. I ask what one ECG lead gives when every fitted night comes from an openly available corpus and every test cohort is unseen.

**Methods.** The experiments fitted models on 686 nights of 13 openly available corpora (667,285 epochs). Twelve carry an explicit open licence and one states no terms for its data. The released models are refits on 630 nights of the twelve licensed corpora only. Three kinds of model read the same lead. The feature net takes 361 hand-made inputs per 30 s epoch into a small whole-night sequence network. The waveform net takes the ECG at 128 Hz into a small convolutional encoder and the same sequence head. The closed-form stager is a two-pass multinomial formula: a coefficient table with no network. Each change was adopted or dropped by a rule written before its run. A separate scoring session, which fitted nothing, scored the unseen cohorts once per question.

**Results.** On 994 unseen clinic nights (four classes: wake, light, deep, REM) the heart ensemble scores kappa 0.5357 (central 95 % 0.5255 to 0.5462) with a breathing-belt block and 0.5140 (0.5039 to 0.5246) from the ECG alone, the case of a chest strap. Both figures are for each night scored alone, as a user scores it. The first scoring, in padded batches, gave 0.5375 and 0.5162, and the other network figures below come from that scoring. These are the released models, fitted on twelve corpora; with a thirteenth, later removed, the figures were 0.5429 and 0.5135. A published network fitted on more than 10,000 restricted nights scores 0.55 on the same public clinic set. The closed-form stager scores 0.4303. On 14,492 nights of restricted cohorts, never fitted, the earlier ensemble scores 0.5552 as refitted (0.5572 with thirteen corpora). Adding a large clinical cohort to the thirteen-corpus fit lowered its figure (−0.0065, p 0.002). The equal-weight mean of the heart net and an oximetry net scores 0.5585, with no fitted weight.

**Conclusions.** One ECG lead, open data only, gives a four-class kappa a little above 0.5 on unseen clinics. That is within 0.04 of a model fitted on about sixteen times as many restricted nights and evaluated on the same clinic. The waveform adds to beat features only as a second member of a mean, and on five restricted cohorts read after the release that gain did not carry (Section 4.2); a breathing signal is worth about 0.02 for the released models (0.03 with thirteen corpora). A fitted fusion, a pretrained sleep encoder and more fit nights of the wrong kind each failed their rules.

## 1 Introduction

A night in a sleep laboratory gives one hypnogram. A chest strap or an adhesive patch records an electrocardiogram (ECG) for weeks at home. Heart rhythm changes with sleep stage: heart period lengthens and steadies in deep sleep, becomes irregular in rapid-eye-movement (REM) sleep, and reacts to every arousal. [1, 2] A stager that reads only the ECG would therefore put sleep architecture within reach of long home recordings, at a quality below the electroencephalogram but far above movement alone.

A decade of work has shown that this is possible. Recurrent networks on heart-rate variability reach a four-class Cohen's kappa near 0.6 [3, 4]. A network fitted on more than ten thousand nights of instantaneous heart rate reaches 0.66 on held-out nights of the fit cohorts and 0.55 on an independent clinic set [5]. ECG with a respiratory effort signal reaches 0.585 for five stages [6]. A recent feed-forward network on one ECG lead reports a median five-stage kappa of 0.725 [7]. A heart-rate network validated on 994 recordings of the challenge set that is also my test set [9] reports a kappa of 0.60 for three classes (wake, non-REM and REM) and, in its four-class form, a sensitivity of 0.38 for deep sleep [22]. A network on heart-period series reports a four-class kappa of 0.79 from the ECG of a sleep recording and 0.76 from a chest strap, in 136 poor sleepers [23]. A patch with one ECG lead and impedance breathing, in 92 patients under cross-validation, found the breathing signal and the heart period to be its most useful inputs [24]. A review of deep learning on the ECG lists sleep staging among its established tasks [8].

Three properties of this literature limit what a reader can take from it. First, the fits rest on restricted research cohorts or private clinic archives, so a reader cannot repeat the fit, and a device maker cannot ship it without the data owner's terms. Second, most figures are evaluated on a held-out part of the same cohorts that were fitted, which measures memory of a cohort's recording chain and scoring habits together with skill. Third, results that did not work are rarely printed, so the next group repeats them.

This paper takes the opposite position on all three. (a) **Open data only.** Every fitted night comes from an openly available corpus (Table 1): 686 nights of 13 corpora in the experiments, and 630 nights of twelve in the released models. One corpus of the thirteen states no terms for its data; it is in no released model. (b) **Unseen cohorts only.** The estimate is evaluated on 994 clinic nights that no model met, once per question, by a separate scoring session that fits nothing. A second table gives an earlier ensemble on 14,492 nights of restricted cohorts that were never fitted. (c) **A stager that is a table.** Beside the networks I give a closed-form stager, a two-pass multinomial formula whose whole content is a coefficient table. The released table has 14,668 coefficients in both passes (run 99). I measure what it loses against the network it imitates. (d) **The negative results in full.** Seven levers were tried under rules written before their runs and failed them; they are reported with the same care as the adopted ones.

My contributions are:

- a heart ensemble with and without a breathing signal (kappa 0.5357 and 0.5140 on unseen clinic nights scored alone, as released; 0.5375 and 0.5162 in the batched scoring of the tables);
- the finding that the raw ECG waveform adds to beat features only as a second member of a mean;
- the closed-form stager (0.4303 as released);
- the measured worth of a breathing belt (about 0.02 as released; 0.03 with thirteen corpora);
- the finding that more fit nights of a different kind lowered unseen scores twice;
- a label-free measurement of how much of the night the network uses to place REM and deep sleep.

## 2 Data and licences

**Table 1. Fit corpora (heart list).** All 13 are openly available, and all 13 entered the experiments of this paper. Twelve carry an explicit open licence. One (dodo) states no terms for its data: it is in no released model (Table 2, last three rows) and is not redistributed.

| corpus (short name used in the text) | kind | nights in the fit | licence | record |
|---|---|---|---|---|
| Haaglanden HMC sleep staging database (hmc) | clinic, mixed sleep disorders | 150 | CC BY 4.0 | physionet.org/content/hmc-sleep-staging |
| DOD-H, the Dreem Open Dataset of healthy adults (dodh) | healthy adults, five scorers | 25 | MIT (data record) | doi 10.5281/zenodo.15900394 |
| DOD-O, the Dreem Open Dataset of apnoea patients (dodo) | apnoea patients, five scorers | 56 | code MIT; data terms not stated: used in the experiments with citation, in no released model, not redistributed | published with its code |
| MIT-BIH polysomnographic database (slpdb) | older clinic set | 16 | ODC-By 1.0 | physionet.org/content/slpdb |
| UCD sleep apnoea database (ucddb) | apnoea clinic | 25 | ODC-By 1.0 | physionet.org/content/ucddb |
| CAP sleep database (capslpdb) | clinic, healthy and disordered | 102 | ODC-By 1.0 | physionet.org/content/capslpdb |
| iSLEEPS, first release (isleeps) | clinic set, first release | 38 | CC BY 4.0 | doi 10.5281/zenodo.14873844 |
| iSLEEPS, second release (isleeps2) | clinic set, second release | 60 | CC BY 4.0 | doi 10.6084/m9.figshare.29253068.v2 |
| COVISleep (covisleep) | adults with chronic insomnia | 89 | CC BY 4.0 | doi 10.5281/zenodo.10527276 |
| AAUWSS wearable sleep study (aauwss) | wearable sleep study, 13 adults | 16 | CC BY 4.0 | doi 10.5281/zenodo.16919071 |
| ANPHY-Sleep (anphy) | healthy adults | 29 | CC0 1.0 | osf.io/r26fh |
| Surrey cEEGrid sleep data set (surrey) | healthy adults, ear-EEG study | 20 | CC0 | doi 10.18112/openneuro.ds005207.v1.0.0 |
| Mobile sleep lab (msl) | mobile sleep laboratory, 15 adults, 4 nights each | 60 | CC BY 4.0 | doi 10.5281/zenodo.14020530 |
| **all** | | **686** (609 subjects; 667,285 epochs) | | |
| **released models: all but dodo** | | **630** | | |

Night counts are the nights that enter the heart fit. A corpus may hold a few more recordings than are used (a night without a usable ECG or label span is left out before any feature is made). The licence of each corpus was checked at its source; a supplementary licence table lists the citation each record asks for.

**Test cohorts, never fitted.** (1) The data of "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 [9]: its 994 training recordings with public labels, 994 referred patients with one night each, called the clinic challenge set below (892,262 epochs); the estimate of this paper. (2) Restricted research cohorts under data-use agreements: 14,492 nights of 11,176 persons (a person with both visits of the Sleep Heart Health Study is counted once); pooled and per-cohort figures only. (3) A wrist-pulse set of 98 nights for the pulse route (section 4.6).

**Labels.** Five-stage scoring merged to four classes (N1 and N2 = light). Where a corpus was scored under the older eight-stage rules, stages 3 and 4 are merged to deep. One mapping function serves every corpus, and movement time, artefact and unscored epochs carry no label and enter neither a fit nor a score. Scoring as each record states it: hmc, the AASM manual, version 2.4; ucddb, the Rechtschaffen and Kales rules, one technologist; capslpdb, the Rechtschaffen and Kales rules; covisleep, sleep physicians under the AASM rules (version not stated); aauwss, one rater, AASM rules (version not stated); isleeps, the 2017 manual according to its data paper [10]. The label files of slpdb carry stages 1 to 4, the older rules. The label files of dodh, dodo, isleeps2, anphy, surrey and msl carry the stage names N1 to N3 of the AASM rules; the labels of dodh and dodo are the published consensus of five scorers. Three of the 13 corpora (143 of 686 nights) thus follow the older rules, and a stager fitted on all of them carries a mixture of the two conventions for deep sleep.

## 3 Methods

### 3.1 Protocol

All model fitting used the open corpora of Table 1 and nothing else. Model choice was made on out-of-fold nights of those corpora: five folds grouped by subject, so that every night of a person, and every derived view of one night, falls in one fold, with one exception (a check of all fold assignments found no violation of the rule as written). The exception: the rule groups by the name of a night, and it has no entry for the MIT-BIH set: two pairs of its records carry one number with the letters a and b, and each pair falls in two folds. The record page of the set names 16 subjects and lists 18 records, so each pair is probably one person. This touches four fit nights, and selection figures only. I call an out-of-fold figure on the fit corpora a *selection figure*; it chooses between models and is never quoted as an estimate of performance.

Every change to an ensemble was a pre-stated test. Before a run I wrote down the rule that would adopt or drop the change (a minimum difference in kappa and a condition on its interval), my expectation, and the hashes of the scripts. The text was recorded with a time stamp before the run started. Each question was evaluated once. Where an expectation proved wrong I say so in the results.

Two sessions shared the work. The fitting session built every model and never loaded a label of a test cohort. Blind here means that no fit loaded a label of the cohort. It does not mean that the cohort was scored once: the clinic set was scored for more than one result. Appendix A lists the reads up to 3 December 2026; each later read is named where its figure is printed, and the release holds the texts of the later reads in its folders `pre-statements` and `benchmarks/n3-duration`. A separate scoring session, which fitted nothing, checked the hashes against the pre-statement, scored the stored posteriors once, and reported aggregates only.

### 3.2 Feature net

For every 30 s epoch I compute 361 inputs in three signal blocks.

The beats come from one ECG lead. The lead is centred on its median and divided by its median absolute deviation, so that its physical unit does not matter; a sample that is not finite is set to zero. A Pan–Tompkins detector [21] on the lead band-passed at 5 to 15 Hz finds the R peaks; each peak is refined to a fraction of a sample, and each beat gets a signal quality index. A beat is usable when its index is at least 0.3 and its interval does not span a beat that the detector rejected. The R amplitude is read on the band-passed trace. The detector is the ECG engine of the Tepna suite [29], which is public; the release names its version (one commit of the public repository), holds a copy of the files of that commit that the loader needs (`features/heart/tepna`) and holds the exact call (`features/heart/beats.excerpt.mjs`). The strap line uses the same beats.

The ECG block has 155 columns:

- the mean beat interval, its standard deviation, the root mean square of successive differences and the share of successive differences above 50 ms;
- spectral power of the interval series in the very-low, low and high bands, their ratio and the high-band peak frequency [11];
- a short-term fractal exponent [12];
- the power and peak frequency of respiration estimated from the ECG;
- cardiorespiratory coherence in the high band [13];
- the share of the window with usable beats.

Each quantity is computed over windows of 60, 150 or 300 s and is given five times: as it is, as a mean over 2, 10 and 30 epochs each side, and as its departure from a 30-epoch surround. The second block has 105 columns of first differences of the same quantities, and the third has 95 columns from a thoracic breathing belt. Two time-of-night columns, a missing-data share and three presence flags, which tell the network which blocks a night carries, complete the list. Appendix B gives all 361 names (the saved model lists 155, 105 and 95 columns for the three blocks).

The network reads the whole night as one sequence. A 1x1 convolution maps the inputs to 64 channels. Six residual blocks follow, each a dilated convolution of width 5 (dilations 1, 2, 4, 8, 16, 32; group normalisation, GELU, dropout 0.1) and a 1x1 convolution, giving a receptive field of about 253 epochs, roughly two hours. A bidirectional gated recurrent layer of width 64 and a linear layer give four logits per epoch. The network has 222,596 parameters. It is fitted with uniform class weights for 14 passes, and five seeds are averaged. The optimiser is AdamW with weight decay 0.01 and a one-cycle learning-rate schedule that peaks at 0.002 after 15 % of the steps; a step is 16 nights and gradients are clipped at norm 1. The stage of an epoch is the largest posterior.

*How the unseen nights were scored, and a weakness of it.* The feature networks scored the unseen nights in batches of 32. The list of nights was the test corpora one after another, the public clinic set last, and inside a corpus the records in the order of their names. Each batch was padded with rows of zeros, on every input column and the presence flags too, to the length of its longest night. The padding changes the network's output for the other nights of the batch, because the normalisation layers and the recurrent layer also read the padded rows. I found this after the scoring. A night's output depends only on the padded length of its batch, not on which nights share the batch. The clinic nights are 617 to 1,140 epochs long (median 929). They fell into 32 batches padded to between 1007 and 1,140 epochs; the first of these also held 19 nights of the corpus scored just before, so it holds 13 clinic nights. The release lists the padded length of every batch (`networks/scoring-batches.json`) and has a function that scores one night at a given padded length. Scored that way, one feature network gives the stored posteriors on all 994 clinic nights: largest difference 0.0002, another stage on 31 of 919,246 epochs. Scored alone, a night gets another stage on 2.8 % of its epochs from that network (no label was read for either count). The five feature networks of the strap were scored the same way, each after the held-out fit nights of its own fold (120, 120, 132, 128 and 130 nights); their batches are in the same file, built from the scoring tool's list of nights and not compared with stored posteriors. The file covers the public clinic set only. The raw-seconds and waveform networks score each night alone and have no such effect, but a feature network is a member of every ensemble here, so every heart and strap figure in this paper carries the batched scoring of that member. The kappa of nights scored alone was measured after the first version of this paper, on 6 December 2026: every line reads 0.002 to 0.003 lower than in batches (Section 4.7).

The strap variant is the same network fitted without the 95 belt columns, for a device that records an ECG and no breathing signal. It has 216,388 parameters; five fold models are averaged.

### 3.3 Raw-seconds net and waveform net

The raw-seconds net reads three 1 Hz series (heart rate, beat amplitude and, where a night has one, the chest effort belt) through a U-shaped convolutional network after a published design [20]. Each series is scaled per night by its median and its median absolute deviation. One fitted network has 6,653,188 parameters; fifteen (five folds, three seeds) are averaged. Its mean with the feature net was the heart ensemble until the waveform net was added.

The waveform net reads the ECG itself. The stored signal is resampled to 128 Hz, high-passed at 0.5 Hz, divided by the night's 99th percentile of its absolute value and clipped at 4. Four strided convolutions (47,328 parameters) turn each epoch into one 64-vector, and the sequence part of the feature net turns the night of vectors into stages. It is fitted for 24 passes on crops of 384 epochs; the pass with the best inner-validation score is kept. A fitted waveform net has 250,916 parameters in all. Fifteen models (five folds, three seeds) are averaged.

The heart ensemble is therefore 35 weight files: 5 feature networks of 222,596 parameters, 15 raw-seconds networks of 6,653,188 and 15 waveform networks of 250,916. The strap ensemble is 20 files: its 5 feature networks and the same 15 waveform networks. The feature and waveform networks are small; the ensemble as a whole is not.

An ensemble is the equal-weight mean of its members' posteriors. A member is itself the mean of its files, so a file of a member with few files weighs more than a file of a member with many. No weight is fitted: a fitted fusion was tested and lost to the plain mean (Section 4.4).

### 3.4 Closed-form stager

The closed-form stager has no network. Its first pass is a multinomial logistic formula on the 361 inputs with a low-rank second-order part of rank 8, which lets pairs of inputs interact without a full quadratic table. Each input is first scaled with a stored mean and spread. These 722 scaling constants and the 8 signs of the second-order part stand in the released file beside its 14,668 coefficients (3,108 weights, 8 intercepts and 11,552 numbers of the second-order part) and are not in that count.

Its second pass is a plain multinomial logistic formula, with no second-order part and no scaling of its own. It reads the inputs together with 55 columns made from the first pass's posteriors of the same night:

- the posteriors of the two epochs before and after;
- their means over 5 and 10 epochs each side;
- their means over the 20, 40 and 80 minutes before and after the epoch, each side apart;
- the minutes since the first pass last called deep sleep, REM and wake, capped at 120.

The formula thus sees some of the context that Section 4.5 shows the network uses. A night's first-pass posteriors always come from a first-pass fit that did not hold that night.

The whole stager is a coefficient table and a page of arithmetic. A reference implementation in plain array code, with synthetic test vectors, reproduces my fitting code on 25 open nights without a single changed stage.

### 3.5 Statistics

Agreement is Cohen's kappa [14] between the largest-posterior stage and the scored stage, on four classes (wake, light, deep, REM), pooled over all epochs of a cohort. A difference between two models on the same nights is given with a 95 % percentile interval from a paired bootstrap over subjects with 1,000 resamples; a person's nights are drawn together. Every figure scores every epoch that carries a human stage. The released code can mark an epoch with no measured value as not scored; no figure of this paper applies that marker. On the clinic set, at three limits fixed before the read (no column of the epoch itself measured, under a quarter, under half), the marker would remove up to 4 % of the epochs and change the kappa of the strap line by −0.009 to −0.011 and that of the heart line's feature networks by 0.000 to −0.008; it would raise no figure. **Many tests.** This paper reports many pre-stated tests on few test sets. Each interval is a 95 % interval for its own test, and I apply no correction for the number of tests. Among so many tests some intervals will exclude zero by chance, so a difference that passes its rule narrowly should be read with that in mind. The run ledger (Appendix A) lets a reader count the tests.

## 4 Results

### 4.1 The heart ensemble on unseen nights

**Table 2. Blind, four classes, 994 clinic nights.** The first seven rows are the experiments, run with thirteen corpora. The last three rows are the released models, refitted on twelve corpora (run 99).

| model | kappa | against | difference (95 % interval) | run |
|---|---|---|---|---|
| feature net + raw-seconds net (earlier ensemble) | 0.5297 | ensemble before it, 0.5178 | +0.0119 (+0.0064 .. +0.0181) | 70.9 |
| **heart ensemble: that ensemble + waveform net** | **0.5429** | 0.5297 | +0.0131 (+0.0064 .. +0.0198) | 95.9 |
| strap, feature net without belt | 0.5026 | | | 97.2c |
| **strap ensemble: no-belt feature net + waveform net** | **0.5135** | 0.5026 | +0.0109 (+0.0058 .. +0.0165) | 97.2c |
| strap ensemble against the ensemble with belt | | 0.5429 | −0.0294 (−0.0356 .. −0.0232) | 97.2c |
| closed-form stager, two passes, low-rank first pass | 0.4325 | | | 91.5 |
| closed-form, two passes, earlier form | 0.4274 | its first pass, 0.3795 | | 75.P4 |
| **released heart ensemble, twelve corpora** | **0.5375** | thirteen-corpus heart ensemble, 0.5429 | −0.0053 (−0.0071 .. −0.0037) | 99.1f |
| **released strap ensemble, twelve corpora** | **0.5162** | released heart ensemble, 0.5375 | −0.0214 (−0.0270 .. −0.0156) | 99.4b |
| **released closed-form stager, twelve corpora** | **0.4303** | thirteen-corpus stager, 0.4325 | −0.0022 (−0.0054 .. +0.0010) | 99.2c |

With thirteen corpora the heart ensemble scores 0.5429. Its newest member, the waveform network, is weaker alone than the feature network (fit side 0.5140 against 0.5604). Its worth is as a second member of the mean, which rises to 0.5857 on the fit side (+0.0253, interval +0.0192 to +0.0319, 686 nights) and by +0.0131 on the unseen nights. The gain was smaller on unseen nights than on the fit side both with the belt (+0.013 against +0.025) and without it (+0.011 against +0.040), the usual direction for a selected change.

Without the breathing belt the same construction scores 0.5135, again with thirteen corpora. The belt is therefore worth 0.029 kappa (interval 0.023 to 0.036), more than I expected before the run and more than any modelling change in this paper.

**The released models.** One of the thirteen corpora, the apnoea set of the Dreem Open Datasets, states no terms for its data. I therefore refitted every heart model without it, on 630 nights of twelve corpora, with no other change (run 99). The scoring session evaluated each refit once on the same 994 nights. The heart ensemble scores 0.5375, lower by 0.0053 (interval 0.0037 to 0.0071). The closed-form stager scores 0.4303, lower by 0.0022 (interval −0.0054 to +0.0010, which includes zero). The strap ensemble scores 0.5162. Its thirteen-corpus predictions were not kept, so the difference to 0.5135 is unpaired and shows no gain. Between the released models the belt is worth 0.021 kappa (interval 0.016 to 0.027). The experiments above and in the sections below were run with thirteen corpora, and I did not repeat them.

**Table 3. Per-class figures on the 994 clinic nights.**

| model | kappa | per-night kappa, quartile / median / quartile | recall W / L / D / R | precision W / L / D / R |
|---|---|---|---|---|
| heart ensemble (with belt), thirteen corpora | 0.5429 | 0.428 / 0.545 / 0.642 | 0.727 / 0.799 / 0.528 / 0.602 | 0.636 / 0.763 / 0.646 / 0.794 |
| closed-form heart stager, thirteen corpora | 0.4325 | 0.307 / 0.427 / 0.538 | 0.648 / 0.750 / 0.508 / 0.435 | 0.520 / 0.725 / 0.569 / 0.709 |
| body ensemble (heart + oximetry networks), thirteen heart corpora | 0.5603 | 0.439 / 0.565 / 0.661 | 0.818 / 0.758 / 0.584 / 0.616 | 0.596 / 0.794 / 0.639 / 0.800 |
| formula body ensemble, thirteen heart corpora | 0.4626 | 0.340 / 0.462 / 0.563 | 0.646 / 0.760 / 0.573 / 0.461 | 0.562 / 0.740 / 0.567 / 0.693 |
| heart ensemble (with belt), released | 0.5375 | not computed | 0.7194 / 0.7948 / 0.5477 / 0.5873 | 0.6331 / 0.7616 / 0.6315 / 0.7935 |
| strap ensemble, released | 0.5162 | not computed | 0.5980 / 0.7950 / 0.6071 / 0.6084 | 0.6732 / 0.7502 / 0.5784 / 0.7207 |
| closed-form heart stager, released | 0.4303 | not computed | 0.6527 / 0.7435 / 0.5223 / 0.4231 | 0.5134 / 0.7261 / 0.5701 / 0.7032 |
| body ensemble, released | 0.5585 | not computed | 0.8188 / 0.7611 / 0.5760 / 0.6070 | 0.5945 / 0.7914 / 0.6459 / 0.8054 |
| formula body ensemble, released | 0.4614 | not computed | 0.6497 / 0.7581 / 0.5774 / 0.4524 | 0.5599 / 0.7398 / 0.5664 / 0.6881 |

These figures come from one descriptive evaluation by the scoring session, made after the models were fixed, under its own written rule: 994 clinic nights per line, no length or label mismatch. The evaluation selected nothing. W wake, L light, D deep, R REM. Rows marked released are the models refitted on twelve corpora, each evaluated once in run 99; their per-night quartiles were not computed in that evaluation; Section 4.7 prints per-night quartiles from the later read.

- These notes use the released rows. Deep sleep is the weak class of the heart ensemble: half of the scored deep epochs are found (recall 0.55), and nearly two thirds of the called ones are right (precision 0.63). REM is called cautiously (recall 0.59, precision 0.79).
- The formula loses most on REM (recall 0.42 against 0.59) and wake; its deep recall is close to the network's (0.52 against 0.55).
- Adding the oximetry network raises wake recall most (0.72 to 0.82) and deep recall a little (0.55 to 0.58). The body ensemble uses the earlier heart ensemble as its member.
- A typical night: the median per-night kappa equals the pooled figure (0.545 against 0.543); a quarter of nights scored below 0.43. These per-night figures are from the thirteen-corpus row.
- Without the belt the strap ensemble finds less wake than the heart ensemble (recall 0.60 against 0.72) and calls deep sleep more often (recall 0.61 against 0.55, precision 0.58 against 0.63). The thirteen-corpus strap ensemble has no per-class row: its predictions on the clinic set were not kept.


![per-class](figs/perclass-fig.png)

**Figure 1. Recall (circles) and precision (squares) per class on the 994 unseen clinic nights, for seven of the released models and means.** Deep sleep and REM are the hard classes for the models without EEG; the heart formula loses most in REM recall. The points are those of the batched scoring of the per-class table; for nights scored alone a point moves by 0.006 at most.

### 4.2 Restricted cohorts

**Table 4. Earlier ensemble (0.5297 on the clinic set), restricted cohorts, never fitted.**

| cohort | nights | kappa, open-only fit | with the clinic set added to the fit | difference (95 % interval) |
|---|---|---|---|---|
| pool | 14,492 | 0.5572 | 0.5507 | −0.0065 (−0.0081 .. −0.0048), p 0.002 |
| Sleep Heart Health Study, visit 1 | 5,134 | 0.6014 | 0.6087 | +0.0074 (+0.0050 .. +0.0097) |
| Sleep Heart Health Study, visit 2 | 2,651 | 0.5670 | 0.5829 | +0.0160 (+0.0125 .. +0.0195) |
| Multi-Ethnic Study of Atherosclerosis | 2,056 | 0.5426 | 0.5407 | −0.0019 (−0.0071 .. +0.0032) |
| Cleveland Family Study | 730 | 0.6819 | 0.6682 | −0.0137 (−0.0199 .. −0.0069) |
| Osteoporotic Fractures in Men Study | 3,921 (2,898 subjects) | 0.4879 | 0.4546 | −0.0333 (−0.0367 .. −0.0302) |

Night counts are per signal as loaded: each paper keeps the nights that carry its own signal, so the count of one cohort or corpus can differ by a few nights between the companion papers. The ensemble was never fitted on any of these cohorts. It reads higher on most of them than on the clinic set: 0.557 pooled with thirteen corpora (0.555 as refitted), 0.60 on the largest cohort and 0.68 on the family cohort (both with thirteen corpora). On the cohort of older men it scores 0.49, its lowest figure anywhere. The clinic set is the harder population (referred patients, one clinic's scoring), and I keep it as the headline because it is the cohort that the fitting session never touched in any form.

The third and fourth columns are a test of more data. Adding about a thousand clinic nights to the fit lowered the pooled figure by 0.0065 (interval clear of zero). Two cohorts rose, two fell and one did not move (Table 4; a further guard cohort, which is outside the pool, is not listed). The refit was not adopted.

Table 4 is the earlier ensemble. When version 0.2.0 was written, the present ensemble (0.5375 on the clinic set as released) and the strap ensemble had not been evaluated on the restricted cohorts, because the waveform network that both contain had predictions for the open corpora and the clinic set only. They were read there on 7 December 2026 (Table 4b, at the end of this section). The feature member of the present ensemble is the earlier ensemble of Table 4, so the table is a lower reference for the present ensemble and not its figure. Refitted on twelve corpora, the earlier ensemble scores 0.5552 on the same 14,492 nights against 0.5572, lower by 0.0020 (interval 0.0014 to 0.0025; run 99.1f).

*Each night scored alone (added 6 December 2026).* After the release the scoring session read that refitted ensemble once more on the 14,492 nights, with each night scored alone, under a text that was time-stamped and published first (repository, folder `pre-statements/`). It reads 0.5584 (central 95 % 0.5550 to 0.5615, over persons drawn again 2,000 times inside each study): 0.5955 and 0.5651 on the two visits of the Sleep Heart Health Study, 0.5565 on the Multi-Ethnic Study of Atherosclerosis, 0.6777 on the Cleveland Family Study and 0.4919 on the Osteoporotic Fractures in Men Study. That is 0.0031 above its batched figure (0.0027 to 0.0036), the opposite direction to the clinic set (Section 4.7); by cohort it is lower on three and higher on two, by up to 0.008. The companion body paper reports what the oximetry ensemble adds to this member on these cohorts: nothing on the pool.

*The released heart and strap ensembles (added 7 December 2026).* After the release the waveform networks were applied to the same 14,492 nights, each night alone, and the scoring session read the released heart ensemble and the strap ensemble once, under a text that was time-stamped and published first (repository, folder `pre-statements/`). The heart ensemble is the mean of its feature member, which is the refitted ensemble of the paragraph above, and its waveform member; the strap ensemble is the mean of the strap feature member and the same waveform member.

**Table 4b. The released ensembles on the restricted cohorts, never fitted; each night scored alone; four-class kappa on every scored epoch.**

| cohort | nights | feature member alone | heart ensemble | strap ensemble | waveform member alone | heart ensemble minus feature member |
|---|---|---|---|---|---|---|
| pool | 14,492 | 0.5584 | 0.5417 (0.5388 .. 0.5446) | 0.4930 (0.4899 .. 0.4959) | 0.4496 | −0.0166 (−0.0183 .. −0.0149) |
| Sleep Heart Health Study, visit 1 | 5,134 | 0.5955 | 0.5942 | 0.5651 | 0.5100 | −0.0013 |
| Sleep Heart Health Study, visit 2 | 2,651 | 0.5651 | 0.5608 | 0.5168 | 0.4696 | −0.0043 |
| Multi-Ethnic Study of Atherosclerosis | 2,056 | 0.5565 | 0.5321 | 0.4784 | 0.4217 | −0.0245 |
| Cleveland Family Study | 730 | 0.6777 | 0.6756 | 0.6356 | 0.6125 | −0.0021 |
| Osteoporotic Fractures in Men Study | 3,921 (2,898 subjects) | 0.4919 | 0.4555 | 0.3869 | 0.3628 | −0.0363 |

In brackets the central 95 % over persons drawn again 2,000 times inside each study. **The waveform member did not carry to these cohorts.** On the clinic set it added to the feature member (Section 4.1); here the mean is below the feature member on the pool, with the whole interval below zero, and on every cohort. So the direction does not rest on one cohort; at that read I took no pooled figure with a cohort left out. I have since read one (8 December 2026, once, under its own time-stamped text): on the pool of the four cohorts other than the Osteoporotic Fractures in Men Study, 10,571 nights of 8,278 persons, the heart ensemble reads 0.5790 (0.5759 .. 0.5820) and its feature member 0.5862, a difference of −0.0072 (−0.0092 .. −0.0054). The loss holds without that cohort, and a little over half of its pooled size came with that cohort's nights, where the feature member was short of beat intervals (below). I had expected a gain and stated so before the read. The waveform member alone is 0.11 below the feature member on the pool. The strap ensemble, which has no breathing signal, is 0.049 below the heart ensemble.

Part of the level is a matter of missing beats and not of the models. In 23.5 % of the scored epochs the feature table holds no mean beat interval (47.5 % in the Osteoporotic Fractures in Men Study, 5.6 % in visit 1 of the Sleep Heart Health Study), and on 1,020 nights it holds none at all. On the epochs that have one, the feature member reads 0.5987, the heart ensemble 0.5731 and the strap ensemble 0.5288: each higher, and the order the same. A second look without labels, at the beat detector on 20 nights of each cohort, shows where the intervals of the Osteoporotic Fractures in Men Study go: the detector finds the beats and its quality figure then discards them, on 4 of the 20 nights in every epoch. The same samples given to the detector at 256 Hz in place of 512 Hz lose 1 night of 20; turning the lead over or smoothing it changes nothing; and the Cleveland Family Study, with nights at 512 Hz, loses none. This is a defect of the feature extraction on that cohort, so the figure of the feature member there is a lower bound for the method. I repaired nothing and scored nothing again (repository, note 2 to the pre-statement).

A third look without labels (7 December 2026; 20 nights of each cohort, and every night of the clinic set) puts figures on that quality step. If the step is left out of the count, the share of 30 s epochs with a mean beat interval on the median night rises from 0.785 to 0.975 in the Osteoporotic Fractures in Men Study. In the other cohorts it rises by 0.019 or less (visit 1 of the Sleep Heart Health Study 0.001, visit 2 0.019, the Multi-Ethnic Study of Atherosclerosis 0.000, the Cleveland Family Study 0.003). All of the loss comes from one term of the step, which discards a beat when more than three samples of its window stand at the largest or smallest value the recording holds. Two explanations I held do not cover it. It is not only a limit counted in samples that was never scaled to the sampling rate: a limit that grows with the rate gives back under a third of the lost epochs. And it is not clipping of the R wave in general: on some nights the extreme value is the height of the R wave and nearly every beat is cut, but on the median night it lies at about twice that height. What stands at the extreme value on those nights I have not yet examined, so I propose no repair here. On the 994 nights of the clinic set, 4.5 % of the epochs hold no mean beat interval (2.7 % on the median night; more than a tenth of the epochs on 104 nights), which is an upper bound on what the step can cost there and not a measure of it. I conclude that the defect belongs to one cohort. In that cohort the feature member was short of intervals and the waveform member, which reads the signal itself, was not; the distance between the two members there is therefore confounded with the defect, and the feature member's figure there stays a lower bound. The same look found an error in my own table builder: after a confidence filter removes beats, the quality mark of a beat is read at the position of another beat. It moves the share of epochs with a mean beat interval by less than 0.003 in every cohort; its effect on the features taken from the height of the R wave was not measured. No table was rebuilt and nothing was scored again. The probe was lab code; a form of it that runs on the detector of the repository was added with the read below.

*A repaired quality step (added 9 December 2026).* I then wrote a repair down before any figure with labels (repository, folder `pre-statements/`, text of 8 December 2026 with two notes). It has two parts. Every figure of a beat is read at the position of that beat. And the limit of the extreme-value term is counted in time, `max(3, 3 × rate / 256)` samples, which at 256 Hz and below is the released limit. I built the heart feature table of all 15,486 nights again. Without labels, the share of 30 s epochs with a mean beat interval on the median night of the Osteoporotic Fractures in Men Study rose from 0.646 to 0.855 (all 3,921 nights; the 0.785 above came from 20 nights), on the clinic set from 0.973 to 0.987, and in the other four cohorts by 0.002 or less. The scoring session then read once, with the released weights. Only the five feature networks of an ensemble scored the repaired tables; the raw-seconds networks and the waveform networks kept their stored outputs of the released step. The rule was fixed before the read: the repaired step is taken if no cohort and not the clinic set falls by more than 0.003 for an ensemble.

**Table 4c. The released and the repaired quality step under the released weights; each night scored alone; four-class kappa on every scored epoch.**

| cohort | nights | feature member, released | repaired | change (95 % interval) | heart ensemble, released | repaired | change (95 % interval) | strap ensemble, released | repaired | change (95 % interval) |
|---|---|---|---|---|---|---|---|---|---|---|
| pool | 14,492 | 0.5584 | 0.5628 | +0.0044 (+0.0039 .. +0.0050) | 0.5417 | 0.5443 | +0.0026 (+0.0023 .. +0.0029) | 0.4930 | 0.5001 | +0.0071 (+0.0064 .. +0.0078) |
| Sleep Heart Health Study, visit 1 | 5,134 | 0.5955 | 0.5952 | −0.0002 (−0.0006 .. +0.0001) | 0.5942 | 0.5944 | +0.0002 (0.0000 .. +0.0004) | 0.5651 | 0.5669 | +0.0018 (+0.0013 .. +0.0023) |
| Sleep Heart Health Study, visit 2 | 2,651 | 0.5651 | 0.5648 | −0.0002 (−0.0007 .. +0.0003) | 0.5608 | 0.5608 | +0.0001 (−0.0002 .. +0.0003) | 0.5168 | 0.5187 | +0.0019 (+0.0009 .. +0.0027) |
| Multi-Ethnic Study of Atherosclerosis | 2,056 | 0.5565 | 0.5568 | +0.0003 (−0.0006 .. +0.0012) | 0.5321 | 0.5325 | +0.0004 (−0.0001 .. +0.0009) | 0.4784 | 0.4818 | +0.0033 (+0.0022 .. +0.0045) |
| Cleveland Family Study | 730 | 0.6777 | 0.6790 | +0.0013 (+0.0003 .. +0.0024) | 0.6756 | 0.6768 | +0.0012 (+0.0006 .. +0.0018) | 0.6356 | 0.6432 | +0.0076 (+0.0057 .. +0.0095) |
| Osteoporotic Fractures in Men Study | 3,921 | 0.4919 | 0.5058 | +0.0140 (+0.0123 .. +0.0156) | 0.4555 | 0.4630 | +0.0075 (+0.0066 .. +0.0084) | 0.3869 | 0.4035 | +0.0167 (+0.0147 .. +0.0187) |
| clinic set | 994 | 0.5203 | 0.5217 | +0.0014 (+0.0002 .. +0.0025) | 0.5357 | 0.5358 | +0.0001 (−0.0007 .. +0.0010) | 0.5140 | 0.5164 | +0.0024 (+0.0003 .. +0.0045) |

The intervals are the central 95 % of the change over nights drawn again 2,000 times. Nights were drawn and not persons, so the intervals of the Osteoporotic Fractures in Men Study and of the pool are probably a little narrow. The clinic figures are those of each night scored alone (Section 4.7). No figure falls by more than 0.003; the largest fall is 0.0002. The repaired step is therefore taken for the heart feature tables. It is in the loader as an option, and the released step stays the default there, because every other figure of this paper was made with it.

Three things follow. First, 0.014 of the low figure of the feature member in the Osteoporotic Fractures in Men Study was the step, and no more than that: the member stays at 0.51 there, its lowest figure. Second, the step does not explain the loss from the waveform member. That member did not change, so with the repaired step the heart ensemble is 0.0185 below its feature member on the pool (0.0166 with the released step) and below it on every cohort (differences of the printed figures, without an interval). I had written that the distance between the two members in that cohort was confounded with the defect; the defect was hiding a part of that distance and not making it. Third, the strap ensemble gains more than the heart ensemble, 0.0071 on the pool, because its feature networks carry half of the ensemble; in the heart ensemble they carry a quarter. What the read does not test: the raw-seconds networks read a heart rate and a beat height a second from the same beats, and I gave them no repaired series, so the step is tested under the feature networks only. The nights are not new, and the two parts of the repair were not read apart. A probe that shows both steps on one lead is in the repository (`features/heart/beat-step-probe.mjs`; result text in `pre-statements/`).

Two cohorts had the heart ensemble 0.02 or more below the feature member, and my text asked for a look at their lead without labels in that case. On 40 nights of each cohort and 40 records of the clinic set I found no flat signal, no clipping, no wrong unit and no empty lead; neither the sampling rate nor the direction of the beat sorts the cohorts by their figure. Two differences go with the lower figures: broadband noise on about a tenth of the sampled nights of the Multi-Ethnic Study of Atherosclerosis, and a beat shape that is less settled within a night in the Osteoporotic Fractures in Men Study. Neither is shown to be the cause (repository, note 1 to the pre-statement). What I take from the read: the waveform member, fitted on 630 open nights, learned something that holds on the clinic set and not on these recordings, and for recordings of this kind the feature member alone is the better stager. No weight and no ensemble was changed after the read.

*By apnoea severity, sex and age (added 13 December 2026).* Two further reads on the same nights and the same stored outputs ask whether the pooled figures hide a dependence on the sleeper. Each was stated in a text that was time-stamped before the read (repository, folder `pre-statements/`, `2026-12-12-kappa-by-apnoea-severity` and `2026-12-13-kappa-by-sex-and-age`). Every difference is taken inside a cohort, and the cohorts are then averaged with their nights as weights; the interval is the central 95 % over persons drawn again 2,000 times. Nights with an apnoea-hypopnoea index of 30 and over against nights under 5: heart ensemble −0.0425 (−0.0517 to −0.0333), strap ensemble −0.0527 (−0.0617 to −0.0434). Without the Osteoporotic Fractures in Men Study the figures are −0.0500 and −0.0625; I had expected them to be smaller there, and they are larger. Women against men, on the four cohorts that enrolled both: +0.0315 (+0.0250 to +0.0376) and +0.0492 (+0.0423 to +0.0556). I had expected a difference inside ±0.03. Nights at 65 and over against nights from 18 to under 65, on the four cohorts that hold both: −0.0519 (−0.0578 to −0.0459) and −0.0679 (−0.0742 to −0.0612). Pooled over the five cohorts the heart ensemble falls from 0.6450 on nights under 50 to 0.4667 at 75 and over, and the strap ensemble from 0.6147 to 0.4126; that pooled fall mixes age with cohort. These are differences between groups, not effects of apnoea, sex or age: inside a cohort the older nights and the nights of men also have more apnoea, and I made no joint model. Disturbed sleep and older sleep are also harder for the human scorer, so a part of each difference can be disagreement of the reference with itself.

### 4.3 The closed-form stager

With thirteen corpora the closed-form stager scores 0.4325 on the unseen clinic nights (0.4303 as released). With thirteen corpora that is 0.110 below the heart ensemble and 0.053 above the first pass of the earlier form (Table 2). The released pair differs by 0.107. So the second pass, which gives the formula a view of the night, carries a third of the distance to the network. A purely linear formula on the same inputs scores 0.3748 when fitted to a network's posteriors and 0.3795 when fitted to the scored stages.

The stager was adopted by its pre-stated rule, with a small gain over its predecessor and a lower bound near zero. On the fit side one small apnoea corpus fell under it (run 91.4), and I carry that caution with the table: the formula is the weaker stager on heavily disordered breathing.

Per class (Table 3), the formula loses to the network mostly in REM, where it finds 42 % of epochs against 59 % (released models); its deep-sleep recall is close to the network's.

### 4.4 Levers that failed their rules

Seven changes were tested under a written rule and did not meet it. I list them because each is a route another group would otherwise try.

| lever | result | run |
|---|---|---|
| one net on heart, belt and oximetry inputs together | −0.0396 against the plain mean of two nets (−0.0498 .. −0.0298), 267 open nights | 95.5 |
| open-licensed pretrained sleep encoder, ECG alone | +0.0009 on the heart ensemble (−0.0067 .. +0.0086), 376 open nights | 96.5 |
| open-licensed clinical-ECG encoder (pretrained on 10 s clinical ECGs) [19], frozen, small sequence head | alone 0.393; mixed at one third into the heart ensemble −0.0103 (−0.0147 .. −0.0059), 686 fit-side nights; rule (+0.010) not met (interval by night; the reader counted each of the 686 nights as a subject where 609 people exist, so the interval is somewhat too narrow) | 98.4 |
| one more open apnoea-clinic corpus in the fit (285 recordings) | −0.025 out of fold | 95.2 |
| pulse-wave beats in place of ECG beats | formula −0.043 to −0.054 fit side; net −0.092 blind | 89.4, 96.2 |
| pulse-beat nights added to the fit of a pulse-fed net | rule missed | 97.3 |
| breathing from the R-wave height, for the strap | +0.0035; the belt gives about eight times that with thirteen corpora, about six times as released | 97.5 |

Three of the rows deserve a sentence. The fitted fusion lost because a network that reads every signal can be fitted only on the nights that carry every signal, while each single network keeps its own longer list. Both pretrained encoders were used frozen, with a small sequence head; fine-tuning was not tested, so the rows say that their fixed representations add nothing to beat features here, not that pretraining cannot help. And the pulse route failed blind after passing on open nights, a result the companion paper on the two-signal ensemble reports in full.

For a strap with no belt, breathing estimated from the R-wave height adds 0.0035, about an eighth of what the belt gives with thirteen corpora, and a sixth as released. A chest accelerometer shows a clear breathing line as often as a clinic belt does (a label-free count, run 97.6). But no labelled night carries one, so it cannot be scored; the validated strap figure stays 0.5162.

![levers](figs/ecg-fig-levers.png)

**Figure 2. Tested changes to the heart ensemble, with their 95 % intervals.** Section 4.4 names further changes that failed; three of them are not drawn. Blue: read once on unseen nights. Grey: out of fold on the fit corpora. An open marker has no interval in this figure. Every row is from the experiments with thirteen corpora, before the refit on twelve.

### 4.5 How much night the net uses

To see why the formula trails the network I asked the network how much of the night it needs. For each epoch that the whole-night network calls REM or deep, I cut the input to a window around that epoch and counted how often the call survived. No label is used.

**Table 5. Share of its own whole-night calls the ECG net keeps when given a window (label-free).**

| window each side | REM | deep |
|---|---|---|
| 5 minutes | 0.23 | 0.09 |
| 20 minutes | 0.55 | 0.30 |
| 40 minutes | 0.76 | 0.61 |
| 80 minutes | 0.92 | 0.78 |

With five minutes each side the network keeps a quarter of its REM calls and a tenth of its deep calls. It needs 40 minutes each side to keep three quarters of REM and 80 minutes to keep three quarters of deep sleep. Staging from the heart is therefore a judgement about where an epoch sits in the night's cycle more than about the epoch itself. This is the opposite of EEG staging, and it explains why per-epoch formulas on heart features stall near 0.38.

The measurement has a limit: the network was fitted on whole nights, so a cut window is an input it never met, and part of the loss is unfamiliarity and not missing information.

![context](figs/context-fig.png)

**Figure 3. How much night a network uses.** Share of its own whole-night REM and deep-sleep calls that a network keeps when it sees only a window around the epoch (label-free; the heart network and the oximetry network).

### 4.6 Two signals, and the pulse route

Averaged with an oximetry network, the heart network (the earlier ensemble, 0.5297) scores 0.5603 on the same clinic nights: +0.0306 (interval +0.0255 to +0.0357). The same mean of the two closed-form stagers scores 0.4626, +0.0301 over the heart formula. Putting the waveform member into that pair did not raise it (0.5582 against 0.5603). As released, with the heart members refitted on twelve corpora, the two means score 0.5585 and 0.4614. The two-signal ensemble and its failed variants are the subject of a companion paper.

On a credentialed wrist-device set of 98 nights (the set that the companion oximetry paper reads on 97 nights; the count is per signal), where the heart period comes from the wrist pulse, the feature network of the ensemble before the raw-seconds member scores 0.4649 and the later feature network 0.4646 (−0.0003). So the wrist route stayed on the earlier network (run 70.9). The set is small and its figure is not comparable with the ECG rows: the sensor, the site and the population all differ. Heart-period measures from a wrist pulse sensor agree only in part with a chest ECG in daily life: one study gives an intraclass correlation of 0.585 for the median interval and poor agreement, 0.07 to 0.47, for the other variability measures [26].

### 4.7 Nights scored alone, and intervals (added 6 December 2026)

Each read below was stated in a text written first; the text was time-stamped and published before the scoring session ran the read (repository, folder `pre-statements/`, with the results as they fell). The interval is the central 95 % of the pooled kappa over nights drawn again 2,000 times. The per-night figures use the 993 nights that have more than one human class. No read of this section selected a model, a member or a setting: each reports a figure of models fixed before it.

*Every night scored alone.* The feature networks scored each of the 994 clinic nights by itself, with the public network code and the released weight files, and each ensemble was formed again as released. No label was read to make these posteriors. The scoring session then read each ensemble once.

| Ensemble | In padded batches (the figures of this paper) | Each night alone | Central 95 % of the alone figure | Alone minus batched (central 95 %) |
|---|---|---|---|---|
| heart ensemble | 0.5375 | 0.5357 | 0.5255 to 0.5462 | −0.0019 (−0.0025 to −0.0012) |
| strap ensemble | 0.5162 | 0.5140 | 0.5039 to 0.5246 | −0.0021 (−0.0030 to −0.0013) |

Before the read I expected a difference within 0.005 and no common direction. The size held. The direction did not: both ensembles, and the oximetry and body ensembles of the companion papers, read lower when a night is scored alone, each with an interval wholly below zero. The figures of this paper were therefore higher than what the released files give for a single night, by 0.002. I did not examine why the padding raised kappa. The figure to quote for the released heart ensemble is 0.5357, and for the strap ensemble 0.5140. Scored alone, kappa per night has the quartiles 0.417, 0.537 and 0.636 for the heart ensemble and 0.394, 0.516 and 0.622 for the strap ensemble.

The comparisons inside this paper (between members, variants and the two ensembles) were all made within the batched scoring, and I did not repeat them. The difference between the heart and the strap ensemble is 0.0213 in batches and 0.0217 scored alone.

*Intervals of the batched figures.* Heart ensemble 0.5375 (0.5274 to 0.5480); strap ensemble 0.5162 (0.5058 to 0.5268); closed-form stager 0.4303 (0.4194 to 0.4413). The closed-form stager is no network and has no batch. Its kappa per night has the quartiles 0.302, 0.430 and 0.536, and 11 % of its nights lie below 0.2, against 5 % for the heart ensemble and 6 % for the strap ensemble. A score that predicts, for one recording, how well a stager will agree with the experts has been built for staging from sleep-laboratory signals; it explained 42 % of the variance of the measured agreement [27]. I have no such score for the models of this paper.

### 4.8 The figures of a sleep report (added 13 December 2026)

Kappa asks whether each 30 seconds has the right stage. A sleep report gives other figures: the sleep time of the night, the time to fall asleep, the wake in the night, the time to the first REM sleep. One read gives the error of seven such figures on the 994 clinic nights, and the table of confusions. It was stated in a text that was time-stamped before the scoring session ran it (repository, `pre-statements/2026-12-13-night-statistics-clinic-set.md`, with the result beside it; protocol and script in `benchmarks/night-statistics`). No model ran: the read used the stored outputs of 5 December 2026, from the scoring in padded batches. Each quantity is counted on the epochs that carry a human stage, for the human scorer and for the model alike. Sleep onset is the first epoch of sleep, with no rule of persistence. The error is the mean absolute error over nights, with the central 95 % over nights drawn again 2,000 times. The constant guess gives every night one number, the median of the human scorer. The read selected no model.

| Quantity | Human median | Constant guess | heart ensemble: error (central 95 %) | strap ensemble: error (central 95 %) | closed-form stager: error (central 95 %) |
|---|---|---|---|---|---|
| Total sleep time, min | 379.0 | 52.2 | 35.3 (33.2 to 37.6) | 34.1 (31.9 to 36.5) | 47.8 (45.5 to 50.4) |
| Sleep efficiency, points | 85.3 | 9.8 | 7.9 (7.4 to 8.4) | 7.6 (7.1 to 8.2) | 10.7 (10.2 to 11.3) ‡ |
| Sleep onset latency, min | 3.5 | 6.7 | 12.5 (11.0 to 14.0) ‡ | 9.6 (8.6 to 10.6) ‡ | 12.5 (11.5 to 13.5) ‡ |
| Wake after sleep onset, min | 59.5 | 40.4 | 29.2 (27.3 to 31.2) | 30.7 (28.6 to 32.9) | 42.3 (40.1 to 44.7) † |
| REM latency, min | 130.0 to 133.2 | 68.7 to 70.6 | 52.4 (47.7 to 57.4) | 56.6 (51.7 to 61.5) | 79.3 (74.0 to 84.6) ‡ |
| REM sleep, min | 56.5 | 27.0 | 22.7 (21.2 to 24.1) | 21.9 (20.5 to 23.3) | 30.5 (28.8 to 32.3) ‡ |
| Light sleep, min | 261.0 | 49.7 | 51.7 (49.1 to 54.3) † | 52.9 (50.3 to 55.6) ‡ | 51.0 (48.4 to 53.7) † |

† not apart from the constant guess (the interval of the error holds the error of the guess); ‡ above it, that is worse than the guess (the whole interval lies above). No mark: below the guess. REM latency is counted on the nights that have REM sleep by both sides.

| Quantity | heart ensemble: bias (95 % limits of agreement) | heart ensemble: rank correlation | strap ensemble: bias (95 % limits of agreement) | strap ensemble: rank correlation | closed-form stager: bias (95 % limits of agreement) | closed-form stager: rank correlation |
|---|---|---|---|---|---|---|
| Total sleep time, min | −10.8 (−108.9 to +87.2) | 0.730 | +8.9 (−88.9 to +106.7) | 0.732 | −21.6 (−137.2 to +94.1) | 0.600 |
| Sleep efficiency, points | −2.4 (−24.2 to +19.3) | 0.637 | +2.0 (−19.9 to +23.9) | 0.613 | −4.7 (−30.6 to +21.2) | 0.422 |
| Sleep onset latency, min | +8.4 (−40.8 to +57.6) | 0.393 | +3.8 (−32.0 to +39.6) | 0.336 | +7.1 (−31.0 to +45.3) | 0.280 |
| Wake after sleep onset, min | +2.5 (−82.0 to +86.9) | 0.679 | −12.7 (−99.4 to +74.1) | 0.641 | +14.4 (−92.9 to +121.8) | 0.414 |
| REM latency, min | +8.6 (−168.1 to +185.4) | 0.548 | −2.3 (−187.8 to +183.2) | 0.482 | +41.8 (−167.1 to +250.8) | 0.327 |
| REM sleep, min | −15.3 (−73.6 to +43.0) | 0.616 | −9.2 (−68.5 to +50.1) | 0.594 | −23.4 (−91.4 to +44.6) | 0.406 |
| Light sleep, min | +11.3 (−116.2 to +138.8) | 0.422 | +15.5 (−114.6 to +145.5) | 0.388 | +6.2 (−123.9 to +136.3) | 0.318 |

Bias is the model minus the human scorer; the limits of agreement are the mean ± 1.96 SD of that difference.

The heart ensemble is not below the constant guess for the sleep onset latency (above) and the minutes of light sleep (not apart). The strap ensemble is not below the constant guess for the sleep onset latency (above) and the minutes of light sleep (above). The closed-form stager is not below the constant guess for the sleep efficiency (above), the sleep onset latency (above), the wake after sleep onset (not apart), the REM latency (above), the minutes of REM sleep (above) and the minutes of light sleep (not apart).

All three models are below the constant guess for the total sleep time, with errors of 34 to 48 minutes on nights whose median is 379 minutes of sleep. No model of the release, with EEG or without, is below the guess for the sleep onset latency. The human median is 3.5 minutes on these nights, so one number is hard to beat, and all three models call the onset late. The closed-form stager is below the guess for the total sleep time only.

Before the read I wrote what I expected. Three guesses failed for the models of this paper. I expected too little wake after sleep onset; the bias is below zero for the strap ensemble only. I expected a rank correlation of the REM latency under 0.5; the heart ensemble has 0.548. I expected the recall of deep sleep to be the lowest of the four classes; that holds for the heart ensemble, but wake is lowest for the strap ensemble and REM sleep for the closed-form stager. Four guesses held: the range of the error of the total sleep time (30 to 55 minutes), the REM latency as the quantity with the widest limits of agreement, deep sleep that is lost mostly to light sleep (37 to 44 % of the deep epochs), and wake that is mistaken mostly for light sleep.

Confusions of the heart ensemble, in per cent of the epochs of each human stage:

| Human scorer | heart ensemble: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 71.9 | 26.6 | 0.4 | 1.1 | 0.719 | 0.633 | 0.673 |
| light | 11.5 | 79.5 | 6.0 | 3.0 | 0.795 | 0.762 | 0.778 |
| deep | 1.7 | 43.0 | 54.8 | 0.5 | 0.548 | 0.632 | 0.587 |
| REM | 4.3 | 35.9 | 1.1 | 58.7 | 0.587 | 0.794 | 0.675 |

Confusions of the strap ensemble, in per cent of the epochs of each human stage:

| Human scorer | strap ensemble: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 59.8 | 36.6 | 0.8 | 2.7 | 0.598 | 0.673 | 0.633 |
| light | 7.9 | 79.5 | 8.3 | 4.3 | 0.795 | 0.750 | 0.772 |
| deep | 1.2 | 37.1 | 60.7 | 0.9 | 0.607 | 0.578 | 0.592 |
| REM | 3.3 | 34.5 | 1.3 | 60.8 | 0.608 | 0.721 | 0.660 |

Confusions of the closed-form stager, in per cent of the epochs of each human stage:

| Human scorer | closed-form stager: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 65.3 | 30.8 | 1.6 | 2.3 | 0.653 | 0.513 | 0.575 |
| light | 15.4 | 74.3 | 7.1 | 3.2 | 0.743 | 0.726 | 0.735 |
| deep | 2.9 | 44.3 | 52.2 | 0.6 | 0.522 | 0.570 | 0.545 |
| REM | 13.3 | 43.1 | 1.3 | 42.3 | 0.423 | 0.703 | 0.528 |

The limits of this read: one scoring of one night is not the truth, and scorers differ most at sleep onset; the nights come from one clinic; and these nights were scored for kappa several times while the models were built, although no model was chosen by a quantity of this read.

### 4.9 A published heart-rate stager on the same nights (added 14 December 2026)

Table 6 compares with published stagers by the figures of their abstracts, each on its own data. One read puts an openly licensed published stager and the two released ensembles on the same nights. The stager is SleepECG, version 1.0.0, with its shipped classifier `wrn-gru-mesa` [30]. It reads beat intervals, the clock time of the start of the recording, and the age and sex of the person, and it gives wake, non-REM and REM. Its authors fitted it on 1,773 nights of the Multi-Ethnic Study of Atherosclerosis, so that cohort is out. Four restricted cohorts stay, on which neither side was fitted: the two visits of the Sleep Heart Health Study, the Osteoporotic Fractures in Men Study and the Cleveland Family Study. Neither side is blind there in the strict sense: the stager's authors report it on 1,000 nights of the Sleep Heart Health Study, and I had read my ensembles on all four cohorts on four classes (Section 4.2). The read was stated in a text that was time-stamped before it (repository, `pre-statements/2026-12-13-published-heart-stager-same-nights.md`, with the result beside it). I ran the stager as shipped and without labels: its own beat detector on the ECG lead that my waveform network read, default settings, nothing tuned. The scoring session then scored every arm once. For my ensembles the posteriors of light and deep sleep were added before the stage was taken. The night set is the 12,429 nights of 9,114 persons that every arm staged; the stager refused 7 further nights. Every arm is scored on the epochs on which the stager gives a stage; it gave none on 0.2 % to 1.0 % of the scored epochs of a cohort.

**Table 8. Three-class kappa (wake, non-REM, REM) on the same nights, never fitted by either side; central 95 % over persons drawn again 2,000 times inside each study.**

| | Pool | SHHS visit 1 | SHHS visit 2 | MrOS | CFS |
|---|---|---|---|---|---|
| nights | 12,429 | 5,128 | 2,650 | 3,921 | 730 |
| heart ensemble (ECG and belt) | 0.5867 (0.5831 to 0.5904) | 0.6667 | 0.5906 | 0.4833 | 0.7556 |
| strap ensemble (ECG only) | 0.5302 (0.5264 to 0.5340) | 0.6346 | 0.5492 | 0.3989 | 0.7099 |
| published stager, with start time, age and sex | 0.5058 (0.5013 to 0.5104) | 0.4345 | 0.5734 | 0.5431 | 0.4607 |
| published stager, with the start time only | 0.5079 (0.5034 to 0.5124) | 0.4387 | 0.5707 | 0.5449 | 0.4763 |
| strap ensemble minus stager | +0.0244 (+0.0189 to +0.0297) | +0.2001 (+0.1928 to +0.2070) | −0.0242 (−0.0342 to −0.0141) | −0.1441 (−0.1531 to −0.1354) | +0.2492 (+0.2305 to +0.2676) |
| heart ensemble minus stager | +0.0810 (+0.0756 to +0.0862) | +0.2323 (+0.2249 to +0.2391) | +0.0172 (+0.0073 to +0.0267) | −0.0597 (−0.0686 to −0.0509) | +0.2949 (+0.2766 to +0.3123) |

**Table 9. Recall and precision on the pool of Table 8.**

| | wake: recall / precision | non-REM: recall / precision | REM: recall / precision |
|---|---|---|---|
| heart ensemble | 0.604 / 0.946 | 0.959 / 0.699 | 0.511 / 0.819 |
| strap ensemble | 0.533 / 0.946 | 0.955 / 0.672 | 0.495 / 0.753 |
| published stager, with start time, age and sex | 0.867 / 0.640 | 0.662 / 0.798 | 0.400 / 0.702 |
| published stager, with the start time only | 0.862 / 0.644 | 0.668 / 0.796 | 0.402 / 0.691 |

The rule of the text was read on the pooled difference. The strap ensemble, which like the stager reads one ECG lead and no other sensor, is not worse than the stager and it is better: +0.0244, with the lower end of the interval above zero. The heart ensemble, which reads a second sensor, is 0.0810 higher. Two limits are as large as that result, and I do not claim from it that my ensembles are the better stagers.

*The check of the stager did not hold.* The text set one check of my use of the stager: its kappa on those nights of its authors' published test list that are in the night set (929 of 1,000). Its documentation prints kappa 0.70 and accuracy 0.83 for the list. In my run it reached 0.5462 and 0.7271, under the floor of 0.60 that the text had set. So my feeding of the stager may differ from its authors', and every figure of the stager in Tables 8 and 9 may be lower than what its authors would get on the same nights. One known difference: the stager's own reader of this cohort takes beat times from the annotation files of the dataset, and I gave it beats from its own detector on the ECG, as a user with a recording and no annotation would.

*The pool hides opposite results.* In SHHS visit 1 and in CFS both ensembles are 0.20 to 0.29 above the stager. In SHHS visit 2 the strap ensemble is 0.024 below it and the heart ensemble 0.017 above it. In MrOS the stager is better than both, by 0.144 against the strap ensemble. The stager's own figure runs from 0.43 to 0.57 over the cohorts and my ensembles' from 0.40 to 0.76, in a different order. The pooled difference is therefore a mean of large differences of both signs, weighted by the sizes of these four cohorts, and a fifth cohort could move it either way. Without MrOS the strap ensemble is 0.1286 above the stager (0.1227 to 0.1343). MrOS is the cohort whose heart tables lack a beat interval in 47.5 % of the epochs (above); the stager's detector, on the same lead, gave a stage on 99 % of them. That points at my beat step as the loser in this cohort, and the read does not prove it.

The two sides err in opposite directions (Table 9). My ensembles call sleep too often: they find 53 % to 60 % of the wake epochs, and 95 % of their wake calls are right. The stager finds 87 % of the wake, and 64 % of its wake calls are right. Both find REM poorly. Age and sex did not help the stager: with them its pooled kappa is 0.0021 lower (0.0007 to 0.0035). By apnoea severity both fall alike: inside the cohorts, from an index under 5 to an index of 30 and over, the strap ensemble loses 0.0701 (0.0596 to 0.0806) of three-class kappa and the stager 0.0669 (0.0534 to 0.0803).

*A look at the feeding, without labels.* The text asked for a look at my feeding of the stager if its check failed (repository, note 1 to the pre-statement). Every recording has a start time in its header, and 96 % to 100 % of them lie between 18:00 and midnight. The lead is the one my waveform network read. On 30 sampled nights a cohort the detector finds 58 to 87 beats a minute, and as many on the inverted lead. One difference from clean beat times shows: on a part of the nights the stager's detector puts extra beats between true ones. Beat intervals under 0.3 s are 18 % of all intervals on the median sampled night of SHHS visit 2, and 0.6 % to 2.8 % in the other cohorts. The stager calls about half of all epochs wake in every cohort (46 % to 58 %). None of this is shown to be the cause, and the gap to the documented figure stays unexplained. The clean test is the stager fed with the annotated beat times on its test list; that would be a new read with its own text.

What I take from the read: on recordings of these four cohorts neither my ensembles nor this stager is ahead everywhere, the stager is the better tool on MrOS, and my use of it fell short of its documented figure on its own test nights. No model and no released file was changed after the read.

## 5 Discussion

**What the figure means.** A stager fitted on 630 nights that anyone may download scores 0.54 with a breathing signal and 0.51 without, on a clinic population it never met. The figure is an estimate in the strict sense: one model, fixed before the evaluation, read once by a session that fitted nothing. It is lower than most published figures, and Table 6 and Table 4 together show how much of that gap is the test design and how much is the size of the fit.

**The waveform.** On 686 nights, in the thirteen-corpus experiment, a small end-to-end network on the ECG does not beat hand-made beat features; it adds 0.013 as a second opinion in a mean. That is a clinic-set figure: on five restricted cohorts the mean with the waveform member reads 0.017 below the feature member alone (Section 4.2). I did not test whether a larger waveform network on more open nights would lead, and two frozen pretrained encoders did not. A study of 2.3 million 12-lead recordings reached a related result for cardiac diagnosis: hand-made features did about as well as an end-to-end network, and joining the two did not beat the network alone [25].

**Breathing.** The breathing belt is the largest single lever I found: about 0.02 for the released models, and 0.03 with thirteen corpora. For a chest strap the open question is the accelerometer, which shows breathing as clearly as a belt but has no labelled open night.

**Why the formula is behind the network.** Context. The network places REM and deep sleep from 40 to 80 minutes of surrounding night (Table 5); the formula's second pass gives it part of that view and recovers a third of the gap (with thirteen corpora). A table cannot yet read a night the way a recurrent layer does.

**Comparison with published work.** Table 6 sets my figures beside six published heart-signal stagers. One further stager, openly licensed, I ran myself on the same nights as my ensembles (Section 4.9). None is like for like: each was fitted on restricted or private recordings, most are tested inside the same cohorts, and class counts differ. The nearest design to mine is the independent test of [5] on the same 993-subject clinic set that carries my estimate. That model was fitted on more than 10,000 restricted nights (8,299 and 2,033 of two cohorts) and scores kappa 0.55 there, with 72 % accuracy (Table 7).

**Table 6. Published heart-signal stagers (figures as their abstracts state them).**

| ref | input | fit data | test design | classes | kappa |
|---|---|---|---|---|---|
| [5] | instantaneous heart rate from the ECG | more than 10,000 nights, two restricted research cohorts | held-out part of one fit cohort; also an independent clinic set of 993 subjects | 4 | 0.66 (held-out part); 0.55 (independent clinic set) |
| [3] | heart-rate variability, LSTM | 292 participants, 584 nights, private | across the same database | 4 | 0.61 ± 0.15 |
| [4] | 132 variability features + body movement | two public sets | independent clinic hold-out, sleep-disordered | 4 | 0.60 |
| [6] | R-peak timing + abdominal effort | 8,682 polysomnograms, one hospital | held-out part of the same hospital data | 5 | 0.585 |
| [7] | one ECG lead, feed-forward net | large multi-cohort set, ages 5 to 90 | held-out part of the same cohorts | 5 | 0.725 (median per night) |
| [15] | RR intervals + wrist actigraphy, transfer learning | one large restricted cohort, then a small wristband set | within the wristband set | not given in the abstract | 0.59 |
| this work, experiment | one ECG lead (+ belt) | 686 open nights, 13 corpora | unseen clinic set, read once | 4 | 0.543 (0.514 without belt) |
| this work, released models | one ECG lead (+ belt) | 630 open nights, 12 corpora | unseen clinic set, read once | 4 | 0.538 (0.516 without belt) |

**Table 7. The same public clinic set, two fits (the figures of [5] are from its full text).**

| | input | fit | nights read | kappa | per-night kappa | recall W / L / D / R | precision W / L / D / R |
|---|---|---|---|---|---|---|---|
| [5] | heart rate from the ECG, 2 Hz | more than 10,000 nights of two restricted cohorts | 993 | 0.55 | mean 0.53 (SD 0.17) | 0.74 / 0.76 / 0.48 / 0.76 | 0.61 / 0.79 / 0.67 / 0.66 |
| this work, heart ensemble, thirteen corpora | ECG beats, ECG waveform and a breathing belt | 686 open nights | 994 | 0.543 | median 0.545 | 0.73 / 0.80 / 0.53 / 0.60 | 0.64 / 0.76 / 0.65 / 0.79 |
| this work, heart ensemble, released | ECG beats, ECG waveform and a breathing belt | 630 open nights | 994 | 0.538 | not computed | 0.72 / 0.79 / 0.55 / 0.59 | 0.63 / 0.76 / 0.63 / 0.79 |
| this work, strap ensemble, thirteen corpora | ECG beats and ECG waveform | 686 open nights | 994 | 0.514 | not available | | |
| this work, strap ensemble, released | ECG beats and ECG waveform | 630 open nights | 994 | 0.516 | not computed | 0.60 / 0.80 / 0.61 / 0.61 | 0.67 / 0.75 / 0.58 / 0.72 |

This is the nearest comparison in the paper, and it is still a comparison across studies. What the two share is the same clinic's labelled recordings (993 nights there, 994 here; whether the two selections are identical I cannot verify), four classes, a model that never met the clinic. From the ECG alone, 630 open nights carry my released ensemble to within 0.04 of a model fitted on about sixteen times as many restricted nights. With the breathing belt the two point figures are close. The two models fail alike on deep sleep, where both find about half of the scored epochs. They differ on REM: [5] finds more of it (0.76 against 0.59) and is right less often (0.66 against 0.79). Different input (I add a belt in the heart-ensemble rows; [5] uses heart rate only), so those rows are not a claim that open data equal restricted data for the same signal. The strap row is the fair one for that, and it stands 0.04 lower.

Two readings of the table. First, the published figures above 0.6 come with thousands of restricted nights in the fit or with a test inside the fit cohorts. Mine comes with at most 686 open nights (630 as released) and a test cohort no model met. Second, my own restricted-cohort table (Table 4) shows an earlier ensemble scoring 0.555 pooled and 0.60 on the largest cohort as refitted (0.557 pooled with thirteen corpora), without ever being fitted there. That places the open-only ensemble closer to the published range than the clinic-set figure alone suggests. One difference of reporting does not matter here: [7] reports a per-night median and I report a pooled figure. For my thirteen-corpus heart ensemble the two are 0.545 and 0.543 on the clinic set (Table 3).

**Deep sleep.** The heart formula's deep amount follows the scoring it was fitted to, not the wearer: on 71 nights of an open headband corpus whose clinic scored 2.9 % of the night as deep, the formula as it stood on 29 November 2026, fed beats from the finger pulse and no belt, called 17.4 % of the night deep, and an EEG stager that took its deep amount from it called 21.2 % (run 89.9). As an amount estimate beside an EEG stager it helped on one small set, on a second only when its two corpora were pooled, and not on the one large cohort. On an unseen open clinic (60 nights, 15 subjects) the rounded mean of an EEG net's deep count and the heart formula's summed deep score, with the EEG net choosing the epochs, gained +0.0579 kappa over the EEG net alone (+0.0400 .. +0.0741). A second pre-stated test on two further open corpora (97 nights, 68 subjects) gained +0.0136 (+0.0034 .. +0.0233). It also showed the limit of the heart formula as an amount estimate. On one of the two, a small wearable study, the formula called less than half the deep sleep the EEG net called (5.7 % against 13.2 % of the night) and the mean lost 0.050 there. The formula carries the average deep amount of its fit clinics in both directions.

The third test was the large one. On a restricted family cohort scored blind by the scoring session (730 nights of 730 subjects; the earlier two-pass heart formula of run 75.P4 as the amount), the same form scored −0.0017 against the EEG net alone (−0.0048 .. +0.0011) and failed its pre-stated rule. Deep recall rose by 0.060 and deep precision fell by 0.068. The heart formula is therefore not claimed as an amount estimate for an EEG stager. The tables of these results are in the companion EEG paper.

**More data is not always better.** Two additions of fit nights lowered unseen scores: a thousand clinic nights lowered the restricted pool (Section 4.2), and 285 recordings of an apnoea clinic lowered the out-of-fold score (Section 4.4). In both cases the added nights came from one population with its own scoring habits. With a few hundred fit nights, the mix of sources mattered more than their count.

**Checks on the result.**

| question | answer |
|---|---|
| Was the model chosen on the test data? | No. Chosen out of fold; the unseen cohort is evaluated once for the picked model. |
| Do views of one night leak between folds? | Checked: 0 violations. |
| Why not a tiny net in place of a formula? | Not tested on heart inputs. On EEG inputs, in the companion paper, a network of 4,652 parameters read above a formula of 6,716 coefficients on every held-out corpus; the same comparison has not been made for the heart ensemble. |
| Is the fit-side number an estimate? | No. It is labelled as selected. |
| Does the encoder result hold for an encoder pretrained on heart signals alone? | No. Tested with one frozen open-licensed clinical-ECG encoder: 0.393 alone, and it lowers the heart ensemble by 0.010 when mixed in (Section 4.4). Fine-tuning was not tested. |

**The ceiling: agreement between human scorers.** Two trained scorers do not agree fully. A meta-analysis of eleven studies gives an overall five-stage kappa of 0.76 (95 % interval 0.71 to 0.81), with 0.57 for deep sleep and 0.69 for REM [16]. A 72-recording study under the current manual gives the same 0.76 [17]. When six, nine and twelve scorers scored the same recordings, all of them agreed on 46 %, 38 % and 32 % of the epochs [28]. In a programme with more than 2,500 scorers agreement with the majority score averaged 82.6 % and fell to 67.4 % for deep sleep, where telling N2 from N3 was the particular difficulty [18]. These are five-stage figures and mine are four-class, so they are a scale and not a target. They also say where to expect trouble: deep sleep is the stage on which humans agree least after N1, and it is the weak class of the released heart ensemble.

## 6 Limitations

One clinic challenge set carries the estimate, and its population is referred patients with one night each. The one comparison with a published stager on the same nights (Section 4.9) used that stager below its documented figure, and its four cohorts disagree in sign. The restricted-cohort table belongs to the earlier ensemble; the present ensemble was read there on 7 December 2026 and is below its feature member (Section 4.2). The ECG lead differs between corpora and I made no per-lead analysis beyond a label-free look at 40 nights a cohort (Section 4.2). I report four classes and no five-class figure. The waveform network is small and its settings were a first guess, so its row is a floor for that route. No home-recorded strap night with labels exists in my data: the strap ensemble is a clinic ECG read without the belt, not a strap recording. The closed-form stager's gain over its predecessor is small, and it is weaker on one apnoea corpus. Deep sleep is the weak class of the released heart ensemble (recall 0.55). The strap ensemble is weakest on wake and the formula on REM.

*No independent repetition.* One person, working with AI assistance, fitted and scored everything in this paper. The scoring session is kept apart from the fitting session by procedure and by records, not by a second institution. No other group has yet repeated a figure of this paper; the release holds what a repetition needs.

*A window rule of the breathing-effort block (added 9 December 2026).* In the breathing-effort block the released code computes a window of 150 s or 300 s when at least half of its samples are measured, and it sets the absent samples to zero. Under the stricter rule, that a window counts only when every sample is measured, no feature changes on the data that carry the fit and the estimate. A count without labels on the feature tables of the thirteen fit corpora (688 night tables, two more than the 686 nights of the fits; 227 of them with an effort series) found no cell that becomes absent, and the tables under the two rules are equal byte for byte. On the 994 clinic nights the two rules give the same tables by construction: the belt of that set is stored as integers, so every sample of every window holds a value. The fitted models and the clinic figures therefore stand under either rule. I made no such count on the restricted cohorts of Section 4.2. The stricter rule goes into the feature code with the next version.

*Minutes of deep sleep.* Kappa does not say how well a model measures the amount of deep sleep of a night. On the clinic set the count of the heart ensemble has a mean absolute error of 28.9 minutes a night (central 95 % 27.3 to 30.5), that of the strap ensemble 29.7 (28.0 to 31.3) and that of the closed-form stager 29.2 (27.7 to 30.8), against 29.7 for one constant guess for every night. None of the three is apart from the guess (folder `benchmarks/n3-duration` of the release; batched outputs, run of 5 December 2026).

## 7 Reproducibility

Every run has a pre-statement, script hashes, a dry run under its own tag and an entry in the run ledger (Appendix A), failed variants included. The open corpora and their licences are in Table 1 and in a supplementary licence table. Per-night values of restricted cohorts are not published, as their data-use agreements require; figures of the pool and of each whole cohort are printed. At publication the coefficient tables, the fitting and scoring code and the fitted network weights are released under open licences. Code is under Apache-2.0; weights, coefficient tables, text and figures are under CC BY 4.0. The attribution notice each fit corpus asks for goes with them. The code that reads each corpus into the common form is in the folder `loader` of the release, from version 0.2.0. The four files of the beat detector that the loader needs are in the release as well (`features/heart/tepna`), copied from one named commit of its public repository (Section 3.2), so the heart tables can be built from the release alone. Only weights fitted on open corpora are released, none that met a private recording. No recording, no per-night value and nothing from a restricted cohort is released. Nothing is released before publication.

## Acknowledgements

This work exists because other people recorded, scored and shared their data openly. I thank the creators and the participants of: Haaglanden HMC sleep staging database; DOD-H, the Dreem Open Dataset of healthy adults; DOD-O, the Dreem Open Dataset of apnoea patients; MIT-BIH polysomnographic database; UCD sleep apnoea database; CAP sleep database; iSLEEPS, first release; iSLEEPS, second release; COVISleep; AAUWSS wearable sleep study; ANPHY-Sleep; Surrey cEEGrid sleep data set; Mobile sleep lab; and of the PhysioNet/Computing in Cardiology Challenge 2018 data, on which the blind estimate is read. Each is cited in the references and listed with its licence in Table 1. The restricted research cohorts were used under their data-use agreements and are acknowledged in the wording those agreements ask for.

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

1. Somers VK, Dyken ME, Mark AL, Abboud FM. Sympathetic-nerve activity during sleep in normal subjects. N Engl J Med 1993;328(5):303-307.
2. Bonnet MH, Arand DL. Heart rate variability: sleep stage, time of night, and arousal influences. Electroencephalogr Clin Neurophysiol 1997;102(5):390-396.
3. Radha M, Fonseca P, Moreau A, et al. Sleep stage classification from heart-rate variability using long short-term memory neural networks. Sci Rep 2019;9:14149. doi:10.1038/s41598-019-49703-y
4. Fonseca P, van Gilst MM, Radha M, et al. Automatic sleep staging using heart rate variability, body movements, and recurrent neural networks in a sleep disordered population. Sleep 2020;43(9):zsaa048. doi:10.1093/sleep/zsaa048
5. Sridhar N, Shoeb A, Stephens P, et al. Deep learning for automated sleep staging using instantaneous heart rate. NPJ Digit Med 2020;3:106. doi:10.1038/s41746-020-0291-x
6. Sun H, Ganglberger W, Panneerselvam E, et al. Sleep staging from electrocardiography and respiration with deep learning. Sleep 2020;43(7):zsz306. doi:10.1093/sleep/zsz306
7. Jones AM, Itti L, Sheth BR. Expert-level sleep staging using an electrocardiography-only feed-forward neural network. Comput Biol Med 2024;176:108545. doi:10.1016/j.compbiomed.2024.108545
8. Hong S, Zhou Y, Shang J, Xiao C, Sun J. Opportunities and challenges of deep learning methods for electrocardiogram data: a systematic review. Comput Biol Med 2020;122:103801. doi:10.1016/j.compbiomed.2020.103801
9. Ghassemi MM, Moody BE, Lehman LH, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018. Comput Cardiol (2010) 2018;45. doi:10.22489/cinc.2018.049
10. Maiti S, Sharma SK, Mythirayee S, Rajendran S, Bapi RS. Polysomnography dataset for sleep analysis in ischemic stroke patients. Sci Data 2026;13(1). doi:10.1038/s41597-026-06747-w
11. Task Force of the European Society of Cardiology and the North American Society of Pacing and Electrophysiology. Heart rate variability: standards of measurement, physiological interpretation and clinical use. Circulation 1996;93(5):1043-1065.
12. Penzel T, Kantelhardt JW, Grote L, Peter JH, Bunde A. Comparison of detrended fluctuation analysis and spectral analysis for heart rate variability in sleep and sleep apnea. IEEE Trans Biomed Eng 2003;50(10):1143-1151.
13. Thomas RJ, Mietus JE, Peng CK, Goldberger AL. An electrocardiogram-based technique to assess cardiopulmonary coupling during sleep. Sleep 2005;28(9):1151-1161.
14. Cohen J. A coefficient of agreement for nominal scales. Educ Psychol Meas 1960;20(1):37-46. doi:10.1177/001316446002000104
15. Ma YJX, Zschocke J, Glos M, et al. Automatic sleep-stage classification of heart rate and actigraphy data using deep and transfer learning approaches. Comput Biol Med 2023;163:107193. doi:10.1016/j.compbiomed.2023.107193
16. Lee YJ, Lee JY, Cho JH, Choi JH. Interrater reliability of sleep stage scoring: a meta-analysis. J Clin Sleep Med 2022;18(1):193-202. doi:10.5664/jcsm.9538
17. Danker-Hopfe H, Anderer P, Zeitlhofer J, et al. Interrater reliability for sleep scoring according to the Rechtschaffen & Kales and the new AASM standard. J Sleep Res 2009;18(1):74-84. doi:10.1111/j.1365-2869.2008.00700.x
18. Rosenberg RS, Van Hout S. The American Academy of Sleep Medicine inter-scorer reliability program: sleep stage scoring. J Clin Sleep Med 2013;9(1):81-87. doi:10.5664/jcsm.2350
19. Li J, et al. An electrocardiogram foundation model built on over 10 million recordings with external evaluation across multiple domains. arXiv:2410.04133 (first posted 2024).
20. Vaquerizo-Villar F, et al. An explainable deep learning approach for sleep staging in sleep apnea patients across all age subgroups from pulse oximetry signals. Eng Appl Artif Intell. 2025;162:112562. doi:10.1016/j.engappai.2025.112562
21. Pan J, Tompkins WJ. A real-time QRS detection algorithm. IEEE Trans Biomed Eng. 1985;32(3):230-236. doi:10.1109/TBME.1985.325532
22. Pini N, Ong JL, Yilmaz G, et al. An automated heart rate-based algorithm for sleep stage classification: validation using conventional polysomnography and an innovative wearable electrocardiogram device. Front Neurosci 2022;16:974192. doi:10.3389/fnins.2022.974192
23. Topalidis PI, Baron S, Heib DPJ, Eigl ES, Hinterberger A, Schabus M. From pulses to sleep stages: towards optimized sleep classification using heart-rate variability. Sensors (Basel) 2023;23(22):9077. doi:10.3390/s23229077
24. Lee S, Park U, Yun S, et al. Patch-type wearable electrocardiography and impedance pneumography for sleep staging: a multi-modal deep learning approach. Comput Biol Med 2025;195:110452. doi:10.1016/j.compbiomed.2025.110452
25. Zvuloni E, Read J, Ribeiro AH, Ribeiro ALP, Behar JA. On merging feature engineering and deep learning for diagnosis, risk prediction and age estimation based on the 12-lead ECG. IEEE Trans Biomed Eng 2023;70(7):2227-2236. doi:10.1109/TBME.2023.3239527
26. Davis-Wilson H, Hegarty-Craver M, Gaur P, et al. Effects of missing data on heart rate variability measured from a smartwatch: exploratory observational study. JMIR Form Res 2025;9:e53645. doi:10.2196/53645
27. Ganglberger W, Nasiri S, Sun H, et al. Refining sleep staging accuracy: transfer learning coupled with scorability models. Sleep 2024;47(11):zsae202. doi:10.1093/sleep/zsae202
28. Bakker JP, Ross M, Cerny A, et al. Scoring sleep with artificial intelligence enables quantification of sleep stage ambiguity: hypnodensity based on multiple expert scorers and auto-scoring. Sleep 2023;46(2):zsac154. doi:10.1093/sleep/zsac154
29. Planicka M. Tepna: physiological-signal analysis suite. Zenodo, software, 2026. doi:10.5281/zenodo.22068939 (all versions; code under Apache-2.0; the fits used the ECG engine of commit `413963da` of the public repository)
30. Brunner C, Hofer F. SleepECG: a Python package for sleep staging based on heart rate. J Open Source Softw 2023;8(86):5411. doi:10.21105/joss.05411 (used here: version 1.0.0, BSD-3-Clause, classifier `wrn-gru-mesa`)

## Appendix A. Run ledger, including the failed variants

Every row had its rule written and recorded before the run. Blind evaluations were made once each by the scoring session.

| run | date | question | result | outcome |
|---|---|---|---|---|
| 55 | 2026-11-10 | the first feature network fitted on open corpora only | 0.4843 blind | the starting point |
| 63.9 | 2026-11-12 | three more open corpora in the fit | 0.4903, +0.0060 (+0.0012 to +0.0112); restricted pool +0.0543 | not adopted by its rule: the gain on the clinic set was inside the band the rule calls not shown |
| 64.6 | 2026-11-14 | the mean of five seeds, on the expanded fit set | 0.5063 | adopted |
| 69.10 | 2026-11-15 | a second expansion of the fit set | 0.5178 against 0.5063, +0.0115 (+0.0084 to +0.0144); restricted pool +0.0090 | adopted |
| 75.Ed | 2026-11-18 | add the public clinic set (about a thousand nights) to the fit; read on the restricted pool | pool 0.5507 against 0.5572, −0.0065 (−0.0081 to −0.0048) | not adopted |
| 70.9 | 2026-11-16 | add a raw-seconds network to the feature network | 0.5297 blind, +0.0119 | adopted (the earlier ensemble) |
| 75.P0 | 2026-11-19 | a closed formula for this signal, in the sense of the EEG formula: columns, degree, teacher and rule fixed before any fit | none (pre-statement; the teacher is the feature network's out-of-fold posterior) | plan |
| 75.P3, 75.P3a | 2026-11-23 | first pass alone, linear in the inputs, against the feature network of that time | teacher target 0.3748 against 0.5280, -0.1532 (-0.1625 to -0.1436); label target 0.3795, -0.1485 (-0.1576 to -0.1392) | nothing adopted |
| 75.P4 to 75.P6 | 2026-11-23, 2026-11-24 | a second pass over the first pass's posteriors of the same night; pick by the fit names only | the pick (label target) 0.4274 against the network 0.5280, -0.1006 (-0.1085 to -0.0921); its first pass scored 0.3795 on the same nights (not paired) | the rule of this evaluation adopted nothing, since no earlier heart formula existed to compare with; this form served as the ensemble's formula until 91.5 |
| 89.4 | 2026-11-29 | pulse-wave beats in place of ECG beats, formula | −0.043 with the belt, −0.054 without; the loss sits in wake | closed |
| 91.2 | 2026-11-29 | a low-rank second-order first pass (rank 8) | +0.014 on the fit side | rule met; next step |
| 91.4, 91.5 | 2026-11-29 | the two-pass form on that first pass | +0.013 fit side; 0.4325 blind | **closed-form stager adopted** |
| 95.2 | 2026-11-30 | one more open apnoea-clinic corpus in the fit | −0.025 out of fold | corpus not used |
| 95.5 | 2026-11-30 | one network on heart, belt and oximetry inputs | −0.040 against the plain mean of two | closed |
| 95.6 to 95.9 | 2026-11-30 | a waveform network as a second member | +0.025 fit side; 0.5429 blind, +0.0131 | **heart ensemble adopted** |
| 96.2 | 2026-12-01 | pulse-fed heart network, blind | 0.092 below the ECG-fed one | closed |
| 96.5 | 2026-12-01 | an open-licensed pretrained sleep encoder on the ECG alone | +0.0009 | rule missed |
| 97.2 | 2026-12-01 | the strap ensemble (no belt) | 0.5572 fit side; 0.5135 blind | **adopted as its own line, by a narrow pass** |
| 97.3 | 2026-12-01 | pulse-beat nights in the fit of a pulse-fed network | +0.0032, interval spans zero | rule missed |
| 97.5 | 2026-12-01 | breathing from the R-wave height | +0.0035 | rule missed |
| 97.6 | 2026-12-01 | a chest accelerometer as a breathing source (label-free) | a clear breathing line as often as a clinic belt | cannot be scored |
| 98.4 | 2026-12-02 | an open-licensed clinical-ECG encoder, frozen, with a small sequence head | 0.393 alone; −0.0103 mixed into the ensemble | rule missed; route closed |
| 99 | 2026-12-03 | every heart model refitted on twelve corpora, without the corpus that states no data terms; each refit evaluated once | heart ensemble 0.5375 (−0.0053); strap ensemble 0.5162; closed-form stager 0.4303 (−0.0022) | **the refits are the released models**, as stated before the fits |

Deviations recorded for row 98.4: the head-fitting script was changed twice after its pre-statement, each change recorded before the full run. The run waited 74 minutes for free memory. The reader counted 686 nights as 686 subjects where the true count is 609, so its interval is by night.

## Appendix B. Column list of the 361 inputs

The names are those stored with the model. Each quantity enters in five forms (as computed; mean over 2, 10 and 30 epochs each side; a context form over 30 epochs), except the two time-of-night columns and the four columns of the last row. Bands of heart period: very low 0.0033 to 0.04 Hz, low 0.04 to 0.15 Hz, high 0.15 to 0.4 Hz. A beat interval outside 300 to 2,000 ms is not used.

| block | quantity | windows | quantities |
|---|---|---|---|
| ECG | share of the window covered by valid beats; mean beat interval; SDNN; log RMSSD; pNN50 | 60, 150, 300 s | 15 |
| ECG | log power in the low and the high band; their log ratio; frequency of the largest spectral peak of heart period between 0.1 and 0.5 Hz | 150, 300 s | 8 |
| ECG | breathing from the ECG: log power 0.1 to 0.5 Hz and peak frequency; coherence of heart period and that breathing, averaged over 0.1 to 0.4 Hz | 150, 300 s | 6 |
| ECG | log power in the very low band; short-range scaling exponent | 300 s | 2 |
| ECG change | difference to the epoch before, to the epoch after, and to the mean of the ten epochs before, for: mean beat interval and log RMSSD (60 s); log high-band power and the band ratio (150 s); the scaling exponent (300 s) | | 15 |
| ECG change | shortest and longest beat interval and the log of their range | 30 s | 3 |
| ECG change | largest rise and largest fall of the three-beat mean heart rate within the epoch against the median heart rate of the 60 s before it; share of the epoch's beats at least 10 beats per minute above that median | | 3 |
| breathing belt | rate; log power 0.1 to 0.5 Hz; peak ratio; spectral entropy; variation of breath interval and of breath amplitude; rate from breath intervals; lag-one autocorrelation of breath intervals | 150, 300 s | 16 |
| breathing belt | coherence of breathing and heart period, averaged over 0.1 to 0.4 Hz | 300 s | 1 |
| breathing belt | count of drops in breathing amplitude (at least 10 s with the amplitude envelope under half of its 10-minute median); share of time in one | 10 min | 2 |
| | position in the night (two columns, one form each) | | 2 |
| | share of missing input; three flags saying which signals are present | | 4 |

71 quantities in five forms (355), two time columns and four others: 361. By block: ECG 155, ECG change 105, breathing belt 95.
