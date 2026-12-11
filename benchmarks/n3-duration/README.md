# The deep-sleep duration benchmark

**Question.** How well does a stager give the minutes of deep sleep (N3) of one night?

**Status: protocol written on 2026-12-05, before any run. First run on the same day, on the released
models.** The results are below the protocol, with the date of the run. The protocol was not changed to fit
them.

## Why a separate benchmark

The papers score a stager with kappa: is each 30 seconds given the right stage? A person who reads a
sleep report asks something else: how much deep sleep did I get? The two are not the same.

- A stager can find deep sleep at the right times and still find too little of it on every night.
- A stager can give every night about the same amount. Its kappa can be fair, and it says nothing about
  the one night.
- The papers found the weak point here. Deep sleep is the hardest class for every model without EEG, a
  frontal headband under-reports it, and clinics differ in how much of it they score (EEG paper,
  Sections 4.4 and 4.5). A correction of the amount passed two small tests and failed the large one.

So the amount needs its own measuring stick, fixed before a model is built against it.

## Protocol

**The quantity.** Minutes of deep sleep in a night = 0.5 × the number of 30 s epochs staged deep. The
human scorer's count and the stager's count are both taken on the epochs that have a human stage, so
both cover the same time. Stages 3 and 4 of the older manual count as deep.

**The nights.** The 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018, one
night per person, in no fit. A night needs 240 scored epochs (2 hours). No other night is left out, and a
night on which the human scorer found no deep sleep stays in.

**The stagers.** Every released line and formula: the EEG network line, the EEG formula, the smallest
EEG network, the heart line, the strap line, the heart formula, the oximeter line, the oximeter formula
and the body line. Each as released, with the largest probability as the stage, scored as the papers
scored it.

**The figures**, for each stager, over nights:

| Figure | Meaning |
|---|---|
| mean absolute error, minutes | the primary figure; with its central 95 % over nights drawn again 2,000 times |
| the same for a constant guess | every night is given the median of the human scorer over the same nights. A stager that does not beat this knows nothing about the amount of the single night |
| skill | 1 − error of the stager / error of the constant guess |
| rank correlation (Spearman) | does the stager order the nights by their deep sleep? |
| bias and 95 % limits of agreement | mean and mean ± 1.96 SD of stager minus human |
| slope of the difference on the mean | does the error grow with the amount? |
| nights within 15 and within 30 minutes | |
| missed and invented | nights where the human found 20 minutes or more and the stager none, and the reverse |
| deep share of sleep | the same comparison as a share of the sleep epochs, in points |

**The constant guess uses the test nights' own median.** That favours the constant guess: a real device
does not know the median of its users. The skill is therefore a cautious figure.

**Reading rules.**

1. One read per stager, by a session that builds no model. Only the pooled figures above are printed;
   no value of a single night.
2. The first run decides nothing. It sets the baseline of the released models.
3. For a later model, "better at the amount" means: on the same nights, the paired difference of the
   absolute errors (later minus released) has a central 95 % over nights drawn again that lies wholly
   below zero. `--against` prints it.
4. A model changed after its read is a new model and is read again; both reads are reported.

**What the benchmark cannot say.**

- The human count is not the truth. Two trained scorers differ in the deep sleep they find in the same
  night, and clinics differ in their practice. The error measured here contains that difference, and
  no stager can reach zero.
- One clinic, referred patients, one night each. The figures do not carry over to healthy sleepers at
  home.
- These nights were scored for kappa several times while the oximeter and body lines were built. No
  model was chosen by its deep-sleep minutes, so for this quantity the nights are less used than for
  kappa; they are still not untouched.

## Run it

```bash
python benchmarks/n3-duration/n3_duration.py --selftest
python benchmarks/n3-duration/n3_duration.py <tables dir> <output dir> --tag TAG
python benchmarks/n3-duration/n3_duration.py <tables dir> <output dir> --tag TAG --summed
python benchmarks/n3-duration/n3_duration.py <tables dir> <released> --tag TAG --against <later>
```

`<tables dir>` holds the labels as `loader/build-cache.mjs` writes them; `<output dir>` holds one
`<id>.stages.txt` or `<id>.post.f32` per night. The functions `night_counts` and `metrics` take plain
arrays, for a scoring session whose data is in another form.

## Results

