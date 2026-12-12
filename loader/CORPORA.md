# The corpora, one by one

For each open corpus of the fits: where it comes from, what may be done with it, which recordings and
channels are read, how time and labels are placed, and what comes out. The rules that hold for every
corpus come first.

Get each corpus from its own record, under its own licence. Nothing of any corpus is in this repository.
The counts of nights per table, every refused night with its reason, and the checksums are in
[`expected/README.md`](expected/README.md); that file is written by the run that checked this code.

## Rules for every corpus

**Epochs and labels.** An epoch is 30 seconds. The human scorer's grid wins: epoch 0 starts where the
scorer's first epoch starts, and every signal is cut from that instant. Where the annotation carries
clock times or onsets, an epoch is placed by its time, never by its row number. Stages map to four
classes with one function for all corpora: wake = 0; N1, N2, stages 1 and 2 = light = 1; N3, stages 3 and
4 = deep = 2; REM = 3. Movement time, artefact, lights-on and unscored epochs are −1. An epoch with −1 has
inputs but takes no part in a fit or a score.

**Signals.** One ECG lead and one chest effort belt are kept at the rate of the recording, in its unit;
the heart code does not depend on the unit. Blood oxygen and pulse rate become one value a second. Where
a conversion script makes that value it is the mean of the second; where `build-cache.mjs` reads the
recording itself (UCD, CAP, BOAS) it is the median of the second. The scripts say which.

**Not measured.** Blood oxygen outside 50 to 100 % is not a measurement, and pulse rate outside 30 to 200
per minute is not: both become NaN. An EEG sample within 0.1 % of a physical limit of its channel is NaN.
No gap is filled, and no value is set to zero. A signal that a recording lacks has no file, and its
columns in the table are NaN.

**No filter in the conversion.** The scripts in `prep/` convert; they do not filter. The band limits and
windows of each measurement are in the feature code (`features/`). Where a script changes the rate, the
corpus section says so.

**Refused nights.** The loader refuses a night when blood oxygen is measured on less than half of it (for
the oximeter table), when it has no ECG lead or fewer than 10 beats are found (for the heart tables), when
a waveform rate is not a whole number, or when the corpus section names another reason. A refused night
gets a `.json` with the reason.

**Rates.** A rate within one millionth of a whole number is that whole number. Any other rate is kept as
it is for the per-second values, and refused for the beat detector.

**Output.** As described in [`README.md`](README.md): prepared night, then table.

---

## Haaglanden HMC sleep staging database (`hmc`)

| | |
|---|---|
| Source | PhysioNet, `physionet.org/content/hmc-sleep-staging`; the folder `recordings` |
| Licence | CC BY 4.0 |
| Population | patients of a sleep clinic, one night each |
| Used for | EEG, heart |
| Script | `prep/hmc.py <recordings dir> <out>`; EEG: `prep/eeg.py hmc …` |
| Recordings | every `SNxxx.edf` that has its `SNxxx_sleepscoring.txt` |
| Channels | ECG: the channel labelled `ECG`, at its own rate. No belt, no blood oxygen. EEG: `EEG F4-M1` (`fm`) |
| Labels | rows `Sleep stage W|N1|N2|N3|R` of 30 s, AASM, one scorer; placed by their onset in seconds from the start of the EDF |

## DOD-H, the Dreem Open Dataset of healthy adults (`dodh`)

| | |
|---|---|
| Source | Zenodo, doi:10.5281/zenodo.15900394 |
| Licence | MIT (data record) |
| Population | healthy adult volunteers |
| Used for | heart |
| Script | `prep/dodh.py <dodh dir> <out>` (needs h5py) |
| Recordings | every `.h5` file |
| Channels | ECG: `/signals/emg/ECG`, one lead, 250 Hz. No blood oxygen |
| Labels | `/hypnogram`, one value per 30 s; the published consensus of five scorers |

## MIT-BIH polysomnographic database (`slpdb`)

