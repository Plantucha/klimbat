# Pre-statement: the strap line and the oximeter line as a pair

Written 6 December 2026, 11:11 (UTC), before the read. Author: Michal Planicka.

## Why

The body paper speaks of a chest strap worn with a finger or ring oximeter. The body line it scores (kappa
0.5585 on the clinic nights) has a heart member that also reads a breathing belt, which a chest strap does
not have. The pair that a strap and an oximeter give has no figure. An outside review of version 0.2.0
named this gap.

## What is read

- **The arm.** For each night and each 30 s epoch, the plain mean of two released posteriors: the strap line
  and the oximeter line. Equal weights, nothing fitted. The stage is the class with the largest mean
  probability. This is how the body line is formed, with the strap line in the place of the heart line.
- **The nights.** The 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018. No fit of
  either member used them. They are not untouched: the members were scored on them before, and the oximeter
  line was chosen among variants scored on them (see the README of the repository).
- **The files.** The stored posteriors of the two released lines, the same files as in the first run of the
  deep-sleep benchmark of 5 December 2026. The scoring session gave a short hash of each folder's 994 files
  there: strap line `09b1d181`, oximeter line `6491a5ef`, body line `311f82cb`.
- **The figure.** Pooled four-class kappa (wake, light, deep, REM) over all scored epochs of the 994 nights,
  as the papers define it; its central 95 % over nights drawn again 2,000 times; kappa per night as
  quartiles; recall of each class.
- **The comparison.** Paired on the same nights, the pair minus the body line, and the pair minus each of
  its two members, each with the central 95 % over nights drawn again.

## The check before the figure

The session first prints the pooled kappa of each member and of the body line from the files it opened. The
stored figures are 0.5162 (strap line), 0.5104 (oximeter line) and 0.5585 (body line). A figure other than
the stored one stops the read as a wrong folder, and the read is then repeated once with the right folder.
Such a stop is reported.

## What I expect

The belt was worth 0.02 to 0.03 of kappa in the heart line. I expect the pair between 0.53 and 0.55, below
the body line, and above both of its members.

## What follows from each outcome

No model is adopted or changed by this read; both members are released as they are.

- Whatever the figure, it is printed beside 0.5585 in the body paper and the README as the figure of a
  strap with an oximeter, and the paper's sentence that the pair was not evaluated is replaced.
- If the interval of "pair minus body line" lies wholly below zero, the text says that the belt adds to the
  pair. If it holds zero, the text says that no difference was shown.
- If the pair is not above the better of its two members (the interval of that difference holds zero or lies
  below it), the body paper says that for strap wearers the second signal showed no gain, and the framing
  of the abstract is narrowed to setups with a belt.

## The read

One read, by the scoring session, which builds no model. Only pooled figures leave it; no value of a single
night. The result is written as `2026-12-06-strap-oximeter-pair.result.md` in this folder, with its own time
stamps.
