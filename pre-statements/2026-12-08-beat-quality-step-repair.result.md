# Result: a repaired beat quality step under the released heart and strap feature networks

Written 9 December 2026, 18:46 (UTC), after the read. Author: Michal Planicka.

This is the result of [`2026-12-08-beat-quality-step-repair.md`](2026-12-08-beat-quality-step-repair.md), of
its [note 1](2026-12-08-beat-quality-step-repair.note-1.md) and of its
[note 2](2026-12-08-beat-quality-step-repair.note-2.md). The scoring session, which builds no model, read
once on 9 December 2026, after both notes were stamped. A marker file refuses a second read. Only pooled
figures left the session. I opened no stage of these nights.

**The repaired step is taken, for the heart feature tables.** No cohort and not the clinic set falls by more
than 0.003 on any line. The largest fall is 0.0002. In the Osteoporotic Fractures in Men Study (MrOS) all
three lines rise.

No weight was changed and nothing was fitted. As note 2 says, only the 5 feature networks of a line scored
the repaired tables. The raw-seconds networks and the waveform networks are the stored ones of the released
step.

## The checks before the labels

- The hashes of the seven folders of posteriors agreed with the list: for each line, the feature networks
  on the repaired tables of all nights and on the released tables of the clinic nights (four folders); the
  waveform member of the five cohorts; and the two folders of the released feature networks on the five
  cohorts.
- All 15,486 nights had the same count of epochs in every member, and every night had its label file.
- Clinic set, without labels: my feature networks on the released tables equal the stored feature networks
  of the heart line on 994 of 994 nights (largest difference 1.2e-7). For the strap line the scoring session
  compared 50 nights before the read. I ran all 994 after the read: (strap feature networks + waveform
  member) / 2 equals the stored strap line, largest difference 8.9e-8.
- The released forms, built again from these members, gave the printed figures: on the pool of five M
  0.5584, the heart line 0.5417 and the strap line 0.4930; on the clinic set the heart line 0.5357 and the
  strap line 0.5140.

The first attempt of the scoring session stopped on a wrong path before a label was open. The second attempt
is the read.

## Kappa

Four classes, pooled over the scored epochs of a set. In brackets the central 95 % of the change over
nights drawn again 2,000 times. SHHS is the Sleep Heart Health Study, MESA the Multi-Ethnic Study of
Atherosclerosis, CFS the Cleveland Family Study.

