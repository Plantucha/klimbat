# Note 1: a look at the feeding of the published stager, with no label

Written 14 December 2026, 04:08 (UTC), after the result. Author: Michal Planicka.

The text `2026-12-13-published-heart-stager-same-nights.md` says what follows when the stager's check
(figure 5) falls under 0.60: "I look at the feeding without labels (beat counts, start times, the lead) and
report what I find." It fell to 0.5462 ([result](2026-12-13-published-heart-stager-same-nights.result.md)).
This is that look. It reads no stage and no annotation, it scores nothing, and it changes no figure of the
result.

**What I found.** The start times, the lead and the count of beats show no fault. One difference from the
authors' feeding is visible: the stager's own detector, on these recordings, puts extra beats between true
beats on a part of the nights, most of all in SHHS visit 2. Beat times from annotation files, which the
stager's own reader of this cohort takes by default, would not hold such beats. Whether that explains the
gap to the documented figure I cannot show without a scored read, and I make none.

## The tool

```
27d265c9a6415aba1bd02d5b9332fc12fd0f45f0a0233358aab55790d996d13c  feed1.py
```

It ran once, after the result, on the 12,429 nights of the night set. Short names as in the result.

## Start times and rates: every night, from the header of the recording

| | SHHS visit 1 | SHHS visit 2 | MrOS | CFS |
|---|---|---|---|---|
| nights | 5,128 | 2,650 | 3,921 | 730 |
| start between 18:00 and 24:00 | 96.0 % | 98.5 % | 98.9 % | 99.7 % |
| start between 0:00 and 6:00 | 3.8 % | 1.4 % | 0.0 % | 0.3 % |
| start between 6:00 and 18:00 | 0.2 % | 0.1 % | 1.1 % | 0.0 % |
| header holds no time | 0 | 0 | 0 | 0 |
| rate of the lead, Hz (nights) | 125 (5,127), 250 (1) | 250 (2,529), 256 (116), 125 (5) | 512 (3,921) | 128 (303), 256 (325), 512 (102) |
| label of the lead | `ecg` | `ecg` | `ecg l` (2,896), `ecgl` (1,025) | `ecg2` (730; a second label matched on every night) |
| hours of recording, median | 8.8 | 10.0 | 11.2 | 9.9 |

Every night has a start time, and the times are evening times. The stager got a plausible clock.

The rate does not sort the cohorts by the stager's kappa: its two low cohorts are SHHS visit 1 (125 Hz) and
CFS (128 to 512 Hz), its two high ones SHHS visit 2 (250 Hz) and MrOS (512 Hz).

## What the stager gave: every night, from the stored stages of arm D

| | SHHS visit 1 | SHHS visit 2 | MrOS | CFS | test list, both visits (929) |
|---|---|---|---|---|---|
| epochs called wake | 51.7 % | 47.5 % | 53.4 % | 58.5 % | 45.8 % |
| epochs called non-REM | 40.5 % | 43.8 % | 40.1 % | 36.4 % | 44.5 % |
| epochs called REM | 7.6 % | 8.4 % | 5.5 % | 5.0 % | 9.4 % |
| no stage | 0.2 % | 0.3 % | 1.0 % | 0.2 % | 0.3 % |
| share called wake on the median night | 0.49 | 0.45 | 0.50 | 0.56 | 0.43 |
| epochs with under 10 usable beat intervals, stager's detector | 3.3 % | 7.6 % | 5.0 % | 2.9 % | 5.1 % |
| epochs with no mean beat interval in the released feature table | 5.6 % | 23.9 % | 47.5 % | 7.9 % | 15.1 % |

- **The stager calls about half of all epochs wake, in every cohort.** These are whole recordings of 9 to
  11 hours, so much wake is expected, but not half: the result (figure 4) says that 64 % of its wake calls
  are right. A stager that meets irregular beat intervals where it met clean ones in its fit data would err
  in this direction. That is a reading of the figures, not a finding.
- **The stager's detector loses far fewer epochs than the released beat step** in SHHS visit 2 (7.6 %
  against 23.9 %) and in MrOS (5.0 % against 47.5 %). These are the two cohorts where the stager scores
  highest against the released lines. It agrees with note 2 to the text of 7 December, which found that the
  released beat step discards good beats on a part of the MrOS nights.
- The nights of the test list do not differ from the other nights of their cohorts in these counts.

## Beats: 30 sampled nights a cohort, the ECG read again

Quartiles over the sampled nights (25 %, 50 %, 75 %).

| | SHHS visit 1 | SHHS visit 2 | MrOS | CFS |
|---|---|---|---|---|
| beats a minute | 58, 66, 77 | 68, 76, 87 | 58, 64, 72 | 65, 71, 84 |
| share of beat intervals under 0.3 s | 0.8 %, 1.6 %, 3.3 % | 1.5 %, 18.2 %, 33.9 % | 0.1 %, 0.6 %, 2.3 % | 1.1 %, 2.8 %, 6.3 % |
| share of beat intervals over 2 s | 0, 0, 0 | 0, 0, 0.1 % | 0, 0, 0.1 % | 0, 0, 0.2 % |
| beats on the inverted lead, relative to the lead as recorded | 0.986, 0.996, 1.000 | 0.996, 0.999, 1.002 | 0.992, 0.998, 1.001 | 0.997, 1.006, 1.017 |
| share of sampled beats above the median of the signal | 0.46, 0.89, 0.98 | 0.74, 0.96, 0.98 | 0.84, 0.90, 0.97 | 0.95, 0.98, 1.00 |

- **Extra beats.** An interval under 0.3 s is a heart rate above 200 a minute; in a sleeper it is nearly
  always a beat that the detector put where none is. On the median sampled night of SHHS visit 2 that is
  18 % of the intervals, and on a quarter of the nights a third. In the other cohorts it is 0.6 % to 2.8 %
  on the median night. The stager's feature step has its own limits for an interval, so a part of these
  beats is dropped again inside it, and SHHS visit 2 is not the cohort where the stager scores low. So extra
  beats are a real difference from clean beat times, and they do not by themselves explain the low cohorts.
- **Direction of the beat.** The detector finds the same count of beats on the inverted lead (within 2 %),
  so the direction of the lead does not cost it beats. In SHHS visit 1 the beats point down on a part of
  the nights; the count does not change with it.
- **Count of beats.** 58 to 87 beats a minute: a sleeping heart. No cohort shows a flat or an empty lead.

## What stays open

- The gap between 0.5462 and the documented 0.70 is not explained. The candidates, in the order I hold
  them: beats from the detector in place of the annotated beat times; the epochs scored (every arm of my
  read is scored on every scored epoch of the recording on which the stager gives a stage); a difference
  between version 1.0.0 as shipped and the state of the code behind the documented figure.
- The clean test is the stager fed with the annotated beat times on its authors' test list. The annotation
  files of this cohort hold stages beside the beat times, so the fitting session does not open them. It
  would be a new read with its own text, by the scoring session.
- One column of the tool compared the two mean intervals in different units. It is not used here.

Until such a read exists, every figure of the stager in the result keeps its note: the feeding may differ
from its authors'.
