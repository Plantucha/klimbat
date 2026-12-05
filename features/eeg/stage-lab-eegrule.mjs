#!/usr/bin/env node
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* stage-lab-eegrule.mjs — run record 72.3, 72.2e–g: arm F, the formula stager, run over converted nights.

   Reads ONLY the converted signal files of run record 72.2c (`<root>/<cohort>/<id>.json` and `<id>.<deriv>.f32`). It never
   opens a label file, so it may run on a blind cohort; scoring is a separate step by the session that holds the labels.

   node tools/stage-lab-eegrule.mjs rule   --cohort hmc --out <dir> [--root ./converted] [--deriv fm]
                                           [--eye ff|same|none] [--amp aasm|night] [--limit N]
   node tools/stage-lab-eegrule.mjs ampref --cohorts hmc,isleeps2,surrey [--root …] [--deriv fm]

   Output of `rule`: `<dir>/<id>.f72.json` = { id, cohort, deriv, eye, amp, scale, amplitude, n, stages, flags } with
   stages per 30 s epoch: 0 W · 1 N1 · 2 N2 · 3 N3 · 4 REM · −1 unscored. A night that already has its file is skipped. */
import { readFileSync, writeFileSync, readdirSync, mkdirSync, existsSync, renameSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { bandpass, epochEvidence, stageNight } from './stage-lab-eeg.mjs';

/* The per-night amplitude form of run record 72.10 (d), fixed in 72.2g. `refUv` = the median, over the calibrated
   frontal-to-mastoid nights named in 72.2g, of a night's median absolute amplitude in 0.5–30 Hz. No label enters it.
   A night whose unit is not verified is multiplied by refUv / (its own median absolute amplitude); the manual's 75 µV
   and the spindle detector's absolute threshold then apply to it as they are written. */
export const AMP72 = { band: [0.5, 30], refUv: 7.7, refNights: 230, refCohorts: 'hmc,isleeps2,surrey' };

const CODE = { W: 0, N1: 1, N2: 2, N3: 3, R: 4 };

/* A night's median absolute amplitude in 0.5–30 Hz over its measured samples (same unit as x). */
export function nightAmplitude(x, fs) {
  const { y, bad } = bandpass(x, fs, AMP72.band[0], AMP72.band[1]);
  let m = 0;
  for (let i = 0; i < y.length; i++) if (!bad[i]) y[m++] = Math.abs(y[i]);
  if (!m) return NaN;
  const a = y.subarray(0, m).sort();
  return m % 2 ? a[(m - 1) / 2] : (a[m / 2 - 1] + a[m / 2]) / 2;
}

/* One night → stages. amp 'aasm': x is in µV and is used as it is. amp 'night': x is rescaled by refUv / amplitude. */
export function ruleNight(x, fs, { eye = null, amp = 'aasm', refUv = AMP72.refUv } = {}) {
  let xs = x,
    scale = 1,
    amplitude = null;
  if (amp === 'night') {
    amplitude = nightAmplitude(x, fs);
    if (!(refUv > 0) || !(amplitude > 0)) throw new Error(`per-night amplitude form: reference ${refUv}, night ${amplitude}`);
    scale = refUv / amplitude;
    xs = Float64Array.from(x, (v) => v * scale);
  } else if (amp !== 'aasm') throw new Error(`unknown amplitude form ${amp}`);
  const st = stageNight(epochEvidence(xs, fs, { eye: eye === x ? xs : eye }));
  return { scale, amplitude, stages: st.map((r) => (r.stage === null ? -1 : CODE[r.stage])), flags: st.map((r) => (r.flag ? 1 : 0)) };
}

/* A converted night: { meta, x } or throws. The file must hold meta.n epochs of 30 s at meta.fs, within one epoch. */
export function readNight(root, cohort, id, deriv) {
  const meta = JSON.parse(readFileSync(join(root, cohort, `${id}.json`), 'utf8')),
    buf = readFileSync(join(root, cohort, `${id}.${deriv}.f32`)),
    x = new Float32Array(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length - (buf.length % 4)));
  if (!(meta.fs >= 100)) throw new Error(`fs ${meta.fs}`);
  if (Math.abs(x.length / (30 * meta.fs) - meta.n) > 1) throw new Error(`${x.length} samples for ${meta.n} epochs at ${meta.fs} Hz`);
  return { meta, x };
}

