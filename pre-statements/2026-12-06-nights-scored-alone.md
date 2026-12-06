# Pre-statement: the heart, strap, oximeter and body lines with every night scored alone

Written 6 December 2026, 11:25 (UTC), before the read. Author: Michal Planicka.

## Why

The feature networks of the heart, strap and oximeter lines scored the clinic nights in batches of 32,
padded with rows of zeros to the longest night of the batch. The padding changes a night's output (see
`networks/README.md`, "Batches change the result"). The published kappas of these lines and of the body line
therefore describe the batched scoring. A user who stages a night scores it alone. The kappa of nights
scored alone has not been measured. An outside review of version 0.2.0 named this gap.

## What I made before this text, with no label read

With the public network code (`networks/klimbat_nets.py`, function `posterior`) and the released weight
files, each of the 15 feature networks scored each of the 994 clinic nights alone: 5 of the heart line, 5 of
the strap line, 5 of the oximeter line. The inputs are the stored tables of the earlier scoring. For each
line I formed the plain mean of its 5 networks. I computed no score and opened no stage.

What I know from this, against the stored batched posteriors on 919,246 epochs:

| Member | Epochs with another stage, scored alone against batched |
|---|---|
| heart feature networks, each of the 5 | 2.07 % to 2.77 % |
| heart, mean of the 5 | 2.23 % |
| oximeter feature networks, 4 of the 5 (the batched posteriors of the fifth are not stored) | 1.81 % to 2.45 % |
| oximeter, mean of the 5 | 1.87 % |
| strap feature networks | not compared: their batched posteriors are with the scoring session |

Short hashes of the three folders of means (SHA-256 over the SHA-256 of each of the 994 files, files in
byte order of their names): heart `bb727f07ce2f600b`, strap `93d75302e79c6ec6`, oximeter `3cf489fba2de4e2e`.

## What is read

- **The arms.** Each line formed as released (`networks/README.md`, the table of lines), with the mean of
  its feature networks replaced by the mean scored alone. Every other member is the stored one; the
  raw-seconds and waveform networks always scored a night alone.
  - heart line: (M + W) / 2, M = (F + R) / 2
  - strap line: (F + W) / 2
  - oximeter line: (F + R) / 2
  - body line: (M + O) / 2, with M of the heart line and O the oximeter line, both with F scored alone
  - strap line with oximeter line: the plain mean of the two lines above
- **The nights.** The 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018.
- **The figures**, for each arm: pooled four-class kappa; its central 95 % over nights drawn again 2,000
  times; kappa per night as quartiles; recall of each class. And paired on the same drawn nights: scored
  alone minus batched, with its central 95 %.
- **The method** is the one of the read of the strap and oximeter pair: the functions and the drawn nights
  of `reproducibility/evaluation/score.py`.

## The check before the figures

The session first prints the pooled kappa of each batched line from its stored files: 0.5375 (heart), 0.5162
(strap), 0.5104 (oximeter), 0.5585 (body), 0.5388 (strap with oximeter). A figure other than the stored one
stops that arm as a wrong folder. It also checks the three hashes above.

## What I expect

A feature network is one of two or three members of a line, and the mean of five networks differs from the
batched mean on about 2 % of epochs. I expect each line's kappa scored alone within 0.005 of the batched
figure, with no common direction. I do not expect a paired interval that excludes zero by more than 0.005.

## What follows from each outcome

No model changes; the weight files are the released ones.

- Whatever the figures, the kappa of nights scored alone becomes the headline figure of each of these lines
  in the README, the model cards and the papers, because it is what a user gets. The batched figures stay in
  the run record with their batch table.
- If an arm scored alone is lower than batched and the paired interval lies wholly below zero, the text
  says that the published figure was higher than what the released files give, and by how much.
- If a difference is 0.01 or more in either direction, I do not treat it as noise: before any text changes,
  I look for the cause without labels (which nights, which padded lengths), and report it.
- The comparisons between lines that the papers make (heart against strap, body against its members) are
  computed again from the figures scored alone. A sentence that no longer holds is corrected.

## The read

One read for each arm, by the scoring session, which builds no model. Only pooled figures and quartiles
leave it; no value of a single night. The result is written as `2026-12-06-nights-scored-alone.result.md` in
this folder, with its own time stamps.
