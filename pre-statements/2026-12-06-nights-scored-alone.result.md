# Result: the heart, strap, oximeter and body lines with every night scored alone

Written 6 December 2026, 11:33 (UTC). Pre-statement: [`2026-12-06-nights-scored-alone.md`](2026-12-06-nights-scored-alone.md),
stamped 6 December 2026. Author: Michal Planicka.

The scoring session read the pre-statement in the repository at commit `e69dd86` and ran each arm once,
after the stamps. The three folder hashes of the pre-statement matched. The check before the figures held
for all five batched arms, so no arm stopped.

The session added one check that the pre-statement does not name, and it read no label: before a label was
opened, it rebuilt the five stored batched lines from their stored members by the table of
`networks/README.md`. The largest difference to the stored lines was 0.00000006, so the members are the
right ones.

## The figures

994 nights, 892,262 scored epochs. "Batched" is the scoring of the papers; "alone" is each night scored by
itself, as a user scores it.

| Line | Batched (published) | **Scored alone** | Central 95 % of the alone figure | Alone minus batched (central 95 %) | Epochs with another stage |
|---|---|---|---|---|---|
| heart line | 0.5375 | **0.5357** | 0.5255 to 0.5462 | -0.0019 (-0.0025 to -0.0012) | 0.68 % |
| strap line | 0.5162 | **0.5140** | 0.5039 to 0.5246 | -0.0021 (-0.0030 to -0.0013) | 1.25 % |
| oximeter line | 0.5104 | **0.5088** | 0.4988 to 0.5190 | -0.0016 (-0.0021 to -0.0010) | 0.95 % |
| body line | 0.5585 | **0.5551** | 0.5452 to 0.5653 | -0.0034 (-0.0042 to -0.0028) | 1.03 % |
| strap line with oximeter line | 0.5388 | **0.5373** | 0.5272 to 0.5475 | -0.0015 (-0.0021 to -0.0009) | 0.92 % |

The last column is counted on all 919,246 epochs of the files and read no label.

Scored alone, per night (993 nights with more than one human class) and by class:

| Line | Kappa per night: lower quartile / median / upper quartile | Recall: wake / light / deep / REM |
|---|---|---|
| heart line | 0.417 / 0.537 / 0.636 | 0.723 / 0.793 / 0.539 / 0.587 |
| strap line | 0.394 / 0.516 / 0.622 | 0.604 / 0.793 / 0.601 / 0.604 |
| oximeter line | 0.380 / 0.508 / 0.614 | 0.702 / 0.735 / 0.638 / 0.574 |
| body line | 0.433 / 0.559 / 0.657 | 0.825 / 0.758 / 0.564 / 0.606 |
| strap line with oximeter line | 0.416 / 0.538 / 0.639 | 0.669 / 0.785 / 0.628 / 0.603 |

## Against the pre-statement

- **Within 0.005 of the batched figure.** Expected, and it held for every line. The largest gap is the body
  line with -0.0034.
- **No common direction.** Expected, and wrong. All five lines read lower when a night is scored alone, and
  each paired interval lies wholly below zero. The published figures were higher than what the released
  files give for a night scored by itself, by 0.002 for the heart, strap and oximeter lines and by 0.003 for
  the body line.
- **No interval that excludes zero by more than 0.005.** It held.
- **A difference of 0.01 or more.** None. The rule for a search of the cause did not apply.

I have no tested explanation for the common direction. The batched scoring padded each night with rows of
zeros that the network also read; why that raised kappa a little on every line I did not examine.

## What follows, as stated before the read

- The figures scored alone become the headline figures of these lines in the README, the model cards and
  the papers: heart line 0.5357, strap line 0.5140, oximeter line 0.5088, body line 0.5551, strap line with
  oximeter line 0.5373. The batched figures stay in the run record with their batch table.
- The texts say that the earlier published figures were higher by 0.002 to 0.003, with the intervals above.
- The comparisons between lines are computed again from the figures scored alone before any sentence that
  rests on them is kept.
- No model changes; the weight files are the released ones.

The printed output of the read:

```
label-free: epochs with another stage, alone against batched (of 919246 epochs)
  heart 0.68 %   strap 1.25 %   oximeter 0.95 %   body 1.03 %   pair 0.92 %

arm        batched (check)   alone   central 95 %       alone - batched (central 95 %)
heart      0.5375 match      0.5357  0.5255 to 0.5462   -0.0019 (-0.0025 to -0.0012)
strap      0.5162 match      0.5140  0.5039 to 0.5246   -0.0021 (-0.0030 to -0.0013)
oximeter   0.5104 match      0.5088  0.4988 to 0.5190   -0.0016 (-0.0021 to -0.0010)
body       0.5585 match      0.5551  0.5452 to 0.5653   -0.0034 (-0.0042 to -0.0028)
pair       0.5388 match      0.5373  0.5272 to 0.5475   -0.0015 (-0.0021 to -0.0009)

alone, per-night Q1 / median / Q3 (993 nights)   recall wake / light / deep / REM
heart      0.417 / 0.537 / 0.636                 0.723 / 0.793 / 0.539 / 0.587
strap      0.394 / 0.516 / 0.622                 0.604 / 0.793 / 0.601 / 0.604
oximeter   0.380 / 0.508 / 0.614                 0.702 / 0.735 / 0.638 / 0.574
body       0.433 / 0.559 / 0.657                 0.825 / 0.758 / 0.564 / 0.606
pair       0.416 / 0.538 / 0.639                 0.669 / 0.785 / 0.628 / 0.603
```
