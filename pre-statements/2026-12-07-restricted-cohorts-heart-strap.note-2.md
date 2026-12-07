# Note 2 to the pre-statement of the heart and strap lines on five restricted cohorts

Written 7 December 2026, 18:16 (UTC). Author: Michal Planicka.

This note adds to `2026-12-07-restricted-cohorts-heart-strap.md`, to its result file and to note 1. None
of the three texts is changed.

## Why this note

Note 1 ended with an open question about the feature member M: on MrOS a simple beat finder sees beats
in nearly every epoch, yet 47.5 % of the scored MrOS epochs have no mean beat interval in the feature
table. I said I would look at it next, without labels. This is the report.

## What was done

A tool ran the beat function of the feature tables itself (the same code, imported, not a copy) on the
ECG lead that the tables read, for 20 nights of each of the five cohorts, the first 20 by the SHA-256 of
the cohort and night name. It then applied the rule of the feature tables for the 60 s scale: an epoch
gets a mean beat interval when the usable beat intervals in the 60 s around its centre sum to 30 s or
more and are 8 or more. A beat is usable when the detector's quality figure is 0.3 or more and its
interval is 300 to 2000 ms. For SHHS2 and MrOS the tool also ran three changed copies of the lead: turned
over (times −1); each two samples replaced by their mean at the same rate; and those means at half the
rate. The tool computes no score and opens no label. An outside reviewer read its code in two rounds
before the run; the first round found that nights the detector refused were left out of the count, and
the tool was corrected. All 100 nights and all 120 changed leads were read.

## What I found

Of 20 nights; median with the 10th and 90th percentile. The epochs are those of the whole recording, not
only the scored ones, so these shares are not the 47.5 % of the result file and are not to be compared
with it as numbers.

| | SHHS1 | SHHS2 | MESA | CFS | MrOS |
|---|---|---|---|---|---|
| Sampling rate, Hz | 125 | 250 | 256 | 128, 256, 512 (4, 9, 7 nights) | 512 |
| Beats found, a minute | 64.7 | 60.6 | 62.7 | 71.3 | 66.7 |
| Beats marked usable, share | 0.994 (0.956 to 0.999) | 0.981 (0.831 to 0.997) | 0.996 (0.965 to 1.000) | 0.959 (0.850 to 0.989) | 0.810 (0.002 to 0.992) |
| Epochs with a mean beat interval, share | 0.991 (0.903 to 1.000) | 0.875 (0.723 to 0.967) | 0.886 (0.738 to 1.000) | 0.972 (0.941 to 1.000) | 0.786 (0.000 to 0.991) |
| Nights with no such epoch | 0 | 0 | 0 | 0 | 4 |
| Nights with under half | 0 | 1 | 0 | 0 | 8 |

The changed copies of the MrOS lead:

| MrOS lead | Usable beats, share | Epochs with an interval, share | Nights with none | Nights under half |
|---|---|---|---|---|
| as recorded, 512 Hz | 0.810 (0.002 to 0.992) | 0.786 (0.000 to 0.991) | 4 | 8 |
| turned over | 0.795 (0.005 to 0.993) | 0.756 (0.000 to 0.980) | 4 | 8 |
| means of two samples, 512 Hz | 0.840 (0.006 to 0.992) | 0.806 (0.000 to 0.990) | 3 | 8 |
| means of two samples, 256 Hz | 0.961 (0.187 to 0.998) | 0.905 (0.130 to 0.996) | 1 | 4 |

On SHHS2 no changed copy moves the figures (epochs with an interval 0.872, 0.880 and 0.885 against 0.875).

- **The beats are found and then discarded.** On MrOS the detector finds as many beats a minute as on the
  other cohorts. Its quality figure marks them unusable: on a tenth of the nights almost none is kept.
  The rule on the interval length removes almost nothing.
- **Direction and smoothing do not decide.** The lead turned over, and the lead smoothed at the same
  rate, lose the same nights.
- **The sampling rate decides for about half of the loss.** The same samples handed to the detector at
  256 Hz leave 1 night without a value in place of 4, and 4 nights under half in place of 8.
- **The rate alone is not the cause.** Seven of the 20 CFS nights are recorded at 512 Hz, and CFS loses
  nothing. The loss needs the rate together with a property of the MrOS lead that this look did not
  measure. Four nights stay under half at 256 Hz, so there is a second cause as well.

## What it means

The quality figure of the beat detector, as it was when the feature tables were built, discards good
beats on a part of the MrOS nights, and does so more at 512 Hz. This is a defect of the feature
extraction on that cohort, not a property of the people in it.

No published figure is wrong: M was scored on the tables as they are, and the result file states how
many epochs hold no interval. But the MrOS figure of M, and with it the pooled figure, is the figure of M
with this loss. It is a lower bound for what the method gives on that cohort, not its level. The
waveform members do not use this detector and are not concerned.

Nothing is repaired here and nothing is scored again. The labels of these five cohorts stay closed for
these lines. A repaired detector would be a new method, and its figure on MrOS would need nights that
have not been read.

## Limits

20 nights a cohort, chosen by a hash, not every night. The tool repeats the rule of the tables for one
scale (60 s) on the epochs of the recording; it does not rebuild a table. It shows where the beats are
lost (the quality figure) and that the rate matters; it does not show which part of the quality figure
discards them.
