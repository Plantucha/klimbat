# Result: a higher limit for the "not scored" marker, on the 994 clinic nights

Written 8 December 2026, 21:26 (UTC). Author: Michal Planicka.

This is the result of [`2026-12-08-not-scored-limit.md`](2026-12-08-not-scored-limit.md) and of its
[note 1](2026-12-08-not-scored-limit.note-1.md). The scoring session checked the hashes of both texts, then
read once; a marker file now refuses a second read. Only pooled figures left the session.

## What ran before the read

As note 1 says, the released driver ran once more on the 994 clinic nights for the heart line, with the
option that keeps the members. It read no label and left out no night. The heart line of that run is
byte-identical to the heart line of the read of 7 December. The scoring session counted the marked epochs
again without labels, and its counts equal those of note 1 in every cell. The strap line and the oximeter
line are the posteriors of the read of 7 December.

## The figures

Cohen's kappa on four classes, pooled. Each line has 892,262 scored epochs on the 994 nights; "marked"
counts scored epochs. A kappa on fewer than 10,000 marked epochs was not read, as fixed before.

| Line | Kappa, all scored epochs | Limit (measured share) | Marked epochs (share) | Kappa, epochs not marked (change) | Kappa, marked epochs |
|---|---|---|---|---|---|
| Heart feature member | 0.5110 | 0 | 0 (0.00 %) | 0.5110 (0.0000) | not read |
| Heart feature member | 0.5110 | under 0.25 | 2,985 (0.33 %) | 0.5092 (−0.0018) | not read |
| Heart feature member | 0.5110 | under 0.50 | 34,856 (3.91 %) | 0.5033 (−0.0077) | 0.4047 |
| Strap line | 0.5140 | 0 | 28,161 (3.16 %) | 0.5054 (−0.0087) | 0.4351 |
| Strap line | 0.5140 | under 0.25 | 34,371 (3.85 %) | 0.5036 (−0.0104) | 0.4525 |
| Strap line | 0.5140 | under 0.50 | 36,571 (4.10 %) | 0.5027 (−0.0113) | 0.4524 |
| Oximeter line | 0.5088 | 0 | 71 (0.01 %) | 0.5089 (0.0000) | not read |
| Oximeter line | 0.5088 | under 0.25 | 71 (0.01 %) | 0.5089 (0.0000) | not read |
| Oximeter line | 0.5088 | under 0.50 | 9,486 (1.06 %) | 0.5034 (−0.0054) | not read |

The strap and oximeter figures on all epochs are the printed ones. The heart row is the feature member of
the heart line, not the line.

## Against what I expected

- **Under 2 % marked at 0.50: wrong for two lines**, as note 1 already said from the count without labels.
  About 4 % are marked in the heart feature member and in the strap line.
- **A kappa on the epochs not marked within 0.005 of the figure on all epochs: wrong in five of nine cells.**
  It fails for the heart feature member at 0.50, for the strap line at every limit and for the oximeter line
  at 0.50.
- **A lower kappa on the marked epochs: holds** in each of the four cells that could be read (0.40 to 0.45
  against 0.51).

## The marker does not raise the figure. It lowers it.

I did not expect this. In every cell that marks more than 1,000 epochs, the kappa on the epochs that stay is
**below** the kappa on all epochs, although the marked epochs alone also score below it. Both parts score
lower than the whole. That can happen with kappa: it is not an average over epochs, and it depends on how
the stages are spread in the set that is scored. If the marked epochs are mostly of one stage, for example
wake with the sensor off the body, then they agree well with the scorer as a group against the rest, and
removing them takes that easy contrast away. I have not looked at the stages of the marked epochs, and the
pre-statement does not allow me a second read, so this stays a possible cause and no more.

What it means in practice: on these clinic nights the released nets do not fall apart on the epochs with
few measured columns. They score them at a kappa of 0.40 to 0.45, where the whole is 0.51.

## The rule fixed before the read

The rule was: if the kappa on the marked epochs at the limit 0.50 is below half of the line's figure, the
cards recommend that limit for the line.

- Heart feature member: 0.4047 against a half of 0.2555. Not below.
- Strap line: 0.4524 against a half of 0.2570. Not below.
- Oximeter line: 9,486 marked epochs, fewer than 10,000, so the kappa was not read and the rule cannot be
  applied. No recommendation follows for it.

So the second outcome holds. No limit is recommended and no option is added to the evaluators. The cards
will say that a higher limit was tested on clinic nights, that it marked about 4 % of the epochs in the
heart and strap tables and about 1 % in the oximeter table, that the kappa on the epochs that stay was not
higher but 0.005 to 0.011 lower, and that the floor is a floor, not a guard. The pre-statement worded this
outcome as "marked few epochs with no clear loss"; the cards get the figures instead of that wording,
because 4 % is not few and the direction was not the expected one.

The papers get one sentence each: the printed figures score every epoch, the marker is not applied, and at
the three limits the marker would change the figure on the clinic set by at most −0.011.

## What this does not show

- Nothing about a consumer recording. The clinic set has few partial drop-outs; a recording with many is
  not in it, and there a guard may matter where it does not here.
- Nothing about the raw-signal networks, whose inputs have no columns, and so nothing about the heart line
  as a whole.
- No interval. These are pooled point figures on one set, and a difference of 0.005 is small beside the
  night-to-night spread; I do not read a ranking of the limits from them.
- No cause for the lower kappa on the epochs that stay.
