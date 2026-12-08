# Result: the waveform difference of the heart line on four cohorts, without MrOS

Written 8 December 2026, 20:25 (UTC). Author: Michal Planicka.

This is the result of [`2026-12-08-waveform-difference-four-cohorts.md`](2026-12-08-waveform-difference-four-cohorts.md).
The scoring session checked the hash of that text, then read once. It ran no model: it took the posteriors
of the read of 7 December as they are, and the hashes of the two posterior folders equal those of that
read. It opened no MrOS night. Only pooled figures left the session.

## The figure

Cohen's kappa on four classes, pooled over the epochs of visit 1 and visit 2 of the Sleep Heart Health
Study, the Multi-Ethnic Study of Atherosclerosis and the Cleveland Family Study: 10,571 nights of 8,278
persons, 11,845,127 scored epochs. No night was left out.

| Arm | Kappa | 95 % interval |
|---|---|---|
| Heart line | 0.5790 | 0.5759 to 0.5820 |
| Feature member, scored alone | 0.5862 | 0.5831 to 0.5893 |
| Heart line minus feature member, paired | −0.0072 | −0.0092 to −0.0054 |

As a guard the reader computed the four cohort differences again and held them against the result of
7 December. All four are equal at four decimals. It printed no cohort figure.

## One difference from the text

The pre-statement says "resamples of nights". The reader used the seed and the scheme of the read of
7 December, as my recipe asked, and that scheme draws persons inside each study, not nights. The two visits
of one person in the Sleep Heart Health Study move together in a draw. This is the more careful scheme,
and the interval above is from it. The words of the pre-statement were mine and were loose.

## Against what I expected

- **The size: right.** I expected −0.004 to −0.012. It is −0.0072.
- **The interval: right.** It lies wholly below zero.

## What it means, by the rule written first

The first outcome holds: below zero, with the interval wholly below zero. The waveform member does not
carry to these cohorts without MrOS as well. On the pool of five the difference was −0.0166; without MrOS
it is −0.0072. So a little over half of the pooled size came with the MrOS nights, where the feature tables
have the known fault, and the direction did not. The advice of the model card stands: on recordings like
these, use the heart line without its waveform networks.

The ECG paper will print this figure beside −0.0166 in its next version.
