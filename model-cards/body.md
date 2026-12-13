# Model card: body (heart and oximeter together)

Paper: [Klimbat Body](../papers/body-paper.md), [doi:10.5281/zenodo.24862625](https://doi.org/10.5281/zenodo.24862625).

| | |
|---|---|
| **Model** | None of its own. The body line is the plain average of two posteriors: the heart member M (feature and raw-seconds networks of the heart line, without the waveform network) and the oximeter line O. `(M + O) / 2`. |
| **Predicts** | The sleep stage of every 30 seconds: wake, light, deep, REM. |
| **Needs** | Everything the [heart card](heart.md) and the [oximeter card](oximeter.md) need, from the same night, on one clock. |
| **Files** | No file. [`networks/README.md`](../networks/README.md), "How a line is formed". |

## Data and result

The two members were fitted separately, each on its own open corpora (see their cards). Nothing was fitted
on top. On the 994 clinic nights the average scores kappa 0.56 (0.5551, central 95 % 0.5452 to 0.5653, each night
scored alone; the paper of version 0.2.0 gives 0.5585 from a scoring in padded batches). In the batched
scoring it is about 0.03 above the heart member alone (0.53). Those nights were scored more than once while the lines were built. Paper, Sections 2 and 4.

**On five restricted research cohorts the average is not better than its heart member.** Read on 6 December
2026, after version 0.2.0, on 14,453 nights that no model was fitted on, each night scored alone: body line
0.5581 (central 95 % 0.5551 to 0.5611, over persons drawn again), 0.0025 below the heart member (0.0009 to
0.0041 below) and 0.077 above the oximeter line. By cohort the body line minus the heart member is +0.012
and −0.008 on the two visits of the Sleep Heart Health Study, −0.046 on the Multi-Ethnic Study of
Atherosclerosis, +0.014 on the Cleveland Family Study and +0.004 on the Osteoporotic Fractures in Men
Study. The loss is largest where the oximeter line is furthest below the heart member (0.41 against
0.56). I did not examine the cause and changed no weight. Use: where the oximeter of a wearer is of a
kind on which the oximeter line is weak, the heart member alone can be the better stager. Full table:
[`pre-statements/2026-12-06-restricted-cohorts-oximeter-body.result.md`](../pre-statements/2026-12-06-restricted-cohorts-oximeter-body.result.md).

## Preprocessing that it assumes

That of both members. In addition the two devices must share one clock: the average is taken epoch by
epoch, so a shift of one epoch between the devices averages two different moments. How much a
shift costs was not measured.

## When a sensor is absent or faulty

- One device missing for the whole night: there is nothing to average. Use the line of the device that is
  there. Its score is the one in its own card.
- One device drops out for part of the night: the average still gives four probabilities, half of them
  from a member with no evidence. This case was not tested. Until it is, use the other member alone for
  those epochs, or mark them as not scored.

## The figures of a sleep report

Read on 13 December 2026 on the 994 clinic nights, from the stored outputs of the scoring in padded batches. The read was stated and time-stamped before it ran ([text](../pre-statements/2026-12-13-night-statistics-clinic-set.md), [result](../pre-statements/2026-12-13-night-statistics-clinic-set.result.md)); protocol and script are in [`benchmarks/night-statistics`](../benchmarks/night-statistics/README.md). Each figure is counted on the epochs that carry a human stage. Sleep onset is the first epoch of sleep, with no rule of persistence. The constant guess gives every night one number, the median of the human scorer.

**The body line** (kappa of the same files 0.5585).

| Quantity | Human median | Mean absolute error (central 95 %) | Constant guess | Against the guess | Bias (95 % limits of agreement) | Rank correlation |
|---|---|---|---|---|---|---|
| Total sleep time, min | 379.0 | 41.2 (38.9 to 43.5) | 52.2 | below | −30.0 (−123.4 to +63.4) | 0.737 |
| Sleep efficiency, points | 85.3 | 9.1 (8.6 to 9.7) | 9.8 | below | −6.6 (−27.2 to +13.9) | 0.675 |
| Sleep onset latency, min | 3.5 | 14.6 (13.3 to 15.8) | 6.7 | above | +12.8 (−30.5 to +56.0) | 0.418 |
| Wake after sleep onset, min | 59.5 | 33.1 (31.2 to 35.0) | 40.4 | below | +17.2 (−66.4 to +100.8) | 0.672 |
| REM latency, min | 130.0 | 49.8 (45.4 to 54.4) | 69.3 | below | +8.9 (−159.1 to +176.8) | 0.573 |
| REM sleep, min | 56.5 | 21.8 (20.4 to 23.3) | 27.0 | below | −14.5 (−70.5 to +41.5) | 0.643 |
| Light sleep, min | 261.0 | 48.4 (46.0 to 50.8) | 49.7 | not apart | −9.9 (−129.3 to +109.4) | 0.455 |

In plain words: the body line does not know the sleep onset latency or the minutes of light sleep of a single night better than one number for every night.

Table of confusions, in per cent of the epochs of each human stage:

| Human scorer | the body line: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 81.9 | 16.8 | 0.4 | 1.0 | 0.819 | 0.594 | 0.689 |
| light | 14.9 | 76.1 | 6.0 | 3.0 | 0.761 | 0.791 | 0.776 |
| deep | 2.0 | 40.0 | 57.6 | 0.3 | 0.576 | 0.646 | 0.609 |
| REM | 8.1 | 30.5 | 0.7 | 60.7 | 0.607 | 0.805 | 0.692 |

**The formula body line** (kappa of the same files 0.4614).

| Quantity | Human median | Mean absolute error (central 95 %) | Constant guess | Against the guess | Bias (95 % limits of agreement) | Rank correlation |
|---|---|---|---|---|---|---|
| Total sleep time, min | 379.0 | 41.5 (39.3 to 43.9) | 52.2 | below | −12.7 (−119.2 to +93.7) | 0.665 |
| Sleep efficiency, points | 85.3 | 9.3 (8.8 to 9.9) | 9.8 | not apart | −2.8 (−26.8 to +21.2) | 0.495 |
| Sleep onset latency, min | 3.5 | 10.7 (9.8 to 11.7) | 6.7 | above | +5.8 (−28.7 to +40.3) | 0.350 |
| Wake after sleep onset, min | 59.5 | 37.1 (35.0 to 39.3) | 40.4 | below | +6.9 (−90.7 to +104.6) | 0.499 |
| REM latency, min | 132.0 | 66.7 (62.0 to 71.7) | 69.6 | not apart | +18.5 (−177.1 to +214.2) | 0.430 |
| REM sleep, min | 56.5 | 28.8 (27.1 to 30.4) | 27.0 | above | −20.1 (−88.1 to +47.8) | 0.412 |
| Light sleep, min | 261.0 | 49.2 (46.8 to 51.9) | 49.7 | not apart | +6.4 (−118.5 to +131.3) | 0.346 |

In plain words: the formula body line does not know the sleep efficiency, the sleep onset latency, the REM latency, the minutes of REM sleep or the minutes of light sleep of a single night better than one number for every night.

Table of confusions, in per cent of the epochs of each human stage:

| Human scorer | the formula body line: wake | light | deep | REM | Recall | Precision | F1 |
|---|---|---|---|---|---|---|---|
| wake | 65.0 | 30.2 | 1.9 | 2.9 | 0.650 | 0.560 | 0.601 |
| light | 12.6 | 75.8 | 7.9 | 3.7 | 0.758 | 0.740 | 0.749 |
| deep | 2.2 | 39.6 | 57.7 | 0.5 | 0.577 | 0.566 | 0.572 |
| REM | 11.5 | 41.9 | 1.4 | 45.2 | 0.452 | 0.688 | 0.546 |

## Limits

From the paper, Section 6.

- **The heart member needs a breathing belt.** A chest strap has none. The strap line together with the
  oximeter line scores 0.54 on the clinic set (0.5373, central 95 % 0.5272 to 0.5475), 0.02 below the body
  line. Do not read 0.56 as the figure for a strap and a ring.
- **One test population.** 994 referred patients, one night each, in a sleep laboratory. No night
  recorded at home with both sensors and with scored stages was available.
- **A ring alone does not replace the heart sensor.** With heartbeat times taken from the finger pulse
  wave the pair gained on 66 open nights and lost on 2,029 unseen nights of one restricted cohort.
- The fit side is small: only 267 open nights carry both signals.
- A fitted way to weigh the two members gave no gain over the plain average, and one network on all
  signals together scored 0.04 lower. With 267 nights I cannot tell whether a better method would win.
- Every limit of both members, their padded-batch scoring included.
- **Agreement is lower in older sleepers, on severe apnoea and on the nights of men; each difference is small.** Read on
  13 December 2026 on five restricted cohorts, differences inside cohorts ([apnoea severity](../pre-statements/2026-12-12-kappa-by-apnoea-severity.result.md), [sex and age](../pre-statements/2026-12-13-kappa-by-sex-and-age.result.md)). Nights at 65 and over against
  nights under 65: −0.047. Apnoea index of 30 and over against under 5: −0.047. Women against men: +0.040. Pooled, the
  line reads 0.66 on nights under 50 and 0.49 at 75 and over. Differences between groups, not effects: the older nights and the nights of men also have more apnoea.

## Do not conclude

- Not a diagnosis, and not a medical device.
- Not the amount of deep sleep of one night to the minute. On the 994 clinic nights the body line is a little
  better than one number for every night (mean error 27.6 minutes against 29.7), and the formula body line is
  no better (29.7; [`benchmarks/n3-duration`](../benchmarks/n3-duration/README.md)).
- The gain over one device is an average over a cohort. It does not say that the average is better on a
  given night.
- Not the time to fall asleep of one night. On the 994 clinic nights the body line and formula body line give the sleep onset latency of a night worse than one number for every night (mean error 14.6 and 10.7 minutes against 6.7; [`benchmarks/night-statistics`](../benchmarks/night-statistics/README.md)).