M, the feature member of the heart line. Released: (F + R) / 2. Repaired: (F' + R) / 2.

| Set | Nights | Released step | Repaired step | Change |
|---|---|---|---|---|
| SHHS visit 1 | 5,134 | 0.5955 | 0.5952 | −0.0002 [−0.0006, +0.0001] |
| SHHS visit 2 | 2,651 | 0.5651 | 0.5648 | −0.0002 [−0.0007, +0.0003] |
| MESA | 2,056 | 0.5565 | 0.5568 | +0.0003 [−0.0006, +0.0012] |
| CFS | 730 | 0.6777 | 0.6790 | +0.0013 [+0.0003, +0.0024] |
| MrOS | 3,921 | 0.4919 | 0.5058 | +0.0140 [+0.0123, +0.0156] |
| Pool of five | 14,492 | 0.5584 | 0.5628 | +0.0044 [+0.0039, +0.0050] |
| Clinic set | 994 | 0.5203 | 0.5217 | +0.0014 [+0.0002, +0.0025] |

The heart line. Released: (M + W) / 2. Repaired: (M' + W) / 2.

| Set | Nights | Released step | Repaired step | Change |
|---|---|---|---|---|
| SHHS visit 1 | 5,134 | 0.5942 | 0.5944 | +0.0002 [0.0000, +0.0004] |
| SHHS visit 2 | 2,651 | 0.5608 | 0.5608 | +0.0001 [−0.0002, +0.0003] |
| MESA | 2,056 | 0.5321 | 0.5325 | +0.0004 [−0.0001, +0.0009] |
| CFS | 730 | 0.6756 | 0.6768 | +0.0012 [+0.0006, +0.0018] |
| MrOS | 3,921 | 0.4555 | 0.4630 | +0.0075 [+0.0066, +0.0084] |
| Pool of five | 14,492 | 0.5417 | 0.5443 | +0.0026 [+0.0023, +0.0029] |
| Clinic set | 994 | 0.5357 | 0.5358 | +0.0001 [−0.0007, +0.0010] |

The strap line. Released: (F + W) / 2. Repaired: (F' + W) / 2, with the strap feature networks.

| Set | Nights | Released step | Repaired step | Change |
|---|---|---|---|---|
| SHHS visit 1 | 5,134 | 0.5651 | 0.5669 | +0.0018 [+0.0013, +0.0023] |
| SHHS visit 2 | 2,651 | 0.5168 | 0.5187 | +0.0019 [+0.0009, +0.0027] |
| MESA | 2,056 | 0.4784 | 0.4818 | +0.0033 [+0.0022, +0.0045] |
| CFS | 730 | 0.6356 | 0.6432 | +0.0076 [+0.0057, +0.0095] |
| MrOS | 3,921 | 0.3869 | 0.4035 | +0.0167 [+0.0147, +0.0187] |
| Pool of five | 14,492 | 0.4930 | 0.5001 | +0.0071 [+0.0064, +0.0078] |
| Clinic set | 994 | 0.5140 | 0.5164 | +0.0024 [+0.0003, +0.0045] |

The change is printed as the scoring session gave it, from figures with more places; it can differ from the
difference of the two rounded columns by 0.0001.

**The unit of the intervals.** My text asked for nights drawn again, and that is what was drawn. MrOS has
3,921 nights of 2,898 persons, and the two visits of SHHS share persons in the pool. The intervals of MrOS
and of the pool are therefore probably a little narrow. In the other sets a person has one night.

## The rule

The repaired step is taken if no cohort and not the clinic set falls by more than 0.003 for a line. Of the
21 changes above, two are falls (M on the two visits of SHHS, 0.0002 each). The rule is met.

MrOS rises by 0.005 or more on all three lines: M by 0.0140, the heart line by 0.0075, the strap line by
0.0167.

## Against what I expected

- **MrOS, M higher by 0.000 to 0.020:** it is higher by 0.0140. Note 2 said that this range was loose.
- **The other four cohorts and the clinic set within 0.003:** true for M and for the heart line. Not true
  for the strap line: it rises by 0.0033 on MESA and by 0.0076 on CFS. The strap line has no raw-seconds
  networks, so its feature networks carry half of the line and not a quarter.
- **The waveform verdict keeps its direction in every cohort:** it does. With the repaired step the heart
  line minus M is −0.0008, −0.0040, −0.0243, −0.0022 and −0.0428 on the five cohorts in the order of the
  tables, and −0.0185 on their pool. These six are differences of the printed figures and have no interval.

## What the outcome clause on MrOS gets wrong

The pre-statement says that with a gain of 0.005 or more on MrOS, a part of the distance between the two
members there was the step. The read says the opposite. The waveform member did not change (0.3628 on MrOS in
the read of 7 December). M rose from 0.4919 to 0.5058. So the distance between the members grew from 0.129
to 0.143, and the heart line is now 0.043 below M, where it was 0.036 below. What the step explains is a
part of the low figure of M on MrOS: 0.014 of it.

## Deep sleep, minutes a night

The scoring session also printed the stager's deep sleep minus the scored deep sleep: the mean over nights,
and in brackets the mean absolute error. My pre-statement did not ask for these figures.

| Set | M released | M repaired | Heart released | Heart repaired | Strap released | Strap repaired |
|---|---|---|---|---|---|---|
| SHHS visit 1 | −22.4 (38.6) | −22.9 (38.8) | −7.3 (36.8) | −7.6 (36.8) | +6.0 (37.9) | +5.1 (37.8) |
| SHHS visit 2 | −14.2 (35.5) | −14.6 (35.7) | +7.0 (39.3) | +6.7 (39.3) | +24.3 (45.0) | +23.3 (44.8) |
| MESA | +8.7 (30.1) | +8.2 (30.0) | +29.5 (42.4) | +29.2 (42.2) | +41.3 (49.8) | +40.0 (48.9) |
| CFS | −22.2 (38.0) | −23.2 (38.1) | −12.9 (37.3) | −13.4 (37.2) | −0.3 (38.7) | −2.4 (38.0) |
| MrOS | +14.0 (39.0) | +13.5 (38.4) | +27.6 (45.0) | +27.6 (45.0) | +39.5 (51.0) | +37.1 (49.1) |
| Pool of five | −6.6 (36.9) | −7.1 (36.8) | +9.7 (40.3) | +9.5 (40.3) | +23.1 (44.5) | +21.7 (43.7) |
| Clinic set | −15.6 (28.9) | −15.8 (28.9) | −7.8 (29.0) | −7.8 (29.0) | +1.8 (29.7) | +1.7 (29.5) |

The step moves the mean by 2.4 minutes or less and the mean absolute error by 1.9 minutes or less.

## What follows

- **The code.** The loader has the repaired step as an option, `--beat-step repaired`, for the two heart
  feature blocks ([`loader/build-cache.mjs`](../loader/build-cache.mjs), at `BEAT_STEP`). The released step
  stays the default, because every published table and every figure of the papers was made with it. The
  option is refused for the per-second series: no read has covered them with the repaired step.
- **The probe.** [`features/heart/beat-step-probe.mjs`](../features/heart/beat-step-probe.mjs) runs the
  detector of this repository on one lead with both steps and prints the share of epochs with a mean beat
  interval.
- **The weights** are the released ones. A fit on repaired tables would be a further text.

## What this read does not say

- These nights are not new. Other arms were read on them before.
- It does not test the repaired step under the raw-seconds networks. They carry half of M.
- It does not separate the two parts of the repair, the position and the limit in time.
- It tests no strap recording. The strap line was read on the lead of a sleep study.
