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

## Do not conclude

- Not a diagnosis, and not a medical device.
- The gain over one device is an average over a cohort. It does not say that the average is better on a
  given night.
