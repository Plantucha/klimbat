#!/usr/bin/env node
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* beat-step-probe.mjs -- what the beat quality step does to one ECG lead, without labels.

   It runs the beat detector of this repository (the copy in tepna/) on one lead of an EDF recording, once with
   the released beat quality step and once with the repaired one, and prints for each:
     - the beats the detector kept;
     - the usable beats (quality 0.3 or more, interval does not span a rejected beat);
     - the share of 30 s epochs that have a mean beat interval over 60 s, by the rule of the feature code
       (stage-lab-ecgblocks.mjs: at least 8 usable intervals of 300 to 2000 ms that cover half of the window).
   It also prints how many samples of the lead stand at its largest and at its smallest value, and the limit of
   the extreme-value term at this sampling rate. The two steps are described in ../../loader/build-cache.mjs
   (BEAT_STEP) and in ../../pre-statements/2026-12-08-beat-quality-step-repair.md.

   usage: node features/heart/beat-step-probe.mjs RECORDING.edf "CHANNEL"
          CHANNEL is a regular expression for the label of the lead, for example "^ecg$" or "^ECG L$".
   It reads no stage file and writes nothing. The sampling rate must be a whole number. */
import { readEdfChannel, ecgBeats, setBeatStep } from '../../loader/build-cache.mjs';

const EPOCH_S = 30,
  HALF_S = 30;

/* the share of epochs with a mean beat interval: the rule of the 60 s window of the heart block */
function measuredShare(b, nEpochs) {
  let lo = 0,
    have = 0;
  for (let i = 0; i < nEpochs; i++) {
    const ctr = i * EPOCH_S + EPOCH_S / 2,
      from = ctr - HALF_S,
      to = ctr + HALF_S;
    while (lo < b.t.length && b.t[lo] < from) lo++;
    let covered = 0,
      count = 0;
    for (let j = lo; j < b.t.length && b.t[j] < to; j++) {
      if (!b.ok[j] || !(b.nn[j] >= 300 && b.nn[j] <= 2000)) continue;
      covered += b.nn[j] / 1000;
      count++;
    }
    if (covered >= HALF_S && count >= 8) have++;
  }
  return have / Math.max(1, nEpochs);
}

function main() {
  const [path, label] = process.argv.slice(2);
  if (!path || !label) {
    console.error('usage: node features/heart/beat-step-probe.mjs RECORDING.edf "CHANNEL"');
    process.exit(2);
  }
  const ch = readEdfChannel(path, new RegExp(label, 'i'));
  if (!ch) throw new Error('no channel with that label');
  const fs = ch.fs,
    x = ch.data;
  if (fs !== Math.round(fs)) throw new Error(`the sampling rate ${fs} is not a whole number`);
  let hi = -Infinity,
    lo = Infinity,
    nHi = 0,
    nLo = 0;
  for (let i = 0; i < x.length; i++) {
    if (x[i] > hi) (hi = x[i]), (nHi = 0);
    if (x[i] < lo) (lo = x[i]), (nLo = 0);
    if (x[i] === hi) nHi++;
    if (x[i] === lo) nLo++;
  }
  const nEpochs = Math.floor(x.length / fs / EPOCH_S);
  console.log(`lead: ${fs} Hz, ${(x.length / fs / 3600).toFixed(2)} h, ${nEpochs} epochs of 30 s`);
  console.log(`samples at the largest value: ${nHi}; at the smallest value: ${nLo}`);
  console.log(`limit of the extreme-value term, samples in the window of a beat: released 3, repaired ${Math.max(3, (3 * fs) / 256)}`);
  for (const step of ['released', 'repaired']) {
    setBeatStep(step);
    const b = ecgBeats(x, fs);
    if (!b) {
      console.log(`${step}: under 10 beats`);
      continue;
    }
    let usable = 0;
    for (let j = 0; j < b.ok.length; j++) usable += b.ok[j];
    console.log(`${step}: ${b.t.length} beats kept by the detector, ${usable} usable (${((100 * usable) / b.t.length).toFixed(1)} %); epochs with a mean beat interval: ${(100 * measuredShare(b, nEpochs)).toFixed(1)} %`);
  }
}
main();
