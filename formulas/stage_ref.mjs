// stage_ref.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// Reference evaluator in JavaScript for the three formula model files (schema tepna.stage-formula/1).
// It is a port of the three Python reference evaluators of this folder and must give their output:
// the same stages, and posteriors equal within 1e-6 (formulas/check_vectors.mjs tests that).
// No dependency. Runs in Node.js 20 or later and in a browser as an ES module.
//
//   import { evaluate, stages } from './stage_ref.mjs';
//   const p = evaluate(model, night);     // night: array of rows, one row per 30 s epoch; null or NaN = not measured
//   const s = stages(p);                  // one letter per epoch: W wake, L light, D deep, R REM
//   const t = stages(p, measured(model, night));   // the same, with '-' where the epoch has no measured value
//
// Columns of a row: the model file's inputs.names, in that order. For the EEG formula a row may hold the 35
// block columns only; the position in the night (epoch index / number of epochs) is then added as column 36.
// The formula needs the whole night. Not a medical device.
//
// Kinds this file knows: the design blocks inputs, linear109, lagdiff72, products630 and the pass kinds softmax and
// lowrank-softmax, with the 55 posterior columns of a second pass. These are all the kinds of the three released
// model files. The Python evaluator of the EEG line also knows the block end_of_night38 and the pass kind tree; no
// released file uses them and no stored vector tests them, so this file refuses them.

const f32 = Math.fround;
const NB = 35;   // block columns of the EEG formula
const NAMED = ['eeg.lp.delta', 'eeg.lp.theta', 'eeg.lp.alpha', 'eeg.lp.sigma', 'eeg.lp.beta', 'eeg.hj.mob', 'eeg.sef95', 'eeg.ev.sw', 'eeg.ev.spd', 'eeg.ev.eye', 'eeg.ev.hf', 'eeg.r.delta_beta'];

function fail(msg) { throw new Error(msg); }
// Columns that held no value in any fit night (the coherence columns of the heart formula). Their weights are zero or
// close to it. A value there is read as not measured, so it cannot move the absent share of an epoch or count as a
// measurement of the epoch.
const NEVER_MEASURED = 'resp.coh.';

// rows of 32-bit values; null, undefined and NaN become NaN
function toNight(rows) {
  return rows.map(r => Float32Array.from(r, x => (x === null || x === undefined) ? NaN : x));
}

// values with NaN and infinities set to 0 and cut to [-8, 8]
function clean(x) { return (Number.isNaN(x) || !Number.isFinite(x)) ? 0 : Math.min(8, Math.max(-8, x)); }

// heart and oximeter lines: n x k -> n x (k + 1 + number of blocks)
function prepareBlocks(F, blocks) {
  const n = F.length, k = F[0].length;
  const pres = blocks.map(b => {
    for (let i = 0; i < n; i++) for (let j = b.first; j < b.first + b.count; j++) if (!Number.isNaN(F[i][j])) return 1;
    return 0;
  });
  return F.map(r => {
    const o = new Float32Array(k + 1 + blocks.length); let miss = 0;
    for (let j = 0; j < k; j++) { if (Number.isNaN(r[j])) miss++; o[j] = clean(r[j]); }
    o[k] = miss / k; for (let b = 0; b < blocks.length; b++) o[k + 1 + b] = pres[b];
    return o;
  });
}

// EEG line: n x 36 -> n x 38 (values, share missing, present flag of the block)
function prepareEeg(F) {
  const n = F.length, k = F[0].length; let any = 0;
  for (let i = 0; i < n && !any; i++) for (let j = 0; j < NB; j++) if (!Number.isNaN(F[i][j])) { any = 1; break; }
  return F.map(r => {
    const o = new Float32Array(k + 2); let miss = 0;
    for (let j = 0; j < k; j++) { if (Number.isNaN(r[j])) miss++; o[j] = clean(r[j]); }
    o[k] = miss / k; o[k + 1] = any; return o;
  });
}

// running sums of the first `w` columns: c[i] = sum of rows 0 .. i-1
function cumsum(rows, w) {
  const c = [new Float64Array(w)];
  for (let i = 0; i < rows.length; i++) { const o = new Float64Array(w), p = c[i]; for (let j = 0; j < w; j++) o[j] = p[j] + rows[i][j]; c.push(o); }
  return c;
}

