#!/usr/bin/env node
// build-cache.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* From a corpus on disk to the input tables the fits read.

   One run takes one corpus (--cohort), its folder (--dir), a list of feature blocks (--blocks) and a name for
   the set (--tag). For every night it writes two files into <cache>/<cohort>/ :
     <id>.<tag>.f32    the table, Float32, one row per 30 s epoch, k columns, NaN = not measured
     <id>.<tag>.json   { id, n, k, names, labels }   labels: 0 wake, 1 light, 2 deep, 3 REM, -1 not scored
   A night that cannot be used gets a .json with { id, skipped: reason } and no table.

   The readers and the order of the steps are those of the lab tool that built the fit tables. The blocks
   themselves are the modules in ../features. Blocks that no released model reads are not here.

   usage
     node loader/build-cache.mjs --cohort hmc --dir prepared/hmc --cache cache \
          --blocks ecg-hrv,ecg-delta --tag ecg2r
   options
     --harmonize            the oximeter line: pass blood oxygen through the 8 s average first
     --tepna DIR            read the beat detector from a checkout of the Tepna suite, not from the copy here
     --beat-step repaired   blocks ecg-hrv and ecg-delta only: the repaired beat quality step (see BEAT_STEP)
     --eeg-dir DIR          folder of the EEG files that prep/eeg_*.py wrote; needed by the EEG blocks
     --eeg-deriv NAME       which EEG derivation to read (fm, ff, c, fm2); default fm
     --fit-rate             an ECG rate that is not a whole number is rounded, as the fits did (see beatRate())
     --no-labels            corpus challenge only: do not open the stage files; every epoch is "not scored"
     --limit N              only the first N nights
     --shard I --shards S   only nights I, I+S, I+2S ... (run S copies to use S cores)
   See README.md in this folder for the command of every released table. */
