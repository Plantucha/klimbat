# Result: a published heart-rate stager and the released heart models on the same unseen nights

Written 14 December 2026, 03:12 (UTC), after the read. Author: Michal Planicka.

The read was stated in `2026-12-13-published-heart-stager-same-nights.md`. Its time stamps (DigiCert and
Sectigo, 13 December 2026, 18:05:50 UTC) cover the text, and they are older than the read, which ran on
14 December 2026 at 02:39 UTC. The scoring session, which builds no model, ran it once. Only pooled and
per-cohort figures left the session. One push carries this result and the text together.

No released model and no classifier of the published stager was fitted on any night of these cohorts.

**By the rule of the text, the strap line is not worse than the published stager and it is better: on the
pool of 12,429 nights its kappa on three classes is 0.0244 higher (0.0189 to 0.0297). The heart line, which
reads a second sensor, is 0.0810 higher (0.0756 to 0.0862).**

**Two limits stand beside these sentences, and they are as large as the result.**

1. **The check of the stager did not hold (figure 5).** On its authors' test nights the stager reached kappa
   0.5462 and accuracy 0.7271 in my run. Its documentation prints 0.70 and 0.83. The text set a floor of
   0.60 for this check. So my feeding of the stager may differ from its authors', and every figure of the
   stager below (arms D and D0) may be lower than what its authors would get on the same nights. The rule
   was still read, as the text says. Its two sentences are true of the stager as I fed it.
2. **The pool hides opposite results.** In two cohorts both released lines are far above the stager (by 0.20
   to 0.29). In SHHS visit 2 the strap line is 0.0242 below it and the heart line 0.0172 above it. In MrOS
   the stager is better than both: the strap line is 0.1441 below it, the heart line 0.0597. Without MrOS
   the pooled difference of the strap line is +0.1286 (figure 8).

I do not claim that the released lines are better than this stager in general. The supported statement is:
on these four cohorts, with the stager fed from the ECG by its own beat detector, neither side is ahead in
every cohort, and the pooled difference is small and in favour of the released lines.

Short names below: SHHS the Sleep Heart Health Study (`shhs` visit 1, `shhs2` visit 2), MrOS the
Osteoporotic Fractures in Men Study (`mros`), CFS the Cleveland Family Study (`cfs`). Arms: A the heart
line, B the strap line, D the published stager with start time, age and sex, D0 the same with no age and no
sex.

## The checks

- The stamps of the text agreed with its hash (`stamp.py verify`: all checks hold), and the hash agreed with
  `TEXTS.sha256`.
- **The stager as pinned.** After the run, version 1.0.0, the installed wheel and the classifier file
  `wrn-gru-mesa` again equalled the hashes of the text.
- **Same lead.** The run read the ECG lead by the table and the column reader of the waveform tool of the
  read of 7 December (the first label that matches, in the order of the header).
- **Open nights first, and an outside review.** The code ran on open public nights before the cohorts. An
  outside reviewer read the run code and the scorer. The first pass of the scorer failed on two points:
  figure 5 did not obey the 5 % rule of the text, and the test list was not pinned. Both were repaired
  before any score existed, and the second pass held with no high and no medium finding.
- **The posterior folders** of arms A and B agreed with the hashes of the text of 7 December, and the folder
  of arms D and D0 (12,429 files) agreed with the hash that I handed over.
- **Time alignment, with no label.** On 40 sampled nights a cohort, the mean beat interval of each epoch by
  the stager's detector was compared with the feature tables at shifts of whole epochs. The peak was at
  shift 0 in every cohort (judged nights: SHHS visit 1 37, SHHS visit 2 36, CFS 34, MrOS 30).
- **The test list** is derived from the split file of the stager's repository at tag v1.0.0
  (`examples/classifiers/splits.json`, SHA-256 `6c57259a73ba2a95…`): 1,000 nights, 500 of each visit of
  SHHS. Of these, 929 are in the night set.
- No scored epoch lay past the end of a posterior.

## Method as run

```
a0aa543aea4909e0817b66c75f00ff27514fca9face21aa4bd19bd8a1101340a  cmpd.py      arms D and D0, no label
fddac45fc2f70a692c93a9b911e9c353e45c0eccd582f082ee1722925dd9026b  cmpal.py     the alignment check, no label
372b44b30087f44d624691aeb16c9c199b2e393ba2610c2224f8bcb766cfd544  cmpscore.py  the figures and the rule
7f5f37533edcfc60842e944fb2e5c708d109d0c354707d66ddaab53f09e32c84  cmpload.py   labels and posteriors (scoring session)
```

