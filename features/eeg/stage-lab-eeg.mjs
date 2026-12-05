// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* stage-lab-eeg.mjs — run record 72: the EEG event detectors of the formula arm (`eegrule72`) and of the `eeg` feature block.
   Every constant carries its source: a published definition as recorded in run record 72.2b, or "this section's choice".
   Nothing in this file was fitted on a labelled night. Checked on synthetic signals by stage-lab-eeg-selftest.mjs. */

/* Slow oscillation — the 2004 zero-crossing criteria (run record 72.2b): band-pass 0.1–4 Hz; a negative-going zero crossing
   and the next positive-going one 0.3–1.0 s apart; negative peak below −80 µV; negative-to-positive peak-to-peak above
   140 µV. `aasm` = the scoring manual's amplitude figure (75 µV peak-to-peak, no separate negative-peak figure), the
   form 72.10 (d) uses on a calibrated frontal-to-mastoid derivation. */
export const SLOW = {
  band: [0.1, 4],
  halfWaveS: [0.3, 1.0],
  published: { negUv: -80, p2pUv: 140 },
  aasm: { negUv: 0, p2pUv: 75 }
};

/* One second-order Butterworth section (Q = 1/√2) as a biquad; `kind` 'hp' or 'lp'. This section's choice of filter:
   the sources give the band, not the filter. */
function biquad(kind, f0, fs, Q = Math.SQRT1_2) {
  const w = (2 * Math.PI * f0) / fs,
    c = Math.cos(w),
    al = Math.sin(w) / (2 * Q),
    a0 = 1 + al;
  const b = kind === 'lp' ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : [(1 + c) / 2, -(1 + c), (1 + c) / 2];
  return { b: b.map((v) => v / a0), a: [-2 * c / a0, (1 - al) / a0] };
}
function run(q, x) {
  const y = new Float64Array(x.length);
  let x1 = 0,
    x2 = 0,
    y1 = 0,
    y2 = 0;
  for (let i = 0; i < x.length; i++) {
    const v = q.b[0] * x[i] + q.b[1] * x1 + q.b[2] * x2 - q.a[0] * y1 - q.a[1] * y2;
    x2 = x1;
    x1 = x[i];
    y2 = y1;
    y1 = v;
    y[i] = v;
  }
  return y;
}
const rev = (x) => Float64Array.from(x).reverse();

/* Zero-phase band-pass: high-pass at lo and low-pass at hi, each run forward and backward. A sample that is not finite
   enters the filter as 0 (after the record's mean is removed); the caller gets the mask back and must not use an event that touches it. */
export function bandpass(x, fs, lo, hi, order = 2) {
  const bad = new Uint8Array(x.length),
    z = new Float64Array(x.length);
  let sum = 0,
    m = 0;
  for (let i = 0; i < x.length; i++)
    if (Number.isFinite(x[i])) {
      sum += x[i];
      m++;
    }
  const mean = m ? sum / m : 0; // the record's own offset is removed first: a step of an electrode offset into a 0.1 Hz high-pass rings for ~20 s
  for (let i = 0; i < x.length; i++) {
    if (Number.isFinite(x[i])) z[i] = x[i] - mean;
    else bad[i] = 1;
  }
  let y = z;
  /* order 2 (the slow-oscillation band, wide): one section per edge at the nominal edge.
     order N > 2 (the narrow spindle bands): a Butterworth of order N per edge as N/2 sections, with each cutoff moved
     by (sqrt(2) - 1)^(1/(2N)) so that the forward-and-backward response is -3 dB exactly AT the nominal edge. */
  const secs = [];
  if (order === 2) secs.push(biquad('hp', lo, fs), biquad('lp', hi, fs));
  else {
    const k = Math.pow(Math.SQRT2 - 1, 1 / (2 * order));
    for (let j = 0; j < order / 2; j++) {
      const Q = 1 / (2 * Math.cos((Math.PI * (2 * j + 1)) / (2 * order)));
      secs.push(biquad('hp', lo * k, fs, Q), biquad('lp', hi / k, fs, Q));
    }
  }
  for (const q of secs) y = rev(run(q, rev(run(q, y))));
  return { y, bad };
}

/* The slow oscillations of x (µV, fs Hz) by the criteria `crit` ({ negUv, p2pUv }). Each event: t0 = the negative-going
   zero crossing, tz = the positive-going one, t1 = the end of the positive half-wave (the next negative-going crossing,
   at most 1 s after tz), neg = the negative peak, p2p = positive peak minus negative peak. An event within `guardS`
   of a sample that was not measured is dropped. */
