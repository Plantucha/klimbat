# Pre-statement: intervals and per-night quartiles of the released stagers

Written 6 December 2026, 11:11 (UTC), before the read. Author: Michal Planicka.

## Why

The papers print differences with intervals, and most headline kappas without one. The rows of the released
models also lack the per-night quartiles that earlier rows have. An outside review of version 0.2.0 named
this gap.

## What is read

- **The stagers.** The released ones, from their stored posteriors on the clinic nights: the EEG network
  line, the smallest EEG network, the heart line, the strap line, the heart formula, the oximeter line, the
  oximeter formula, the body line and the formula body line. These are the files of the first run of the
  deep-sleep benchmark of 5 December 2026, with the short hashes the scoring session gave there:
  `89ca6e0a`, `bace90dc`, `84e7840c`, `09b1d181`, `e77b55e9`, `6491a5ef`, `f083c8a8`, `311f82cb`; the
  formula body line is the plain mean of the heart formula and the oximeter formula.
- **The EEG formula** is not read. The scoring session read it on these nights before and reads it no
  further. If that session holds the kappa of each night from its earlier read, the interval and the
  quartiles are computed from those stored values and reported as such. If not, the paper says that the
  EEG formula has no interval.
- **The nights.** The 994 labelled nights of the PhysioNet/Computing in Cardiology Challenge 2018, one night
  per person.
- **The figures**, for each stager, by `reproducibility/evaluation/score.py` of this repository:
  1. pooled four-class kappa over all scored epochs, which must equal the published figure;
  2. its central 95 % over nights drawn again 2,000 times with replacement (2.5th and 97.5th percentile of
     the pooled kappa of the drawn nights);
  3. kappa of each night: the quartiles over nights, and the share of nights below 0.2;
  4. recall of each class with the same interval.

## The check before the figures

Figure 1 is known. A pooled kappa other than the published one, to the printed digits, stops that stager as
a wrong folder.

## What I expect

With 994 nights the interval of a pooled kappa will be about 0.015 to 0.02 wide on each side for the heart,
strap and oximeter stagers and somewhat narrower for the EEG stagers. I expect the per-night median below
the pooled figure for every stager, and a wide spread over nights: lower quartile under 0.45 for every
stager that is not an EEG stager.

## What follows

Nothing is chosen by this read and no model changes. The intervals and quartiles are added to the README,
the model cards and the main tables of the papers, whatever they are. Where two published stagers were
called different or equal on their point figures alone, the sentence is checked against the paired
intervals the papers already hold; a sentence that the intervals do not carry is corrected.

## The read

One pass over stored posteriors, by the scoring session, which builds no model. Only pooled figures and
quartiles leave it; no value of a single night. The result is written as
`2026-12-06-intervals-released-lines.result.md` in this folder, with its own time stamps.
