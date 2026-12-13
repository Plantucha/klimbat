# The night-statistics benchmark

**Question.** How well does a stager give the figures of a sleep report for one night, and which stages
does it confuse?

**Status: protocol written on 13 December 2026 (UTC), before any run.** The results will stand below the protocol,
with the date of the run. The protocol is not changed to fit them. A pre-statement in
[`pre-statements`](../../pre-statements/) pins this file and the script by their hashes, with time stamps.

## Why a separate benchmark

The papers score a stager with kappa: is each 30 seconds given the right stage? A clinician and a person
who reads a sleep report look at other figures first: how long did I sleep, how long did it take to fall
asleep, how much was I awake in the night, when did the first REM sleep come. Kappa does not give them. A
stager can have a fair kappa and still be 40 minutes off in the sleep time of a night, and a latency
hangs on a few epochs that weigh almost nothing in kappa.

The papers also print recall by class in places, and no full table of confusions for most lines. A
reader cannot see from them where the lost deep sleep goes, or what wake is taken for.

The minutes of deep sleep have their own benchmark, [`n3-duration`](../n3-duration/README.md).

## Protocol

**The nights.** The 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018, one
night per person, in no fit. A night needs 240 scored epochs (2 hours); a night with fewer is left out and
counted. A table that the loader marked as not built holds no stages; it is left out and counted. The script
prints both counts and the number of pooled nights in its first line, and the three add up to the tables.
A night that has a table and no output file of the stager stops the run, and no figure is given: a stager is
not graded on the nights it chose to score. The number 994 is not built into the script, which can serve
other sets of nights: the run of this benchmark gives it to the script (`--nights 994`), the script then
prints no figure with any other number of pooled nights, and the first line of the printed output is the
record of it. The number of pooled nights is known before this run without a new look at the stages: the
first run of the deep-sleep benchmark, under the same rule, found none of the 994 nights under 240 scored
epochs. If the script still pools another number, the tables are not the same ones, and no figure is given.

**What else stops a run.** The script gives no figure, and ends with a message, when two tables hold the
same night (the tables of one loader tag are chosen with `--tag`), when a stage in a table is not a whole
number or is above 3, when a stage file holds a letter other than W, L, D, R, when a probability file is
not rows of four finite numbers, and when the output of a night has another number of epochs than its
table. These checks are made for every night with stages, also for one that is then left out for its
length. Two tables of one night are refused also when both are marked as not built. A table with stages
and without a night id ends the run with an error of the interpreter and no figure. No message names a
night.

**Time.** All quantities are counted on the epochs that carry a human stage, in their order, for the
human scorer and for the stager alike. An epoch without a human stage is not part of the night for either
side. The first and the last scored epoch stand for lights off and lights on: I read no such marks.

**The quantities**, each for the human scorer and for the stager:

| Quantity | Definition |
|---|---|
| total sleep time, minutes | 0.5 × the number of epochs staged light, deep or REM |
| sleep efficiency, points | the share of the scored epochs staged as sleep, × 100 |
| sleep onset latency, minutes | 0.5 × the number of epochs before the first epoch of sleep. One epoch of sleep is enough; there is no rule of persistence. A night without sleep has the length of the night |
| wake after sleep onset, minutes | 0.5 × the number of wake epochs from the first epoch of sleep to the end. Not defined for a night without sleep |
| REM latency, minutes | from the first epoch of sleep to the first epoch of REM. Not defined for a night without REM |
| REM sleep, minutes | 0.5 × the number of epochs staged REM |
| light sleep, minutes | 0.5 × the number of epochs staged light (N1 and N2) |

A night on which a quantity is not defined for one side is left out of that quantity, and the script
prints how many such nights there are on each side, also when fewer than two nights remain and no figure
is given. A night needs 240 scored epochs, so no night is empty.

**The stagers.** The nine stagers of the first run of the deep-sleep benchmark, from the same output
files: the EEG network line, the smallest EEG network, the heart line, the strap line, the heart formula,
the oximeter line, the oximeter formula, the body line and the formula body line (the plain mean of the
heart formula and the oximeter formula). Each as released, with the largest probability as the stage. The
EEG formula is not read: the scoring session read that formula on these nights before and reads it no
further.

**One folder for one stager.** The output folder holds the files of one stager, one file for each night:
its stages as letters, or its four probabilities for each epoch. The script prints how many files of each
kind it read. A night with both kinds of file is refused, because one of the two may be left from another
stager.

**A check before the figures.** The script prints the pooled kappa of the run. It must equal, to four
decimals, the kappa that the first run of the deep-sleep benchmark printed for the same stager
([`n3-duration`](../n3-duration/README.md), column "Kappa of the same files"). The run gives that kappa to
the script (`--kappa`), and the script makes the comparison: if the two differ, the outputs are not the same
files, the script ends with status 1 and prints no figure of a quantity.

**The figures**, for each stager and each quantity, over nights:

| Figure | Meaning |
|---|---|
| mean absolute error | the primary figure; with its central 95 % over nights drawn again 2,000 times |
| the same for a constant guess | every night is given the median of the human scorer over the same nights |
| skill | 1 − error of the stager / error of the constant guess |
| bias and 95 % limits of agreement | mean and mean ± 1.96 SD of stager minus human |
| rank correlation (Spearman) | does the stager order the nights by this quantity? |

And once for each stager, pooled over all scored epochs of these nights: the table of confusions (row =
human, column = stager, in per cent of the row), with recall, precision and F1 of each class.

**Reading rules.**

