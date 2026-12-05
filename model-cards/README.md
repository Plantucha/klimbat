# Model cards

One card for each family of models. A card says in one page what the papers say in many: what the model
predicts, what it needs, what it was fitted and tested on, where it fails, and what its output does not mean.

| Card | Models |
|---|---|
| [EEG](eeg.md) | EEG network line, EEG formula, smallest EEG network |
| [Heart](heart.md) | heart line, strap line, heart formula |
| [Oximeter](oximeter.md) | oximeter line, oximeter formula |
| [Body](body.md) | the plain average of the heart and oximeter lines |

Three things are true of every model here.

- **Output.** One of four stages for every 30 seconds: wake, light sleep (N1 and N2 together), deep sleep
  (N3), REM. As four probabilities that sum to 1; the stage is the largest. No model here separates N1
  from N2.
- **Target.** The stage that a trained person gave to the same 30 seconds in a sleep laboratory. Two
  trained people do not fully agree with each other, so a kappa of 1 is not reachable.
- **Not a medical device.** No model here diagnoses or treats any condition. See
  [`DISCLAIMER.md`](../DISCLAIMER.md).

A value that was not measured is NaN in every input table, never zero. What each model does with it is in
its card, and [`tests/missing_signal.py`](../tests/missing_signal.py) checks the oximeter and heart input
code on synthetic nights.
