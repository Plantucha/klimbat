# Result: kappa of the released lines by sex and by age, five restricted cohorts

Written 13 December 2026, 01:35 (UTC), after the read. Author: Michal Planicka.

The read was stated in `2026-12-13-kappa-by-sex-and-age.md`. Its time stamps (DigiCert and Sectigo,
13 December 2026, 00:40:05 UTC) cover the text, and they are older than the read, which ran on
13 December 2026 at 01:25 UTC, in the same session as the read on apnoea severity. The scoring session, which
builds no model, ran it once. Only pooled and per-cohort figures left the session. One push carries this
result and the text together.

No released model was fitted on any night of these cohorts.

**Inside the cohorts, every line agrees better with the human scorer on the nights of women than of men, and
on nights under 65 than at 65 and over.** Every interval of figures 2 and 3 is wholly on one side of zero.

## The checks

- The stamps of the text agreed with its hash, and the hash agreed with `TEXTS.sha256`.
- The hashes of the four folders of means agreed with the two earlier texts.
- Both check figures agreed: the oximeter line scored alone, pooled, 0.4811; the heart feature member M scored
  alone, pooled, 0.5584.
- Nights: oximeter line 14,461; heart line 14,492; strap line 14,492; body line 14,453, the nights of the
  earlier reads. No night was left out for a shape or a label length that did not fit.
- Every night has a row in the dataset of its cohort with a stored sex and a stored age.
- 118 nights, all in the Cleveland Family Study, are of a person under 18. They are in no group, for every line,
  and nothing was read on them.
- Persons: 5,494 in the Sleep Heart Health Study (both visits), 2,902 in the Osteoporotic Fractures in Men
  Study, 2,056 in the Multi-Ethnic Study of Atherosclerosis, 730 in the Cleveland Family Study.

## Method as run

- Each line as released, each night scored alone, against the same labels as in the earlier reads.
- Sex and age: `nsrr_sex` and `nsrr_age` of the harmonised file of each cohort and visit. An age given as
  "over 89" (`nsrr_age_gt89`) counts as 75 and over. The visit 2 of the Osteoporotic Fractures in Men Study has
  no harmonised file; its variables are `gender` (code 2, male; the cohort enrolled men only) and `vs2age1`,
  the age at the sleep visit.
- Intervals: the central 95 % of 2,000 resamples of persons (seed 1), drawn inside each study, all nights of
  a person together, as in the earlier reads. The two visits of the Sleep Heart Health Study form one study.
- Figures 2 and 3 weight each cohort by its observed nights in the two groups; the same weights apply to every
  resample.

## Nights by group

SHHS is the Sleep Heart Health Study, MESA the Multi-Ethnic Study of Atherosclerosis, CFS the Cleveland Family
Study, MrOS the Osteoporotic Fractures in Men Study.

| Line | Cohort | women | men | 18 to under 50 | 50 to under 65 | 65 to under 75 | 75 and over |
|---|---|---|---|---|---|---|---|
| oximeter | SHHS visit 1 | 2,696 | 2,440 | 720 | 2,001 | 1,371 | 1,044 |
| oximeter | SHHS visit 2 | 1,424 | 1,226 | 125 | 953 | 801 | 771 |
| oximeter | MESA | 1,093 | 936 | 0 | 749 | 634 | 646 |
| oximeter | CFS | 337 | 275 | 355 | 163 | 61 | 33 |
| oximeter | MrOS | 0 | 3,916 | 0 | 0 | 1,256 | 2,660 |
| heart and strap | SHHS visit 1 | 2,695 | 2,439 | 720 | 2,001 | 1,370 | 1,043 |
| heart and strap | SHHS visit 2 | 1,425 | 1,226 | 125 | 953 | 801 | 772 |
| heart and strap | MESA | 1,102 | 954 | 0 | 759 | 644 | 653 |
| heart and strap | CFS | 337 | 275 | 355 | 163 | 61 | 33 |
| heart and strap | MrOS | 0 | 3,921 | 0 | 0 | 1,254 | 2,667 |
| body | SHHS visit 1 | 2,695 | 2,439 | 720 | 2,001 | 1,370 | 1,043 |
| body | SHHS visit 2 | 1,424 | 1,226 | 125 | 953 | 801 | 771 |
| body | MESA | 1,093 | 936 | 0 | 749 | 634 | 646 |
| body | CFS | 337 | 275 | 355 | 163 | 61 | 33 |
| body | MrOS | 0 | 3,910 | 0 | 0 | 1,254 | 2,656 |

## Figure 1: kappa by group, five cohorts pooled

Cohen's kappa on four classes, with the central 95 % over 2,000 person resamples, and the nights. This figure
mixes sex and age with cohort.

