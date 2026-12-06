# Pre-statement: the released oximeter and body lines on five restricted cohorts

Written 6 December 2026, 13:49 (UTC), before the read. Author: Michal Planicka.

## Why

The headline figures of the released lines come from one set of nights: the 994 clinic nights of the
PhysioNet/Computing in Cardiology Challenge 2018. The papers print figures on restricted research cohorts
for earlier models only (ECG paper, Table 4; oximetry paper, Table 4), and no figure there for the body
line. An outside review of version 0.2.0 named this gap. Some of the released lines can be read on those
cohorts now, and this text states that read.

No released model was fitted on any night of these cohorts.

## The nights

Five cohorts of the National Sleep Research Resource, as loaded for the earlier reads: the Sleep Heart
Health Study, visits 1 and 2; the Multi-Ethnic Study of Atherosclerosis; the Cleveland Family Study; the
Osteoporotic Fractures in Men Study. An arm uses every night that carries its signals: 14,492 nights for the
heart member, 14,461 for the oximeter line, and for the body line the nights that have both. The session
reports each count.

## What I made before this text, with no label read

The feature networks scored these nights in batches when the earlier reads were made. With the public
network code (`networks/klimbat_nets.py`, function `posterior`) and the released weight files, the 5 heart
feature networks, the 5 strap feature networks and the 5 oximeter feature networks have now scored each
night alone. For each line I formed the plain mean of its 5 networks. I computed no score and opened no
stage.

| Member | Nights scored alone | Epochs with another stage, scored alone against the stored batched mean |
|---|---|---|
| heart, mean of the 5 feature networks | 14,492 | 2.86 % (493,442 of 17,246,004 epochs) |
| oximeter, mean of the 5 feature networks | 14,461 | 1.78 % (306,025 of 17,176,224 epochs) |
| strap, mean of the 5 feature networks | 14,492 | not compared: no batched posteriors of it exist for these cohorts |

Short hashes of the three folders of means (SHA-256 over the SHA-256 of each file, files in byte order of
their names): heart `fecaf06216ef821a`, oximeter `03afe2c7b538224f`, strap `f6e2e05e835e92de`. The strap folder is not read now (see "What
is not read").

## What is read

- **The arms.** Each is formed as released (`networks/README.md`, the table of lines), once with the stored
  batched mean of the feature networks and once with the mean scored alone. The raw-seconds networks always
  scored a night alone, and their stored posteriors are used in both.
  - oximeter line: (F + R) / 2
  - heart member M: (F + R) / 2. This is the heart line without its waveform member, and it is the half of
    the body line that reads the heart and the breathing belt.
  - body line: (M + O) / 2, with O the oximeter line
  - oximeter formula: its stored posteriors. A formula has no batch, so it has one figure. If the scoring
    session has read this arm on these cohorts before, it reports that figure and does not read it again.
- **The figures**, for each arm: four-class kappa pooled over the five cohorts, and for each cohort; the
  central 95 % of each, over subjects drawn again 2,000 times; recall of each class, pooled. Paired on the
  same drawn subjects: scored alone minus batched; the body line minus M; the body line minus the oximeter
  line.
- **The draw.** A person can have more than one night: the two visits of the Sleep Heart Health Study are
  the same people, and the men's cohort has two visits. All nights of one person are drawn together. In the
  pooled figure the draw is made inside each study, so every drawn set has the cohort sizes of the real one.
- **The method** is otherwise the one of the earlier reads of this folder: the kappa and the percentile
  interval of `reproducibility/evaluation/score.py`.

## The check before the figures

The session first prints, from the stored batched posteriors:

- the oximeter line on each cohort. The oximetry paper prints 0.540, 0.487, 0.422, 0.410 and 0.596 (Table
  4, network ensemble, in the order of that table).
- the heart member M pooled over its 14,492 nights. The ECG paper prints 0.5552 (Section 4.2).

A figure other than the printed one stops that arm as a wrong folder. The session also checks the hashes of
the heart and oximeter folders above.

## What I expect

- **Scored alone against batched.** On the clinic set every line read 0.002 to 0.003 lower when a night was
  scored alone. I expect the same direction here on every arm, and a pooled difference between −0.001 and
  −0.004. With this many nights I expect each paired interval wholly below zero.
- **The body line.** I expect it above both of its members on the pool and on every cohort. On the clinic
  set the body line was 0.031 above its heart member and 0.048 above the oximeter line. Here the two
  members are further apart (0.555 for M against about 0.48 for the oximeter line, from the table), so I
  expect a smaller gain: the body line 0.015 to 0.04 above M, with a pooled kappa between 0.57 and 0.60.
- **The weak cohort.** On the multi-ethnic cohort the oximeter line is at its lowest (0.410) and its
  raw-seconds member is weak. I expect the smallest gain of the body line over M there, and I do not rule
  out a gain of zero.
- **Intervals.** With about 14,500 nights I expect a pooled interval about 0.006 wide.

## What follows from each outcome

No model changes; the weight files are the released ones. Nothing is chosen from this read.

- The figures go into the papers, the model cards and the README as they fall: the oximeter line and the
  body line get a restricted-cohort figure for the released files, scored alone.
- If the body line is not above M on the pool, the text of the body paper says that the gain of the second
  signal did not carry to these cohorts, and the body model card says so.
- If the body line is below M on a cohort, with an interval wholly below zero, the papers name the cohort
  and I report it as a limit of the equal-weight mean. I change no weight.
- If scored alone differs from batched by 0.01 or more on an arm, I look for the cause without labels before
  any text changes.

## What is not read

- **The heart line and the strap line.** Both contain the waveform networks, which have no posteriors for
  these cohorts. Applying them needs one ECG lead of each night at 128 samples a second. If I do that, the
  two lines get their own pre-statement before their read. The strap means made above are kept for it.
- **The formula body line and the heart formula.** The heart formula has no posteriors for these cohorts.
- **The EEG lines.** Their restricted-cohort read is in the EEG paper and is not repeated.
- A wrist-worn set and a guard cohort that the earlier reads kept apart stay apart.

## The read

One read for each arm, by the scoring session, which builds no model. Three limits bind it: a set that is
locked stays unread; the session uses no set that it would have to read a second time; only pooled figures
leave it, no value of a single night or person. The result is written as
`2026-12-06-restricted-cohorts-oximeter-body.result.md` in this folder, with its own time stamps.