- **Arms D and D0.** For each night: the ECG lead from the start of the recording, the stager's own
  `detect_heartbeats`, then its `stage` with the classifier `wrn-gru-mesa` and default settings, once with
  the start time of the header, age and sex, and once with the start time only. Nothing was tuned.
- **Nights.** The four cohorts hold 12,436 nights with a waveform posterior and an ECG. The stager did not
  stage 7 of them: on 6 nights of SHHS visit 1 it raised an error, and on 1 night of SHHS visit 2 its
  detector found under 100 beats. 12,429 nights are in the night set. No cohort is near the 5 % rule, so all
  four are kept.
- **Epochs.** The stager gave no stage on 0.16 % to 0.98 % of the scored epochs of a cohort (table below).
  Every arm is scored on the other epochs only.
- **Age and sex.** 1,026 of the 12,429 nights have no age or no sex in the harmonized tables. Arms D and D0
  are equal there by construction.
- **Persons.** 9,114 persons in three studies. Intervals: 2,000 draws of persons inside each study, seed 1,
  central 95 %.

**One deviation, in time only.** During the run of arms D and D0 the reads from the storage server stopped
for about two hours (a fault of the network file system on the computing host). The four parts of the run
stood still in a read. After the repair each part was started once more with the same command line; a
restarted part skips a night that already has its file. Before the restart I checked that no half-written
file existed and that the tool and the table equalled their hashes. No setting changed.

**One narrowing by the review.** Figure 5 uses the test nights of kept cohorts only, by the 5 % rule. All
four cohorts were kept, so this changed no figure.

## The printed output, as it fell

