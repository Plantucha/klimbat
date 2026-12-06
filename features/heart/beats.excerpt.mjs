// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// Excerpt of the lab's tools/stage-lab.mjs: how the beat series of the heart and strap lines was made from one ECG lead.
// It is here to state the procedure exactly. It does not run alone: loader/build-cache.mjs holds the running copy
// of this code, and the detector's files are in the folder tepna/ beside this file.
//
// The detector is the ECG engine of the Tepna suite (https://github.com/Plantucha/Tepna, Apache-2.0), loaded
// into a vm context from three files of that repository, in this order (makeEcgRealm does only that):
//   clock.js              version of commit 4e111557e3683ef6cd054c9939e9ae661a4abd07
//   kernel-constants.js   version of commit 02d335d5bcd3df88624b37a4127a81b81682fa2a
//   ecgdex-dsp.js         version of commit 413963da24d36899d4a916b4dfb16b7e7096f08a
// That last commit holds all three files in these versions. The call below passes no list of gaps, so
// nnSpansGap marks an interval that spans a beat the detector rejected.
// ECGDSP.analyze band-passes the lead (5-15 Hz), finds R peaks with a Pan-Tompkins detector, refines each peak
// to a fraction of a sample, and gives every beat a signal quality index.
//
// x = the ECG lead as an array, fs = its sampling rate. ecgBeats returns
//   t   beat times in seconds        nn  the detector's interval series in milliseconds
//   ok  1 where the beat is usable   amp the R amplitude on the band-passed trace
// This is the beat series that features/heart/stage-lab-ecgblocks.mjs starts from.

let ecgRealm = null;
// ECGDSP.analyze on a raw lead, once per (array, fs): the pulse proxy and the beat block share the call
const ecgMemo = new WeakMap();
function ecgAnalyze(x, fs) {
  if (!x || x.length < fs * 60) return null;
  if (ecgMemo.has(x)) return ecgMemo.get(x);
  if (!ecgRealm) ecgRealm = makeEcgRealm();
  // robust scale to a ±~2000 integer range: Pan–Tompkins thresholds adapt, the physical unit does not matter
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

/* the beat series for the heart inputs — a beat is usable at
   SQI >= 0.3 (the detector's own default threshold) and when its NN does not span a gap. R amplitude is read on the
   band-passed trace (baseline wander removed), the input of ECG-derived respiration. */
export const ECG_SQI_MIN = 0.3;
export function ecgBeats(x, fs) {
  const out = ecgAnalyze(x, fs);
  const t = out && out.ttSec;
  if (!t || t.length < 10) return null;
  const m = t.length,
    ok = new Uint8Array(m),
    amp = new Float64Array(m);
  for (let j = 0; j < m; j++) {
    ok[j] = out.sqi[j] >= ECG_SQI_MIN && !out.nnSpansGap[j] ? 1 : 0;
    const p = out.peaksIdx[j];
    amp[j] = out.bp && p >= 0 && p < out.bp.length ? out.bp[p] : NaN;
  }
  return { t: Float64Array.from(t), nn: Float64Array.from(out.nnMs), ok, amp };
}
