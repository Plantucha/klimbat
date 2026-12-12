# The formulas

Three sleep stagers that are tables of numbers. No neural network is needed to run them.

| Folder | Signal | Model file | Coefficients |
|---|---|---|---|
| `eeg/` | one or two EEG channels | `eeg-two-pass-f4-mix-2026-11-24.json` | 6,716 |
| `heart/` | heartbeat times, and a breathing belt when there is one | `ecg-two-pass-f8o8-lab-2026-12-03.json` | 14,668 |
| `oximeter/` | blood oxygen and pulse rate, once a second | `oxy-two-pass-f4-dis-2026-11-24.json` | 2,300 |

The heart file stores, beside its coefficients, 722 scaling constants (a mean and a spread for each of the 361
inputs of its first pass) and 8 signs. The count of 14,668 leaves them out. Its second pass is a plain
softmax formula with no second-order part.

Each folder holds three things.

- **The model file.** JSON. It names its inputs, gives the rule in words, and holds every coefficient.
- **The reference evaluator** (`*_stage_ref.py`). About one hundred lines of Python with numpy. It turns a night of
  inputs into one stage for every 30 seconds.
- **A synthetic night** (`vectors/features-synthetic.json`) with the output the model must give for it. A seeded
  generator made the night. No recording is involved.

Beside the folders is **one evaluator in JavaScript** for all three model files, `stage_ref.mjs`. It has no
dependency and runs in Node.js and in a browser. It is a port of the three Python evaluators and is checked
against the same stored outputs. It knows every kind of block and pass that the three released files use, and
refuses any other.

## Check it

```bash
python formulas/check_vectors.py
node formulas/check_vectors.mjs
```

Each runs its evaluators on the synthetic nights and compares the result with the stored one. Every case
must print `ok`. The stored output came from the Python evaluators; the JavaScript evaluator agrees with it to
within 5e-8 on every case. A port to another language passes when it gives the same stages and the same posteriors to
within 1e-6.

## How a formula works

Each formula has two passes over the night.

1. The first pass scores each 30 seconds from its own measurements.
2. The second pass reads the first-pass scores of the neighbouring minutes and corrects the score.

The stage of an epoch is the class with the largest second-pass score. The `rule` field of each model file
states the arithmetic in full.

A formula needs the whole night before it can stage it. Some inputs are scaled by the night's own median and
quartiles, and the second pass reads up to 160 epochs to each side.

## Epochs with no measured value

A formula gives four probabilities for every epoch, also where the sensor gave nothing. It has no evidence
there. The evaluators can mark such an epoch as not scored:

- Python: `stages(model, night)` returns one letter per epoch and writes `-` for an epoch that is not scored.
  `stages(model, night, mark_not_scored=False)` names a stage in every epoch.
- JavaScript: `stages(p, measured(model, night))` does the same; `stages(p)` names a stage in every epoch.

An epoch is not scored when no column of the epoch itself holds a value. Columns that describe the
neighbouring minutes do not count. A coverage column and a measured-share column (a name that ends in
`.meas`) do not count either, because 0 is a true value there: the EEG block writes `eeg.meas` = 0 in a
drop-out. The limit is zero measured values, so an epoch with a few measured columns is still staged. Two
higher limits were tested on the 994 clinic nights, on the lines that the
[result](../pre-statements/2026-12-08-not-scored-limit.result.md) names, and I recommend neither. The
posterior is not changed, and the figures in the papers were scored with a stage in every epoch.

The marking is a stored known answer: the key `not_scored` of each `vectors/features-synthetic.json` holds the
letters for the stored night and for the stored night with ten epochs emptied, and both check programs compare
with it.

### Columns that no fit night measured

Five columns of the heart formula, the coherence columns (`resp.coh.…`), held no value in any fit night. Their
weights are zero or close to it (the largest is 0.0004). The evaluators read a value there as not measured, so it
cannot move the absent share of an epoch or count as a measurement of the epoch.

### Column names

An evaluator refuses a model file when the first columns of a pass are not `inputs.names` in their order. The
columns after them are made by the evaluator, and their order is held by the stored known answers.

## The fit corpora

The `fit.names` field lists the corpora a formula was fitted on, by the short names I used.

| Short name | Corpus |
|---|---|
| `hmc` | Haaglanden HMC sleep staging database |
| `dodh` | DOD-H, the Dreem Open Dataset of healthy adults |
| `slpdb` | MIT-BIH polysomnographic database |
| `ucddb` | UCD sleep apnoea database |
| `capslpdb` | CAP sleep database |
| `isleeps`, `isleeps2` | iSLEEPS, first and second release |
| `covisleep` | COVISleep |
| `msl` | Mobile sleep lab |
| `aauwss` | AAUWSS wearable sleep study |
| `anphy` | ANPHY-Sleep |
| `surrey` | Surrey cEEGrid sleep data set |
| `boas`, `boashb`, `boaspsg` | BOAS, the Bitbrain Open Access Sleep dataset: both recordings, the headband recording, the laboratory recording |

A suffix after a dot (`.ff`, `.fm2`, `.c`) marks a second EEG derivation of the same nights.

The licence and data record of each corpus are in [`ATTRIBUTION.md`](../ATTRIBUTION.md).

## Licence

The model files are under CC BY 4.0. The reference evaluators, `stage_ref.mjs` and the two check scripts are under Apache-2.0.

**Not a medical device.** See [`DISCLAIMER.md`](../DISCLAIMER.md).