1. One read per stager, by a session that builds no model. Only the pooled figures above are printed;
   no value of a single night.
2. The run decides nothing. No model is chosen, changed or dropped by it.
3. A model changed after its read is a new model and is read again; both reads are reported.

**What the benchmark cannot say.**

- The human count is not the truth. Two trained scorers differ in the same night, most of all at sleep
  onset, where the first epochs of light sleep are the hardest to agree on.
- The latencies rest on single epochs. One epoch of sleep called too early moves the onset by all the
  time between. A report for a user would ask for some minutes of unbroken sleep; this protocol does not,
  so that it adds no rule of its own to the stagers. The latency errors here are therefore an upper view
  of what a careful report would show.
- The constant guess uses the median of the test nights themselves, which favours the guess.
- One clinic, referred patients, one night each. The figures do not carry over to healthy sleepers at
  home.
- These nights were scored for kappa several times while the lines were built. No model was chosen by a
  quantity of this benchmark, so for these quantities the nights are less used than for kappa; they are
  still not untouched.

## Run it on your own outputs

```bash
python benchmarks/night-statistics/night_stats.py <tables dir> <output dir> [--tag TAG] [--nights N] [--kappa K]
python benchmarks/night-statistics/night_stats.py --selftest
```

The tables are those of `loader/build-cache.mjs`. The output folder holds the files of one stager, one
file for each night: `<id>.stages.txt` (letters W, L, D, R) or `<id>.post.f32` (four probabilities for each
epoch), as the scoring scripts of this repository write them. With `--nights` and `--kappa` the script
refuses to print a figure unless the number of pooled nights and the pooled kappa are the ones given.

## Results

**First run, 13 December 2026: the released models.** Run by the scoring session, which builds no model, on
the 994 nights, once for each stager, from the stored outputs of the first run of the deep-sleep benchmark.
No night had fewer than 240 scored epochs. For every stager the pooled kappa equalled the kappa of that run to
four decimals. The read was stated in a [text](../../pre-statements/2026-12-13-night-statistics-clinic-set.md)
that was time-stamped before it. The
[result](../../pre-statements/2026-12-13-night-statistics-clinic-set.result.md) holds the printed output, the
step that brought the stored outputs into the form the script reads, and the guesses of the text against the
figures. The protocol above is unchanged. The file that the text pins by its hash is this file before this
section was filled; it is in the history of the repository.

**Mean absolute error of one night, with the central 95 %.** The head of each column gives the error of the
constant guess.

| Stager | Total sleep time, min (guess 52.2) | Sleep efficiency, points (guess 9.8) | Sleep onset latency, min (guess 6.7) | Wake after sleep onset, min (guess 40.4) | REM latency, min (guess 68.7 to 70.6) | REM sleep, min (guess 27.0) | Light sleep, min (guess 49.7) |
|---|---|---|---|---|---|---|---|
| EEG network line | 22.1 (20.5 to 23.8) | 4.9 (4.6 to 5.3) | 9.6 (8.6 to 10.7) ‡ | 18.8 (17.3 to 20.4) | 29.1 (25.7 to 32.5) | 11.6 (10.7 to 12.4) | 34.6 (32.7 to 36.7) |
| smallest EEG network | 26.0 (24.2 to 27.8) | 5.8 (5.4 to 6.2) | 10.4 (9.1 to 11.7) ‡ | 21.2 (19.7 to 22.8) | 30.7 (27.2 to 34.6) | 13.3 (12.3 to 14.4) | 52.3 (49.9 to 55.0) ‡ |
| heart line | 35.3 (33.2 to 37.6) | 7.9 (7.4 to 8.4) | 12.5 (11.0 to 14.0) ‡ | 29.2 (27.3 to 31.2) | 52.4 (47.7 to 57.4) | 22.7 (21.2 to 24.1) | 51.7 (49.1 to 54.3) † |
| strap line | 34.1 (31.9 to 36.5) | 7.6 (7.1 to 8.2) | 9.6 (8.6 to 10.6) ‡ | 30.7 (28.6 to 32.9) | 56.6 (51.7 to 61.5) | 21.9 (20.5 to 23.3) | 52.9 (50.3 to 55.6) ‡ |
| heart formula | 47.8 (45.5 to 50.4) | 10.7 (10.2 to 11.3) ‡ | 12.5 (11.5 to 13.5) ‡ | 42.3 (40.1 to 44.7) † | 79.3 (74.0 to 84.6) ‡ | 30.5 (28.8 to 32.3) ‡ | 51.0 (48.4 to 53.7) † |
| oximeter line | 35.5 (33.3 to 37.8) | 7.9 (7.4 to 8.4) | 10.7 (9.8 to 11.7) ‡ | 32.2 (30.2 to 34.3) | 55.8 (50.8 to 60.6) | 23.4 (22.0 to 24.8) | 51.3 (48.7 to 53.9) † |
| oximeter formula | 42.8 (40.4 to 45.2) | 9.6 (9.1 to 10.2) † | 10.3 (9.4 to 11.2) ‡ | 38.4 (36.2 to 40.6) † | 65.6 (60.7 to 70.4) | 28.9 (27.4 to 30.6) ‡ | 51.1 (48.8 to 53.7) † |
| body line | 41.2 (38.9 to 43.5) | 9.1 (8.6 to 9.7) | 14.6 (13.3 to 15.8) ‡ | 33.1 (31.2 to 35.0) | 49.8 (45.4 to 54.4) | 21.8 (20.4 to 23.3) | 48.4 (46.0 to 50.8) † |
| formula body line | 41.5 (39.3 to 43.9) | 9.3 (8.8 to 9.9) † | 10.7 (9.8 to 11.7) ‡ | 37.1 (35.0 to 39.3) | 66.7 (62.0 to 71.7) † | 28.8 (27.1 to 30.4) ‡ | 49.2 (46.8 to 51.9) † |