import { closeSync, existsSync, fstatSync, mkdirSync, openSync, readFileSync, readSync, readdirSync, realpathSync, renameSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { createRequire } from 'node:module';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import * as Heart from '../features/heart/stage-lab-ecgblocks.mjs';
import * as Oxy from '../features/oximeter/stage-lab-oxyblocks.mjs';
import { SECOND_BLOCKS } from '../features/seconds/per-second-series.mjs';
import { eegBlock } from '../features/eeg/stage-lab-eegblock.mjs';

const EPOCH_S = 30;

/* ── the blocks ────────────────────────────────────────────────────────────────────────────────────
   Each block names the module that holds its context columns (ctx). A raw block has none. */
const BLOCKS = {};
for (const [k, b] of Object.entries(Heart.BLOCKS)) BLOCKS[k] = { ...b, ctx: Heart.withContext };
for (const [k, b] of Object.entries(Oxy.BLOCKS)) BLOCKS[k] = { ...b, ctx: Oxy.withContext };
for (const [k, b] of Object.entries(SECOND_BLOCKS)) BLOCKS[k] = { ...b, ctx: null };
BLOCKS.eeg = { ...eegBlock, ctx: null };

/* The column names of a block, from a night that has none of its signal: a night that lacks the signal gets
   the same columns, all NaN. */
const _layout = {};
export function blockLayout(b) {
  if (!_layout[b]) {
    const B = BLOCKS[b];
    const dummy = { nEpochs: 1, signals: { [B.input]: { fs: 1, data: new Float64Array(EPOCH_S).fill(NaN) } } };
    let raw = B.extract(dummy);
    if (!raw) raw = B.extract({ nEpochs: 40, signals: { [B.input]: { fs: 2, kind: 'angle', data: new Float64Array(2 * 1200).fill(NaN) } } });
    if (!raw) throw new Error(`block "${b}" yields no layout from an all-NaN night`);
    _layout[b] = B.raw ? raw.names : B.ctx(raw, 1).names;
  }
  return _layout[b];
}

/* A night's table: the blocks asked for, each with its context columns, then time_of_night. */
export function nightFeatures(night, blockNames) {
  const n = night.nEpochs,
    names = [],
    cols = [];
  for (const b of blockNames) {
    const B = BLOCKS[b];
    const raw = B.extract(night);
    if (raw) {
      const ctx = B.raw ? raw : B.ctx(raw, n);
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

/* ── rates and per-second reduction ────────────────────────────────────────────────────────────────
   A rate within 1e-6 of a whole number is that whole number. Any other rate is kept as it is and never
   rounded: a channel stored at 12.5 Hz and read as 13 Hz runs 4 % slow against its labels. */
const secRate = (fs) => {
  if (!(fs > 0)) return 1;
  const r = Math.round(fs);
  return r >= 1 && Math.abs(fs - r) < 1e-6 ? r : fs;
};
/* a beat detector takes a whole-number rate; any other rate is refused */
const wholeRate = (fs) => {
  const r = secRate(fs);
  if (!Number.isInteger(r)) throw new Error(`a waveform rate that is not a whole number (${fs} Hz) is refused, never rounded`);
  return r;
};
/* The fits were made before the rule above: they gave the beat detector the rounded rate. Eight nights of one
   corpus have an ECG at 199.7 or 199.9 Hz, so their beat times ran up to 0.15 % fast (about 40 s in 8 hours).
   --fit-rate repeats that, to rebuild the fit tables bit for bit. Without it such a night is refused. */
let FIT_RATE = false;
const beatRate = (fs) => (FIT_RATE ? Math.round(fs) : wholeRate(fs));
/* Sample k is taken at k / fs seconds, so it belongs to second floor(k / fs). */
const secondCount = (len, fs) => Math.floor(len / fs + 1e-9);
function secondWindow(x, fs, s) {
  const a = Math.ceil(s * fs - 1e-9),
    b = Math.ceil((s + 1) * fs - 1e-9),
    w = new Array(b - a);
  for (let k = a; k < b; k++) w[k - a] = x[k];
  return w.sort((p, q) => p - q);
}
/* per-second median; a value outside [lo, hi] is not a measurement */
function secondMediansAny(x, fs, lo, hi) {
  const secs = secondCount(x.length, fs),
    out = new Float64Array(secs);
  for (let s = 0; s < secs; s++) {
    const w = secondWindow(x, fs, s),
      m = w[w.length >> 1];
    out[s] = m >= lo && m <= hi ? m : NaN;
  }
  return out;
}
const secondMedians = (x, fs) => secondMediansAny(x, fs, 50, 100);

/* ── EDF: the header once, then only the channels asked for ──────────────────────────────────────── */
export function edfOpen(path) {
  const fd = openSync(path, 'r'),
    h0 = Buffer.alloc(256);
  readSync(fd, h0, 0, 256, 0);
  const ns = parseInt(h0.toString('latin1', 252, 256)),
    dur = parseFloat(h0.toString('latin1', 244, 252)),
    hdr = parseInt(h0.toString('latin1', 184, 192)) || 256 * (ns + 1);
  if (!(ns > 0)) {
    closeSync(fd);
    throw new Error(`EDF: bad signal count ns=${ns} in ${path}`);
  }
  const H = Buffer.alloc(256 * ns);
  readSync(fd, H, 0, H.length, 256);
  const fld = (off, w, i) => H.toString('latin1', ns * off + i * w, ns * off + (i + 1) * w).trim();
  const labels = Array.from({ length: ns }, (_, i) => fld(0, 16, i)),
    nsamp = Array.from({ length: ns }, (_, i) => parseInt(fld(216, 8, i))),
    recBytes = 2 * nsamp.reduce((a, b) => a + b, 0),
    whole = Math.floor((fstatSync(fd).size - hdr) / recBytes), // a truncated last record is dropped
    declared = parseInt(h0.toString('latin1', 236, 244)),
    nrec = declared >= 0 ? Math.min(declared, whole) : whole; // -1 = unknown: from the file size
  const t = h0.toString('latin1', 176, 184).split('.').map(Number), // hh.mm.ss of the recording start
    startSec = t[0] * 3600 + t[1] * 60 + t[2];
  return {
    labels,
    nrec,
    dur,
    startSec,
    find: (re) => labels.findIndex((l) => re.test(l)),
    /* decode the listed channels in one pass over the records; each gives { fs, data: Float64Array, startSec } */
    channels(idx) {
      const ch = idx.map((e) => {
        const dmin = parseInt(fld(120, 8, e)),
          dr = parseInt(fld(128, 8, e)) - dmin,
          pmin = +fld(104, 8, e),
          pmax = +fld(112, 8, e);
        return {
          k: nsamp[e],
          before: 2 * nsamp.slice(0, e).reduce((a, b) => a + b, 0),
          dmin,
          pmin,
          scale: Number.isFinite(pmin) && Number.isFinite(pmax) && dr ? (pmax - pmin) / dr : null, // not calibrated: NaN
          data: new Float64Array(nrec * nsamp[e])
        };
      });
      const per = Math.max(1, Math.floor((8 << 20) / recBytes)),
        buf = Buffer.alloc(per * recBytes);
      for (let r0 = 0; r0 < nrec; r0 += per) {
        const n = Math.min(per, nrec - r0),
          got = readSync(fd, buf, 0, n * recBytes, hdr + r0 * recBytes);
        if (got < n * recBytes) throw new Error(`EDF: short read at record ${r0} of ${path}`);
        for (const c of ch)
          for (let r = 0; r < n; r++) {
            const base = r * recBytes + c.before,
              w = (r0 + r) * c.k;
            for (let i = 0; i < c.k; i++) {
              const v = c.scale === null ? NaN : (buf.readInt16LE(base + 2 * i) - c.dmin) * c.scale + c.pmin;
              c.data[w + i] = v;
            }
          }
      }
      return ch.map((c) => ({ fs: c.k / dur, data: c.data, startSec }));
    },
    close: () => closeSync(fd)
  };
}

/* one channel by its trimmed label */
export function readEdfChannel(path, labelRe) {
  const edf = edfOpen(path);
  try {
    const e = edf.find(labelRe);
    return e < 0 ? null : edf.channels([e])[0];
  } finally {
    edf.close();
  }
}

const spo2Of = (ch) => (secRate(ch.fs) === 1 ? Float64Array.from(ch.data, (v) => (v >= 50 && v <= 100 ? v : NaN)) : secondMedians(ch.data, secRate(ch.fs)));
/* a device pulse rate at 1 Hz; outside 30 to 200 per minute is not a measurement */
const prOf = (x, fs) => {
  const d = secRate(fs) === 1 ? Float64Array.from(x) : secondMediansAny(x, secRate(fs), 30, 200);
  for (let i = 0; i < d.length; i++) if (!(d[i] >= 30 && d[i] <= 200)) d[i] = NaN;
  return d;
};
const sigs = (spo2, pulse) => (pulse ? { spo2: { fs: 1, data: spo2 }, pulse: { fs: 1, data: pulse } } : { spo2: { fs: 1, data: spo2 } });

/* ── heart beats from one ECG lead ─────────────────────────────────────────────────────────────────
   The detector is the ECG engine of the Tepna suite (https://github.com/Plantucha/Tepna, Apache-2.0). A copy
   of the four files it needs is in ../features/heart/tepna; its README names the commit and the one changed comment line. Three of
   them are loaded into a vm context in this order, the fourth (build-core.js) sheds their module syntax.
   --tepna names a checkout to read the same files from instead. ../features/heart/beats.excerpt.mjs gives
   the commit of each file that the fits used. */
const TEPNA_COPY = fileURLToPath(new URL('../features/heart/tepna/', import.meta.url));
let TEPNA = null;
let ecgRealm = null;
/* The beat quality step.
   'released': the step of the fits and of every published table. It is the default.
   'repaired': the step of pre-statements/2026-12-08-beat-quality-step-repair.md. It was read on 9 December 2026
   under the released heart and strap feature networks, so it is offered for the blocks ecg-hrv and ecg-delta
   only. The per-second series of the raw-seconds networks keep the released step.
   The two steps differ in two places and in nothing else:
     1. Position. The detector gives a quality and a peak for every beat it found, and a shorter list of the
        beats it kept. The released step took the place of a beat in the shorter list and read the quality and
        the peak at that place of the longer list. The repaired step reads them at the beat's own place.
     2. The extreme-value term. The detector discards a beat when more than 3 samples of its window stand at
        the largest or smallest value of the recording. The repaired step puts the limit in time:
        max(3, 3 * rate / 256) samples. At 256 Hz and below the limit is the released one.
   The detector file is not edited. For the second place its text is changed in memory, in one line. */
let BEAT_STEP = 'released';
const RAIL_RELEASED = 'const flatBad = maxFlat > 0.2 * fs || railHit > 3;';
const RAIL_REPAIRED = 'const flatBad = maxFlat > 0.2 * fs || railHit > Math.max(3, (3 * fs) / 256);';
export function setBeatStep(step) {
  if (step !== 'released' && step !== 'repaired') throw new Error('the beat quality step is "released" or "repaired"');
  BEAT_STEP = step;
  ecgRealm = null;
  ecgMemo = new WeakMap();
}
function repairedDetector(src) {
  if (src.split(RAIL_RELEASED).length !== 2) throw new Error('the line of the extreme-value term is not in the detector exactly once');
  return src.replace(RAIL_RELEASED, () => RAIL_REPAIRED);
}
/* the place of each kept beat among the found beats, by its time */
function ownIndex(all, t) {
  const idx = new Int32Array(t.length);
  for (let j = 0, i = 0; j < t.length; j++) {
    while (i < all.length && all[i] !== t[j]) i++;
    if (i >= all.length) throw new Error('a kept beat is not among the found beats');
    idx[j] = i++;
  }
  return idx;
}
function makeEcgRealm() {
  const root = TEPNA || TEPNA_COPY;
  const DexBuild = createRequire(import.meta.url)(TEPNA ? join(TEPNA, 'tools', 'build-core.js') : join(TEPNA_COPY, 'build-core.js'));
  const sandbox = {};
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  sandbox.globalThis = sandbox;
  sandbox.console = console;
  sandbox.setTimeout = setTimeout;
  sandbox.clearTimeout = clearTimeout;
  sandbox.__DEX_NAMESPACED__ = true;
  const ctx = vm.createContext(sandbox);
  for (const f of ['clock.js', 'kernel-constants.js', 'ecgdex-dsp.js']) {
    const p = join(root, f);
    if (!existsSync(p)) throw new Error(`the beat detector file is not there: ${p}`);
    let src = readFileSync(p, 'utf8');
    if (BEAT_STEP === 'repaired' && f === 'ecgdex-dsp.js') src = repairedDetector(src);
    vm.runInContext(DexBuild.classicify(src), ctx, { filename: f });
  }
  if (!ctx.ECGDSP) throw new Error('the ECG engine did not load');
  return ctx;
}
/* the detector on a raw lead, once per array: the pulse stand-in and the beat series share the call */
let ecgMemo = new WeakMap();
function ecgAnalyze(x, fs) {
  if (!x || x.length < fs * 60) return null;
  if (ecgMemo.has(x)) return ecgMemo.get(x);
  if (!ecgRealm) ecgRealm = makeEcgRealm();
  // robust scale to an integer range of about ±2000: the detector's thresholds adapt, the unit does not matter
  const s = Float64Array.from(x).filter(Number.isFinite).sort();
  let out = null;
  if (s.length) {
    const med = s[s.length >> 1],
      a = Float64Array.from(s, (v) => Math.abs(v - med)).sort(),
      mad = a[a.length >> 1] || 1;
    const int16 = new Int16Array(x.length);
    for (let i = 0; i < x.length; i++) {
      const v = ((x[i] - med) / mad) * 200;
      int16[i] = Number.isFinite(v) ? Math.max(-32000, Math.min(32000, Math.round(v))) : 0;
    }
    out = ecgRealm.ECGDSP.analyze({ int16, fs, t0Ms: 0, durSec: x.length / fs, gaps: [] });
  }
  ecgMemo.set(x, out);
  return out;
}
/* The beat series of the heart blocks. A beat is usable at a signal quality index of 0.3 or more (the
   detector's own default) and when its interval does not span a gap. The R amplitude is read on the
   band-passed trace. */
export const ECG_SQI_MIN = 0.3;
export function ecgBeats(x, fs) {
  const out = ecgAnalyze(x, fs);
  const t = out && out.ttSec;
  if (!t || t.length < 10) return null;
  const m = t.length,
    ok = new Uint8Array(m),
    amp = new Float64Array(m);
  const own = BEAT_STEP === 'repaired' ? ownIndex(out.timesSec, t) : null;
  if (own && (out.sqi.length !== out.peaksIdx.length || out.timesSec.length !== out.peaksIdx.length || out.nnMs.length !== m || out.nnSpansGap.length !== m))
    throw new Error('the beat arrays of the detector do not have the expected lengths');
  for (let j = 0; j < m; j++) {
    const i = own ? own[j] : j; // released: the place among the kept beats, see BEAT_STEP
    ok[j] = out.sqi[i] >= ECG_SQI_MIN && !out.nnSpansGap[j] ? 1 : 0;
    const p = out.peaksIdx[i];
    amp[j] = out.bp && p >= 0 && p < out.bp.length ? out.bp[p] : NaN;
  }
  return { t: Float64Array.from(t), nn: Float64Array.from(out.nnMs), ok, amp };
}
/* 1 Hz pulse rate from beat times: 60/RR held between beats, RR outside 0.3 to 2 s is NaN, then a 4 s mean */
function pulseFromBeatTimes(t, secs) {
  const hr = new Float64Array(secs).fill(NaN);
  for (let i = 1; i < t.length; i++) {
    const rr = t[i] - t[i - 1];
    if (!(rr >= 0.3 && rr <= 2)) continue;
    const lo = Math.floor(t[i - 1]),
      hi = Math.min(secs, Math.ceil(t[i]));
    for (let k = lo; k < hi; k++) hr[k] = 60 / rr;
  }
  const sm = new Float64Array(secs).fill(NaN);
  for (let k = 0; k < secs; k++) {
    let n = 0,
      acc = 0;
    for (let j = -2; j <= 1; j++) {
      const v = hr[k + j];
      if (Number.isFinite(v)) {
        acc += v;
        n++;
      }
    }
    if (n) sm[k] = acc / n;
  }
  return sm;
}
/* the stand-in for a device pulse rate where a recording has an ECG but no pulse channel */
function ihrFromEcg(x, fs) {
  const out = ecgAnalyze(x, fs);
  const t = out && out.times;
  if (!t || t.length < 10) return null;
  return pulseFromBeatTimes(t, Math.floor(x.length / fs));
}

/* ── corpora read from their own files ─────────────────────────────────────────────────────────── */
/* St. Vincent's University Hospital / University College Dublin Sleep Apnea Database. EDF in `.rec`;
   `<id>_stage.txt` has one code per 30 s epoch from the recording start:
   0 wake, 1 REM, 2 S1, 3 S2, 4 S3, 5 S4, 6 artifact, 7 indeterminate. */
const UCDDB_CODE = { 0: 0, 1: 3, 2: 1, 3: 1, 4: 2, 5: 2 };
const ucddb = {
  list: (dir) =>
    readdirSync(dir)
      .filter((f) => /^ucddb\d+\.rec$/.test(f))
      .map((f) => f.slice(0, -4))
      .sort(),
  load(dir, id) {
    const ch = readEdfChannel(join(dir, id + '.rec'), /^(spo2|sao2)$/i);
    if (!ch) return null;
    const codes = readFileSync(join(dir, id + '_stage.txt'), 'latin1')
      .split(/\r?\n/)
      .filter((l) => l.trim() !== '');
    const labels = Int8Array.from(codes, (c) => (c.trim() in UCDDB_CODE ? UCDDB_CODE[c.trim()] : -1));
    const pr = readEdfChannel(join(dir, id + '.rec'), /^pulse$/i);
    return { id, nEpochs: labels.length, labels, signals: sigs(spo2Of(ch), pr ? prOf(pr.data, pr.fs) : null) };
  }
};

/* CAP Sleep Database. `<id>.txt` rows "Stage<TAB>Position<TAB>hh:mm:ss<TAB>Event<TAB>Duration..."; only
   `SLEEP-` events are stages (W, S1 to S4, R, MT). Rows are placed by clock time against the EDF start. */
const CAP_CODE = { W: 0, S1: 1, S2: 1, S3: 2, S4: 2, R: 3, REM: 3 };
const capslpdb = {
  list: (dir) =>
    readdirSync(dir)
      .filter((f) => f.endsWith('.edf'))
      .map((f) => f.slice(0, -4))
      .sort(),
  load(dir, id) {
    const ch = readEdfChannel(join(dir, id + '.edf'), /^(spo2|sao2)$/i);
    // a night with an ECG but no blood oxygen is kept as a heart-only night
    const ref = ch || readEdfChannel(join(dir, id + '.edf'), /ecg/i);
    if (!ref) return null;
    const secs = Math.floor(ref.data.length / ref.fs);
    let n = Math.floor(secs / EPOCH_S),
      labels = new Int8Array(n).fill(-1);
    const stRows = []; // [offset in seconds, epochs, code]
    let col = null; // columns are found by header name: some files have no "Position"
    for (const line of readFileSync(join(dir, id + '.txt'), 'latin1').split(/\r?\n/)) {
      const c = line.split('\t');
      if (!col) {
        if (/^Sleep Stage/i.test(c[0])) col = { st: 0, t: c.findIndex((h) => /^Time/i.test(h)), ev: c.findIndex((h) => /^Event/i.test(h)), du: c.findIndex((h) => /^Duration/i.test(h)) };
        continue;
      }
      if (col.t < 0 || col.ev < 0 || !/^SLEEP-/.test(c[col.ev] || '') || !/^\d{1,2}[:.]\d\d[:.]\d\d$/.test(c[col.t] || '')) continue;
      const [hh, mm, ss] = c[col.t].split(/[:.]/).map(Number);
      let off = hh * 3600 + mm * 60 + ss - ref.startSec;
      if (off < -43200) off += 86400; // past midnight
      stRows.push([off, Math.max(1, Math.round((+c[col.du] || 30) / EPOCH_S)), c[col.st] in CAP_CODE ? CAP_CODE[c[col.st]] : -1]);
    }
    // Some nights are scored on a grid that starts 1 to 20 s after the EDF start. The grid is the residue of
    // the first row; a night whose rows disagree is refused; labels and signals share the one grid.
    let gridOffsetSec = 0;
    if (stRows.length) {
      stRows.sort((a, b) => a[0] - b[0]);
      gridOffsetSec = ((stRows[0][0] % EPOCH_S) + EPOCH_S) % EPOCH_S;
      if (stRows.some((rw) => Math.abs((((rw[0] % EPOCH_S) + EPOCH_S) % EPOCH_S) - gridOffsetSec) > 1e-6)) return null;
      if (gridOffsetSec) {
        n = Math.floor((secs - gridOffsetSec) / EPOCH_S);
        labels = new Int8Array(n).fill(-1);
      }
      for (const [off, m, code] of stRows) {
        const e0 = Math.round((off - gridOffsetSec) / EPOCH_S);
        for (let k = 0; k < m; k++) if (e0 + k >= 0 && e0 + k < n) labels[e0 + k] = code;
      }
    }
    const hr = readEdfChannel(join(dir, id + '.edf'), /^(hr|pulse|pr)$/i);
    let pulse = hr ? prOf(hr.data, hr.fs) : null;
    if (!pulse) {
      const ecg = readEdfChannel(join(dir, id + '.edf'), /ecg/i);
      if (ecg) pulse = ihrFromEcg(ecg.data, ecg.fs);
    }
    return { id, nEpochs: n, labels, gridOffsetSec, signals: ch ? sigs(spo2Of(ch), pulse) : pulse ? { pulse: { fs: 1, data: pulse } } : {} };
  }
};

/* Bitbrain Open Access Sleep (OpenNeuro ds005555). BIDS layout: sub-N/eeg/sub-N_task-Sleep_acq-psg_*.
   Labels: `stage_hum` only (majority of three human scorers; 0 W, 1 N1, 2 N2, 3 N3, 4 REM; 8 = not scored).
   `stage_ai` is never read. Only sessions whose recording carries PSG_SPO2 load. PSG_PULSE is not read: its
   unit is given as unknown and its values are not a plausible pulse rate. */
const BOAS_CODE = { 0: 0, 1: 1, 2: 1, 3: 2, 4: 3 };
const boas = {
  list: (dir) =>
    readdirSync(dir)
      .filter((d) => /^sub-\d+$/.test(d) && existsSync(join(dir, d, 'eeg', `${d}_task-Sleep_acq-psg_eeg.edf`)))
      .sort((a, b) => +a.slice(4) - +b.slice(4)),
  load(dir, id) {
    const base = join(dir, id, 'eeg', `${id}_task-Sleep_acq-psg_`);
    const ch = readEdfChannel(base + 'eeg.edf', /^PSG_SPO2$/);
    if (!ch) return null;
    const rows = readFileSync(base + 'events.tsv', 'utf8')
      .trim()
      .split('\n')
      .map((l) => l.split('\t'));
    const hi = rows[0].indexOf('stage_hum'),
      oi = rows[0].indexOf('onset');
    if (hi < 0 || oi < 0) return null;
    const spo2 = spo2Of(ch),
      n = Math.floor(spo2.length / EPOCH_S),
      labels = new Int8Array(n).fill(-1);
    for (const r of rows.slice(1)) {
      const e = Math.round(+r[oi] / EPOCH_S);
      if (e >= 0 && e < n && r[hi] in BOAS_CODE) labels[e] = BOAS_CODE[r[hi]];
    }
    return { id, nEpochs: n, labels, signals: { spo2: { fs: 1, data: spo2 } } };
  }
};
/* the same corpus for the EEG line: labels only here, the EEG comes from --eeg-dir. acq = headband or psg */
const boasEeg = (acq) => ({
  list: (dir) =>
    readdirSync(dir)
      .filter((d) => /^sub-\d+$/.test(d) && existsSync(join(dir, d, 'eeg', `${d}_task-Sleep_acq-${acq}_eeg.edf`)) && existsSync(join(dir, d, 'eeg', `${d}_task-Sleep_acq-psg_events.tsv`)))
      .sort((a, b) => +a.slice(4) - +b.slice(4)),
  load(dir, id) {
    const rows = readFileSync(join(dir, id, 'eeg', `${id}_task-Sleep_acq-psg_events.tsv`), 'utf8')
      .trim()
      .split('\n')
      .map((l) => l.split('\t'));
    const hi = rows[0].indexOf('stage_hum'),
      oi = rows[0].indexOf('onset');
    if (hi < 0 || oi < 0) return null;
    let n = 0;
    for (const r of rows.slice(1)) n = Math.max(n, Math.round(+r[oi] / EPOCH_S) + 1);
    const labels = new Int8Array(n).fill(-1);
    for (const r of rows.slice(1)) {
      const e = Math.round(+r[oi] / EPOCH_S);
      if (e >= 0 && e < n && r[hi] in BOAS_CODE) labels[e] = BOAS_CODE[r[hi]];
    }
    return { id, nEpochs: n, labels, signals: {} };
  }
});

/* ── corpora read from a prepared folder ───────────────────────────────────────────────────────────
   prep/<corpus>.py turns a corpus into one small set of files per night (conversion only, no feature):
     <id>.json       { id, n, labels, ecg_fs?, resp_fs?, source }
     <id>.ecg.f32    one ECG lead, Float32, at ecg_fs Hz          <id>.resp.f32   chest effort at resp_fs Hz
     <id>.spo2.f64   blood oxygen at 1 Hz                         <id>.pulse.f64  pulse rate at 1 Hz
     <id>.motion.f64 movement at 1 Hz (read only for the rule below; no released block uses it)
   A night with neither a movement series nor an ECG lead does not load. */
const prepared = (source) => ({
  list: (dir) =>
    readdirSync(dir)
      .filter((f) => f.endsWith('.json'))
      .map((f) => f.slice(0, -5))
      .sort(),
  load(dir, id) {
    const m = JSON.parse(readFileSync(join(dir, id + '.json'), 'utf8'));
    // the file name, the id inside and the count of labels must agree: a mismatch would pair a night with other labels
    if (m.id !== id) throw new Error(`${id}.json holds the id "${m.id}"`);
    if (!Array.isArray(m.labels) || m.labels.length !== m.n) throw new Error(`${id}.json: ${Array.isArray(m.labels) ? m.labels.length : 'no'} labels for n = ${m.n}`);
    const f64 = (nm) => {
      const p = join(dir, `${id}.${nm}.f64`);
      if (!existsSync(p)) return null;
      const b = readFileSync(p);
      return { fs: 1, data: new Float64Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)) };
    };
    const f32 = (nm) => {
      const b = readFileSync(join(dir, `${id}.${nm}.f32`));
      return Float64Array.from(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)));
    };
    const signals = { motion: f64('motion') },
      pulse = f64('pulse');
    if (pulse) signals.pulse = pulse;
    const spo2 = f64('spo2');
    if (spo2) signals.spo2 = spo2;
    if (!signals.motion) delete signals.motion;
    const hasEcg = m.ecg_fs && existsSync(join(dir, `${id}.ecg.f32`));
    if (!signals.motion && !hasEcg) return null;
    const night = { id, nEpochs: m.n, labels: Int8Array.from(m.labels), signals, source: source + ' · ' + (m.source || '') };
    if (hasEcg) night.ecgRaw = { fs: m.ecg_fs, data: f32('ecg') };
    if (m.resp_fs && existsSync(join(dir, `${id}.resp.f32`))) night.respRaw = { fs: m.resp_fs, data: f32('resp') };
    return night;
  }
});