| | |
|---|---|
| Source | PhysioNet, `physionet.org/content/slpdb` |
| Licence | ODC-By 1.0 |
| Used for | heart |
| Script | `prep/slpdb.py <slpdb dir> <out>` (needs wfdb) |
| Recordings | every record with an `.st` annotation file |
| Channels | ECG, 250 Hz. Effort belt where the record has one (`Resp (chest|abdominal|abdomen|sum)`). Blood oxygen (`SO2`) on some records, as the mean of each second |
| Labels | the first token of each `.st` note, one per 30 s: `W 1 2 3 4 R MT`; Rechtschaffen and Kales, one scorer |

## UCD sleep apnoea database (`ucddb`)

| | |
|---|---|
| Source | PhysioNet, `physionet.org/content/ucddb`; files `https://physionet.org/files/ucddb/1.0.0/` |
| Licence | ODC-By 1.0 |
| Population | adults with suspected sleep apnoea, 25 nights |
| Used for | EEG, heart, oximeter |
| Script | none for heart and oximeter: `build-cache.mjs --cohort ucddb --dir <folder>` reads `ucddbNNN.rec` (an EDF file) and `ucddbNNN_stage.txt`. EEG: `prep/eeg_central.py ucddb …` |
| Channels | blood oxygen: label `SpO2` or `SaO2`; pulse rate: `Pulse`; ECG: `ECG`; belt: the rib-cage channel; EEG: C4-A1 (`c`) |
| Labels | one code per line, one line per 30 s from the start of the recording: 0 wake, 1 REM, 2 and 3 light, 4 and 5 deep, 6 and 7 not scored |
| Known difference | Two tables of this corpus are older than the last corrections of the code. The oximeter table differs from the fit's in 277 of 5,321,984 cells (pulse columns of 19 nights), by at most 2.4e-10. In the heart table one night of 25 differs: 163 of its 225,504 cells by more than 0.001. Every other night is equal bit for bit. Numbers in `expected/README.md` |

## CAP sleep database (`capslpdb`)

| | |
|---|---|
| Source | PhysioNet, `physionet.org/content/capslpdb` |
| Licence | ODC-By 1.0 |
| Population | healthy adults and several sleep disorders |
| Used for | EEG, heart, oximeter |
| Script | none for heart and oximeter: `build-cache.mjs --cohort capslpdb` reads `<id>.edf` and `<id>.txt`. EEG: `prep/eeg_central.py capslpdb …` |
| Channels | blood oxygen: label `SpO2` or `SaO2`, where the EDF has it; pulse rate: `HR`, `Pulse` or `PR`; ECG: the channel whose label holds `ecg`. Where a recording has an ECG and no pulse channel, the pulse rate is taken from the ECG beats. A night with an ECG and no blood oxygen is kept as a heart-only night. EEG: C4-A1 (`c`) |
| Labels | rows of `<id>.txt` whose event starts with `SLEEP-`: `W S1 S2 S3 S4 R REM`, `MT` not scored. Placed by clock time against the start of the EDF. Some nights are scored on a grid that starts 1 to 20 s after the EDF; the signals are shifted once onto that grid. A night whose stage rows do not share one grid is refused |

## iSLEEPS, first and second release (`isleeps`, `isleeps2`)

| | |
|---|---|
| Source | first release: Zenodo, doi:10.5281/zenodo.14873844. Second release: figshare, doi:10.6084/m9.figshare.29253068.v2 |
| Licence | CC BY 4.0 |
| Population | stroke patients, clinical recordings |
| Used for | `isleeps`: EEG, heart, oximeter. `isleeps2`: EEG, heart |
| Script | `prep/isleeps.py <dir> <out>` for both; EEG: `prep/eeg.py isleeps|isleeps2 …` |
| Recordings | `isleeps` is subjects SN1 to SN40 of the first release. `isleeps2` is subjects SN41 to SN100 of the second release: give the script a folder that holds only those 60 |
| Channels | 256 Hz. ECG: `ECG 2`; belt: `Thorax`; blood oxygen: `SPO2`; pulse rate: `Pulse` (both as the mean of each second). EEG: `isleeps` central, `C4:M1` or `C4:A1` (`c`); `isleeps2` frontal, `F4:M1` or `F4:A1` (`fm`), and the same central one (`c`) |
| Labels | `SNx.xlsx`, sheet `Sleep profile`: one row per 30 s with `Wake N1 N2 N3 N4 REM Movement A`. The dates are anonymised, so recording and labels are aligned by time of day; the night starts at the first label row at or after the start of the EDF |

