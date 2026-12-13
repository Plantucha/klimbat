# Klimbat EEG: sleep staging from one EEG channel, fitted on open data only: a small network, a stager that is a coefficient table, and what an unseen clinic calls deep sleep

Michal Planicka (ORCID 0009-0008-3501-3596), Tepna project

*Klimbat, the name of this set of small sleep stagers, is the Czech word for "to nod off".*

DOI of this paper, all versions: [10.5281/zenodo.24862550](https://doi.org/10.5281/zenodo.24862550). Code, formulas and network weights: [10.5281/zenodo.24862629](https://doi.org/10.5281/zenodo.24862629). This is version 10, of 13 December 2026, and it goes with version 0.4.5 of the code; the earlier versions are listed on the page of that DOI.

## Summary in plain words

An EEG headband records brain waves at home. I asked three things about reading sleep stages from one EEG channel, using only recordings that anyone may download and reuse. How good is it on a clinic the model has never seen? How much is lost when the model must be a small table of numbers? And why does deep sleep go wrong first on a new clinic?

On 994 unseen clinic nights the networks agree with human scorers at kappa 0.71, and a table of 6,716 numbers reaches 0.68. A network of only 4,652 parameters does a little better than the table. On a new clinic every model still ranks the stages well. What goes wrong is the amount of deep sleep, because clinics differ widely in how much deep sleep they score (4 % to 24 % of the night). I tried to take that amount from a heart signal. It helped on one small test set, and on a second only when its two corpora were pooled. It did nothing on a large one, so I do not recommend it.

A later test (added 9 December 2026) used 153 open recordings that each hold a day and a night. Inside the sleep period the table of numbers matches a widely used open stager on the same channel (kappa 0.63 against 0.62), and the small network is ahead of it (0.67). Over the whole day and night both are clearly behind it (0.52 and 0.57 against 0.67): the models were fitted on recordings made in bed, and they read long daytime wake as light sleep.

## Terms used in this paper

- **Ensemble.** A finished stager: one model, or the average of a few models, that gives a stage for every 30 s of a night.
- **Four classes.** Wake, light sleep (N1 and N2), deep sleep (N3) and REM. N1 is not given apart: it is the stage on which human scorers agree least (kappa 0.24 in a meta-analysis [4]), and most sleep trackers for home use report these four classes.
- **Kappa.** Cohen's kappa: agreement with the human scorer beyond chance; 0 is chance, 1 is full agreement.
- **Fit side, out of fold.** Scores on the open recordings used for fitting, each night scored by a model that did not see that person. These figures guided choices and are not estimates.
- **Blind.** Scores on recordings that no model saw, evaluated once per question by a separate scoring session that fitted nothing. These are the estimates.
- **Closed-form stager, formula.** A stager that is a table of coefficients and a fixed piece of arithmetic, with no neural network.
- **Teacher.** A larger model whose outputs a small model is fitted to imitate.
- **Posterior.** The four probabilities (one per stage) that a model gives to a 30 s epoch.
- **View.** One EEG derivation of a night; a night recorded with two derivations gives two views.
- **Run.** One pre-stated experiment; run numbers point to rows of the run ledger (Appendix A).

## Abstract

**Background.** Automatic sleep staging from the electroencephalogram (EEG) is accurate when a model is tested inside the data it was fitted on. Three questions decide whether such a stager can be used in a consumer headband, and less is known about them. What does it give on a clinic it has never seen, when every fitted night is openly licensed? How much of that survives when the model must be a small table of numbers? And why does the deep-sleep class fail first on a new clinic?

**Methods.** I fitted single-channel stagers on openly licensed corpora only (1,146 view-recordings of 547 people: 14 recording views of eight corpora). Three models read spectral inputs of the 30 s epochs: a network ensemble (sequence networks on 35 per-epoch inputs, averaged with networks on per-second spectral tracks), a closed-form stager on the 35 inputs (a two-pass multinomial formula of 6,716 coefficients), and a recurrent network of 4,652 parameters on the same 35. Every change was adopted or dropped by a rule written before its run. A separate scoring session, which fitted nothing, scored unseen cohorts once per question. To separate skill from scoring convention I held out each clinic in turn, with every teacher model refitted without it.

**Results.** On 994 unseen clinic nights (four classes) the network ensemble scores kappa 0.713 and the closed-form stager 0.679; a first version of 2,960 coefficients scores 0.659. On a consumer headband the network scores 0.774 and the closed-form stager 0.753 out of fold (0.714 for its first version). Held out clinic by clinic, the small network leads the formula by 0.023 (95 % interval 0.017 to 0.028) and both scored about 0.60 to 0.62, some 0.12 to 0.13 below their fit-side figures. The loss sits in one boundary. Every stager ranks the stages well on an unseen clinic (area under the curve 0.95 to 0.99). But clinics score between 4 % and 24 % of the night as deep sleep, and a stager brings the average habit of the clinics it learned from. I then took the amount of deep sleep from a second signal (the mean of the EEG network's own count and a heart-signal formula's) and the epochs from the EEG. This raised kappa by 0.058 on an unseen clinic of 60 nights (interval over subjects 0.040 to 0.074). On two further unseen corpora of 97 nights it raised kappa by 0.014 (0.003 to 0.023), with a gain on one corpus and a loss on the other. On the one large test, 730 nights of a restricted family cohort that no fit of mine had met, scored once by the scoring session, it gained nothing (−0.002; −0.005 to +0.001): deep recall rose and deep precision fell by as much. I do not adopt it. The small network alone scored kappa 0.779 on those 730 nights. That cohort is not blind for it: the encoder under its teacher was pretrained on recordings of part of the cohort. On 153 open recordings that each hold a day and a night, the closed-form stager scored kappa 0.6315 and the small network 0.6651 inside the sleep period, against 0.6175 for a widely used open stager on the same channel. Over the whole record the two scored 0.5193 and 0.5747 against 0.6733: they called long daytime wake light sleep.

**Conclusions.** One EEG channel and open data give kappa 0.71 on an unseen clinic; a table of fewer than seven thousand numbers keeps 0.68. The remaining error on new clinics is mostly a convention about deep sleep, which the EEG alone cannot see after per-night scaling. A body signal restored part of it on one small unseen set, on a second only when pooled, and not on a large cohort. The models are for recordings made in bed: a recording that holds the day must be cut to the time in bed first.

## 1 Introduction

The electroencephalogram is the reference signal of sleep staging. A single frontal or central channel is enough for a network to approach the agreement between human scorers when it is tested on held-out nights of its own fit data. A convolutional and recurrent network on one raw EEG channel reported 82 % and 86 % accuracy on two public sets [1]. A hierarchical recurrent network reported kappa 0.815 on 200 subjects of one public set [2]. A convolutional network fitted on 15,660 participants of 16 studies was reported to score a clinic it had not seen as well as the best of the human experts there [3]. Scorers agree with each other at kappa 0.76 [4, 5]. Consumer headbands now record such a channel at home, night after night. Three gaps separate the published figures from a stager that such a device can run and that a reader can trust.

The first gap is data terms. The large sleep archives are available under data-use agreements that do not allow a fitted model to be shipped or its fit to be repeated by anyone who asks. I fit on openly licensed corpora only and list each licence.

The second gap is the test. A held-out fold of the fit cohorts shares their amplifiers, montages and scorers. I read the estimate on a clinic cohort that no model met, once per question, and I add a leave-one-clinic-out study in which even the teacher models are refitted without the held-out clinic.

The third gap is the form of the model. A headband's microcontroller, and a reader who wants to audit a stager, are both served by a model that is a table of coefficients with a few lines of arithmetic. I build such a closed-form stager by a sequence of pre-stated families, measure what each adds, and set it beside a network of smaller size.

A fourth result came from the second gap and was not planned. On an unseen clinic every model keeps its ranking of the stages and loses agreement on one class, deep sleep. I trace this to the scoring convention of each clinic, and I test whether a heart signal, which every sleep recording and many wearables carry, can restore it. It did on two small unseen sets and did not on a large blind cohort.

Closest prior work. Small and readable single-channel methods exist, and each differs from the present one in kind. A low-cost REM detector uses the spectral edge frequency within 8 to 16 Hz with absolute and relative power. It detects one stage, and was tested on 15 subjects and on eight of a public set [6]. A single-channel stager built on REM microstructure feeds its features to tree ensembles and nearest-neighbour classifiers, so the model is not a table of coefficients [7]. An unsupervised single-channel stager based on kernel density estimation needs no labels and is interpretable, and its authors report lower accuracy in older adults [8]. A distilled student network of about 109,000 parameters runs on embedded boards in under 10 ms per epoch; it is a network. Its cohorts of more than 10,000 recordings include the clinic set that the present work keeps unseen [9]. The method has three parents. A generalised linear model on rule-based features of EEG, eye and chin channels scored five stages with kappa 0.73 on 38 healthy adults, tested within its own data set [10]. It is the nearest published relative of my formula, with three kinds of channel where mine has one, and its figure is not comparable with an evaluation on unseen clinics. Additive models with a few pair terms [11] gave the idea of the second-order families, and knowledge distillation [12] the idea of fitting the formula to a network's posteriors in place of the labels. I found no published coefficient table for single-channel EEG staging read on clinics that took no part in the fit, and no formula stager compared with the network it imitates on the same nights. That search was fifteen queries, not a systematic review.

## 2 Data and licences

**Fit corpora.** Eight openly licensed corpora (Table 1) give 14 recording views (a view is one EEG derivation of a night; a night with a frontal and a central derivation gives two views). Views of one night never straddle folds. In all the fit holds 1,146 view-recordings of 547 people. Each licence was checked at its source and recorded before the corpus was used. Corpora under a data-use agreement, corpora with a non-commercial or no-derivatives licence, and one corpus for which no licence could be found were not used for fitting. One corpus pairs a sleep-laboratory recording with a consumer headband worn the same night (128 recordings); its headband view is the paper's device evidence.

**Table 1. Fit corpora of the EEG stagers.**

| corpus | population | recordings | views | licence | source record |
|---|---|---|---|---|---|
| Haaglanden HMC sleep staging database (hmc) | sleep-clinic patients | 151 | 1 | CC BY 4.0 | PhysioNet, hmc-sleep-staging |
| CAP sleep database (capslpdb) | healthy and several sleep disorders | 97 | 1 | ODC-By 1.0 | PhysioNet, capslpdb |
| UCD sleep apnoea database (ucddb) | suspected sleep apnoea | 25 | 1 | ODC-By 1.0 | PhysioNet, ucddb |
| BOAS, the Bitbrain Open Access Sleep dataset: laboratory and headband recordings of the same nights (boas) | adults; the only headband data | 128 | 5 (2 laboratory, 3 headband) | CC0 | OpenNeuro, ds005555 |
| ANPHY-Sleep, high-density EEG (anphy) | healthy adults | 28 of 29 | 2 | CC0 1.0 | OSF, r26fh |
| Surrey cEEGrid sleep data set, around-the-ear EEG (surrey) | healthy adults | 20 | 1 | CC0 | OpenNeuro, ds005207 |
| iSLEEPS, first release (isleeps) | clinical recordings | 38 | 1 | CC BY | Zenodo, record 14873844 |
| iSLEEPS, second release (isleeps2) | clinical recordings | 60 | 2 | CC BY 4.0 | figshare, article 29253068 v2 |

Recordings times views gives 1,147. One recording of the second iSLEEPS release loaded in one of its two views only, so the fit holds 1,146 view-recordings.

Table 1 names each corpus as its makers do. The text below uses short descriptive names for them (the sleep-clinic database, the cyclic-alternating-pattern database, the apnoea database, the headband corpus, the high-density set, the around-the-ear set, the clinical set in two parts). The 14 views of Table 1 are the 14 fit names stored with the small network. Sources: the sleep-clinic staging database [13]; the cyclic-alternating-pattern database [14] and the apnoea database [15], both through the public archive [16]; the stroke-clinic set in its two parts [17]; the around-the-ear set, whose description file asks for the citation [18], with its data record [19]; the laboratory-and-headband set by its data record [20]; the high-density set by its project record [21]. The description file of the laboratory-and-headband set names no required citation. It states that three scorers annotated each laboratory recording independently under the AASM rules and that the label is the stage given by at least two of them, a fourth scorer deciding where all three differ.

**Test cohorts, never fitted.** (1) The data of "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 [22]: its 994 training recordings with public labels, 994 referred patients with one night each, called the clinic challenge set below; the estimate of this paper. (2) A second public clinic cohort, used as a guard set. A defect in my loader gave this cohort a wrong epoch count; the extraction found it before any EEG fit and with no label read, and it was repaired by a pre-stated procedure. Each ensemble was then read once on the repaired nights (124 nights, no label or length mismatch) (run 74.3b). (3) For the deep-sleep question: an open mobile-sleep-laboratory corpus (60 nights, 15 adults) and two further open corpora whose EEG no model had met (Section 4.5).

**A second test set, added 9 December 2026.** The sleep-cassette recordings of Sleep-EDF Expanded [32, 33]: 153 recordings of healthy adults aged 25 to 101, two recordings of about 20 hours for most of them, made at home over a day and a night and scored by the 1968 manual; Open Data Commons Attribution Licence v1.0. No model of this paper was fitted on it, and none had read it before Section 4.8.

**Labels.** Five-stage scoring merged to four classes: wake, light (N1 and N2), deep (N3), REM. Corpora scored under the older manual are mapped the same way.

## 3 Methods

### 3.1 Inputs

Every stager in this paper reads the same 35 numbers per 30 s epoch (listed in Appendix C), computed from one EEG derivation (frontal-to-mastoid or central-to-mastoid, as the corpus provides) in microvolts at its native rate. The numbers are: power in six frequency bands, each in three forms (18); three band ratios; three shape measures of the Hjorth kind [23], computed from the spectrum and not from sample differences, so that one signal gives the same value at 128 and at 512 Hz; spectral edge and spectral entropy; eight event measures (slow waves, spindles, eye movements and others); and one measure of signal quality. Samples within 0.1 % of the amplifier's range limits are marked as not measured. Every column is free of the signal's unit. Shares, ratios and frequencies need no scale; each log band power has the night's median of that column subtracted; and the event detectors run on a per-night amplitude form. A night multiplied by 1,000 gives the same 35 numbers (checked). This makes the stager indifferent to gain, electrode impedance and a wrong unit in a file header; Section 4.4 shows what it costs.

The block was written against synthetic signals with known answers (29 of 29 checks) and was frozen before any label was read. No input was added or tuned while a score was watched.

### 3.2 The network ensemble

The first member is a whole-night sequence network on the 35 inputs, of the same family as in my heart-signal paper. It has a 1x1 convolution, six dilated residual convolution blocks covering about two hours of night, a bidirectional recurrent layer and a linear read-out. The second member reads the signal's spectral tracks second by second through a U-shaped convolutional network after a published design [31]. The ensemble is the equal-weight mean of their posteriors, 40 weight files in all (folds and seeds). The feature network is the mean of five seeds and the raw-signal network of three, each on five subject-grouped folds (25 and 15 files). One fitted feature network has 201,924 parameters on 38 input columns (the 35 inputs, the position in the night, the share of missing signal and a presence flag). One fitted raw-signal network has 13.1 million (13,125,076 trainable).

The first fit of the feature network kept no weights and existed only as its stored outputs. I refitted it with saved files and showed that the files reproduce stored outputs exactly; every night is now scored alone from saved weights.

The ensemble serves two purposes: it is the EEG stager of record, and it is the teacher of the released closed-form stager and of the first small networks below. The released small network has a larger teacher (Section 3.4). It is too large to print or to run on a small device.

### 3.3 The closed-form stager

A formula is a list of numbers and plain arithmetic: it can be printed, checked by hand and run anywhere. Mine has two passes.

*First pass.* Per epoch:

- the 35 inputs, their means over 5 and 21 neighbouring epochs, and time of night (109 columns);
- all 630 products of two 5-epoch means;
- the values of twelve named inputs one and two epochs before and after, with their differences (72 columns): 811 columns, one multinomial logistic fit with a ridge penalty of 1e-4.

The fit is convex.

*Second pass.* The same 811 columns and 55 columns made from the first pass's posteriors over the same night: the posteriors of the two epochs before and after (20). Their means over 5 and 10 epochs each side (8). Their means over the 20, 40 and 80 minutes before and after the epoch, each side apart (24); and the minutes since the first pass last called deep sleep, REM and wake, capped at 120 (3). Both passes together hold 6,716 coefficients. The first-pass posteriors that the second pass learns from always come from a fit that did not hold that night; the fitting tool refuses to continue otherwise.

*Target.* Each family was fitted three ways: to the scorers' labels, to the teacher's posteriors, and to an equal mix of the two. The adopted stager uses the mix.

The two-pass form was one of ten families, each with a rule written before its run (Appendix B). Only families that passed on out-of-fold fit nights went to one blind evaluation (Section 4.2).

### 3.4 The small network

A bidirectional recurrent network of 4,652 parameters on the same 35 inputs with time of night and two flags for missing signal. It is fitted for 30 passes with 16 nights per step at a learning rate of 0.003, to the mixed target; three seeds are averaged. In each comparison of this paper it has the same teacher as the formula it is compared with. The released file is one more fit: on all fit nights, with the larger teacher of Section 4.6 (the head on the frozen pretrained encoder, described below) and with the label alone on the 79 night files for which that teacher has no output (run 88). The released formula was fitted earlier, with the network ensemble as its teacher. So the clinic figures of the two released files, 0.70 and 0.68, differ in teacher as well as in form; the comparison like for like is in Section 4.3. The clinic challenge set is not among the cohorts that the encoder was pretrained on. The released model file is 59 kilobytes. It is smaller than the formula; it is a network and not a table, and I report it as the measure of what the formula's form costs. Like the formula's second pass it reads the night in both directions, so it stages a night after it ends; an epoch-by-epoch live version would be a different model and is not tested.

*Teacher for the clinic-out tests.* From Section 3.5 on, the teacher is a small head (one linear layer to 64 units, a bidirectional recurrent layer of 32 units, four outputs; 20 passes, three seeds) on a frozen open-licensed pretrained sleep encoder that turns each epoch of 12 laboratory channels into 1,536 numbers. Only the head is fitted, and its posteriors on fit nights are always out of fold. The encoder is a tool for making targets; no stager in this paper reads its channels at use. Because the encoder was pretrained on restricted cohorts, the cohorts of its pretraining are not blind for any stager taught by it, and I report no figure on them for these stagers. The encoder is OSF [30]. By its authors' published split lists it was pretrained on the training split of five restricted cohorts. The family cohort of Section 4.5 is one of the five, and the clinic challenge set is not. No open corpus of this paper is among them.

### 3.5 Leave-one-clinic-out with clean teachers

To estimate behaviour on a new clinic I hold out one corpus (or one group of related corpora), refit the teacher network without it, refit formula and small network on that teacher, and score the held-out corpus. A comparison is clean only when every variant's teacher is free of the held-out clinic; an earlier comparison in which one teacher had seen it was withdrawn (run 86.3). Beside kappa I report the one-against-rest area under the curve per class [24], which measures ranking and is blind to where a clinic draws its boundaries. I also report an oracle line in which the stager's own scores are cut at the clinic's true class shares (compare the adjustment of a classifier to new class shares [25]). The oracle is marked as such and is never a verdict.

### 3.6 Deep-sleep amount from a second signal

Let ke be the number of epochs the EEG network calls deep in a night, and kh the summed deep-sleep posterior of a heart-signal formula on the same night (the closed-form heart stager of my ECG paper, fitted without the test clinic). The mean-amount rule sets the night's deep count to the rounded mean of ke and kh and gives those epochs to the epochs with the EEG network's highest deep scores. Nothing is fitted and no label is used.

### 3.7 Protocol and statistics

As in my companion papers: every run has a pre-statement with rule, expectation and script hashes, recorded before the run. Each question has one evaluation. The fitting session never loads a label of a blind cohort. Blind here means that no fit loaded a label of the cohort. It does not mean that the cohort was scored once: the clinic set was scored for more than one result. Appendix A lists the reads up to 3 December 2026; each later read is named where its figure is printed, and the release holds the texts of the later reads in its folders `pre-statements` and `benchmarks/n3-duration`. A separate scoring session, which fits nothing, scores. Agreement is Cohen's kappa [26] on the argmax, four classes, pooled over epochs; differences by paired bootstrap over subjects, 1,000 resamples, 95 % percentile interval. Every figure scores every epoch that carries a human stage. The released code can mark an epoch with no measured value as not scored; no figure of this paper applies that marker. The limit test of the marker read the heart line, the strap line and the oximeter line on the clinic set; the EEG lines were not read with it. **Many tests.** This paper reports many pre-stated tests on few test sets. Each interval is a 95 % interval for its own test, and I apply no correction for the number of tests. Among so many tests some intervals will exclude zero by chance, so a difference that passes its rule narrowly should be read with that in mind. The run ledger (Appendix A) lets a reader count the tests.

## 4 Results

### 4.1 The network ensemble on unseen nights

**Table 2. Blind, four classes.**

| model | clinic challenge set (994 nights) | guard cohort (repaired) | headband, out of fold |
|---|---|---|---|
| network ensemble (feature network and raw-signal network, saved weights, each night scored alone) | 0.7132 | 0.7077 | 0.774 |
| feature network alone | 0.7003 | 0.7152 | 0.760 |
| closed-form stager, two passes, 6,716 coefficients | 0.6785 | 0.6962 | 0.753 |
| closed-form stager, first version, 2,960 coefficients | 0.6594 | 0.7022 (0.6975 before the repair) | 0.714 |

The headband column is a selection figure (out of fold on a fit corpus) and not an estimate. The ensemble is scored from saved weights, one night at a time. The same networks scored in batches of nights scored 0.7141, a difference of 0.0008 (computed from the unrounded values; interval 0.0005 to 0.0012) (run 73.10). The per-class evaluation of Table 3 was made on that batch-scored set, so its first row prints 0.7141. The first fit of the two members scored 0.703 and 0.699 alone and 0.714 as a mean: the raw-signal network was no better alone and added 0.012 as a second opinion.

**Table 3. Per-class figures on the 994 clinic nights.**

| model | kappa | per-night kappa, quartile / median / quartile | recall W / L / D / R | precision W / L / D / R |
|---|---|---|---|---|
| EEG network ensemble (batch-scored set) | 0.7141 | 0.629 / 0.721 / 0.784 | 0.857 / 0.855 / 0.611 / 0.855 | 0.746 / 0.855 / 0.807 / 0.845 |
| closed-form EEG stager (two-pass formula) | 0.6785 | 0.579 / 0.681 / 0.758 | 0.820 / 0.827 / 0.672 / 0.798 | 0.709 / 0.847 / 0.763 / 0.800 |
| small EEG network (4,652 parameters) | 0.7015 | not computed | 0.8893 / 0.7561 / 0.8708 / 0.8638 | 0.7139 / 0.9064 / 0.6348 / 0.8057 |
| heart ensemble (with belt), released | 0.5375 | not computed | 0.7194 / 0.7948 / 0.5477 / 0.5873 | 0.6331 / 0.7616 / 0.6315 / 0.7935 |
| oximetry network ensemble | 0.5104 | 0.382 / 0.510 / 0.616 | 0.696 / 0.738 / 0.642 / 0.576 | 0.622 / 0.772 / 0.531 / 0.676 |

These figures come from one descriptive evaluation by the scoring session, made after the models were fixed, under its own written rule: 994 clinic nights per line, no length or label mismatch. The evaluation selected nothing. W wake, L light, D deep, R REM. The small-network row and the heart row come from the evaluations of run 99; their per-night quartiles were not computed in that evaluation; Section 4.7 prints per-night quartiles from the later read.

The EEG ensemble finds wake, light and REM at 0.86 each. Deep sleep is its one weak class. It finds 61 % of the scored deep epochs and is right in 81 % of its deep calls, so it under-calls deep sleep on this clinic, the pattern that Section 4.4 explains. A typical night scores 0.72, and three quarters of nights scored above 0.63. The heart and oximetry ensembles are shown for scale. The row of the closed-form stager comes from a second descriptive evaluation by the scoring session under its own written rule (994 nights, no mismatch; the pooled figure reproduces 0.6785). The formula is behind the network on wake, light and REM by 0.03 to 0.06 of recall, and ahead of it on deep sleep. It finds 67 % of the scored deep epochs against 61 %, at a precision of 0.76 against 0.81. A typical night scores 0.68 against 0.72. The coefficient table therefore does not lose its 0.036 of kappa (against the batch-scored 0.7141) in the class where a single EEG channel is weakest. It loses it in telling wake from light sleep (48,872 light epochs called wake, against 24,261 wake epochs called light).

![per-class](figs/perclass-fig.png)

**Figure 1. Recall (circles) and precision (squares) per class on the 994 unseen clinic nights, for seven of the released models and means.** Deep sleep and REM are the hard classes for the models without EEG; the heart formula loses most in REM recall. The points are those of the batched scoring of the per-class table; for nights scored alone a point moves by 0.006 at most.

### 4.2 What the table keeps

The first formula, 2,960 numbers, stands 0.054 below the network on the clinic set. The two-pass formula closes the gap to 0.035. Its gain is on the primary cohort and not on the guard. On the 124 repaired guard nights it scores 0.6962 against 0.7022 for the first formula (difference −0.0060, interval −0.0130 to +0.0014). The rule was written before the read in this form: adopt when the gain on the primary cohort is at least 0.005 with p at most 0.05, and the point difference on the guard is not below −0.010. By that rule the adoption stands. The interval is printed as a description. It reaches −0.0130, so the guard does not show that the loss is inside the limit; it holds zero, so it does not show a loss either. A clause on the point difference of 124 nights binds weakly, and the adoption rests on the primary cohort. A fit-side gain of 0.031 became 0.019 blind.

A control fitted to convergence gives the same stage as the adopted fit on 99.94 % of epochs (1,096,048 of 1,096,753), so optimisation was not the limit. Almost all of the gap to the network sits in epochs where the network is sure; the largest shortfall to the network is in REM recall.

**Table 4. Where the first formula differs from the feature network.** Fit corpora, out of fold: 1,146 recordings, 1,074,545 labelled epochs; the network is the mean of five seeds. A diagnostic made once, with the numbers in view; it is not a pre-stated test and it decided nothing.

| epochs | share of epochs | accuracy, formula | accuracy, network | share of the accuracy gap (0.030) |
|---|---|---|---|---|
| the five seeds agree and the formula agrees with them | 0.800 | 0.907 | 0.907 | 0.00 |
| the five seeds agree and the formula differs | 0.075 | 0.278 | 0.667 | 0.96 |
| the five seeds disagree | 0.125 | 0.542 | 0.551 | 0.04 |

| scored stage | share | recall, formula | recall, network |
|---|---|---|---|
| wake | 0.185 | 0.806 | 0.833 |
| light | 0.569 | 0.865 | 0.892 |
| deep | 0.096 | 0.594 | 0.587 |
| REM | 0.151 | 0.772 | 0.844 |

Where the seeds disagree among themselves, about one epoch in eight, the formula is as good as the network: the gap is not ambiguity. It sits in the 7.5 % of epochs where the network is unanimous and the formula says something else. Those epochs lie at a stage transition nearly twice as often as the average epoch (0.205 against 0.120), yet four in five of them are not at a transition. The loss is mostly REM; deep sleep is not lower. Where both are wrong (0.111 of epochs) they name the same wrong stage nine times in ten (0.92), so those errors belong to the inputs or the labels and not to the model class. The diagnostic pointed to context that tells REM from light sleep and wake, which the second pass then supplied.

Three later attempts did not move the formula: a better teacher (−0.0002), a third pass (no difference on a held-out clinic) and one formula per stage (+0.002) (runs 79.7, 80.3 and 81.2). I read this as the end of this form for these inputs.

### 4.3 A small network against the formula

Held out clinic by clinic with clean teachers, the network of 4,652 parameters scores 0.6198 pooled against 0.5972 for the formula: +0.0226 (95 % interval +0.0173 to +0.0280). It leads on every one of the 14 views and on the headband view (+0.0121, interval +0.0035 to +0.0207) (run 87.3). On the fit side a convolutional network of 4,912 parameters scores 0.733 to 0.735 against 0.722 for the formula (Appendix B). A network smaller than the table is better than the table; the price of the closed form, like for like, is about 0.02.

On the 994 unseen clinic nights the small network scores 0.7015 (run 99.1f; evaluated once by the scoring session, with no rule attached). That is 0.0231 above the formula (interval 0.0170 to 0.0287) and 0.0117 below the network ensemble (interval 0.0050 to 0.0183). This clinic set had been evaluated for the EEG models before, so the figure is one more evaluation of the set and not a first look at it.

**Table 5. Kappa on each corpus view when its group was held out of every fit, teachers included (five groups, 1,146 view-recordings).**

| corpus view | formula | small network |
|---|---|---|
| sleep-clinic database | 0.545 | 0.555 |
| high-density set, central view | 0.736 | 0.755 |
| high-density set, frontal view | 0.660 | 0.688 |
| around-the-ear set | 0.738 | 0.774 |
| clinical set, first part | 0.642 | 0.665 |
| clinical set, second part | 0.630 | 0.641 |
| clinical set, second part, central view | 0.619 | 0.640 |
| cyclic-alternating-pattern database | 0.603 | 0.680 |
| university apnoea database | 0.308 | 0.357 |
| headband corpus, headband view | 0.572 | 0.585 |
| headband corpus, laboratory view | 0.644 | 0.654 |
| **all 14 views pooled** | **0.597** | **0.620** |

Three headband views and two laboratory views of the headband corpus are pooled in their rows. One corpus reads far below the rest for both models: its source files carry no physical unit, so its amplitudes are not comparable with any other corpus. An earlier single test, with the headband corpus held out, had gone the other way (network 0.585, formula 0.654). The formula's teacher had been fitted with that clinic's labels and the network's had not. The scoring session ruled the result unclear, and the design above, in which every teacher is refitted without the held-out group, replaced it. I report the withdrawn test because it shows how a teacher can leak a clinic into a comparison.

![held out](figs/eeg-fig-heldout.png)

**Figure 2. Each corpus view held out of every fit, teachers included.** The network of 4,652 parameters is at or above the formula of 6,716 coefficients on every view.

### 4.4 What fails on an unseen clinic

On a held-out clinic the stagers scored about 0.60 (formula) to 0.62 (small network), against 0.72 to 0.75 for the same models out of fold on clinics they were fitted on. A fit-side figure overstates an unseen clinic by 0.12 to 0.13.

The loss is not a loss of ranking. The area under the curve stays between 0.95 and 0.99 for every class on every held-out clinic (runs 82.2 to 82.10, 83.3 and 86.3). These values are in the run records; of them this paper prints one, the deep-sleep value of one held-out clinic (0.963, Table 6). Wake and REM need no correction. The clinics differ in how much of the night they score as deep sleep, from 4 % to 24 %, and a stager meets a new clinic with the average habit of those it learned from. The scoring manual's amplitude criterion for slow waves, computed on the stored signals, reproduces the deep share of one clinic in eight. And because each night is scaled to one amplitude before the features are taken, the EEG inputs cannot see wave size at all.

One experiment shows where the missing information is. On one clinic held out of every fit (150 of its 151 nights, those that the encoder covers; the 151-night row of Table 6 therefore differs a little), the formula on the 35 EEG inputs scored 0.556 and found 19 % of the deep sleep. A head on a large frozen sleep encoder, fitted without that clinic, scored 0.639 when given EEG channels only, 0.668 with all brain channels and 0.738 with the muscle and heart channels added. The ranking of epochs was the same in all three settings; what changed was the amount of deep sleep called. On that clinic the body channels, not the EEG, set the deep-sleep cut (run 84.2). This is one clinic and one encoder; it is the observation that led to Section 4.5, not a general result.

**Table 6. The formula's deep-sleep calls per corpus (a diagnostic, fit-side except its held-out first row; it decided nothing; run 82.2).**

| corpus view and state | deep share in the labels | deep share called | deep recall | deep precision | ranking of the deep score (area under the curve) | kappa | oracle: cut at the label share (kappa) |
|---|---|---|---|---|---|---|---|
| sleep-clinic database, HELD OUT | 0.194 | 0.039 | 0.193 | 0.960 | 0.963 | 0.553 | 0.700 |
| sleep-clinic database, in the fit | 0.194 | 0.077 | 0.380 | 0.961 | 0.966 | 0.627 | 0.718 |
| high-density set, central view, in the fit | 0.182 | 0.116 | 0.629 | 0.989 | 0.991 | 0.761 | 0.819 |
| cyclic-alternating-pattern database, in the fit | 0.237 | 0.173 | 0.672 | 0.921 | 0.960 | 0.731 | 0.749 |
| around-the-ear set, in the fit | 0.116 | 0.105 | 0.790 | 0.873 | 0.986 | 0.759 | 0.761 |
| clinical set, first part, in the fit | 0.101 | 0.088 | 0.656 | 0.756 | 0.971 | 0.631 | 0.633 |
| clinical set, second part, in the fit | 0.082 | 0.066 | 0.588 | 0.735 | 0.963 | 0.652 | 0.656 |
| university apnoea database, in the fit | 0.128 | 0.160 | 0.698 | 0.561 | 0.911 | 0.536 | 0.537 |
| headband corpus, laboratory view, in the fit | 0.044 | 0.085 | 0.831 | 0.428 | 0.971 | 0.777 | 0.803 |
| headband corpus, headband view, in the fit | 0.044 | 0.057 | 0.655 | 0.501 | 0.941 | 0.754 | 0.757 |

Held out, the formula ranks the clinic's deep sleep as well as when the clinic is in the fit (0.963 against 0.966) and is right in 96 % of its deep calls. But it calls a fifth of the clinic's deep sleep. Given the clinic's true deep share, the same calls score 0.700: more than the whole distance to the in-fit figure. The oracle column uses labels and is a diagnostic, never a result. The clinics score between 4 % and 24 % of the night as deep. One formula with one threshold lands between them: too little where a clinic scores much, too much where it scores little.

**Table 7. Does a clinic's deep-sleep scoring follow the manual's amplitude criterion on its own stored signal? (run 82.10)**

| corpus view | nights | deep share: labels | by the criterion | criterion against labels: recall | precision | two-class kappa |
|---|---|---|---|---|---|---|
| high-density set, frontal | 28 | 0.182 | 0.184 | 0.752 | 0.746 | 0.692 |
| around-the-ear set, frontal | 20 | 0.116 | 0.162 | 0.683 | 0.492 | 0.505 |
| headband corpus, laboratory view, frontal | 128 | 0.044 | 0.099 | 0.804 | 0.354 | 0.458 |
| sleep-clinic database, frontal | 151 | 0.194 | 0.144 | 0.368 | 0.495 | 0.307 |
| clinical set, second part, frontal | 59 | 0.082 | 0.101 | 0.338 | 0.276 | 0.234 |
| clinical set, first part, central | 38 | 0.101 | 0.082 | 0.344 | 0.425 | 0.319 |
| clinical set, second part, central | 60 | 0.081 | 0.082 | 0.255 | 0.250 | 0.186 |
| cyclic-alternating-pattern database, central | 97 | 0.237 | 0.010 | 0.033 | 0.755 | 0.044 |

Only the first corpus scores deep sleep as the amplitude criterion does on the signal I hold. For one corpus the criterion finds almost no qualifying wave, which points to the stored amplitude and not to the scorers. The manual's criterion is therefore not a common target that a stager could be calibrated to across these corpora. Some of the difference is scoring habit, some is the montage and the stored scale, and I cannot separate them from the files.

![deep share](figs/eeg-fig-deepshare.png)

**Figure 3. Deep sleep scored by each clinic against deep sleep called by the formula (Table 6).** One clinic appears twice: in the fit, and held out, where the formula calls a fifth of its deep sleep.

### 4.5 Deep-sleep amount from a heart signal

**Table 8. The mean-amount rule against the EEG network alone.**

| test | nights | EEG network | with the rule | difference (95 % interval) | status |
|---|---|---|---|---|---|
| eight clinics held out in groups, largest left aside (a look that chose the form) | 355 (268 people) | 0.6577 | 0.6720 | +0.0144 (+0.0069 to +0.0223) | selection (run 98.1a) |
| unseen open clinic, 15 adults x 4 nights (pre-stated test) | 60 | 0.5402 | 0.5981 | +0.0579 (+0.0400 to +0.0741, over subjects) | rule met (run 98.3a) |
| two further open corpora no EEG fit has held: adults with chronic insomnia (81 nights) and a wearable sleep study (16 nights) (pre-stated test) | 97 (68 people) | 0.6558 | 0.6694 | +0.0136 (+0.0034 to +0.0233, over subjects) | rule met (run 98.5a) |
| restricted family cohort, blind, scored once by the scoring session (pre-stated test) | 730 (730 people) | 0.7786 | 0.7769 | −0.0017 (−0.0048 to +0.0011, over subjects) | **rule failed** (run 98.6b) |

The rule has a history that a reader should know. Its first form took the whole deep count from the heart stager. With clean teachers and every group held out once, that form added +0.053 to the formula and +0.039 to the small network pooled over the 506 recordings that carry a heart signal, and passed its pre-stated rules. Per clinic it was two-sided: it helped where the EEG stager called too little deep sleep (up to +0.15) and hurt where it did not (down to −0.06). Without the one clinic it had been shaped on the pooled gains were +0.018 and −0.005 (run 87.3). I did not adopt it. The mean-amount rule is the more cautious form: it moves the deep count half-way.

On the unseen clinic deep recall rose from 0.334 to 0.499. Three other forms were read beside it as information (an ungated combination, a gate and an upward-only form); the mean-amount rule is the only form positive in both the look and the test.

The second test, on two further open corpora, met its rule with a smaller gain, and the pooled figure hides two opposite results (run 98.5a). On the insomnia corpus the rule gained 0.023 (0.656 against 0.633): there the EEG network calls less deep sleep than the heart formula (7.7 % against 10.9 % of the night), as on the first unseen clinic. On the wearable study it lost 0.050 (0.755 against 0.805; 16 nights of 13 people, no interval): there the heart formula calls less than half the deep sleep that the network calls (5.7 % against 13.2 %). The mean pulls a good network toward a poor amount. Deep recall over the 97 nights rose from 0.441 to 0.487. The gate and the upward-only form, printed as information, read higher than the rule on these nights (+0.030 and +0.039 against the network, both intervals above zero) and did not lose on the wearable study. Both act only when the heart formula sees more deep sleep than the network. The gate had failed its own rule in the earlier look (run 98.1a). I keep the mean-amount rule as the pre-stated form; to take another form now would be a choice made on these nights, and the two are candidates for a later pre-stated test. A heart network in place of the heart formula as the amount anchor changed little (+0.006 on the fit side, −0.007 on the unseen clinic) (run 98.2b); the formula is the anchor I describe.

The third test was the large one, and the rule failed it (run 98.6b). On a restricted family cohort that no EEG fit had met (730 nights of 730 people), scored once by the scoring session under a rule written first (a gain of at least 0.010 with an interval above zero), the network alone scored 0.7786 and the rule 0.7769. That is a difference of −0.0017 (−0.0048 to +0.0011). The cohort is not blind for this network: the encoder under its teacher was pretrained on recordings of part of it (Section 3.4). I report 0.7786 as a figure on nights that no fit of mine met, not as a blind one. The rule did what it is built to do and gained nothing by it: deep recall rose from 0.632 to 0.692, deep precision fell from 0.856 to 0.788 and light recall from 0.883 to 0.858. The two earlier tests were small (60 and 97 nights) and were passed on corpora where the network called far too little deep sleep. On this cohort the network alone already finds most of the deep sleep, and moving half-way to the heart amount trades precision for recall. I therefore do not adopt the rule and do not offer it as a general step. It is a repair for a clinic whose scoring the network is known to under-call, and a user without labels cannot know that. The other forms were not evaluated on this cohort.

Two limits belong beside the table. With a headband's own pulse sensor in place of an ECG, the amount half of the rule was not met; only the placement half stands there. And the rule is two-sided, in practice as in principle: it helps where the EEG stager under-calls deep sleep and costs where the heart formula is the one that under-calls, which the wearable study showed. Its worth on a new set depends on which of the two is nearer the scorers of that set, and no label-free sign of that is known to me. The large blind test bore this out: on 730 nights where the network alone already found most of the deep sleep, the rule gained nothing (run 98.6b).

### 4.6 A larger teacher

A small head on a frozen open-licensed sleep encoder scores 0.787 on eight open sleep-laboratory corpora against 0.728 for the earlier teacher (fit side). Fitted without one clinic and read on it, it scores 0.738 with all channels, 0.668 with the brain channels and 0.639 with EEG alone (runs 79.4 and 84.2). With muscle and heart channels its head recovers the deep-sleep boundary on an unseen clinic; with EEG alone it does not. It has 85 million parameters and needs sleep-laboratory channels: a teacher and a reference, not a shipped stager.

### 4.7 Intervals of the headline figures (added 6 December 2026)

Each read below was stated in a text written first; the text was time-stamped and published before the scoring session ran the read (repository, folder `pre-statements/`, with the results as they fell). The interval is the central 95 % of the pooled kappa over nights drawn again 2,000 times. The per-night figures use the 993 nights that have more than one human class. No read of this section selected a model, a member or a setting: each reports a figure of models fixed before it.

| Stager | Pooled kappa | Central 95 % | Kappa per night: lower quartile, median, upper quartile | Nights below 0.2 |
|---|---|---|---|---|
| network ensemble | 0.7132 | 0.7049 to 0.7209 | 0.630, 0.720, 0.784 | 0.9 % |
| small network | 0.7015 | 0.6924 to 0.7100 | 0.606, 0.708, 0.782 | 1.0 % |
| closed-form stager | 0.6785 | none | none | |

Both network figures are for nights scored alone, as in the rest of this paper. The closed-form stager has no interval: the scoring session read it on these nights before and reads it no further, and it kept no value of a single night from that read.

Recall by class, with the same interval. Network ensemble: wake 0.855 (0.838 to 0.869), light 0.856 (0.850 to 0.861), deep 0.610 (0.591 to 0.629), REM 0.854 (0.843 to 0.864). Small network: wake 0.889 (0.873 to 0.902), light 0.756 (0.748 to 0.764), deep 0.871 (0.859 to 0.882), REM 0.864 (0.853 to 0.874).

### 4.8 Against an open stager on day-and-night recordings (added 9 December 2026)

Every figure above is for a recording made in bed. This section asks two things on recordings that hold the day as well: how the released models compare with a widely used open stager on data that my models were not fitted on and that, by its paper [34], the open stager was not fitted on either, and what the models do with wake outside the night.

**Data.** The 153 sleep-cassette recordings of Sleep-EDF Expanded [32, 33], one frontal derivation (Fpz-Cz). Stages 1 and 2 count as light and stages 3 and 4 as deep; epochs scored as movement or left unscored are dropped. All 153 recordings were used.

**Arms.** (A) the released closed-form stager; (B) the released small network of 4,652 parameters; (C) YASA [34], a gradient-boosted stager, with the EEG channel alone; (D) YASA with the EEG, the eye and the chin-muscle channel. Each arm ran one time and nothing was tuned.

**Scopes.** The whole record (414,813 epochs), and the sleep period, from the first to the last epoch that the expert scored as sleep (177,410 epochs). The usual convention for this corpus keeps 30 minutes of wake on each side of the night; it lies between the two scopes.

**Protocol.** The rule and my expectation were written before any score: over the whole record the closed-form stager would be far below YASA, and inside the sleep period it would be within 0.05 of it. A second session ran the arms; the labels of this corpus are open, so the scoring session of the other sections was not needed. Kappa is pooled over all epochs; the median is over the 153 recordings. No interval was computed.

| Arm | Whole record: pooled kappa | median | Sleep period: pooled kappa | median |
|---|---|---|---|---|
| A, closed-form stager | 0.5193 | 0.5756 | 0.6315 | 0.6139 |
| B, small network | 0.5747 | 0.6332 | **0.6651** | 0.6836 |
| C, YASA, EEG alone | 0.6733 | 0.7016 | 0.6175 | 0.5859 |
| D, YASA, EEG with eye and muscle channels | **0.6764** | 0.6961 | 0.6407 | 0.6244 |

Paired by recording, the closed-form stager minus YASA on the same channel: +0.028 in the sleep period (median; higher on 86 of 153 recordings) and -0.121 over the whole record (higher on 39). The small network minus YASA on the same channel, in the sleep period: +0.067 (higher on 112 of 153).

**Inside the sleep period the released models hold their level.** A table of 6,716 numbers matches a stager with thousands of trees on the same channel, and the small network is the best of the four arms, also against YASA with three channels. Both expectations held.

**Outside it they fail, and the cause is the fit data.** Of the 285,286 epochs that the expert scored as wake over the whole record, the closed-form stager called 87,588 light (31 %) and the small network 62,682 (22 %); YASA called 18,400 light (6 %). Every fit night of this paper was recorded in bed, so the models have met wake only as short stretches inside a night, and long daytime wake is outside what they were fitted on. A recording that holds the day must be cut to the time in bed before these models read it.

**Deep sleep: a diagnostic made after the table.** The figures of this paragraph were not in the rule written first. I computed them with the table in view, so they describe and do not test. Expert deep sleep is scarce in this corpus: a median of 39 minutes a night, 13,039 epochs in all. Sleep period:

| Arm | Deep recall | Deep precision | Deep F1 | Deep minutes a night, stager minus expert: mean | mean absolute |
|---|---|---|---|---|---|
| A, closed-form stager | 0.459 | 0.686 | 0.550 | -14.1 | 28.3 |
| B, small network | 0.827 | 0.577 | **0.680** | +18.4 | **26.9** |
| C, YASA, EEG alone | 0.922 | 0.494 | 0.643 | +37.0 | 38.6 |
| D, YASA, EEG with eye and muscle channels | 0.845 | 0.545 | 0.663 | +23.4 | 27.7 |

Three things follow. First, the loss of the closed form is in its decision for deep sleep and not in its inputs: the small network reads the same 35 inputs and finds 83 % of the expert-deep epochs, where the closed-form stager finds 46 % and calls 7,028 of the others light. Second, kappa hides the amount of deep sleep. The closed-form stager and YASA on one channel are 0.014 apart in kappa and 51 minutes a night apart in the deep sleep they report, in opposite directions. It is the pattern of Section 4.4 on a corpus of another kind, and a reason to print the deep minutes beside every kappa. Third, on deep sleep the one-channel network of 59 kilobytes is level with the three-channel arm.

**What this section does not show.** The network ensemble was not run here: the arm is the small network. That no training set of YASA holds this corpus rests on its paper [34], and I did not check it in its code. The first table of this comparison was wrong and is not printed: the label file was looked up by a name prefix that both nights of a person share, so 75 of the 153 recordings were scored against the other night of the same person. It showed as a pattern that no stager explains: all four arms failed on the same recordings. The pairing was corrected and the stored outputs were scored again with nothing else changed; I then computed every figure of the table a second time from the corpus labels with a separate pairing, and they agree.

**Record of this comparison (added 12 December 2026).** I wrote this paragraph after the read. It is not a pre-statement and it has no time stamp of its own. *What was written before any score.* On 9 December 2026 at 01:02:54 UTC the rule went as one message to the session that ran the comparison. The message is on the internal message board of the project, which is not public and has no outside time stamp. That the rule is older than the scores therefore rests on my word and on the order of the entries of that board. The message fixed the data and the channel, the four classes, the four arms, the two scopes, the figures (the kappa of each recording with its median, mean and range, the pooled kappa, the pooled confusion table, the accuracy and the paired difference of arm A and arm C), that each arm runs one time with nothing tuned and that every arm is reported, and my expectation. *What was not written before.* For arm B the message said "the released EEG network". The session that ran the arms took the small network, because it is the one that runs on one channel from the files of the release. For the sleep period the message pointed to the definition that this session had used two days before on one recording of this corpus. The message had no rule for deep sleep, no interval, and no rule for arms B and D. *How often the labels were used.* The fitting session had not scored this corpus before. The session that ran the comparison had scored one of its recordings on 7 December 2026. The first scoring of all recordings (9 December, about 02:02 UTC) is the wrong table named above; I saw it. The second scoring (02:14 UTC) gave the table of this section, and no stager ran again for it. The deep-sleep table and my second computation came after it. *The open stager as it ran.* YASA 0.8.1 with MNE 1.13.2 and LightGBM 4.7.0. Arm C called `SleepStaging` with the EEG channel Fpz-Cz alone. Arm D called it with the same EEG channel, the horizontal eye channel and the chin-muscle channel. Neither arm gave the age or the sex of the person (no `metadata` argument). Every other setting had its default value, and `predict()` had no argument. The signal went in at the 100 Hz of the files: the session that ran the arms did not resample it and did not filter it.

### 4.9 The figures of a sleep report (added 13 December 2026)

Kappa asks whether each 30 seconds has the right stage. A sleep report gives other figures: the sleep time of the night, the time to fall asleep, the wake in the night, the time to the first REM sleep. One read gives the error of seven such figures on the 994 clinic nights, and the table of confusions. It was stated in a text that was time-stamped before the scoring session ran it (repository, `pre-statements/2026-12-13-night-statistics-clinic-set.md`, with the result beside it; protocol and script in `benchmarks/night-statistics`). No model ran: the read used the stored outputs of 5 December 2026, from the scoring in padded batches. Each quantity is counted on the epochs that carry a human stage, for the human scorer and for the model alike. Sleep onset is the first epoch of sleep, with no rule of persistence. The error is the mean absolute error over nights, with the central 95 % over nights drawn again 2,000 times. The constant guess gives every night one number, the median of the human scorer. The read selected no model.

| Quantity | Human median | Constant guess | network ensemble: error (central 95 %) | small network: error (central 95 %) |
|---|---|---|---|---|
| Total sleep time, min | 379.0 | 52.2 | 22.1 (20.5 to 23.8) | 26.0 (24.2 to 27.8) |
| Sleep efficiency, points | 85.3 | 9.8 | 4.9 (4.6 to 5.3) | 5.8 (5.4 to 6.2) |
| Sleep onset latency, min | 3.5 | 6.7 | 9.6 (8.6 to 10.7) ‡ | 10.4 (9.1 to 11.7) ‡ |
| Wake after sleep onset, min | 59.5 | 40.4 | 18.8 (17.3 to 20.4) | 21.2 (19.7 to 22.8) |
| REM latency, min | 133.2 to 133.5 | 70.2 to 70.5 | 29.1 (25.7 to 32.5) | 30.7 (27.2 to 34.6) |
| REM sleep, min | 56.5 | 27.0 | 11.6 (10.7 to 12.4) | 13.3 (12.3 to 14.4) |
| Light sleep, min | 261.0 | 49.7 | 34.6 (32.7 to 36.7) | 52.3 (49.9 to 55.0) ‡ |

† not apart from the constant guess (the interval of the error holds the error of the guess); ‡ above it, that is worse than the guess (the whole interval lies above). No mark: below the guess. REM latency is counted on the nights that have REM sleep by both sides.

| Quantity | network ensemble: bias (95 % limits of agreement) | network ensemble: rank correlation | small network: bias (95 % limits of agreement) | small network: rank correlation |
|---|---|---|---|---|
| Total sleep time, min | −11.5 (−75.7 to +52.7) | 0.900 | −19.5 (−85.3 to +46.3) | 0.883 |
| Sleep efficiency, points | −2.5 (−16.8 to +11.7) | 0.868 | −4.3 (−18.7 to +10.1) | 0.858 |
| Sleep onset latency, min | +7.8 (−28.4 to +44.0) | 0.603 | +8.4 (−34.4 to +51.2) | 0.598 |
| Wake after sleep onset, min | +3.7 (−56.3 to +63.7) | 0.851 | +11.1 (−49.2 to +71.4) | 0.849 |
| REM latency, min | +3.4 (−117.2 to +124.0) | 0.787 | −0.1 (−125.7 to +125.5) | 0.748 |
| REM sleep, min | +0.6 (−34.0 to +35.3) | 0.862 | +4.2 (−37.2 to +45.7) | 0.830 |
| Light sleep, min | +0.5 (−92.4 to +93.4) | 0.685 | −42.9 (−142.7 to +56.8) | 0.664 |

Bias is the model minus the human scorer; the limits of agreement are the mean ± 1.96 SD of that difference.

The network ensemble is not below the constant guess for the sleep onset latency (above). The small network is not below the constant guess for the sleep onset latency (above) and the minutes of light sleep (above).

Both networks are below the constant guess for the total sleep time, with errors of 22.1 and 26.0 minutes on nights whose median is 379 minutes of sleep. Before the read I expected both to be below the guess for the sleep onset latency as well. That guess failed: both are above it (9.6 and 10.4 minutes against 6.7). Each calls the onset late, by 7.8 and 8.4 minutes on average. The human median is 3.5 minutes on these nights, so one number is hard to beat, and the read adds no rule of unbroken sleep. A report built on these stages should not quote the latency of a night without a rule of its own; I tested no such rule.

The small network is also above the guess for the minutes of light sleep. It calls 9.8 % of the light epochs deep and finds 42.9 minutes too little light sleep a night, which is the other side of its surplus of deep sleep (Section 6). Two guesses held: an error of the total sleep time of 15 to 30 minutes, and wake that is mistaken mostly for light sleep.

Confusions of the network ensemble, in per cent of the epochs of each human stage:

| Human scorer | network ensemble: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 85.5 | 13.6 | 0.1 | 0.8 | 0.855 | 0.747 | 0.797 |
| light | 8.3 | 85.6 | 2.9 | 3.3 | 0.856 | 0.854 | 0.855 |
| deep | 0.6 | 38.3 | 61.0 | 0.1 | 0.610 | 0.807 | 0.695 |
| REM | 2.1 | 12.4 | 0.1 | 85.4 | 0.854 | 0.845 | 0.850 |

Confusions of the small network, in per cent of the epochs of each human stage:

| Human scorer | small network: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 88.9 | 9.8 | 0.2 | 1.0 | 0.889 | 0.714 | 0.792 |
| light | 10.2 | 75.6 | 9.8 | 4.4 | 0.756 | 0.906 | 0.824 |
| deep | 0.7 | 12.0 | 87.1 | 0.2 | 0.871 | 0.635 | 0.734 |
| REM | 2.7 | 10.6 | 0.4 | 86.4 | 0.864 | 0.806 | 0.834 |

The limits of this read: one scoring of one night is not the truth, and scorers differ most at sleep onset; the nights come from one clinic; and these nights were scored for kappa several times while the models were built, although no model was chosen by a quantity of this read.

## 5 Discussion

1. **The level.** Open data and one channel give 0.71 on a clinic never seen, and a table of 6,716 numbers keeps 0.68. These are estimates read once.
2. **What a table costs.** About 0.035 against the network ensemble and about 0.02 against a network of its own size. The table buys auditability and a trivial runtime; whether that is worth 0.02 is a product decision, not a scientific one.
3. **Convention against skill.** Kappa on a new clinic mixes ranking with the clinic's convention for deep sleep. Reporting the area under the curve and a marked oracle line beside kappa tells the two apart, and I recommend it for any cross-clinic claim.
4. **Why the EEG alone cannot fix it.** Per-night amplitude scaling removes the one quantity the scoring manual uses to define deep sleep. Scaling per frequency band, or carrying an absolute amplitude, is the direct test and is not done here.
5. **A body signal as the amount.** The heart rule is free of fitting and of labels. It passed two small pre-stated tests and failed the one large test (Section 4.5), and it is not part of the stager. A body signal can set the amount where an EEG stager is known to under-call deep sleep; I know no label-free sign that tells a user when that is so.
6. **Comparison with published work.** No published figure has my design, so I print no ranking. The figures nearest to it differ in three ways at once. [1] reports 82.0 % accuracy (macro F1 76.9) and 86.2 % (81.7) on two public sets, five stages, by cross-validation inside each set. [2] reports kappa 0.815 on 200 subjects of one public set, five stages, cross-validated inside the set, with more than one channel. [3] was fitted on 15,660 participants of 16 studies, most of them under data-use agreements, and tested on further cohorts. My 0.713 is four classes, one channel, a fit on open corpora of 547 people, and a clinic of referred patients that no fit had held. Four classes are easier than five; an unseen clinic of patients is harder than held-out nights of the fit set; and a fit set thirty times smaller is a handicap I chose.
7. **Human reference.** Between scorers the published agreement is kappa 0.76 for five stages and 0.57 for deep sleep [4, 5]. I have not computed my own figure on the open cohorts that several scorers scored.

**Checks on the result.**

| question | answer |
|---|---|
| Was anything chosen on the test data? | No. Choice is out of fold; the unseen cohort is evaluated once for the picked model. |
| Do views of one night leak between folds? | No; views of a night share a fold. |
| Is the headband figure an estimate? | No. It is out of fold on a fit corpus and is labelled so. |
| Is the deep-sleep rule tuned on the test clinic? | No. Its form was chosen on other clinics and written down before the test clinic's EEG was converted. |
| Does the rule hold with a wearable's pulse? | Not for the amount, on present evidence. |

**The ceiling: agreement between human scorers.** Two trained scorers do not agree fully. A meta-analysis of eleven studies gives an overall five-stage kappa of 0.76 (95 % interval 0.71 to 0.81), with 0.57 for deep sleep and 0.69 for REM [4]. A 72-recording study under the current manual gives the same 0.76 [5]. In a programme with more than 2,500 scorers agreement with the majority score averaged 82.6 % and fell to 67.4 % for deep sleep, where telling N2 from N3 was the particular difficulty [27]. On 57 reference records of that programme a published automated scorer of whole polysomnograms agreed with the expert panel at five-stage kappa 0.70, which its authors place at the level of experienced technicians [35]. These are five-stage figures and mine are four-class, so they are a scale and not a target. They also say where to expect trouble: deep sleep is the stage on which humans agree least after N1, and it is the weak class of the EEG ensemble and of the closed-form stager.

**A device reference.** A dry-electrode EEG headband with its maker's automatic staging reached 83.5 % five-stage accuracy against the consensus of five scorers on 25 subjects, where the five scorers reached 86.4 % against each other [28]. In a six-device comparison a forehead EEG patch led the field at kappa 0.52 for multi-state agreement [29]. My headband figure (Table 2, last column) is out of fold on a fit corpus and is not an estimate, so I draw no ranking from it.

## 6 Limitations

- One clinic challenge set carries the estimate; its population is referred patients.
- The headband evidence is one device model, 128 recordings, out of fold.
- The small network has two blind figures: 0.7015 on the 994 clinic nights (run 99.1f) and 0.7786 on the 730 nights of the restricted family cohort (run 98.6b). The clinic set had been evaluated for the EEG models before, and the family cohort is one cohort from one scoring centre. Neither evaluation selected anything.
- An epoch with half of its inputs missing still receives a stage, and the second pass spreads it over up to 160 neighbours on each side; the blind evaluation charges this to the formula.
- The deep-sleep rule passed two small pre-stated tests (60 and 97 nights) and failed the one large test (730 nights); it is not adopted. Small open test sets can pass a rule that a large cohort does not confirm, and the same caution applies to every figure here that rests on fewer than a hundred nights.
- Four classes only. A frontal pair loses deep sleep against the main derivation of the same recordings. Counted without labels on the fit corpora that carry both views, the feature network's median predicted deep share of sleep is 10.0 % on the frontal pair against 15.1 % on the main view of the high-density set, 4.4 % against 9.5 % on the laboratory view of the headband corpus, and 0.0 % against 4.1 % on its headband view. On the headband's frontal pair 62 % of nights are at 1 % or under, against 35 % on its main view (the two formulas are within about 2 points of the network on every view). These are predicted shares, not true ones; deep recall per view on the open labels has not been read. Every headband figure in this paper therefore names its derivation, and a frontal-pair hypnogram from these stagers should not be read for its amount of deep sleep.
- **In-bed recordings only.** Every fit night and every test night of Sections 4.1 to 4.7 was recorded in bed. On recordings that hold the day as well, the closed-form stager called 31 % of the expert-wake epochs light and the small network 22 % (Section 4.8). No step that finds the time in bed is released here.
- Apart from the cassette recordings of Section 4.8, which are now read, no open corpus remains whose EEG no model of mine has met.
- **Several looks at one test set.** The models and the choices of this paper are the product of several evaluations of the same 994 clinic nights (Appendix A). Each evaluation had its rule written first and was made once, but the nights are the same, and a figure chosen after several looks is somewhat optimistic. I give no correction for it; the ledger lets a reader count the looks.
- **No independent repetition.** One person, working with AI assistance, fitted and scored everything in this paper. The scoring session is kept apart from the fitting session by procedure and by records, not by a second institution. No other group has yet repeated a figure of this paper; the release holds what a repetition needs.
- **Minutes of deep sleep.** Kappa does not say how well a model measures the amount of deep sleep of a night. On the clinic set the network ensemble's count has a mean absolute error of 23.3 minutes a night (central 95 % 21.9 to 24.7) and the small network's 27.2 (25.8 to 28.7), against 29.7 for one constant guess for every night. Both are below the guess, and the 95 % limits of agreement of both are about 120 minutes wide. A second readout takes the minutes from the summed probability of deep sleep and not from the count of deep epochs. Its error is 22.3 minutes for the ensemble (paired difference −1.0, 95 % interval −1.7 to −0.3) and 28.2 for the small network (+0.9, +0.4 to +1.5). The released network line reports its minutes by the summed readout and the small network by the count. The comparison was stated before its read. I made the choice of readout after that read, on the same nights, so 22.3 is not a figure on unseen nights for that choice. The closed-form stager was not read (folder `benchmarks/n3-duration` of the release; batched outputs, run of 5 December 2026).

## 7 Reproducibility

Every run has a pre-statement, script hashes, a dry run under its own tag and a run ledger (Appendix A). Open corpora and licences are in Table 1 and in a supplementary licence table. The closed-form stager can be released whole as a coefficient table with a reference implementation and synthetic test vectors. At publication the coefficient tables, the fitting and scoring code and the fitted network weights are released under open licences. Code is under Apache-2.0; weights, coefficient tables, text and figures are under CC BY 4.0. The attribution notice each fit corpus asks for goes with them. The code that reads each corpus into the common form is in the folder `loader` of the release, from version 0.2.0. Only weights fitted on open nights are released, and no private or restricted recording was loaded to fit them. One qualification: the released small network was fitted in part to the outputs of a teacher whose frozen encoder is an openly licensed pretrained model. Its authors trained that encoder on restricted cohorts (Section 3.4). No recording, no per-night value and nothing from a restricted cohort is released. Nothing is released before publication.

## Acknowledgements

This work exists because other people recorded, scored and shared their data openly. I thank the creators and the participants of: Haaglanden HMC sleep staging database; CAP sleep database; UCD sleep apnoea database; BOAS, the Bitbrain Open Access Sleep dataset; ANPHY-Sleep; Surrey cEEGrid sleep data set; iSLEEPS, first release; iSLEEPS, second release; and of the PhysioNet/Computing in Cardiology Challenge 2018 data, on which the blind estimate is read. Each is cited in the references and listed with its licence in Table 1. The restricted research cohort was used under its data-use agreement and is acknowledged in the wording that agreement asks for.

**Restricted cohorts, used for verification only.** No model in this paper was fitted on this cohort. It was used as a blind test, and only pooled figures are printed. The data came from the National Sleep Research Resource (NSRR): the Cleveland Family Study (CFS). I thank the participants and the investigators.

Citations: Zhang GQ, Cui L, Mueller R, Tao S, Kim M, Rueschman M, Mariani S, Mobley D, Redline S. The National Sleep Research Resource: towards a sleep data commons. J Am Med Inform Assoc. 2018;25(10):1351-1358. doi:10.1093/jamia/ocy064 · Redline S, Tishler PV, Tosteson TD, Williamson J, Kump K, Browner I, Ferrette V, Krejci P. The familial aggregation of obstructive sleep apnea. Am J Respir Crit Care Med. 1995;151(3 Pt 1):682-7. doi:10.1164/ajrccm/151.3_Pt_1.682. Dataset doi:10.25822/jmyx-mz90

Funding statements, as each cohort asks: The Cleveland Family Study (CFS) was supported by grants from the National Institutes of Health (HL46380, M01 RR00080-39, T32-HL07567, RO1-46380). The National Sleep Research Resource was supported by the National Heart, Lung, and Blood Institute (R24 HL114473, 75N92019R002, 75N92025R00007).

## Declarations

- **Authorship.** One author, Michal Planicka.
- **Not a medical device.** These models and formulas do not diagnose or treat any condition and are not FDA or CE cleared. They are for research and personal use only. © 2026 Michal Planicka; text and figures under CC BY 4.0.
- **Use of AI.** The analysis code, the runs and the drafting of this text were done with AI assistance under the author's direction. The author set the questions and the rules, made every decision recorded in the run ledger, and is responsible for the content. No AI system is an author.
- **Competing interests.** None declared.
- **Funding.** The work had no outside funding.
- **Ethics.** I collected no data for this work. It is a secondary analysis of recordings that their creators published for reuse, or that a research resource provides under a data-use agreement. Approval by an ethics board and the consent of the participants were matters for the creators of each corpus, whose publications are cited. I held no key to the identity of any participant and made no attempt to identify one.

## References

1. Supratak A, Dong H, Wu C, Guo Y. DeepSleepNet: a model for automatic sleep stage scoring based on raw single-channel EEG. IEEE Trans Neural Syst Rehabil Eng 2017;25(11):1998-2008. doi:10.1109/TNSRE.2017.2721116
2. Phan H, Andreotti F, Cooray N, Chen OY, De Vos M. SeqSleepNet: end-to-end hierarchical recurrent neural network for sequence-to-sequence automatic sleep staging. IEEE Trans Neural Syst Rehabil Eng 2019;27(3):400-410. doi:10.1109/TNSRE.2019.2896659
3. Perslev M, Darkner S, Kempfner L, Nikolic M, Jennum PJ, Igel C. U-Sleep: resilient high-frequency sleep staging. NPJ Digit Med 2021;4(1):72. doi:10.1038/s41746-021-00440-5
4. Lee YJ, Lee JY, Cho JH, Choi JH. Interrater reliability of sleep stage scoring: a meta-analysis. J Clin Sleep Med 2022;18(1):193-202. doi:10.5664/jcsm.9538
5. Danker-Hopfe H, Anderer P, Zeitlhofer J, et al. Interrater reliability for sleep scoring according to the Rechtschaffen & Kales and the new AASM standard. J Sleep Res 2009;18(1):74-84. doi:10.1111/j.1365-2869.2008.00700.x
6. Imtiaz SA, Rodriguez-Villegas E. A low computational cost algorithm for REM sleep detection using single channel EEG. Ann Biomed Eng 2014;42(11):2344-2359. doi:10.1007/s10439-014-1085-6
7. Rechichi I, Zibetti M, Borzì L, Olmo G, Lopiano L. Single-channel EEG classification of sleep stages based on REM microstructure. Healthc Technol Lett 2021;8(3):58-65. doi:10.1049/htl2.12007
8. Mai X, Song B, Luo M, et al. AISleep: automated and interpretable sleep staging from single-channel EEG data. Patterns (N Y) 2025;6(12):101367. doi:10.1016/j.patter.2025.101367
9. Park K, Hong J, Lee W, Shin HW, Kim HS. DistillSleep: real-time, on-device, interpretable sleep staging from single-channel electroencephalogram. Sleep 2025;48(12). doi:10.1093/sleep/zsaf240
10. Gunnarsdottir KM, Gamaldo C, Salas RM, Ewen JB, Allen RP, Hu K, Sarma SV. A novel sleep stage scoring system: combining expert-based features with the generalized linear model. J Sleep Res 2020;29(5):e12991. doi:10.1111/jsr.12991
11. Lou Y, Caruana R, Gehrke J, Hooker G. Accurate intelligible models with pairwise interactions. Proc 19th ACM SIGKDD Int Conf Knowledge Discovery and Data Mining 2013:623-631. doi:10.1145/2487575.2487579
12. Hinton G, Vinyals O, Dean J. Distilling the knowledge in a neural network. arXiv:1503.02531, 2015
13. Alvarez-Estevez D, Rijsman RM. Inter-database validation of a deep learning approach for automatic sleep scoring. PLoS One 2021;16(8):e0256111.
14. Terzano MG, Parrino L, Sherieri A, et al. Atlas, rules, and recording techniques for the scoring of cyclic alternating pattern (CAP) in human sleep. Sleep Med 2001;2(6):537-553.
15. St. Vincent's University Hospital / University College Dublin Sleep Apnea Database. PhysioNet. doi:10.13026/C26C7D (data record; the archive's standard citation [16])
16. Goldberger AL, Amaral LAN, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet. Circulation 2000;101(23):e215-e220.
17. Maiti S, Sharma SK, Mythirayee S, Rajendran S, Bapi RS. Polysomnography dataset for sleep analysis in ischemic stroke patients. Sci Data 2026;13(1). doi:10.1038/s41597-026-06747-w
18. Mikkelsen KB, Ebajemito JK, Bonmati-Carrion MA, et al. Machine-learning-derived sleep-wake staging from around-the-ear electroencephalogram outperforms manual scoring and actigraphy. J Sleep Res 2019;28(2):e12786. doi:10.1111/jsr.12786
19. Mikkelsen KB, Ebajemito JK, Bonmati-Carrion MA, et al. Surrey cEEGrid sleep data set. OpenNeuro, 2024, version 1.0.0. doi:10.18112/openneuro.ds005207.v1.0.0 (data record, CC0)
20. López-Larraz E, Sierra-Torralba M, Clemente S, et al. The Bitbrain Open Access Sleep (BOAS) dataset. OpenNeuro, 2026, version 1.1.3. doi:10.18112/openneuro.ds005555.v1.1.3 (data record, CC0)
21. Wei X, Avigdor T, Ho A, et al. ANPHY-Sleep: an open sleep database from healthy adults using high-density scalp electroencephalogram. Sci Data 2024;11:896. doi:10.1038/s41597-024-03722-1 (data: Open Science Framework, project r26fh, CC0 1.0)
22. Ghassemi MM, Moody BE, Lehman LH, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018. Comput Cardiol (2010) 2018;45. doi:10.22489/cinc.2018.049
23. Hjorth B. EEG analysis based on time domain properties. Electroencephalogr Clin Neurophysiol 1970;29(3):306-310.
24. Hanley JA, McNeil BJ. The meaning and use of the area under a receiver operating characteristic (ROC) curve. Radiology 1982;143(1):29-36.
25. Saerens M, Latinne P, Decaestecker C. Adjusting the outputs of a classifier to new a priori probabilities: a simple procedure. Neural Comput 2002;14(1):21-41.
26. Cohen J. A coefficient of agreement for nominal scales. Educ Psychol Meas 1960;20(1):37-46. doi:10.1177/001316446002000104
27. Rosenberg RS, Van Hout S. The American Academy of Sleep Medicine inter-scorer reliability program: sleep stage scoring. J Clin Sleep Med 2013;9(1):81-87. doi:10.5664/jcsm.2350
28. Arnal PJ, Thorey V, Debellemaniere E, et al. A dry-EEG headband compared to polysomnography for electroencephalographic signal acquisition and sleep staging. Sleep 2020;43(11):zsaa097. doi:10.1093/sleep/zsaa097
29. Miller DJ, Sargent C, Roach GD. A validation of six wearable devices for estimating sleep, heart rate and heart rate variability in healthy adults. Sensors (Basel) 2022;22(16):6317. doi:10.3390/s22166317
30. Shuai Z, Xu Z, Yang D, Wang W, Yang Y. OSF: on pre-training and scaling of sleep foundation models. International Conference on Machine Learning (ICML), 2026. arXiv:2603.00190 (weights and code under the MIT licence)
31. Vaquerizo-Villar F, et al. An explainable deep learning approach for sleep staging in sleep apnea patients across all age subgroups from pulse oximetry signals. Eng Appl Artif Intell. 2025;162:112562. doi:10.1016/j.engappai.2025.112562
32. Kemp B, Zwinderman AH, Tuk B, Kamphuisen HAC, Oberye JJL. Analysis of a sleep-dependent neuronal feedback loop: the slow-wave microcontinuity of the EEG. IEEE Trans Biomed Eng 2000;47(9):1185-1194. doi:10.1109/10.867928
33. Kemp B. Sleep-EDF Database Expanded, version 1.0.0. PhysioNet, 2013. doi:10.13026/C2X676 (Open Data Commons Attribution Licence v1.0)
34. Vallat R, Walker MP. An open-source, high-performance tool for automated sleep staging. eLife 2021;10:e70092. doi:10.7554/eLife.70092
35. Tripathi A, Nasiri S, Ganglberger W, et al. Automated analysis of the American Academy of Sleep Medicine Inter-Scorer Reliability gold-standard polysomnogram dataset. J Clin Sleep Med 2025;21(11):1821-1829. doi:10.5664/jcsm.11848