// 38 prepared inputs + centred 5-epoch and 21-epoch means of the 35 block columns + hours since the start (cap 10)
function linear109(A) {
  const n = A.length, c = cumsum(A, NB), m5 = [], x1 = [];
  const roll = (i, w, out) => {
    const lo = Math.max(i - (w >> 1), 0), hi = Math.min(i + (w >> 1) + 1, n);
    for (let j = 0; j < NB; j++) out[j] = (c[hi][j] - c[lo][j]) / (hi - lo);
    return out;
  };
  for (let i = 0; i < n; i++) {
    const a = roll(i, 5, new Float64Array(NB)), b = roll(i, 21, new Float64Array(NB)), o = new Float32Array(109);
    o.set(A[i], 0); for (let j = 0; j < NB; j++) { o[38 + j] = a[j]; o[38 + NB + j] = b[j]; }
    o[108] = Math.min(i / 120, 10); m5.push(a); x1.push(o);
  }
  return { x1, m5 };
}

// products of the 5-epoch means, pairs (a, b) with a <= b, row by row
function products630(m5) {
  return m5.map(m => { const o = new Float32Array(630); let t = 0; for (let a = 0; a < NB; a++) for (let b = a; b < NB; b++) o[t++] = m[a] * m[b]; return o; });
}

// the twelve named columns at lags -2, -1, +1, +2 (edge epoch repeated), then value minus previous, then next minus value
function lagdiff72(x1, idx) {
  const n = x1.length, at = (i, j) => x1[Math.min(n - 1, Math.max(0, i))][idx[j]];
  return x1.map((_, i) => {
    const o = new Float32Array(72); let t = 0;
    for (const k of [-2, -1, 1, 2]) for (let j = 0; j < 12; j++) o[t++] = at(i + k, j);
    for (let j = 0; j < 12; j++) o[t++] = f32(at(i, j) - at(i - 1, j));
    for (let j = 0; j < 12; j++) o[t++] = f32(at(i + 1, j) - at(i, j));
    return o;
  });
}

function argmax(r) { let k = 0; for (let j = 1; j < r.length; j++) if (r[j] > r[k]) k = j; return k; }

// 55 columns from a posterior over the night; the posterior is rounded to 32-bit first
function pfeat55(post) {
  const p = post.map(r => Float64Array.from(r, f32)), n = p.length, c = cumsum(p, 4), a = p.map(argmax);
  const out = p.map(() => new Float32Array(55));
  const last = { 2: -1, 3: -1, 0: -1 };
  for (let i = 0; i < n; i++) {
    const o = out[i]; let t = 0;
    for (const k of [-2, -1, 0, 1, 2]) { const r = p[Math.min(n - 1, Math.max(0, i + k))]; for (let j = 0; j < 4; j++) o[t++] = r[j]; }
    for (const h of [5, 10]) { const lo = Math.max(i - h, 0), hi = Math.min(i + h + 1, n); for (let j = 0; j < 4; j++) o[t++] = (c[hi][j] - c[lo][j]) / (hi - lo); }
    for (const w of [40, 80, 160]) { const lo = Math.max(i - w, 0), k = i - lo; for (let j = 0; j < 4; j++) o[t++] = k > 0 ? (c[i][j] - c[lo][j]) / k : p[i][j]; }
    for (const w of [40, 80, 160]) { const hi = Math.min(i + w, n - 1), k = hi - i; for (let j = 0; j < 4; j++) o[t++] = k > 0 ? (c[hi + 1][j] - c[i + 1][j]) / k : p[i][j]; }
    if (a[i] in last) last[a[i]] = i;
    for (const cl of [2, 3, 0]) o[t++] = Math.min((last[cl] >= 0 ? i - last[cl] : i + 1) * 0.5, 120);
  }
  return out;
}

function softmaxRow(z) {
  let m = -Infinity, s = 0; for (const v of z) if (v > m) m = v;
  const e = z.map(v => Math.exp(v - m)); for (const v of e) s += v;
  return e.map(v => v / s);
}

function concat(a, b) { const o = new Float32Array(a.length + b.length); o.set(a, 0); o.set(b, a.length); return o; }