† not apart from the constant guess (the interval of the error holds the error of the guess); ‡ above it, that is worse than the guess (the whole interval lies above). No mark: below the guess. For REM latency a night needs REM sleep by both sides, so the nights differ a little between the stagers,
and the guess with them.

**Bias, stager minus human, with the 95 % limits of agreement.**

| Stager | Total sleep time, min | Sleep efficiency, points | Sleep onset latency, min | Wake after sleep onset, min | REM latency, min | REM sleep, min | Light sleep, min |
|---|---|---|---|---|---|---|---|
| EEG network line | -11.5 (-75.7 to +52.7) | -2.5 (-16.8 to +11.7) | +7.8 (-28.4 to +44.0) | +3.7 (-56.3 to +63.7) | +3.4 (-117.2 to +124.0) | +0.6 (-34.0 to +35.3) | +0.5 (-92.4 to +93.4) |
| smallest EEG network | -19.5 (-85.3 to +46.3) | -4.3 (-18.7 to +10.1) | +8.4 (-34.4 to +51.2) | +11.1 (-49.2 to +71.4) | -0.1 (-125.7 to +125.5) | +4.2 (-37.2 to +45.7) | -42.9 (-142.7 to +56.8) |
| heart line | -10.8 (-108.9 to +87.2) | -2.4 (-24.2 to +19.3) | +8.4 (-40.8 to +57.6) | +2.5 (-82.0 to +86.9) | +8.6 (-168.1 to +185.4) | -15.3 (-73.6 to +43.0) | +11.3 (-116.2 to +138.8) |
| strap line | +8.9 (-88.9 to +106.7) | +2.0 (-19.9 to +23.9) | +3.8 (-32.0 to +39.6) | -12.7 (-99.4 to +74.1) | -2.3 (-187.8 to +183.2) | -9.2 (-68.5 to +50.1) | +15.5 (-114.6 to +145.5) |
| heart formula | -21.6 (-137.2 to +94.1) | -4.7 (-30.6 to +21.2) | +7.1 (-31.0 to +45.3) | +14.4 (-92.9 to +121.8) | +41.8 (-167.1 to +250.8) | -23.4 (-91.4 to +44.6) | +6.2 (-123.9 to +136.3) |
| oximeter line | -9.5 (-106.8 to +87.9) | -2.0 (-23.8 to +19.8) | +7.7 (-25.0 to +40.5) | +1.7 (-88.6 to +92.1) | -13.8 (-196.1 to +168.4) | -8.6 (-70.9 to +53.6) | -11.6 (-138.7 to +115.4) |
| oximeter formula | -5.6 (-118.0 to +106.8) | -1.2 (-26.5 to +24.2) | +3.8 (-31.0 to +38.5) | +1.8 (-100.8 to +104.4) | -14.9 (-208.4 to +178.6) | -9.6 (-83.6 to +64.5) | -8.5 (-135.0 to +118.1) |
| body line | -30.0 (-123.4 to +63.4) | -6.6 (-27.2 to +13.9) | +12.8 (-30.5 to +56.0) | +17.2 (-66.4 to +100.8) | +8.9 (-159.1 to +176.8) | -14.5 (-70.5 to +41.5) | -9.9 (-129.3 to +109.4) |
| formula body line | -12.7 (-119.2 to +93.7) | -2.8 (-26.8 to +21.2) | +5.8 (-28.7 to +40.3) | +6.9 (-90.7 to +104.6) | +18.5 (-177.1 to +214.2) | -20.1 (-88.1 to +47.8) | +6.4 (-118.5 to +131.3) |

**Rank correlation over nights.**

| Stager | Total sleep time, min | Sleep efficiency, points | Sleep onset latency, min | Wake after sleep onset, min | REM latency, min | REM sleep, min | Light sleep, min |
|---|---|---|---|---|---|---|---|
| EEG network line | 0.900 | 0.868 | 0.603 | 0.851 | 0.787 | 0.862 | 0.685 |
| smallest EEG network | 0.883 | 0.858 | 0.598 | 0.849 | 0.748 | 0.830 | 0.664 |
| heart line | 0.730 | 0.637 | 0.393 | 0.679 | 0.548 | 0.616 | 0.422 |
| strap line | 0.732 | 0.613 | 0.336 | 0.641 | 0.482 | 0.594 | 0.388 |
| heart formula | 0.600 | 0.422 | 0.280 | 0.414 | 0.327 | 0.406 | 0.318 |
| oximeter line | 0.708 | 0.597 | 0.400 | 0.588 | 0.494 | 0.531 | 0.400 |
| oximeter formula | 0.596 | 0.384 | 0.269 | 0.429 | 0.416 | 0.298 | 0.304 |
| body line | 0.737 | 0.675 | 0.418 | 0.672 | 0.573 | 0.643 | 0.455 |
| formula body line | 0.665 | 0.495 | 0.350 | 0.499 | 0.430 | 0.412 | 0.346 |

**Confusions, pooled over 892,262 epochs.** The full tables are in the printed output below.