## COVISleep (`covisleep`)

| | |
|---|---|
| Source | Zenodo, doi:10.5281/zenodo.10527276; `raw_edfs.zip` and `annotations.zip`, read in place |
| Licence | CC BY 4.0 |
| Population | long COVID and chronic insomnia |
| Used for | heart, oximeter |
| Script | `prep/covisleep.py <dir> <out>` |
| Channels | ECG: `ECG`; belt: `Inductance Thora`; blood oxygen: `Saturation`, or `SpO2 B-B` where that is absent; pulse rate: `Pulse` |
| Labels | `cleaned_csv/<id>_Hypnogramme.csv`: a time and a stage per row; placed by time of day against the start of the EDF; an epoch with no row is −1 |
| A flaw of the fit | Eight nights store the ECG at 199.7 or 199.9 Hz. The fits gave the beat detector the rounded rate, 200 Hz, so the beat times of those nights run up to 0.15 % fast: about 40 seconds at the end of 8 hours. The code now refuses such a night. `--fit-rate` repeats the rounding and gives the fit's tables for those eight nights bit for bit. A new fit should leave the nights out or resample them |

## Mobile sleep lab (`msl`)

| | |
|---|---|
| Source | Zenodo, doi:10.5281/zenodo.14020530 |
| Licence | CC BY 4.0 |
| Population | 15 healthy adults, two nights in a conventional laboratory and two in a mobile one |
| Used for | heart |
| Script | `prep/msl.py <dir> <out>` |
| Channels | ECG: `ECG`, at its own rate. No belt, no blood oxygen |
| Labels | `SleepStaging.csv`, a wide sheet with five columns per recording; stages `WK N1 N2 N3 REM`; placed by time stamp against the start of the EDF, never by row order |

## AAUWSS wearable sleep study (`aauwss`)

| | |
|---|---|
| Source | Zenodo, doi:10.5281/zenodo.16919071; `AAUWSS.zip`, read in place |
| Licence | CC BY 4.0 |
| Used for | heart, oximeter |
| Script | `prep/aauwss.py <AAUWSS.zip> <out>` |
| Recordings | a subject recorded in several EDF parts gives one night per part; a part with fewer than 60 epochs is left out. The `.pkl` members of the zip are never opened |
| Channels | ECG and belt from the EDF. **Blood oxygen and pulse rate come from the transcutaneous CO2 monitor, one value a second, not from a finger oximeter** |
| Labels | the workbooks of manual annotations; placed by absolute time stamp on a 30 s grid |

## ANPHY-Sleep (`anphy`)

| | |
|---|---|
| Source | OSF, `osf.io/r26fh` |
| Licence | CC0 1.0 |
| Population | healthy adults, 29 nights of high-density EEG |
| Used for | EEG, heart |
| Script | `prep/anphy_surrey.py anphy <dir> <out>`; EEG: `prep/eeg.py anphy …` |
| Channels | ECG = `ECG1` − `ECG2`, recorded at 1000 Hz and **averaged four samples to one, to 250 Hz**. EEG: F4 − TP9 (`fm`; TP9 is the left mastoid site, the file has no M1 label) and F3 − F4 (`ff`), averaged to 250 Hz in the same way |
| Labels | rows `<stage> <start in seconds> 30` from the start of the EDF; `W N1 N2 N3 R`; `L` (lights on) is not scored |

## Surrey cEEGrid sleep data set (`surrey`)

| | |
|---|---|
| Source | OpenNeuro, doi:10.18112/openneuro.ds005207.v1.0.0 |
| Licence | CC0 |
| Population | healthy adults; the 20 nights that have a laboratory recording |
| Used for | EEG, heart |
| Script | `prep/anphy_surrey.py surrey <dir> <out>` (needs scipy); EEG: `prep/eeg.py surrey …` |
| Channels | ECG: `ECG II` as named in `channels.tsv`, 256 Hz, from the EEGLAB `.set` and `.fdt` files. EEG: `F4:A1` or `F4:M1` (`fm`); a night with neither is left out |
| Labels | `*PSGScoring_events.tsv`: onset, duration, code; 1 wake, 2 REM, 3 N1, 4 N2, 5 N3; 6 to 9 not scored |