export function detectSlowWaves(x, fs, crit = SLOW.published, guardS = 1) {
  const { y, bad } = bandpass(x, fs, SLOW.band[0], SLOW.band[1]),
    cum = new Int32Array(y.length + 1),
    out = [],
    g = Math.round(guardS * fs),
    maxPos = Math.round(1.0 * fs);
  for (let i = 0; i < y.length; i++) cum[i + 1] = cum[i] + bad[i];
  let i = 1;
  while (i < y.length) {
    if (!(y[i - 1] >= 0 && y[i] < 0)) {
      i++;
      continue;
    }
    const a = i;
    let j = a,
      neg = 0;
    while (j < y.length && y[j] < 0) {
      if (y[j] < neg) neg = y[j];
      j++;
    }
    if (j >= y.length) break;
    let k = j,
      pos = 0;
    while (k < y.length && y[k] >= 0 && k - j < maxPos) {
      if (y[k] > pos) pos = y[k];
      k++;
    }
    const half = (j - a) / fs;
    if (half >= SLOW.halfWaveS[0] && half <= SLOW.halfWaveS[1] && neg < crit.negUv && pos - neg > crit.p2pUv) {
      const lo = Math.max(0, a - g),
        hi = Math.min(y.length, k + g);
      if (cum[hi] - cum[lo] === 0) out.push({ t0: a / fs, tz: j / fs, t1: k / fs, neg, p2p: pos - neg });
    }
    i = j;
  }
  return out;
}

/* Share of each 30 s epoch covered by slow oscillations (t0…t1), the quantity the manual's "20 % of the epoch" refers to. */
export function slowWaveFraction(events, nEpochs, epochS = 30) {
  const f = new Float64Array(nEpochs);
  for (const e of events)
    for (let ep = Math.max(0, Math.floor(e.t0 / epochS)); ep <= Math.min(nEpochs - 1, Math.floor(e.t1 / epochS)); ep++)
      f[ep] += Math.max(0, Math.min(e.t1, (ep + 1) * epochS) - Math.max(e.t0, ep * epochS)) / epochS;
  return f;
}

/* Sleep spindle — the published single-channel four-feature detector (run record 72.2b, constants read at the paper):
   sigma band 11–16 Hz, broadband 0.3–30 Hz, windows of 0.3 s stepped 0.1 s;
     abs  = log10 of the mean squared sigma signal                                   threshold 1.25 (log10 µV²)
     rel  = log10 (sigma power / 4.5–30 Hz power), z-scored against a 30 s baseline  threshold 1.6
     cov  = log10 of the covariance of the broadband and the sigma signal, z-scored  threshold 1.3
     corr = that covariance over the product of the two standard deviations          threshold 0.69
   The baseline mean and SD use only the values between the 10th and the 90th percentile of the 30 s around a window.
   A spindle = consecutive windows passing all four, extended while abs and cov still pass, kept when 0.3–2.5 s long.
   The thresholds were set by their authors on a central derivation and are valid for 11–16 Hz only.
   This section's choices (the paper's supplement was not read): the filters (Butterworth of order 8 per edge, zero-phase,
   -3 dB at the nominal edges; a 13 Hz sine keeps 0.92 of its power), band
   powers taken in the time domain, and the baseline statistics recomputed once per second instead of once per window. */
export const A7 = {
  sigma: [11, 16],
  broad: [0.3, 30],
  relBand: [4.5, 30],
  winS: 0.3,
  stepS: 0.1,
  baselineS: 30,
  pct: [0.1, 0.9],
  thr: { abs: 1.25, rel: 1.6, cov: 1.3, corr: 0.69 },
  durS: [0.3, 2.5],
  order: 8 // this section's choice: a second-order section per edge halves a 13 Hz spindle and passes 20 Hz (selftest)
};