## Appendix A. Run ledger, including the failed variants

Every row had its rule written and recorded before the run. Rows marked "development" used nights that had been read before and decide nothing. The formula families are in Appendix B.

| run | date | question | result | outcome |
|---|---|---|---|---|
| 72.11 | 2026-11-15 | a first formula stager, read on a frontal headband | 0.356; the rule asked for 0.50 | not adopted |
| 73.10 | 2026-11-17 | the two-network ensemble (25 and 15 weight files), blind | 0.7132 | ensemble adopted |
| 73.11 | 2026-11-17 | the first formula stager (2,960 coefficients), blind | 0.6594; guard cohort 0.6975 | the formula of that time |
| 74.3b | 2026-11-17 | the guard cohort read again after the repair of its loader | ensemble 0.7021 to 0.7077, feature network 0.7109 to 0.7152 | no decision changed |
| 75.L1b, 75.U1b | 2026-11-18, 11-19 | both members refitted with the clinic set in the fit (fit side only) | decides nothing by its own rule | ensemble unchanged |
| 75.P8 | 2026-11-25 | the two-pass formula (6,716 coefficients), one blind evaluation | 0.6785 against 0.6594, +0.0190 (+0.0153 to +0.0228); guard cohort −0.0060 (−0.0130 to +0.0014) | rule met (its guard clause is on the point difference: not lower by more than 0.010); **closed-form stager adopted** |
| 79.4 | 2026-11-26 | a small head on a frozen open-licence sleep encoder as the teacher | 0.7872 against 0.7275 for the old teacher, fit side | rule met; teacher adopted |
| 79.7 | 2026-11-26 | does the better teacher improve the two-pass formula? | no | rule missed; the formula keeps its form |
| 80.3 | 2026-11-26 | a three-pass formula with the new teacher, one corpus held out whole | not shown better | rule missed |
| 82.2 to 82.10 | 2026-11-26 | why deep sleep fails on an unseen clinic | the formula ranks deep sleep as well as in the fit and the cut fails; only the light-deep boundary is affected; one clinic of eight scores deep sleep as the amplitude rule does | development |
| 83.3 | 2026-11-27 | the small network with the encoder teacher, two clinics held out of every fit (156 recordings) | 0.6753 against 0.6091 for the formula, +0.0662 (+0.0495 to +0.0837) | three rules met |
| 84.2 | 2026-11-27 | the frozen encoder itself as a stager, by channel set (150 nights) | 0.556 to 0.738 as channels are added | information |
| 85.4 | 2026-11-27 | the heart stager sets the deep amount, the EEG ranks | unseen clinic from 0.55 to 0.68 | development; led to 87 |
| 86.3 | 2026-11-27 | the headband corpus held out whole | the small network read below the standing formula | rule missed |
| 87.3 | 2026-11-28 | every corpus held out once in five groups, every teacher free of the group | network minus formula +0.0226 (+0.0173 to +0.0280) on 1,146 recordings; on the headband +0.0121 (+0.0035 to +0.0207); full-amount rule on the network +0.0390 on 506 recordings | four rules met; the full-amount gain rests mostly on one corpus |
| 88.4 | 2026-11-28 | the small network for use, fitted on all eight corpora | no agreement figure was read | model exists |
| 98.1a | 2026-12-01 | a gate on the full-amount rule | −0.0067 without the clinic the rule was shaped on; the mean-amount form +0.0144 there, as information | gate rejected |
| 98.3a | 2026-12-01 | the mean-amount form on a clinic no EEG fit has held (60 nights, 15 adults) | +0.0579 (+0.0400 to +0.0741) | rule met |
| 98.2b | 2026-12-02 | the heart network in place of the heart formula as the source of the amount | rule met narrowly; a look on the new clinic points the other way | the formula stays the source |
| 98.5, 98.5a | 2026-12-02 | the mean-amount form on two further open corpora no EEG fit has held (97 nights, 68 people) | 0.6694 against 0.6558, +0.0136 (+0.0034 to +0.0233); insomnia corpus +0.023, wearable study -0.050; gate +0.030 and upward-only form +0.039 as information | rule met; nothing adopted; the form costs where the heart formula under-calls deep sleep |
| 98.6b | 2026-12-02 | the mean-amount form on a restricted family cohort, blind, scored by the scoring session (730 nights) | −0.0017 (−0.0048 to +0.0011); the network alone 0.7786 | **rule failed; not adopted** |

