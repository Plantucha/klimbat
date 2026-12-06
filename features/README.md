# The feature code

This code turns one night of signal into the table of inputs that the formulas and the feature networks read:
one row for every 30 seconds, one column for every measurement.

It is the code the fits used. I copied it from the lab tools and changed no statement. I removed a few
references to private notes from the comments.

| Folder | In | Out | Entry point |
|---|---|---|---|
| `eeg/` | one EEG derivation (the fit nights were sampled at 128 to 512 Hz) | 35 columns per epoch | `stage-lab-eegblock.mjs` |
| `heart/` | a beat series (time, interval, usable flag, R amplitude) and, when there is one, a chest effort series | 357 columns per epoch | `ecgLineInputs()` in `stage-lab-ecgblocks.mjs` |
| `oximeter/` | blood oxygen and pulse rate, one value a second | 256 columns per epoch | `oxyLineInputs()` in `stage-lab-oxyblocks.mjs` |
| `seconds/` | the same signals | the per-second series that the raw-seconds networks read | `SECOND_BLOCKS` in `per-second-series.mjs` |

The code is plain JavaScript modules with no dependency. The same files run in Node and in a browser.

A value that was not measured is `NaN`, never zero. A night without one of its signals still gives a full
table; the columns of the absent signal are `NaN`.

## Check it

```bash
node features/check_features.mjs
```

Each folder has a seeded generator (`gen-vectors.mjs`) that makes a synthetic night: no recording is
involved. The check makes that night again, runs the feature code on it and compares every cell with the
inputs stored in `formulas/<line>/vectors/`. Every line must print `ok`.

```bash
node features/seconds/check_seconds.mjs
```

This one checks the per-second series against known answers: a sine of known power, a steady beat, a gap.

Together with `python formulas/check_vectors.py` this covers the whole path on synthetic data:
signal → inputs → stages.

## What is not here

- **A beat detector of my own for this repository.** The heart code starts from a beat series. The beats of
  the papers came from the ECG engine of the Tepna suite (a Pan-Tompkins detector, Apache-2.0). A copy of
  its files, in the version the fits used, is in [`heart/tepna/`](heart/tepna/), and the loader calls it.
  [`heart/beats.excerpt.mjs`](heart/beats.excerpt.mjs) holds the exact call, the scaling of the lead before it,
  the rule for a usable beat, and the version of each file that the fits used.
- **File readers.** The code takes arrays. The readers of the open corpora are in [`loader/`](../loader/). Reading a device export is left to the caller.
- **The scaling of the per-second series.** It is part of the network code: see [`networks/`](../networks/).

## Comments that name a run

Some comments say "run record 72.2b" or similar. The number is the paragraph of the run record where the
choice was made and tested.

## Licence

Apache-2.0. **Not a medical device.** See [`DISCLAIMER.md`](../DISCLAIMER.md).
