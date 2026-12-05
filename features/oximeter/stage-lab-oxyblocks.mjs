// stage-lab-oxyblocks.mjs -- a CUT of the lab's tools/stage-lab-core.mjs (sha256 6b5e835d58fd225a), made by make-slice.mjs.
// The feature blocks of the oximetry line: spo2, pulse, the context layer and the night matrix. Source text unchanged.
// The last function, oxyLineInputs, is new: it names the call the fit made.

/*
 * stage-lab-core.mjs — sleep staging from any mix of signals: feature blocks, context, a histogram GBDT, HMM
 * Copyright 2026 Michal Planicka
 * SPDX-License-Identifier: Apache-2.0
 *
 * Licensed under the Apache License, Version 2.0 (the "License"); you may not
 * use this file except in compliance with the License. See the LICENSE and
 * NOTICE files at the project root, or http://www.apache.org/licenses/LICENSE-2.0
 *
 * PURE ESM, NO node: IMPORTS — so a browser app can import the same model code it was trained with.
 *
 * THE SHAPE, and why it is this shape. Staging will grow signal by signal: SpO2 first, then pulse, ECG-HRV, motion and
 * EEG. So a NIGHT is a 30 s epoch grid plus NAMED SIGNALS, and each signal family is one FEATURE
 * BLOCK in `BLOCKS`. Adding EEG is adding a block; nothing downstream changes. A block whose input a
 * night lacks returns NaN columns — ABSENCE IS NULL — and the GBDT routes NaN down its
 * own learned branch, so a model trained with a signal still runs on a night without it.
 *
 * NOT IMPLEMENTED (declared): the eeg block. It is registered with
 * `implemented: false` so a caller asking for it gets a refusal, never zeros.
 */

export const EPOCH_S = 30;

/* ── small numeric helpers (NaN-aware: a NaN is a missing value, never a number) ─────────────────── */
const finite = (a) => a.filter(Number.isFinite);

function mean(a) {
  let s = 0;
  for (const v of a) s += v;
  return a.length ? s / a.length : NaN;
}

function std(a) {
  if (a.length < 2) return NaN;
  const m = mean(a);
  let s = 0;
  for (const v of a) s += (v - m) ** 2;
  return Math.sqrt(s / a.length);
}

function quantile(sorted, q) {
  if (!sorted.length) return NaN;
  const p = (sorted.length - 1) * q,
    i = Math.floor(p);
  return sorted[i] + (sorted[Math.min(i + 1, sorted.length - 1)] - sorted[i]) * (p - i);
}

function slope(a) {
  const n = a.length;
  if (n < 3) return NaN;
  let sx = 0,
    sy = 0,
    sxy = 0,
    sxx = 0;
  for (let i = 0; i < n; i++) {
    sx += i;
    sy += a[i];
    sxy += i * a[i];
    sxx += i * i;
  }
  return (n * sxy - sx * sy) / (n * sxx - sx * sx);
}

function meanAbsDiff(a) {
  let s = 0;
  for (let i = 1; i < a.length; i++) s += Math.abs(a[i] - a[i - 1]);
  return a.length > 1 ? s / (a.length - 1) : NaN;
}

/* Log band power of a 1 Hz series (linear detrend + Hann, direct DFT over the band's bins only). */
export function bandPower(a, lo, hi) {
  const n = a.length;
  if (n < 64) return NaN;
  const b = slope(a),
    m0 = mean(a) - (b * (n - 1)) / 2,
    x = new Float64Array(n);
  for (let i = 0; i < n; i++) x[i] = (a[i] - (m0 + b * i)) * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (n - 1)));
  let p = 0;
  for (let k = Math.ceil(lo * n); k < hi * n && k <= n / 2; k++) {
    let re = 0,
      im = 0;
    const w = (2 * Math.PI * k) / n;
    for (let i = 0; i < n; i++) {
      re += x[i] * Math.cos(w * i);
      im -= x[i] * Math.sin(w * i);
    }
    p += re * re + im * im;
  }
  return Math.log(p + 1e-6);
}

/* ── FEATURE BLOCKS ──────────────────────────────────────────────────────────────────────────────
   extract(night) → { names, cols } where cols[j] is a Float64Array(nEpochs), or null if the input is absent. */
const SCALES = [30, 60, 150, 300];

// (pre-46) 1-bit motion threshold on the per-second |a| std (g); stated, not tuned

function windowAt(s, c, h) {
  return finite(Array.from(s.subarray(Math.max(0, c - h), Math.min(s.length, c + h))));
}

