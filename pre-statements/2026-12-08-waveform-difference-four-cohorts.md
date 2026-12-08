# Pre-statement: the waveform difference of the heart line on four cohorts, without MrOS

Written 8 December 2026, 19:37 (UTC), before the read. Author: Michal Planicka.

## Why

The read of 7 December ([result](2026-12-07-restricted-cohorts-heart-strap.result.md)) found the heart line
0.0166 below its feature member on the pool of five restricted cohorts. Section 4.2 of the ECG paper then
reported that the beat quality step of the detector discards good beats on a part of the nights of the
Osteoporotic Fractures in Men Study (MrOS). That cohort has the largest difference (−0.0363) and 47.5 % of
its scored epochs hold no mean beat interval. So the pooled figure mixes a comparison of two models with a
fault of the feature tables in one cohort. A review asked for the pooled difference without that cohort.

## The read

One figure, by the scoring session, once. No model runs and no table is built: the posteriors of the read of
7 December are used as they are.

- Nights: the scored nights of visit 1 and visit 2 of the Sleep Heart Health Study, of the Multi-Ethnic Study
  of Atherosclerosis and of the Cleveland Family Study, as in the read of 7 December. No MrOS night.
- Figure: Cohen's kappa on four classes, pooled over the epochs of the four cohorts, of the heart line and of
  its feature member scored alone; the difference, heart line minus feature member, paired, with a 95 %
  interval from 2,000 resamples of nights.
- The cohort figures are not read again. They are printed in the result of 7 December.

## What I expect

The four cohort differences already printed are −0.0013, −0.0043, −0.0245 and −0.0021. Their pool must lie
between the smallest and the largest. I expect −0.004 to −0.012, with the interval wholly below zero.

## What each outcome means

- **Below zero, interval wholly below zero:** the waveform member does not carry to these cohorts without
  MrOS as well. The paper prints this figure beside −0.0166 and says that the size on the pool of five
  owes a part to the fault in the MrOS tables and that the direction does not.
- **Interval holds zero:** the paper says that outside MrOS the waveform member neither adds nor costs on
  the pool, and that the pooled loss of 7 December comes from MrOS and from one other cohort (−0.0245).
- **Above zero, interval wholly above zero:** cannot follow from four cohort differences that are all
  negative. If it is printed, the reader is wrong, and I say so and find the error before any text changes.
- The advice of the model card (use the heart line without its waveform networks on recordings like these)
  stands unless the interval holds zero.

## What this does not do

It measures no repair. The repaired beat quality step has its own text
([`2026-12-08-beat-quality-step-repair.md`](2026-12-08-beat-quality-step-repair.md)). It reads no new night.