**First run, 5 December 2026: the baseline of the released models.** Run by the scoring session, which builds
no model, on the 994 nights. No night had fewer than 240 scored epochs. The protocol above was written before
the run and is unchanged. The error of the constant guess is 29.7 minutes.

| Stager | Kappa of the same files | Mean absolute error, min (central 95 %) | Error against the constant guess | Skill | Rank correlation | Bias, min (95 % limits of agreement) | Nights within 15 / 30 min, % |
|---|---|---|---|---|---|---|---|
| EEG network line | 0.7132 | 23.3 (21.9 to 24.7) | below | +0.215 | 0.594 | -12.6 (-72.1 to +46.9) | 47.3 / 72.0 |
| smallest EEG network | 0.7015 | 27.2 (25.8 to 28.7) | below | +0.084 | 0.658 | +19.2 (-41.5 to +79.9) | 37.4 / 64.7 |
| heart line | 0.5375 | 28.9 (27.3 to 30.5) | not apart | +0.028 | 0.383 | -6.9 (-81.5 to +67.8) | 38.6 / 62.5 |
| strap line | 0.5162 | 29.7 (28.0 to 31.3) | not apart | +0.001 | 0.371 | +2.6 (-74.1 to +79.2) | 37.2 / 59.4 |
| heart formula | 0.4303 | 29.2 (27.7 to 30.8) | not apart | +0.016 | 0.318 | -4.3 (-79.4 to +70.7) | 35.5 / 62.3 |
| oximeter line | 0.5104 | 31.9 (30.2 to 33.6) | above | -0.075 | 0.345 | +10.8 (-67.6 to +89.2) | 31.7 / 56.8 |
| oximeter formula | 0.4018 | 33.5 (31.9 to 35.2) | above | -0.129 | 0.232 | +12.4 (-67.8 to +92.7) | 30.5 / 54.3 |
| body line | 0.5585 | 27.6 (26.0 to 29.1) | below | +0.072 | 0.417 | -5.6 (-77.3 to +66.1) | 38.7 / 63.7 |
| formula body line | 0.4614 | 29.7 (28.2 to 31.2) | not apart | +0.000 | 0.315 | +1.0 (-74.1 to +76.1) | 33.3 / 58.8 |
| EEG formula | | not read | | | | | |

"Below" means that the whole interval of the stager's error lies below the error of the constant guess;
"above" means that it lies wholly above it; "not apart" means that the interval holds it.

**What the run says.**

- Below the constant guess: the EEG network line, the smallest EEG network and the body line. Only the EEG
  network line is far below it, and its error is still 23 minutes where the median night has 48.
- Not apart from the constant guess: the heart line, the strap line, the heart formula and the formula body
  line. These stagers place the stages of a night with the kappa of the table, and yet they do not know the
  amount of deep sleep of a single night better than one number for everybody.
- Above the constant guess, that is worse than it: the oximeter line and the oximeter formula. Both find
  too much deep sleep (bias +11 and +12 minutes).
- Every stager orders the nights to some degree (rank correlation 0.23 to 0.66). The order is not the
  amount: the 95 % limits of agreement span about two hours or more for every stager.
- Kappa does not rank the stagers by this quantity. The smallest EEG network has nearly the kappa of the
  EEG network line and less than half of its skill; its bias is +19 minutes.

**Three things about the run.**

1. The EEG formula was not read. The scoring session had read that formula on these nights before and reads
   it no further; I give no figure for it.
2. The formula body line (the plain mean of the heart formula and the oximeter formula) is not in the list
   of the protocol. It was read as a tenth released stager.
3. Each stager's pooled kappa was printed first, as a check that the files were the released ones. For the
   strap line the first files were those of one member of the line and not of the line; the check stopped
   that run before its deep-sleep figures were used, and the line was then read from the right files.

The printed output of the run, one block for each stager:

