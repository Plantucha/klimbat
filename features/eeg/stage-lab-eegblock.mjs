// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* stage-lab-eegblock.mjs — run record 72.4, 72.10 (e), 72.2n: arm L's per-epoch feature block `eeg`.

   One EEG derivation in, 35 columns per 30 s epoch out. Every column is free of the signal's unit: the device's µV scale
   is not verified (72.10 b), so a night multiplied by any constant must give the same row. Three means are used:
     · shares, ratios and frequencies need no scale;
     · a log power has the NIGHT's median of that column subtracted;
     · the event detectors of arm F (slow waves, spindles, eye movements, arousals) run on the night in the per-night
       amplitude form of 72.2g (the night times refUv / its own median absolute amplitude), on EVERY night.
   NaN = not measured (an epoch with fewer than `minSeconds` measured seconds; a night without the signal).

   Spectra: per second, a 2 s Hann window centred on the second, 0.5 Hz bins from 0.5 Hz up to (not including) 45 Hz —
   the windows and the band edges of block sec1hz-g (EEG_BANDS, EEG_SEC_WIN_S in stage-lab-core.mjs). Hjorth parameters
   are computed FROM THE SPECTRUM (moments of the 0.5–45 Hz power), not from sample differences: a sample difference
   depends on the sampling rate and on what lies above 45 Hz, and the fit pools nights from 128 to 512 Hz.

   This file reads no label. It is not part of the browser bundle (it imports the lab's EEG tools). */
import { EEG_BANDS, EEG_SEC_WIN_S } from './stage-lab-core.excerpt.mjs';
import { epochEvidence } from './stage-lab-eeg.mjs';
import { nightAmplitude, AMP72 } from './stage-lab-eegrule.mjs';

export const EEGBLOCK = {
  band: [EEG_BANDS[0][1], EEG_BANDS[EEG_BANDS.length - 1][2]], // 0.5–45 Hz
  minSeconds: 15, // an epoch needs 15 measured seconds for a spectral value (the rule of arm F's 30–45 Hz power)
  minMeasured: 0.5, // … and half of its samples for an event value
  sef: 0.95, // spectral edge: the lowest bin at which the summed power reaches 95 % of the band's power
  ratios: [
    ['delta', 'beta'],
    ['theta', 'alpha'],
    ['delta', 'theta']
  ]
};
const EPOCH_S = 30,
  BN = EEG_BANDS.map((b) => b[0]);

export const EEG_NAMES = [
  ...BN.map((b) => `eeg.lp.${b}`), // mean over the epoch's seconds of log10 band power, minus the night's median
  ...BN.map((b) => `eeg.sd.${b}`), // SD over the epoch's seconds of log10 band power
  ...BN.map((b) => `eeg.rel.${b}`), // share of the band in the 0.5–45 Hz power of the epoch's mean spectrum
  ...EEGBLOCK.ratios.map(([a, b]) => `eeg.r.${a}_${b}`), // log10 of the ratio of two band powers (mean spectrum)
  'eeg.hj.act', // log10 of the 0.5–45 Hz power, minus the night's median
  'eeg.hj.mob', // sqrt(sum f^2 P / sum P), Hz
  'eeg.hj.cmp', // sqrt(sum f^4 P / sum f^2 P) / mobility
  'eeg.sef95', // Hz
  'eeg.sent', // Shannon entropy of the bin shares, divided by ln(number of bins)
  'eeg.ev.alpha', // share of the epoch's seconds that carry alpha
  'eeg.ev.sw', // share of the epoch inside slow waves
  'eeg.ev.spn', // spindles (count)
  'eeg.ev.spd', // spindles per measured minute
  'eeg.ev.kc', // isolated long slow waves (count)
  'eeg.ev.eye', // eye-movement events read from the same series (count)
  'eeg.ev.hf', // log10 of the epoch's 30–45 Hz power over the night's median
  'eeg.ev.arousal', // 1 when an arousal starts in the epoch
  'eeg.meas' // share of the epoch's samples that were measured
];

/* Per second k < S: the power of each 0.5 Hz bin in EEGBLOCK.band (a sine of amplitude A on a bin gives A^2/2 over its
   three bins). ok[k] = 0 when the window leaves the record, holds a sample that is not finite, or is flat. */
export function secondBins(x, fs, S) {
  const N = Math.round(EEG_SEC_WIN_S * fs);
  if (!(fs >= 100) || Math.abs(N - EEG_SEC_WIN_S * fs) > 1e-9) throw new Error(`secondBins: ${fs} Hz, expected >= 100 Hz and a whole number of samples per window`);
  const df = fs / N,
    m0 = Math.round(EEGBLOCK.band[0] / df),
    m1 = Math.round(EEGBLOCK.band[1] / df),
    nm = m1 - m0,
    w = new Float64Array(N),
    C = new Float64Array(nm * N),
    Sn = new Float64Array(nm * N);
  let sw = 0,
    sw2 = 0;
  for (let i = 0; i < N; i++) {
    w[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N);
    sw += w[i];
    sw2 += w[i] * w[i];
  }
  for (let j = 0; j < nm; j++)
    for (let i = 0; i < N; i++) {
      const a = (2 * Math.PI * (m0 + j) * i) / N;
      C[j * N + i] = Math.cos(a);
      Sn[j * N + i] = Math.sin(a);
    }
  const bad = new Int32Array(x.length + 1);
  for (let i = 0; i < x.length; i++) bad[i + 1] = bad[i] + (Number.isFinite(x[i]) ? 0 : 1);
  const P = new Float64Array(S * nm).fill(NaN),
    ok = new Uint8Array(S),
    y = new Float64Array(N),
    norm = 2 / (N * sw2);
  for (let k = 0; k < S; k++) {
    const i0 = Math.round((k + 0.5) * fs) - (N >> 1);
    if (i0 < 0 || i0 + N > x.length || bad[i0 + N] - bad[i0] > 0) continue;
    let mu = 0,
      lo = Infinity,
      hi = -Infinity;
    for (let i = 0; i < N; i++) {
      const v = x[i0 + i];
      mu += w[i] * v;
      if (v < lo) lo = v;
      if (v > hi) hi = v;
    }
    if (!(hi > lo)) continue;
    mu /= sw;
    for (let i = 0; i < N; i++) y[i] = (x[i0 + i] - mu) * w[i];
    for (let j = 0; j < nm; j++) {
      let re = 0,
        im = 0;
      const o = j * N;
      for (let i = 0; i < N; i++) {
        re += y[i] * C[o + i];
        im += y[i] * Sn[o + i];
      }
      P[k * nm + j] = (re * re + im * im) * norm;
    }
    ok[k] = 1;
  }
  const f = Float64Array.from({ length: nm }, (_, j) => (m0 + j) * df),
    band = Int8Array.from(f, (v) => EEG_BANDS.findIndex((b) => v >= b[1] - 1e-9 && v < b[2] - 1e-9));
  return { P, ok, nm, f, band };
}

/* The spectral columns of n epochs, before any night median is removed. Arrays of length n, NaN where an epoch has
   fewer than EEGBLOCK.minSeconds measured seconds. */
export function epochSpectral(sb, n) {
  const nb = EEG_BANDS.length,
    arr = () => new Float64Array(n).fill(NaN),
    out = { lp: BN.map(arr), sd: BN.map(arr), rel: BN.map(arr), ratio: EEGBLOCK.ratios.map(arr), act: arr(), mob: arr(), cmp: arr(), sef: arr(), sent: arr(), seconds: new Int32Array(n) },
    { P, ok, nm, f, band } = sb,
    S = ok.length,
    Pm = new Float64Array(nm),
    pb = new Float64Array(nb),
    s1 = new Float64Array(nb),
    s2 = new Float64Array(nb),
    cnt = new Int32Array(nb);
  for (let e = 0; e < n; e++) {
    Pm.fill(0);
    s1.fill(0);
    s2.fill(0);
    cnt.fill(0);
    let m = 0;
    for (let k = e * EPOCH_S; k < (e + 1) * EPOCH_S && k < S; k++) {
      if (!ok[k]) continue;
      m++;
      pb.fill(0);
      for (let j = 0; j < nm; j++) {
        const v = P[k * nm + j];
        Pm[j] += v;
        if (band[j] >= 0) pb[band[j]] += v;
      }
      for (let b = 0; b < nb; b++)
        if (pb[b] > 0) {
          const l = Math.log10(pb[b]);
          s1[b] += l;
          s2[b] += l * l;
          cnt[b]++;
        }
    }
    out.seconds[e] = m;
    if (m < EEGBLOCK.minSeconds) continue;
    let tot = 0,
      m2 = 0,
      m4 = 0;
    pb.fill(0);
    for (let j = 0; j < nm; j++) {
      Pm[j] /= m;
      tot += Pm[j];
      m2 += f[j] * f[j] * Pm[j];
      m4 += f[j] ** 4 * Pm[j];
      if (band[j] >= 0) pb[band[j]] += Pm[j];
    }
    if (!(tot > 0)) continue;
    for (let b = 0; b < nb; b++) {
      if (cnt[b] >= EEGBLOCK.minSeconds) {
        out.lp[b][e] = s1[b] / cnt[b];
        out.sd[b][e] = Math.sqrt(Math.max(0, s2[b] / cnt[b] - (s1[b] / cnt[b]) ** 2));
      }
      out.rel[b][e] = pb[b] / tot;
    }
    EEGBLOCK.ratios.forEach(([a, b], r) => {
      const pa = pb[BN.indexOf(a)],
        q = pb[BN.indexOf(b)];
      if (pa > 0 && q > 0) out.ratio[r][e] = Math.log10(pa / q);
    });
    out.act[e] = Math.log10(tot);
    out.mob[e] = Math.sqrt(m2 / tot);
    out.cmp[e] = m2 > 0 ? Math.sqrt(m4 / m2) / out.mob[e] : NaN;
    let cum = 0,
      H = 0;
    out.sef[e] = f[nm - 1];
    for (let j = 0, found = false; j < nm; j++) {
      const p = Pm[j] / tot;
      if (p > 0) H -= p * Math.log(p);
      cum += p;
      if (!found && cum >= EEGBLOCK.sef - 1e-12) {
        out.sef[e] = f[j];
        found = true;
      }
    }
    out.sent[e] = H / Math.log(nm);
  }
  return out;
}

const medianOf = (v) => {
  const a = Float64Array.from(v).sort();
  return a.length ? (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2) : NaN;
};
function minusNightMedian(src, dst) {
  const med = medianOf(Array.from(src).filter(Number.isFinite));
  for (let e = 0; e < src.length; e++) dst[e] = Number.isFinite(src[e]) ? src[e] - med : NaN;
}

/* The block: night.signals.eeg = { fs, data } (one derivation, NaN = not measured) → { names, cols }. */
export function eegBlockExtract(night) {
  const n = night.nEpochs,
    g = night.signals && night.signals.eeg,
    cols = EEG_NAMES.map(() => new Float64Array(n).fill(NaN)),
    col = Object.fromEntries(EEG_NAMES.map((nm, i) => [nm, cols[i]]));
  if (!g || !g.data) return { names: EEG_NAMES, cols };
  const x = g.data,
    fs = g.fs,
    L = Math.round(EPOCH_S * fs),
    sp = epochSpectral(secondBins(x, fs, n * EPOCH_S), n);
  BN.forEach((b, i) => {
    minusNightMedian(sp.lp[i], col[`eeg.lp.${b}`]);
    col[`eeg.sd.${b}`].set(sp.sd[i]);
    col[`eeg.rel.${b}`].set(sp.rel[i]);
  });
  EEGBLOCK.ratios.forEach(([a, b], r) => col[`eeg.r.${a}_${b}`].set(sp.ratio[r]));
  minusNightMedian(sp.act, col['eeg.hj.act']);
  col['eeg.hj.mob'].set(sp.mob);
  col['eeg.hj.cmp'].set(sp.cmp);
  col['eeg.sef95'].set(sp.sef);
  col['eeg.sent'].set(sp.sent);
  const meas = col['eeg.meas'];
  for (let e = 0; e < n; e++) {
    let fin = 0;
    for (let i = e * L; i < (e + 1) * L && i < x.length; i++) if (Number.isFinite(x[i])) fin++;
    meas[e] = fin / L;
  }
  const amp = nightAmplitude(x, fs);
  if (amp > 0) {
    const k = AMP72.refUv / amp,
      xs = Float64Array.from(x, (v) => v * k),
      ev = epochEvidence(xs, fs, { eye: xs });
    for (let e = 0; e < n && e < ev.length; e++) {
      const r = ev[e];
      if (!(r.measured >= EEGBLOCK.minMeasured)) continue;
      col['eeg.ev.alpha'][e] = r.alphaShare;
      col['eeg.ev.sw'][e] = r.swShare;
      col['eeg.ev.spn'][e] = r.spindles;
      col['eeg.ev.spd'][e] = r.spindles / (0.5 * r.measured);
      col['eeg.ev.kc'][e] = r.kc;
      col['eeg.ev.eye'][e] = r.rem === null ? NaN : r.rem;
      col['eeg.ev.hf'][e] = r.hfRatio > 0 ? Math.log10(r.hfRatio) : NaN;
      col['eeg.ev.arousal'][e] = r.arousal ? 1 : 0;
    }
  }
  return { names: EEG_NAMES, cols };
}

/* raw: the 35 columns enter the feature file as they are (72.2n leaves the rolling context windows out). */
export const eegBlock = { implemented: true, input: 'eeg', raw: true, extract: eegBlockExtract };
