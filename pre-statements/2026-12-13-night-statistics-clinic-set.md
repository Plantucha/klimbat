# Pre-statement: the figures of a sleep report and the confusion tables, nine released stagers, clinic test set

Written 13 December 2026, 03:37 (UTC), before the read. Author: Michal Planicka.

## Why

The papers and the README score a stager with kappa. A reader of a sleep report looks at other figures
first: the sleep time of the night, the time to fall asleep, the wake in the night, the time to the first
REM sleep. Kappa does not give the error of these. The papers also give no full table of confusions for
most lines, so a reader cannot see where the lost deep sleep goes or what wake is taken for.

The stored outputs of the released stagers on the clinic test set answer both questions. So the question
costs no model run.

## The files

The protocol and the script are in [`benchmarks/night-statistics`](../benchmarks/night-statistics/), and
this text pins them:

```
cbf49e96439b8d76d205c457b7191a9854dcd6f317ea95ce1b29384957ca07d0  benchmarks/night-statistics/night_stats.py
2416326001a02767ded78166ff1353929f26efd76ebba2dec403c24913edba65  benchmarks/night-statistics/README.md
```

The protocol was written before any run, and I have run the script on no night that has a human stage: only
its self-test, which makes its own nights. A second reviewer read the script and the protocol before this
text, and I repaired what the reviewer found: a night without an output file had been left out without a
count. After the last reading I added four sentences to the protocol and changed no line of the script.

## The read

One read for each stager, by the scoring session, once. No model runs: the session uses the stored
probabilities of the first run of the [deep-sleep benchmark](../benchmarks/n3-duration/README.md) of
5 December 2026.

The stored files are not in the form the script reads, and some of their folders hold nights of other
corpora too. So before the read the session writes, for each stager, a folder of its own with one
probability file for each of the 994 nights, in the form the script reads (`<id>.post.f32`), and one folder
with the 994 tables. This step copies numbers and runs no model. For the formula body line the session
writes the mean of the probabilities of the heart formula and the oximeter formula, night by night, as on
5 December. The check of kappa below is the test of this step: a wrong folder, a wrong night or a wrong
order of the four classes does not give the kappa of 5 December to four decimals.

- **Nights:** the 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018. A night
  needs 240 scored epochs.
- **Stagers:** the EEG network line, the smallest EEG network, the heart line, the strap line, the heart
  formula, the oximeter line, the oximeter formula, the body line and the formula body line. The EEG
  formula is not read: the scoring session reads that formula on these nights no further.
- **The check first:** for each stager the script prints the pooled kappa. It must equal the kappa of the
  same files in the table of the deep-sleep benchmark to four decimals: 0.7132, 0.7015, 0.5375, 0.5162,
  0.4303, 0.5104, 0.4018, 0.5585 and 0.4614, in the order of the list above. The session gives that kappa
  and the number of nights to the script (`--kappa`, `--nights 994`), and the script prints no figure of a
  quantity when either differs. If that happens, no figure of that stager is used until the right files are
  found, and the result says so.
- **One folder for one stager.** The script refuses a night that has both a stage file and a probability
  file, and it stops when a night has no output file.

## The figures

For each stager, as the protocol defines them:

1. For each of seven quantities (total sleep time, sleep efficiency, sleep onset latency, wake after sleep
   onset, REM latency, minutes of REM sleep, minutes of light sleep): the mean absolute error against the
   human scorer with its central 95 % over nights drawn again 2,000 times, the same error for a constant
   guess, the skill, the bias with the 95 % limits of agreement, and the rank correlation.
2. The table of confusions over all scored epochs, with recall, precision and F1 of each of the four
   classes.

Nothing else is read: no figure by sex, age or severity, no other definition of sleep onset, no value of a
single night. A different quantity would be a new text.

## What I expect

I have seen no figure of this kind for any of these stagers. These are guesses, stated so that they can be
wrong.

- **Total sleep time.** Every stager is below the constant guess (the whole interval of its error under the
  error of the guess). Mean absolute error: 15 to 30 minutes for the two EEG stagers, 30 to 55 minutes for
  the seven without EEG.
- **Sleep onset latency.** The two EEG stagers are below the constant guess. Of the seven without EEG I
  expect at least four to be not apart from it or above it: the latency hangs on single epochs, and these
  stagers call quiet wake sleep.
- **Wake after sleep onset.** Bias below zero (too little wake) for at least five of the seven stagers
  without EEG.
- **REM latency.** The widest limits of agreement of the seven quantities for every stager without EEG, and
  a rank correlation under 0.5 for each of them.
- **Confusions.** For every stager without EEG the largest share of the human scorer's deep sleep that is
  not called deep is called light, and recall of deep sleep is the lowest of the four classes. For every
  stager the largest error of wake is light sleep.

## What each outcome means

- The read decides nothing. No model is chosen, changed or dropped by it, and no released file changes.
- The figures go into the protocol's page under "Results" as they fall, with the printed output, and one
  table into the README. The model card of each stager gets its row and its table of confusions.
- **A stager that is not below the constant guess for a quantity:** its card and the README say in plain
  words that the stager does not know this figure of a single night better than one number for every
  night.
- **A guess above that fails** is reported as failed, with the figure.
- The papers of the four lines get the rows of their stagers in the next version.

## What this does not do

- It does not test a sleep report as a product would make it. A product would smooth the stages and ask
  for some minutes of unbroken sleep before it calls sleep onset. The protocol adds no such rule.
- The human count is one scoring of one night, and it is not the truth; scorers differ most at sleep
  onset.
- One clinic, referred patients, one night each: the figures do not carry over to healthy sleepers at
  home or to a device worn at home.
- These nights were scored for kappa several times while the lines were built. No model was chosen by a
  quantity of this read; the nights are still not untouched.
- Five classes are not read: the stagers give four.

**On the order.** This text was stamped before the read and was pushed to the public repository together
with its result, not before the read as the earlier texts were. The time stamps carry the order.

The result goes in `2026-12-13-night-statistics-clinic-set.result.md` in this folder, with its own time
stamps.