```
EEG network line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 38 min; no deep sleep on 7.7 % of nights
  mean absolute error              23.3 min (central 95 % over nights drawn again: 21.9 to 24.7); median 16.5 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.215 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.594 (Spearman)
  bias, stager minus human         -12.6 min; 95 % limits of agreement -72.1 to +46.9 min
  slope of the difference on the mean  -0.457 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    47.3 % / 72.0 %
  human 20 min or more, stager none  2.1 % of nights; human none, stager 20 min or more  1.2 %
  deep share of sleep              bias -2.9 points, mean absolute error 6.3 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.7132

smallest EEG network: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 66 min; no deep sleep on 2.8 % of nights
  mean absolute error              27.2 min (central 95 % over nights drawn again: 25.8 to 28.7); median 21.5 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.084 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.658 (Spearman)
  bias, stager minus human         +19.2 min; 95 % limits of agreement -41.5 to +79.9 min
  slope of the difference on the mean  +0.028 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    37.4 % / 64.7 %
  human 20 min or more, stager none  0.0 % of nights; human none, stager 20 min or more  2.9 %
  deep share of sleep              bias +6.3 points, mean absolute error 8.2 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.7015

heart line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 44 min; no deep sleep on 7.5 % of nights
  mean absolute error              28.9 min (central 95 % over nights drawn again: 27.3 to 30.5); median 23.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.028 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.383 (Spearman)
  bias, stager minus human         -6.9 min; 95 % limits of agreement -81.5 to +67.8 min
  slope of the difference on the mean  -0.363 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    38.6 % / 62.5 %
  human 20 min or more, stager none  3.0 % of nights; human none, stager 20 min or more  2.8 %
  deep share of sleep              bias -1.5 points, mean absolute error 8.0 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.5375

strap line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 53 min; no deep sleep on 4.3 % of nights
  mean absolute error              29.7 min (central 95 % over nights drawn again: 28.0 to 31.3); median 23.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.001 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.371 (Spearman)
  bias, stager minus human         +2.6 min; 95 % limits of agreement -74.1 to +79.2 min
  slope of the difference on the mean  -0.299 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    37.2 % / 59.4 %
  human 20 min or more, stager none  1.3 % of nights; human none, stager 20 min or more  3.7 %
  deep share of sleep              bias +0.4 points, mean absolute error 8.2 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.5162

heart formula: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 46 min; no deep sleep on 1.2 % of nights
  mean absolute error              29.2 min (central 95 % over nights drawn again: 27.7 to 30.8); median 23.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.016 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.318 (Spearman)
  bias, stager minus human         -4.3 min; 95 % limits of agreement -79.4 to +70.7 min
  slope of the difference on the mean  -0.622 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    35.5 % / 62.3 %
  human 20 min or more, stager none  0.5 % of nights; human none, stager 20 min or more  4.2 %
  deep share of sleep              bias -0.3 points, mean absolute error 8.1 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.4303

oximeter line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 62 min; no deep sleep on 2.0 % of nights
  mean absolute error              31.9 min (central 95 % over nights drawn again: 30.2 to 33.6); median 25.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       -0.075 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.345 (Spearman)
  bias, stager minus human         +10.8 min; 95 % limits of agreement -67.6 to +89.2 min
  slope of the difference on the mean  -0.277 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    31.7 % / 56.8 %
  human 20 min or more, stager none  0.7 % of nights; human none, stager 20 min or more  4.1 %
  deep share of sleep              bias +3.5 points, mean absolute error 9.0 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.5104

oximeter formula: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 64 min; no deep sleep on 0.7 % of nights
  mean absolute error              33.5 min (central 95 % over nights drawn again: 31.9 to 35.2); median 27.5 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       -0.129 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.232 (Spearman)
  bias, stager minus human         +12.4 min; 95 % limits of agreement -67.8 to +92.7 min
  slope of the difference on the mean  -0.524 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    30.5 % / 54.3 %
  human 20 min or more, stager none  0.3 % of nights; human none, stager 20 min or more  5.5 %
  deep share of sleep              bias +3.6 points, mean absolute error 9.1 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.4018

body line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 44 min; no deep sleep on 5.2 % of nights
  mean absolute error              27.6 min (central 95 % over nights drawn again: 26.0 to 29.1); median 21.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.072 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.417 (Spearman)
  bias, stager minus human         -5.6 min; 95 % limits of agreement -77.3 to +66.1 min
  slope of the difference on the mean  -0.414 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    38.7 % / 63.7 %
  human 20 min or more, stager none  1.7 % of nights; human none, stager 20 min or more  3.1 %
  deep share of sleep              bias -0.4 points, mean absolute error 7.8 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.5585

formula body line: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 52 min; no deep sleep on 0.9 % of nights
  mean absolute error              29.7 min (central 95 % over nights drawn again: 28.2 to 31.2); median 24.0 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.000 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.315 (Spearman)
  bias, stager minus human         +1.0 min; 95 % limits of agreement -74.1 to +76.1 min
  slope of the difference on the mean  -0.586 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    33.3 % / 58.8 %
  human 20 min or more, stager none  0.5 % of nights; human none, stager 20 min or more  4.3 %
  deep share of sleep              bias +0.8 points, mean absolute error 8.2 points (994 nights with sleep in both)
  pooled 4-class kappa (all files)   0.4614
```