// one pass over the night: columns -> posterior (n x 4, 64-bit)
function runPass(ps, cols) {
  const D = cols[0].length;
  if (D !== ps.columns.length) fail('column count of a pass does not match the design');
  if (ps.kind === 'softmax' || ps.kind === 'lowrank-softmax') {
    const W = ps.W, b = ps.b, K = b.length, low = ps.kind === 'lowrank-softmax';
    const perClass = low && Array.isArray(ps.signs[0]);
    return cols.map(r => {
      const z = low ? Float64Array.from(r, (v, d) => (v - ps.mean[d]) / ps.spread[d]) : r, logit = new Array(K);
      for (let k = 0; k < K; k++) {
        let s = 0; for (let d = 0; d < D; d++) s += z[d] * W[d][k];
        s += b[k];
        if (low) {
          let l = 0;
          for (let q = 0; q < ps.V[k].length; q++) { const v = ps.V[k][q]; let t = 0; for (let d = 0; d < D; d++) t += z[d] * v[d]; l += t * t * (perClass ? ps.signs[k][q] : ps.signs[q]); }
          s += l;
        }
        logit[k] = s;
      }
      return softmaxRow(logit);
    });
  }
  fail('unknown pass kind ' + ps.kind);
}

// model: the parsed model file. night: array of rows (numbers; null or NaN = not measured). Returns n rows of 4 posteriors.
export function evaluate(model, night) {
  if (!model || model.schema !== 'tepna.stage-formula/1') fail('unknown schema');
  if (!night.length) fail('the night has no epoch');
  let F = toNight(night), X;
  const names = model.inputs.names, design = model.design;
  if (design.length === 1 && design[0] === 'inputs') {
    if (F[0].length !== names.length) fail('the night does not have the columns of inputs.names');
    const never = names.map((n, j) => (n.startsWith(NEVER_MEASURED) ? j : -1)).filter(j => j >= 0);
    if (never.length) F = F.map(r => { const o = Float32Array.from(r); for (const j of never) o[j] = NaN; return o; });
    X = prepareBlocks(F, model.inputs.blocks);
  } else {
    if (F[0].length === NB) F = F.map((r, i) => { const o = new Float32Array(NB + 1); o.set(r, 0); o[NB] = i / F.length; return o; });
    if (F[0].length !== NB + 1) fail('the EEG formula takes 35 block columns, or 36 with the position in the night');
    const idx = NAMED.map(x => { const k = names.indexOf(x); if (k < 0) fail('inputs.names lacks ' + x); return k; });
    const { x1, m5 } = linear109(prepareEeg(F)); const parts = [];
    for (const blk of design) {
      if (blk === 'linear109') parts.push(x1);
      else if (blk === 'lagdiff72') parts.push(lagdiff72(x1, idx));
      else if (blk === 'products630') parts.push(products630(m5));
      else fail('unknown design block ' + blk);
    }
    X = parts[0].map((_, i) => parts.slice(1).reduce((acc, p) => concat(acc, p[i]), parts[0][i]));
  }
  let p = null;
  for (const ps of model.passes) {
    for (let j = 0; j < names.length; j++) if (ps.columns[j] !== names[j]) fail('the first columns of a pass are not inputs.names in their order');
    let cols = X;
    if (ps.posterior_columns) { const pf = pfeat55(p); cols = X.map((r, i) => concat(r, pf[i])); }
    p = runPass(ps, cols);
  }
  return p;
}

// One true or false per epoch: true when the epoch has at least one measured value of its own. A column of the epoch
// itself has no '@±' and no '-ctx' in its name and is not time_of_night. A coverage column does not count: 0 is a true
// value there. The same holds for a column that gives the measured share of the epoch (name ends in '.meas'). A column
// that no fit night measured (NEVER_MEASURED) does not count either.
export function measured(model, night) {
  const own = [];
  model.inputs.names.forEach((n, j) => { if (!n.includes('@±') && !n.includes('-ctx') && n !== 'time_of_night' && !n.includes('coverage') && !n.endsWith('.meas') && !n.startsWith(NEVER_MEASURED)) own.push(j); });
  return night.map(r => own.some(j => Number.isFinite(r[j])));
}

// One letter per epoch, in the order of the model files' classes: W, L, D, R. With `mask` (the output of measured) an
// epoch with no measured value gets '-', not scored. Without it every epoch gets a stage, as the papers scored the nights.
export function stages(p, mask) { return p.map((r, i) => (mask && !mask[i]) ? '-' : 'WLDR'[argmax(r)]).join(''); }