/* PhysioNet/Computing in Cardiology Challenge 2018, the labelled half ("training"): the open test set of the
   papers. One folder per record, `tr03-0005/tr03-0005.{hea,mat,arousal}`. The `.mat` holds every channel as
   16-bit integers behind a short header; it is read in pieces of ten minutes, so the 13 channels of a night
   are never in memory together. Blood oxygen (SaO2) is scaled by the gain and baseline of the `.hea` file.
   The ECG and the chest belt stay in the units of the file: the beat detector and the belt features do not
   depend on the scale. The stages are in the `.arousal` annotation file as the words W, N1, N2, N3 and R, each
   at the sample where the stage begins; a stage holds until the next one.
   With --no-labels the annotation file is not opened and every epoch is "not scored". */
const CHALLENGE_STAGE = { W: 0, N1: 1, N2: 1, N3: 2, R: 3 };
let NO_LABELS = false;

/* An annotation file in the MIT format -> [{ sample, code, aux }]. Each entry is a 16-bit word: 6 bits of
   code and 10 bits of time step. Code 59 carries a long time step, code 63 the text of the entry before it. */
export function parseWfdbAnnotations(buf) {
  const out = [];
  let t = 0,
    i = 0;
  while (i + 1 < buf.length) {
    const w = buf[i] | (buf[i + 1] << 8);
    i += 2;
    const A = w >> 10,
      I = w & 0x3ff;
    if (A === 0 && I === 0) break; // end of file
    if (A === 59) {
      t += buf[i + 2] | (buf[i + 3] << 8) | (buf[i] << 16) | (buf[i + 1] << 24);
      i += 4;
      continue;
    }
    if (A === 63) {
      const text = buf
        .slice(i, i + I)
        .toString('latin1')
        .replace(/\0+$/, '');
      i += I + (I & 1);
      if (out.length) out[out.length - 1].aux = text;
      continue;
    }
    if (A >= 59) continue; // other fields carry nothing that is needed here
    t += I;
    out.push({ sample: t, code: A, aux: null });
  }
  return out;
}

