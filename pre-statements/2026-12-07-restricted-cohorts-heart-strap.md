# Pre-statement: the released heart and strap lines on five restricted cohorts

Written 7 December 2026, 07:06 (UTC), before the read. Author: Michal Planicka.

## Why

The ECG paper says that the released heart line and the strap line "have not been evaluated on the
restricted cohorts", because their waveform networks had no posteriors for those nights (Section 4.2). The
table there belongs to an earlier model. An outside review of version 0.2.0 named this gap. The text
`2026-12-06-restricted-cohorts-oximeter-body.md` of this folder covers the oximeter and body lines and
leaves these two lines out. This text covers them.

No released model was fitted on any night of these cohorts.

## The nights

The five cohorts of the earlier text, as loaded for the earlier reads: 14,492 nights carry an ECG lead and a
breathing belt. An arm uses every one of them for which the waveform networks gave a posterior; the session
reports each count.

## What I made before this text, with no label read

- **The waveform networks.** From each recording I read one ECG lead from the start of the recording to the
  end of the last scored epoch. I opened no annotation and no stage file. The public code prepared it
  (`networks/klimbat_nets.py`, function `prepare_wave`) and the 15 released waveform networks scored each
  night alone. I stored the plain mean of the 15. Nights scored: 14,492 of 14,492; none was refused.
- **The feature networks** of the heart line and of the strap line scored each night alone for the earlier
  text; the two folders of means are the ones named there.

I computed no score and opened no stage.

Short hashes (SHA-256 over the SHA-256 of each file, files in byte order of their names): waveform mean
`48836e4a1213a7d2`; heart feature mean `fecaf06216ef821a`; strap feature mean `f6e2e05e835e92de`.

## Checks before this text, with no label read

The two tools that wrote these posteriors are lab code. An outside reviewer read them and named three
assumptions that nothing in them tested. I wrote a checker that tests them after the fact, without labels;
the reviewer read the checker before its run and its result after it. Its pass rule was fixed before the run.

- **The inputs of the feature networks, on every scored night.** The column names of the night's tables are
  the input names of the network's config, in the same order: on 14,492 of 14,492 nights for the heart line
  and for the strap line. Every stored posterior has the rows of its night and four columns.
- **The waveform posteriors, every file.** 14,492 files for 14,492 names; each has the epoch count of its
  night; no value that is not finite; every row sums to 1; no epoch lies past the end of its recording.
- **The time alignment, on a sample.** On 40 nights a cohort, chosen by a hash of the name, I found the
  beats in the lead as the waveform tool reads it and compared the mean beat interval around each epoch with
  the same quantity in the feature table, at shifts of up to 10 minutes each way. In each of the five cohorts
  the mean agreement peaks at shift 0. Of the 200 sampled nights, 176 could be judged; on all 176 the peak
  of the change from epoch to epoch lies within 10 s of zero. On the plain values, one night of each of two
  cohorts peaks further away.

What these checks do not prove:

- The alignment check is a test for a fault of the code, which would move every night of a cohort. It is
  not a test of each night: 176 judged nights are 1.2 % of the nights, its shift grid is 5 s, and 24 sampled
  nights were not judged (too short, a lead at its rail, a table with too few beat intervals).
- A posterior is tied to its night by its file name and its epoch count only.
- The name check does not exclude a changed order inside one block of columns.
- **One cohort, the lead.** In the Cleveland Family Study all 730 nights carry two ECG leads. The waveform
  tool took the second. Both leads give the same beat times, so the alignment check cannot show that the
  feature code read the same lead. The waveform member of this cohort is not proven to sit on the lead that
  the feature tables were built from.

## Epochs without a measured beat interval

The heart feature table holds no mean beat interval for an epoch when under half of the 60 s window around
it gave beats. The checker counted such epochs: 4,044,947 of 17,246,004 (23.5 %), and on 2,207 of the 14,492
nights more than half of the epochs. This is the table's rule; it is not a count of flat leads, because a
noisy stretch that drops beats counts the same. On such an epoch the feature networks of both lines scored
inputs marked "not measured". The waveform networks read the lead itself. The posteriors stay as written.