| Stager | Kappa | Recall: wake | light | deep | REM | Precision: wake | light | deep | REM | Wake called light, % | Deep called light, % | REM called light, % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EEG network line | 0.7132 | 0.855 | 0.856 | 0.610 | 0.854 | 0.747 | 0.854 | 0.807 | 0.845 | 13.6 | 38.3 | 12.4 |
| smallest EEG network | 0.7015 | 0.889 | 0.756 | 0.871 | 0.864 | 0.714 | 0.906 | 0.635 | 0.806 | 9.8 | 12.0 | 10.6 |
| heart line | 0.5375 | 0.719 | 0.795 | 0.548 | 0.587 | 0.633 | 0.762 | 0.632 | 0.794 | 26.6 | 43.0 | 35.9 |
| strap line | 0.5162 | 0.598 | 0.795 | 0.607 | 0.608 | 0.673 | 0.750 | 0.578 | 0.721 | 36.6 | 37.1 | 34.5 |
| heart formula | 0.4303 | 0.653 | 0.743 | 0.522 | 0.423 | 0.513 | 0.726 | 0.570 | 0.703 | 30.8 | 44.3 | 43.1 |
| oximeter line | 0.5104 | 0.696 | 0.738 | 0.642 | 0.576 | 0.622 | 0.772 | 0.531 | 0.676 | 25.2 | 33.3 | 32.5 |
| oximeter formula | 0.4018 | 0.565 | 0.704 | 0.604 | 0.437 | 0.528 | 0.728 | 0.486 | 0.522 | 32.5 | 35.8 | 40.7 |
| body line | 0.5585 | 0.819 | 0.761 | 0.576 | 0.607 | 0.594 | 0.791 | 0.646 | 0.805 | 16.8 | 40.0 | 30.5 |
| formula body line | 0.4614 | 0.650 | 0.758 | 0.577 | 0.452 | 0.560 | 0.740 | 0.566 | 0.688 | 30.2 | 39.6 | 41.9 |

**What the run says.**

- **Total sleep time: every stager is below the constant guess.** The two EEG stagers are 22 and 26 minutes
  off for a night, the heart, strap and oximeter lines 34 to 36 minutes, the body line and the three formula
  lines 41 to 48 minutes. The median night has 379 minutes of sleep.
- **Sleep onset latency: no stager is below the constant guess, and every one is above it,** the two EEG
  stagers too. Every stager calls the onset late (bias +3.8 to +12.8 minutes). The human median is 3.5
  minutes, so one number for every night is hard to beat on these nights, and the protocol asks for no
  minutes of unbroken sleep.
- **Wake after sleep onset:** seven stagers are below the guess; the heart formula and the oximeter formula
  are not apart from it.
- **REM latency has the widest limits of agreement** of the seven quantities: about two hours to either side
  for the EEG stagers and about three hours for the stagers without EEG. The heart formula is above the
  guess, and the formula body line is not apart from it.
- **Minutes of REM sleep:** every stager without EEG finds too little REM sleep (bias -8.6 to -23.4
  minutes). The three formula lines are above the guess.
- **Minutes of light sleep: only the EEG network line is below the guess.** The smallest EEG network and the
  strap line are above it, and the six others are not apart from it.
- **Wake, deep sleep and REM sleep are each mostly mistaken for light sleep.** Of the wake epochs 10 to 37 %
  are called light, of the deep epochs 12 to 44 %, of the REM epochs 11 to 43 %.
- **Kappa does not rank the stagers by these figures.** The body line has the highest kappa of the stagers
  without EEG (0.5585) and a larger error of the total sleep time (41.2 minutes) than the heart, strap and
  oximeter lines (34.1 to 35.5). It finds 30 minutes too little sleep a night: it calls too much wake
  (precision of wake 0.594).
- **Four of my ten guesses failed.** I expected the EEG stagers to be below the guess for the sleep onset
  latency, too little wake after sleep onset from the stagers without EEG, a rank correlation of the REM
  latency under 0.5 for each of them, and deep sleep as their class of lowest recall. The result file gives
  each guess with its figure.

### The printed output, as it fell

#### EEG network line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.7132
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   85.5  13.6   0.1   0.8   recall 0.855  precision 0.747  F1 0.797  share 17.7 %
  light   8.3  85.6   2.9   3.3   recall 0.856  precision 0.854  F1 0.855  share 57.7 %
  deep    0.6  38.3  61.0   0.1   recall 0.610  precision 0.807  F1 0.695  share 11.5 %
  REM     2.1  12.4   0.1  85.4   recall 0.854  precision 0.845  F1 0.850  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 364.2
  mean absolute error 22.1 (central 95 % over nights drawn again: 20.5 to 23.8); for a constant guess 52.2; skill +0.578
  bias, stager minus human -11.5; 95 % limits of agreement -75.7 to +52.7; rank correlation 0.900
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 81.9
  mean absolute error 4.9 (central 95 % over nights drawn again: 4.6 to 5.3); for a constant guess 9.8; skill +0.499
  bias, stager minus human -2.5; 95 % limits of agreement -16.8 to +11.7; rank correlation 0.868
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 9.5
  mean absolute error 9.6 (central 95 % over nights drawn again: 8.6 to 10.7); for a constant guess 6.7; skill -0.434
  bias, stager minus human +7.8; 95 % limits of agreement -28.4 to +44.0; rank correlation 0.603
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 66.5
  mean absolute error 18.8 (central 95 % over nights drawn again: 17.3 to 20.4); for a constant guess 40.4; skill +0.534
  bias, stager minus human +3.7; 95 % limits of agreement -56.3 to +63.7; rank correlation 0.851
