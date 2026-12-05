// per-second-series.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* The per-second series that the raw-seconds networks read. Three blocks, one per line:
     sec1hz     oximeter: blood oxygen, pulse rate                      (2 series)
     sec1hz-e   heart:    heart rate, beat amplitude, chest effort belt (3 series)
     sec1hz-g   EEG:      log power in six bands                        (6 series)
   Each gives, per 30 s epoch, the 30 per-second values of every series (NaN = not measured).
   This is the code the fits used; no statement is changed. */
import { EEG_BANDS, EEG_SEC_WIN_S } from '../eeg/stage-lab-core.excerpt.mjs';
const EPOCH_S = 30;

export const SECOND_BLOCKS = {
  sec1hz: {
    /* run record 54.3 — the 1-Hz SpO₂ and pulse-rate SAMPLES themselves, RAW, for the whole-night raw-seconds network:
       per epoch the 30 per-second values of each signal (sec.spo2.s00…s29, sec.pulse.s00…s29), NaN where a second was
       not measured. No statistic and no context: the net reads the series, and the extractor supplies only the
       loader's grid, labels, harmonisation and gates, so the raw-seconds network sees exactly the nights and seconds the oxy1 line
       sees. A signal that is not at 1 Hz is an error (the loader's secondMedians makes both 1 Hz), never a guess. */
    implemented: true,
    input: 'spo2',
    raw: true,
    extract(night) {
      const n = night.nEpochs,
        names = [],
        cols = [];
      for (const nm of ['spo2', 'pulse']) {
        const s = night.signals[nm];
        if (s && s.data && s.fs !== 1) throw new Error(`sec1hz: ${nm} at ${s.fs} Hz, expected 1 Hz`);
        const d = s && s.data ? s.data : null;
        for (let k = 0; k < EPOCH_S; k++) {
          names.push(`sec.${nm}.s${String(k).padStart(2, '0')}`);
          const c = new Float64Array(n).fill(NaN);
          if (d)
            for (let i = 0; i < n; i++) {
              const v = d[i * EPOCH_S + k];
              if (Number.isFinite(v)) c[i] = v;
            }
          cols.push(c);
        }
      }
      return { names, cols };
    }
  },
  'sec1hz-e': {
    /* run record 70 (2026-11-15) — the ECG line's per-second series, RAW, for a whole-night U-Net beside the feature net (the ECG
       twin of sec1hz): per epoch 30 per-second values of three series, NaN where a second was not measured.
         sec.ihr.s00…s29   heart rate in 1/min from the beat times: 60/RR held from the second of one beat to the second
                           of the next, RR outside 0.3–2 s absent (pulseFromBeatTimes without its 4 s mean);
         sec.ramp.s00…s29  the beat amplitude (the loader's `amp`: the lead at the beat minus the local median) of the
                           latest beat in that second or the second before it — the ECG-derived breathing series, there
                           on every night that has a lead;
         sec.resp.s00…s29  the thorax effort belt, mean of each second (any sample rate >= 1 Hz); absent on a night
                           without a belt, never derived.
       No statistic and no context. The beats and the belt are the ones the ecg2r and resp blocks read, on the same grid. */
    implemented: true,
    input: 'ecg',
    raw: true,
    extract(night) {
      const n = night.nEpochs,
        S = n * EPOCH_S,
        e = night.signals.ecg,
        r = night.signals.resp,
        ser = { ihr: new Float64Array(S).fill(NaN), ramp: new Float64Array(S).fill(NaN), resp: new Float64Array(S).fill(NaN) };
      if (e && e.t) {
        const t = e.t;
        for (let j = 1; j < t.length; j++) {
          const rr = t[j] - t[j - 1];
          if (!(rr >= 0.3 && rr <= 2)) continue;
          for (let k = Math.max(0, Math.floor(t[j - 1])), hi = Math.min(S, Math.ceil(t[j])); k < hi; k++) ser.ihr[k] = 60 / rr;
        }
        if (e.amp)
          for (let j = 0; j < t.length; j++) {
            if (!Number.isFinite(e.amp[j]) || !(t[j] >= 0)) continue;
            for (let k = Math.floor(t[j]), hi = Math.min(S, Math.floor(t[j]) + 2); k < hi; k++) ser.ramp[k] = e.amp[j];
          }
      }
      if (r && r.data) {
        if (!(r.fs >= 1)) throw new Error(`sec1hz-e: resp at ${r.fs} Hz, expected >= 1 Hz`);
        for (let k = 0; k < S; k++) {
          let a = 0,
            m = 0;
          for (let i = Math.round(k * r.fs), hi = Math.min(r.data.length, Math.round((k + 1) * r.fs)); i < hi; i++)
            if (Number.isFinite(r.data[i])) {
              a += r.data[i];
              m++;
            }
          if (m) ser.resp[k] = a / m;
        }
      }
      const names = [],
        cols = [];
      for (const nm of ['ihr', 'ramp', 'resp'])
        for (let k = 0; k < EPOCH_S; k++) {
          names.push(`sec.${nm}.s${String(k).padStart(2, '0')}`);
          const c = new Float64Array(n);
          for (let i = 0; i < n; i++) c[i] = ser[nm][i * EPOCH_S + k];
          cols.push(c);
        }
      return { names, cols };
    }
  },
  'sec1hz-g': {
    /* run record 72 (2026-11-15) — the EEG line's per-second series, RAW, for a whole-night U-Net beside the feature net (the EEG
       twin of sec1hz-e): per epoch 30 per-second values of six series, NaN where a second was not measured.
         sec.<band>.s00…s29   log10 of the mean-square power of ONE derivation in the band, from a 2 s Hann window
                              centred on that second (eegBandSeconds below; bands = EEG_BANDS).
       The unit of the signal is whatever the loader hands over: a scale factor is one additive constant per night
       and the net's per-night robust scaling removes it, so the block needs no calibrated microvolts (run record 72.10 b).
       No statistic and no context. Input contract: `night.signals.eeg = { fs, data }`, one derivation, samples that
       were not measured (rail, dropout) already NaN. */
    implemented: true,
    input: 'eeg',
    raw: true,
    extract(night) {
      const n = night.nEpochs,
        S = n * EPOCH_S,
        g = night.signals.eeg,
        P = g && g.data ? eegBandSeconds(g.data, g.fs, S) : null,
        names = [],
        cols = [];
      for (let b = 0; b < EEG_BANDS.length; b++)
        for (let k = 0; k < EPOCH_S; k++) {
          names.push(`sec.${EEG_BANDS[b][0]}.s${String(k).padStart(2, '0')}`);
          const c = new Float64Array(n).fill(NaN);
          if (P) for (let i = 0; i < n; i++) c[i] = P[b][i * EPOCH_S + k];
          cols.push(c);
        }
      return { names, cols };
    }
  }
};

