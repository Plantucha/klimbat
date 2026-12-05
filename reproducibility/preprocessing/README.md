# Preprocessing

The preprocessing code is not copied into this folder. It is in [`loader/`](../../loader/):

| What | Where |
|---|---|
| The chain from a recording to a model input, and the command of every table | [`loader/README.md`](../../loader/README.md) |
| Every corpus: source, licence, channels, time base, labels, exclusions | [`loader/CORPORA.md`](../../loader/CORPORA.md) |
| One conversion script per corpus format | [`loader/prep/`](../../loader/prep/) |
| The measurements themselves (windows, bands, rules) | [`features/`](../../features/) |
| Checksums of what I got, and the comparison with the fit | [`loader/expected/README.md`](../../loader/expected/README.md) |

`reproduce.py --data DIR` runs these for the corpora of one paper.