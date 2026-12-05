// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
// excerpt of the lab's tools/stage-lab.mjs: the chest strap's effort series from its 3-axis accelerometer at 25 samples a second.
// a = the samples as x, y, z per row (NaN = no sample in that 1/25 s bin); the result is night.respRaw = { fs, data }.
    const pa = join(dir, `${id}.acc25.f32`); // v35: the strap's 3-axis ACC at 25 Hz → breathing projection + chest angle
    if (m.acc25_fs && existsSync(pa)) {
      const b = readFileSync(pa),
        a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)),
        fs = m.acc25_fs,
        L = Math.floor(a.length / 3),
        ax = [0, 1, 2].map((k) => Float64Array.from({ length: L }, (_, i) => a[i * 3 + k]));
      const rm = (x, w) => {
        const out = new Float64Array(x.length);
        let s = 0,
          q = 0;
        const h = Math.floor(w / 2);
        for (let i = 0; i < x.length; i++) {
          const add = i + h,
            drop = i - h - 1;
          if (add < x.length && Number.isFinite(x[add])) {
            s += x[add];
            q++;
          }
          if (drop >= 0 && Number.isFinite(x[drop])) {
            s -= x[drop];
            q--;
          }
          out[i] = q ? s / q : NaN;
        }
        return out;
      };
      // breathing band per axis: 0.5 s mean minus 10 s mean; the axis with the most band power carries the breathing
      const bp = ax.map((x) => {
        const lo = rm(x, Math.round(fs * 10)),
          hi = rm(x, Math.round(fs * 0.5));
        return Float64Array.from(hi, (v, i) => v - lo[i]);
      });
      const pw = bp.map((x) => {
        let s = 0,
          q = 0;
        for (const v of x)
          if (Number.isFinite(v)) {
            s += v * v;
            q++;
          }
        return q ? s / q : 0;
      });
      const k = pw.indexOf(Math.max(...pw));
      night.respRaw = { fs, data: bp[k] };