/* Stage words at the samples where a stage begins -> one label per 30 s epoch, held until the next stage. */
export function stagesFromAnnotations(anns, fs, nSamples) {
  const n = Math.floor(nSamples / (fs * EPOCH_S)),
    y = new Int8Array(n).fill(-1);
  const st = anns.filter((a) => a.aux in CHALLENGE_STAGE).sort((a, b) => a.sample - b.sample);
  for (let k = 0; k < st.length; k++) {
    const from = Math.round(st[k].sample / (fs * EPOCH_S)),
      to = k + 1 < st.length ? Math.round(st[k + 1].sample / (fs * EPOCH_S)) : n;
    for (let e = Math.max(0, from); e < Math.min(n, to); e++) y[e] = CHALLENGE_STAGE[st[k].aux];
  }
  return y;
}

const challenge = {
  list: (dir) =>
    readdirSync(dir)
      .filter((d) => /^tr\d\d-\d{4}$/.test(d))
      .sort(),
  load(dir, id) {
    const hea = readFileSync(join(dir, id, id + '.hea'), 'utf8')
      .trim()
      .split('\n');
    const [, nsigS, fsS, nS] = hea[0].split(/\s+/),
      nsig = +nsigS,
      fs = +fsS,
      nSamp = +nS;
    const lines = hea.slice(1, 1 + nsig),
      row = lines.findIndex((l) => /\sSaO2$/.test(l.trim())),
      rowE = lines.findIndex((l) => /\sECG$/.test(l.trim())),
      rowR = lines.findIndex((l) => /\sCHEST$/.test(l.trim()));
    if (row < 0) return null;
    const gtok = lines[row].split(/\s+/)[2],
      gain = parseFloat(gtok),
      base = parseFloat(gtok.split('(')[1]);
    const fd = openSync(join(dir, id, id + '.mat'), 'r'),
      hdr = Buffer.alloc(20);
    readSync(fd, hdr, 0, 20, 0);
    const off = 20 + hdr.readInt32LE(16),
      chunk = fs * 600,
      x = new Float64Array(nSamp),
      xe = rowE >= 0 ? new Float64Array(nSamp) : null,
      xr = rowR >= 0 ? new Float64Array(nSamp) : null,
      b = Buffer.alloc(chunk * nsig * 2);
    for (let s0 = 0; s0 < nSamp; s0 += chunk) {
      const k = Math.min(chunk, nSamp - s0);
      readSync(fd, b, 0, k * nsig * 2, off + s0 * nsig * 2);
      for (let i = 0; i < k; i++) {
        x[s0 + i] = (b.readInt16LE((i * nsig + row) * 2) - base) / gain;
        if (xe) xe[s0 + i] = b.readInt16LE((i * nsig + rowE) * 2);
        if (xr) xr[s0 + i] = b.readInt16LE((i * nsig + rowR) * 2);
      }
    }
    closeSync(fd);
    const labels = NO_LABELS
      ? new Int8Array(Math.floor(nSamp / (fs * EPOCH_S))).fill(-1)
      : stagesFromAnnotations(parseWfdbAnnotations(readFileSync(join(dir, id, id + '.arousal'))), fs, nSamp);
    return { id, nEpochs: labels.length, labels, signals: sigs(secondMedians(x, fs), xe ? ihrFromEcg(xe, fs) : null), ecgRaw: xe ? { data: xe, fs } : null, respRaw: xr ? { data: xr, fs } : null };
  }
};

