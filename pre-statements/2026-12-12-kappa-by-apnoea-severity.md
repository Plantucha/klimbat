# Pre-statement: kappa of the released lines by band of apnoea severity, five restricted cohorts

Written 12 December 2026, 12:35 (UTC), before the read. Author: Michal Planicka.

## Why

Many people who would use these models have sleep apnoea. Published work on wearable sleep staging reports
lower agreement with human scorers in people with more severe apnoea. The figures of this repository are
pooled over all nights of a cohort, so they do not say whether the released lines lose agreement as apnoea
gets more severe, or by how much. The posteriors of two earlier reads on five restricted cohorts exist
([oximeter and body](2026-12-06-restricted-cohorts-oximeter-body.result.md),
[heart and strap](2026-12-07-restricted-cohorts-heart-strap.result.md)), and the datasets of those cohorts
store an apnoea-hypopnoea index for most nights. So the question costs no model run.

No released model was fitted on any night of these cohorts.

## The read

One read, by the scoring session, once. No model runs and no table is built: the posteriors of the reads of
6 and 7 December are used as they are, each night scored alone. The session checks the hashes of the folders
of means against the two earlier texts, and it reproduces one printed figure of each earlier read before it
reads anything new: the oximeter line pooled, 0.4811, and the heart feature member pooled, 0.5584.

- **Lines:** the oximeter line, the heart line, the strap line and the body line, as released.
- **Index:** the apnoea-hypopnoea index with hypopnoeas of at least 3 % desaturation, in events an hour of
  sleep, from the dataset file of each cohort: the harmonised variable `nsrr_ahi_hp3u`, and for the second
  visit of the Osteoporotic Fractures in Men Study, which has no harmonised file, the variable `pooahi3` of
  its own dataset. The index was scored on the same night by the technicians of the cohort.
- **Bands:** under 5; 5 to under 15; 15 to under 30; 30 and over.
- **Nights:** every night of the earlier read of a line that has a stored index. A night without one is in
  no band; the session prints how many. I counted the table of indices before this text, without any
  stage label: 3,912 / 5,172 / 3,555 / 2,542 rows by band over the five cohorts, and 3,728 rows without an
  index, of which 1,660 are of the second visit of the Sleep Heart Health Study and 1,885 of the
  Osteoporotic Fractures in Men Study. These are rows of the table, not yet the nights of a read.

## The figures

1. **By band, pooled.** Cohen's kappa on four classes over the epochs of the nights of a band, the five
   cohorts together, for each of the four lines, with the number of nights. A 95 % interval from 2,000
   resamples of persons inside each cohort.
2. **The difference inside cohorts.** For each line and each cohort: kappa of the band "30 and over" minus
   kappa of the band "under 5". Then one figure for the line: the mean of the cohort differences, weighted by
   the nights of the cohort in the two bands, with a 95 % interval from the same resamples. A cohort with
   under 30 nights in one of the two bands is left out of this figure, and the result says so. This figure
   is the answer; figure 1 mixes severity with cohort, because the cohorts differ in age, in equipment and
   in how many severe nights they hold.
3. **Heart and strap without one cohort.** Figure 2 again for the heart line and the strap line without the
   Osteoporotic Fractures in Men Study, because its heart tables lack a beat interval in 47.5 % of the
   epochs (the fault described in the ECG paper, Section 4.2).

Nothing else is read: no stage-wise figure, no other band limits, no other index. A different cut would be a
new text.

## What I expect

Lower kappa in the severe band for every line. For figure 2 I expect −0.03 to −0.10 for the heart, strap and
body lines, with the interval wholly below zero. For the oximeter line I am less sure: desaturations disturb
its inputs, and they also mark sleep against wake. I expect −0.02 to −0.08. I expect figure 3 to be smaller
in size than figure 2 for the same line.

## What each outcome means

- **Interval wholly below zero, figure at −0.05 or lower:** the model card of that line and the README state
  it as a limit, with the figures of the four bands: expect clearly lower agreement on severe apnoea.
- **Interval wholly below zero, figure between −0.05 and zero:** the card states the figures and calls the
  loss small.
- **Interval holds zero:** the card says that these cohorts show no measured dependence on severity, with the
  interval.
- **Interval wholly above zero:** I report it as it fell. For the oximeter line this is possible. For the
  heart and strap lines I do not expect it, and I check the join of indices to nights before any text
  changes.
- In every case the four papers get one sentence with the figure of their line in the next version. No model
  and no released file changes.

## What this does not do

- It says nothing of nights under breathing therapy. The cohorts are community and family studies, recorded
  without therapy; a treated night has few events whatever the untreated index was.
- It does not separate apnoea from what goes with it. Inside a cohort the severe band is also older and
  heavier, and it has more men. The difference is the difference between bands, not the effect of apnoea.
- The index and the stages come from one scoring of one night. More arousals also make staging harder for
  the human scorer, so a part of a lower kappa can be disagreement of the reference with itself.
- It does not cover the clinic test set of the papers: I hold no index for those nights that I may read.
- It does not cover the EEG lines. An EEG model was scored on one of the five cohorts only, the family
  cohort, and its table of indices has 95 rows in the severe band: too few for a figure by band.

The result goes in `2026-12-12-kappa-by-apnoea-severity.result.md` in this folder, with its own time stamps.