## BOAS, the Bitbrain Open Access Sleep dataset (`boas`, `boashb`, `boaspsg`)

| | |
|---|---|
| Source | OpenNeuro, doi:10.18112/openneuro.ds005555.v1.1.3 |
| Licence | CC0 |
| Population | adults; 128 nights, each recorded by a laboratory system and an EEG headband at the same time |
| Used for | EEG, oximeter |
| Script | none for the oximeter: `build-cache.mjs --cohort boas`. EEG: `prep/eeg.py boas <dir> - <out root>`, then `--cohort boaspsg` (laboratory recording) or `--cohort boashb` (headband) |
| Channels | blood oxygen: `PSG_SPO2` of the laboratory recording; a recording without that channel is refused for the oximeter table. `PSG_PULSE` is not read: its unit is given as unknown and its values are not a plausible pulse rate, so the pulse columns of this corpus are NaN. EEG, laboratory: `PSG_F4` (`fm`) and `PSG_F3` − `PSG_F4` (`ff`). EEG, headband: `HB_1` (`fm`), `HB_2` (`fm2`) and `HB_1` − `HB_2` (`ff`) |
| Labels | column `stage_hum` of `…acq-psg_events.tsv`, placed by its onset: 0 wake, 1 and 2 light, 3 deep, 4 REM, 8 not scored. It is the stage at least two of three human scorers gave. The column `stage_ai` is never read |
| Compared with the fit | every table equal bit for bit; 64 of the 128 recordings have no usable blood-oxygen channel and are refused, as in the fit |

---

## The test data

The open test set is the labelled half of "You Snooze, You Win", the PhysioNet/Computing in Cardiology
Challenge 2018 (ODC-By 1.0, doi:10.13026/1q9b-ge17): 994 nights. The session that built the models never
loaded its labels; a separate session scored it.

Its reader is in the loader as corpus `challenge`; `--dir` is the folder `training` of the set, and
`--no-labels` builds the tables without opening a stage file. This version builds seven of its tables:

```bash
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks spo2,pulse --tag oxy1 --harmonize
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks ecg-hrv,ecg-delta --tag ecg2r
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks resp --tag rsp
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks sec1hz-e --tag e70
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks sec1hz --tag u54 --harmonize
python3 loader/prep/eeg_challenge.py /data/challenge-2018/training eeg
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks eeg --tag l72 --eeg-dir eeg --eeg-deriv fm
node loader/build-cache.mjs --cohort challenge --dir /data/challenge-2018/training --cache cache \
     --blocks sec1hz-g --tag g72 --eeg-dir eeg --eeg-deriv fm
```

`prep/eeg_challenge.py` writes the frontal-to-mastoid EEG of each night (F4-M1, or F3-M2 where a record has no
F4-M1). It opens the header and the signal file of a record and no other file. Its series equal the series the
scoring's EEG tables were built from on 994 of 994 nights, in every sample (list `expected/eeg-challenge.sha256`).

The set has no pulse channel: the pulse columns of `oxy1` come from the beats of the ECG lead. I built the seven
tables for all 994 nights with `--no-labels` and compared them with the tables the scoring session read:
994 of 994 equal in every cell, for each table (`oxy1` on the 256 columns this code writes). No night was
refused. Their checksums are in the seven lists `expected/table-*-challenge.sha256` (`o1` is `oxy1`, `h1` is
`ecg2r`, `h2` is `rsp`, `h3` is `e70`, `o2` is `u54`, `e1` is `l72`, `e2` is `g72`). Those lists hold the
tables only and no label file. The reading of the stage files is tested on a made-up record
([`tests/clinic_set_reader.py`](../tests/clinic_set_reader.py)). The scoring session also ran it on the real
stage files and compared its labels with the labels the scoring read: equal on 994 of 994 nights, in every
epoch. I did not run that comparison myself, because my session loads no label of this set. The waveform input of this set is built by
[`reproducibility/clinic_waves.py`](../reproducibility/clinic_waves.py), which opens the header and the signal file of a record and no annotation file.

The restricted research cohorts are named in [`ATTRIBUTION.md`](../ATTRIBUTION.md). Their loaders are not
published, and no per-night value of them is.
