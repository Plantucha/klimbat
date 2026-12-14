# Pre-statements

A pre-statement is the text I write before a scoring read: what is read, on which nights, with which files,
what I expect, and what follows from each outcome. This folder holds the pre-statements written from
6 December 2026 on, each with time stamps that a reader can check, and the result of each read with its own
time stamps.

The pre-statements of the earlier runs are summarised in [`RUN-RECORD.md`](../RUN-RECORD.md) and in
Appendix A of each paper. They were not stamped, and their dates rest on my word.

## The order

1. I write `DATE-name.md`, stamp it, and commit and push the text with its stamps.
2. Only then the scoring session runs the read. That session builds no model, and it is the only one that
   loads the labels of the test nights.
3. I write `DATE-name.result.md` with the figures as they fell, stamp it, and commit and push it.

A text is never edited after its stamp. A correction is a new file with its own stamps, and the first file
stays.

**Texts from 12 December 2026 on.** A text of that date or later was stamped before its read, and it was
pushed to this repository together with its result, in one push, not before the read. For these texts the
order of step 1 and step 2 rests on the time stamps alone, and each of their results says so. The stamps
were made for that: they do not depend on the date of a push.

## The stamps

Only the SHA-256 of a file leaves the machine. Each file gets three stamps.

| File | What it is | Whom you trust |
|---|---|---|
| `NAME.digicert.tsr`, `NAME.sectigo.tsr` | A signed statement of a time stamp service (RFC 3161): a file with this SHA-256 existed at this time. | either of two companies that do not depend on each other |
| `NAME.ots` | An OpenTimestamps proof: the hash is tied into a transaction of the Bitcoin chain. | no company; the chain |

The Bitcoin proof needs some hours until a block holds it. Until then the proof file names the calendar
servers that hold the hash; a later commit replaces it with the complete proof. The two service stamps are
complete at once.

## Check them

```bash
python pre-statements/stamp.py verify
```

This needs Python 3 and the `openssl` program, and no network. For each text it checks that the two service
stamps are signed by the services and belong to the text as it is in the repository, and prints their
times. It reads the organization in the certificate that signed each stamp: a text passes only with verified
stamps of two different organizations, each under the file name pinned to it, so two stamps of one company
do not pass. For the Bitcoin proof it parses the whole proof file, runs every operation of the proof from
the SHA-256 of the text, refuses a byte after the end of the proof, and says whether the proof names a
block. The block itself is checked with the OpenTimestamps client, which asks a Bitcoin node or a block
explorer:

```bash
pip install opentimestamps-client
ots verify pre-statements/NAME.md.ots
```

The same checks by hand, without my script:

```bash
openssl ts -verify -data pre-statements/NAME.md -in pre-statements/NAME.md.digicert.tsr -CApath /etc/ssl/certs
openssl ts -reply -in pre-statements/NAME.md.digicert.tsr -text
```

## What a stamp proves, and what it does not

A stamp proves that the text existed, word for word, at the stamped time. With the stamp of the result it
proves that the pre-statement is older than the result text. `stamp.py verify` makes that comparison: it
fails unless every stamp of a result text is later than every stamp of its pre-statement. A note takes no
part in it; each note says whether it was written before or after the read.

It does not prove that no figure existed before the pre-statement. That rests on the separation of the two
sessions and on the scoring session's own record of when it ran. A reader who doubts that separation is not
answered by a time stamp.

## The texts

