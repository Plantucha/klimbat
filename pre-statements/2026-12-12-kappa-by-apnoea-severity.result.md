# Result: kappa of the released lines by band of apnoea severity, five restricted cohorts

Written 13 December 2026, 01:30 (UTC), after the read. Author: Michal Planicka.

The read was stated in `2026-12-12-kappa-by-apnoea-severity.md`. Its time stamps (DigiCert and Sectigo,
12 December 2026, 12:33:02 UTC) cover the text, and they are older than the read, which ran on
13 December 2026 at 01:22 UTC. The scoring session, which builds no model, ran it once. Only pooled and
per-cohort figures left the session. One push carries this result and the text together.

No released model was fitted on any night of these cohorts.

**Every line agrees less with the human scorer as apnoea gets more severe.** Inside the cohorts, kappa on
nights with an index of 30 and over is 0.04 to 0.05 below kappa on nights under 5, for all four lines, and
every interval is wholly below zero.

## The checks

- The stamps of the text agreed with its hash, and the hash agreed with `TEXTS.sha256`.
- The hashes of the four folders of means agreed with the two earlier texts.
- Both check figures agreed: the oximeter line scored alone, pooled, 0.4811; the heart feature member M scored
  alone, pooled, 0.5584.
- The table of indices gave the counts of the text to the row: 3,912 / 5,172 / 3,555 / 2,542 by band and
  3,728 without an index.
- Every night of every line has a stored index. The 3,728 rows without one belong to no night of these reads.
- Nights: oximeter line 14,461; heart line 14,492; strap line 14,492; body line 14,453. These are the counts
  of the earlier reads. No night was left out for a shape or a label length that did not fit.
- Persons: 5,494 in the Sleep Heart Health Study (both visits), 2,902 in the Osteoporotic Fractures in Men
  Study, 2,056 in the Multi-Ethnic Study of Atherosclerosis, 730 in the Cleveland Family Study.

## Method as run

- Each line as released, each night scored alone. The oximeter and body lines are scored against the
  labels of the oximeter tables, the heart and strap lines against the labels of the heart tables, as in the
  earlier reads.
- Index: `nsrr_ahi_hp3u` of the harmonised file of each cohort and visit; `pooahi3` of the visit-2 dataset of
  the Osteoporotic Fractures in Men Study.
- Intervals: the central 95 % of 2,000 resamples of persons (seed 1), drawn inside each study, all nights of
  a person together, as in the earlier reads. The two visits of the Sleep Heart Health Study form one study.
- Figure 2 weights each cohort by its observed nights in the two bands; the same weights apply to every
  resample.

## Nights by band

SHHS is the Sleep Heart Health Study, MESA the Multi-Ethnic Study of Atherosclerosis, CFS the Cleveland Family
Study, MrOS the Osteoporotic Fractures in Men Study. Index in events an hour of sleep.

| Line | Cohort | under 5 | 5 to under 15 | 15 to under 30 | 30 and over |
|---|---|---|---|---|---|
| oximeter | SHHS visit 1 | 1,578 | 1,799 | 1,080 | 679 |
| oximeter | SHHS visit 2 | 628 | 960 | 637 | 425 |
| oximeter | MESA | 406 | 639 | 511 | 473 |
| oximeter | CFS | 383 | 158 | 94 | 95 |
| oximeter | MrOS | 713 | 1,366 | 1,065 | 772 |
| heart and strap | SHHS visit 1 | 1,577 | 1,799 | 1,079 | 679 |
| heart and strap | SHHS visit 2 | 629 | 960 | 637 | 425 |
| heart and strap | MESA | 414 | 643 | 518 | 481 |
| heart and strap | CFS | 383 | 158 | 94 | 95 |
| heart and strap | MrOS | 714 | 1,369 | 1,064 | 774 |
| body | SHHS visit 1 | 1,577 | 1,799 | 1,079 | 679 |
| body | SHHS visit 2 | 628 | 960 | 637 | 425 |
| body | MESA | 406 | 639 | 511 | 473 |
| body | CFS | 383 | 158 | 94 | 95 |
| body | MrOS | 713 | 1,364 | 1,063 | 770 |

## Figure 1: kappa by band, five cohorts pooled

Cohen's kappa on four classes, with the central 95 % over 2,000 person resamples, and the nights.