const COHORTS = {
  ucddb,
  capslpdb,
  challenge,
  boas,
  boashb: boasEeg('headband'),
  boaspsg: boasEeg('psg'),
  hmc: prepared('hmc'),
  dodh: prepared('dodh'),
  slpdb: prepared('slpdb'),
  isleeps: prepared('isleeps'),
  covisleep: prepared('covisleep'),
  msl: prepared('msl'),
  aauwss: prepared('aauwss'),
  isleeps2: prepared('isleeps2'),
  anphy: prepared('anphy'),
  surrey: prepared('surrey')
};
/* chest effort and ECG lead of the corpora that are read from their own files */
const RESP_SOURCES = {
  ucddb: (dir, id) => readEdfChannel(join(dir, id + '.rec'), /^ribcage$/i)
};
const ECG_SOURCES = {
  ucddb: (dir, id) => readEdfChannel(join(dir, id + '.rec'), /^ecg$/i),
  capslpdb: (dir, id) => readEdfChannel(join(dir, id + '.edf'), /ecg/i)
};

/* One EEG derivation of a night, from the files prep/eeg_*.py wrote (sample 0 = start of epoch 0, NaN = not
   measured). Returns { fs, data, deriv } or, when the night has no such file, the reason as a string. One
   run reads one derivation, so one tag never mixes two. */
