# Pre-statement: a higher limit for the "not scored" marker, on the 994 clinic nights

Written 8 December 2026, 19:39 (UTC), before the read. Author: Michal Planicka.

## Why

The evaluators can mark an epoch as not scored. The limit is the lowest one: an epoch is marked only when
none of its own columns holds a measured value. An epoch with one measured column of many still gets a
stage. The model cards say that I tested no higher limit. A review asked for that test, and for a plain
sentence in the papers that the printed figures score every epoch.

No figure exists yet. I have not counted the epochs below any limit, and I have not opened a stage of these
nights and will not.

## The measured share of an epoch

For a feature table, the columns of the epoch itself are those the released rule names
(`measured_table()` in `networks/klimbat_nets.py`): no `@±` and no `-ctx` in the name, not `time_of_night`,
no `coverage` in the name. The **measured share** of an epoch is the share of these columns that hold a
finite value. The released marker fires at a measured share of 0.

## The limits, fixed now

Three limits. An epoch is marked not scored when its measured share is

- **0** (the released floor),
- **under 0.25**,
- **under 0.50**.

## What I print first, with no label

For the feature tables of the heart line's feature member, of the strap line and of the oximeter line, on
the 994 clinic nights: the share of epochs marked at each limit, the count of nights with more than a tenth
of their epochs marked, and the values the measured share takes. If the measured share takes only the values
0 and 1 in a line, the three limits mark the same epochs there, and I say so; the read then has one row for
that line.

## The read

By the scoring session, once, from the posteriors of the released driver that it already holds (each night
scored alone). No model runs.

For each of the three lines and each limit: Cohen's kappa on four classes, pooled over the epochs **not
marked**; the count and share of marked epochs; and the kappa on the marked epochs alone where there are
10,000 or more of them. Beside them the printed figure on all epochs.

## What I expect

- The clinic recordings have few drop-outs. I expect under 2 % of the epochs marked at the limit 0.50 in
  every line, and a kappa on the epochs not marked within 0.005 of the printed figure.
- On the marked epochs the kappa is lower than on the others, in every line where it can be read.

## What each outcome means

- The papers get one sentence each: the printed figures score every epoch, the marker is not applied, and
  what the marker would change on the clinic set at the three limits.
- **If the kappa on the marked epochs at 0.50 is below half of the line's printed figure** in a line, the
  cards recommend the limit 0.50 for that line, and the evaluators take the limit as an option. The default
  stays the floor, so that no printed figure changes its meaning.
- **If not,** the cards say that a higher limit was tested on clinic nights and marked few epochs with no
  clear loss, and that the floor is a floor, not a guard.
- In both cases the cards say that this test cannot stand for a consumer recording: the clinic set has few
  partial drop-outs, and a recording that has many is not in it.

## What this does not do

It does not test the raw-signal networks, whose inputs have no columns. It reads no night that no arm has
read. It fits nothing.
