# Note 2 to the pre-statement "a repaired beat quality step for the heart and strap feature members"

Written 9 December 2026, 16:37 (UTC), before the read. Author: Michal Planicka. This note adds to
[`2026-12-08-beat-quality-step-repair.md`](2026-12-08-beat-quality-step-repair.md) and to its
[note 1](2026-12-08-beat-quality-step-repair.note-1.md); those texts are unchanged.

The scoring session compared my posteriors with its stored ones before the read, with no label, and found
that my instructions for the read named the members of two lines wrongly. The pre-statement itself left one
member unnamed. This note fixes the members before any figure of the read exists.

## What the pre-statement left open

A released line is a plain mean of posteriors (`networks/README.md`, the table of lines):

- heart line: (M + W) / 2, with M = (F + R) / 2. F is the mean of the 5 feature networks, R the mean of the
  15 raw-seconds networks, W the mean of the 15 waveform networks.
- strap line: (F + W) / 2. F is the mean of the 5 strap feature networks, W the same waveform networks.

The pre-statement says that the feature networks score the repaired tables and that the waveform member
does not change. It does not name the raw-seconds networks R. They read a heart rate and a beat height a
second, and these series come from the same beats as the feature tables. I built the feature tables again
with the repaired step. I did not build the per-second series again, and I have not measured how far the
repaired step moves them.

## What is read, fixed here

One arm, as pre-stated: only the feature networks see the repaired step.

- F' = the mean of the 5 feature networks of a line on the repaired tables, each night scored alone.
- "The feature member" of the pre-statement is M, as in the text of 7 December. Its repaired form is
  M' = (F' + R) / 2, with R the stored posteriors of the released step.
- The heart line is (M' + W) / 2. The strap line is (F' + W) / 2, with F' of the strap networks. W is the
  stored waveform member.
- Each of the three is paired with its released form on the same nights: M, (M + W) / 2 and (F + W) / 2.

The figures, the sets, the interval and the rule are those of the pre-statement. Nothing else changes.

## The check before the read, without labels

- Five cohorts: my tool gave the stored posterior of the released step byte for byte on 200 of 200 sampled
  nights and lines, from the released tables.
- Clinic set: I made F from the released tables for all 994 nights and both lines. The scoring session
  compares them with its stored members and lines, with no label: the heart F with its stored feature
  member, and (strap F + W) / 2 with its stored strap line. If a night differs by more than rounding, the
  read does not start.

## What this means for the rule

- **If the repaired step is taken**, it is taken for the feature tables only. The per-second series of the
  raw-seconds networks keep the released step until a read of their own, which would be a further text.
  The code would then say that the two kinds of input use different steps.
- **A figure of this read says less about the step than I wrote.** In the heart line the feature networks
  carry a quarter of the weight, and in M a half. A change of F moves M and the line by less than it moves
  F. The limit of 0.003 stays as stamped, on M and on the lines. I add no figure for F alone, because none
  was pre-stated.
- **The expectation for MrOS** (M higher by 0.000 to 0.020) was written with the feature networks in mind
  and not with their half weight in M. I do not change it; I say here that it was loose.
