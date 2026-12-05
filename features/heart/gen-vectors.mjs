// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// gen-vectors.mjs -- makes a SYNTHETIC night from a seeded generator (no recording is involved): a beat series and a chest effort
// series, and runs the lab's ECG-line feature blocks on it. Output: the 357 input columns per 30 s epoch, in the order the fit read
// them. A port regenerates the same night from synthNight() and must reproduce the columns.
// Usage: node gen-vectors.mjs <dir with stage-lab-ecgblocks.mjs> <out.json>
import { pathToFileURL } from 'node:url';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';

export function synthNight(nEpochs = 160, seed = 20261129) {
  let a = seed >>> 0;
  const rnd = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; // mulberry32
  const gauss = () => { let u = 0; for (let k = 0; k < 12; k++) u += rnd(); return u - 6; }; // sum of twelve uniforms
  const T = nEpochs * 30, TWO_PI = 2 * Math.PI;
  const seg = (t) => { const e = Math.floor(t / 30); return e < 30 ? 0 : e < 70 ? 1 : e < 100 ? 2 : e < 130 ? 3 : 4; }; // five stretches of the night
  const BASE = [850, 1000, 1100, 950, 900], RSA = [15, 40, 60, 25, 30], FR = [0.27, 0.25, 0.2, 0.3, 0.25], NOISE = [25, 12, 6, 30, 15];
  // 1. the beat series, drawn first: beat time (s), NN (ms), usable flag, R amplitude (any unit)
  const t = [], nn = [], ok = [], amp = [];
  let tb = 0.5, ar = 0;
  for (;;) {
    const s = seg(tb);
    ar = 0.9 * ar + 0.45 * NOISE[s] * gauss();
    let v = BASE[s] + RSA[s] * Math.sin(TWO_PI * FR[s] * tb) + 30 * Math.sin(TWO_PI * 0.1 * tb) + 20 * Math.sin(TWO_PI * 0.02 * tb) + ar;
    if (tb >= 2000 && tb < 2008) v -= 200; // a heart-rate surge of 8 s
    let next = tb + v / 1000, gap = false;
    if (tb < 3300 && next >= 3300) { next = 3420 + rnd(); gap = true; } // no beat from 3300 s to 3420 s (epochs 110 to 113)
    if (next >= T) break;
    const ep = Math.floor(next / 30);
    let good = 1;
    if (gap) good = 0; // the interval spans the gap
    if (ep === 50 || ep === 51) good = 0; // two epochs of unusable beats
    if (rnd() < 0.01) good = 0; // one beat in a hundred unusable
    t.push(next); nn.push(gap ? (next - tb) * 1000 : v); ok.push(good);
    amp.push(1000 * (1 + 0.15 * Math.sin(TWO_PI * FR[s] * next)) + 20 * gauss());
    tb = next;
  }
  // 2. the chest effort series, drawn after the beats: 25 samples a second, any unit, NaN = not measured
  const fs = 25, N = T * fs, x = new Float32Array(N);
  let ph = 0;
  for (let i = 0; i < N; i++) {
    const ts = i / fs, s = seg(ts);
    ph += (TWO_PI * FR[s] * (1 + 0.05 * Math.sin(TWO_PI * 0.004 * ts))) / fs;
    let A = 1 + 0.2 * Math.sin(TWO_PI * 0.01 * ts);
    if (ts >= 2600 && ts < 2620) A *= 0.2; // breathing nearly stops for 20 s
    x[i] = A * Math.sin(ph) + 0.05 * gauss() + 0.3 * Math.sin(TWO_PI * 0.003 * ts);
  }
  for (let i = 3900 * fs; i < 4000 * fs; i++) x[i] = NaN; // 100 s not measured
  return { nEpochs, signals: { ecg: { t: Float64Array.from(t), nn: Float64Array.from(nn), ok: Uint8Array.from(ok), amp: Float64Array.from(amp) }, resp: { fs, data: x } } };
}

if (process.argv[2]) {
  const { ecgLineInputs } = await import(pathToFileURL(join(process.argv[2], 'stage-lab-ecgblocks.mjs')).href);
  const night = synthNight(), n = night.nEpochs, e = night.signals.ecg, r = night.signals.resp;
  const rows = (res) => Array.from({ length: n }, (_, i) => Array.from(res.X.subarray(i * res.k, (i + 1) * res.k), (v) => (Number.isFinite(v) ? Number(v.toPrecision(9)) : null)));
  const full = ecgLineInputs(night), noResp = ecgLineInputs({ nEpochs: n, signals: { ecg: e } }), noEcg = ecgLineInputs({ nEpochs: n, signals: { resp: r } });
  const sum = (v) => { let s = 0, q = 0; for (const y of v) if (Number.isFinite(y)) { s += y; q++; } return [q, Number(s.toPrecision(12))]; };
  const fullRows = rows(full), nr = rows(noResp), ne = rows(noEcg);
  // the two reduced nights differ from the full one only by absence: prove it here, so the file need not carry them
  const sameWhere = (A, lo, hi) => A.every((row, i) => row.every((v, j) => (j >= lo && j < hi ? true : v === fullRows[i][j])));
  const absentIn = (A, lo, hi) => A.every((row) => row.slice(lo, hi).every((v) => v === null));
  const check = { no_resp_equals_full_outside_resp: sameWhere(nr, 261, 356), no_resp_block_absent: absentIn(nr, 261, 356), no_ecg_equals_full_outside_ecg: sameWhere(ne, 0, 260), no_ecg_blocks_absent: absentIn(ne, 0, 260) };
  writeFileSync(process.argv[3], JSON.stringify({
    what: 'synthetic night from the seeded generator synthNight() in gen-vectors.mjs; no recording. features = the 357 inputs of the ECG line per epoch, each value a 32-bit float written with 9 digits; null = not measured',
    nEpochs: n, seed: 20261129, respFs: r.fs,
    generator_check: { beats: e.t.length, usable_beats: sum(e.ok)[1], sum_beat_time_s: sum(e.t)[1], sum_nn_ms: sum(e.nn)[1], sum_amp: sum(e.amp)[1], resp_samples: r.data.length, resp_measured_and_sum: sum(r.data) },
    reduced_nights: 'a night without the effort series has columns 261 to 355 absent and every other cell as here; a night without beats has columns 0 to 259 absent and every other cell as here',
    reduced_nights_check: check,
    names: full.names, features: fullRows
  }));
  const nul = fullRows.flat().filter((v) => v === null).length;
  console.log('names', full.names.length, 'epochs', n, 'cells', n * full.k, 'null cells', nul, 'beats', e.t.length, 'checks', JSON.stringify(check));
}
