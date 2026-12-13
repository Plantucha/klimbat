# Pre-statement: a published heart-rate stager and the released heart models on the same unseen nights

Written 13 December 2026, 18:05 (UTC), before the read. Author: Michal Planicka.

## Why

The papers of this repository compare with published stagers by the figures of their abstracts, each on its
own data. The EEG paper has one comparison on the same recordings (Section 4.8). The heart paper has none. An
openly licensed stager that reads one ECG lead exists, so the heart models can be compared with it on the
same nights.

Such a comparison is fair only on nights that neither side has met:

- The open corpora are out: the released models were fitted on them.
- The public clinic set is out: its reads are final (README, "How to read the numbers").
- The Multi-Ethnic Study of Atherosclerosis is out: the published stager was fitted on it.
- Four restricted cohorts stay: the first and the second visit of the Sleep Heart Health Study, the
  Osteoporotic Fractures in Men Study and the Cleveland Family Study. No released model was fitted on any
  night of them. The scoring session has already scored the heart and strap lines on them, on four classes
  ([heart and strap](2026-12-07-restricted-cohorts-heart-strap.result.md)).

## The published stager, and what its own files say

SleepECG, version 1.0.0 (BSD-3-Clause), installed from the package index; SHA-256 of the installed wheel
`32616f078ac340191909c8c51f7501b2ce4386f05fb2751393e8f07ef106c0e7`. Its shipped classifier `wrn-gru-mesa`
(wake, REM, non-REM); SHA-256 of the classifier file
`6dafe0ebb2b539a72f7408ff89b4ec1c8164439ac018e617671ca5529280784b`. I check both hashes again after the run.

- **Fit data.** Its documentation (`docs/classification.md` at tag v1.0.0) names the training set of this
  classifier: 1,773 nights of the Multi-Ethnic Study of Atherosclerosis, with another 197 nights of that
  study for validation.
- **The Sleep Heart Health Study is its authors' test set.** The same table reports the classifier on 1,000
  nights of that study (500 persons recorded at both visits): accuracy 0.83, kappa 0.70. Their protocol says
  that the model was developed on the validation nights only and that the test nights served for reporting.
  So these nights are not fit data of the stager, but its authors have looked at their figure on them. I
  have looked at four-class figures of my models on all four cohorts. Neither side is blind in the strict
  sense; neither side fitted on them.
- **Inputs.** The classifier reads features of the beat intervals, the clock time of the start of the
  recording, and the age and the gender of the person (`info.yml` inside the classifier file). Without age
  and gender it still runs.
- **Beats.** Its reader for the Sleep Heart Health Study takes beat times from the annotation files of the
  dataset by default. I do not use those: a user of the stager has an ECG and no annotation.

## The arms

- **A, the heart line** and **B, the strap line**, as released and as read on 7 December: the posteriors
  named in that text, unchanged. Nothing is run for them.
- **D, the published stager as its authors use it:** its own beat detector on the ECG lead, the start time
  from the header of the recording, age and sex from the tables described below. Default settings. Nothing
  is tuned and nothing is fitted.
- **D0, the same with no age and no sex:** what a user gets who gives it an ECG and a start time only.

B against D is the like-for-like pair in the signal: both read one ECG lead and no other sensor. D also
gets the start time, age and sex; B gets none of them. A reads the breathing belt as well.

**Age and sex.** I open no dataset file of a restricted cohort for them. The scoring session writes one table
per kept cohort. Each row holds night id, age in whole years, and sex coded female 0 and male 1, as the
stager codes them. The sources are three NSRR harmonized tables: shhs-harmonized-dataset-0.21.0 (visits 1 and
2), mros-visit1-harmonized-0.6.0 and cfs-visit5-harmonized-dataset-0.7.0. The columns are `nsrr_age` and
`nsrr_sex`. NSRR codes every age above 89 as 90. The Osteoporotic Fractures in Men Study holds men only. A
night with no row, or with no value for age or for sex, gets the stager's own handling of a missing value in
arm D; I print the count of such nights for each cohort.

The heart formula is not an arm: it has no posteriors for these cohorts.

## What I run, with no label read

Arms D and D0 on every night of the four cohorts that has a waveform posterior of the read of 7 December. I
read the same ECG lead that the waveform tool read, from the start of the recording, and the start time from
the header. I open no annotation and no stage file. The stager writes one stage for each 30 s from the start
of the recording; I store it on the epoch grid of the existing tables, one file a night, with a marker where
the stager gives no stage. A night on which the stager raises an error, or gives no stage at all, is a night
that the arm did not stage; I store the reason.

Before the run on the cohorts, the same code runs on open public nights, and an outside reviewer reads it.

## The read

One read, by the scoring session, once. I see no score before the result file exists.

