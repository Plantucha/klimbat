#!/usr/bin/env node
// my_night.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// One night of your own oximeter, from a CSV file to one sleep stage per 30 seconds.
//
//   node examples/my_night.mjs night.csv                      # columns are found by their names
//   node examples/my_night.mjs night.csv --spo2 "SpO2(%)" --pulse "PR(bpm)" --time "Time"
//   node examples/my_night.mjs --selftest                     # made-up nights, no file needed
//
// The file: one header row, then one row per reading. A time column (seconds, a clock time such as 23:10:05, or
// a date with a time), a blood-oxygen column in percent, and, if the device gives it, a pulse-rate column in
// beats per minute. Comma, semicolon or tab between the columns. The file must hold the time in bed only: the
// formula takes the first row as the start of the night and the last row as its end.
//
// What it does: puts the readings on a grid of one value a second, smooths the blood oxygen to the one virtual
// device that the fits used (features/oximeter), measures each 30-second epoch (256 columns), and runs the
// released oximeter formula (formulas/oximeter) on the whole night. It prints the hours of each stage and writes
// <file>.stages.csv with one row per epoch. No dependency: Node.js 20 or later. Nothing leaves your computer.
//
// What to expect. The formula was fitted and tested on the finger oximeters of sleep laboratories, one value a
// second. No consumer device was tested. On 994 clinic nights that the fit never saw, the formula found 57 % of
// the scorer's wake epochs, 70 % of light, 60 % of deep and 44 % of REM (oximetry paper, Table 3). One night can
// fall far from such an average. Not a medical device: it does not diagnose, and it is no ground for a decision
// about health or treatment.
import { mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { harmonizeSpo2, oxyLineInputs } from '../features/oximeter/stage-lab-oxyblocks.mjs';
import { evaluate, measured, stages } from '../formulas/stage_ref.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const MODEL_FILE = join(HERE, '..', 'formulas', 'oximeter', 'oxy-two-pass-f4-dis-2026-11-24.json');
const EPOCH_S = 30;
const MIN_EPOCHS = 120; // one hour
const MAX_STEP_S = 4; // the largest time between two readings that is accepted
const NAMES = { time: /time|date|clock|sec/i, spo2: /spo2|sao2|oxygen|o2/i, pulse: /pulse|heart|bpm|^\s*(hr|pr)\b/i };

/* a night that cannot be staged: the message says why, in words for the user */
class Refused extends Error {}

const median = (a) => {
  const s = Float64Array.from(a).sort();
  return s.length ? s[s.length >> 1] : NaN;
};

/* seconds from a cell: a number, a clock time, or a date with a time. `clock` says that the day is not in the value. */
function parseTime(cell) {
  const s = cell.trim();
  if (/^-?\d+([.,]\d+)?$/.test(s)) return { t: +s.replace(',', '.'), clock: false };
  const m = /^(\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?\s*([ap]m)?$/i.exec(s);
  if (m) {
    let h = +m[1] % (m[4] ? 12 : 24);
    if (m[4] && m[4].toLowerCase() === 'pm') h += 12;
    return { t: h * 3600 + +m[2] * 60 + (m[3] ? +m[3] : 0), clock: true };
  }
  const d = Date.parse(s);
  return { t: Number.isNaN(d) ? NaN : d / 1000, clock: false };
}

/* one CSV line -> its cells. A separator inside double quotes belongs to the cell; "" inside quotes is one quote. */
function cut(line, sep) {
  const out = [];
  let cur = '',
    quoted = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (quoted && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else quoted = !quoted;
    } else if (ch === sep && !quoted) {
      out.push(cur);
      cur = '';
    } else cur += ch;
  }
  out.push(cur);
  return out.map((c) => c.trim());
}

/* a pulse column that is there but holds no number: the formula then ran on blood oxygen alone */
export const pulseEmpty = (rows) => !!rows.pulse && !Array.from(rows.pulse).some(Number.isFinite);

/* the CSV text -> { t, spo2, pulse (or null), dropped, columns }. Rows without a readable time are dropped and counted. */
export function readCsv(text, want = {}) {
  const lines = text
    .replace(/^﻿/, '')
    .split(/\r?\n/)
    .filter((l) => l.trim() !== '');
  if (lines.length < 2) throw new Refused('the file has no rows under its header');
  const sep = [',', ';', '\t'].map((c) => [cut(lines[0], c).length, c]).sort((a, b) => b[0] - a[0])[0][1];
  const cells = (l) => cut(l, sep);
  const head = cells(lines[0]);
  const find = (kind, must) => {
    const j = want[kind] !== undefined ? head.indexOf(want[kind]) : head.findIndex((h) => NAMES[kind].test(h));
    if (j < 0 && (must || want[kind] !== undefined))
      throw new Refused(`no ${kind} column${want[kind] !== undefined ? ` named "${want[kind]}"` : ''}; the header has: ${head.join(' | ')}. Name it with --${kind} NAME`);
    return j;
  };
  const jt = find('time', true),
    js = find('spo2', true),
    jp = find('pulse', false);
  const num = (c) => (c === undefined || c === '' ? NaN : +c.replace(',', '.'));
  const t = [],
    spo2 = [],
    pulse = [];
  let dropped = 0,
    day = 0,
    last = -Infinity;
  for (const l of lines.slice(1)) {
    const c = cells(l),
      p = parseTime(c[jt] || '');
    if (!Number.isFinite(p.t)) {
      dropped++;
      continue;
    }
    if (p.clock && p.t + day < last - 43200) day += 86400; // a clock time that passed midnight
    last = p.t + day;
    t.push(last);
    spo2.push(num(c[js]));
    pulse.push(jp < 0 ? NaN : num(c[jp]));
  }
  if (t.length < 2) throw new Refused('no row has a time that can be read');
  return { t, spo2, pulse: jp < 0 ? null : pulse, dropped, columns: { time: head[jt], spo2: head[js], pulse: jp < 0 ? null : head[jp] } };
}

/* the readings on a grid of one value a second, NaN = not measured. A reading is held until the next one, for at
   most the usual time between two readings. Blood oxygen outside 50 to 100 %, and a pulse rate outside 30 to 200
   per minute, are not measurements (the same limits as in loader/build-cache.mjs). */
export function onSeconds(rows) {
  const { t } = rows,
    steps = [];
  for (let i = 1; i < t.length; i++) {
    if (t[i] < t[i - 1]) throw new Refused(`the time goes back at row ${i + 2} of the file`);
    if (t[i] > t[i - 1]) steps.push(t[i] - t[i - 1]);
  }
  const step = median(steps);
  if (!(step <= MAX_STEP_S + 0.5)) throw new Refused(`the usual time between two readings is ${Number.isFinite(step) ? step.toFixed(1) : '?'} s; the formula needs one reading every ${MAX_STEP_S} s or faster`);
  const hold = Math.max(1, Math.round(step)),
    len = Math.round(t[t.length - 1] - t[0]) + hold;
  if (len > 36 * 3600) throw new Refused(`the file spans ${(len / 3600).toFixed(0)} hours; is the time column in seconds?`);
  const grid = (v, lo, hi) => {
    const d = new Float64Array(len).fill(NaN);
    for (let i = 0; i < t.length; i++) {
      const at = Math.round(t[i] - t[0]),
        x = v[i] >= lo && v[i] <= hi ? v[i] : NaN;
      for (let h = 0; h < hold && at + h < len; h++) d[at + h] = x;
    }
    return d;
  };
  return { spo2: grid(rows.spo2, 50, 100), pulse: rows.pulse ? grid(rows.pulse, 30, 200) : null, step, seconds: len };
}

/* the night on the grid of seconds -> { stages: one letter per epoch ('-' = no measured value), p: the posteriors } */
export function stageNight(sec, model) {
  const n = Math.floor(sec.seconds / EPOCH_S);
  if (n < MIN_EPOCHS) throw new Refused(`the file holds ${(sec.seconds / 60).toFixed(0)} minutes; the formula needs the whole night, and under one hour is refused`);
  const valid = sec.spo2.reduce((k, v) => k + (Number.isFinite(v) ? 1 : 0), 0) / sec.spo2.length;
  if (valid < 0.5) throw new Refused(`blood oxygen is measured in ${(100 * valid).toFixed(0)} % of the seconds; under 50 % is refused, as in the fits`);
  const signals = { spo2: { fs: 1, data: harmonizeSpo2(sec.spo2) } };
  if (sec.pulse) signals.pulse = { fs: 1, data: sec.pulse };
  const F = oxyLineInputs({ nEpochs: n, signals }),
    col = new Map(F.names.map((nm, j) => [nm, j])),
    take = model.inputs.names.map((nm) => {
      if (!col.has(nm)) throw new Error(`the feature code gives no column "${nm}"`);
      return col.get(nm);
    }),
    night = Array.from({ length: n }, (_, i) => take.map((j) => F.X[i * F.k + j])),
    p = evaluate(model, night);
  return { stages: stages(p, measured(model, night)), p, valid };
}

/* the figures of the night, from the string of stages. Minutes, except `scored` (epochs). */
export function figures(s) {
  const count = (ch) => s.split(ch).length - 1,
    scored = s.length - count('-'),
    sleep = count('L') + count('D') + count('R'),
    onset = s.search(/[LDR]/);
  const q = { scored, wake: count('W') / 2, light: count('L') / 2, deep: count('D') / 2, rem: count('R') / 2, asleep: sleep / 2 };
  q.efficiency = scored ? (100 * sleep) / scored : NaN;
  q.onset = onset < 0 ? NaN : onset / 2;
  q.wakeAfterOnset = onset < 0 ? NaN : (s.slice(onset).split('W').length - 1) / 2;
  return q;
}

const hm = (min) => (Number.isFinite(min) ? `${Math.floor(min / 60)} h ${String(Math.round(min % 60)).padStart(2, '0')} min` : 'none');

function run(file, want, out) {
  const model = JSON.parse(readFileSync(MODEL_FILE, 'utf8')),
    rows = readCsv(readFileSync(file, 'utf8'), want),
    sec = onSeconds(rows),
    r = stageNight(sec, model),
    q = figures(r.stages),
    warn = [];
  console.log(`1. the file: ${rows.t.length} readings over ${hm(sec.seconds / 60)}, one every ${sec.step.toFixed(sec.step % 1 ? 1 : 0)} s`);
  console.log(`   columns: time "${rows.columns.time}", blood oxygen "${rows.columns.spo2}", pulse rate ${rows.columns.pulse ? `"${rows.columns.pulse}"` : 'none'}`);
  console.log(`   blood oxygen measured in ${(100 * r.valid).toFixed(0)} % of the seconds`);
  if (rows.dropped) warn.push(`${rows.dropped} row(s) had no time that can be read and were left out.`);
  if (!rows.pulse) warn.push('No pulse-rate column: the formula ran on blood oxygen alone. It was fitted with both, and it is weaker with one.');
  if (pulseEmpty(rows)) warn.push('The pulse-rate column holds no value: the formula ran on blood oxygen alone. It was fitted with both, and it is weaker with one.');
  if (sec.step > 1.5) warn.push(`One reading every ${sec.step.toFixed(0)} s: each was held until the next. The fits read one value a second; no night like this one was tested.`);
  if (sec.seconds > 14 * 3600) warn.push('The file is longer than 14 hours. The formula takes the whole file as one night in bed; cut it to the time in bed.');
  if (sec.seconds < 3 * 3600) warn.push('The file is shorter than 3 hours. The formula uses the position in the night, so a part of a night is staged as if it were a whole one.');
  console.log(`2. the stages: ${r.stages.length} epochs of 30 s, ${q.scored} with a measured value`);
  console.log(`   wake ${hm(q.wake)}, light ${hm(q.light)}, deep ${hm(q.deep)}, REM ${hm(q.rem)}`);
  console.log(`   asleep ${hm(q.asleep)}, that is ${Number.isFinite(q.efficiency) ? q.efficiency.toFixed(0) : '?'} % of the measured time`);
  console.log(`   first sleep after ${hm(q.onset)}; awake after that for ${hm(q.wakeAfterOnset)}`);
  const lines = ['epoch,start_s,stage,p_wake,p_light,p_deep,p_rem'];
  for (let i = 0; i < r.stages.length; i++) lines.push([i, i * EPOCH_S, r.stages[i], ...Array.from(r.p[i], (v) => v.toFixed(4))].join(','));
  writeFileSync(out, lines.join('\n') + '\n');
  console.log(`3. written: ${out} (one row per epoch; W wake, L light, D deep, R REM, - no measured value)`);
  warn.push('The time of the first sleep is the weakest figure here: in benchmarks/night-statistics no stager gave it better than a constant guess.');
  for (const w of warn) console.log('note: ' + w);
  console.log('These are the estimates of a formula, from an oximeter alone. On unseen clinic nights it found 57 % of the wake');
  console.log('epochs, 70 % of light, 60 % of deep and 44 % of REM; no consumer device was tested. Not a medical device.');
  return 0;
}

/* ── self-test: made-up nights through the whole chain ─────────────────────────────────────────────── */
function madeUp(hours, stepS = 1, seed = 20261213) {
  let z = seed;
  const rnd = () => ((z = (z * 1664525 + 1013904223) >>> 0) / 4294967296);
  const rows = [];
  for (let s = 0; s < hours * 3600; s += stepS) {
    const dip = Math.sin(s / 47) > 0.97 ? 4 * rnd() : 0;
    rows.push([s, Math.round(96 + 1.2 * Math.sin(s / 1900) - dip + 0.8 * (rnd() - 0.5)), Math.round(58 + 6 * Math.sin(s / 2600) + 3 * Math.sin(s / 11) * rnd())]);
  }
  return rows;
}
const clock = (s) => [Math.floor(s / 3600) % 24, Math.floor(s / 60) % 60, s % 60].map((v) => String(v).padStart(2, '0')).join(':');

function selftest() {
  const model = JSON.parse(readFileSync(MODEL_FILE, 'utf8')),
    ok = {},
    stage = (text, want) => stageNight(onSeconds(readCsv(text, want)), model).stages,
    refused = (fn) => {
      try {
        fn();
      } catch (e) {
        return e instanceof Refused;
      }
      return false;
    };
  const rows = madeUp(4),
    plain = 'seconds,SpO2,pulse\n' + rows.map((r) => r.join(',')).join('\n'),
    a = stage(plain);
  ok['four hours give 480 stages'] = a.length === 480 && /^[WLDR]+$/.test(a);
  ok['the same night again gives the same stages'] = stage(plain) === a;
  const other = '﻿"Time";"SpO2(%)";"PR(bpm)"\r\n' + rows.map((r) => `${clock(22 * 3600 + r[0])};${r[1]},0;${r[2]}`).join('\r\n');
  ok['clock times past midnight, semicolons and decimal commas give the same stages'] = stage(other) === a;
  ok['columns can be named'] = stage(plain.replace('seconds,SpO2,pulse', 'a,b,c'), { time: 'a', spo2: 'b', pulse: 'c' }) === a;
  const gap = 'seconds,SpO2,pulse\n' + rows.filter((r) => r[0] < 3600 || r[0] >= 5400).map((r) => r.join(',')).join('\n'),
    g = stage(gap);
  ok['25 minutes without a reading are not staged'] = g.length === 480 && g.slice(121, 179) === '-'.repeat(58) && !g.slice(0, 118).includes('-');
  ok['a comma inside a quoted column name is not a separator'] = stage(plain.replace('seconds,SpO2,pulse', 'seconds,"SpO2, %",pulse')) === a;
  ok['a decimal comma inside a quoted cell is read'] = stage('seconds,SpO2,pulse\n' + rows.map((r) => `${r[0]},"${r[1]},0",${r[2]}`).join('\n')) === a;
  const blank = readCsv('seconds,SpO2,pulse\n' + rows.map((r) => r[0] + ',' + r[1] + ',').join('\n'));
  ok['a pulse column with no value is told apart from one with values'] = pulseEmpty(blank) && !pulseEmpty(readCsv(plain)) && !pulseEmpty(readCsv('seconds,SpO2\n' + rows.map((r) => r[0] + ',' + r[1]).join('\n')));
  const noPulse = stage('seconds,SpO2\n' + rows.map((r) => r[0] + ',' + r[1]).join('\n'));
  ok['a night without a pulse column is staged'] = noPulse.length === 480 && /^[WLDR]+$/.test(noPulse);
  const slow = stage('seconds,SpO2,pulse\n' + madeUp(4, 4).map((r) => r.join(',')).join('\n'));
  ok['one reading every 4 s is staged'] = slow.length === 480 && /^[WLDR]+$/.test(slow);
  ok['one reading every 10 s is refused'] = refused(() => stage('seconds,SpO2,pulse\n' + madeUp(4, 10).map((r) => r.join(',')).join('\n')));
  ok['40 minutes are refused'] = refused(() => stage('seconds,SpO2,pulse\n' + rows.filter((r) => r[0] < 2400).map((r) => r.join(',')).join('\n')));
  ok['a file without a blood-oxygen column is refused'] = refused(() => stage('seconds,pulse\n' + rows.map((r) => r[0] + ',' + r[2]).join('\n')));
  ok['values that are no blood oxygen are refused'] = refused(() => stage('seconds,SpO2,pulse\n' + rows.map((r) => `${r[0]},0,${r[2]}`).join('\n')));
  ok['a time that goes back is refused'] = refused(() => stage('seconds,SpO2,pulse\n' + rows.map((r) => `${r[0] === 500 ? 100 : r[0]},${r[1]},${r[2]}`).join('\n')));
  const q = figures('WWLLDDRRW-LW');
  ok['the figures of a known string'] = q.scored === 11 && q.asleep === 3.5 && q.onset === 1 && q.wakeAfterOnset === 1 && q.wake === 2 && q.deep === 1 && Math.abs(q.efficiency - 700 / 11) < 1e-9;
  const dir = mkdtempSync(join(tmpdir(), 'my-night-'));
  try {
    const shown = console.log;
    console.log = () => {};
    try {
      writeFileSync(join(dir, 'n.csv'), plain);
      ok['the command writes one row per epoch'] = run(join(dir, 'n.csv'), {}, join(dir, 'n.stages.csv')) === 0 && readFileSync(join(dir, 'n.stages.csv'), 'utf8').trim().split('\n').length === 481;
    } finally {
      console.log = shown;
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
  for (const [k, v] of Object.entries(ok)) console.log(`   ${k.padEnd(82)} ${v ? 'ok' : 'FAILED'}`);
  const all = Object.values(ok).every(Boolean);
  console.log('my_night selftest: ' + (all ? 'PASS' : 'FAIL'));
  return all ? 0 : 1;
}

function main(argv) {
  const want = {},
    files = [];
  let out = null;
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--selftest') return selftest();
    if (['--time', '--spo2', '--pulse'].includes(argv[i])) want[argv[i].slice(2)] = argv[++i];
    else if (argv[i] === '--out') out = argv[++i];
    else if (argv[i].startsWith('--')) {
      console.error(`unknown option ${argv[i]}`);
      return 2;
    } else files.push(argv[i]);
  }
  if (files.length !== 1) {
    console.error('usage: node examples/my_night.mjs night.csv [--time NAME] [--spo2 NAME] [--pulse NAME] [--out FILE]\n       node examples/my_night.mjs --selftest');
    return 2;
  }
  try {
    return run(files[0], want, out || files[0].replace(/\.csv$/i, '') + '.stages.csv');
  } catch (e) {
    if (!(e instanceof Refused)) throw e;
    console.error('not staged: ' + e.message);
    return 1;
  }
}

if (process.argv[1] && pathToFileURL(realpathSync(process.argv[1])).href === pathToFileURL(realpathSync(fileURLToPath(import.meta.url))).href) process.exit(main(process.argv.slice(2)));