REM latency, min: 946 nights (a value by the human only on 9, by the stager only on 13, by neither on 26)
  human median 133.2 (quartiles 85.5 to 205.9); stager median 134.2
  mean absolute error 29.1 (central 95 % over nights drawn again: 25.7 to 32.5); for a constant guess 70.2; skill +0.585
  bias, stager minus human +3.4; 95 % limits of agreement -117.2 to +124.0; rank correlation 0.787
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 58.2
  mean absolute error 11.6 (central 95 % over nights drawn again: 10.7 to 12.4); for a constant guess 27.0; skill +0.571
  bias, stager minus human +0.6; 95 % limits of agreement -34.0 to +35.3; rank correlation 0.862
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 260.0
  mean absolute error 34.6 (central 95 % over nights drawn again: 32.7 to 36.7); for a constant guess 49.7; skill +0.304
  bias, stager minus human +0.5; 95 % limits of agreement -92.4 to +93.4; rank correlation 0.685
```

#### smallest EEG network

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.7015
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   88.9   9.8   0.2   1.0   recall 0.889  precision 0.714  F1 0.792  share 17.7 %
  light  10.2  75.6   9.8   4.4   recall 0.756  precision 0.906  F1 0.824  share 57.7 %
  deep    0.7  12.0  87.1   0.2   recall 0.871  precision 0.635  F1 0.734  share 11.5 %
  REM     2.7  10.6   0.4  86.4   recall 0.864  precision 0.806  F1 0.834  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 358.8
  mean absolute error 26.0 (central 95 % over nights drawn again: 24.2 to 27.8); for a constant guess 52.2; skill +0.502
  bias, stager minus human -19.5; 95 % limits of agreement -85.3 to +46.3; rank correlation 0.883
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 80.5
  mean absolute error 5.8 (central 95 % over nights drawn again: 5.4 to 6.2); for a constant guess 9.8; skill +0.411
  bias, stager minus human -4.3; 95 % limits of agreement -18.7 to +10.1; rank correlation 0.858
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 9.0
  mean absolute error 10.4 (central 95 % over nights drawn again: 9.1 to 11.7); for a constant guess 6.7; skill -0.550
  bias, stager minus human +8.4; 95 % limits of agreement -34.4 to +51.2; rank correlation 0.598
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 73.8
  mean absolute error 21.2 (central 95 % over nights drawn again: 19.7 to 22.8); for a constant guess 40.4; skill +0.475
  bias, stager minus human +11.1; 95 % limits of agreement -49.2 to +71.4; rank correlation 0.849
REM latency, min: 946 nights (a value by the human only on 9, by the stager only on 18, by neither on 21)
  human median 133.5 (quartiles 85.5 to 206.0); stager median 133.8
  mean absolute error 30.7 (central 95 % over nights drawn again: 27.2 to 34.6); for a constant guess 70.5; skill +0.565
  bias, stager minus human -0.1; 95 % limits of agreement -125.7 to +125.5; rank correlation 0.748
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 61.0
  mean absolute error 13.3 (central 95 % over nights drawn again: 12.3 to 14.4); for a constant guess 27.0; skill +0.505
  bias, stager minus human +4.2; 95 % limits of agreement -37.2 to +45.7; rank correlation 0.830
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 214.5
  mean absolute error 52.3 (central 95 % over nights drawn again: 49.9 to 55.0); for a constant guess 49.7; skill -0.053
  bias, stager minus human -42.9; 95 % limits of agreement -142.7 to +56.8; rank correlation 0.664
```

#### heart line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.5375
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   71.9  26.6   0.4   1.1   recall 0.719  precision 0.633  F1 0.673  share 17.7 %
  light  11.5  79.5   6.0   3.0   recall 0.795  precision 0.762  F1 0.778  share 57.7 %
  deep    1.7  43.0  54.8   0.5   recall 0.548  precision 0.632  F1 0.587  share 11.5 %
  REM     4.3  35.9   1.1  58.7   recall 0.587  precision 0.794  F1 0.675  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 365.0
  mean absolute error 35.3 (central 95 % over nights drawn again: 33.2 to 37.6); for a constant guess 52.2; skill +0.323
  bias, stager minus human -10.8; 95 % limits of agreement -108.9 to +87.2; rank correlation 0.730
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 82.3
  mean absolute error 7.9 (central 95 % over nights drawn again: 7.4 to 8.4); for a constant guess 9.8; skill +0.197
  bias, stager minus human -2.4; 95 % limits of agreement -24.2 to +19.3; rank correlation 0.637
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 7.5
  mean absolute error 12.5 (central 95 % over nights drawn again: 11.0 to 14.0); for a constant guess 6.7; skill -0.861
  bias, stager minus human +8.4; 95 % limits of agreement -40.8 to +57.6; rank correlation 0.393
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 64.0
  mean absolute error 29.2 (central 95 % over nights drawn again: 27.3 to 31.2); for a constant guess 40.4; skill +0.277
  bias, stager minus human +2.5; 95 % limits of agreement -82.0 to +86.9; rank correlation 0.679
