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

None yet.