export function eegSidecar(cohort, id, nEpochs, root, deriv) {
  if (!root) throw new Error('an EEG block needs --eeg-dir');
  const d = join(root, cohort === 'boaspsg' ? 'boas' : cohort),
    pj = join(d, id + '.json'),
    pf = join(d, `${id}.${deriv}.f32`);
  if (!existsSync(pj) || !existsSync(pf)) return `no EEG file of type ${deriv}`;
  const m = JSON.parse(readFileSync(pj, 'utf8'));
  if (!(Math.abs(m.n - nEpochs) <= 1)) return `EEG file has ${m.n} epochs, the night has ${nEpochs}`;
  const b = readFileSync(pf);
  return { fs: m.fs, data: new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)), deriv: (m.deriv || {})[deriv] };
}

/* ── one night ─────────────────────────────────────────────────────────────────────────────────── */
function buildOne(a, id, blocks, tag) {
  const { cohort, dir } = a,
    d = join(a.cache, cohort),
    bin = join(d, `${id}.${tag}.f32`),
    meta = join(d, `${id}.${tag}.json`);
  const skip = (why) => {
    writeFileSync(meta, JSON.stringify({ id, skipped: why }));
    return 'none';
  };
  if (existsSync(meta)) return 'skip';
  const night = COHORTS[cohort].load(dir, id);
  if (!night) return skip('no usable signal or labels');
  const sp = night.signals.spo2 && night.signals.spo2.data;
  const valid = sp ? sp.reduce((k, v) => k + (Number.isFinite(v) ? 1 : 0), 0) / Math.max(1, sp.length) : 0;
  // a channel that is present but empty is not a night of blood oxygen; a corpus with no such channel keeps the night
  if (sp && blocks.includes('spo2') && valid < 0.5) return skip(`SpO2 valid ${(valid * 100).toFixed(0)} % < 50 %`);
  if (a.harmonize && night.signals.spo2) night.signals.spo2 = { fs: 1, data: Oxy.harmonizeSpo2(night.signals.spo2.data) };
  if ((blocks.includes('resp') || blocks.includes('sec1hz-e')) && !night.signals.resp) {
    const r = night.respRaw || (RESP_SOURCES[cohort] ? RESP_SOURCES[cohort](dir, id) : null);
    if (r) night.signals.resp = r;
  }
  delete night.respRaw;
  if (blocks.some((b) => BLOCKS[b].input === 'ecg') && !night.signals.ecg) {
    const raw = night.ecgRaw || (ECG_SOURCES[cohort] ? ECG_SOURCES[cohort](dir, id) : null),
      beats = raw ? ecgBeats(raw.data, beatRate(raw.fs)) : null;
    if (!beats) return skip(raw ? 'ECG present, under 10 beats detected' : 'no ECG lead');
    night.signals.ecg = beats;
  }
  delete night.ecgRaw;
  if (night.gridOffsetSec) {
    // shift every signal once onto the scorer's grid (the labels already sit on it)
    const s0 = night.gridOffsetSec;
    for (const [k, s] of Object.entries(night.signals)) {
      if (!s) continue;
      if (k === 'ecg' && s.t) {
        const keep = [];
        for (let j = 0; j < s.t.length; j++) if (s.t[j] >= s0) keep.push(j);
        night.signals.ecg = { t: Float64Array.from(keep, (j) => s.t[j] - s0), nn: Float64Array.from(keep, (j) => s.nn[j]), ok: Uint8Array.from(keep, (j) => s.ok[j]), amp: Float64Array.from(keep, (j) => s.amp[j]) };
      } else if (s.data && s.fs) night.signals[k] = { ...s, data: s.data.subarray(Math.round(s0 * s.fs)) };
    }
  }
  if (blocks.some((b) => BLOCKS[b].input === 'eeg') && !night.signals.eeg) {
    // after the grid shift: the EEG file already sits on the label grid
    const g = eegSidecar(cohort, id, night.nEpochs, a['eeg-dir'], a['eeg-deriv'] || 'fm');
    if (typeof g === 'string') return skip(g);
    night.signals.eeg = g;
  }
  const F = nightFeatures(night, blocks);
  writeFileSync(bin + '.tmp', Buffer.from(F.X.buffer));
  renameSync(bin + '.tmp', bin);
  writeFileSync(meta + '.tmp', JSON.stringify({ id, n: night.nEpochs, k: F.k, names: F.names, labels: Array.from(night.labels) }));
  renameSync(meta + '.tmp', meta);
  return 'ok';
}