- **Classes:** wake, non-REM, REM. For arms A and B the posteriors of light and deep sleep are added before
  the stage is taken.
- **Nights:** fixed before the read: the nights that all four arms staged. The session prints, for each arm
  and each cohort, the count of nights not staged, with the reason.
- **Epochs:** the scored epochs on which D and D0 both give a stage. Every arm is scored on these same
  epochs. The session prints the share of scored epochs outside this set, for each cohort.
- **A cohort where the stager fails.** If D did not stage more than 5 % of the nights of a cohort that have
  an ECG, that cohort is reported apart and is not in the pooled figures of the rule.
- **Check before the figures.** The session checks the hashes of the posterior folders against the text of
  7 December, and the hash of the folder of D and D0 that I hand over.

## The figures

1. **Kappa on three classes** for each arm: pooled over the epochs of the kept cohorts, and for each cohort.
   A 95 % interval from 2,000 draws of persons inside each study; the two visits of the Sleep Heart Health
   Study are drawn together by person.
2. **The paired differences** B minus D, A minus D and D minus D0, pooled and for each cohort, with the
   interval of the difference from the same draws.
3. **By night:** the median of B minus D over nights, and the count of nights on which B is higher.
4. **Recall and precision** of each class, for each arm, pooled.
5. **The stager on its authors' test nights.** Kappa and accuracy of D on those nights of the published test
   list (`examples/classifiers/splits.json`) that are in the night set, with their count. The documentation
   prints 0.70 and 0.83 for the list.
6. **By apnoea severity.** Figure 1 for each arm and the difference B minus D, in each band of the
   apnoea-hypopnoea index. Index, bands and the rule for a night without an index are those of the text
   [`2026-12-12-kappa-by-apnoea-severity.md`](2026-12-12-kappa-by-apnoea-severity.md). A cell with under 30
   nights shows its count and no kappa.
7. **The fall with severity, B and D.** For each of the two: kappa of the band "30 and over" minus kappa of
   the band "under 5" inside each cohort, then the mean over cohorts weighted by the nights of the cohort in
   the two bands, with the interval from the same draws. A cohort with under 30 nights in one of the two
   bands is left out, and the result says so.
8. **Without one cohort.** The pooled difference B minus D again without the Osteoporotic Fractures in Men
   Study, whose heart tables lack a beat interval in 47.5 % of the epochs (the ECG paper, Section 4.2).

Nothing else is read. A different cut would be a new text.

## The rule

Read on the pooled difference B minus D of figure 2.

- **"The strap line is not worse than the published stager"** when the lower end of the interval is above
  −0.02.
- **"The strap line is better"** when the lower end is above 0.
- **"The published stager is better"** when the upper end is below 0.
- Otherwise: no difference shown, with the interval.

The same sentences are read for A minus D, and the text says each time that A reads a second sensor.
Figures 3 to 8 describe; they decide nothing.

## What I expect

- B is not worse than D on the pool. I do not predict whether it is better.
- A above B, as on four classes.
- D above D0 by a small amount, under 0.02.
- D finds wake better than REM; its documentation says that it calls 30 % of REM epochs non-REM.
- Figure 5 at 0.60 to 0.72. My run uses the stager's own detector on the ECG, and the published figure may
  rest on the annotated beat times.
- By severity, both B and D fall from the lowest band to the highest. I do not predict which falls more.

## What each outcome means

- Whatever the outcome, the table of figures 1, 2 and 4 goes into the heart paper and the README as it
  fell, with the limits below. No model and no released file changes, and no arm is changed after the read.
- **Figure 5 under 0.60:** my feeding of the stager may differ from its authors'. The result says so beside
  every figure of D, the rule is still read, and I look at the feeding without labels (beat counts, start
  times, the lead) and report what I find.
- **The published stager is better:** the heart paper says so in its abstract-level summary of the strap
  line, with the figure.
- **By severity:** the model cards of the heart and strap lines give the bands of figure 6 on three classes
  beside the four-class bands they already hold.

## What this does not do

- The cohorts are research cohorts, most of them of older adults. They are not a clinic, and no night is
  under breathing therapy.
- It is one more read of cohorts that were already read. The count of reads in the paper's ledger rises by
  one.
- The published stager is used as shipped, in one version, with one of its three classifiers. A better
  configuration of it may exist, and its authors may get more from it than I do.
- Three classes are the stager's classes. The comparison says nothing of light against deep sleep.
- The time alignment of the stager's output with the stage files rests on the start of the recording. I
  test it without labels as in the text of 7 December: on a sample of nights, against the beat intervals of
  the feature tables.
- One of the kept cohorts has a non-commercial licence. Only pooled figures of it are published, as before.

The result goes in `2026-12-13-published-heart-stager-same-nights.result.md` in this folder, with its own
time stamps.
