# Result: the released heart and strap lines on five restricted cohorts

Written 7 December 2026, 09:32 (UTC), after the read. Author: Michal Planicka.

The read was stated in `2026-12-07-restricted-cohorts-heart-strap.md`. The scoring session, which builds no
model, ran it once. No arm was read twice. Only pooled figures left the session.

No released model was fitted on any night of these cohorts.

**The waveform member did not carry to these cohorts.** On the pool the heart line is 0.0166 below its
feature member M scored alone, and the whole interval is below zero. I expected the opposite.

## The checks

- The hashes of the three folders of means agreed with the text.
- The check figure agreed: M scored alone, pooled, 0.5584, as in the earlier read.
- Every arm holds 14,492 nights (5,134 / 2,651 / 2,056 / 730 / 3,921 by cohort, in the order of the columns
  below). No night was left out for a shape or a label length that did not fit.
- Persons: 5,492 in the Sleep Heart Health Study (both visits), 2,898 in the Osteoporotic Fractures in Men
  Study, 2,056 in the Multi-Ethnic Study of Atherosclerosis, 730 in the Cleveland Family Study.
- Scored epochs: 17,244,940 on all epochs, 13,200,829 on the measured epochs.

## Epochs without a measured beat interval

Read from the heart feature tables before the labels. The pooled counts equal the counts of the
pre-statement to the epoch. SHHS is the Sleep Heart Health Study, MESA the Multi-Ethnic Study of
Atherosclerosis, CFS the Cleveland Family Study, MrOS the Osteoporotic Fractures in Men Study.

| Cohort | Epochs | No mean beat interval | Nights | Nights with over half such | Nights with every epoch such |
|---|---|---|---|---|---|
| SHHS visit 1 | 5,178,795 | 290,853 (5.6 %) | 5,134 | 44 | 7 |
| SHHS visit 2 | 3,192,620 | 761,371 (23.8 %) | 2,651 | 404 | 105 |
| MESA | 2,607,842 | 359,363 (13.8 %) | 2,056 | 32 | 1 |
| CFS | 866,222 | 68,788 (7.9 %) | 730 | 24 | 4 |
| MrOS | 5,400,525 | 2,564,572 (47.5 %) | 3,921 | 1,703 | 903 |
| Pool | 17,246,004 | 4,044,947 (23.5 %) | 14,492 | 2,207 | 1,020 |

On 1,020 nights the table holds no beat interval at all. On those nights M scored inputs marked "not
measured" for the whole night.

## Kappa

Four classes. In brackets the central 95 % over persons drawn again 2,000 times inside each study. M is the
feature member of the heart line, W the waveform member. "measured" means the epochs whose heart feature
table holds a mean beat interval.

On every scored epoch (the main figures):

| Arm | Pool | SHHS visit 1 | SHHS visit 2 | MESA | CFS | MrOS |
|---|---|---|---|---|---|---|
| M scored alone | 0.5584 [0.5553, 0.5613] | 0.5955 [0.5915, 0.5995] | 0.5651 [0.5595, 0.5708] | 0.5565 [0.5489, 0.5640] | 0.6777 [0.6675, 0.6870] | 0.4919 [0.4853, 0.4983] |
| heart line | 0.5417 [0.5388, 0.5446] | 0.5942 [0.5905, 0.5979] | 0.5608 [0.5553, 0.5663] | 0.5321 [0.5241, 0.5398] | 0.6756 [0.6658, 0.6850] | 0.4555 [0.4497, 0.4613] |
| strap line | 0.4930 [0.4899, 0.4959] | 0.5651 [0.5609, 0.5691] | 0.5168 [0.5108, 0.5230] | 0.4784 [0.4704, 0.4863] | 0.6356 [0.6238, 0.6465] | 0.3869 [0.3810, 0.3924] |
| W by itself | 0.4496 [0.4467, 0.4524] | 0.5100 [0.5060, 0.5141] | 0.4696 [0.4640, 0.4753] | 0.4217 [0.4146, 0.4285] | 0.6125 [0.6004, 0.6239] | 0.3628 [0.3576, 0.3680] |

On the measured epochs only:

| Arm | Pool | SHHS visit 1 | SHHS visit 2 | MESA | CFS | MrOS |
|---|---|---|---|---|---|---|
| M scored alone | 0.5987 [0.5959, 0.6015] | 0.5968 [0.5928, 0.6008] | 0.6187 [0.6133, 0.6243] | 0.6072 [0.6004, 0.6137] | 0.6789 [0.6688, 0.6881] | 0.5430 [0.5352, 0.5500] |
| heart line | 0.5731 [0.5703, 0.5757] | 0.5861 [0.5825, 0.5898] | 0.5729 [0.5676, 0.5786] | 0.5483 [0.5413, 0.5550] | 0.6757 [0.6655, 0.6852] | 0.5253 [0.5183, 0.5318] |
| strap line | 0.5288 [0.5257, 0.5317] | 0.5549 [0.5510, 0.5588] | 0.5280 [0.5224, 0.5342] | 0.4832 [0.4758, 0.4906] | 0.6406 [0.6288, 0.6518] | 0.4725 [0.4655, 0.4793] |
| W by itself | 0.4682 [0.4652, 0.4714] | 0.4947 [0.4907, 0.4988] | 0.4497 [0.4435, 0.4563] | 0.4038 [0.3963, 0.4114] | 0.6133 [0.6011, 0.6254] | 0.4308 [0.4232, 0.4380] |