```
nights given, and nights that an arm did not stage (no posterior for A and B; no stage file or no stage at all for D and D0):
  shhs: given 5134; not staged: A 0, B 0, D 6, D0 6; in the night set 5128
  shhs2: given 2651; not staged: A 0, B 0, D 1, D0 1; in the night set 2650
  mros: given 3921; not staged: A 0, B 0, D 0, D0 0; in the night set 3921
  cfs: given 730; not staged: A 0, B 0, D 0, D0 0; in the night set 730
  shhs: arm D did not stage 6 of 5134 nights with an ECG (0.12 %)
  shhs2: arm D did not stage 1 of 2651 nights with an ECG (0.04 %)
  mros: arm D did not stage 0 of 3921 nights with an ECG (0.00 %)
  cfs: arm D did not stage 0 of 730 nights with an ECG (0.00 %)
  shhs: scored epochs 5173051, outside the epoch set (D or D0 gave no stage) 12566 (0.24 %); nights of the set with no epoch in it 0
  shhs2: scored epochs 3191309, outside the epoch set (D or D0 gave no stage) 9609 (0.30 %); nights of the set with no epoch in it 0
  mros: scored epochs 5399813, outside the epoch set (D or D0 gave no stage) 52783 (0.98 %); nights of the set with no epoch in it 0
  cfs: scored epochs 866204, outside the epoch set (D or D0 gave no stage) 1349 (0.16 %); nights of the set with no epoch in it 0
persons 9114 in 3 studies; draw: persons inside each study, 2000 draws, seed 1, central 95 %
FIGURE 1. kappa on three classes (wake, non-REM, REM), nights | A heart line | B strap line | D stager | D0 stager without age and sex
  pooled, kept cohorts | 12429 | 0.5867 (0.5831 .. 0.5904) | 0.5302 (0.5264 .. 0.5340) | 0.5058 (0.5013 .. 0.5104) | 0.5079 (0.5034 .. 0.5124)
  shhs | 5128 | 0.6667 (0.6627 .. 0.6709) | 0.6346 (0.6300 .. 0.6393) | 0.4345 (0.4280 .. 0.4414) | 0.4387 (0.4322 .. 0.4454)
  shhs2 | 2650 | 0.5906 (0.5840 .. 0.5971) | 0.5492 (0.5419 .. 0.5562) | 0.5734 (0.5641 .. 0.5821) | 0.5707 (0.5618 .. 0.5791)
  mros | 3921 | 0.4833 (0.4767 .. 0.4902) | 0.3989 (0.3925 .. 0.4054) | 0.5431 (0.5360 .. 0.5503) | 0.5449 (0.5377 .. 0.5521)
  cfs | 730 | 0.7556 (0.7447 .. 0.7661) | 0.7099 (0.6966 .. 0.7228) | 0.4607 (0.4415 .. 0.4799) | 0.4763 (0.4586 .. 0.4935)
FIGURE 2. paired differences | B minus D | A minus D (A reads a second sensor) | D minus D0
  pooled, kept cohorts | +0.0244 (+0.0189 .. +0.0297) | +0.0810 (+0.0756 .. +0.0862) | -0.0021 (-0.0035 .. -0.0007)
  shhs | +0.2001 (+0.1928 .. +0.2070) | +0.2323 (+0.2249 .. +0.2391) | -0.0042 (-0.0064 .. -0.0020)
  shhs2 | -0.0242 (-0.0342 .. -0.0141) | +0.0172 (+0.0073 .. +0.0267) | +0.0027 (+0.0004 .. +0.0050)
  mros | -0.1441 (-0.1531 .. -0.1354) | -0.0597 (-0.0686 .. -0.0509) | -0.0018 (-0.0034 .. -0.0002)
  cfs | +0.2492 (+0.2305 .. +0.2676) | +0.2949 (+0.2766 .. +0.3123) | -0.0157 (-0.0262 .. -0.0053)
  nights of the set without age or without sex (D and D0 are equal there by construction): 1026 of 12429
FIGURE 3. by night, kept cohorts: median of B minus D +0.0439; B higher on 7019 of 12420 nights; nights with no kappa for one of the two (one class only, or no epoch) 9
FIGURE 4. recall / precision, pooled over the kept cohorts | wake | non-REM | REM
  A | 0.604 / 0.946 | 0.959 / 0.699 | 0.511 / 0.819
  B | 0.533 / 0.946 | 0.955 / 0.672 | 0.495 / 0.753
  D | 0.867 / 0.640 | 0.662 / 0.798 | 0.400 / 0.702
  D0 | 0.862 / 0.644 | 0.668 / 0.796 | 0.402 / 0.691
FIGURE 5. arm D on the nights of the published test list that are in the night set, kept cohorts only (cohorts of these nights: shhs, shhs2; list nights of the set in a cohort apart, not used: 0): 929 nights, kappa 0.5462, accuracy 0.7271 (the documentation prints 0.70 and 0.83 for the list)
  UNDER 0.6: the feeding of the stager may differ from its authors'; this stands beside every figure of D; the rule is still read
FIGURE 6. by band of the apnoea-hypopnoea index; a cell under 30 nights shows its count and no kappa. nights | A | B | D | D0 | B minus D
  nights of the set without an index (in no band): shhs 0, shhs2 0, mros 0, cfs 0
  pooled, kept cohorts | under 5 | 3299 | 0.6333 (0.6262 .. 0.6406) | 0.5842 (0.5762 .. 0.5920) | 0.5102 (0.5010 .. 0.5192) | 0.5165 (0.5076 .. 0.5254) | +0.0740 (+0.0627 .. +0.0856)
  pooled, kept cohorts | 5 to under 15 | 4285 | 0.5931 (0.5865 .. 0.5995) | 0.5365 (0.5298 .. 0.5432) | 0.5198 (0.5124 .. 0.5272) | 0.5223 (0.5149 .. 0.5294) | +0.0168 (+0.0067 .. +0.0267)
  pooled, kept cohorts | 15 to under 30 | 2874 | 0.5634 (0.5554 .. 0.5711) | 0.5065 (0.4983 .. 0.5149) | 0.5075 (0.4985 .. 0.5163) | 0.5079 (0.4992 .. 0.5167) | -0.0010 (-0.0131 .. +0.0109)
  pooled, kept cohorts | 30 and over | 1971 | 0.5326 (0.5220 .. 0.5429) | 0.4660 (0.4554 .. 0.4762) | 0.4635 (0.4531 .. 0.4744) | 0.4604 (0.4498 .. 0.4712) | +0.0025 (-0.0122 .. +0.0176)
  shhs | under 5 | 1574 | 0.6860 (0.6789 .. 0.6930) | 0.6608 (0.6531 .. 0.6681) | 0.4485 (0.4358 .. 0.4615) | 0.4568 (0.4447 .. 0.4690) | +0.2124 (+0.1986 .. +0.2251)
  shhs | 5 to under 15 | 1798 | 0.6706 (0.6635 .. 0.6779) | 0.6402 (0.6324 .. 0.6477) | 0.4369 (0.4256 .. 0.4481) | 0.4406 (0.4293 .. 0.4518) | +0.2033 (+0.1909 .. +0.2155)
  shhs | 15 to under 30 | 1079 | 0.6571 (0.6476 .. 0.6655) | 0.6186 (0.6081 .. 0.6284) | 0.4300 (0.4149 .. 0.4446) | 0.4326 (0.4178 .. 0.4470) | +0.1886 (+0.1737 .. +0.2038)
  shhs | 30 and over | 677 | 0.6261 (0.6130 .. 0.6388) | 0.5835 (0.5700 .. 0.5969) | 0.3993 (0.3816 .. 0.4177) | 0.3978 (0.3805 .. 0.4161) | +0.1841 (+0.1636 .. +0.2049)
  shhs2 | under 5 | 628 | 0.6069 (0.5935 .. 0.6202) | 0.5740 (0.5603 .. 0.5885) | 0.5947 (0.5768 .. 0.6118) | 0.5950 (0.5775 .. 0.6122) | -0.0207 (-0.0411 .. -0.0007)
  shhs2 | 5 to under 15 | 960 | 0.6041 (0.5934 .. 0.6142) | 0.5618 (0.5503 .. 0.5735) | 0.5858 (0.5719 .. 0.5994) | 0.5824 (0.5685 .. 0.5962) | -0.0240 (-0.0407 .. -0.0069)
  shhs2 | 15 to under 30 | 637 | 0.5841 (0.5713 .. 0.5965) | 0.5413 (0.5271 .. 0.5552) | 0.5753 (0.5576 .. 0.5916) | 0.5719 (0.5540 .. 0.5887) | -0.0340 (-0.0533 .. -0.0152)
  shhs2 | 30 and over | 425 | 0.5445 (0.5271 .. 0.5604) | 0.4948 (0.4765 .. 0.5126) | 0.5078 (0.4852 .. 0.5294) | 0.5032 (0.4795 .. 0.5238) | -0.0130 (-0.0401 .. +0.0143)
  mros | under 5 | 714 | 0.4997 (0.4845 .. 0.5155) | 0.4062 (0.3921 .. 0.4215) | 0.5663 (0.5496 .. 0.5828) | 0.5719 (0.5559 .. 0.5883) | -0.1601 (-0.1817 .. -0.1390)
  mros | 5 to under 15 | 1369 | 0.4985 (0.4862 .. 0.5102) | 0.4133 (0.4017 .. 0.4245) | 0.5642 (0.5519 .. 0.5763) | 0.5680 (0.5564 .. 0.5797) | -0.1509 (-0.1673 .. -0.1352)
  mros | 15 to under 30 | 1064 | 0.4726 (0.4600 .. 0.4855) | 0.3981 (0.3863 .. 0.4106) | 0.5330 (0.5200 .. 0.5465) | 0.5332 (0.5203 .. 0.5461) | -0.1349 (-0.1519 .. -0.1173)
  mros | 30 and over | 774 | 0.4557 (0.4402 .. 0.4715) | 0.3677 (0.3537 .. 0.3818) | 0.4965 (0.4816 .. 0.5115) | 0.4933 (0.4782 .. 0.5082) | -0.1288 (-0.1481 .. -0.1093)
  cfs | under 5 | 383 | 0.7844 (0.7706 .. 0.7975) | 0.7393 (0.7218 .. 0.7559) | 0.4681 (0.4400 .. 0.4957) | 0.4814 (0.4559 .. 0.5064) | +0.2712 (+0.2439 .. +0.2978)
  cfs | 5 to under 15 | 158 | 0.7454 (0.7252 .. 0.7642) | 0.6934 (0.6676 .. 0.7184) | 0.4892 (0.4480 .. 0.5309) | 0.5160 (0.4768 .. 0.5533) | +0.2042 (+0.1657 .. +0.2440)
  cfs | 15 to under 30 | 94 | 0.7448 (0.7205 .. 0.7670) | 0.7016 (0.6733 .. 0.7267) | 0.4648 (0.4129 .. 0.5133) | 0.4853 (0.4372 .. 0.5315) | +0.2368 (+0.1867 .. +0.2895)
  cfs | 30 and over | 95 | 0.6637 (0.6193 .. 0.7040) | 0.6250 (0.5806 .. 0.6679) | 0.3710 (0.3221 .. 0.4193) | 0.3748 (0.3230 .. 0.4235) | +0.2540 (+0.2025 .. +0.3043)
FIGURE 7. kappa of "30 and over" minus kappa of "under 5" inside each cohort, mean over cohorts weighted by their nights in the two bands; cohorts used ['shhs', 'shhs2', 'mros', 'cfs'], left out (under 30 nights in one of the two bands) none
  B: -0.0701 (-0.0806 .. -0.0596)
  D: -0.0669 (-0.0803 .. -0.0534)
FIGURE 8. pooled B minus D without mros (8508 nights): +0.1286 (+0.1227 .. +0.1343)
THE RULE, read on the pooled difference of figure 2 (kept cohorts)
  B minus D +0.0244 (+0.0189 .. +0.0297): NOT WORSE: the strap line is not worse than the published stager; BETTER: the strap line is better
  A minus D +0.0810 (+0.0756 .. +0.0862): NOT WORSE: the heart line (it reads a second sensor) is not worse than the published stager; BETTER: the heart line (it reads a second sensor) is better
  NOTE for every figure of D above (figures 1, 2, 6, 7, 8 and the rule): figure 5 is under 0.6; the feeding of the stager may differ from its authors'
```