REM latency, min: 897 nights (a value by the human only on 58, by the stager only on 21, by neither on 18)
  human median 130.0 (quartiles 84.5 to 204.0); stager median 140.0
  mean absolute error 52.4 (central 95 % over nights drawn again: 47.7 to 57.4); for a constant guess 68.7; skill +0.238
  bias, stager minus human +8.6; 95 % limits of agreement -168.1 to +185.4; rank correlation 0.548
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 42.5
  mean absolute error 22.7 (central 95 % over nights drawn again: 21.2 to 24.1); for a constant guess 27.0; skill +0.159
  bias, stager minus human -15.3; 95 % limits of agreement -73.6 to +43.0; rank correlation 0.616
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 272.0
  mean absolute error 51.7 (central 95 % over nights drawn again: 49.1 to 54.3); for a constant guess 49.7; skill -0.040
  bias, stager minus human +11.3; 95 % limits of agreement -116.2 to +138.8; rank correlation 0.422
```

#### strap line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.5162
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   59.8  36.6   0.8   2.7   recall 0.598  precision 0.673  F1 0.633  share 17.7 %
  light   7.9  79.5   8.3   4.3   recall 0.795  precision 0.750  F1 0.772  share 57.7 %
  deep    1.2  37.1  60.7   0.9   recall 0.607  precision 0.578  F1 0.592  share 11.5 %
  REM     3.3  34.5   1.3  60.8   recall 0.608  precision 0.721  F1 0.660  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 383.8
  mean absolute error 34.1 (central 95 % over nights drawn again: 31.9 to 36.5); for a constant guess 52.2; skill +0.346
  bias, stager minus human +8.9; 95 % limits of agreement -88.9 to +106.7; rank correlation 0.732
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 86.1
  mean absolute error 7.6 (central 95 % over nights drawn again: 7.1 to 8.2); for a constant guess 9.8; skill +0.221
  bias, stager minus human +2.0; 95 % limits of agreement -19.9 to +23.9; rank correlation 0.613
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 5.5
  mean absolute error 9.6 (central 95 % over nights drawn again: 8.6 to 10.6); for a constant guess 6.7; skill -0.429
  bias, stager minus human +3.8; 95 % limits of agreement -32.0 to +39.6; rank correlation 0.336
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 52.0
  mean absolute error 30.7 (central 95 % over nights drawn again: 28.6 to 32.9); for a constant guess 40.4; skill +0.241
  bias, stager minus human -12.7; 95 % limits of agreement -99.4 to +74.1; rank correlation 0.641
REM latency, min: 943 nights (a value by the human only on 12, by the stager only on 28, by neither on 11)
  human median 133.0 (quartiles 85.2 to 206.0); stager median 130.0
  mean absolute error 56.6 (central 95 % over nights drawn again: 51.7 to 61.5); for a constant guess 70.6; skill +0.198
  bias, stager minus human -2.3; 95 % limits of agreement -187.8 to +183.2; rank correlation 0.482
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 48.0
  mean absolute error 21.9 (central 95 % over nights drawn again: 20.5 to 23.3); for a constant guess 27.0; skill +0.187
  bias, stager minus human -9.2; 95 % limits of agreement -68.5 to +50.1; rank correlation 0.594
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 274.5
  mean absolute error 52.9 (central 95 % over nights drawn again: 50.3 to 55.6); for a constant guess 49.7; skill -0.065
  bias, stager minus human +15.5; 95 % limits of agreement -114.6 to +145.5; rank correlation 0.388
```

#### heart formula

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.4303
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   65.3  30.8   1.6   2.3   recall 0.653  precision 0.513  F1 0.575  share 17.7 %
  light  15.4  74.3   7.1   3.2   recall 0.743  precision 0.726  F1 0.735  share 57.7 %
  deep    2.9  44.3  52.2   0.6   recall 0.522  precision 0.570  F1 0.545  share 11.5 %
  REM    13.3  43.1   1.3  42.3   recall 0.423  precision 0.703  F1 0.528  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 349.5
  mean absolute error 47.8 (central 95 % over nights drawn again: 45.5 to 50.4); for a constant guess 52.2; skill +0.085
  bias, stager minus human -21.6; 95 % limits of agreement -137.2 to +94.1; rank correlation 0.600
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 78.2
  mean absolute error 10.7 (central 95 % over nights drawn again: 10.2 to 11.3); for a constant guess 9.8; skill -0.090
  bias, stager minus human -4.7; 95 % limits of agreement -30.6 to +21.2; rank correlation 0.422
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 9.5
  mean absolute error 12.5 (central 95 % over nights drawn again: 11.5 to 13.5); for a constant guess 6.7; skill -0.861
  bias, stager minus human +7.1; 95 % limits of agreement -31.0 to +45.3; rank correlation 0.280
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 84.0
  mean absolute error 42.3 (central 95 % over nights drawn again: 40.1 to 44.7); for a constant guess 40.4; skill -0.047
  bias, stager minus human +14.4; 95 % limits of agreement -92.9 to +121.8; rank correlation 0.414
REM latency, min: 918 nights (a value by the human only on 37, by the stager only on 34, by neither on 5)
  human median 133.2 (quartiles 86.0 to 204.9); stager median 189.0
  mean absolute error 79.3 (central 95 % over nights drawn again: 74.0 to 84.6); for a constant guess 69.5; skill -0.142
  bias, stager minus human +41.8; 95 % limits of agreement -167.1 to +250.8; rank correlation 0.327
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 32.2
  mean absolute error 30.5 (central 95 % over nights drawn again: 28.8 to 32.3); for a constant guess 27.0; skill -0.132
  bias, stager minus human -23.4; 95 % limits of agreement -91.4 to +44.6; rank correlation 0.406
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 262.5
  mean absolute error 51.0 (central 95 % over nights drawn again: 48.4 to 53.7); for a constant guess 49.7; skill -0.026
  bias, stager minus human +6.2; 95 % limits of agreement -123.9 to +136.3; rank correlation 0.318