## Paired differences

On the same drawn persons.

| Difference | Pool | SHHS visit 1 | SHHS visit 2 | MESA | CFS | MrOS |
|---|---|---|---|---|---|---|
| heart line minus M | −0.0166 [−0.0183, −0.0149] | −0.0013 [−0.0037, +0.0011] | −0.0043 [−0.0079, −0.0008] | −0.0245 [−0.0297, −0.0195] | −0.0021 [−0.0072, +0.0028] | −0.0363 [−0.0397, −0.0329] |
| heart line minus strap line | +0.0488 [+0.0472, +0.0503] | +0.0291 [+0.0271, +0.0311] | +0.0440 [+0.0407, +0.0471] | +0.0537 [+0.0496, +0.0575] | +0.0400 [+0.0348, +0.0452] | +0.0687 [+0.0654, +0.0718] |
| W minus M | −0.1087 [−0.1114, −0.1059] | −0.0855 [−0.0895, −0.0816] | −0.0955 [−0.1013, −0.0898] | −0.1348 [−0.1420, −0.1277] | −0.0652 [−0.0748, −0.0560] | −0.1291 [−0.1345, −0.1236] |
| heart line minus M, measured | −0.0256 [−0.0274, −0.0238] | −0.0108 [−0.0131, −0.0084] | −0.0457 [−0.0490, −0.0425] | −0.0589 [−0.0633, −0.0548] | −0.0032 [−0.0084, +0.0019] | −0.0177 [−0.0221, −0.0132] |
| heart line minus strap line, measured | +0.0443 [+0.0430, +0.0457] | +0.0312 [+0.0293, +0.0331] | +0.0449 [+0.0420, +0.0476] | +0.0651 [+0.0617, +0.0685] | +0.0350 [+0.0300, +0.0400] | +0.0528 [+0.0497, +0.0561] |
| W minus M, measured | −0.1305 [−0.1334, −0.1274] | −0.1021 [−0.1061, −0.0981] | −0.1690 [−0.1752, −0.1631] | −0.2035 [−0.2104, −0.1964] | −0.0655 [−0.0750, −0.0563] | −0.1122 [−0.1198, −0.1044] |

Measured epochs minus all epochs, pooled point figures: M +0.0403, heart line +0.0313, strap line +0.0358,
W +0.0186.

## Recall of each class, pooled

| Arm | Wake | Light | Deep | REM |
|---|---|---|---|---|
| M scored alone | 0.703 | 0.832 | 0.451 | 0.542 |
| heart line | 0.640 | 0.836 | 0.539 | 0.551 |
| strap line | 0.577 | 0.791 | 0.606 | 0.552 |
| W by itself | 0.529 | 0.762 | 0.613 | 0.523 |
| M scored alone, measured | 0.767 | 0.828 | 0.456 | 0.586 |
| heart line, measured | 0.683 | 0.832 | 0.544 | 0.581 |
| strap line, measured | 0.608 | 0.790 | 0.615 | 0.601 |
| W by itself, measured | 0.546 | 0.761 | 0.619 | 0.541 |

## Against what I expected

- **The waveform member adds: wrong.** I expected the heart line above M on the pool by 0.005 to 0.02. It
  is 0.0166 below, with the interval wholly below zero. It is not above M in any cohort; in two cohorts the
  interval reaches zero (SHHS visit 1 and CFS), in three it lies below.
- **Not on every cohort: right, and more than I said.** I expected at least one cohort where the heart line
  is not above M; it is all five. I expected W by itself 0.05 or more below M; it is 0.1087 below.
- **The strap line: lower than expected.** It is 0.0488 below the heart line; I expected 0.01 to 0.04.
- **Level: wrong.** The pooled heart line is 0.5417; I expected 0.55 to 0.58.
- **The measured epochs: half right.** Each line is higher on the measured epochs, by 0.019 to 0.040, as
  expected. The heart line minus M is −0.0166 on all epochs and −0.0256 on the measured ones, so W costs
  less where it is the only member with a signal of the epoch, as expected; but it adds nowhere.
- **The counts: right.** MrOS holds 1,703 of the 2,207 nights with over half of the epochs unmeasured.

## What follows, as stated before the read

- The heart line is below M on the pool with the interval wholly below zero. The ECG paper will say that
  the waveform member did not carry to these cohorts and that a user of such recordings is better served by
  M. I change no weight and no line.
- Two cohorts have the heart line 0.02 or more below M: MESA (−0.0245) and MrOS (−0.0363). Before any text
  of the paper changes I look at the lead of these two cohorts without labels (rate, amplitude, share of
  flat signal) and report what I find.
- No cohort has more than half of its scored epochs without a mean beat interval; MrOS has 47.5 %. The
  paper gives the counts of the table above with the figures.
- Both figures of an arm go into the paper, the heart model card and the README; the main figure is the
  one on all scored epochs.

## Limits

The limits of the label-free checks named in the pre-statement stand: the time alignment was tested on a
sample of 40 nights a cohort, not on each night; in CFS the lead of the waveform member is not proven to be
the lead of the feature tables; a posterior is tied to its night by file name and epoch count only. The
measured epochs are chosen by the table's rule (a mean beat interval when half or more of the 60 s window
gave beats), which is not a count of flat leads.

The scoring session read the labels of these cohorts once for this text. They are not read again for these
lines.