SHA-256 of the result file of the scoring session:
`2ecd19878031de86077f94df1fde0ee97112313a4974c46bcd57e5ce1202e23c`.

## What the figures say

- **The rule.** Both sentences hold for the strap line: not worse (lower end above −0.02) and better (lower
  end above 0). Both hold for the heart line, which reads a second sensor. The sentence "the published
  stager is better" does not hold on the pool. The note of figure 5 stands beside all of them.
- **By cohort the answer changes sign (figures 1 and 2).** The stager's kappa is 0.43 to 0.46 in SHHS
  visit 1 and CFS and 0.54 to 0.57 in SHHS visit 2 and MrOS. The released lines move the other way: 0.63 to
  0.76 in SHHS visit 1 and CFS, 0.55 to 0.59 in SHHS visit 2, 0.40 to 0.48 in MrOS. The pooled difference is
  a mean of large differences of both signs, weighted by the sizes of the cohorts. It is not a property of
  the two methods that a new cohort would show again.
- **MrOS.** The stager is better than both released lines there, by 0.14 against the strap line. The heart
  tables of MrOS lack a beat interval in 47.5 % of the epochs (ECG paper, Section 4.2). The stager's own
  detector reads the same lead and gave a stage on 99 % of the epochs. This suggests that in this cohort
  the released beat step loses information that the stager's detector keeps. The read does not prove it.