Rows 86.3 and 87.3 disagree on the headband and both are reported. In run 86.3 the headband corpus was held out as one group with the teacher of that time and the network lost. In run 87.3 the teachers of every variant were free of the held-out group and the network won by a small margin. The second design is the cleaner one; the margin is small enough that I claim no headband advantage for the network.

## Appendix B. Families of the closed-form stager

Each family had a rule written before its run and was fitted three ways (labels, teacher posteriors, equal mix).

| family | what it is | size | outcome |
|---|---|---|---|
| base | 35 inputs, their 5- and 21-epoch means, time of night (109 columns), and all 630 products of two 5-epoch means; one convex fit | 2,960 coefficients | 0.659 blind; the starting point. Fitted to the teacher in place of the labels: +0.006 |
| F1, F1b | the base fitted to full convergence as a control; then a separate penalty strength per group of terms | 2,960 | F1: same stage as the base on 99.94 % of epochs. F1b: −0.005 to 0.000; closed |
| F2 | linear columns plus twelve named inputs one and two epochs before and after, and selected products | about 750 to 1,000 weights, by the strength of the selection (six saved fits) | 0.667 to 0.681, below the base: choosing terms by a rule lost more than it gained |
| F3 | each input may bend at six points (piecewise-linear), with a few products | 1,384 | 0.688 to 0.690; no gain |
| **F4** | **two passes (Section 3.3)** | **6,716** | **+0.030 over the base (0.722); chosen as the one candidate for the blind read** |
| F5 | a chain: per-epoch scores and one 4-by-4 table of stage-to-stage moves, read after a forward and backward sweep | 3,264 | +0.021 with half the coefficients; its fallback form lost up to 0.058 |
| F6 | two small networks on the same inputs: convolutional (4,912 parameters) and bidirectional recurrent (4,652), three seeds | 4,912; 4,652 | 0.735 and 0.749; the recurrent one is the small network of Section 3.4, tested in Sections 4.3 and 4.4 |
| F7 | linear part plus a low-rank second-order term | 7,416 (rank 16 per class) | +0.011; a gain, not the best |
| F8 | only the past: each input smoothed over the last 1 to 120 minutes; can run while the night is in progress | 1,092 | +0.001 against the base with a third of its coefficients; kept as the entry a device can compute live |
| F9 | the second pass as a tree: wake or sleep, REM or not, light or deep | 5,811 | 0.720 against 0.722; rule not met |
| F10 | the second pass with 38 columns that rank each epoch's values within its own night | 7,020 (3,400 in the first pass, 3,620 in the second) | 0.723 against 0.722; rule not met |

