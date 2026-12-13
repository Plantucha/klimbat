# The loader: from a published recording to the input of a model

This folder holds the code that read every open corpus for the fits. With it a reader can start from the
files a corpus publishes and arrive at the same input tables the released models were fitted on.

**What was checked.** I ran this code again on every night of every open corpus and compared each table
with the one the fit had read. [`expected/README.md`](expected/README.md) gives the result for each
table: how many nights are equal bit for bit, and every difference. [`CORPORA.md`](CORPORA.md) says, corpus
by corpus, where the data comes from and how it is read.

## The chain

Every result can be traced back along four stages. Each stage is a set of files, and each arrow is one
program in this repository.

```
 1 original recording      the files of the corpus, as its authors publish them (EDF, WFDB, HDF5, zip ...)
        |  loader/prep/<corpus>.py              conversion only: channel choice, time base, labels
        v
 2 prepared night          <id>.json  <id>.ecg.f32  <id>.resp.f32  <id>.spo2.f64  <id>.pulse.f64
                           <id>.<derivation>.f32 for EEG
        |  loader/build-cache.mjs               the measurements of features/, one row per 30 s
        v
 3 model input             <id>.<tag>.f32 (the table)  <id>.<tag>.json (column names, labels)
        |  formulas/*/…_stage_ref.py   or   networks/klimbat_nets.py
        v
 4 model output            four probabilities per 30 s: wake, light, deep, REM
```

Three corpora (UCD sleep apnoea database, CAP sleep database, BOAS) need no stage 2 for the heart and
oximeter tables: `build-cache.mjs` reads their files directly.

[`examples/one_night.py`](../examples/one_night.py) runs the whole chain on one public recording and
compares the result with stored checksums.

### Stage 2: the prepared night

| File | Content |
|---|---|
| `<id>.json` | `id`, `n` (number of 30 s epochs), `labels` (one per epoch: 0 wake, 1 light, 2 deep, 3 REM, −1 not scored), `ecg_fs`, `resp_fs` (Hz), `source`, and for some corpora `gridOffsetSec` |
| `<id>.ecg.f32` | one ECG lead, Float32, at `ecg_fs`, in the unit of the recording |
| `<id>.resp.f32` | chest effort belt, Float32, at `resp_fs` |
| `<id>.spo2.f64`, `<id>.pulse.f64` | blood oxygen (%) and pulse rate (per minute), Float64, one value a second, NaN = not measured |
| `<id>.<derivation>.f32` and its `.json` | one EEG derivation, Float32, at its own rate, NaN = not measured; `fm` frontal against mastoid or ear, `ff` frontal bipolar, `c` central against mastoid, `fm2` a second frontal one |

Sample 0 of every file is the start of epoch 0. A signal the recording does not have has no file.
The conversion computes no measurement and applies no filter; where it changes the rate, `CORPORA.md` says so.

### Stage 3: the input table

`<id>.<tag>.f32` is Float32, row-major, `n` rows by `k` columns. `<id>.<tag>.json` holds `id`, `n`, `k`,
`names` (the column names, in order) and `labels`. **NaN means not measured.** A night that cannot be used
gets a `.json` with `{ id, skipped: reason }` and no table.

## The command of every released table

`build-cache.mjs --cohort C --dir D --cache OUT --blocks B --tag T`, with these blocks:

| Tag | Read by | `--blocks` | Other options | Columns |
|---|---|---|---|---|
| `ecg2r` | heart and strap feature networks, heart formula | `ecg-hrv,ecg-delta` | | 261 |
| `rsp` | heart feature network, heart formula | `resp` | | 96 |
| `e70` | heart raw-seconds network | `sec1hz-e` | | 91 |
| `oxy1` | oximeter feature network, oximeter formula | `spo2,pulse` | `--harmonize` | 256 |
| `u54` | oximeter raw-seconds network | `sec1hz` | `--harmonize` | see `expected/` |
| `l72` | EEG feature networks, EEG formula, smallest EEG network | `eeg` | `--eeg-dir DIR --eeg-deriv NAME` | 36 |
| `g72` | EEG raw-signal network | `sec1hz-g` | `--eeg-dir DIR --eeg-deriv NAME` | 181 |

The last column of every table is the position in the night. Two tables of the fits had more columns than
this code writes: `rsp` also held body-position columns and `oxy1` movement columns. The fit scripts drop
both (`--drop`), so no released model reads them, and they are not built here.

