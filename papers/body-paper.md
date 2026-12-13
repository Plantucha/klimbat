# Klimbat Body: two body signals, no fitted fusion. Sleep staging from a heart signal and a pulse oximeter, on open data, with the failures reported

Michal Planicka (ORCID 0009-0008-3501-3596), Tepna project

*Klimbat, the name of this set of small sleep stagers, is the Czech word for "to nod off".*

DOI of this paper, all versions: [10.5281/zenodo.24862625](https://doi.org/10.5281/zenodo.24862625). Code, formulas and network weights: [10.5281/zenodo.24862629](https://doi.org/10.5281/zenodo.24862629). This is version 11, of 13 December 2026, and it goes with version 0.4.6 of the code; the earlier versions are listed on the page of that DOI.

## Summary in plain words

A sleep tracker without brain electrodes has to guess the sleep stage from the body. I built two such stagers from openly licensed recordings only: one reads the heart (an ECG lead with a breathing belt), the other a finger oximeter (oxygen saturation and pulse rate). This paper asks what happens when a device has both.

The answer is simple. Averaging the two stagers' outputs, with no extra model, improves agreement with human scorers by about 0.03 kappa (measured before the final refit of the heart models) on 994 clinic nights that neither stager had seen. A single model trained on all signals together did worse, because few open recordings carry every signal. A version for a ring alone, which takes the heartbeat from the finger pulse, looked very good on 66 open nights and then failed on 2,029 unseen nights. I report that failure, and the other ideas that did not work, with the same care as the result.

After the release I read the same average on 14,453 nights of five research cohorts. There it did no better than the heart stager alone, and on one cohort it was clearly worse. The gain from a second sensor is therefore a result for one clinic. It is not a general one.

## Terms used in this paper

- **Ensemble.** A finished stager: one model, or the average of a few models, that turns a night's signal into a stage for every 30 s.
- **Four classes.** Wake, light sleep (N1 and N2), deep sleep (N3) and REM. N1 is not given apart: it is the stage on which human scorers agree least (kappa 0.24 in a meta-analysis [S1]), and most sleep trackers for home use report these four classes.
- **Kappa.** Cohen's kappa: agreement with the human scorer beyond chance; 0 is chance, 1 is full agreement.
- **Fit side, out of fold.** Scores on the open recordings used for fitting, each night scored by a model that did not see that person. These figures guided choices and are not estimates.
- **Blind.** Scores on recordings that no model saw, evaluated once per question by a separate scoring session that fitted nothing. These are the estimates.
- **Closed-form stager, formula.** A stager that is a table of coefficients and a fixed piece of arithmetic, with no neural network.

## Abstract

**Background.** Devices worn in sleep rarely carry one sensor. A chest strap with a finger or ring oximeter, or a ring that measures pulse and oxygen saturation, gives two body signals. How much the second signal adds to sleep staging, and how the two should be combined, is usually answered inside one restricted cohort and with a fused model.

**Methods.** All models were fitted on openly licensed corpora only. A heart ensemble (one ECG lead with a breathing belt) and an oximetry ensemble (1 Hz oxygen saturation and pulse rate) were each built on their own list of open nights. The body ensemble is the equal-weight mean of their posteriors; nothing is fitted for it. The same mean was formed for two closed-form stagers that are coefficient tables. Each alternative (a network fed all signals together, a waveform member, a pulse-wave heart member for a ring-only device, a motion block, more fit corpora) was tested under a rule written before its run. A separate scoring session, which fitted nothing, scored 994 unseen clinic nights once per question.

**Results.** On the unseen clinic nights, with each night scored alone, as a user scores it, the released body ensemble scores kappa 0.5551 (four classes; central 95 % 0.5452 to 0.5653). A chest strap has no breathing belt: the strap ensemble with the oximetry ensemble scores 0.5373 scored alone (0.5272 to 0.5475), 0.018 below the body ensemble and above both of its members. The other clinic figures come from the first scoring, in padded batches. There the released body ensemble, with the heart members refitted on twelve corpora, scores 0.5585 and the formula body ensemble 0.4614. With thirteen heart corpora the body ensemble scored 0.560: +0.031 over its heart member (95 % interval +0.026 to +0.036) and +0.050 over the oximetry ensemble. The formula body ensemble scored 0.463, +0.030 over the better formula. The gains over the members were measured with the thirteen-corpus heart members; the refitted members alone were not evaluated in these pairs. A single network fed heart, belt and oximetry inputs together was worse than the plain mean by 0.040 on the fit side. Adding the ECG waveform to the heart member raised the heart ensemble by 0.013 but did not raise the body ensemble (−0.002). A ring-only variant, with the heart member fed beats from the finger pulse wave, gained 0.079 on 66 held-out open nights. It then failed on 2,029 blind nights, where it scored below the oximetry network alone. Motion added nothing to a sequence network on 193 watch nights (+0.0002). On 14,453 nights of five restricted research cohorts, read once after the release with each night scored alone, the body ensemble scores 0.5581 (central 95 % 0.5551 to 0.5611). That is 0.0025 below its heart member (0.0009 to 0.0041 below) and 0.077 above the oximetry ensemble. It is above the heart member on three cohorts and below it on two, by 0.046 on one.

**Conclusions.** On the clinic set a second body signal is worth about 0.03 kappa (measured with thirteen heart corpora) with no fitted fusion, for networks and for coefficient tables alike. On five restricted research cohorts the same mean did not beat its heart member, so the gain is not general. The plain mean beat the fitted fusion because each member keeps its own larger list of fit nights. A fit-side gain on a few dozen nights of one laboratory family did not survive a blind evaluation; I report it as it fell.

## 1 Introduction

Sleep staging without an electroencephalogram relies on what the body does while the brain changes state: the heart slows and steadies, breathing becomes regular, oxygen saturation drifts and recovers. Each of these is recorded by a cheap sensor, and consumer devices combine several. Validation studies of such devices against the sleep laboratory report four-class agreement that is modest and varies widely between devices. In one side-by-side study of six devices, four-class agreement with the laboratory ran from kappa 0.20 to 0.52 [D1] (Table 1).

**Table 1. Published validations of consumer devices against the sleep laboratory (figures as each abstract states them).**

| ref | devices | sample | staging figure |
|---|---|---|---|
| [D1] | six wearables side by side: three wrist devices, a ring, a wrist strap and a forehead EEG patch | 53 healthy adults, one laboratory night | agreement with the laboratory over wake and the sleep stages: kappa 0.20, 0.25 and 0.28 for the three wrist devices, 0.43 for the ring, 0.44 for the strap, 0.52 for the forehead device |
| [D2] | one multi-sensor wristband | 44 adults, one laboratory night | per-stage epoch accuracy in the main group: 0.81 light, 0.49 deep, 0.74 REM; deep sleep under-estimated by 24 minutes |
| [D3] | a ring: movement, pulse-derived autonomic features, circadian features | 440 nights of 106 people, five-fold cross-validation | four-class accuracy 79 % (57 % from movement alone) |

None is like for like with my figures: the samples are mostly healthy adults, and [D3] is tested by cross-validation inside its own data. The table shows the range a reader meets: four-class kappa from 0.2 to about 0.5 for body-worn devices in an independent comparison.

Two questions follow for anyone building such a stager. What is a second signal worth, measured on people and clinics the model never saw? And how should two signals be combined: by one model that reads everything, or by two models that each read one signal?

The common answer to the second question is a fused model, fitted on a large restricted cohort in which every night carries every signal. I did not take that route: I fit on openly licensed data only, and open nights that carry an ECG, a belt and an oximeter together are few. This constraint turned into the main finding. Two single-signal models, each fitted on every open night that carries its signal, averaged with equal weight, beat a single model fitted on the smaller set of nights that carry everything.

The paper also reports, at the same level of detail, the combinations that failed:

- a waveform member that helped the heart ensemble and not the pair;
- a ring-only body ensemble that looked excellent on held-out open nights and failed blind;
- a motion channel that gave nothing once the model had a sequence part;
- more fit data that lowered the score.

## 2 Data

**Fit corpora.** Heart ensemble: 686 nights of 13 open corpora in the experiments, and 630 nights of twelve in the released models (section 4.1). Oximetry ensemble: 321 nights of six open corpora. Five corpora are in both lists. Of their nights, 267 carry both ensembles' posteriors and give the fit-side figures of this paper; 419 further nights carry the heart ensemble only and 64 the oximetry ensemble only. The stored oximetry posteriors cover 331 nights, ten more than the 321 of the fit list. Licences and records are listed in Table 1 of the two companion papers.

**Blind test.** The data of "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 [T1]: its 994 training recordings with public labels, 994 referred patients with one night each, called the clinic challenge set below. No model was fitted on it for these ensembles. For the ring-only question: 2,029 nights of a restricted research cohort with a finger pulse wave, never fitted, scored by the separate scoring session. Only pooled figures of that cohort are printed here; its per-night values are not published, as its data-use agreement requires.

**Restricted cohorts (added 6 December 2026).** Five cohorts of the National Sleep Research Resource: the Sleep Heart Health Study (visits 1 and 2), the Multi-Ethnic Study of Atherosclerosis, the Cleveland Family Study and the Osteoporotic Fractures in Men Study; 14,453 nights of 11,182 persons carry both signals (Section 4.7). No released model was fitted on them. They are held under data-use agreements; only figures of the pool and of each whole cohort are printed, no value of a night, and the scoring session made the read. They are cited in the Acknowledgements.

**Other sets.** Two open corpora with a finger pulse wave (66 nights), held out whole for the ring-only question; two open watch corpora (193 nights) for the motion question.

## 3 Methods

### 3.1 The members

*Heart ensemble.* A whole-night sequence network on 361 per-epoch inputs from one ECG lead and a breathing belt, averaged with a second network on the 1 Hz series of heart rate, beat amplitude and breathing effort (kappa 0.530 blind with thirteen corpora). It was not evaluated alone after the refit. A later ensemble adds a small network on the ECG waveform (0.5429; 0.5375 as released). *Oximetry ensemble.* The same kind of sequence network on 256 per-epoch features of 1 Hz oxygen saturation and pulse rate, averaged with a network on the raw 1 Hz series (0.510). *Closed-form stagers.* For each signal a two-pass multinomial formula, a coefficient table with no network (heart 0.4325, and 0.4303 as released; oximetry 0.402). Details are in the companion papers.

### 3.2 The body ensemble

For each epoch, the body ensemble's posterior is the arithmetic mean of the heart ensemble's and the oximetry ensemble's posteriors, and the stage is its largest entry. No weight, temperature or bias is fitted. The formula body ensemble is the same mean of the two closed-form stagers. A night that lacks one signal keeps the other member's stages; this fallback is a rule for use and was not scored here.

### 3.3 Alternatives tested

1. **A joint network**: one sequence network fed the heart, belt and oximetry inputs together, with presence flags (run 95.5).
2. **The waveform heart member inside the body ensemble** (run 95.9).
3. **A ring-only body ensemble**: the heart network fed beat times detected in the finger pulse wave in place of ECG beats, averaged with the oximetry ensemble (runs 96.1, 96.2); and the same network refitted on pulse-beat nights (run 97.3).
4. **A motion block** for wrist devices, added to a pulse-rate network (run 97.1).
5. **One more open clinic corpus** (285 apnoea-clinic recordings) added to both fit lists (run 95.2).

### 3.4 Protocol and statistics

Every alternative had a written rule (a minimum kappa difference with its interval clear of zero), an expectation and script hashes, committed before its run. Each question had one evaluation. The session that fitted the models loaded no label of a blind recording, and a separate scoring session, which fitted nothing, made each blind evaluation. Blind here means that no fit loaded a label of the cohort. It does not mean that the cohort was scored once: the clinic set was scored for more than one result. Appendix A lists the reads up to 3 December 2026; each later read is named where its figure is printed, and the release holds the texts of the later reads in its folders `pre-statements` and `benchmarks/n3-duration`. Cohen's kappa [T2] on the argmax, four classes (wake, light, deep, REM), pooled over epochs; paired bootstrap over subjects, 1,000 resamples, 95 % percentile intervals. Fit-side figures are out of fold with folds grouped by subject, and are selection figures, not estimates. Every figure scores every epoch that carries a human stage. The released code can mark an epoch with no measured value as not scored; no figure of this paper applies that marker. The limit test of the marker read the heart line, the strap line and the oximeter line on the clinic set and raised no figure there; the body mean was not read with the marker. **Many tests.** This paper reports many pre-stated tests on few test sets. Each interval is a 95 % interval for its own test, and I apply no correction for the number of tests. Among so many tests some intervals will exclude zero by chance, so a difference that passes its rule narrowly should be read with that in mind. The run ledger (Appendix A) lets a reader count the tests.

## 4 Results

### 4.1 The body ensemble

**Table 2. Blind, 994 clinic nights, four classes.** The first six rows are the experiment, with thirteen heart corpora. The last two rows are the released models.

| model | kappa | body ensemble minus it (95 % interval) |
|---|---|---|
| heart ensemble (features and 1 Hz tracks) | 0.5297 | +0.0306 (+0.0255 to +0.0357) |
| oximetry ensemble | 0.5104 | +0.0499 (+0.0435 to +0.0561) |
| **body ensemble: plain mean of the two** | **0.5603** | |
| heart formula | 0.4325 | +0.0301 (+0.0254 to +0.0348) |
| oximetry formula | 0.4018 | +0.0608 (+0.0552 to +0.0667) |
| **formula body ensemble** | **0.4626** | |
| **released body ensemble (heart member refitted on twelve corpora)** | **0.5585** | |
| **released formula body ensemble (heart formula refitted on twelve corpora)** | **0.4614** | |

The gain is the same size for networks and for coefficient tables: 0.030 over the better member. On the fit side (267 open nights that carry both signals) the body ensemble scored 0.5690 against 0.5557 for the heart feature network, a gain of 0.0133 (interval +0.0043 to +0.0226) (run 95.3a). Here the blind gain was larger than the fit-side one, the reverse of what I saw for most single-line changes.

**The released models.** One heart corpus states no terms for its data, so I refitted the heart models on the other twelve (run 99; the companion ECG paper gives the detail). The scoring session evaluated each refit once on the same 994 nights. The body ensemble with the refitted heart member scores 0.5585, lower by 0.0018 (interval 0.0007 to 0.0029). The formula body ensemble scores 0.4614, lower by 0.0013 (interval −0.0034 to +0.0009, which includes zero). The oximetry members are unchanged. The comparisons of this paper were run with thirteen heart corpora, and I did not repeat them.

**Table 3. The same pairs on the fit side: 267 open nights that carry both signals, out of fold (selection figures).**

| model | kappa | pair minus it (95 % interval) |
|---|---|---|
| heart feature network | 0.5557 | +0.0133 (+0.0043 to +0.0226) |
| oximetry feature network | 0.4911 | +0.0779 (+0.0648 to +0.0907) |
| plain mean of the two | 0.5690 | |
| heart formula | 0.4406 | +0.0346 (+0.0243 to +0.0455) |
| oximetry formula | 0.4313 | +0.0439 (+0.0326 to +0.0553) |
| plain mean of the two formulas | 0.4752 | |

Before the network pair was read I expected +0.02 to +0.04 on the fit side and got +0.013, at the low edge; the blind gain (+0.031) was inside the expected range.

**Table 4. Per-class figures of the same blind evaluation.** The heart row is the present heart ensemble, which includes the waveform member; it is not the earlier heart member that the body ensemble averages. Rows marked released are the models refitted on twelve corpora, each evaluated once in run 99; their per-night quartiles were not computed in that evaluation; Section 4.6 prints per-night quartiles from the later read.

| model | per-night kappa, quartile / median / quartile | recall W / L / D / R | precision W / L / D / R |
|---|---|---|---|
| heart ensemble (with waveform member), thirteen corpora | 0.428 / 0.545 / 0.642 | 0.727 / 0.799 / 0.528 / 0.602 | 0.636 / 0.763 / 0.646 / 0.794 |
| oximetry ensemble | 0.382 / 0.510 / 0.616 | 0.696 / 0.738 / 0.642 / 0.576 | 0.622 / 0.772 / 0.531 / 0.676 |
| body ensemble, thirteen heart corpora | 0.439 / 0.565 / 0.661 | 0.818 / 0.758 / 0.584 / 0.616 | 0.596 / 0.794 / 0.639 / 0.800 |
| formula body ensemble, thirteen heart corpora | 0.340 / 0.462 / 0.563 | 0.646 / 0.760 / 0.573 / 0.461 | 0.562 / 0.740 / 0.567 / 0.693 |
| heart ensemble, released | not computed | 0.7194 / 0.7948 / 0.5477 / 0.5873 | 0.6331 / 0.7616 / 0.6315 / 0.7935 |
| body ensemble, released | not computed | 0.8188 / 0.7611 / 0.5760 / 0.6070 | 0.5945 / 0.7914 / 0.6459 / 0.8054 |
| formula body ensemble, released | not computed | 0.6497 / 0.7581 / 0.5774 / 0.4524 | 0.5599 / 0.7398 / 0.5664 / 0.6881 |

The two members fail differently, which is why their mean helps. The heart ensemble calls deep sleep sparingly (recall 0.53, precision 0.65); the oximetry ensemble calls it generously (0.64, 0.53). The body ensemble lands between them on deep sleep and gains most on wake: it finds 82 % of wake epochs against 73 % and 70 %. Its REM calls are right 80 % of the time. These per-class figures come from one descriptive evaluation by the scoring session, made after the models were fixed; it selected nothing. The heart row is the present heart ensemble, which includes the waveform member (0.5429); the body ensemble's own heart member is the earlier ensemble (0.5297), which was not in the per-class evaluation. The released refits are close to these figures. The released body ensemble finds 82 % of wake epochs, and its REM calls are right 81 % of the time. The released heart ensemble has deep-sleep recall 0.55 and precision 0.63.

![per-class](figs/perclass-fig.png)

**Figure 1. Recall (circles) and precision (squares) per class on the 994 unseen clinic nights, for seven of the released models and means.** Deep sleep and REM are the hard classes for the models without EEG; the heart formula loses most in REM recall. The points are those of the batched scoring of the per-class table; for nights scored alone a point moves by 0.006 at most.

### 4.2 A fitted fusion lost to the plain mean

One network fed all inputs scored 0.5294 out of fold against 0.5690 for the plain mean of the two single networks on the same 267 nights: −0.0396 (interval −0.0498 to −0.0298). The joint network can only be fitted on nights that carry every signal, about 215 per fold. Each single network is fitted on its own longer list (the heart network saw about 550 nights per fold). The joint network was also below the heart network alone on these nights (0.5294 against 0.5557). With open data, breadth per signal was worth more than a learned interaction between signals.

*One network for any subset of the signals (added 12 December 2026).* The joint network above could use only the nights that carry every signal. A second network was fitted on the union of both fit lists, 750 nights. During the fit a night with both groups of signals was shown whole, without the oximeter, or without the heart and belt, one third each, so that the network learned to stage from whichever group is present. The rule was written first; the network has one seed; every figure is out of fold on the fit corpora and is a selection figure. With all signals it scored 0.5686 against 0.5690 for the plain mean on the same 267 nights (−0.0004, interval −0.0082 to +0.0083): the loss of the joint network was gone, and there was no gain. With the oximeter alone it scored 0.4809 against 0.4784 for the oximetry network on 331 nights (+0.0025, −0.0080 to +0.0129). With the heart and belt alone it scored 0.5455 against 0.5604 for the heart network on 686 nights (−0.0149, −0.0201 to −0.0097). The rule closed the route on that last figure, so nothing was read blind and the two separate stagers stay. Hiding signals in the fit repaired the joint network when both signals are present; it did so at a cost for the user who has the heart signal alone.

### 4.3 A better heart member did not make a better pair

The waveform network raised the heart ensemble from 0.5297 to 0.5429 blind (+0.0131, interval +0.0064 to +0.0198). The body ensemble built with that heart member scored 0.5582 against 0.5603 (−0.0021, interval −0.0064 to +0.0021) and was not adopted. My expectation (+0.005 to +0.015) was wrong. One possible explanation, not tested: what the waveform adds to beat features overlaps with what the oximeter already adds.

### 4.4 A ring-only body ensemble: a fit-side gain that did not survive

A ring measures a pulse wave and oxygen saturation at one site. If beat times from the pulse wave can stand in for ECG beats, a ring alone has both members.

On two open corpora held out whole (66 nights), they could: the heart network scored 0.4508 from ECG beats and 0.4417 from pulse beats (−0.0090, interval holds zero). The mean of the pulse-fed heart network and the oximetry ensemble scored 0.4598 against 0.3803 for the oximetry ensemble alone: +0.0794 (interval +0.0570 to +0.1006) (run 96.1a).

On 2,029 blind nights it failed. The pulse-fed pair scored 0.4072, below the oximetry network alone at 0.4236 (the feature network of the oximetry ensemble), and the pulse-fed heart network was 0.092 below the ECG-fed one. On the same nights the ECG-fed heart member added +0.033 to the oximetry network, so the pair itself held; the pulse beats did not (run 96.2a).

A label-free check found the cause in the signal. On the open nights 98.8 % of the pulse detector's beats matched an ECG beat, with a 6 ms interval error; on the blind cohort 94.1 % matched, with a wider tail of errors. Sampling rate and number format were ruled out (run 96.4). Refitting the heart network on pulse-beat nights gave no improvement (+0.0032, interval −0.0210 to +0.0247) (run 97.3a).

Published networks that read the raw finger pulse wave report four-class kappa from 0.54 on clinic patients [P1] to 0.75 on restricted research cohorts [P2], so the pulse wave itself is not the obstacle. My pulse route reduces the wave to beat times with a detector tuned on open recordings, and that reduction is what failed.

I draw two lessons. A pulse wave is a heart source only as good as its beat detection on that recording chain, and open finger-pulse recordings are cleaner than the blind cohort's. And 66 held-out nights of one laboratory family, with an interval far from zero, were not evidence about another cohort.

### 4.5 Motion, and more data

Motion: on 193 nights of two watch corpora the sequence network with the motion block scored 0.5655 against 0.5653 without it (+0.0002, interval −0.0107 to +0.0110) (run 97.1a). An earlier tree model without a sequence part had gained 0.025 from the same block. Once a model reads the night as a sequence, pulse rate carries what motion told the tree.

More data: adding 285 recordings of one more open apnoea-clinic corpus to the fit lists lowered the out-of-fold score of both ensembles (heart −0.025, oximetry −0.036); it is not used (run 95.2).

![combinations](figs/body-fig-combinations.png)

**Figure 2. The tested combinations, with their 95 % intervals.** The more-data test of Section 4.5 is not drawn. Blue: read once on unseen nights. Grey: out of fold on open nights. The two ring rows are the same construction on 66 held-out open nights and on 2,029 blind nights; the blind row is drawn without its interval. Every row is from the experiments with thirteen heart corpora, before the refit on twelve.

### 4.6 A strap with an oximeter, nights scored alone, and intervals (added 6 December 2026)

Each read below was stated in a text written first; the text was time-stamped and published before the scoring session ran the read (repository, folder `pre-statements/`, with the results as they fell). The interval is the central 95 % of the pooled kappa over nights drawn again 2,000 times. The per-night figures use the 993 nights that have more than one human class. No read of this section selected a model, a member or a setting: each reports a figure of models fixed before it.

*A chest strap with an oximeter.* The pair is the plain mean of the strap ensemble (the heart ensemble without the breathing belt, companion ECG paper) and the oximetry ensemble, formed as the body ensemble is formed. Before the read I expected a kappa between 0.53 and 0.55, below the body ensemble and above both members. One read, in the batched scoring of this paper:

| | Pooled kappa | Central 95 % |
|---|---|---|
| strap ensemble with oximetry ensemble | 0.5388 | 0.5288 to 0.5489 |
| minus the body ensemble (0.5585) | −0.0197 | −0.0262 to −0.0140 |
| minus the strap ensemble (0.5162) | +0.0226 | +0.0189 to +0.0267 |
| minus the oximetry ensemble (0.5104) | +0.0284 | +0.0238 to +0.0328 |

The breathing belt is worth 0.020 in the pair. Each device adds to the other: the oximeter gives a strap wearer 0.023, and the strap gives an oximeter wearer 0.028. These gains are for the released members, on one clinic's nights.

*Every night scored alone.* The feature networks of the members scored each clinic night by itself, with no label read, and each ensemble was formed again as released. One read for each:

| Ensemble | In padded batches | Each night alone | Central 95 % of the alone figure | Alone minus batched (central 95 %) |
|---|---|---|---|---|
| body ensemble | 0.5585 | 0.5551 | 0.5452 to 0.5653 | −0.0034 (−0.0042 to −0.0028) |
| strap ensemble with oximetry ensemble | 0.5388 | 0.5373 | 0.5272 to 0.5475 | −0.0015 (−0.0021 to −0.0009) |

Before the read I expected a difference within 0.005 and no common direction. The size held. The direction did not: all ensembles read lower when a night is scored alone, each with an interval wholly below zero. The body figure of this paper was therefore higher than what the released files give for a single night, by 0.003. I did not examine why the padding raised kappa. The figures to quote are 0.5551 for the body ensemble and 0.5373 for a strap with an oximeter; their difference, 0.018, is close to the 0.020 of the batched scoring. The gains over the members reported in Section 4.1 were measured in the batched scoring, and I did not repeat them.

*Intervals of the batched figures.* Body ensemble 0.5585 (0.5488 to 0.5684); formula body ensemble 0.4614 (0.4516 to 0.4707). Kappa per night has the quartiles 0.436, 0.560 and 0.658 for the body ensemble and 0.341, 0.461 and 0.565 for the formula body ensemble.

### 4.7 Five restricted research cohorts: the gain did not carry (added 6 December 2026)

The clinic set is one population. After the release I asked the scoring session for one read of the released body ensemble on five cohorts of the National Sleep Research Resource: the Sleep Heart Health Study (visits 1 and 2), the Multi-Ethnic Study of Atherosclerosis, the Cleveland Family Study and the Osteoporotic Fractures in Men Study. No released model was fitted on any night of these cohorts. Earlier models had been scored on them (companion papers); the body ensemble had not. The text with the rule and my expectations was time-stamped and published before the read, and the result is beside it as it fell (repository, folder `pre-statements/`). Each night was scored alone, as a user scores it. The interval is the central 95 % of the pooled kappa over persons drawn again 2,000 times inside each study. The pool has 11,182 persons and 14,453 nights that carry both signals.

| Cohort | Nights | Body ensemble | Heart member | Oximetry ensemble | Body ensemble minus heart member (central 95 %) |
|---|---|---|---|---|---|
| Sleep Heart Health Study, visit 1 | 5,134 | 0.6070 | 0.5955 | 0.5400 | +0.0115 (+0.0093 to +0.0136) |
| Sleep Heart Health Study, visit 2 | 2,650 | 0.5575 | 0.5651 | 0.4872 | −0.0077 (−0.0105 to −0.0049) |
| Multi-Ethnic Study of Atherosclerosis | 2,029 | 0.5178 | 0.5565 | 0.4116 | −0.0456 (−0.0500 to −0.0409) |
| Cleveland Family Study | 730 | 0.6918 | 0.6777 | 0.5974 | +0.0141 (+0.0089 to +0.0194) |
| Osteoporotic Fractures in Men Study | 3,910 | 0.4996 | 0.4919 | 0.4264 | +0.0040 (+0.0007 to +0.0072) |
| **All five** | 14,453 | 0.5581 (0.5551 to 0.5611) | 0.5584 | 0.4811 | −0.0025 (−0.0041 to −0.0009) |

The nights are those of the body ensemble. Each member's own column is on that member's nights, a few more (14,492 for the heart member, 14,461 for the oximetry ensemble); the differences are paired on the 14,453.

Before the read I expected the body ensemble above both members, a pooled kappa between 0.57 and 0.60, and the smallest gain on the multi-ethnic cohort. Two of the three were wrong. On the pool the body ensemble is 0.0025 below its heart member, with the interval wholly below zero, and it reads 0.5581. It is above the heart member on three cohorts, by 0.004 to 0.014, and below it on two: by 0.008 and by 0.046. The third held in direction and not in size: the multi-ethnic cohort has no small gain, it has the loss of 0.046. Against the oximetry ensemble the mean is higher on every cohort, by 0.067 to 0.106 (0.077 on the pool).

The loss is largest where the two members are furthest apart: on the multi-ethnic cohort the oximetry ensemble is 0.145 below the heart member, against 0.02 on the clinic set. The distance does not order the other cohorts, though. On the Cleveland cohort and on visit 2 of the Sleep Heart Health Study the members are 0.080 and 0.078 apart, and the mean gains 0.014 on the first and loses 0.008 on the second. I did not examine the cause, and I changed no weight.

By class, on the pool, the mean still does what it did on the clinic set: recall of deep sleep rises from 0.451 for the heart member to 0.554, and recall of REM from 0.542 to 0.611. Recall of wake falls from 0.703 to 0.654, and light sleep is unchanged (0.832 and 0.828). On these cohorts the loss in wake offsets the gain in deep sleep and REM.

The same read gave the padded-batch figures for comparison. Scored in batches, the body ensemble reads 0.5551 on the pool, 0.0030 lower than scored alone (0.0028 to 0.0032). On the clinic set the difference had the other sign (Section 4.6). The effect of the padding has no fixed direction; it depends on which nights share a batch.

What this changes: the gain of 0.03 in Section 4.1 is a result for one clinic's nights. On five further cohorts an equal-weight mean of a heart member and an oximetry ensemble is as good as the heart member on the whole and can be clearly worse where the oximetry ensemble is weak. A wearer of both devices should not count on the mean being the better of the two.

*By apnoea severity, sex and age (added 13 December 2026).* Two further reads on the same nights and the same stored outputs ask whether the pooled figures hide a dependence on the sleeper. Each was stated in a text that was time-stamped before the read (repository, folder `pre-statements/`, `2026-12-12-kappa-by-apnoea-severity` and `2026-12-13-kappa-by-sex-and-age`). Every difference is taken inside a cohort, and the cohorts are then averaged with their nights as weights; the interval is the central 95 % over persons drawn again 2,000 times. For the body ensemble: nights with an apnoea-hypopnoea index of 30 and over against nights under 5, −0.0472 (−0.0563 to −0.0388); women against men, on the four cohorts that enrolled both, +0.0396 (+0.0338 to +0.0455), where I had expected a difference inside ±0.03; nights at 65 and over against nights from 18 to under 65, on the four cohorts that hold both, −0.0468 (−0.0527 to −0.0413). Pooled over the five cohorts the ensemble falls from 0.6580 on nights under 50 to 0.4908 at 75 and over; that pooled fall mixes age with cohort. The figures of the heart and oximetry ensembles are in the companion papers; the body ensemble loses the least with age of the four released lines. These are differences between groups, not effects of apnoea, sex or age: inside a cohort the older nights and the nights of men also have more apnoea, and I made no joint model. Disturbed sleep and older sleep are also harder for the human scorer, so a part of each difference can be disagreement of the reference with itself.

### 4.8 The figures of a sleep report (added 13 December 2026)

Kappa asks whether each 30 seconds has the right stage. A sleep report gives other figures: the sleep time of the night, the time to fall asleep, the wake in the night, the time to the first REM sleep. One read gives the error of seven such figures on the 994 clinic nights, and the table of confusions. It was stated in a text that was time-stamped before the scoring session ran it (repository, `pre-statements/2026-12-13-night-statistics-clinic-set.md`, with the result beside it; protocol and script in `benchmarks/night-statistics`). No model ran: the read used the stored outputs of 5 December 2026, from the scoring in padded batches. Each quantity is counted on the epochs that carry a human stage, for the human scorer and for the model alike. Sleep onset is the first epoch of sleep, with no rule of persistence. The error is the mean absolute error over nights, with the central 95 % over nights drawn again 2,000 times. The constant guess gives every night one number, the median of the human scorer. The read selected no model.

| Quantity | Human median | Constant guess | body ensemble: error (central 95 %) | mean of the two closed-form stagers: error (central 95 %) |
|---|---|---|---|---|
| Total sleep time, min | 379.0 | 52.2 | 41.2 (38.9 to 43.5) | 41.5 (39.3 to 43.9) |
| Sleep efficiency, points | 85.3 | 9.8 | 9.1 (8.6 to 9.7) | 9.3 (8.8 to 9.9) † |
| Sleep onset latency, min | 3.5 | 6.7 | 14.6 (13.3 to 15.8) ‡ | 10.7 (9.8 to 11.7) ‡ |
| Wake after sleep onset, min | 59.5 | 40.4 | 33.1 (31.2 to 35.0) | 37.1 (35.0 to 39.3) |
| REM latency, min | 130.0 to 132.0 | 69.3 to 69.6 | 49.8 (45.4 to 54.4) | 66.7 (62.0 to 71.7) † |
| REM sleep, min | 56.5 | 27.0 | 21.8 (20.4 to 23.3) | 28.8 (27.1 to 30.4) ‡ |
| Light sleep, min | 261.0 | 49.7 | 48.4 (46.0 to 50.8) † | 49.2 (46.8 to 51.9) † |

† not apart from the constant guess (the interval of the error holds the error of the guess); ‡ above it, that is worse than the guess (the whole interval lies above). No mark: below the guess. REM latency is counted on the nights that have REM sleep by both sides.

| Quantity | body ensemble: bias (95 % limits of agreement) | body ensemble: rank correlation | mean of the two closed-form stagers: bias (95 % limits of agreement) | mean of the two closed-form stagers: rank correlation |
|---|---|---|---|---|
| Total sleep time, min | −30.0 (−123.4 to +63.4) | 0.737 | −12.7 (−119.2 to +93.7) | 0.665 |
| Sleep efficiency, points | −6.6 (−27.2 to +13.9) | 0.675 | −2.8 (−26.8 to +21.2) | 0.495 |
| Sleep onset latency, min | +12.8 (−30.5 to +56.0) | 0.418 | +5.8 (−28.7 to +40.3) | 0.350 |
| Wake after sleep onset, min | +17.2 (−66.4 to +100.8) | 0.672 | +6.9 (−90.7 to +104.6) | 0.499 |
| REM latency, min | +8.9 (−159.1 to +176.8) | 0.573 | +18.5 (−177.1 to +214.2) | 0.430 |
| REM sleep, min | −14.5 (−70.5 to +41.5) | 0.643 | −20.1 (−88.1 to +47.8) | 0.412 |
| Light sleep, min | −9.9 (−129.3 to +109.4) | 0.455 | +6.4 (−118.5 to +131.3) | 0.346 |

Bias is the model minus the human scorer; the limits of agreement are the mean ± 1.96 SD of that difference.

The body ensemble is not below the constant guess for the sleep onset latency (above) and the minutes of light sleep (not apart). The mean of the two closed-form stagers is not below the constant guess for the sleep efficiency (not apart), the sleep onset latency (above), the REM latency (not apart), the minutes of REM sleep (above) and the minutes of light sleep (not apart).

The second model of the tables is the plain mean of the closed-form stagers of the two companion papers (kappa 0.4614 on the same files). Both models are below the constant guess for the total sleep time, with errors of 41.2 and 41.5 minutes on nights whose median is 379 minutes of sleep. The body ensemble finds 30.0 minutes too little sleep a night: it calls too much wake (precision of wake 0.594). No model of the release, with EEG or without, is below the guess for the sleep onset latency. The human median is 3.5 minutes on these nights, so one number is hard to beat, and both models call the onset late.

Before the read I wrote what I expected. Three guesses failed for the models of this paper. I expected too little wake after sleep onset; the bias is +17.2 and +6.9 minutes. I expected a rank correlation of the REM latency under 0.5; the body ensemble has 0.573. I expected the recall of deep sleep to be the lowest of the four classes; that holds for the body ensemble, but REM sleep is lowest for the mean of the closed-form stagers (0.452). Four guesses held: the range of the error of the total sleep time (30 to 55 minutes), the REM latency as the quantity with the widest limits of agreement, deep sleep that is lost mostly to light sleep (40 % of the deep epochs for both), and wake that is mistaken mostly for light sleep.

Confusions of the body ensemble, in per cent of the epochs of each human stage:

| Human scorer | body ensemble: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 81.9 | 16.8 | 0.4 | 1.0 | 0.819 | 0.594 | 0.689 |
| light | 14.9 | 76.1 | 6.0 | 3.0 | 0.761 | 0.791 | 0.776 |
| deep | 2.0 | 40.0 | 57.6 | 0.3 | 0.576 | 0.646 | 0.609 |
| REM | 8.1 | 30.5 | 0.7 | 60.7 | 0.607 | 0.805 | 0.692 |

Confusions of the mean of the two closed-form stagers, in per cent of the epochs of each human stage:

| Human scorer | mean of the two closed-form stagers: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 65.0 | 30.2 | 1.9 | 2.9 | 0.650 | 0.560 | 0.601 |
| light | 12.6 | 75.8 | 7.9 | 3.7 | 0.758 | 0.740 | 0.749 |
| deep | 2.2 | 39.6 | 57.7 | 0.5 | 0.577 | 0.566 | 0.572 |
| REM | 11.5 | 41.9 | 1.4 | 45.2 | 0.452 | 0.688 | 0.546 |

The limits of this read: one scoring of one night is not the truth, and scorers differ most at sleep onset; the nights come from one clinic; and these nights were scored for kappa several times while the models were built, although no model was chosen by a quantity of this read.

## 5 Discussion

1. **What a second signal is worth.** About 0.03 kappa over the better single line, for a network and for a table. This was measured with thirteen heart corpora, on one clinic's nights. On five restricted research cohorts the body ensemble is level with its heart member on the pool and 0.046 below it on one cohort (Section 4.7). Everywhere I looked the mean is above the weaker member (by 0.067 to 0.106 on those cohorts). It is not always above the stronger one. It closes about a sixth of the distance from its heart member (0.530) to a single-channel EEG stager on the same nights (0.713).
2. **Why not fuse.** A fused model needs nights that carry everything. Under an open-data rule those are a minority, and the plain mean lets each member use all of its nights. The mean is also the form a device can run when a sensor drops out: the other member is already a complete stager.
3. **Complementary errors.** The members disagree most on deep sleep and wake (Table 4), the two classes where their physiology differs: saturation and pulse-rate recovery mark arousals and wake; heart-period regularity marks deep sleep.
4. **The ring.** On present evidence a ring-only body ensemble is not supported; an oximeter beside an ECG is. The per-stretch quality of pulse beats is the untested next step, and its test needs a blind cohort not yet read for this question.
5. **Comparison with devices.** Beside Table 1, the released body ensemble scores 0.5585 and the released formula body ensemble 0.4614, on referred clinic patients and from clinic-grade sensors. The comparison is not like for like in either direction: the published devices were tested on mostly healthy adults, who are easier to stage, and with consumer sensors, which are harder to read. What the table supports is modest: two open-data body-signal models, one of them a pair of coefficient tables, sit at or above the range that other studies report for commercial body-worn devices (a comparison across studies).
6. **Selection against estimate.** Three results in this paper changed sign or size between a fit-side evaluation and a blind evaluation (Sections 4.1, 4.3, 4.4). I keep both in the tables.

**The ceiling: agreement between human scorers.** Two trained scorers do not agree fully. A meta-analysis of eleven studies gives an overall five-stage kappa of 0.76 (95 % interval 0.71 to 0.81), with 0.57 for deep sleep and 0.69 for REM [S1]. A 72-recording study under the current manual gives the same 0.76 [S2]. When six, nine and twelve scorers scored the same recordings, all of them agreed on 46 %, 38 % and 32 % of the epochs [S4]. In a programme with more than 2,500 scorers agreement with the majority score averaged 82.6 % and fell to 67.4 % for deep sleep, where telling N2 from N3 was the particular difficulty [S3]. These are five-stage figures and mine are four-class, so they are a scale and not a target. They also say where to expect trouble: deep sleep is the stage on which humans agree least after N1, and it is the weak class of the body ensemble. The formula body ensemble is weakest on REM.

**Checks on the result.**

| question | answer |
|---|---|
| Is the equal weight tuned? | No. No weight was ever fitted or compared on the test cohort; a fitted fusion was tested on the fit side and lost. |
| Was the clinic set used to choose the pair? | No. The rule and the two member folders were fixed before the single read. |
| Why does the ring result differ between fit side and blind? | Beat detection quality differs between the open recordings and the blind cohort (label-free check), and the open test was 66 nights of one family. |
| Do the members share fit nights with the test? | No night of the clinic set is in any fit list of these ensembles. |

## 6 Limitations

**One test population for most of the paper.** The estimates of Sections 4.1 to 4.6 rest on one clinic challenge set: 994 referred patients, one night each, in a sleep laboratory. A referred patient is not a healthy sleeper at home, and a first laboratory night is not a usual night: in one study of home monitoring the share of REM sleep on the third night still differed from the first [T3]. I have no night recorded at home with both sensors and with stages scored from a simultaneous sleep-laboratory recording. So the figures say what the body ensemble does on clinic recordings and not what it does on the devices it is meant for. The five research cohorts of Section 4.7 are sleep-study recordings too. They widen the population and not the kind of sensor, and on them the gain over the heart member was absent.

**The heart member needs a belt.** The heart member of the body ensemble reads a breathing-belt block beside the ECG. A chest strap has no belt. My strap ensemble, the heart ensemble without the belt, scores 0.5162 against 0.5375 with it (released models; companion ECG paper). The pair of the strap ensemble and the oximetry ensemble was evaluated after the first version of this paper (Section 4.6): 0.5388 in the batched scoring and 0.5373 with each night scored alone, 0.020 below the body ensemble. A reader should not take 0.5585 as the figure for a strap and a ring; the figure for that pair is 0.54.

**Batched scoring of the members.** The feature networks of both members scored the clinic nights in batches of 32, each padded with rows of zeros to its longest night, and the padding changes their output a little. Every body figure here carries that scoring. The companion ECG and oximetry papers (Section 3.2 of each) give the procedure, the table of batch lengths in the release that reproduces it, and the measured size of the effect: scored alone, a night gets another stage on 2.8 % of its epochs from one heart feature network and on 1.9 % from one oximeter feature network. The kappa of nights scored alone was measured after the first version of this paper, on 6 December 2026: every line reads 0.002 to 0.003 lower than in batches (Section 4.6). On the five research cohorts the pooled difference has the other sign, +0.003 (Section 4.7).

**A small fit set on one side.** The oximetry member was fitted on 321 nights of six open corpora, the heart member on 686 nights of 13 (630 nights of twelve as released). Only 267 nights carry both, and every fit-side figure of this paper comes from those 267. The fitted fusion that lost to the plain mean (Section 4.2) may have lost for want of nights; I cannot tell that from a loss to a better method.

**The ring question rests on one cohort.** The pulse-fed pair failed on one restricted cohort of 2,029 nights. That is one recording chain. The label-free check gives a mechanism (fewer matched beats and a wider error tail), which makes the failure believable, but a second cohort with another finger sensor has not been read.

**Four classes.** Light sleep is N1 and N2 together. The body ensemble does not tell N1 from N2 and nothing here bears on that.

**Selection on the clinic set.** The body ensemble is the product of several evaluations of the same 994 nights (ledger, Appendix A). Each evaluation had its rule written first and was made once, but the nights are the same, and an estimate chosen after several looks is somewhat optimistic. I give no correction for it; the ledger lets a reader count the looks. The evaluations before the release chose among alternatives; the reads of Sections 4.6 and 4.7 came after it and chose nothing.

**No independent repetition.** One person, working with AI assistance, fitted and scored everything in this paper. The scoring session is kept apart from the fitting session by procedure and by records, not by a second institution. No other group has yet repeated a figure of this paper; the release holds what a repetition needs.

**Minutes of deep sleep.** Kappa does not say how well a model measures the amount of deep sleep of a night. On the clinic set the body ensemble's count has a mean absolute error of 27.6 minutes a night (central 95 % 26.0 to 29.1), against 29.7 for one constant guess for every night; the formula body ensemble has 29.7 (28.2 to 31.2) and is not apart from the guess (folder `benchmarks/n3-duration` of the release; batched outputs, run of 5 December 2026).

## 7 Reproducibility

As in the companion papers, every run has a rule written before it, hashes of its scripts, a dry run and a row in the run ledger (Appendix A), the failed runs included. The fit corpora are open and listed with their licences. Per-night values of restricted cohorts are not published. The formula body ensemble can be released whole as two coefficient tables and one line of arithmetic. At publication the coefficient tables, the fitting and scoring code and the fitted network weights are released under open licences. Code is under Apache-2.0; weights, coefficient tables, text and figures are under CC BY 4.0. The attribution notice each fit corpus asks for goes with them. The code that reads each corpus into the common form is in the folder `loader` of the release, from version 0.2.0. The four files of the beat detector that the loader needs are in the release as well (`features/heart/tepna`), copied from one commit of the public repository of the Tepna suite [T4]; the note in that folder names the commit. Only weights fitted on open corpora are released, none that met a private recording. No recording, no per-night value and nothing from a restricted cohort is released. Nothing is released before publication.

## Acknowledgements

This work exists because other people recorded, scored and shared their data openly. I thank the creators and the participants of: Haaglanden HMC sleep staging database; DOD-H, the Dreem Open Dataset of healthy adults; DOD-O, the Dreem Open Dataset of apnoea patients; MIT-BIH polysomnographic database; UCD sleep apnoea database; CAP sleep database; iSLEEPS, first release; iSLEEPS, second release; COVISleep; AAUWSS wearable sleep study; ANPHY-Sleep; Surrey cEEGrid sleep data set; Mobile sleep lab; BOAS, the Bitbrain Open Access Sleep dataset; and of the PhysioNet/Computing in Cardiology Challenge 2018 data, on which the blind estimate is read. Each is cited in the reference lists of the companion papers and listed with its licence in Table 1 of the two companion papers. The restricted research cohorts were used under their data-use agreements and are acknowledged in the wording those agreements ask for.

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

The data records and data papers of the fit corpora are listed once, in the reference lists of the two companion papers (heart signal; oximetry), and are not repeated here.

- [D1] Miller DJ, Sargent C, Roach GD. A validation of six wearable devices for estimating sleep, heart rate and heart rate variability in healthy adults. Sensors (Basel) 2022;22(16):6317. doi:10.3390/s22166317
- [D2] de Zambotti M, Goldstone A, Claudatos S, Colrain IM, Baker FC. A validation study of a consumer multi-sensor wristband compared with polysomnography in adults. Chronobiol Int 2018;35(4):465-476. doi:10.1080/07420528.2017.1413578
- [D3] Altini M, Kinnunen H. The promise of sleep: a multi-sensor approach for accurate sleep stage detection using a wearable ring. Sensors (Basel) 2021;21(13):4302. doi:10.3390/s21134302
- [P1] Korkalainen H, Aakko J, Duce B, et al. Deep learning enables sleep staging from photoplethysmogram for patients with suspected sleep apnea. Sleep 2020;43(11):zsaa098. doi:10.1093/sleep/zsaa098
- [P2] Kotzen K, Charlton PH, Salabi S, et al. SleepPPG-Net: a deep learning algorithm for robust sleep staging from continuous photoplethysmography. IEEE J Biomed Health Inform 2023;27(2):924-932. doi:10.1109/JBHI.2022.3225363
- [S1] Lee YJ, Lee JY, Cho JH, Choi JH. Interrater reliability of sleep stage scoring: a meta-analysis. J Clin Sleep Med 2022;18(1):193-202. doi:10.5664/jcsm.9538
- [S2] Danker-Hopfe H, Anderer P, Zeitlhofer J, et al. Interrater reliability for sleep scoring according to the Rechtschaffen & Kales and the new AASM standard. J Sleep Res 2009;18(1):74-84. doi:10.1111/j.1365-2869.2008.00700.x
- [S3] Rosenberg RS, Van Hout S. The American Academy of Sleep Medicine inter-scorer reliability program: sleep stage scoring. J Clin Sleep Med 2013;9(1):81-87. doi:10.5664/jcsm.2350
- [S4] Bakker JP, Ross M, Cerny A, et al. Scoring sleep with artificial intelligence enables quantification of sleep stage ambiguity: hypnodensity based on multiple expert scorers and auto-scoring. Sleep 2023;46(2):zsac154. doi:10.1093/sleep/zsac154
- [T1] Ghassemi MM, Moody BE, Lehman LH, Song C, Li Q, Sun H, Mark RG, Westover MB, Clifford GD. You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018. Comput Cardiol (2010) 2018;45. doi:10.22489/cinc.2018.049 (PMID 34796237; 1,983 recordings, of which the 994 with public labels are the test nights of this work)
- [T2] Cohen J. A coefficient of agreement for nominal scales. Educ Psychol Meas 1960;20(1):37-46. doi:10.1177/001316446002000104
- [T3] Kleiber K, Smith CJ, Beck SD, et al. Familiarization with ambulatory sleep and blood pressure monitoring is necessary for representative data collection. Physiol Rep 2023;11(20):e15843. doi:10.14814/phy2.15843
- [T4] Planicka M. Tepna: physiological-signal analysis suite. Zenodo, software, 2026. doi:10.5281/zenodo.22068939 (all versions; code under Apache-2.0; the fits used the ECG engine of commit `413963da` of the public repository)


## Appendix A. Run ledger

Every row had its rule written and recorded before the run; the clock times show that order. Blind evaluations were made once each by the scoring session.

| run | rule written | question | result | outcome |
|---|---|---|---|---|
| 95.2 | 2026-11-30 01:29 | add one open apnoea-clinic corpus (285 of 287 recordings converted) to both fit lists | 02:51: out-of-fold score lower on both ensembles, intervals clear of zero | corpus not used |
| 95.3 | 02:54 | plain mean of heart and oximetry network posteriors, fit side | 02:55: +0.013 over the better model | rule met; sent to blind evaluation |
| 95.3b | | the same, blind | 02:58: 0.5603 | **body ensemble adopted** |
| 95.4 | 02:59 | plain mean of the two formulas, fit side | 03:00: +0.035 over the better formula | rule met; sent to blind evaluation |
| 95.4b | | the same, blind | 03:04: 0.4626 | **formula body ensemble adopted** |
| 95.5 | 05:14 | one network on heart, belt and oximetry inputs together | 05:38: 0.040 under the plain mean | rule missed; closed |
| 95.6, 95.7 | 05:45, 06:52 | a network on the ECG waveform as a second heart member (seven, then thirteen corpora) | 06:52, 08:48: +0.023 over the feature network, confirmed on thirteen | rule met; sent to blind evaluation |
| 95.9 | 08:48 | the waveform member blind: in the heart ensemble, and in the body ensemble | 14:51: heart ensemble 0.5429; body ensemble with it 0.5582 against 0.5603 | heart ensemble adopted; **body ensemble unchanged** |
| 96.1 | 2026-11-30 21:19 | ring test: pulse-wave beats feed the heart network, two open corpora held out whole | 21:52: +0.079 over the oximetry network alone | rule met on the fit side |
| 96.2 | 21:59 | the ring line, blind | 2026-12-01 00:29: below the oximetry network alone | rule failed; closed |
| 96.3, 96.4, 96.4a | | label-free: why a third of nights are refused by the pulse path; beat agreement on open nights and on the blind cohort | 98.8 % of beats matched open, 94.1 % blind | diagnostic; explains 96.2 |
| 96.5 | 01:43 | an open-licensed pretrained sleep encoder on the heart signal alone | 01:45: adds nothing to the heart ensemble | rule missed |
| 97.1 | 2026-12-01 10:51 | wrist motion beside pulse rate in the oximetry network, two watch corpora | 11:27: +0.0002 | rule missed |
| 97.2 | 11:29 | the strap ensemble: the heart ensemble without the belt | 11:55 fit side 0.5572; 12:34 blind 0.5135 | adopted as its own line, by a narrow pass |
| 97.3 | 11:56 | pulse-beat nights in the fit of a pulse-fed heart network | 12:33: +0.0032, interval spans zero | rule missed |
| 97.5 | 13:54 | breathing from the R-wave height for the strap | 15:18: +0.0035 | rule missed |
| 97.6 | | label-free: a chest accelerometer as a breathing source | 15:33: a clear breathing line as often as a clinic belt | cannot be scored; no labelled night |
| 97.4 | 15:56 | a heart member from a headband's own pulse sensor beside the EEG network | 17:29: +0.0136, interval touches zero | rule not met, narrowly |
| 99 | 2026-12-03 | every heart model refitted on twelve corpora, without the corpus that states no data terms; each refit evaluated once | body ensemble 0.5585 (−0.0018); formula body ensemble 0.4614 (−0.0013) | **the refits are the released models**, as stated before the fits |
| 102.11 | 2026-12-12 15:47 | one network for any subset of the signals: heart, belt and oximetry inputs on the union of both fit lists, one group of signals hidden at random in the fit | 19:17, out of fold: all signals −0.0004 against the plain mean; oximeter alone +0.0025; heart and belt alone −0.0149, interval clear of zero | rule failed; closed |

Of fifteen pre-stated questions, five ended in an adoption or a confirmation and ten did not. The ledger of Appendix A has more rows than questions: the two halves of a paired run are one question, and a label-free diagnostic is not a question. The ring ensemble is the clearest case of the difference between the two kinds of figure: it passed on held-out open nights (run 96.1) and failed blind (run 96.2).