function multiScale(s, n, prefix, extra) {
  const names = [],
    cols = [];
  const add = (nm) => {
    names.push(prefix + nm);
    const c = new Float64Array(n).fill(NaN);
    cols.push(c);
    return c;
  };
  for (const h of SCALES) {
    const cm = add(`mean@${2 * h}s`),
      cs = add(`sd@${2 * h}s`),
      cr = add(`p90-p10@${2 * h}s`),
      cl = add(`slope@${2 * h}s`),
      cd = add(`mad@${2 * h}s`);
    for (let i = 0; i < n; i++) {
      const w = windowAt(s, i * EPOCH_S + EPOCH_S / 2, h);
      if (w.length < h) continue; // under half the window measured: not a value
      const srt = w.slice().sort((a, b) => a - b);
      cm[i] = mean(w);
      cs[i] = std(w);
      cr[i] = quantile(srt, 0.9) - quantile(srt, 0.1);
      cl[i] = slope(w);
      cd[i] = meanAbsDiff(w);
    }
  }
  extra(add);
  return { names, cols };
}

export const BLOCKS = {
  spo2: {
    implemented: true,
    input: 'spo2',
    extract(night) {
      const s = night.signals.spo2;
      if (!s) return null; // absent → the block is absent
      const n = night.nEpochs,
        d = s.data;
      return multiScale(d, n, 'spo2.', (add) => {
        const ev = add('desat3.count@10m'),
          fr = add('desat3.frac@10m'),
          dp = add('drop.max@10m'),
          ac = add('lag1ac@10m'),
          b1 = add('lnpow.005-.02Hz'),
          b2 = add('lnpow.02-.05Hz'),
          b3 = add('lnpow.05-.1Hz');
        for (let i = 0; i < n; i++) {
          const w = windowAt(d, i * EPOCH_S + EPOCH_S / 2, 300);
          if (w.length < 300) continue;
          let run = -Infinity,
            cnt = 0,
            inD = 0,
            prev = false,
            mx = 0;
          for (const v of w) {
            run = Math.max(run, v);
            const dr = run - v,
              isD = dr >= 3;
            if (isD && !prev) cnt++;
            if (isD) inD++;
            prev = isD;
            if (dr > mx) mx = dr;
          }
          ev[i] = cnt;
          fr[i] = inD / w.length;
          dp[i] = mx;
          const m = mean(w);
          let num = 0,
            den = 0;
          for (let k = 0; k < w.length; k++) {
            den += (w[k] - m) ** 2;
            if (k) num += (w[k] - m) * (w[k - 1] - m);
          }
          ac[i] = den > 0 ? num / den : NaN;
          b1[i] = bandPower(w, 0.005, 0.02);
          b2[i] = bandPower(w, 0.02, 0.05);
          b3[i] = bandPower(w, 0.05, 0.1);
        }
      });
    }
  },
  pulse: {
    // 1 Hz pulse rate, as an oximeter reports it
    implemented: true,
    input: 'pulse',
    extract(night) {
      const s = night.signals.pulse;
      if (!s) return null;
      const n = night.nEpochs,
        d = s.data;
      return multiScale(d, n, 'pulse.', (add) => {
        const v = add('lnpow.01-.04Hz'),
          l = add('lnpow.04-.15Hz'),
          // v19 (Vaquerizo-Villar 2025, Eng Appl AI 162:112562): the macro band 0.004–0.020 Hz (wake high, REM 0.010–0.020)
          // and the respiratory-modulation band 0.18–0.40 Hz (NREM) — an oximeter's 1 Hz PR DOES carry it; both over the
          // same 10-min window (resolution 1/600 Hz).
          m = add('lnpow.004-.02Hz'),
          r = add('lnpow.18-.40Hz');
        for (let i = 0; i < n; i++) {
          const w = windowAt(d, i * EPOCH_S + EPOCH_S / 2, 300);
          if (w.length < 300) continue;
          v[i] = bandPower(w, 0.01, 0.04);
          l[i] = bandPower(w, 0.04, 0.15);
          m[i] = bandPower(w, 0.004, 0.02);
          r[i] = bandPower(w, 0.18, 0.4);
        }
      });
    }
  }
};

/* ── CONTEXT: per-night robust normalisation + multi-scale temporal context, for ANY block ────────
   Night-relative because the literature and our own data agree the absolute levels vary by person
   (Schumann 2010: alpha1 depends on age). NaN stays NaN — normalisation never invents a value. */
export const CONTEXT_EPOCHS = [2, 10, 30];