The heart tables need a beat detector. It is the ECG engine of the
[Tepna suite](https://github.com/Plantucha/Tepna) (Apache-2.0,
[doi:10.5281/zenodo.22068939](https://doi.org/10.5281/zenodo.22068939)), and a copy of the four files it needs is in
[`features/heart/tepna/`](../features/heart/tepna/), in the version the fits used. The loader reads that copy. `--tepna DIR`
makes it read the same files from a checkout of Tepna instead.
[`features/heart/beats.excerpt.mjs`](../features/heart/beats.excerpt.mjs) gives the commit of each file
the fits used.

`--beat-step repaired` builds the two heart feature blocks (tag `ecg2r`) with the repaired beat quality step.
The released step is the default, and every list in `expected/` is of the released step. The comment at
`BEAT_STEP` in `build-cache.mjs` says what differs. The option is refused for every other block.
[`features/heart/beat-step-probe.mjs`](../features/heart/beat-step-probe.mjs) shows the effect of the step on
one lead of an EDF recording, without labels.

`--fit-rate` repeats one flaw of the fits; see "COVISleep" in `CORPORA.md`.

## From nothing to a table: an example

```bash
# 1 original recording: the corpus, from its record (see CORPORA.md)
# 2 prepared night
python loader/prep/hmc.py  /data/hmc-sleep-staging/recordings  prepared/hmc
# 3 model input: the heart table of every night
node loader/build-cache.mjs --cohort hmc --dir prepared/hmc --cache cache \
     --blocks ecg-hrv,ecg-delta --tag ecg2r
# compare with what I got
cd cache/hmc && sha256sum -c /path/to/klimbat/loader/expected/table-h1-hmc.sha256
```

For the EEG tables there is one more conversion, `loader/prep/eeg.py` (or `eeg_central.py`; for the open clinic
test set `eeg_challenge.py`), whose output
folder is the `--eeg-dir` of `build-cache.mjs`.

## What I ran it with

| | |
|---|---|
| Node.js | 22.23.1 (the checks of this repository also run on 20) |
| Python | 3.14.4, numpy 2.5.3 |
| For some conversions | wfdb 4.3.1 (MIT-BIH), h5py 3.16.0 (DOD-H), scipy 1.18.1 (Surrey) |

The checksums in `expected/` are those of this set-up. The arithmetic is plain double precision and I
expect the same bits elsewhere, but I have not tested another processor type. If a checksum differs,
compare the values: a table that differs in the last bit of a few cells is the same table.

## Files

| File | What it is |
|---|---|
| `build-cache.mjs` | stage 2 to stage 3, and the readers of the three corpora that need no stage 2 |
| `prep/*.py` | stage 1 to stage 2, one script per corpus format |
| `CORPORA.md` | every corpus: source, licence, channels, time base, labels, exclusions |
| `expected/` | SHA-256 of every prepared file and every table I built, and the comparison with the fit |

## Known limits of the scripts

- **A skipped night stays skipped.** `build-cache.mjs` writes a small file for a night that it cannot use, and it
  does not try that night again while the file is there. Remove the file to build the night again, for example
  after a change of the loader.
- **An epoch that a scoring file names twice.** The `prep` scripts put each scored row on the grid of 30-second
  epochs (for example `hmc.py` and `isleeps.py`). Where a file names one epoch twice, the last row stands and no
  message is printed. I did not count how often that occurs.
- **The headband recordings of BOAS.** `prep/eeg.py` takes the headband file and the laboratory file of a night as
  aligned, with offset 0, because they have the same row count and duration. The script does not test that.
- **A stopped run.** `prep/eeg.py` does not write a prepared file under a temporary name first. A run that is
  stopped in the middle of a file can leave a short file. Remove the last file of a stopped run before the next run.

## What this does not give

- **No recording.** Each corpus stays with its authors, under its licence. See
  [`ATTRIBUTION.md`](../ATTRIBUTION.md).
- **No test cohort.** The loaders of the restricted research cohorts are not here, and no value of those
  cohorts is.
- **Not the fits themselves.** [`fit/`](../fit/) holds the fit scripts and their commands. They read the
  tables this folder builds.

Code: Apache-2.0. **Not a medical device.**
