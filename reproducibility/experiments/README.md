# Experiments

| What | Where |
|---|---|
| Every table and figure of every paper, and what it rests on | [`tables.yaml`](tables.yaml) |
| The fit scripts and the command of every released model | [`fit/README.md`](../../fit/README.md) |
| What each numbered choice in the code fixed, and why | [`RUN-RECORD.md`](../../RUN-RECORD.md) |
| Every run, failed runs included | the run ledger at the end of each paper |

The fit scripts read the input tables that [`loader/`](../../loader/) builds. A fit needs a graphics card
and is not bit-reproducible between machines.