/* The four features per window. NaN where a window holds a sample that was not measured, or a logarithm has no value. */
export function a7Features(x, fs) {
  const sg = bandpass(x, fs, A7.sigma[0], A7.sigma[1], A7.order),
    bb = bandpass(x, fs, A7.broad[0], A7.broad[1], A7.order).y,
    rb = bandpass(x, fs, A7.relBand[0], A7.relBand[1], A7.order).y,
    s = sg.y,
    W = Math.round(A7.winS * fs),
    step = Math.round(A7.stepS * fs),
    n = Math.max(0, Math.floor((x.length - W) / step) + 1),
    cum = new Int32Array(x.length + 1),
    abs = new Float64Array(n).fill(NaN),
    relRaw = new Float64Array(n).fill(NaN),
    covRaw = new Float64Array(n).fill(NaN),
    corr = new Float64Array(n).fill(NaN);
  for (let i = 0; i < x.length; i++) cum[i + 1] = cum[i] + sg.bad[i];
  for (let w = 0; w < n; w++) {
    const i0 = w * step;
    if (cum[i0 + W] - cum[i0] > 0) continue;
    let ss = 0,
      rr = 0,
      ms = 0,
      mb = 0;
    for (let i = i0; i < i0 + W; i++) {
      ss += s[i] * s[i];
      rr += rb[i] * rb[i];
      ms += s[i];
      mb += bb[i];
    }
    ms /= W;
    mb /= W;
    let c = 0,
      vs = 0,
      vb = 0;
    for (let i = i0; i < i0 + W; i++) {
      const ds = s[i] - ms,
        db = bb[i] - mb;
      c += ds * db;
      vs += ds * ds;
      vb += db * db;
    }
    c /= W;
    if (ss > 0) abs[w] = Math.log10(ss / W);
    if (ss > 0 && rr > 0) relRaw[w] = Math.log10(ss / rr);
    if (c > 0) covRaw[w] = Math.log10(c);
    if (vs > 0 && vb > 0) corr[w] = c / Math.sqrt((vs / W) * (vb / W));
  }
  const half = Math.round(A7.baselineS / A7.stepS / 2),
    perS = Math.round(1 / A7.stepS);
  const z = (raw) => {
    const out = new Float64Array(n).fill(NaN);
    for (let b = 0; b < n; b += perS) {
      const v = [];
      for (let k = Math.max(0, b - half); k < Math.min(n, b + half); k++) if (Number.isFinite(raw[k])) v.push(raw[k]);
      if (v.length < 20) continue;
      v.sort((p, q) => p - q);
      const lo = Math.floor(A7.pct[0] * v.length),
        hi = Math.ceil(A7.pct[1] * v.length);
      let m = 0,
        sd = 0;
      for (let k = lo; k < hi; k++) m += v[k];
      m /= hi - lo;
      for (let k = lo; k < hi; k++) sd += (v[k] - m) * (v[k] - m);
      sd = Math.sqrt(sd / (hi - lo));
      if (!(sd > 0)) continue;
      for (let k = b; k < Math.min(n, b + perS); k++) if (Number.isFinite(raw[k])) out[k] = (raw[k] - m) / sd;
    }
    return out;
  };
  return { n, stepS: step / fs, winS: W / fs, abs, rel: z(relRaw), cov: z(covRaw), corr, relRaw, covRaw };
}

/* The spindles of x (µV, fs Hz): [{ t0, t1 }] in seconds. `thr` may replace a threshold (72.10 d: the absolute one has
   no meaning on a signal whose unit is not microvolts; the caller then passes its per-night form). */
export function detectSpindles(x, fs, thr = A7.thr) {
  const f = a7Features(x, fs),
    core = (w) => f.abs[w] >= thr.abs && f.rel[w] >= thr.rel && f.cov[w] >= thr.cov && f.corr[w] >= thr.corr,
    ext = (w) => w >= 0 && w < f.n && f.abs[w] >= thr.abs && f.cov[w] >= thr.cov,
    out = [];
  let w = 0;
  while (w < f.n) {
    if (!core(w)) {
      w++;
      continue;
    }
    let a = w,
      b = w;
    while (b + 1 < f.n && core(b + 1)) b++;
    while (ext(a - 1)) a--;
    while (ext(b + 1)) b++;
    const t0 = a * f.stepS,
      t1 = b * f.stepS + f.winS,
      d = t1 - t0;
    if (d >= A7.durS[0] && d <= A7.durS[1] && !(out.length && t0 < out[out.length - 1].t1)) out.push({ t0, t1 });
    w = b + 1;
  }
  return out;
}

