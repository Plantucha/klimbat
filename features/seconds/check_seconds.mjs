// check_seconds.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
/* Known-answer checks of the per-second series, on synthetic signals. Usage: node features/seconds/check_seconds.mjs */
import { SECOND_BLOCKS } from './per-second-series.mjs';

let bad = 0;
const ok = (name, pass, detail = '') => { console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}${detail ? '  ' + detail : ''}`); if (!pass) bad++; };
const col = (r, name) => r.cols[r.names.indexOf(name)];
const nEpochs = 4, S = nEpochs * 30;

/* EEG: a sine of amplitude 2 at 6 Hz lies in the theta band; its mean-square power is 2, so the series is log10(2). */
{
  const fs = 200, x = new Float64Array(S * fs);
  for (let i = 0; i < x.length; i++) x[i] = 2 * Math.sin((2 * Math.PI * 6 * i) / fs);
  x[50 * fs + 3] = NaN;
  const r = SECOND_BLOCKS['sec1hz-g'].extract({ nEpochs, signals: { eeg: { fs, data: x } } });
  ok('EEG: 6 series of 30 values per epoch', r.cols.length === 180 && r.cols[0].length === nEpochs);
  const th = col(r, 'sec.theta.s10')[1], de = col(r, 'sec.delta.s10')[1];
  ok('EEG: theta power of the sine is log10(2)', Math.abs(th - Math.log10(2)) < 1e-6, `difference ${Math.abs(th - Math.log10(2)).toExponential(1)}`);
  ok('EEG: delta power of the sine is far below', de < th - 6);
  ok('EEG: a second with a sample not measured is NaN', Number.isNaN(col(r, 'sec.theta.s20')[1]));
}
/* Heart: one beat a second gives 60 beats a minute; the amplitude series holds the beat amplitude; no belt, no belt series. */
{
  const t = Float64Array.from({ length: S }, (_, i) => i + 0.25), amp = Float64Array.from(t, () => 1.5);
  const r = SECOND_BLOCKS['sec1hz-e'].extract({ nEpochs, signals: { ecg: { t, amp } } });
  ok('heart: 3 series of 30 values per epoch', r.cols.length === 90);
  ok('heart: heart rate is 60 a minute', col(r, 'sec.ihr.s05')[2] === 60);
  ok('heart: beat amplitude is carried', col(r, 'sec.ramp.s05')[2] === 1.5);
  ok('heart: no belt gives NaN, not zero', Number.isNaN(col(r, 'sec.resp.s05')[2]));
  const fsr = 10, belt = Float64Array.from({ length: S * fsr }, (_, i) => Math.floor(i / fsr));
  const r2 = SECOND_BLOCKS['sec1hz-e'].extract({ nEpochs, signals: { ecg: { t, amp }, resp: { fs: fsr, data: belt } } });
  ok('heart: belt series is the mean of each second', col(r2, 'sec.resp.s07')[1] === 37);
}
/* Oximeter: the values pass through; a second not measured stays NaN. */
{
  const spo2 = Float64Array.from({ length: S }, (_, i) => 90 + (i % 7)), pulse = Float64Array.from({ length: S }, () => 55);
  spo2[31] = NaN;
  const r = SECOND_BLOCKS.sec1hz.extract({ nEpochs, signals: { spo2: { fs: 1, data: spo2 }, pulse: { fs: 1, data: pulse } } });
  ok('oximeter: 2 series of 30 values per epoch', r.cols.length === 60);
  ok('oximeter: values pass through', col(r, 'sec.spo2.s02')[1] === spo2[32] && col(r, 'sec.pulse.s02')[1] === 55);
  ok('oximeter: a second not measured is NaN', Number.isNaN(col(r, 'sec.spo2.s01')[1]));
}
console.log(bad ? `${bad} check(s) FAILED` : 'all checks passed');
process.exit(bad ? 1 : 0);
