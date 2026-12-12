# The fit scripts

These are the scripts that made the released networks and formulas. They are the files the fits ran, with
two kinds of change: comments that pointed to private notes now point to the run record, and the folder
names of my machine are relative paths. No other statement is changed.

The scripts are a record first and a tool second. They expect the input tables in a cache folder.
[`loader/`](../loader/) builds that folder from the published corpora. To use a released model you do not need
this folder: see [`networks/`](../networks/), [`features/`](../features/) and [`formulas/`](../formulas/).

Comments that say "run record 72.2b" or similar give the paragraph of the run record where the choice was
made and tested.

## Which script made which model

| Model | Script | Files it made |
|---|---|---|
| EEG feature networks | `seqnet72.py` | 25 (seeds 1 to 5, folds 0 to 4) |
| EEG raw-signal networks | `unet72.py` | 15 (seeds 0 to 2, folds 0 to 4) |
| Smallest EEG network | `p75n.py` (reads `p75.py`, `px75.py`) | 1 |
| Heart feature networks | `seqnet63.py` | 5 (seeds 1 to 5, all fit people) |
| Heart raw-seconds networks | `unet70.py` | 15 (seeds 0 to 2, folds 0 to 4) |
| Waveform networks | `wave95.py` (reads `seqnet63.py`) | 15 (seeds 1 to 3, folds 0 to 4) |
| Strap feature networks | `seqnet63.py` | 5 (seed 1, folds 0 to 4) |
| Oximeter feature networks | `seqnet63.py` | 5 (seeds 1 to 5, all fit people) |
| Oximeter raw-seconds networks | `unet66.py` (one run), `unet67.py` (seeds 1 and 2) | 15 |
| EEG formula | `p75d.py` (reads `p75.py`, `p75b.py`) | 1 |
| Heart formula | `px75c.py` (first pass), then `px75d.py` (second pass) | 1 |
| Oximeter formula | `px75b.py` (reads `px75.py`, `p75d.py`) | 1 |

`ens46.py` merges the fold runs of one fit into one folder of posteriors. `n99avg.py` forms the means of the
heart line. `apply99.py` scores nights with one saved feature network, with no fit.

## The commands

`$CACHE` is the cache folder. `$UNSEEN` is the list of corpora that no fit saw; the scripts loaded those
nights with no labels (`--blind-nolabel`) and only wrote posteriors for them. `$s` is the seed, `$k` the fold.

The fit corpora:

```bash
EEG=hmc,anphy,surrey,isleeps2,boashb,boaspsg,anphy.ff,boashb.ff,boaspsg.ff,boashb.fm2,isleeps,isleeps2.c,ucddb,capslpdb
HEART=hmc,dodh,slpdb,isleeps,ucddb,capslpdb,covisleep,msl,aauwss,isleeps2,anphy,surrey
OXI=isleeps,ucddb,capslpdb,boas,covisleep,aauwss
```

[`formulas/README.md`](../formulas/README.md) says which corpus each short name is. A name with a suffix is
a second EEG derivation of the same nights.

**EEG**

```bash
python seqnet72.py --cache $CACHE --features l72 --blocks eeg --group-subjects --presence --threads 6 \
  --class-weight none --device cuda --blind-nolabel --seed $s --fold $k --cohorts $EEG \
  --blind-cohorts $UNSEEN --save-proba <folder> --save-model <file>
python unet72.py --cache $CACHE --tag g72 --ns 6 --robust --seed $s --fold $k --dropout 0.5 --amp --threads 6 \
  --pool-cohorts $EEG --blind-cohorts $UNSEEN --blind-nolabel --out <folder> --save-proba <folder>
```

**Heart and strap**

```bash
# heart feature networks: one fit on all fit people per seed
python seqnet63.py --cache $CACHE --group-subjects --presence --threads 6 --class-weight none --device cuda \
  --blind-nolabel --seed $s --cohorts $HEART --train-cohorts $HEART --test-cohorts $UNSEEN --fold 0 \
  --features ecg2r+rsp --blocks ecg.,ecgd.,resp --drop ^posture --save-proba <folder> --save-model <file>
# strap feature networks: no breathing belt
python seqnet63.py --cache $CACHE --group-subjects --presence --threads 6 --class-weight none --device cuda \
  --cohorts $HEART --seed 1 --features ecg2r --blocks ecg.,ecgd. --drop ^posture --fold $k \
  --save-proba <folder> --save-model <file>
# waveform networks
python wave95.py fit --cohorts $HEART --fold $k --seed $s --allow-missing -1 --save-proba <folder> \
  --save-model <file> --device cuda
# raw-seconds networks
python unet70.py --cache $CACHE --tag e70 --ns 3 --robust --seed $s --fold $k --dropout 0.5 --amp --threads 6 \
  --pool-cohorts $HEART --blind-cohorts $UNSEEN --blind-nolabel --out <folder> --save-proba <folder>
```

**Oximeter**