/* ── eegrule72, part 1: from per-epoch evidence to a stage (run record 72.3) ─────────────────────────────────────────────────
   The scoring manual's epoch rules as a decision list, then its continuation rules. Input: one evidence record per
   30 s epoch (built from the signal by part 2):
     measured    share of the epoch that was measured (0…1)
     alphaShare  share of the epoch with an alpha rhythm
     hfRatio     30–45 Hz power of the epoch over the night's median (the muscle-tone proxy)
     swShare     share of the epoch covered by slow waves
     spindles    number of spindles;   kc   number of isolated slow waves (K-complex candidates)
     rem         number of rapid eye movements, or null when the night has no eye-movement derivation
     arousal     true when the epoch holds an abrupt alpha or high-frequency burst of at least 3 s
   Output per epoch: 'W' | 'N1' | 'N2' | 'N3' | 'R' | null (unscored), and `flag` = true when REM was scored without
   eye movements. Source of each constant: the manual states "more than 50 % of the epoch" for alpha and "20 % or more"
   for slow waves; the others are this section's choices, fixed before any labelled night was opened. */
export const RULE72 = {
  minMeasured: 0.5, // this section's choice: an epoch measured for less than half is unscored
  alphaWake: 0.5, // manual: alpha over more than 50 % of the epoch
  hfWake: 4, // this section's choice: muscle power far above the night's median
  swN3: 0.2, // manual: slow wave activity in 20 % or more of the epoch
  hfRemEyes: 1, // this section's choice: with eye movements, tone not above the night's median
  hfRemNoEyes: 0.7 // this section's choice: without an eye-movement derivation, tone clearly below the median
};

/* The stage an epoch's OWN evidence gives, before any continuation rule. 'N1' here means "sleep with no definite
   evidence": the continuation rules may still change it. */
export function ownStage(e, R = RULE72) {
  if (!e || !(e.measured >= R.minMeasured)) return { stage: null, definite: false, flag: false };
  if (e.alphaShare > R.alphaWake || e.hfRatio > R.hfWake) return { stage: 'W', definite: true, flag: false };
  if (e.swShare >= R.swN3) return { stage: 'N3', definite: true, flag: false };
  if (e.spindles >= 1 || e.kc >= 1) return { stage: 'N2', definite: true, flag: false };
  if (e.rem != null && e.rem >= 1 && e.hfRatio <= R.hfRemEyes) return { stage: 'R', definite: true, flag: false };
  if (e.rem == null && e.hfRatio <= R.hfRemNoEyes) return { stage: 'R', definite: true, flag: true };
  return { stage: 'N1', definite: false, flag: false };
}

/* The night: own stages, then the manual's continuation rules, left to right.
     - an epoch with no definite evidence and no arousal continues N2 after N2, continues REM after REM while the
       tone stays at or below the night's median, and is N2 after N3;
     - an arousal ends a continuation: the epoch is N1 until definite evidence returns;
     - an unscored epoch breaks the chain. No other smoothing. */
export function stageNight(ev, R = RULE72) {
  const out = [];
  let prev = null;
  for (const e of ev) {
    const o = ownStage(e, R);
    let s = o.stage,
      flag = o.flag;
    if (s === 'N1' && !o.definite && !e.arousal) {
      if (prev === 'N2' || prev === 'N3') s = 'N2';
      else if (prev === 'R' && e.hfRatio <= R.hfRemEyes) s = 'R';
    }
    out.push({ stage: s, flag });
    prev = s;
  }
  return out;
}

/* 5 classes → the lab's 4 (W 0 · light 1 · deep 2 · REM 3 · unscored −1). */
export const STAGE4 = { W: 0, N1: 1, N2: 1, N3: 2, R: 3 };

/* ── eegrule72, part 2: the evidence per epoch, measured from the signal (run record 72.2f) ─────────────────────────────────
   Every constant below is this section's choice unless marked "manual"; all were fixed in run record 72.2f before any
   labelled night was opened, and none is fitted. All spectral tests are ratios, so they do not depend on the unit. */
