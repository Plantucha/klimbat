# Licences of the data, and what each permits

This page is a reader's guide, not legal advice. The licence text at each record is what counts; read it
before you use a corpus. The records and the citations each corpus asks for are in
[`ATTRIBUTION.md`](../../ATTRIBUTION.md) and in the reference lists of the papers.

## The open corpora of the fits

| Corpus | Licence | What I did under it |
|---|---|---|
| Haaglanden HMC sleep staging database | CC BY 4.0 | fitted models, released the weights with attribution |
| iSLEEPS, first and second release | CC BY 4.0 | the same |
| COVISleep | CC BY 4.0 | the same |
| AAUWSS wearable sleep study | CC BY 4.0 | the same |
| Mobile sleep lab | CC BY 4.0 | the same |
| MIT-BIH polysomnographic database | ODC-By 1.0 | the same |
| UCD sleep apnoea database | ODC-By 1.0 | the same; one recording is downloaded by `examples/one_night.py` |
| CAP sleep database | ODC-By 1.0 | the same |
| DOD-H, the Dreem Open Dataset of healthy adults | MIT (data record) | the same |
| ANPHY-Sleep | CC0 1.0 | the same |
| Surrey cEEGrid sleep data set | CC0 | the same |
| BOAS, the Bitbrain Open Access Sleep dataset | CC0 | the same |

| Licence | In short |
|---|---|
| **CC BY 4.0** | You may copy, share and adapt the data, also commercially, if you give credit, link the licence and say what you changed. |
| **ODC-By 1.0** | You may copy, share and adapt the database, also commercially, if you attribute it as the licence says. |
| **MIT** | You may use, copy and change the material, also commercially, if you keep the copyright and licence notice. |
| **CC0** | The authors waived their rights. No condition applies. Citing them is good practice, and I ask you to. |

What this repository contains of these corpora: **nothing**. No recording, no prepared night and no input
table is here. The SHA-256 lists in `loader/expected/` hold file names, which are the record names of
the corpora, and checksums.

## The test data

| Data | Terms | What is published |
|---|---|---|
| "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 | ODC-By 1.0 | scores over all 994 labelled nights; no recording |
| Sleep-EDF Expanded, the sleep-cassette recordings (Section 4.8 of the EEG paper) | ODC-By 1.0 | scores over all 153 recordings; no recording |
| Sleep Heart Health Study, MESA sleep exam, MrOS sleep visit | data-use agreement with the National Sleep Research Resource | figures of the pool and of each whole cohort; no value of a night |
| Cleveland Family Study | the same, and **non-commercial use only** | figures of the pool and of each whole cohort; no value of a night |
| A credentialed wrist-device set | PhysioNet credentialed access, data-use agreement | figures of the pool and of each whole cohort; no value of a night |

No model here was fitted on any of these. No per-night value of a restricted cohort is published. A reader
who wants to repeat a restricted evaluation must apply for the same agreement.

## The licences of this repository

Code: Apache-2.0. Weights, coefficient tables, papers and figures: CC BY 4.0. If you redistribute the
weights, keep `ATTRIBUTION.md` with them.
