# The deep-sleep duration benchmark

**Question.** How well does a stager give the minutes of deep sleep (N3) of one night?

**Status: protocol written on 2026-12-05, before any run. No result yet.** The results will be added
below the protocol, with the date of the run, and the protocol will not be changed to fit them.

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
python benchmarks/n3-duration/n3_duration.py <tables dir> <released> --tag TAG --against <later>
```

`<tables dir>` holds the labels as `loader/build-cache.mjs` writes them; `<output dir>` holds one
`<id>.stages.txt` or `<id>.post.f32` per night. The functions `night_counts` and `metrics` take plain
arrays, for a scoring session whose data is in another form.

## Results

None yet.
