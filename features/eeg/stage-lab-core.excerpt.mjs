// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// excerpt of the lab's tools/stage-lab-core.mjs: the two constants the feature block imports, and how time_of_night is made
export const EEG_BANDS = [
  ['delta', 0.5, 4],
  ['theta', 4, 8],
  ['alpha', 8, 11],
  ['sigma', 11, 16],
  ['beta', 16, 30],
  ['gamma', 30, 45]
];
export const EEG_SEC_WIN_S = 2; // this section's choice: 0.5 Hz bins, so the delta band starts on a bin
// time_of_night of epoch i in a night of n epochs = i / n  (lab core: cols.push(Float64Array.from({ length: n }, (_, i) => i / n)))
