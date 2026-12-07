# What the loader gives, and how it compares with the fit

I ran `loader/build-cache.mjs` on every night of every open corpus and compared each table with the table the fit had read.
A night is *equal* when every cell of every column has the same bits. The fit tables hold the columns this code writes, and for two tags some more that no released model reads (see `../README.md`).

**In all: 4895 tables of nights compared, 4875 equal bit for bit, 20 different; 618,520,533 cells compared, 177,543 different.**

| table | corpus | job | nights written | refused | equal to the fit | different | refused in both | only in the fit | columns | cells different | largest difference |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `ecg2r` heart | AAUWSS | `h1-aauwss` | 16 | 0 | 16 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | ANPHY-Sleep | `h1-anphy` | 29 | 0 | 29 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | CAP sleep | `h1-capslpdb` | 103 | 5 | 103 | 0 | 5 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | COVISleep | `h1-covisleep` | 89 | 0 | 89 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | DOD-H | `h1-dodh` | 25 | 0 | 25 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | Haaglanden HMC | `h1-hmc` | 150 | 1 | 150 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | iSLEEPS, first release | `h1-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | iSLEEPS, second release | `h1-isleeps2` | 60 | 0 | 60 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | Mobile sleep lab | `h1-msl` | 60 | 0 | 60 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | MIT-BIH polysomnographic | `h1-slpdb` | 16 | 0 | 16 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | Surrey cEEGrid | `h1-surrey` | 20 | 0 | 20 | 0 | 0 | 0 | 261 | 0 | 0 |
| `ecg2r` heart | UCD sleep apnoea | `h1-ucddb` | 25 | 0 | 24 | 1 | 0 | 0 | 261 | 177,266 | 0.941 |
| `rsp` breathing | AAUWSS | `h2-aauwss` | 16 | 0 | 16 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | ANPHY-Sleep | `h2-anphy` | 29 | 0 | 29 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | CAP sleep | `h2-capslpdb` | 103 | 5 | 103 | 0 | 5 | 0 | 96 | 0 | 0 |
| `rsp` breathing | COVISleep | `h2-covisleep` | 89 | 0 | 89 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | DOD-H | `h2-dodh` | 25 | 0 | 25 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | Haaglanden HMC | `h2-hmc` | 151 | 0 | 151 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | iSLEEPS, first release | `h2-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | iSLEEPS, second release | `h2-isleeps2` | 60 | 0 | 60 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | Mobile sleep lab | `h2-msl` | 60 | 0 | 60 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | MIT-BIH polysomnographic | `h2-slpdb` | 16 | 0 | 16 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | Surrey cEEGrid | `h2-surrey` | 20 | 0 | 20 | 0 | 0 | 0 | 96 | 0 | 0 |
| `rsp` breathing | UCD sleep apnoea | `h2-ucddb` | 25 | 0 | 25 | 0 | 0 | 0 | 96 | 0 | 0 |
| `e70` heart, per second | AAUWSS | `h3-aauwss` | 16 | 0 | 16 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | ANPHY-Sleep | `h3-anphy` | 29 | 0 | 29 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | CAP sleep | `h3-capslpdb` | 103 | 5 | 103 | 0 | 5 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | COVISleep | `h3-covisleep` | 89 | 0 | 89 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | DOD-H | `h3-dodh` | 25 | 0 | 25 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | Haaglanden HMC | `h3-hmc` | 150 | 1 | 150 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | iSLEEPS, first release | `h3-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | iSLEEPS, second release | `h3-isleeps2` | 60 | 0 | 60 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | Mobile sleep lab | `h3-msl` | 60 | 0 | 60 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | MIT-BIH polysomnographic | `h3-slpdb` | 16 | 0 | 16 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | Surrey cEEGrid | `h3-surrey` | 20 | 0 | 20 | 0 | 0 | 0 | 91 | 0 | 0 |
| `e70` heart, per second | UCD sleep apnoea | `h3-ucddb` | 25 | 0 | 25 | 0 | 0 | 0 | 91 | 0 | 0 |
| `oxy1` oximeter | AAUWSS | `o1-aauwss` | 14 | 2 | 14 | 0 | 2 | 0 | 256 | 0 | 0 |
| `oxy1` oximeter | BOAS | `o1-boas` | 64 | 64 | 64 | 0 | 64 | 0 | 256 | 0 | 0 |
| `oxy1` oximeter | CAP sleep | `o1-capslpdb` | 103 | 5 | 103 | 0 | 5 | 0 | 256 | 0 | 0 |
| `oxy1` oximeter | COVISleep | `o1-covisleep` | 89 | 0 | 89 | 0 | 0 | 0 | 256 | 0 | 0 |
| `oxy1` oximeter | iSLEEPS, first release | `o1-isleeps` | 37 | 1 | 37 | 0 | 1 | 0 | 256 | 0 | 0 |
| `oxy1` oximeter | UCD sleep apnoea | `o1-ucddb` | 25 | 0 | 6 | 19 | 0 | 0 | 256 | 277 | 2.33e-10 |
| `u54` oximeter, per second | AAUWSS | `o2-aauwss` | 16 | 0 | 16 | 0 | 0 | 0 | 61 | 0 | 0 |
| `u54` oximeter, per second | BOAS | `o2-boas` | 104 | 24 | 104 | 0 | 24 | 0 | 61 | 0 | 0 |
| `u54` oximeter, per second | CAP sleep | `o2-capslpdb` | 103 | 5 | 103 | 0 | 5 | 0 | 61 | 0 | 0 |
| `u54` oximeter, per second | COVISleep | `o2-covisleep` | 89 | 0 | 89 | 0 | 0 | 0 | 61 | 0 | 0 |
| `u54` oximeter, per second | iSLEEPS, first release | `o2-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 61 | 0 | 0 |
| `u54` oximeter, per second | UCD sleep apnoea | `o2-ucddb` | 25 | 0 | 25 | 0 | 0 | 0 | 61 | 0 | 0 |
| `l72` EEG | ANPHY-Sleep | `e1-anphy` | 28 | 1 | 28 | 0 | 1 | 0 | 36 | 0 | 0 |
| `l72` EEG | ANPHY-Sleep (`ff`) | `e1-anphy.ff` | 28 | 1 | 28 | 0 | 1 | 0 | 36 | 0 | 0 |
| `l72` EEG | BOAS, headband | `e1-boashb` | 128 | 0 | 128 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | BOAS, headband (`ff`) | `e1-boashb.ff` | 128 | 0 | 128 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | BOAS, headband (`fm2`) | `e1-boashb.fm2` | 128 | 0 | 128 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | BOAS, laboratory | `e1-boaspsg` | 128 | 0 | 128 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | BOAS, laboratory (`ff`) | `e1-boaspsg.ff` | 128 | 0 | 128 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | CAP sleep | `e1-capslpdb` | 98 | 10 | 98 | 0 | 10 | 0 | 36 | 0 | 0 |
| `l72` EEG | Haaglanden HMC | `e1-hmc` | 151 | 0 | 151 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | iSLEEPS, first release | `e1-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | iSLEEPS, second release | `e1-isleeps2` | 59 | 1 | 59 | 0 | 1 | 0 | 36 | 0 | 0 |
| `l72` EEG | iSLEEPS, second release (`c`) | `e1-isleeps2.c` | 60 | 0 | 60 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | Surrey cEEGrid | `e1-surrey` | 20 | 0 | 20 | 0 | 0 | 0 | 36 | 0 | 0 |
| `l72` EEG | UCD sleep apnoea | `e1-ucddb` | 25 | 0 | 25 | 0 | 0 | 0 | 36 | 0 | 0 |
| `g72` EEG, per second | ANPHY-Sleep | `e2-anphy` | 28 | 1 | 28 | 0 | 1 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | ANPHY-Sleep (`ff`) | `e2-anphy.ff` | 28 | 1 | 28 | 0 | 1 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | BOAS, headband | `e2-boashb` | 128 | 0 | 128 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | BOAS, headband (`ff`) | `e2-boashb.ff` | 128 | 0 | 128 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | BOAS, headband (`fm2`) | `e2-boashb.fm2` | 128 | 0 | 128 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | BOAS, laboratory | `e2-boaspsg` | 128 | 0 | 128 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | BOAS, laboratory (`ff`) | `e2-boaspsg.ff` | 128 | 0 | 128 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | CAP sleep | `e2-capslpdb` | 98 | 10 | 98 | 0 | 10 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | Haaglanden HMC | `e2-hmc` | 151 | 0 | 151 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | iSLEEPS, first release | `e2-isleeps` | 38 | 0 | 38 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | iSLEEPS, second release | `e2-isleeps2` | 59 | 1 | 59 | 0 | 1 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | iSLEEPS, second release (`c`) | `e2-isleeps2.c` | 60 | 0 | 60 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | Surrey cEEGrid | `e2-surrey` | 20 | 0 | 20 | 0 | 0 | 0 | 181 | 0 | 0 |
| `g72` EEG, per second | UCD sleep apnoea | `e2-ucddb` | 25 | 0 | 25 | 0 | 0 | 0 | 181 | 0 | 0 |

The two COVISleep heart tables (`h1-covisleep`, `h3-covisleep`) were built with `--fit-rate` for eight nights. Without that option the code refuses those eight nights; see "COVISleep" in `../CORPORA.md`.
Every different night is in the UCD corpus, whose fit tables are older than the last corrections of the code; see "UCD" in `../CORPORA.md`.

"Only in the fit" counts nights that the fit had and this code refuses. "Refused in both" counts nights that the fit had also marked as not usable, for the same reason.

## Why nights were refused

| table | reason | nights |
|---|---|---|
| `e70` | Too few R-peaks detected — signal may be flat or not ECG. | 1 |
| `e70` | no usable signal or labels | 5 |
| `ecg2r` | Too few R-peaks detected — signal may be flat or not ECG. | 1 |
| `ecg2r` | no usable signal or labels | 5 |
| `g72` | no EEG file of type c | 5 |
| `g72` | no EEG file of type ff | 1 |
| `g72` | no EEG file of type fm | 2 |
| `g72` | no usable signal or labels | 5 |
| `l72` | no EEG file of type c | 5 |
| `l72` | no EEG file of type ff | 1 |
| `l72` | no EEG file of type fm | 2 |
| `l72` | no usable signal or labels | 5 |
| `oxy1` | SpO2 valid N % < N % | 43 |
| `oxy1` | no usable signal or labels | 29 |
| `rsp` | no usable signal or labels | 5 |
| `u54` | no usable signal or labels | 29 |

## The checksum files

| file | holds |
|---|---|
| `table-<job>.sha256` | SHA-256 of every file this code wrote for that job: `<id>.<tag>.f32` and `<id>.<tag>.json`. `<job>` is the name in the table above |
| `prepared-<corpus>.sha256` | SHA-256 of every prepared night file that `prep/*.py` wrote for that corpus |
| `eeg-<corpus>.sha256` | SHA-256 of every EEG derivation file (`.f32`) that `prep/eeg.py`, `prep/eeg_central.py` or `prep/eeg_challenge.py` wrote |

Check a folder with `sha256sum -c <file>` from inside it.

## The open clinic test set

Not counted in the table above. I built seven tables of the 994 clinic nights with `--no-labels` (no stage
file opened) and compared each with the table the scoring session read.

| table | job | nights written | equal to the scoring's table | different | columns compared |
|---|---|---|---|---|---|
| `oxy1` oximeter | `o1-challenge` | 994 | 994 | 0 | 256 (the scoring's table also holds movement columns that no released model reads) |
| `ecg2r` heart | `h1-challenge` | 994 | 994 | 0 | 261 |
| `rsp` breathing | `h2-challenge` | 994 | 994 | 0 | 96 |
| `e70` heart, per second | `h3-challenge` | 994 | 994 | 0 | 91 |
| `u54` oximeter, per second | `o2-challenge` | 994 | 994 | 0 | 61 |
| `l72` EEG | `e1-challenge` | 994 | 994 | 0 | 36 |
| `g72` EEG, per second | `e2-challenge` | 994 | 994 | 0 | 181 |

The two EEG tables are built from the EEG series that `prep/eeg_challenge.py` writes. I compared those series
too with the series the scoring's tables were built from: 994 of 994 nights equal in every sample
(5,515,476,000 samples; no night without a finite sample). Their checksums are in `eeg-challenge.sha256`.

The seven lists `table-*-challenge.sha256` and `eeg-challenge.sha256` hold tables and signal series only. A label file of this set is
in no list here. The labels were compared by the scoring session, which may load them: the labels this
reader gives equal the labels the scoring read on 994 of 994 nights.
