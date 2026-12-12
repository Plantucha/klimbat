#!/usr/bin/env node
// check_vectors.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// Run the JavaScript reference evaluator on each formula's synthetic night and compare with the stored output.
// The stored output is the one the Python reference evaluators made; the same cases as check_vectors.py.
//
// Usage: node formulas/check_vectors.mjs
// Needs Node.js 20 or later, no package. Exit code 0 when every case matches.
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { evaluate, measured, stages } from './stage_ref.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const CASES = {
  eeg: { full: null },
  heart: { full: null, no_effort_series: [261, 356], no_beats: [0, 260] },
  oximeter: { full: null, no_pulse: [135, 255], no_spo2: [0, 135] },
};
const LIMIT = 1e-6;
let bad = 0;
for (const [line, cases] of Object.entries(CASES)) {
  const d = join(HERE, line), v = JSON.parse(readFileSync(join(d, 'vectors', 'features-synthetic.json'), 'utf8'));
  for (const mf of readdirSync(d).filter(f => f.endsWith('.json')).sort()) {
    const m = JSON.parse(readFileSync(join(d, mf), 'utf8'));
    for (const [name, drop] of Object.entries(cases)) {
      const want = line === 'eeg' ? v.expected[m.id] : v.expected[m.id][name];
      const night = v.features.map(r => r.map((x, j) => (drop && j >= drop[0] && j < drop[1]) ? null : x));
      const p = evaluate(m, night);
      let diff = 0;
      for (let i = 0; i < p.length; i++) for (let k = 0; k < 4; k++) diff = Math.max(diff, Math.abs(p[i][k] - want.posterior[i][k]));
      const ok = diff <= LIMIT && stages(p) === want.stages && p.length === want.posterior.length;
      if (!ok) bad++;
      console.log(`${line.padEnd(8)} ${m.id.padEnd(36)} ${name.padEnd(17)} epochs ${String(p.length).padStart(3)}  largest difference ${diff.toExponential(1)}  ${ok ? 'ok' : 'FAIL'}`);
    }
    // epochs 10 to 19 with no measured value (a coverage column or a measured-share column holds 0 there, a true value):
    // they are marked, and beside them only the epochs that the stored night marks itself
    const cov = new Set(m.inputs.names.map((n, j) => ((n.includes('coverage') || n.endsWith('.meas')) && !n.includes('@±') && !n.includes('-ctx')) ? j : -1));
    const sb = stages(evaluate(m, v.features), measured(m, v.features));
    const night = v.features.map((r, i) => (i >= 10 && i < 20) ? r.map((x, j) => (cov.has(j) ? 0 : null)) : r);
    const p = evaluate(m, night), s = stages(p, measured(m, night)), s0 = stages(p);
    const rest = t => t.slice(0, 10) + t.slice(20), count = t => t.split('-').length - 1;
    const wantS = [...s0].map((c, i) => ((i >= 10 && i < 20) || sb[i] === '-') ? '-' : c).join('');
    const st = (v.not_scored || {})[m.id];   // the stored known answer of the marking
    const ok = s === wantS && !s0.includes('-') && !!st && st.stored_night === sb && st.epochs_10_to_19_empty === s;
    if (!ok) bad++;
    console.log(`${line.padEnd(8)} ${m.id.padEnd(36)} ${'not_scored'.padEnd(17)} epochs ${String(s.length).padStart(3)}  marked ${count(s.slice(10, 20))} of 10, ${count(rest(s))} elsewhere (the stored night marks ${count(rest(sb))})  ${ok ? 'ok' : 'FAIL'}`);
    if (line === 'eeg') {
      // the stored night as the feature code wrote it: in a drop-out every EEG column is empty and eeg.meas holds 0 or a small share
      const jm = m.inputs.names.indexOf('eeg.meas');
      const gap = v.features.map(r => !r.some((x, k) => k !== jm && Number.isFinite(x)));
      const nGap = gap.filter(Boolean).length;
      const ok2 = nGap >= 2 && gap.every((g, i) => !g || Number.isFinite(v.features[i][jm])) && [...sb].every((c, i) => (c === '-') === gap[i]);
      if (!ok2) bad++;
      console.log(`${line.padEnd(8)} ${m.id.padEnd(36)} ${'stored_drop_out'.padEnd(17)} epochs ${String(sb.length).padStart(3)}  marked ${[...sb].filter((c, i) => c === '-' && gap[i]).length} of ${nGap} drop-out epochs, ${[...sb].filter((c, i) => c === '-' && !gap[i]).length} elsewhere  ${ok2 ? 'ok' : 'FAIL'}`);
    }
  }
}
console.log(bad ? `${bad} case(s) FAILED` : 'all cases match');
process.exit(bad ? 1 : 0);