export function withContext(block, n) {
  const names = [],
    cols = [];
  for (let j = 0; j < block.cols.length; j++) {
    const c = block.cols[j],
      f = finite(Array.from(c)).sort((a, b) => a - b);
    const med = quantile(f, 0.5),
      iqr = quantile(f, 0.75) - quantile(f, 0.25) || 1;
    const z = Float64Array.from(c, (v) => (Number.isFinite(v) && f.length >= 10 ? (v - med) / iqr : NaN));
    names.push(block.names[j]);
    cols.push(z);
    for (const k of CONTEXT_EPOCHS) {
      // centred mean over the finite values in ±k epochs
      const m = new Float64Array(n).fill(NaN);
      for (let i = 0; i < n; i++) {
        let s = 0,
          q = 0;
        for (let t = Math.max(0, i - k); t <= Math.min(n - 1, i + k); t++)
          if (Number.isFinite(z[t])) {
            s += z[t];
            q++;
          }
        if (q) m[i] = s / q;
      }
      names.push(`${block.names[j]}@±${k}ep`);
      cols.push(m);
      if (k === CONTEXT_EPOCHS[CONTEXT_EPOCHS.length - 1]) {
        names.push(`${block.names[j]}-ctx${k}`);
        cols.push(Float64Array.from(z, (v, i) => v - m[i]));
      }
    }
  }
  return { names, cols };
}

/* The column names a block produces, derived from an all-missing one-epoch night — so a night that
   LACKS the signal still yields the identical layout, filled with NaN (absent, never zero). */
const _layout = {};

export function blockLayout(b) {
  if (!_layout[b]) {
    const B = BLOCKS[b];
    const dummy = { nEpochs: 1, signals: { [B.input]: { fs: 1, data: new Float64Array(EPOCH_S).fill(NaN) } } };
    let raw = B.extract(dummy);
    if (!raw) raw = B.extract({ nEpochs: 40, signals: { [B.input]: { fs: 2, kind: 'angle', data: new Float64Array(2 * 1200).fill(NaN) } } }); // v35: resp/posture refuse a 30 s dummy
    if (!raw) throw new Error(`block "${b}" yields no layout from an all-NaN night`);
    _layout[b] = B.raw ? raw.names : withContext(raw, 1).names; // a raw block keeps its own names (no context columns)
  }
  return _layout[b];
}

/* A night's feature matrix: the requested blocks (each with context) + time of night. Refuses an
   unimplemented block by name. Returns { names, X: Float32Array(n*k), k }. */
export function nightFeatures(night, blockNames) {
  const n = night.nEpochs,
    names = [],
    cols = [];
  for (const b of blockNames) {
    const B = BLOCKS[b];
    if (!B) throw new Error(`unknown feature block "${b}"`);
    if (!B.implemented) throw new Error(`feature block "${b}" is declared but NOT IMPLEMENTED`);
    const raw = B.extract(night);
    if (raw) {
      const ctx = B.raw ? raw : withContext(raw, n); // v37F: a raw block's columns enter as they are
      names.push(...ctx.names);
      cols.push(...ctx.cols);
    } else
      for (const nm of blockLayout(b)) {
        names.push(nm);
        cols.push(new Float64Array(n).fill(NaN));
      }
  }
  names.push('time_of_night');
  cols.push(Float64Array.from({ length: n }, (_, i) => i / n));
  const k = cols.length,
    X = new Float32Array(n * k);
  for (let j = 0; j < k; j++) for (let i = 0; i < n; i++) X[i * k + j] = cols[j][i];
  return { names, X, k };
}

/* ── VIRTUAL OXIMETER: one SpO2 device for every cohort (run record 6, v9) ─────────────────────────────
   Labs differ in averaging time (2–16 s), resolution (whole % vs decimals) and sampling; the variability
   and desaturation features measure those device habits, so they do not carry across labs. Harmonise
   every night to the same device: per-second SpO2 → centred 8 s moving mean over the measured seconds
   (so every source ends at least that smooth) → rounded to whole percent. Missing stays missing (section ∅). */
export function harmonizeSpo2(d, avgS = 8) {
  const n = d.length,
    out = new Float64Array(n).fill(NaN),
    h = avgS >> 1;
  for (let i = 0; i < n; i++) {
    if (!Number.isFinite(d[i])) continue;
    let s = 0,
      q = 0;
    for (let j = Math.max(0, i - h); j < Math.min(n, i + avgS - h); j++)
      if (Number.isFinite(d[j])) {
        s += d[j];
        q++;
      }
    out[i] = Math.round(s / q);
  }
  return out;
}

/* The inputs of the oximetry line, as the fit read them: blocks spo2 and pulse with context, then time_of_night: 256 columns.
   night = { nEpochs, signals: { spo2: { data } or absent, pulse: { data } or absent } }, one value a second, NaN = not measured.
   Returns { names, X, k } with X a Float32Array of nEpochs * 256, NaN = not measured. */
export function oxyLineInputs(night) {
  return nightFeatures({ nEpochs: night.nEpochs, signals: { spo2: night.signals.spo2, pulse: night.signals.pulse } }, ['spo2', 'pulse']);
}