### A finding: minutes from the summed probability

A stager gives each epoch a probability of deep sleep. The minutes of deep sleep can be taken from it in a
second way: 0.5 × the sum of that probability over the scored epochs, with no decision for any single epoch.

The scoring session read this once, on the same 994 nights, for the two EEG network stagers. The quantity
and the comparison were stated before the read: the paired difference of the absolute errors, as in reading
rule 3. No stage of any epoch changes.

| Stager | Error from the count, min | Error from the summed probability, min | Summed minus count, min (central 95 %) | Bias from the count, min | Bias from the summed probability, min |
|---|---|---|---|---|---|
| EEG network line | 23.3 | 22.3 | -1.0 (-1.7 to -0.3): better | -12.6 | -6.5 |
| smallest EEG network | 27.2 | 28.2 | +0.9 (+0.4 to +1.5): worse | +19.2 | +21.2 |

The result goes in opposite directions for the two stagers. The EEG network line finds too little deep sleep
by the count, and the summed probability takes back about half of that bias. The smallest EEG network finds
too much by the count, and the summed probability adds to it. The summed probability is therefore not a
better readout in general: it helps where the count is short. The gain for the EEG network line is one
minute of 23.

The released models are unchanged, and no stage of any epoch changes. Because of this finding the EEG network
line reports its minutes of deep sleep from the summed probability and gives the count beside it:
`deep_minutes(p, summed=True)` in [`networks/klimbat_nets.py`](../../networks/klimbat_nets.py), and `--summed` in
the tool of this benchmark. Every other stager reports the count, the smallest EEG network among them. The
tables of this page above the finding hold the count for every stager.

```
EEG network line, summed deep probability (P), 994 nights
EEG network line P: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 44 min; no deep sleep on 0.0 % of nights
  mean absolute error              22.3 min (central 95 % over nights drawn again: 21.2 to 23.6); median 16.8 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.248 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.629 (Spearman)
  bias, stager minus human         -6.5 min; 95 % limits of agreement -63.9 to +51.0 min
  slope of the difference on the mean  -0.769 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    44.9 % / 72.0 %
  human 20 min or more, stager none  0.0 % of nights; human none, stager 20 min or more  3.0 %
  deep share of sleep              bias -1.2 points, mean absolute error 6.1 points (994 nights with sleep in both)
paired, first = count, second = P:
second minus first, mean absolute error: -1.0 min (central 95 % over nights drawn again: -1.7 to -0.3)
  the second is better

smallest EEG network, summed deep probability (P), 994 nights
smallest EEG network P: 994 nights
  deep sleep by the human scorer   median 48 min (quartiles 22 to 74); no deep sleep on 6.2 % of nights
  deep sleep by the stager         median 70 min; no deep sleep on 0.0 % of nights
  mean absolute error              28.2 min (central 95 % over nights drawn again: 26.7 to 29.6); median 22.3 min
  the same for a constant guess    29.7 min (every night given the median of the human scorer)
  skill against the constant       +0.052 (1 = no error, 0 = no better than the constant, below 0 = worse)
  rank correlation over nights     0.646 (Spearman)
  bias, stager minus human         +21.2 min; 95 % limits of agreement -37.1 to +79.5 min
  slope of the difference on the mean  -0.111 (0 = the error does not depend on the amount)
  nights within 15 min / 30 min    33.5 % / 63.1 %
  human 20 min or more, stager none  0.0 % of nights; human none, stager 20 min or more  3.3 %
  deep share of sleep              bias +6.9 points, mean absolute error 8.5 points (994 nights with sleep in both)
paired, first = count, second = P:
second minus first, mean absolute error: +0.9 min (central 95 % over nights drawn again: +0.4 to +1.5)
  the second is worse
```