export const EVID72 = {
  winS: 2, // spectrum of a second: 2 s Hann window centred on the second (0.5 Hz bins)
  alphaBand: [8, 13], // manual: alpha rhythm 8–13 Hz
  lowSide: [4, 8],
  highSide: [16, 30],
  alphaPeak: 2, // a second carries alpha when the power density in 8–13 Hz is at least twice that of each side band
  hfBand: [30, 45], // the muscle-tone proxy of 72.3
  fastBand: [18, 45], // manual: an arousal may show as frequencies above 16 Hz; the band starts 2 Hz above the sigma band so that a spindle's own leakage cannot make a second fast
  fastRise: 3, // a second is "fast" when its 18–45 Hz power is at least 3 times the median of the 10 s before the run
  arousalMinS: 3, // manual: at least 3 s
  arousalQuietS: 10, // manual: at least 10 s of stable sleep before
  arousalQuietAlpha: 2, // "stable": at most 2 alpha seconds in those 10 s
  hfMinSeconds: 15, // an epoch's 30–45 Hz power needs at least 15 measured seconds
  kcMinS: 0.5, // manual: a K complex lasts at least 0.5 s
  kcIsolS: 2, // isolated: no other slow wave within 2 s before or after
  kcEyeS: 0.5, // not a K-complex candidate when an eye movement lies within 0.5 s (separate eye derivation only)
  eye: { winS: 0.5, gapS: 0.3, k: 6, flat: 0.3, sharp: 0.7, edgeS: 0.1, refractoryS: 0.5 }
};

const medianOf = (v) => {
  const a = Float64Array.from(v).sort();
  return a.length ? (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2) : NaN;
};

/* Per second: mean power density in the alpha band and in its two side bands, and the summed power in the 30–45 Hz and
   18–45 Hz bands (arbitrary common unit). NaN when the window leaves the record, holds a sample that was not measured,
   or is flat. A band holds the bins lo ≤ f < hi. */
export function secondSpectra(x, fs, C = EVID72) {
  const N = Math.round(C.winS * fs);
  if (!(fs >= 100) || Math.abs(N - C.winS * fs) > 1e-9) throw new Error('secondSpectra: fs must be at least 100 Hz with a whole number of samples per window');
  const S = Math.floor(x.length / fs),
    k0 = Math.ceil(C.lowSide[0] * C.winS),
    k1 = Math.ceil(C.hfBand[1] * C.winS) - 1,
    w = new Float64Array(N),
    cos = [],
    sin = [],
    cb = new Int32Array(x.length + 1),
    v = new Float64Array(N),
    P = new Float64Array(k1 + 1);
  let sw = 0;
  for (let i = 0; i < N; i++) sw += w[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / N);
  for (let k = k0; k <= k1; k++) {
    const c = new Float64Array(N),
      s = new Float64Array(N);
    for (let i = 0; i < N; i++) {
      c[i] = Math.cos((2 * Math.PI * k * i) / N);
      s[i] = Math.sin((2 * Math.PI * k * i) / N);
    }
    cos[k] = c;
    sin[k] = s;
  }
  for (let i = 0; i < x.length; i++) cb[i + 1] = cb[i] + (Number.isFinite(x[i]) ? 0 : 1);
  const mk = () => new Float64Array(S).fill(NaN),
    out = { alpha: mk(), low: mk(), high: mk(), hf: mk(), fast: mk() },
    band = ([lo, hi], mean) => {
      let sum = 0,
        n = 0;
      for (let k = Math.max(k0, Math.ceil(lo * C.winS)); k <= k1 && k / C.winS < hi; k++) {
        sum += P[k];
        n++;
      }
      return mean ? sum / n : sum;
    };
  for (let s = 0; s < S; s++) {
    const a = Math.round((s + 0.5) * fs) - N / 2;
    if (a < 0 || a + N > x.length || cb[a + N] - cb[a] > 0) continue;
    let m = 0,
      e = 0;
    for (let i = 0; i < N; i++) m += w[i] * x[a + i];
    m /= sw;
    for (let i = 0; i < N; i++) {
      v[i] = w[i] * (x[a + i] - m);
      e += v[i] * v[i];
    }
    if (!(e > 0)) continue;
    for (let k = k0; k <= k1; k++) {
      let re = 0,
        im = 0;
      const c = cos[k],
        q = sin[k];
      for (let i = 0; i < N; i++) {
        re += v[i] * c[i];
        im += v[i] * q[i];
      }
      P[k] = re * re + im * im;
    }
    out.alpha[s] = band(C.alphaBand, true);
    out.low[s] = band(C.lowSide, true);
    out.high[s] = band(C.highSide, true);
    out.hf[s] = band(C.hfBand, false);
    out.fast[s] = band(C.fastBand, false);
  }
  return out;
}