| Line | women | men | 18 to under 50 | 50 to under 65 | 65 to under 75 | 75 and over |
|---|---|---|---|---|---|---|
| oximeter | 0.5249 [0.5206, 0.5287] n=5,550 | 0.4512 [0.4472, 0.4551] n=8,793 | 0.5945 [0.5861, 0.6023] n=1,200 | 0.5275 [0.5227, 0.5323] n=3,866 | 0.4892 [0.4844, 0.4938] n=4,123 | 0.4141 [0.4092, 0.4191] n=5,154 |
| heart | 0.5922 [0.5880, 0.5961] n=5,559 | 0.5086 [0.5043, 0.5125] n=8,815 | 0.6450 [0.6369, 0.6528] n=1,200 | 0.5996 [0.5947, 0.6043] n=3,876 | 0.5544 [0.5493, 0.5592] n=4,130 | 0.4667 [0.4610, 0.4719] n=5,168 |
| strap | 0.5609 [0.5564, 0.5651] n=5,559 | 0.4492 [0.4451, 0.4532] n=8,815 | 0.6147 [0.6058, 0.6233] n=1,200 | 0.5689 [0.5635, 0.5738] n=3,876 | 0.4909 [0.4854, 0.4961] n=4,130 | 0.4126 [0.4072, 0.4178] n=5,168 |
| body | 0.5983 [0.5946, 0.6021] n=5,549 | 0.5307 [0.5267, 0.5346] n=8,786 | 0.6580 [0.6502, 0.6656] n=1,200 | 0.5979 [0.5934, 0.6025] n=3,866 | 0.5757 [0.5711, 0.5803] n=4,120 | 0.4908 [0.4855, 0.4961] n=5,149 |

## Figure 2: sex, inside cohorts (an answer)

Kappa of the women minus kappa of the men, for each cohort, and the mean weighted by the nights of the cohort in
the two groups. MrOS enrolled men only and is left out by the rule of 30 nights, as the text said.

| Line | Weighted mean | SHHS visit 1 | SHHS visit 2 | MESA | CFS |
|---|---|---|---|---|---|
| oximeter | **+0.0529 [+0.0466, +0.0589]** | +0.0448 [+0.0366, +0.0528] | +0.0597 [+0.0487, +0.0703] | +0.0659 [+0.0520, +0.0794] | +0.0482 [+0.0209, +0.0762] |
| heart | **+0.0315 [+0.0250, +0.0376]** | +0.0156 [+0.0077, +0.0233] | +0.0530 [+0.0422, +0.0639] | +0.0485 [+0.0321, +0.0654] | +0.0136 [−0.0095, +0.0348] |
| strap | **+0.0492 [+0.0423, +0.0556]** | +0.0313 [+0.0233, +0.0391] | +0.0861 [+0.0743, +0.0978] | +0.0552 [+0.0383, +0.0717] | +0.0199 [−0.0071, +0.0467] |
| body | **+0.0396 [+0.0338, +0.0455]** | +0.0244 [+0.0167, +0.0319] | +0.0580 [+0.0474, +0.0690] | +0.0560 [+0.0420, +0.0699] | +0.0320 [+0.0113, +0.0536] |

Weights: oximeter 5,136 / 2,650 / 2,029 / 612; heart and strap 5,134 / 2,651 / 2,056 / 612; body 5,134 / 2,650 /
2,029 / 612.

## Figure 3: age, inside cohorts (an answer)

Kappa of the nights at 65 and over minus kappa of the nights from 18 to under 65. MrOS holds no night under 65 and
is left out by the rule of 30 nights; the text did not foresee this.

| Line | Weighted mean | SHHS visit 1 | SHHS visit 2 | MESA | CFS |
|---|---|---|---|---|---|
| oximeter | **−0.0667 [−0.0726, −0.0609]** | −0.0689 [−0.0766, −0.0616] | −0.0598 [−0.0710, −0.0488] | −0.0451 [−0.0594, −0.0307] | −0.1501 [−0.1918, −0.1091] |
| heart | **−0.0519 [−0.0578, −0.0459]** | −0.0591 [−0.0666, −0.0517] | −0.0417 [−0.0528, −0.0304] | −0.0372 [−0.0536, −0.0201] | −0.0846 [−0.1225, −0.0487] |
| strap | **−0.0679 [−0.0742, −0.0612]** | −0.0756 [−0.0836, −0.0679] | −0.0566 [−0.0684, −0.0441] | −0.0526 [−0.0685, −0.0356] | −0.1029 [−0.1444, −0.0631] |
| body | **−0.0468 [−0.0527, −0.0413]** | −0.0567 [−0.0640, −0.0497] | −0.0317 [−0.0426, −0.0209] | −0.0225 [−0.0363, −0.0083] | −0.1096 [−0.1478, −0.0739] |

The weights are those of figure 2.

## Against the expectations of the text

- Sex, expected a small difference inside ±0.03, sign not predicted: **not met** for any line. The women's
  nights agree better on every line, from +0.0315 (heart) to +0.0529 (oximeter).
- Age, heart, strap and body lines, expected −0.02 to −0.07 with the interval wholly below zero: met (−0.0519,
  −0.0679, −0.0468).
- Age, oximeter line, expected −0.01 to −0.06: **not met**; the figure is −0.0667, larger in size.

## What the outcome means, by the rules of the text

- **A limit (interval wholly on one side of zero, figure 0.05 or more in size):** the oximeter line by sex
  (+0.0529); the oximeter (−0.0667), heart (−0.0519) and strap (−0.0679) lines by age. The model card of each
  and the README state it with the figures of figure 1: expect clearly lower agreement on the nights of men
  (oximeter line) and at 65 and over (oximeter, heart and strap lines).
- **Small (interval wholly on one side of zero, figure under 0.05 in size):** the heart (+0.0315), strap
  (+0.0492) and body (+0.0396) lines by sex; the body line by age (−0.0468). The cards state the figures and
  call the difference small.
- The papers of the four lines get one sentence each with the figure of their line in the next version. No
  model and no released file changes.

The limits of the text stand: a difference between groups is not an effect of sex or of age; inside a cohort
the older group and the men have more apnoea (see the result on apnoea severity); the stages come from one
scoring of one night.
