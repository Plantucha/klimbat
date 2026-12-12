# Attribution

The network weights and formula coefficients in this repository were fitted on the open corpora below. Each corpus stays under its own licence. If you use or redistribute the models, keep this file with the redistributed weights and coefficient tables and cite the corpora you rely on. The full citations are in the reference lists of the EEG, heart and oximeter papers.

| corpus | licence | record | used for |
|---|---|---|---|
| Haaglanden HMC sleep staging database | CC BY 4.0 | physionet.org/content/hmc-sleep-staging | EEG, heart |
| DOD-H, the Dreem Open Dataset of healthy adults | MIT (data record) | doi:10.5281/zenodo.15900394 | heart |
| MIT-BIH polysomnographic database | ODC-By 1.0 | physionet.org/content/slpdb | heart |
| UCD sleep apnoea database | ODC-By 1.0 | physionet.org/content/ucddb | EEG, heart, oximeter |
| CAP sleep database | ODC-By 1.0 | physionet.org/content/capslpdb | EEG, heart, oximeter |
| iSLEEPS, first release | CC BY 4.0 | doi:10.5281/zenodo.14873844 | EEG, heart, oximeter |
| iSLEEPS, second release | CC BY 4.0 | doi:10.6084/m9.figshare.29253068.v2 | EEG, heart |
| COVISleep | CC BY 4.0 | doi:10.5281/zenodo.10527276 | heart, oximeter |
| AAUWSS wearable sleep study | CC BY 4.0 | doi:10.5281/zenodo.16919071 | heart, oximeter |
| ANPHY-Sleep | CC0 1.0 | osf.io/r26fh | EEG, heart |
| Surrey cEEGrid sleep data set | CC0 | doi:10.18112/openneuro.ds005207.v1.0.0 | EEG, heart |
| Mobile sleep lab | CC BY 4.0 | doi:10.5281/zenodo.14020530 | heart |
| BOAS, the Bitbrain Open Access Sleep dataset | CC0 | doi:10.18112/openneuro.ds005555.v1.1.3 | EEG, oximeter |

Test data, in no fit: "You Snooze, You Win", the PhysioNet/Computing in Cardiology Challenge 2018 (ODC-By 1.0, doi:10.13026/1q9b-ge17).

Test data, in no fit, for Section 4.8 of the EEG paper: the sleep-cassette recordings of Sleep-EDF Expanded (ODC-By 1.0, doi:10.13026/C2X676).

## Evaluated on, never fitted

The published figures also rest on test data that no model was fitted on. The funding statements that the archive asks for are printed verbatim in the acknowledgements of each paper.

| cohort | archive | terms | what is published |
|---|---|---|---|
| Sleep Heart Health Study (SHHS), visits 1 and 2 | National Sleep Research Resource | data-use agreement | figures of the pool and of each whole cohort; no value of a night |
| Multi-Ethnic Study of Atherosclerosis (MESA), sleep exam | National Sleep Research Resource | data-use agreement | figures of the pool and of each whole cohort; no value of a night |
| Osteoporotic Fractures in Men Study (MrOS), sleep visit | National Sleep Research Resource | data-use agreement | figures of the pool and of each whole cohort; no value of a night |
| Cleveland Family Study (CFS) | National Sleep Research Resource | data-use agreement, non-commercial use only | figures of the pool and of each whole cohort; no value of a night |
| A credentialed wrist-device set, named in the heart and oximeter papers | PhysioNet, credentialed access | data-use agreement | figures of the pool and of each whole cohort; no value of a night |

No weight, coefficient or per-night value in this release comes from these cohorts. The results on the Cleveland Family Study are reported under its non-commercial terms.

No recording of any corpus is redistributed here. No restricted or private recording was loaded to fit any model here. One qualification: the small EEG network learned in part from the outputs of a teacher built on OSF, an openly licensed pretrained sleep encoder (MIT licence; Shuai et al., ICML 2026, arXiv:2603.00190). Its authors pretrained it on restricted cohorts.