```bash
python seqnet63.py --cache $CACHE --group-subjects --presence --threads 6 --class-weight none --device cuda \
  --blind-nolabel --seed $s --cohorts $OXI --train-cohorts $OXI --test-cohorts $UNSEEN --fold 0 \
  --features oxy1 --drop '^m[ob]' --blocks spo2,pulse --save-proba <folder> --save-model <file>
python unet66.py --cache $CACHE --fold $k --dropout 0.5 --amp --threads 6 --pool-cohorts $OXI \
  --blind-cohorts $UNSEEN --blind-nolabel --out <folder> --save-proba <folder>
python unet67.py --cache $CACHE --seed $s --fold $k --dropout 0.5 --amp --threads 6 --pool-cohorts $OXI \
  --blind-cohorts $UNSEEN --blind-nolabel --out <folder> --save-proba <folder>
```

**Formulas**

```bash
# EEG: the target "mix" is half the scored stage, half the posterior of the EEG feature networks
python p75d.py --cache $CACHE --cohorts $EEG --blind-cohorts <one unseen corpus> --teacher <posterior folder> \
  --out <folder> --coef <file stem> --report <file> --threads 6 --device cuda --first f2 --check \
  --targets lab,dis,mix
# heart: first pass, then second pass; the target "lab" is the scored stage
python px75c.py --line E --model <heart feature network, seed 1> --features ecg2r+rsp --expect-inputs 361 \
  --cache $CACHE --cohorts $HEART --blind-cohorts <one unseen corpus> --teacher <posterior folder> \
  --target lab --threads 6 --out <folder> --coef <file stem> --report <file> --ranks 8 --device cuda
python px75d.py <the same first eleven options> --first <folder of the first pass> \
  --first-coef <file stem of the first pass> --rank 8 --out <folder> --coef <file stem> --report <file> --device cuda
```

The oximeter formula and the smallest EEG network:

```
# oximeter formula: first and second pass in one run; the released table is the one of target "dis"
# (the target is the posterior of a teacher, not the scored stage)
python px75b.py --line O --model <saved oximeter feature network of the fit, seed 2> --features oxy1 \
  --expect-inputs 259 --cache $CACHE --cohorts $OXI --blind-cohorts $UNSEEN --teacher <teacher folder> \
  --out <folder> --coef <file stem> --report <file> --check-line <folder of the mean of the five oximeter feature networks> \
  --expect-files 16008 --targets lab,dis,mix --device cpu --threads 6

# smallest EEG network: three seeds, their mean is the released stager; target "mix"
python p75n.py --cache $CACHE --cohorts $EEG --blind-cohorts challenge --teacher <teacher folder> \
  --out <folder> --model <file stem> --report <file> --expect-files 2140 --variants g --targets mix \
  --seeds 1,2,3 --passes 30 --batch 16 --lr 0.003 --device cuda --threads 2 --every 1
```

Three things these two commands lean on are not in this folder. `--model` is the fit's own saved file of a
feature network, not the `.safetensors` release file. The oximeter teacher folder holds out-of-fold posteriors of
the same feature network design: five fold fits on `$OXI`, merged with `ens46.py`. The teacher folder of the
smallest EEG network holds the posteriors of a small head on a frozen open-licensed pretrained encoder
(run records 79 and 88; EEG paper, Section 3.4); the tool that built it is not included. `--expect-files` is a guard on the number
of night files and holds for my copy of the corpora.

The raw-seconds scripts (`unet66.py` and the three after it) carry a default corpus list from an earlier
experiment on restricted cohorts. No released model was fitted with it: every command above passes its own list.

## Self-tests

`unet66.py`, `unet67.py`, `unet70.py`, `unet72.py` take `--selftest`; `wave95.py` takes `selftest`;
`p75n.py`, `p75b.py`, `p75d.py` take `--selftest`. They need no recording.

## Words in the scripts

The scripts are as they ran, comments included. `LOCAL ONLY` meant that a script stayed on my machine at the
time. `litstack52` is an earlier script of mine with the same rank transform. `family F1` to `F7` are the run
records' labels for the variants of the formula.

## Known limits of the scripts

- `seqnet63.py` and `seqnet72.py` put the nights of one person in one fold by a rule on the name of the night
  (`fold_of`, with `--group-subjects`). The rule has no entry for the MIT-BIH polysomnographic set. Two pairs of its
  records carry one number with the letters `a` and `b`, and each pair falls in two folds.
- The loader writes 631 heart tables for the twelve released corpora, and the fits use 630 nights. The
  difference is the label gate of `seqnet63.py` (`label_gate`): it refuses a night whose labels put more than
  half of the sleep in REM or less than a fifth in light sleep. It refused one night of the CAP sleep
  database. `LABEL_GATE=0` in the environment turns the gate off; the released fits ran with it on.
- `ens46.py` writes its output folder before it tests that no fit night is in more than one fold. A run that ends
  with that refusal leaves its files behind. Do not use them.

## What is not here

- The shell scripts that queued the jobs on my machine.
- The fit logs.

## Licence

Apache-2.0. **Not a medical device.** See [`DISCLAIMER.md`](../DISCLAIMER.md).