/* For each of S seconds: log10 mean-square power per band of x (fs Hz) in the EEG_SEC_WIN_S window centred on the
   middle of that second. The window's Hann-weighted mean is removed first (an electrode offset must not read as
   delta), then sum |X_m|^2 * 2 / (N * sum w^2) over the band's bins: a sine of amplitude A inside a band gives A^2/2.
   NaN for a second whose window leaves the record, holds a sample that is not finite, or is flat. */
export function eegBandSeconds(x, fs, S) {
  if (!(fs >= 100)) throw new Error(`eegBandSeconds: ${fs} Hz, expected >= 100 Hz`);
  const N = Math.round(EEG_SEC_WIN_S * fs),
    df = fs / N,
    nb = EEG_BANDS.length,
    out = EEG_BANDS.map(() => new Float64Array(S).fill(NaN)),
    w = new Float64Array(N);
  let sw = 0,
    sw2 = 0;
  for (let i = 0; i < N; i++) {
    w[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N);
    sw += w[i];
    sw2 += w[i] * w[i];
  }
  const m0 = Math.round(EEG_BANDS[0][1] / df),
    m1 = Math.round(EEG_BANDS[nb - 1][2] / df), // bins m0 … m1-1
    nm = m1 - m0,
    C = new Float64Array(nm * N),
    Sn = new Float64Array(nm * N),
    band = new Int8Array(nm).fill(-1);
  for (let m = m0; m < m1; m++) {
    const f = m * df;
    for (let b = 0; b < nb; b++) if (f >= EEG_BANDS[b][1] - 1e-9 && f < EEG_BANDS[b][2] - 1e-9) band[m - m0] = b;
    for (let i = 0; i < N; i++) {
      const a = (2 * Math.PI * m * i) / N;
      C[(m - m0) * N + i] = Math.cos(a);
      Sn[(m - m0) * N + i] = Math.sin(a);
    }
  }
  const bad = new Int32Array(x.length + 1);
  for (let i = 0; i < x.length; i++) bad[i + 1] = bad[i] + (Number.isFinite(x[i]) ? 0 : 1);
  const y = new Float64Array(N),
    acc = new Float64Array(nb),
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
    if (!(hi > lo)) continue; // flat: not measured
    mu /= sw;
    for (let i = 0; i < N; i++) y[i] = (x[i0 + i] - mu) * w[i];
    acc.fill(0);
    for (let j = 0; j < nm; j++) {
      if (band[j] < 0) continue;
      let re = 0,
        im = 0;
      for (let i = 0, o = j * N; i < N; i++) {
        re += y[i] * C[o + i];
        im += y[i] * Sn[o + i];
      }
      acc[band[j]] += re * re + im * im;
    }
    for (let b = 0; b < nb; b++) if (acc[b] > 0) out[b][k] = Math.log10(acc[b] * norm);
  }
  return out;
}
