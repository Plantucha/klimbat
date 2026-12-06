# Result: intervals and per-night quartiles of the released stagers

Written 6 December 2026, 11:33 (UTC). Pre-statement:
[`2026-12-06-intervals-released-lines.md`](2026-12-06-intervals-released-lines.md) (stamped 6 December 2026,
11:11 UTC) with [note 1](2026-12-06-intervals-released-lines.note-1.md) (stamped the same day, before the
read). Author: Michal Planicka.

The scoring session read both texts in the repository at commit `e69dd86` and made one pass, after the
stamps. The folder hashes matched. Each stager's pooled kappa matched the four digits of the first run of
the deep-sleep benchmark and the digits of the README; the README prints no figure for the formula body
line, so that stager had the four-digit check only. No stager stopped.

All nine stagers: 994 nights, 892,262 scored epochs. The interval is the central 95 % of the pooled kappa
over nights drawn again 2,000 times, one set of draws for every stager. The per-night figures use the 993
nights that have more than one human class.

## Kappa

| Stager | Pooled kappa | Central 95 % | Kappa per night: lower quartile / median / upper quartile | Nights below 0.2 |
|---|---|---|---|---|
| EEG network line | 0.7132 | 0.7049 to 0.7209 | 0.630 / 0.720 / 0.784 | 0.9 % (9) |
| smallest EEG network | 0.7015 | 0.6924 to 0.7100 | 0.606 / 0.708 / 0.782 | 1.0 % (10) |
| heart line | 0.5375 | 0.5274 to 0.5480 | 0.420 / 0.540 / 0.639 | 4.9 % (49) |
| strap line | 0.5162 | 0.5058 to 0.5268 | 0.399 / 0.519 / 0.622 | 5.6 % (56) |
| heart formula | 0.4303 | 0.4194 to 0.4413 | 0.302 / 0.430 / 0.536 | 11.1 % (110) |
| oximeter line | 0.5104 | 0.5003 to 0.5206 | 0.382 / 0.510 / 0.616 | 5.3 % (53) |
| oximeter formula | 0.4018 | 0.3920 to 0.4114 | 0.286 / 0.394 / 0.504 | 12.6 % (125) |
| body line | 0.5585 | 0.5488 to 0.5684 | 0.436 / 0.560 / 0.658 | 3.7 % (37) |
| formula body line | 0.4614 | 0.4516 to 0.4707 | 0.341 / 0.461 / 0.565 | 7.2 % (71) |
| EEG formula | not read | no interval | no quartiles | |

The heart, strap, oximeter and body rows are the batched scoring of the papers. The same lines with every
night scored alone are in
[`2026-12-06-nights-scored-alone.result.md`](2026-12-06-nights-scored-alone.result.md).

## Recall of each class, with the same interval

| Stager | Wake | Light | Deep | REM |
|---|---|---|---|---|
| EEG network line | 0.855 (0.838 to 0.869) | 0.856 (0.850 to 0.861) | 0.610 (0.591 to 0.629) | 0.854 (0.843 to 0.864) |
| smallest EEG network | 0.889 (0.873 to 0.902) | 0.756 (0.748 to 0.764) | 0.871 (0.859 to 0.882) | 0.864 (0.853 to 0.874) |
| heart line | 0.719 (0.701 to 0.736) | 0.795 (0.787 to 0.803) | 0.548 (0.528 to 0.567) | 0.587 (0.569 to 0.608) |
| strap line | 0.598 (0.579 to 0.615) | 0.795 (0.789 to 0.802) | 0.607 (0.587 to 0.627) | 0.608 (0.590 to 0.627) |
| heart formula | 0.653 (0.634 to 0.671) | 0.743 (0.737 to 0.750) | 0.522 (0.504 to 0.540) | 0.423 (0.404 to 0.442) |
| oximeter line | 0.696 (0.678 to 0.714) | 0.738 (0.731 to 0.745) | 0.642 (0.623 to 0.663) | 0.576 (0.557 to 0.596) |
| oximeter formula | 0.565 (0.549 to 0.582) | 0.704 (0.698 to 0.710) | 0.604 (0.585 to 0.622) | 0.437 (0.418 to 0.456) |
| body line | 0.819 (0.804 to 0.832) | 0.761 (0.754 to 0.769) | 0.576 (0.557 to 0.595) | 0.607 (0.589 to 0.626) |
| formula body line | 0.650 (0.632 to 0.667) | 0.758 (0.752 to 0.764) | 0.577 (0.559 to 0.596) | 0.452 (0.433 to 0.471) |

## Against the pre-statement

- **Width of the interval.** Expected: 0.015 to 0.02 on each side for the heart, strap and oximeter stagers,
  somewhat narrower for the EEG stagers. It fell at about 0.010 on each side for the first group and 0.008
  to 0.009 for the EEG stagers. My expectation was too wide by about a half.
- **Per-night median below the pooled figure.** Expected for every stager. It did not hold: the median lies
  above the pooled figure for the EEG network line, the smallest EEG network, the heart line, the strap line
  and the body line, and at or below it for the others. All gaps are 0.008 or less.
- **Spread over nights.** Expected: lower quartile under 0.45 for every stager that is not an EEG stager. It
  held (0.286 to 0.436).

## What follows, as stated before the read

The intervals and quartiles go into the README, the model cards and the main tables of the papers. No model
changes. The EEG formula has no interval, and the paper will say so.
