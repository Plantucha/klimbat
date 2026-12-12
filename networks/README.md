# The networks

This folder holds the definitions of the networks and a loader for their weight files.

| File | What it is |
|---|---|
| `klimbat_nets.py` | the four network types, their input preparation and a reader for the weight files |
| `check_networks.py` | loads every released weight file into its network and runs it once |
| `small-net/` | the smallest EEG network (59 kilobytes), its settings and a synthetic known answer |

The class bodies are the ones the fits used. For every network type I gave the same weights and the same
input to the fit code and to this code: the outputs are equal.

I also ran this code on real nights. For three of the EEG feature networks, every night that the fit had
scored was scored again with this code, one night at a time: about 1,220 nights and 1.1 million epochs for
each network. The largest difference to the stored posterior is 0.000002, which is the precision the
posteriors were stored at, and the stage is the same on every epoch.

The same test on the 994 nights of the public clinic set (919,246 epochs, no label read), each against the
posteriors the papers' figures were scored from:

| network | how it was scored | largest difference | epochs with another stage |
|---|---|---|---|
| heart feature network (seed 1) | at the padded length of its batch, see below | 0.0002 | 31 |
| oximeter feature network (seed 2) | at the padded length of its batch | 0.0002 | 54 |
| heart raw-seconds networks (seed 0, mean of its five files) | one night at a time | 0.0004 | 46 |
| oximeter raw-seconds networks (seed 2, mean of its five files) | one night at a time | 0.0004 | 101 |
| EEG raw-signal networks (seed 0, mean of its five files) | one night at a time | 0.0004 | 37 |

The stored posteriors are in half precision and came from a graphics card; this test ran on a processor.
The waveform networks and the strap feature networks have the class comparison only, not this test.

The three EEG lines were later formed on all 994 nights with
[`reproducibility/clinic_lines.py`](../reproducibility/clinic_lines.py), from the tables of the public loader, on a
processor and without a label. The three EEG lines, with both members of the network line, were written for all 994 nights and equal the stored posteriors of these lines: the largest difference is 0.000002, and no epoch of the 919,246 has another stage.