| Text | Read | State |
|---|---|---|
| [`2026-12-06-strap-oximeter-pair.md`](2026-12-06-strap-oximeter-pair.md) | The strap line and the oximeter line as a pair, on the 994 clinic nights | read; [result](2026-12-06-strap-oximeter-pair.result.md): kappa 0.5388 |
| [`2026-12-06-intervals-released-lines.md`](2026-12-06-intervals-released-lines.md), [note 1](2026-12-06-intervals-released-lines.note-1.md) | Intervals and per-night quartiles of the released stagers | read; [result](2026-12-06-intervals-released-lines.result.md) |
| [`2026-12-06-nights-scored-alone.md`](2026-12-06-nights-scored-alone.md) | The heart, strap, oximeter and body lines with every night scored alone, not in padded batches | read; [result](2026-12-06-nights-scored-alone.result.md): 0.002 to 0.003 below the batched figures |
| [`2026-12-06-restricted-cohorts-oximeter-body.md`](2026-12-06-restricted-cohorts-oximeter-body.md), [note 1](2026-12-06-restricted-cohorts-oximeter-body.note-1.md) | The released oximeter and body lines on five restricted cohorts, batched and with every night scored alone | read; [result](2026-12-06-restricted-cohorts-oximeter-body.result.md): on the pool the body line is 0.0025 below its heart member |
| [`2026-12-07-restricted-cohorts-heart-strap.md`](2026-12-07-restricted-cohorts-heart-strap.md), [note 1](2026-12-07-restricted-cohorts-heart-strap.note-1.md), [note 2](2026-12-07-restricted-cohorts-heart-strap.note-2.md) | The released heart and strap lines, with their waveform networks, on five restricted cohorts, every night scored alone | read; [result](2026-12-07-restricted-cohorts-heart-strap.result.md): on the pool the heart line is 0.0166 below its feature member |
| [`2026-12-08-beat-quality-step-repair.md`](2026-12-08-beat-quality-step-repair.md), [note 1](2026-12-08-beat-quality-step-repair.note-1.md), [note 2](2026-12-08-beat-quality-step-repair.note-2.md) | A repaired beat quality step (every figure of a beat read at its own position; the limit of the extreme-value term in time, not in samples) under the released heart and strap feature networks, on five restricted cohorts and the 994 clinic nights | read; [result](2026-12-08-beat-quality-step-repair.result.md): no set falls by more than 0.003, so the repaired step is taken for the heart feature tables; on MrOS the feature member rises by 0.0140; two service stamps; the Bitcoin proof was begun later the same day |
| [`2026-12-08-waveform-difference-four-cohorts.md`](2026-12-08-waveform-difference-four-cohorts.md) | The heart line minus its feature member on the pool of four restricted cohorts, without MrOS, from the posteriors of the read of 7 December | [result](2026-12-08-waveform-difference-four-cohorts.result.md): −0.0072 (−0.0092 to −0.0054), as expected; two service stamps; the Bitcoin proof was begun later the same day |
| [`2026-12-08-not-scored-limit.md`](2026-12-08-not-scored-limit.md) | A higher limit for the not-scored marker (measured share of an epoch under 0.25 and under 0.50) for the heart feature member, from the posteriors of the read of 7 December | [result](2026-12-08-not-scored-limit.result.md): no higher limit is recommended; the marker would lower the clinic figure by at most 0.011, not raise it; [note 1](2026-12-08-not-scored-limit.note-1.md): the count without labels, and one model run before the read; two service stamps; the Bitcoin proof was begun later the same day |
| [`2026-12-12-kappa-by-apnoea-severity.md`](2026-12-12-kappa-by-apnoea-severity.md) | Kappa of the oximeter, heart, strap and body lines by band of apnoea severity, on five restricted cohorts, from the posteriors of the reads of 6 and 7 December | read; [result](2026-12-12-kappa-by-apnoea-severity.result.md): inside the cohorts, kappa on nights with an index of 30 and over is 0.043 to 0.053 below kappa on nights under 5, for every line |
| [`2026-12-13-kappa-by-sex-and-age.md`](2026-12-13-kappa-by-sex-and-age.md) | Kappa of the same four lines by sex and by age, on the same nights and posteriors | read; [result](2026-12-13-kappa-by-sex-and-age.result.md): inside the cohorts, kappa on the nights of women is 0.032 to 0.053 above that of men, and kappa at 65 and over is 0.047 to 0.068 below that under 65, for every line |
| [`2026-12-13-night-statistics-clinic-set.md`](2026-12-13-night-statistics-clinic-set.md) | The figures of a sleep report (seven quantities) and the tables of confusions of nine released stagers, on the 994 clinic nights, with the script and the protocol of [`benchmarks/night-statistics`](../benchmarks/night-statistics/README.md) | read; [result](2026-12-13-night-statistics-clinic-set.result.md): every stager is below a constant guess for the total sleep time of a night (mean error of 22 to 48 minutes), and no stager is below it for the sleep onset latency |
| [`2026-12-13-published-heart-stager-same-nights.md`](2026-12-13-published-heart-stager-same-nights.md), [note 1](2026-12-13-published-heart-stager-same-nights.note-1.md) | A published heart-rate stager (SleepECG 1.0.0, as shipped) and the released heart and strap lines on the same nights of four restricted cohorts that neither side was fitted on, three classes, also by band of apnoea severity | read; [result](2026-12-13-published-heart-stager-same-nights.result.md): on the pool the strap line is 0.024 above the stager and the heart line 0.081, but the stager reached kappa 0.55 on its authors’ test nights against the documented 0.70, and the cohorts disagree: the stager is 0.14 above the strap line in MrOS and 0.20 to 0.25 below it in SHHS visit 1 and CFS |
