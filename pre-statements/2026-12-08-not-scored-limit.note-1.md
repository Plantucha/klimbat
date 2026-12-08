# Note 1 to the pre-statement of the not-scored limit

Written 8 December 2026, 20:55 (UTC), before the read. Author: Michal Planicka.

This note adds to [`2026-12-08-not-scored-limit.md`](2026-12-08-not-scored-limit.md). That text is not
changed. No label has been read for it.

## One thing in the text cannot be done as written

The text says that the read uses "the posteriors of the released driver that it already holds" and that "no
model runs". For the strap line and the oximeter line that is so. For the heart line's feature member it is
not: the scoring session ran the released driver without its option that keeps the members, so it holds
the heart line (the mean of the feature member and the waveform member) and not the feature member alone.

Before the read, the scoring session therefore runs the released driver once more on the 994 clinic nights,
for the heart line, with the option that keeps the members. That run reads no label. It uses the released
weights and each night is scored alone, as before. The heart row of the read then uses the feature member
from it. Nothing else changes: the limits, the mask, the figures and the rule for each outcome stand.

I chose this over reading the heart line under the feature-table mask, because the mask describes the
inputs of the feature member and not those of the waveform member.

## The count without labels, and one expectation already wrong

The count that the text promises before the read is done. Each line has 919,246 epochs on the 994 nights.

| Line | Columns of the epoch itself | Marked at share 0 | Under 0.25 | Under 0.50 |
|---|---|---|---|---|
| Heart feature member | 68 | 0 | 3,969 (0.43 %) | 37,338 (4.06 %) |
| Strap line | 49 | 29,825 (3.24 %) | 36,718 (3.99 %) | 39,222 (4.27 %) |
| Oximeter line | 51 | 217 (0.02 %) | 221 (0.02 %) | 11,307 (1.23 %) |

Nights with more than a tenth of their epochs marked at the limit 0.50: 84, 91 and 17.

I expected under 2 % of the epochs marked at 0.50 in every line. That holds for the oximeter line. It is
wrong for the heart feature member and for the strap line, where about 4 % are marked. The three limits
mark different epochs in every line, so the read has three rows for each.

In the heart tables no epoch has every column measured. At least one column of the epoch itself is empty in
every epoch of the clinic set; I have not yet looked which.
