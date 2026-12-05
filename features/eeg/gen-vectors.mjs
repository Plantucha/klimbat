// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// gen-vectors.mjs -- makes a SYNTHETIC one-channel signal from a seeded generator (no recording is involved) and runs the lab's
// feature block on it. Output: the 35 columns of block `eeg` per 30 s epoch. A port regenerates the same signal from this
// generator and must reproduce the columns. Usage: node gen-vectors.mjs <dir with stage-lab-eegblock.mjs> <out.json>
import { pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
const { eegBlockExtract, EEG_NAMES } = await import(pathToFileURL(join(process.argv[2], 'stage-lab-eegblock.mjs')).href);
export function synth(fs = 256, nEpochs = 60, seed = 20261124) {
  let a = seed >>> 0;
  const rnd = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; // mulberry32
  const gauss = () => { let u = 0; for (let k = 0; k < 12; k++) u += rnd(); return u - 6; }; // sum of twelve uniforms
  const N = fs * 30 * nEpochs, x = new Float32Array(N);
  let lp = 0;
  for (let i = 0; i < N; i++) {
    const t = i / fs, ep = Math.floor(t / 30);
    lp = 0.97 * lp + gauss(); // low-passed noise, so the spectrum falls with frequency
    let v = 8 * lp + 3 * gauss();
    if (ep >= 20 && ep < 35) v += 60 * Math.sin(2 * Math.PI * 1.0 * t); // slow waves, epochs 20 to 34
    if (ep >= 10 && ep < 20 && t % 6 < 1) v += 25 * Math.sin(2 * Math.PI * 13 * t) * Math.sin(Math.PI * (t % 6)); // one 13 Hz burst of 1 s every 6 s, epochs 10 to 19
    if (ep >= 45 && ep < 50) v += 20 * Math.sin(2 * Math.PI * 10 * t); // 10 Hz rhythm, epochs 45 to 49
    if (ep >= 50 && ep < 55) v += 15 * gauss(); // broadband activity, epochs 50 to 54
    x[i] = v;
  }
  for (let i = fs * 30 * 40; i < fs * 30 * 42; i++) x[i] = NaN; // epochs 40 and 41 not measured
  for (let i = fs * 30 * 42; i < fs * 30 * 42 + fs * 20; i++) x[i] = NaN; // the first 20 s of epoch 42 not measured
  return { fs, nEpochs, x };
}
const { fs, nEpochs, x } = synth();
const r = eegBlockExtract({ nEpochs, signals: { eeg: { data: x, fs } } });
const rows = Array.from({ length: nEpochs }, (_, i) => r.cols.map((c) => (Number.isFinite(c[i]) ? c[i] : null)));
writeFileSync(process.argv[3], JSON.stringify({ what: 'synthetic signal from the seeded generator synth() in gen-vectors.mjs; no recording', fs, nEpochs, seed: 20261124, names: r.names, features: rows }));
console.log('names', r.names.length, 'equal to EEG_NAMES', JSON.stringify(r.names) === JSON.stringify(EEG_NAMES), 'epochs', nEpochs, 'null cells', rows.flat().filter((v) => v === null).length);