const ids = (root, cohort, deriv) =>
  readdirSync(join(root, cohort))
    .filter((f) => f.endsWith(`.${deriv}.f32`))
    .map((f) => f.slice(0, -`.${deriv}.f32`.length))
    .sort();
const quant = (v, q) => {
  const a = Float64Array.from(v).sort();
  return a.length ? a[Math.min(a.length - 1, Math.floor(q * a.length))] : NaN;
};

function main(argv) {
  const mode = argv[0],
    opt = {};
  for (let i = 1; i < argv.length; i += 2) opt[argv[i].replace(/^--/, '')] = argv[i + 1];
  const root = opt.root || './converted',
    deriv = opt.deriv || 'fm';
  if (mode === 'ampref') {
    const all = [];
    for (const cohort of (opt.cohorts || AMP72.refCohorts).split(',')) {
      const a = [];
      for (const id of ids(root, cohort, deriv)) {
        const { meta, x } = readNight(root, cohort, id, deriv);
        const v = nightAmplitude(x, meta.fs);
        if (v > 0) a.push(v);
      }
      all.push(...a);
      console.log(`${cohort}: ${a.length} nights · median absolute amplitude: median ${quant(a, 0.5).toFixed(2)} · quartiles ${quant(a, 0.25).toFixed(2)}–${quant(a, 0.75).toFixed(2)} · range ${quant(a, 0).toFixed(2)}–${quant(a, 1).toFixed(2)}`);
    }
    const s = Float64Array.from(all).sort(),
      med = s.length % 2 ? s[(s.length - 1) / 2] : (s[s.length / 2 - 1] + s[s.length / 2]) / 2;
    console.log(`all: ${all.length} nights · median ${med.toFixed(3)} · quartiles ${quant(all, 0.25).toFixed(2)}–${quant(all, 0.75).toFixed(2)}`);
    return 0;
  }
  if (mode === 'rule') {
    if (!opt.cohort || !opt.out) throw new Error('rule needs --cohort and --out');
    const amp = opt.amp || 'aasm',
      eyeOpt = opt.eye || 'ff',
      list = ids(root, opt.cohort, deriv).slice(0, opt.limit ? +opt.limit : undefined);
    mkdirSync(opt.out, { recursive: true });
    let done = 0,
      skipped = 0,
      failed = 0;
    for (const id of list) {
      const out = join(opt.out, `${id}.f72.json`);
      if (existsSync(out)) {
        skipped++;
        continue;
      }
      try {
        const { meta, x } = readNight(root, opt.cohort, id, deriv);
        let eye = null,
          eyeName = 'none';
        if (eyeOpt === 'same') {
          eye = x;
          eyeName = deriv;
        } else if (eyeOpt === 'ff' && deriv !== 'ff' && existsSync(join(root, opt.cohort, `${id}.ff.f32`))) {
          eye = readNight(root, opt.cohort, id, 'ff').x;
          eyeName = 'ff';
        } else if (eyeOpt === 'ff' && deriv === 'ff') {
          eye = x;
          eyeName = 'ff';
        }
        const r = ruleNight(x, meta.fs, { eye, amp });
        writeFileSync(out + '.tmp', JSON.stringify({ id, cohort: opt.cohort, deriv, derivName: meta.deriv?.[deriv] ?? null, eye: eyeName, amp, refUv: amp === 'night' ? AMP72.refUv : null, scale: r.scale, amplitude: r.amplitude, n: r.stages.length, stages: r.stages, flags: r.flags }));
        renameSync(out + '.tmp', out);
        done++;
      } catch (e) {
        failed++;
        console.log(`FAILED ${id}: ${String(e.message).slice(0, 160)}`);
      }
    }
    console.log(`${opt.cohort} ${deriv} ${amp}: ${done} written, ${skipped} already there, ${failed} failed of ${list.length}`);
    return failed ? 1 : 0;
  }
  console.log('usage: stage-lab-eegrule.mjs rule|ampref … (see the head of the file)');
  return 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) process.exit(main(process.argv.slice(2)));
