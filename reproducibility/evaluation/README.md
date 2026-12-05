# Evaluation

[`score.py`](score.py) scores a stager's output against the human stages: kappa over all epochs, its
interval over nights drawn again, per-night kappa, recall and precision per class, and the confusion table.

Try it on the one public night of the example:

```bash
python examples/one_night.py
python reproducibility/evaluation/score.py examples/cache/ucddb examples --tag oxy1
```

That night was in the fit of the formula, so its score says nothing about an unseen night. It shows the
scorer at work.

The figures in the papers came from the scoring session's own code, on data that this repository does not
hold. `score.py` follows the definitions the papers give.