/* Rapid eye movements on a frontal bipolar derivation: a step that holds. At a sample i, with means over 0.5 s:
     pp = [i−1.0, i−0.5)   pre = [i−0.5, i)   post = [i+0.3, i+0.8)   late = [i+0.8, i+1.3)      D = post − pre
   an eye movement when |D| ≥ A, the signal was flat before (|pre − pp| ≤ 0.3 |D|) and stays after (|late − post| ≤
   0.3 |D|), and the change is sharp (the 0.1 s mean ending at i+0.3 minus the 0.1 s mean starting at i covers at least
   0.7 |D|). A = 6 times the night's median absolute change between adjacent 0.5 s means: no unit enters. A wave that
   swings back (a slow wave, a K complex) fails the two flatness tests. Movements closer than the windows (bursts) are
   under-counted; the decision list needs only one per epoch. Returns [{ t, d }], t in seconds, d the signed step. */
export function detectEyeMovements(x, fs, E = EVID72.eye) {
  const n = x.length,
    cs = new Float64Array(n + 1),
    cb = new Int32Array(n + 1),
    h = Math.round(E.winS * fs),
    g = Math.round(E.gapS * fs),
    q = Math.max(1, Math.round(E.edgeS * fs)),
    mean = (a, b) => (cs[b] - cs[a]) / (b - a),
    ds = [],
    out = [];
  for (let i = 0; i < n; i++) {
    const fin = Number.isFinite(x[i]);
    cs[i + 1] = cs[i] + (fin ? x[i] : 0);
    cb[i + 1] = cb[i] + (fin ? 0 : 1);
  }
  for (let i = h; i + h <= n; i += h) if (cb[i + h] - cb[i - h] === 0) ds.push(Math.abs(mean(i, i + h) - mean(i - h, i)));
  if (ds.length < 20) return out;
  const A = E.k * medianOf(ds);
  if (!(A > 0)) return out;
  let best = null,
    first = 0;
  for (let i = 2 * h; i + g + 2 * h <= n; i++) {
    if (cb[i + g + 2 * h] - cb[i - 2 * h] > 0) continue;
    const pre = mean(i - h, i),
      post = mean(i + g, i + g + h),
      D = post - pre,
      aD = Math.abs(D);
    if (aD < A || Math.abs(pre - mean(i - 2 * h, i - h)) > E.flat * aD || Math.abs(mean(i + g + h, i + g + 2 * h) - post) > E.flat * aD) continue;
    if ((mean(i + g - q, i + g) - mean(i, i + q)) * Math.sign(D) < E.sharp * aD) continue;
    const t = (i + g / 2) / fs;
    if (best && t - first <= E.refractoryS) {
      if (aD > Math.abs(best.d)) best = { t, d: D };
    } else {
      if (best) out.push(best);
      best = { t, d: D };
      first = t;
    }
  }
  if (best) out.push(best);
  return out;
}

/* The evidence records of a night, one per 30 s epoch, in the form `stageNight` reads.
     x     the staging derivation (µV when `crit` is an absolute criterion), NaN = not measured
     eye   the frontal bipolar derivation for eye movements, or null (then rem = null); it may be x itself
     crit  the slow-wave amplitude criterion ({ negUv, p2pUv }); SLOW.aasm on a calibrated derivation */
