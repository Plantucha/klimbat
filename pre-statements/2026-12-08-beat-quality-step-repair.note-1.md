# Note 1 to the pre-statement "a repaired beat quality step for the heart and strap feature members"

Written 9 December 2026, 13:46 (UTC), before the read. Author: Michal Planicka. This note adds to
[`2026-12-08-beat-quality-step-repair.md`](2026-12-08-beat-quality-step-repair.md); that text is unchanged.

The pre-statement promised figures without labels before the one read with labels. They are below. No
stage of these nights was opened for them, and no figure of the read exists yet.

## What was built

The heart feature table of every night was built again with the repaired step: 14,492 nights of the five
cohorts and 994 nights of the clinic set, 15,486 tables. Twelve nights of the Osteoporotic Fractures in Men
Study (MrOS) have no table with either step and are not in the count.

Before any table was built, my builder had to give the tables of the released step byte for byte. On 20
nights of each of the six sets, drawn by a hash of the name, all 120 tables were equal. So a difference
below comes from the step and not from the builder.

## Epochs with a mean beat interval

The share of 30 s epochs of a night that have a mean beat interval over 60 s, for each step. "Up" and
"down" count the nights whose share rose or fell.

| Set | Nights | Epochs | Median night, released | Median night, repaired | All epochs, released | All epochs, repaired | Up | Down |
|---|---|---|---|---|---|---|---|---|
| Sleep Heart Health Study, visit 1 | 5,134 | 5,178,795 | 0.977 | 0.977 | 0.944 | 0.945 | 701 | 809 |
| Sleep Heart Health Study, visit 2 | 2,651 | 3,192,620 | 0.870 | 0.871 | 0.762 | 0.762 | 521 | 461 |
| Multi-Ethnic Study of Atherosclerosis | 2,056 | 2,607,842 | 0.895 | 0.896 | 0.862 | 0.864 | 286 | 418 |
| Cleveland Family Study | 730 | 866,222 | 0.974 | 0.976 | 0.921 | 0.935 | 330 | 84 |
| MrOS | 3,921 | 5,400,525 | 0.646 | 0.855 | 0.525 | 0.687 | 2,672 | 147 |
| Clinic set | 994 | 919,246 | 0.973 | 0.987 | 0.955 | 0.978 | 663 | 18 |

- **MrOS gains much more than I wrote.** The median night goes from 0.646 to 0.855. The pre-statement gave
  0.785 for the released step, from 20 nights; over all nights it is 0.646. It also said that the limit in
  time gives back under a third of the lost epochs. With both parts of the repair together, the gain is
  larger than that. I did not separate the two parts in this count.
- **The position alone changes the count.** The clinic set is recorded at 200 Hz, where the limit is the
  released one. Its share still rises, on 663 of 994 nights. So the position error also moved the quality
  mark to the wrong beat, and a part of the gain in every set comes from that.
- The other four cohorts change by 0.002 or less on the median night.

## How far the features move

A table has 52 features of its own (I leave out the copies averaged over neighbouring epochs and the time
of night). Six use the height of the R wave: the two breathing features from the beat heights and their
coupling with the intervals, each over 150 s and 300 s. The other 46 use the intervals only.

Two figures for each feature. **The share of epochs that differ:** the two tables do not hold the same
number, or one holds none. **The size:** on each night, the median absolute difference over the epochs that
differ, divided by the distance between the quartiles of that feature on that night in the released table;
then the median over the nights that have such an epoch. The table gives the mean and the largest share
over the features of a group, and the median and the largest size.

| Set | Height: share, mean | Height: share, largest | Height: size, median | Height: size, largest | Interval: share, mean | Interval: share, largest | Interval: size, median | Interval: size, largest |
|---|---|---|---|---|---|---|---|---|
| Sleep Heart Health Study, visit 1 | 0.589 | 0.608 | 0.427 | 0.664 | 0.508 | 0.601 | 0.006 | 0.169 |
| Sleep Heart Health Study, visit 2 | 0.475 | 0.493 | 0.410 | 0.658 | 0.443 | 0.500 | 0.007 | 0.231 |
| Multi-Ethnic Study of Atherosclerosis | 0.510 | 0.531 | 0.396 | 0.660 | 0.462 | 0.548 | 0.005 | 0.134 |
| Cleveland Family Study | 0.704 | 0.712 | 0.495 | 0.693 | 0.682 | 0.720 | 0.021 | 0.237 |
| MrOS | 0.657 | 0.681 | 0.380 | 0.481 | 0.652 | 0.847 | 0.038 | 0.302 |
| Clinic set | 0.838 | 0.847 | 0.355 | 0.669 | 0.738 | 0.828 | 0.012 | 0.156 |

Six single features:

| Feature (share / size) | Sleep Heart Health Study, visit 1 | Sleep Heart Health Study, visit 2 | Multi-Ethnic Study of Atherosclerosis | Cleveland Family Study | MrOS | Clinic set |
|---|---|---|---|---|---|---|
| Mean interval, 60 s | 0.482 / 0.004 | 0.435 / 0.004 | 0.420 / 0.003 | 0.689 / 0.009 | 0.619 / 0.025 | 0.743 / 0.013 |
| Beat-to-beat change, 60 s | 0.528 / 0.005 | 0.467 / 0.006 | 0.478 / 0.004 | 0.704 / 0.013 | 0.646 / 0.033 | 0.775 / 0.013 |
| High-frequency power, 150 s | 0.543 / 0.006 | 0.465 / 0.007 | 0.472 / 0.004 | 0.709 / 0.023 | 0.654 / 0.046 | 0.779 / 0.012 |
| Breathing power from the heights, 150 s | 0.591 / 0.277 | 0.481 / 0.298 | 0.510 / 0.260 | 0.709 / 0.432 | 0.651 / 0.269 | 0.842 / 0.277 |
| Breathing rate from the heights, 150 s | 0.562 / 0.464 | 0.447 / 0.451 | 0.481 / 0.452 | 0.695 / 0.510 | 0.625 / 0.387 | 0.827 / 0.374 |
| Coupling of heights and intervals, 150 s | 0.591 / 0.657 | 0.479 / 0.645 | 0.510 / 0.657 | 0.696 / 0.693 | 0.673 / 0.481 | 0.834 / 0.652 |

- **The height features move by a third to a half of their spread**, on about half of the epochs or more, in
  every set. This is the effect of the position error that the second review asked for. It is not small.
- **The interval features move little.** The median size is 0.04 of the spread or less in every set. The
  largest sizes are those of the three coverage features and of the share of epochs with a heart rate surge.

## What this means for the read

The rule of the pre-statement stays as written, and so do its expected figures. I record one thing I did
not know when I wrote them: the released networks were fitted on tables with the position error, and the
height features of the repaired tables stand a third to a half of their spread away from those. A network
can lose on features that are more right, when it was fitted on the wrong ones. So a fall of more than
0.003 in some set is more likely than I expected. If it comes, the rule already says what follows: the
released step stays in the code, the paper reports the repair and the fall, and a new fit on repaired
tables would need a further text.

The program that made these figures goes into the repository with the result text of the read.
