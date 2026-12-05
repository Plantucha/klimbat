// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// gen-vectors.mjs -- makes a SYNTHETIC oximeter night from a seeded generator (no recording is involved): one SpO2 value and one
// pulse-rate value a second, and runs the lab's oximetry-line feature blocks on it. Output: the 256 input columns per 30 s epoch.
// A port regenerates the same night from synthNight() and must reproduce the columns.
// Usage: node gen-vectors.mjs <dir with stage-lab-oxyblocks.mjs> <out.json>
import { pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';

// Returns the RAW per-second series (NaN = not measured). The SpO2 series still has to pass harmonizeSpo2 (8 s centred mean, whole
// percent), as every night of the fit did; the pulse series enters as it is.
export function synthNight(nEpochs = 160, seed = 20261130) {
  let a = seed >>> 0;
  const rnd = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; // mulberry32
  const gauss = () => { let u = 0; for (let k = 0; k < 12; k++) u += rnd(); return u - 6; }; // sum of twelve uniforms
  const T = nEpochs * 30, TWO_PI = 2 * Math.PI;
  const seg = (t) => { const e = Math.floor(t / 30); return e < 30 ? 0 : e < 60 ? 1 : e < 100 ? 2 : e < 130 ? 3 : 4; };
  // 1. SpO2, drawn first: a slow wave, noise, and between epochs 60 and 99 a dip every 45 s (20 s long, 4 to 7 percent deep)
  const spo2 = new Float64Array(T), depth = new Float64Array(T);
  for (let t0 = 1800; t0 < 3000; t0 += 45) { const d = 4 + 3 * rnd(); for (let j = 0; j < 20; j++) depth[t0 + j] = d * (1 - Math.abs(j - 10) / 10); }
  let ar = 0;
  for (let t = 0; t < T; t++) {
    ar = 0.8 * ar + 0.3 * gauss();
    spo2[t] = Math.round((96 + Math.sin((TWO_PI * t) / 900) + ar - depth[t]) * 10) / 10;
  }
  for (let t = 3000; t < 3090; t++) spo2[t] = NaN; // 90 s not measured
  for (let t = 4200; t < 4215; t++) spo2[t] = NaN; // 15 s not measured
  // 2. pulse rate, drawn after: five stretches, two slow waves, noise, a rise of 8 beats a minute for 10 s after each dip; whole numbers
  const BASE = [62, 56, 52, 60, 58], NOISE = [1.5, 0.8, 0.5, 1.8, 1.0], pulse = new Float64Array(T);
  let ap = 0;
  for (let t = 0; t < T; t++) {
    const s = seg(t);
    ap = 0.9 * ap + NOISE[s] * gauss();
    const rise = t >= 1800 && t < 3000 && (t - 1800) % 45 >= 20 && (t - 1800) % 45 < 30 ? 8 : 0;
    pulse[t] = Math.round(BASE[s] + 3 * Math.sin(TWO_PI * 0.02 * t) + 2 * Math.sin(TWO_PI * 0.1 * t) + ap + rise);
  }
  for (let t = 1500; t < 1530; t++) pulse[t] = NaN; // 30 s not measured
  for (let t = 3000; t < 3090; t++) pulse[t] = NaN; // the same 90 s as the SpO2
  return { nEpochs, spo2, pulse };
}

if (process.argv[2]) {
  const { oxyLineInputs, harmonizeSpo2 } = await import(pathToFileURL(join(process.argv[2], 'stage-lab-oxyblocks.mjs')).href);
  const raw = synthNight(), n = raw.nEpochs, sp = { fs: 1, data: harmonizeSpo2(raw.spo2) }, pu = { fs: 1, data: raw.pulse };
  const rows = (res) => Array.from({ length: n }, (_, i) => Array.from(res.X.subarray(i * res.k, (i + 1) * res.k), (v) => (Number.isFinite(v) ? Number(v.toPrecision(9)) : null)));
  const full = oxyLineInputs({ nEpochs: n, signals: { spo2: sp, pulse: pu } }), noPulse = rows(oxyLineInputs({ nEpochs: n, signals: { spo2: sp } })), noSpo2 = rows(oxyLineInputs({ nEpochs: n, signals: { pulse: pu } }));
  const sum = (v) => { let s = 0, q = 0; for (const y of v) if (Number.isFinite(y)) { s += y; q++; } return [q, Number(s.toPrecision(12))]; };
  const fullRows = rows(full);
  const sameWhere = (A, lo, hi) => A.every((row, i) => row.every((v, j) => (j >= lo && j < hi ? true : v === fullRows[i][j])));
  const absentIn = (A, lo, hi) => A.every((row) => row.slice(lo, hi).every((v) => v === null));
  const check = { no_pulse_equals_full_outside_pulse: sameWhere(noPulse, 135, 255), no_pulse_block_absent: absentIn(noPulse, 135, 255), no_spo2_equals_full_outside_spo2: sameWhere(noSpo2, 0, 135), no_spo2_block_absent: absentIn(noSpo2, 0, 135) };
  writeFileSync(process.argv[3], JSON.stringify({
    what: 'synthetic night from the seeded generator synthNight() in gen-vectors.mjs; no recording. features = the 256 inputs of the oximetry line per epoch, each value a 32-bit float written with 9 digits; null = not measured',
    nEpochs: n, seed: 20261130,
    generator_check: { spo2_raw_measured_and_sum: sum(raw.spo2), spo2_harmonised_measured_and_sum: sum(sp.data), pulse_measured_and_sum: sum(raw.pulse) },
    reduced_nights: 'a night without the pulse series has columns 135 to 254 absent and every other cell as here; a night without SpO2 has columns 0 to 134 absent and every other cell as here',
    reduced_nights_check: check,
    names: full.names, features: fullRows
  }));
  console.log('names', full.names.length, 'epochs', n, 'cells', n * full.k, 'null cells', fullRows.flat().filter((v) => v === null).length, 'checks', JSON.stringify(check));
}