- **Two ways to be wrong (figure 4).** The released lines call sleep too often: they find 53 % to 60 % of
  the wake epochs, and 95 % of their wake calls are right. The stager finds 87 % of the wake epochs, and
  64 % of its wake calls are right. Both find REM poorly (recall 0.40 for the stager, 0.50 to 0.51 for the
  released lines).
- **Age and sex do not help the stager (figure 2).** With them its pooled kappa is 0.0021 lower (0.0007 to
  0.0035 lower). In CFS it is 0.0157 lower.
- **By night (figure 3).** The strap line is higher on 7,019 of 12,420 nights (56.5 %); the median
  difference is +0.0439.
- **Apnoea severity (figures 6 and 7).** Inside the cohorts both fall by the same amount from the band
  "under 5" to the band "30 and over": the strap line by 0.0701, the stager by 0.0669, and each interval
  holds the other's figure. On the pool the difference between them shrinks from +0.0740 in the lowest band
  to about zero in the two highest. That shrinking comes mostly from the mix of cohorts in the bands: inside
  each cohort the difference keeps its sign and nearly its size in every band.

## Against what I expected

| Expected in the text | Fell |
|---|---|
| B not worse than D on the pool | held |
| A above B | held (0.5867 against 0.5302) |
| D above D0 by a small amount, under 0.02 | not held: D is 0.0021 below D0 |
| D finds wake better than REM | held (recall 0.867 against 0.400) |
| Figure 5 at 0.60 to 0.72 | not held: 0.5462 |
| Both B and D fall with severity | held |

## What follows

- The table of figures 1, 2 and 4 goes into the heart paper and the README as it fell, with the two limits
  of the head of this text. No model and no released file changes.
- The model cards of the heart and strap lines get the bands of figure 6 on three classes.
- **I look at the feeding of the stager without labels,** as the text says for a figure 5 under 0.60: beat
  counts of its detector against the feature tables, start times, and the lead. What I find goes into a
  note beside this result. The annotated beat times of SHHS, which the stager's own reader takes by
  default, stay unopened by me: their files hold stages.
- The count of reads of these cohorts in the paper's ledger rises by one.

## What this does not show

- Not a ranking of the two methods. The check of the stager failed, and the cohorts disagree.
- Nothing on light against deep sleep: three classes are the stager's classes.
- Nothing on a clinic or on nights under breathing therapy.
- The stager was used as shipped, in one version, with one of its three classifiers, and with beats from the
  ECG, not from annotations. Its authors may get more from it than I did.
- Neither side is blind in the strict sense on these cohorts (see the text); neither side fitted on them.