The large weight files are not in the repository. They are release files, attached to the
[release page](https://github.com/Plantucha/klimbat/releases) as four archives; unpack the four into one folder beside `MANIFEST.json`. The file `MANIFEST.json` lists them with
their checksums.

## Check it

```bash
python networks/check_networks.py                      # the smallest EEG network only
python networks/check_networks.py --weights <folder>   # and every file of MANIFEST.json
```

The first form needs no download. The second form checks, for each of the 101 files: the checksum, that the
weights fit the network exactly, the parameter count, and that a seeded random night gives finite posteriors
that sum to 1. No recording is involved. It needs `numpy` and `torch`; the waveform preparation also needs
`scipy`.

## The four network types

| Type | Reads | Used by | Parameters per file |
|---|---|---|---|
| Feature network (`SeqNet`) | the per-epoch input table of [`features/`](../features/) | every line | 201,924 to 222,596 |
| Waveform network (`WaveNet`) | one ECG lead at 128 samples a second | heart, strap | 250,916 |
| Raw-seconds network (`UNet`) | 2 to 6 series at one value a second, the whole night at once | EEG, heart, oximeter | 4.5 to 13.1 million |
| Smallest EEG network (`GRUNet`) | 38 inputs per epoch | EEG | 4,652 (three are averaged) |

Every network gives four numbers per 30 s epoch, in the order wake, light, deep, REM. The softmax of them is
the posterior.

The raw-seconds network follows a published design: Vaquerizo-Villar F et al., *Engineering Applications of
Artificial Intelligence* 2025;162:112562. I wrote it again from the text of that paper;
[`RUN-RECORD.md`](../RUN-RECORD.md), paragraphs 54.1 and 54.2, says what the paper states and what I had to
choose. The fits here are my own, on open recordings only.

## Input of each type

**Feature network.** `prepare_inputs(table, block_columns)` takes the table from the feature code. It sets
values that were not measured to 0, cuts every value to the range −8 to 8, and adds two kinds of column:
`miss`, the share of the epoch's values that were not measured, and one flag per block of inputs that says
whether the block was measured in this night at all. `config.json` beside the weight files gives the input
names and the blocks.

**Waveform network.** `prepare_wave(x, fs, n_epochs)` resamples one ECG lead to 128 Hz, applies a 0.5 Hz
high-pass filter, divides by the night's 99th percentile of the absolute value and cuts to the range −4 to 4.

**Raw-seconds network.** It has no flag for a series that is absent: an absent series enters as zeros, which
after the scaling per night is that night's own mean. A night without the breathing belt belongs to the strap
line. The series come from
[`features/seconds/per-second-series.mjs`](../features/seconds/per-second-series.mjs). Each series is scaled
per night, then `raw_posterior(net, series)` gives one posterior per epoch.

| Line | Series, in this order | Scaling per night |
|---|---|---|
| EEG | log power in six bands: delta, theta, alpha, sigma, beta, gamma | `scale_robust` |
| Heart | heart rate, beat amplitude, chest effort belt | `scale_robust` |
| Oximeter | blood oxygen, pulse rate | `scale_plain` |

**Smallest EEG network.** `small_net_posterior` takes the 35 EEG columns, the position in the night, `miss`
and the presence flag. It standardises them with the stored mean and spread and averages the posteriors of
the three networks.

## How a line is formed

A line is a plain mean of posteriors. Nothing is fitted on top. The stage of an epoch is the class with the
largest mean posterior.

The minutes of deep sleep of a night come from `deep_minutes()`. The EEG line reports 0.5 × the sum of the deep
probability (`summed=True`) and gives the count of deep epochs beside it. Every other line and the smallest EEG
network report the count. The reason is a finding of the
[deep-sleep duration benchmark](../benchmarks/n3-duration/README.md#a-finding-minutes-from-the-summed-probability).

| Line | Formed as |
|---|---|
| EEG | (F + R) / 2. F = mean of the 25 feature networks. R = mean of the 15 raw-signal networks. |
| Heart | (M + W) / 2. M = (F + R) / 2 with F = mean of the 5 feature networks and R = mean of the 15 raw-seconds networks. W = mean of the 15 waveform networks. |
| Strap | (F + W) / 2. F = mean of the 5 strap feature networks, which read no breathing belt. W = the same 15 waveform networks. |
| Oximeter | (F + R) / 2. F = mean of the 5 feature networks. R = mean of the 15 raw-seconds networks. |
| Body | (M + O) / 2. M as in the heart row, O = the oximeter line. It has no file of its own. |

The mean is taken member by member, not file by file. In the heart line each of the 15 waveform files weighs
1/30, each of the 5 feature files 1/20 and each of the 15 raw-seconds files 1/60.

A file name gives the seed and the fold: `s2-f3` is seed 2, fold 3. A fold network did not see one fifth of
the fit people; `fall` networks saw all of them. For a new night, average all files of a member.

## What to know before you compare numbers

- **Batches change the result.** The feature networks of the heart, strap and oximeter lines scored the
  unseen nights in batches of 32, each batch padded with rows of zeros (on every column, the presence flags
  included) to its longest night. The padding changes the output for the other nights of the batch, because
  the normalisation layers and the recurrent layer read the padded rows too. A night's output depends only on
  the padded length of its batch, not on which nights share it.
  - *To get the papers' posteriors:* `scoring-batches.json` gives the padded length of every batch that held
    nights of the public clinic set, and the rule that places a night in its batch. Score a night with
    `posterior_padded(net, x, batch_of(k, line))`. Checked on all 994 clinic nights (919,246 epochs, no label
    read): largest posterior difference 0.0002; another stage on 31 epochs for one heart feature network and
    on 54 for one oximeter feature network. The strap table is built from the scoring tool's list of nights
    and is not compared with stored posteriors. The table covers the public clinic set only.
  - *Scored alone* (`posterior`), a night gets another stage on 2.8 % of its epochs from one heart feature
    network and on 1.9 % from one oximeter feature network. The kappa of nights scored alone was measured
    on 6 December 2026: each line reads 0.002 to 0.003 lower than in batches (heart 0.5357, strap 0.5140,
    oximeter 0.5088, body 0.5551; [`pre-statements/`](../pre-statements/2026-12-06-nights-scored-alone.result.md)).
  - `posterior_batch` scores a list of nights together, padded to the longest of them.
  - The EEG figure comes from nights scored alone; for the EEG ensemble the two ways differ by 0.0008 in
    kappa (EEG paper, Section 4). The raw-seconds and waveform networks always scored a night alone.
- The fit stored a stage transition table for each feature network (`per_file` in `config.json`). The fit
  used it only to choose which pass to keep. The published figures take the largest posterior, and this
  code does not use the table.
- The weight files hold weights only. The fit's own records (losses, scores on held-out people) are not in
  them.

## The smallest network with 8-bit weights

The smallest EEG network is released with 32-bit weights (58,896 bytes). `small_net_8bit.py` rounds each of its
30 weight tensors to 8 bits, with one scale per tensor, and compares the result with the released file. It
reads no human stage.

| Quantity | Value |
|---|---|
| Size with 8-bit weights | 14,380 bytes: 13,956 weights, 30 scales, and the mean and spread of the inputs in 32 bits |
| Stored synthetic night, 240 epochs | largest difference of a posterior 0.0105; 239 of 240 stages equal |
| 178 nights of four open corpora, 165,812 epochs | 99.80 % of the stages equal; kappa between the two versions 0.997 |
| Minutes of deep sleep, 8-bit minus released, same nights | mean +0.19, mean absolute 0.35, largest 3.5 |
| Time for a night of 960 epochs, three nets, one thread | 31 ms on a desktop processor of 2024 (torch 2.14.0) |

Limits of these figures. Only the weights are rounded: the arithmetic stays in floating point, and a version
with integer arithmetic is not built. The time is not that of a small device. The agreement is between two
versions of one model. It is not an accuracy: the 8-bit version was not scored against human stages.

```
python networks/small_net_8bit.py                      # size, the stored night, time
python networks/small_net_8bit.py <folder> [<folder>]  # and nights: folders of l72 tables of the loader
```

## Epochs with no measured value

A network gives four numbers for every epoch, also where the sensor gave nothing. Three helpers mark such epochs:

```python
import klimbat_nets as N
m = N.measured_table(table, config["inputs"])        # feature network: any own column of the epoch holds a value
m = m | N.measured_series(series)                    # raw-seconds network: any second of the epoch holds a value
letters = N.stages(p, m)                             # "-" where no member's input was measured
```

Columns that describe other epochs, the position in the night, the coverage columns and a measured-share column
(a name that ends in `.meas`) do not count. The limit is zero measured values. Two higher limits were tested on
the 994 clinic nights, on the lines that the [result](../pre-statements/2026-12-08-not-scored-limit.result.md)
names, and I recommend neither. `check_networks.py` tests the marker on made-up inputs.

## Licence

Code: Apache-2.0. Weights: CC BY 4.0. **Not a medical device.** See [`DISCLAIMER.md`](../DISCLAIMER.md).
