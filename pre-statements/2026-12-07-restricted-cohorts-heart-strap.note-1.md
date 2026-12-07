# Note 1 to the pre-statement of the heart and strap lines on five restricted cohorts

Written 7 December 2026, 12:50 (UTC). Author: Michal Planicka.

This note adds to `2026-12-07-restricted-cohorts-heart-strap.md` and to its result file. Neither text is
changed.

## Why this note

The pre-statement says: if a cohort's heart line is 0.02 or more below M, I look at that cohort's lead
without labels (rate, amplitude, share of flat signal) before any text changes, and report what I find.
Two cohorts met the condition, MESA (−0.0245) and MrOS (−0.0363). This is the report.

## What was done

A tool read the ECG lead of 40 nights of each of the five cohorts, as the waveform networks received it,
and of 40 records of the open clinic set where the waveform member had added (the training records of the
PhysioNet/Computing in Cardiology Challenge 2018; header and signal file only). The nights are the first
40 by the SHA-256 of the cohort and night name. The tool computes no score and opens no label. An outside
reviewer read its code in three rounds before the run; the first two rounds found defects in how the
direction of the beat was measured, and the tool was corrected each time. All 240 leads were read.

## What I found

Median over the 40 nights, with the 10th and 90th percentile where it says so.

| | SHHS1 | SHHS2 | MESA | CFS | MrOS | clinic set |
|---|---|---|---|---|---|---|
| Sampling rate, Hz | 125 | 250 (one night 256) | 256 | 128, 256, 512 | 512 | 200 |
| Epochs with one value only | 0 | 0 | 0 | 0 | 0 | 0 |
| Samples at the limit of the range, share | 0.0001 | 0.0044 | 0.0016 | 0.0011 | 0.0041 | 0 |
| Prepared samples cut at ±4, share | 0 | 0 | 0.0002 | 0.0000 | 0 | 0.0000 |
| Amplitude scale, mV (10th to 90th) | 0.49 (0.12 to 1.38) | 1.09 (0.41 to 1.29) | 1.14 (0.66 to 3.51) | 0.33 (0.18 to 0.67) | 0.79 (0.27 to 1.02) | 0.82 (0.19 to 1.61) |
| Beat height in units of the scale | 1.04 | 0.93 | 1.10 | 0.98 | 1.09 | 1.10 |
| Beats found, a minute | 65.8 | 71.3 | 68.2 | 72.0 | 66.1 | 67.2 |
| Epochs with 15 to 60 beats found, share (10th) | 1.000 (0.947) | 0.924 (0.803) | 0.989 (0.950) | 0.999 (0.989) | 0.999 (0.900) | 0.996 (0.984) |
| Nights with beats upward / downward / neither | 2 / 29 / 9 | 2 / 25 / 13 | 1 / 32 / 7 | 30 / 7 / 3 | 6 / 20 / 14 | 8 / 27 / 5 |
| Power in 40 to 64 Hz, share (90th) | 0.009 (0.058) | 0.013 (0.091) | 0.039 (0.417) | 0.033 (0.106) | 0.008 (0.030) | 0.005 (0.070) |
| Power in 59 to 61 Hz, share (90th) | 0.000 (0.041) | 0.006 (0.055) | 0.000 (0.003) | 0.003 (0.025) | 0.001 (0.004) | 0.000 (0.051) |

Every lead is in millivolts and every sample is a finite number. A night counts as upward or downward
when 80 % or more of its beats have the larger deflection that way.

- **No gross defect.** No cohort has flat epochs, clipping, a wrong unit or an empty lead in the sample.
  The preparation did what it does on the clinic set: the beat height in units of the scale is 0.93 to
  1.10 everywhere.
- **MESA.** Two differences from the clinic set. A tenth of the nights have 42 % or more of their power
  between 40 and 64 Hz, outside the mains band (clinic set: 7 %), and a tenth have a scale of 3.5 mV or
  more (clinic set: 1.6 mV), which is more than a heart beat gives. Both point to broadband noise on some
  nights. The median night shows neither.
- **MrOS.** One difference: 14 of 40 nights have beats in neither direction class (clinic set: 5), so the
  shape of the beat is less settled within a night. Rate, amplitude, noise and clipping are like the
  clinic set or better.
- **Direction of the beat does not sort the cohorts.** The clinic set, where the waveform member added,
  is mostly downward (27 of 40), like SHHS1, SHHS2 and MESA. CFS, where W alone scored highest, is mostly
  upward (30 of 40).
- **Sampling rate does not sort them either.** CFS holds nights at 256 and 512 Hz, the rates of MESA and
  MrOS.

One thing the look showed that concerns M and not W. On the sampled MrOS nights beats are found in
nearly every epoch (median share 0.999, 10th percentile 0.900). The result file reports that 47.5 % of the
scored MrOS epochs have no mean beat interval in the feature table. The lead is therefore not empty on
those epochs; why the table has no interval there is a question about the feature extraction on this
cohort. I look at it next, without labels.

## What it means

The look gives no cause for the lower figures of the waveform member on MESA and MrOS. It rules out the
simple ones (flat or clipped signal, unit, rate, direction of the beat) for the sample. The two
differences it found, noise on a part of the MESA nights and a less settled beat shape in MrOS, go with
the lower figures; they are not shown to produce them. The statement of the result file stands: the
waveform member did not carry to these cohorts, and no weight and no line changes.

## Limits

40 nights a cohort, chosen by a hash, not every night. The figures describe the lead and not the networks:
no test here changes a lead and scores it again, and the labels of these cohorts are not read again for
these lines. The beat finder is a simple one (band 5 to 20 Hz against the local level); it is not the
beat detector of the feature tables. In CFS the lead read is the one the waveform networks received,
which is not proven to be the lead of the feature tables.
