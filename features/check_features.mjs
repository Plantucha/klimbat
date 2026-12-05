#!/usr/bin/env node
// check_features.mjs
// Copyright 2026 Michal Planicka
// SPDX-License-Identifier: Apache-2.0
//
// Regenerates each line's synthetic night, runs the feature code on it and compares the result with the
// inputs stored beside the formulas. No recording is involved. Usage: node features/check_features.mjs
import { execFileSync } from 'node:child_process';
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const tmp = mkdtempSync(join(tmpdir(), 'klimbat-'));
let bad = 0;
try {
  for (const line of ['eeg', 'heart', 'oximeter']) {
    const out = join(tmp, line + '.json');
    execFileSync(process.execPath, [join(here, line, 'gen-vectors.mjs'), join(here, line), out], { stdio: 'ignore' });
    const got = JSON.parse(readFileSync(out, 'utf8'));
    const want = JSON.parse(readFileSync(join(here, '..', 'formulas', line, 'vectors', 'features-synthetic.json'), 'utf8'));
    let cells = 0, differ = 0;
    const rows = want.features.length;
    if (got.features.length !== rows) differ = -1;
    else for (let i = 0; i < rows; i++) for (let j = 0; j < want.features[i].length; j++) { cells++; if (got.features[i][j] !== want.features[i][j]) differ++; }
    const names = want.names ? JSON.stringify(got.names) === JSON.stringify(want.names) : true;
    const ok = differ === 0 && names;
    if (!ok) bad++;
    console.log(`${line.padEnd(9)} epochs ${String(rows).padStart(3)}  cells ${String(cells).padStart(6)}  cells that differ ${differ}  names ${names ? 'equal' : 'DIFFER'}  ${ok ? 'ok' : 'FAIL'}`);
  }
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
console.log(bad ? `${bad} line(s) FAILED` : 'all lines match');
process.exit(bad ? 1 : 0);