```

#### oximeter line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.5104
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   69.6  25.2   1.3   3.9   recall 0.696  precision 0.622  F1 0.657  share 17.7 %
  light  10.7  73.8  10.5   5.0   recall 0.738  precision 0.772  F1 0.755  share 57.7 %
  deep    1.9  33.3  64.2   0.6   recall 0.642  precision 0.531  F1 0.582  share 11.5 %
  REM     8.2  32.5   1.7  57.6   recall 0.576  precision 0.676  F1 0.622  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 363.2
  mean absolute error 35.5 (central 95 % over nights drawn again: 33.3 to 37.8); for a constant guess 52.2; skill +0.321
  bias, stager minus human -9.5; 95 % limits of agreement -106.8 to +87.9; rank correlation 0.708
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 81.8
  mean absolute error 7.9 (central 95 % over nights drawn again: 7.4 to 8.4); for a constant guess 9.8; skill +0.194
  bias, stager minus human -2.0; 95 % limits of agreement -23.8 to +19.8; rank correlation 0.597
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 10.0
  mean absolute error 10.7 (central 95 % over nights drawn again: 9.8 to 11.7); for a constant guess 6.7; skill -0.603
  bias, stager minus human +7.7; 95 % limits of agreement -25.0 to +40.5; rank correlation 0.400
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 65.5
  mean absolute error 32.2 (central 95 % over nights drawn again: 30.2 to 34.3); for a constant guess 40.4; skill +0.204
  bias, stager minus human +1.7; 95 % limits of agreement -88.6 to +92.1; rank correlation 0.588
REM latency, min: 939 nights (a value by the human only on 16, by the stager only on 37, by neither on 2)
  human median 132.0 (quartiles 85.5 to 205.8); stager median 120.0
  mean absolute error 55.8 (central 95 % over nights drawn again: 50.8 to 60.6); for a constant guess 70.5; skill +0.209
  bias, stager minus human -13.8; 95 % limits of agreement -196.1 to +168.4; rank correlation 0.494
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 49.0
  mean absolute error 23.4 (central 95 % over nights drawn again: 22.0 to 24.8); for a constant guess 27.0; skill +0.133
  bias, stager minus human -8.6; 95 % limits of agreement -70.9 to +53.6; rank correlation 0.531
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 242.5
  mean absolute error 51.3 (central 95 % over nights drawn again: 48.7 to 53.9); for a constant guess 49.7; skill -0.032
  bias, stager minus human -11.6; 95 % limits of agreement -138.7 to +115.4; rank correlation 0.400
```

#### oximeter formula

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.4018
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   56.5  32.5   4.2   6.8   recall 0.565  precision 0.528  F1 0.546  share 17.7 %
  light  11.9  70.4  10.9   6.8   recall 0.704  precision 0.728  F1 0.716  share 57.7 %
  deep    2.7  35.8  60.4   1.1   recall 0.604  precision 0.486  F1 0.539  share 11.5 %
  REM    13.3  40.7   2.3  43.7   recall 0.437  precision 0.522  F1 0.476  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 364.0
  mean absolute error 42.8 (central 95 % over nights drawn again: 40.4 to 45.2); for a constant guess 52.2; skill +0.180
  bias, stager minus human -5.6; 95 % limits of agreement -118.0 to +106.8; rank correlation 0.596
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 81.9
  mean absolute error 9.6 (central 95 % over nights drawn again: 9.1 to 10.2); for a constant guess 9.8; skill +0.020
  bias, stager minus human -1.2; 95 % limits of agreement -26.5 to +24.2; rank correlation 0.384
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 6.0
  mean absolute error 10.3 (central 95 % over nights drawn again: 9.4 to 11.2); for a constant guess 6.7; skill -0.539
  bias, stager minus human +3.8; 95 % limits of agreement -31.0 to +38.5; rank correlation 0.269
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 68.8
  mean absolute error 38.4 (central 95 % over nights drawn again: 36.2 to 40.6); for a constant guess 40.4; skill +0.051
  bias, stager minus human +1.8; 95 % limits of agreement -100.8 to +104.4; rank correlation 0.429
REM latency, min: 944 nights (a value by the human only on 11, by the stager only on 38, by neither on 1)
  human median 133.5 (quartiles 85.5 to 206.0); stager median 117.0
  mean absolute error 65.6 (central 95 % over nights drawn again: 60.7 to 70.4); for a constant guess 70.6; skill +0.071
  bias, stager minus human -14.9; 95 % limits of agreement -208.4 to +178.6; rank correlation 0.416
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 48.5
  mean absolute error 28.9 (central 95 % over nights drawn again: 27.4 to 30.6); for a constant guess 27.0; skill -0.073
  bias, stager minus human -9.6; 95 % limits of agreement -83.6 to +64.5; rank correlation 0.298
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 248.2
  mean absolute error 51.1 (central 95 % over nights drawn again: 48.8 to 53.7); for a constant guess 49.7; skill -0.028
  bias, stager minus human -8.5; 95 % limits of agreement -135.0 to +118.1; rank correlation 0.304
