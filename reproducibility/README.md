# Reproducibility

What a reader can make again from this repository, at what cost, and what a reader cannot.

```bash
python reproducibility/reproduce.py --paper eeg        # or: ecg, oximeter, body
```

With no option this needs no data and no graphics card and takes a few minutes. It runs the checks of the
repository that need no data: the feature code, the formulas in Python and in JavaScript, absent signal, the
self-test of the deep-sleep benchmark, the smallest network, the reader of the clinic set, a fit script on
the loader's folder, the time stamps with their order, and the repository check. Then it lists each table
and figure of the paper with what it rests on. A check whose tool is missing is reported as skipped. The run
ends as failed when a check fails, when no check could run, or when `--data` was given and no file was
compared. More options add more: your copy of the open corpora, the released weights, the figures.

## Five levels

| Level | What you make again | You need | Time | Command |
|---|---|---|---|---|
| 1 | The checks: feature code, formulas, smallest network, behaviour with absent signal. All on synthetic signals | Python with numpy, Node.js | a minute | `reproduce.py --paper P` |
| 2 | One prediction from one public recording, checked bit for bit | 29 MB download | a minute | `python examples/one_night.py` |
| 3 | Every released weight file: checksum, shape, parameter count, one run | the release archives (1.5 GB), torch | minutes | `reproduce.py --paper P --weights DIR` |
| 4 | The input tables of the fits, from the open corpora, compared file by file with my checksums | the corpora of the paper (some are large) | hours | `reproduce.py --paper P --data DIR` |
| 5 | The fits themselves | level 4, a graphics card | days | commands in [`fit/README.md`](../fit/README.md) |

The figures of the papers are drawn from pooled numbers typed from the tables: `reproduce.py --paper P --figures`.

## What cannot be made again from here

I would rather say this plainly than let a reader find it out.

- **The scores on the 994 clinic nights.** That test set is open (PhysioNet/Computing in Cardiology
  Challenge 2018), and the weights are released, so a reader can repeat the evaluation in principle.
  The loader reads that set (corpus `challenge`, see [`loader/CORPORA.md`](../loader/CORPORA.md)) and builds
  its seven tables: oximeter, heart, breathing and EEG. All 994 nights of each equal the tables the scoring read
  ([`loader/expected/README.md`](../loader/expected/README.md)). The step from tables to the posteriors
  of a line is [`clinic_lines.py`](clinic_lines.py): it runs the released networks on the tables, each night
  alone, takes the plain mean of the members of a line and writes one file a night;
  [`evaluation/score.py`](evaluation/score.py) then scores a line. What was checked before release, without a
  label: on all 994 nights the mean of the feature networks of each of the three sensors (oximeter, heart,
  strap) equals the stored mean behind the figures of nights scored alone (largest difference 0 at six
  decimals, 919,246 epochs), and the four lines are written for all 994 nights. What was not checked in this
  form: the raw-seconds and waveform members against their stored posteriors, and the scores of the four lines
  from this script end to end. The script does not make the wave files of the waveform member (`--waves`, one
  lead after `klimbat_nets.prepare_wave`); without them it forms the oximeter and body lines only. It forms
  no EEG line: the EEG tables of the clinic set can be built (`l72`, `g72`), and the evaluators and the
  network code are released, but no released script takes those tables to the posteriors of the EEG network
  line, of the formula and of the smallest network on all nights. So of the four papers' clinic figures, a
  reader can form those of the oximeter and body lines with released scripts alone. The script needs every
  weight file that `MANIFEST.json` lists for a member and stops on a folder that holds fewer or others.
- **The scores on restricted cohorts.** They need the same data-use agreements. The papers print figures
  of the pool and of each whole cohort, and no per-night value is published.
- **The out-of-fold tables on the fit corpora** need level 5.
- **Bit-equal fits.** A fit on a graphics card is not bit-reproducible between machines. A reader who runs
  level 5 should expect scores close to mine, not equal weights.
- **Two analyses** (how much night a network uses; the amplitude criterion per clinic) were made with
  scripts that are not released.

[`experiments/tables.yaml`](experiments/tables.yaml) has one line for every table and figure of every
paper with its kind. `reproduce.py` prints the lines of the chosen paper.

## Level 4 in detail

Put the corpora you have under one folder, each under its key:

```
data/hmc         the folder `recordings` of the HMC database
data/ucddb       the folder with ucddbNNN.rec and ucddbNNN_stage.txt
data/aauwss      the file AAUWSS.zip
...
```

[`datasets/manifest.yaml`](datasets/manifest.yaml) gives the key of each corpus and what belongs there;
[`loader/CORPORA.md`](../loader/CORPORA.md) says where to get it. A link is as good as a copy. Then:

```bash
python reproducibility/reproduce.py --paper oximeter --data data --report my-report.md
python reproducibility/reproduce.py --paper ecg --data data --limit 3
```

A corpus that is not there is named and passed over. `--limit 3` builds the tables of the first three
nights of each corpus only, which is enough to see that your set-up gives my bits (the conversion scripts
still convert the whole corpus). The work goes to `reproducibility/work/`; nothing is written into a corpus.

The report says, for each corpus and step, how many files have the checksum I got, how many differ and
how many were not built. `loader/expected/README.md` lists the few nights where my own rebuilt table
differs from the table the fit read.

## The folders

| Folder | What it holds |
|---|---|
| [`datasets/`](datasets/) | `manifest.yaml`: every corpus and its commands. `licenses.md`: the licence of each and what it permits |
| [`preprocessing/`](preprocessing/) | a pointer: the preprocessing code is [`loader/`](../loader/) |
| [`experiments/`](experiments/) | `tables.yaml`: every table and figure and what it rests on; a pointer to [`fit/`](../fit/) |
| [`evaluation/`](evaluation/) | `score.py`: kappa, its interval, per-night kappa, recall and precision |
| [`figures/`](figures/) | a pointer: the figure code is [`papers/figs/make_figures.py`](../papers/figs/make_figures.py) |
| [`reports/`](reports/) | the place for a report of `reproduce.py --report`; none of mine is in this version |
| `environment.lock` | the versions I ran with |

Code: Apache-2.0. **Not a medical device.**