export function epochEvidence(x, fs, { eye = null, crit = SLOW.aasm, C = EVID72, minMeasured = RULE72.minMeasured } = {}) {
  const L = Math.round(30 * fs),
    nE = Math.floor(x.length / L),
    sp = secondSpectra(x, fs, C),
    S = sp.alpha.length,
    alphaSec = new Uint8Array(S),
    ev = [];
  for (let s = 0; s < S; s++) alphaSec[s] = sp.alpha[s] > 0 && sp.alpha[s] >= C.alphaPeak * sp.low[s] && sp.alpha[s] >= C.alphaPeak * sp.high[s] ? 1 : 0;
  /* Runs of at least 3 fast seconds. A second is fast when its 18–45 Hz power is at least 3 times the median of the
     10 s before the run began, or when `extra` says so. [start, end, stable]: stable = 10 s before the run with at
     least half of them measured and at most 2 of them `quietMark`ed. */
  const runsOf = (extra, quietMark) => {
    const out = [];
    for (let s = 0; s < S; ) {
      const before = [];
      let marked = 0;
      for (let t = Math.max(0, s - C.arousalQuietS); t < s; t++) {
        if (Number.isFinite(sp.fast[t])) before.push(sp.fast[t]);
        marked += quietMark(t) ? 1 : 0;
      }
      const enough = before.length >= C.arousalQuietS / 2,
        ref = enough ? medianOf(before) : NaN,
        fast = (t) => extra(t) || sp.fast[t] >= C.fastRise * ref;
      if (!fast(s)) {
        s++;
        continue;
      }
      let e = s;
      while (e < S && fast(e)) e++;
      if (e - s >= C.arousalMinS) out.push([s, e, s >= C.arousalQuietS && enough && marked <= C.arousalQuietAlpha]);
      s = e;
    }
    return out;
  };
  // 1. broadband bursts (power alone). Manual: the fast activity of an arousal is "not spindles" — what the spindle
  //    detector reads inside such a burst is not counted.
  const bursts = runsOf(() => false, () => false),
    spind = detectSpindles(x, fs).filter((e) => !bursts.some(([a, b]) => (e.t0 + e.t1) / 2 >= a && (e.t0 + e.t1) / 2 < b)),
    spSec = new Uint8Array(S);
  // 2. a spindle near 13 Hz also fills the alpha band of the seconds whose window it touches: for the arousal test
  //    (not for the alpha share) those seconds are not alpha.
  for (const e of spind) for (let t = Math.max(0, Math.floor(e.t0) - 1); t <= Math.min(S - 1, Math.floor(e.t1) + 1); t++) spSec[t] = 1;
  const alphaA = (t) => alphaSec[t] === 1 && spSec[t] === 0;
  // 3. arousals: a fast run (power or alpha) after 10 s of stable signal; it belongs to the epoch in which it starts
  const arousal = new Uint8Array(nE);
  for (const [s, , stable] of runsOf(alphaA, alphaA)) if (stable && Math.floor(s / 30) < nE) arousal[Math.floor(s / 30)] = 1;
  const sw = detectSlowWaves(x, fs, crit),
    swShare = slowWaveFraction(sw, nE),
    eyes = eye ? detectEyeMovements(eye, fs, C.eye) : null,
    separateEye = eye && eye !== x,
    count = (times) => {
      const c = new Int32Array(nE);
      for (const t of times) {
        const ep = Math.floor(t / 30);
        if (ep >= 0 && ep < nE) c[ep]++;
      }
      return c;
    },
    kcT = [];
  for (let i = 0; i < sw.length; i++) {
    const e = sw[i];
    if (e.t1 - e.t0 < C.kcMinS) continue;
    if (i > 0 && sw[i - 1].t1 > e.t0 - C.kcIsolS) continue;
    if (i + 1 < sw.length && sw[i + 1].t0 < e.t1 + C.kcIsolS) continue;
    if (separateEye && eyes.some((m) => m.t >= e.t0 - C.kcEyeS && m.t <= e.t1 + C.kcEyeS)) continue;
    kcT.push(e.t0);
  }
  const nSp = count(spind.map((e) => (e.t0 + e.t1) / 2)),
    nKc = count(kcT),
    nEye = eyes ? count(eyes.map((m) => m.t)) : null,
    hf = new Float64Array(nE).fill(NaN),
    measured = new Float64Array(nE);
  for (let ep = 0; ep < nE; ep++) {
    let fin = 0;
    for (let i = ep * L; i < (ep + 1) * L; i++) if (Number.isFinite(x[i])) fin++;
    measured[ep] = fin / L;
    let sum = 0,
      m = 0;
    for (let s = ep * 30; s < (ep + 1) * 30 && s < S; s++)
      if (Number.isFinite(sp.hf[s])) {
        sum += sp.hf[s];
        m++;
      }
    if (m >= C.hfMinSeconds) hf[ep] = sum / m;
  }
  const med = medianOf(Array.from(hf).filter((v, ep) => Number.isFinite(v) && measured[ep] >= minMeasured));
  for (let ep = 0; ep < nE; ep++) {
    let al = 0;
    for (let s = ep * 30; s < (ep + 1) * 30 && s < S; s++) al += alphaSec[s];
    ev.push({ measured: measured[ep], alphaShare: al / 30, hfRatio: med > 0 ? hf[ep] / med : NaN, swShare: swShare[ep], spindles: nSp[ep], kc: nKc[ep], rem: nEye ? nEye[ep] : null, arousal: arousal[ep] === 1 });
  }
  return ev;
}