I hold these two pooled counts only. I do not hold the split by cohort or the count of nights on which every
epoch is such, and I expect them to differ much between cohorts. The read gives them (see below).

## What is read

- **The arms**, formed as released (`networks/README.md`, the table of lines), every member scored one
  night at a time:
  - heart line: (M + W) / 2, with M = (F + R) / 2 the heart member of the earlier text, scored alone
  - strap line: (F + W) / 2, with F the mean of the 5 strap feature networks, which read no breathing belt
  - the waveform member W by itself
- **No batched arm.** The waveform networks have no batched posteriors, so these lines have one figure
  each: the one a user gets.
- **The main figures**, for each arm, on every scored epoch as the tools wrote it: four-class kappa pooled
  over the five cohorts, and for each cohort; the central 95 % of each, over persons drawn again 2,000 times
  inside each study, as in the earlier text; recall of each class, pooled. Paired on the same drawn persons:
  the heart line minus M scored alone (the worth of the waveform member); the heart line minus the strap
  line (the worth of the belt and the raw-seconds networks).
- **Beside each main figure, the same figure on the measured epochs only**: the epochs whose heart feature
  table holds a mean beat interval (column `ecg.meanNN@60s` is a number). Pooled and for each cohort.
- **The counts, for each cohort and pooled, read from the tables without labels**: scored epochs; epochs
  without a mean beat interval; nights; nights with more than half such epochs; nights on which every epoch
  is such.
- **The method** is otherwise the one of the earlier reads of this folder.

## The check before the figures

The session checks the three hashes above. It prints M scored alone, pooled, which the read of the earlier
text has already given; another figure stops the read as a wrong folder.

## What I expect

- **The waveform member adds.** On the clinic set the waveform network raised the heart ensemble by 0.013.
  I expect the heart line above M on the pool, by 0.005 to 0.02, with the interval above zero.
- **Not on every cohort.** The ECG lead and its sampling rate differ between these cohorts (50 to 512
  samples a second in the recordings this run logged), and the waveform networks met few such recordings in
  the fit. I expect at least one cohort where the heart line is not above M, and I expect W by itself well
  below M (0.05 or more) on the pool.
- **The strap line** below the heart line by 0.01 to 0.04, as on the clinic set (0.022).
- **Level.** A pooled heart line between 0.55 and 0.58.
- **The measured epochs.** I expect each line higher on the measured epochs than on all epochs, by 0.01 or
  more on the pool, and the waveform member's worth (heart line minus M) larger on all epochs than on the
  measured ones, because on an unmeasured epoch W is the only member with a signal of that epoch.
- **The counts.** I expect one cohort to hold most of the nights with more than half unmeasured epochs.

## What follows from each outcome

No model changes; the weight files are the released ones. Nothing is chosen from this read.

- The figures go into the ECG paper (Section 4.2), the heart model card and the README as they fall, and
  the sentence that the released lines were not evaluated on the restricted cohorts is replaced. Both
  figures of an arm are given, with both epoch counts; the main figure is the one on all scored epochs.
- If the heart line is below M on the pool, with the interval wholly below zero, the paper says that the
  waveform member did not carry to these cohorts and that a user of such recordings is better served by M.
  I change no weight and no line.
- If a cohort's heart line is 0.02 or more below M, I look at that cohort's lead without labels (rate,
  amplitude, share of flat signal) before any text changes, and report what I find.
- If in a cohort more than half of the scored epochs have no mean beat interval, the paper says for that
  cohort that its heart and strap figures describe mostly the waveform member, and gives the count.
- The limits of the checks above are named with the figures. The text does not say that every night passed
  a check.

## What is not read

The body line and the oximeter line (the earlier text). The heart formula, which has no posteriors for
these cohorts. A wrist-worn set and a guard cohort that the earlier reads kept apart stay apart.

## The read

One read for each arm, by the scoring session, which builds no model. The three limits of the earlier text
bind it: a set that is locked stays unread; the session uses no set that it would have to read a second
time; only pooled figures leave it, no value of a single night or person. The result is written as
`2026-12-07-restricted-cohorts-heart-strap.result.md` in this folder, with its own time stamps.