| Line | under 5 | 5 to under 15 | 15 to under 30 | 30 and over |
|---|---|---|---|---|
| oximeter | 0.5161 [0.5107, 0.5218] n=3,708 | 0.4849 [0.4798, 0.4896] n=4,922 | 0.4619 [0.4560, 0.4678] n=3,387 | 0.4442 [0.4370, 0.4516] n=2,444 |
| heart | 0.5760 [0.5702, 0.5818] n=3,717 | 0.5447 [0.5391, 0.5498] n=4,929 | 0.5239 [0.5176, 0.5298] n=3,392 | 0.5057 [0.4976, 0.5137] n=2,454 |
| strap | 0.5333 [0.5272, 0.5396] n=3,717 | 0.4975 [0.4918, 0.5028] n=4,929 | 0.4740 [0.4676, 0.4798] n=3,392 | 0.4463 [0.4384, 0.4543] n=2,454 |
| body | 0.5931 [0.5878, 0.5986] n=3,707 | 0.5625 [0.5572, 0.5672] n=4,920 | 0.5378 [0.5316, 0.5441] n=3,384 | 0.5209 [0.5134, 0.5286] n=2,442 |

Kappa falls band by band for every line. This figure mixes severity with cohort.

## Figure 2: the difference inside cohorts (the answer)

Kappa of the band "30 and over" minus kappa of the band "under 5", for each cohort, and the mean weighted by
the nights of the cohort in the two bands. No cohort had under 30 nights in either band, so none was left out.

| Line | Weighted mean | SHHS visit 1 | SHHS visit 2 | MESA | CFS | MrOS |
|---|---|---|---|---|---|---|
| oximeter | **−0.0444 [−0.0537, −0.0357]** | −0.0471 [−0.0612, −0.0342] | −0.0524 [−0.0708, −0.0334] | −0.0362 [−0.0573, −0.0154] | −0.0928 [−0.1349, −0.0523] | −0.0239 [−0.0423, −0.0055] |
| heart | **−0.0425 [−0.0517, −0.0333]** | −0.0438 [−0.0577, −0.0307] | −0.0520 [−0.0700, −0.0340] | −0.0523 [−0.0779, −0.0256] | −0.0711 [−0.1124, −0.0329] | −0.0187 [−0.0381, +0.0012] |
| strap | **−0.0527 [−0.0617, −0.0434]** | −0.0582 [−0.0727, −0.0441] | −0.0636 [−0.0831, −0.0445] | −0.0665 [−0.0915, −0.0402] | −0.0734 [−0.1171, −0.0312] | −0.0218 [−0.0392, −0.0035] |
| body | **−0.0472 [−0.0563, −0.0388]** | −0.0509 [−0.0641, −0.0385] | −0.0564 [−0.0735, −0.0390] | −0.0485 [−0.0692, −0.0283] | −0.0728 [−0.1122, −0.0384] | −0.0261 [−0.0469, −0.0061] |

Weights (nights in the two bands): oximeter 2,257 / 1,053 / 879 / 478 / 1,485; heart and strap 2,256 / 1,054
/ 895 / 478 / 1,488; body 2,256 / 1,053 / 879 / 478 / 1,483.

## Figure 3: heart and strap without MrOS

| Line | Weighted mean, four cohorts |
|---|---|
| heart | −0.0500 [−0.0609, −0.0402] |
| strap | −0.0625 [−0.0738, −0.0522] |

## Against the expectations of the text

- Heart, strap and body lines, expected −0.03 to −0.10 with the interval wholly below zero: met
  (−0.0425, −0.0527, −0.0472).
- Oximeter line, expected −0.02 to −0.08: met (−0.0444), with the interval wholly below zero.
- Figure 3 smaller in size than figure 2: **not met.** Without MrOS the difference is larger in size for both
  lines. MrOS shows the smallest difference of the five cohorts for every line; for the heart line its
  interval holds zero. The text expected the missing beat intervals of the MrOS heart tables to enlarge the
  difference; the read shows the reverse. This read does not say why.

## What the outcome means, by the rules of the text

- **Strap line, −0.0527, interval wholly below zero:** a limit. The model card and the README state it with the
  four figures of figure 1: expect clearly lower agreement on severe apnoea.
- **Oximeter line (−0.0444), heart line (−0.0425), body line (−0.0472), intervals wholly below zero, figures
  between −0.05 and zero:** the cards state the figures and call the loss small.
- The four papers get one sentence each with the figure of their line in the next version. No model and no
  released file changes.

The limits of the text stand: the cohorts were recorded without breathing therapy; the severe band is also
older and heavier and holds more men; the index and the stages come from one scoring of one night.