```

#### body line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.5585
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   81.9  16.8   0.4   1.0   recall 0.819  precision 0.594  F1 0.689  share 17.7 %
  light  14.9  76.1   6.0   3.0   recall 0.761  precision 0.791  F1 0.776  share 57.7 %
  deep    2.0  40.0  57.6   0.3   recall 0.576  precision 0.646  F1 0.609  share 11.5 %
  REM     8.1  30.5   0.7  60.7   recall 0.607  precision 0.805  F1 0.692  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 342.0
  mean absolute error 41.2 (central 95 % over nights drawn again: 38.9 to 43.5); for a constant guess 52.2; skill +0.212
  bias, stager minus human -30.0; 95 % limits of agreement -123.4 to +63.4; rank correlation 0.737
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 77.2
  mean absolute error 9.1 (central 95 % over nights drawn again: 8.6 to 9.7); for a constant guess 9.8; skill +0.068
  bias, stager minus human -6.6; 95 % limits of agreement -27.2 to +13.9; rank correlation 0.675
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 12.5
  mean absolute error 14.6 (central 95 % over nights drawn again: 13.3 to 15.8); for a constant guess 6.7; skill -1.174
  bias, stager minus human +12.8; 95 % limits of agreement -30.5 to +56.0; rank correlation 0.418
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 81.5
  mean absolute error 33.1 (central 95 % over nights drawn again: 31.2 to 35.0); for a constant guess 40.4; skill +0.182
  bias, stager minus human +17.2; 95 % limits of agreement -66.4 to +100.8; rank correlation 0.672
REM latency, min: 921 nights (a value by the human only on 34, by the stager only on 20, by neither on 19)
  human median 130.0 (quartiles 85.0 to 204.0); stager median 137.0
  mean absolute error 49.8 (central 95 % over nights drawn again: 45.4 to 54.4); for a constant guess 69.3; skill +0.282
  bias, stager minus human +8.9; 95 % limits of agreement -159.1 to +176.8; rank correlation 0.573
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 43.0
  mean absolute error 21.8 (central 95 % over nights drawn again: 20.4 to 23.3); for a constant guess 27.0; skill +0.190
  bias, stager minus human -14.5; 95 % limits of agreement -70.5 to +41.5; rank correlation 0.643
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 246.0
  mean absolute error 48.4 (central 95 % over nights drawn again: 46.0 to 50.8); for a constant guess 49.7; skill +0.026
  bias, stager minus human -9.9; 95 % limits of agreement -129.3 to +109.4; rank correlation 0.455
```

#### formula body line

```
994 tables: 994 nights pooled; 0 left out with under 240 scored epochs; 0 marked by the loader as not built
outputs read: 0 stage files, 994 probability files
kappa, four classes, pooled over 892262 epochs: 0.4614
table of confusions, row = human, column = stager, in %% of the row; then recall, precision, F1, share of the epochs
  wake   65.0  30.2   1.9   2.9   recall 0.650  precision 0.560  F1 0.601  share 17.7 %
  light  12.6  75.8   7.9   3.7   recall 0.758  precision 0.740  F1 0.749  share 57.7 %
  deep    2.2  39.6  57.7   0.5   recall 0.577  precision 0.566  F1 0.572  share 11.5 %
  REM    11.5  41.9   1.4  45.2   recall 0.452  precision 0.688  F1 0.546  share 13.1 %
total sleep time, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 379.0 (quartiles 334.5 to 416.0); stager median 358.2
  mean absolute error 41.5 (central 95 % over nights drawn again: 39.3 to 43.9); for a constant guess 52.2; skill +0.205
  bias, stager minus human -12.7; 95 % limits of agreement -119.2 to +93.7; rank correlation 0.665
sleep efficiency, points: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 85.3 (quartiles 75.8 to 92.0); stager median 80.0
  mean absolute error 9.3 (central 95 % over nights drawn again: 8.8 to 9.9); for a constant guess 9.8; skill +0.050
  bias, stager minus human -2.8; 95 % limits of agreement -26.8 to +21.2; rank correlation 0.495
sleep onset latency, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 3.5 (quartiles 1.0 to 9.0); stager median 8.5
  mean absolute error 10.7 (central 95 % over nights drawn again: 9.8 to 11.7); for a constant guess 6.7; skill -0.601
  bias, stager minus human +5.8; 95 % limits of agreement -28.7 to +40.3; rank correlation 0.350
wake after sleep onset, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 59.5 (quartiles 31.5 to 97.5); stager median 77.0
  mean absolute error 37.1 (central 95 % over nights drawn again: 35.0 to 39.3); for a constant guess 40.4; skill +0.082
  bias, stager minus human +6.9; 95 % limits of agreement -90.7 to +104.6; rank correlation 0.499
REM latency, min: 931 nights (a value by the human only on 24, by the stager only on 33, by neither on 6)
  human median 132.0 (quartiles 85.5 to 204.5); stager median 162.0
  mean absolute error 66.7 (central 95 % over nights drawn again: 62.0 to 71.7); for a constant guess 69.6; skill +0.041
  bias, stager minus human +18.5; 95 % limits of agreement -177.1 to +214.2; rank correlation 0.430
REM sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 56.5 (quartiles 35.5 to 78.9); stager median 36.5
  mean absolute error 28.8 (central 95 % over nights drawn again: 27.1 to 30.4); for a constant guess 27.0; skill -0.067
  bias, stager minus human -20.1; 95 % limits of agreement -88.1 to +47.8; rank correlation 0.412
light sleep, min: 994 nights (a value by the human only on 0, by the stager only on 0, by neither on 0)
  human median 261.0 (quartiles 217.5 to 300.2); stager median 260.0
  mean absolute error 49.2 (central 95 % over nights drawn again: 46.8 to 51.9); for a constant guess 49.7; skill +0.010
  bias, stager minus human +6.4; 95 % limits of agreement -118.5 to +131.3; rank correlation 0.346
```