All figures in the outcome column except the base's 0.659 are out of fold on the fit corpora: selection figures, not estimates. The single blind evaluation of the chosen family gave 0.679 against 0.659 (+0.019, interval +0.015 to +0.023).

## Appendix C. The 35 inputs and the columns of the closed-form stager

**Spectrum.** Per second, a 2 s Hann window centred on the second gives power in 0.5 Hz bins from 0.5 Hz up to, not including, 45 Hz. Six bands: delta 0.5 to 4 Hz, theta 4 to 8 Hz, alpha 8 to 11 Hz, sigma 11 to 16 Hz, beta 16 to 30 Hz, gamma 30 to 45 Hz. An epoch needs 15 measured seconds for a spectral value and half of its samples for an event value; otherwise the value is missing. No input carries the unit of the signal: shares, ratios and frequencies need no scale, a log power has the night's median of that input subtracted, and the event detectors run on the night divided by its own median absolute amplitude.

**The 35 inputs, per 30 s epoch.**

| no. | input | definition |
|---|---|---|
| 1 to 6 | log band power (six bands) | mean over the epoch's seconds of log10 band power, minus the night's median |
| 7 to 12 | spread of band power (six bands) | standard deviation over the epoch's seconds of log10 band power |
| 13 to 18 | band share (six bands) | share of the band in the 0.5 to 45 Hz power of the epoch's mean spectrum |
| 19 to 21 | three band ratios | log10 of delta over beta, theta over alpha, delta over theta (mean spectrum) |
| 22 | activity | log10 of the 0.5 to 45 Hz power, minus the night's median |
| 23 | mobility | sqrt(sum f² P / sum P), in Hz, from the spectrum |
| 24 | complexity | sqrt(sum f⁴ P / sum f² P) divided by the mobility |
| 25 | spectral edge | the lowest bin at which the summed power reaches 95 % of the band's power, in Hz |
| 26 | spectral entropy | Shannon entropy of the bin shares, divided by the logarithm of the number of bins |
| 27 | alpha seconds | share of the epoch's seconds that carry alpha |
| 28 | slow-wave share | share of the epoch inside slow waves |
| 29 | spindle count | spindles in the epoch |
| 30 | spindle rate | spindles per measured minute |
| 31 | long slow waves | isolated long slow waves in the epoch (count) |
| 32 | eye movements | eye-movement events read from the same channel (count) |
| 33 | high-frequency power | log10 of the epoch's 30 to 45 Hz power over the night's median |
| 34 | arousal | 1 when an arousal starts in the epoch |
| 35 | measured share | share of the epoch's samples that were measured |

Activity, mobility and complexity are the Hjorth parameters computed from the spectrum, not from sample differences, because the fit pools recordings from 128 to 512 Hz.

**Columns of the first pass (811).** (a) 109 linear columns: the 38 input columns of the feature network (the 35 inputs, the position in the night, the share of missing signal and a presence flag), the means of the 35 inputs over 5 and over 21 neighbouring epochs, and time of night (38 + 35 + 35 + 1 = 109). (b) 630 products: every unordered pair of the 35 five-epoch means, squares included (35 × 36 / 2 = 630). (c) 72 context columns of twelve inputs: the value one and two epochs before and after (4 × 12 = 48) and the two first differences, to the epoch before and to the epoch after (2 × 12 = 24). The twelve inputs, fixed before any fit (run 75.5g): the log band powers of delta, theta, alpha, sigma and beta; mobility; spectral edge; slow-wave share; spindle rate; eye movements; high-frequency power; and the delta over beta ratio.
