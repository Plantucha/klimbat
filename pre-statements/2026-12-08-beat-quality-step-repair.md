# Pre-statement: a repaired beat quality step for the heart and strap feature members

Written 8 December 2026, 19:08 (UTC), before the read. Author: Michal Planicka.

## Why

Section 4.2 of the ECG paper (version 4) reports that the beat quality step of the detector behind the
feature members discards good beats on a part of the nights of the Osteoporotic Fractures in Men Study
(MrOS), and that my table builder reads the quality mark of a beat at another beat's position. The paper
proposes no repair, because I did not then know what stands at the extreme value of those recordings. A
second review named two more things: the effect of the position error on the features that use the height
of the R wave is not measured, and the probe behind the figures of Section 4.2 is not in the repository.

This text fixes one repaired step, says what I will print without labels, and says how the one read with
labels will be judged. Nothing here is chosen with a label.

## What I know, without labels

From the look of 7 December (in the paper): on the median MrOS night the share of 30 s epochs with a mean
beat interval is 0.785, and 0.975 if the step is left out. All of the loss comes from one term: a beat is
discarded when more than three samples of its window stand at the largest or smallest value the recording
holds. A limit that grows with the sampling rate gives back under a third of the lost epochs.

From a further look of 8 December on the same 20 nights of each cohort (no label, no score):

- **It is not my integer conversion.** The builder scales a lead and cuts it at a fixed integer limit before
  the detector sees it. I expected that this cut made the extreme value. It did not: of the 15 MrOS nights
  where the term fires on 1 % of the beats or more, none has its extreme value at that limit, and no sample
  stands there. The same holds in the other four cohorts.
- **What stands at the extreme value.** MrOS, 20 nights: on 9 the peak of the beat is at the extreme value on
  half or more of the discarded beats; on 5 the extreme value is within 40 ms of the peak and the peak is not
  at it; on 1 it is away from the peak; on 5 the term fires on under 1 % of the beats.
- **The rate matters.** The same 20 nights read at half the rate (256 Hz): 6, 3, 0 and 11 nights. Six nights
  move to "under 1 %".
- **The beat times at those beats are worse, not as good.** I counted how often a beat stands in a regular
  stretch of twelve intervals. The share is lower at the discarded beats than at the beats the step does not
  touch: by 0.14 on the median MrOS night (0.62 against 0.87), and by 0.62 to 0.78 on the median night of
  visit 2 of the Sleep Heart Health Study, the Multi-Ethnic Study of Atherosclerosis and the Cleveland Family
  Study. Visit 1 of the Sleep Heart Health Study has too few nights with both figures.

So the term is right to discard such beats for their time as well as for their height. What is wrong in it is
that its limit is a count of samples: three samples are 12 ms at 256 Hz and 6 ms at 512 Hz.

## The repaired step, fixed now

1. **Position.** Every figure of a beat (quality, time, height) is read at the position of that beat. This
   is a bug with one right answer.
2. **The limit in time.** The term discards a beat when more than `max(3, 3 × rate / 256)` samples of its
   window stand at an extreme value of the recording. At 256 Hz and below this is the released step; at
   512 Hz the limit is six samples.
3. **Nothing else changes.** The quality limit stays 0.3. The term still discards the beat for its time and
   for its height. The detector, the windows and the features are the released ones.

I considered and dropped a larger repair (one mark for the time of a beat and one for its height, with the
time taken from the flanks of a cut peak). The beat times at the discarded beats are less regular, so that
repair is not supported by what I measured.

## What I print before the read, with no label

For the 14,492 nights of the five cohorts and the 994 nights of the clinic set, from the feature tables built
with the released step and with the repaired step:

- the share of epochs with a mean beat interval, a cohort, for each step;
- for each feature that uses the height of the R wave: the share of epochs where the two tables differ, and
  the median size of the difference against the spread of the feature. This bounds the effect of the
  position error on those features;
- the same two figures for the interval features.

The probe that made the figures of Section 4.2 and of this text goes into the repository in a form that
runs on the released detector file, with the result text of this read.

## The read

One arm. The released feature networks of the heart line and of the strap line, with no new fit, score each
night alone on the tables built with the repaired step. The heart line is the released mean with its
waveform member, which does not change. The scoring session, which holds the labels, reads each figure once.
I have not opened a stage of these nights and will not.

Figures: Cohen's kappa on four classes, pooled over the epochs of a cohort, for the feature member, the heart
line and the strap line, on each of the five cohorts, on their pool and on the clinic set; beside each the
figure already printed for the released step on the same nights, and the difference with a 95 % interval
from 2,000 resamples of nights.

These nights are not new. Other arms have been read on them. That is acceptable here only because the step
is fixed above from figures without labels and nothing is left to choose after the read.

## What I expect

- MrOS, feature member of the heart line: higher by 0.000 to 0.020. The repaired limit gives back under a
  third of the lost epochs, so the gain is small if there is one.
- The other four cohorts and the clinic set: within 0.003 of the printed figure, either way. Only the
  position changes there (and the limit on the nights of the Cleveland Family Study recorded above 256 Hz).
- The waveform verdict of Section 4.2 keeps its direction in every cohort.

## What each outcome means

- **The repaired step is taken** if no cohort and not the clinic set falls by more than 0.003 for a line.
  Then the next version of the feature code carries it, with the released weights, and the paper prints the
  figures of both steps. A gain on MrOS is not required: the position error is an error.
- **A fall of more than 0.003 somewhere:** the released step stays in the code. The paper reports the
  repair, its figures and the fall, and names the position error as a known error with its measured effect.
- **A gain on MrOS of 0.005 or more:** the paper says that a part of the distance between the two members
  there was the step, and gives the part.
- In every case the network weights do not change. A new fit on repaired tables would be a further text.

## What this does not do

It does not explain every MrOS night: on 5 of 20 nights the extreme value is near the peak and not at it,
and I do not know what the recorder did there. It does not test a strap recording. It reads no night that no
arm has read.
