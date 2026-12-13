# Pre-statement: kappa of the released lines by sex and by age, five restricted cohorts

Written 13 December 2026, 00:40 (UTC), before the read. Author: Michal Planicka.

## Why

The figures of this repository are pooled over all nights of a cohort. A reader who is a woman, or who is
75, cannot see from them whether the models agree with a human scorer as well on nights like theirs. Heart
rate variability falls with age and differs between the sexes, and sleep itself changes with age: less deep
sleep, more wake. So a dependence is plausible for every line. The posteriors of two earlier reads on five
restricted cohorts exist ([oximeter and body](2026-12-06-restricted-cohorts-oximeter-body.result.md),
[heart and strap](2026-12-07-restricted-cohorts-heart-strap.result.md)), and the datasets of those cohorts
store the sex and the age of each participant. So the question costs no model run.

No released model was fitted on any night of these cohorts.

This text is a companion of the [text on apnoea severity](2026-12-12-kappa-by-apnoea-severity.md) and uses
the same nights and the same posteriors. The two reads may be made in one session; each has its own result
file.

## The read

One read, by the scoring session, once. No model runs and no table is built: the posteriors of the reads of
6 and 7 December are used as they are, each night scored alone. The session checks the hashes of the folders
of means against the two earlier texts, and it reproduces one printed figure of each earlier read before it
reads anything new: the oximeter line pooled, 0.4811, and the heart feature member pooled, 0.5584.

- **Lines:** the oximeter line, the heart line, the strap line and the body line, as released.
- **Sex and age:** from the dataset file of each cohort: the harmonised variables `nsrr_sex` and `nsrr_age`,
  and for a visit that has no harmonised file the sex and age variables of its own dataset, which the
  session names in the result. Sex is the one the cohort recorded, in two categories. Age is the age at the
  night of the recording; the harmonised files give no age above 89 or 90, and such a night counts as 75
  and over.
- **Age bands:** 18 to under 50; 50 to under 65; 65 to under 75; 75 and over. One cohort holds children. A
  night of a person under 18 is in no band and in neither sex group; the session prints how many there are
  and reads nothing on them.
- **Nights:** every night of the earlier read of a line that has a stored sex (for the sex figures) or a
  stored age (for the age figures). A night without one is left out of that figure; the session prints how
  many. I have not counted the tables of sex and age before this text.

## The figures

1. **By group, pooled.** Cohen's kappa on four classes over the epochs of the nights of a group, the five
   cohorts together, for each of the four lines, with the number of nights: women, men, and the four age
   bands. A 95 % interval from 2,000 resamples of persons inside each cohort.
2. **Sex, inside cohorts.** For each line and each cohort: kappa of the women minus kappa of the men. Then
   one figure for the line: the mean of the cohort differences, weighted by the nights of the cohort in the
   two groups, with a 95 % interval from the same resamples. A cohort with under 30 nights in one of the two
   groups is left out of this figure, and the result says so. One of the five cohorts enrolled men only and
   falls out by this rule.
3. **Age, inside cohorts.** The same with two groups: nights at 65 and over minus nights from 18 to under
   65. A cohort with under 30 nights in one of the two groups is left out, and the result says so.

Figures 2 and 3 are the answers. Figure 1 mixes sex and age with cohort, because the cohorts differ in
age, in equipment and in whom they enrolled.

Nothing else is read: no stage-wise figure, no other band limits, no cut by sex and age together. A
different cut would be a new text.

## What I expect

- **Sex (figure 2).** A small difference for every line, inside ±0.03. With several thousand nights the
  interval can still exclude zero. I do not predict the sign.
- **Age (figure 3).** Lower kappa at 65 and over for every line. For the heart, strap and body lines I
  expect −0.02 to −0.07 with the interval wholly below zero; for the oximeter line −0.01 to −0.06.

## What each outcome means

- **Interval wholly on one side of zero, figure at 0.05 or more in size:** the model card of that line and
  the README state it as a limit, with the figures of figure 1: expect clearly lower agreement in that
  group.
- **Interval wholly on one side of zero, figure under 0.05 in size:** the card states the figures and calls
  the difference small.
- **Interval holds zero:** the card says that these cohorts show no measured dependence, with the interval.
- In every case the papers of the four lines get one sentence with the figure of their line in the next
  version. No model and no released file changes.

## What this does not do

- It does not separate sex or age from what goes with them. Inside a cohort the older group has more
  apnoea, more illness and more medication, and the men have more apnoea than the women. A difference is a
  difference between groups, not an effect of sex or of age. The text on apnoea severity has the same
  limit from the other side, and I make no joint model of the three.
- It says nothing of people under 18, and nothing of healthy young adults: the cohorts are community and
  family studies of mostly middle-aged and older people.
- The stages come from one scoring of one night. Older sleep is harder to score for the human scorer too,
  so a part of a lower kappa can be disagreement of the reference with itself.
- It does not cover the clinic test set of the papers: I hold no sex and no age for those nights.
- It does not cover the EEG lines. An EEG model was scored on one of the five cohorts only.

The result goes in `2026-12-13-kappa-by-sex-and-age.result.md` in this folder, with its own time stamps.