function args(argv) {
  const a = {};
  for (let i = 0; i < argv.length; i++)
    if (argv[i].startsWith('--')) {
      const k = argv[i].slice(2);
      a[k] = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true;
    }
  return a;
}

function main() {
  const a = args(process.argv.slice(2));
  for (const k of ['cohort', 'dir', 'cache', 'blocks', 'tag'])
    if (typeof a[k] !== 'string') {
      console.error(`build-cache: --${k} is needed (see the head of this file)`);
      process.exit(2);
    }
  if (!COHORTS[a.cohort]) throw new Error(`corpus "${a.cohort}" has no reader here (have: ${Object.keys(COHORTS).join(', ')})`);
  const blocks = a.blocks.split(',');
  for (const b of blocks) if (!BLOCKS[b]) throw new Error(`block "${b}" is not here (have: ${Object.keys(BLOCKS).join(', ')})`);
  if (typeof a.tepna === 'string') TEPNA = resolve(a.tepna);
  if (a['beat-step'] !== undefined) {
    if (a['beat-step'] === 'repaired' && blocks.some((b) => b !== 'ecg-hrv' && b !== 'ecg-delta'))
      throw new Error('--beat-step repaired is for the blocks ecg-hrv and ecg-delta only: no other block was read with it');
    setBeatStep(a['beat-step']);
  }
  if (a['fit-rate']) FIT_RATE = true;
  if (a['no-labels']) {
    // only the reader of the corpus "challenge" honours the flag; every other reader would open its stage files all the same
    if (a.cohort !== 'challenge') throw new Error(`--no-labels is for the corpus "challenge" only: the reader of "${a.cohort}" opens its stage files`);
    NO_LABELS = true;
  }
  mkdirSync(join(a.cache, a.cohort), { recursive: true });
  const ids = COHORTS[a.cohort].list(a.dir).slice(0, a.limit ? +a.limit : undefined),
    step = a.shards ? +a.shards : 1,
    first = a.shard ? +a.shard : 0;
  const count = { ok: 0, none: 0, skip: 0, err: 0 };
  for (let i = first; i < ids.length; i += step) {
    try {
      count[buildOne(a, ids[i], blocks, a.tag)]++;
    } catch (e) {
      writeFileSync(join(a.cache, a.cohort, `${ids[i]}.err`), String(e && e.message));
      count.err++;
    }
  }
  console.log(`build-cache ${a.cohort} ${a.tag}: ${count.ok} written, ${count.none} not usable, ${count.skip} already there, ${count.err} errors (see *.err in the cache)`);
  if (count.err) process.exitCode = 1;
}

if (process.argv[1] && realpathSync(fileURLToPath(import.meta.url)) === realpathSync(process.argv[1])) main();
