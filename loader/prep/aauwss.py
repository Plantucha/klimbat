#!/usr/bin/env python3
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
# aauwss.py <AAUWSS.zip> <out> [max nights]
# AAUWSS (CC BY 4.0). The EDFs and the workbooks of manual annotations are read in place from the zip (the
# xlsx with the standard library; the .pkl members are never opened). Labels are placed by absolute time stamp
# on a 30 s grid, not by row order. A subject recorded in several EDF parts gives one night per part, each
# kept only with 60 epochs or more. Blood oxygen and pulse come from the transcutaneous CO2 monitor (1 Hz),
# not from a finger oximeter; a sample out of range is absent.
# Conversion only: no feature is computed here. Written per night into <out>:
#   <id>.json {id, n, labels (0 wake, 1 light, 2 deep, 3 REM, -1 not scored), ecg_fs, ...}
#   <id>.ecg.f32  <id>.resp.f32  <id>.spo2.f64  <id>.pulse.f64
import sys, os, re, io, json, html, zipfile, datetime as dt, numpy as np
SRC, OUT = sys.argv[1], sys.argv[2]; MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
os.makedirs(OUT, exist_ok=True)
MAP = {'wake': 0, 'w': 0, 'n1': 1, 'n2': 1, 'n3': 2, 'rem': 3, 'r': 3}
WANT = [('ECG',), ('Inductance Thora', 'Thorax'), ('SpO2 (CO2)',), ('Pulse (CO2)',)]
E0 = dt.datetime(1899, 12, 30)
FMT = ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%d/%m/%Y %H:%M:%S', '%m/%d/%Y %H:%M:%S', '%d.%m.%Y %H:%M:%S', '%d-%m-%Y %H:%M:%S', '%Y/%m/%d %H:%M:%S')

def edf(f, want):
    h = f.read(256); ns = int(h[252:256]); nrec = int(h[236:244]); dur = float(h[244:252]); hl = int(h[184:192])
    H = f.read(ns * 256); g = lambda o, w: [H[o + i * w: o + (i + 1) * w].decode('latin-1').strip() for i in range(ns)]
    lab = g(0, 16); o = ns * 16 + ns * 80 + ns * 8
    pmin, pmax = [float(x) for x in g(o, 8)], [float(x) for x in g(o + ns * 8, 8)]
    dmin, dmax = [float(x) for x in g(o + ns * 16, 8)], [float(x) for x in g(o + ns * 24, 8)]
    nsamp = [int(x) for x in g(o + ns * 32 + ns * 80, 8)]; rec = sum(nsamp); f.read(hl - 256 - ns * 256)
    b = f.read(); raw = np.frombuffer(b, dtype='<i2', count=len(b) // 2); nav = len(raw) // rec
    nrec = nav if nrec < 0 else min(nrec, nav); raw = raw[: nrec * rec].reshape(nrec, rec)
    d, t = h[168:176].decode(), h[176:184].decode()
    t0 = dt.datetime(2000 + int(d[6:8]), int(d[3:5]), int(d[0:2]), int(t[0:2]), int(t[3:5]), int(t[6:8]))
    out = {}
    for w in want:
        c = next((c for c in w if c in lab), None)   # want = tuple of accepted labels, first match in order
        if c is None: out[w[0]] = None; continue
        k = min((i for i, l in enumerate(lab) if l == c), key=lambda i: nsamp[i])   # a label present twice: the slow copy
        off = sum(nsamp[:k]); x = raw[:, off: off + nsamp[k]].reshape(-1).astype(np.float64)
        out[w[0]] = ((x - dmin[k]) * (pmax[k] - pmin[k]) / (dmax[k] - dmin[k]) + pmin[k], nsamp[k] / dur, c)
    return out, t0, nrec * dur

def onehz(x, fs, lo, hi):
    k = int(round(fs)); x = x[: (len(x) // k) * k].copy(); x[(x < lo) | (x > hi)] = np.nan
    with np.errstate(all='ignore'): return np.nanmean(x.reshape(-1, k), axis=1)

def xlsx_rows(buf):
    # first worksheet as a list of {column letter: text}; shared strings optional (t="s"), inline strings (t="inlineStr") and literals accepted
    x = zipfile.ZipFile(io.BytesIO(buf)); nm = {n.lower(): n for n in x.namelist()}; ss = []
    if 'xl/sharedstrings.xml' in nm:
        for m in re.finditer(r'<si\b[^>]*?(?:/>|>(.*?)</si>)', x.read(nm['xl/sharedstrings.xml']).decode('utf-8', 'replace'), re.S):
            ss.append(''.join(re.findall(r'<t\b[^>]*>([^<]*)</t>', m.group(1) or '')))
    # the first worksheet by its number (sheet2 comes before sheet10)
    sh = min((n for n in x.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n.lower())), key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1))); rows = []
    for r in re.findall(r'<row\b[^>]*>(.*?)</row>', x.read(sh).decode('utf-8', 'replace'), re.S):
        c = {}; pos = 0
        for m in re.finditer(r'<c\b([^>]*?)(?:/>|>(.*?)</c>)', r, re.S):
            a, body = m.group(1), m.group(2) or ''; col = re.search(r'\br="([A-Z]+)\d+"', a); t = re.search(r'\bt="(\w+)"', a); t = t.group(1) if t else 'n'
            key = col.group(1) if col else chr(65 + pos); pos += 1
            if t == 'inlineStr': val = ''.join(re.findall(r'<t\b[^>]*>([^<]*)</t>', body))
            else:
                v = re.search(r'<v\b[^>]*>([^<]*)</v>', body); val = v.group(1) if v else ''
                if t == 's' and val.isdigit() and int(val) < len(ss): val = ss[int(val)]
            c[key] = html.unescape(val).strip()
        if c: rows.append(c)
    return rows

def when(v, t0, secs):
    # an Excel serial, a text date-time or a bare clock time → seconds after the EDF start (None when unreadable)
    def clock(tod):
        r = (tod - (t0.hour * 3600 + t0.minute * 60 + t0.second)) % 86400
        return r - 86400 if r > 86400 - 3600 else r
    v = v.strip()
    if re.fullmatch(r'\d+(\.\d+)?([eE][-+]?\d+)?', v):
        x = float(v)
        return (E0 + dt.timedelta(days=x) - t0).total_seconds() if x >= 1 else clock(x * 86400)
    v = re.sub(r'\.\d+$', '', v); m = re.fullmatch(r'(\d{1,2}):(\d{2})(?::(\d{2}))?', v)
    if m: return clock(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3) or 0))
    c = []
    for f in FMT:
        try: c.append((dt.datetime.strptime(v, f) - t0).total_seconds())
        except ValueError: pass
    return next((x for x in c if -3600 <= x <= secs + 3600), c[0] if c else None)

z = zipfile.ZipFile(SRC); names = z.namelist(); ann = {}; book = {}
for n in sorted(n for n in names if n.lower().endswith('.xlsx') and 'annotation' in n.lower()):
    k = re.search(r'subject_(\d+)', n.split('/')[-1])
    if not k: continue
    if int(k.group(1)) in book: sys.exit(f'subject {k.group(1)}: two annotation workbooks ({book[int(k.group(1))]} and {n}); exactly one is needed')
    book[int(k.group(1))] = n
    try: rows = xlsx_rows(z.read(n))
    except Exception as e: print(f'ann {k.group(1)}: workbook unreadable ({type(e).__name__}: {e}), skipped', flush=True); continue
    hi = next((i for i, r in enumerate(rows) if 'Sleep Stage' in r.values()), None); tc, sc, body = 'B', 'C', rows
    if hi is not None:
        inv = {v: c for c, v in rows[hi].items()}; sc = inv['Sleep Stage']; body = rows[hi + 1:]
        tc = inv.get('Event Start Time') or next((c for v, c in inv.items() if 'time' in v.lower()), 'B')
    d = [(r[tc], r[sc]) for r in body if r.get(tc) and r.get(sc)]; ann[int(k.group(1))] = d
    if hi is None: print(f'ann {k.group(1)}: no header row with "Sleep Stage"; the time is taken from column B and the stage from column C', flush=True)
    print(f'ann {k.group(1)}: {len(d)} rows of {len(rows)} · time col {tc} · stage col {sc} · first {d[:1]} · raw row 2 {rows[1] if len(rows) > 1 else None}', flush=True)

done = 0; unknown = {}; seen = set()
for m in sorted(n for n in names if n.lower().endswith('.edf'))[:MAX]:
    k = re.fullmatch(r'subject_(\d+)(?:_(\d+))?', m.split('/')[-1][:-4])
    if not k or not ann.get(int(k.group(1))): print(f'{m}: no annotation rows, skipped', flush=True); continue
    sid = k.group(1) + ('_' + k.group(2) if k.group(2) else '')
    if sid in seen: sys.exit(f'{sid}: two EDF files of this name in the zip; exactly one is needed')
    seen.add(sid)
    with z.open(m) as f: sig, t0, secs = edf(f, WANT)
    if sig['ECG'] is None: print(f'{sid}: no ECG, skipped', flush=True); continue
    ev = []
    for tv, sv in ann[int(k.group(1))]:
        t = when(tv, t0, secs)
        if t is not None and -0.5 <= t < secs: ev.append((max(t, 0.0), sv))
    ev.sort()
    if not ev: print(f'{sid}: no label row inside the recording (EDF start {t0}, {secs / 3600:.2f} h), skipped', flush=True); continue
    off = ev[0][0]; ecg, fs, _ = sig['ECG']; s0 = int(round(off * fs)); ep = int(round(30 * fs))
    n = min(int(round((ev[-1][0] - off) / 30)) + 1, (len(ecg) - s0) // ep)
    if n < 60: print(f'{sid}: {n} epochs, skipped', flush=True); continue
    labels = np.full(n, -1, np.int8); offgrid = 0; clash = 0
    for t, v in ev:
        q = (t - off) / 30; e = int(round(q)); offgrid += abs(q - e) > 0.1; c = MAP.get(v.strip().lower())
        if c is None: unknown[v] = unknown.get(v, 0) + 1
        elif 0 <= e < n:
            clash += bool(labels[e] >= 0 and labels[e] != c); labels[e] = c
    if clash: print(f'{sid}: {clash} epochs hold two rows of different stage; the later row is kept', flush=True)
    nid = 'aauwss-' + sid
    meta = {'id': nid, 'subject': 'aauwss-' + k.group(1), 'n': int(n), 'labels': labels.tolist(), 'ecg_fs': fs, 'gridOffsetSec': round(off, 3)}
    ecg[s0: s0 + n * ep].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.ecg.f32'))
    if sig['Inductance Thora'] is not None:
        r, rfs, _ = sig['Inductance Thora']; rs = int(round(off * rfs))
        r[rs: rs + int(n * 30 * rfs)].astype(np.float32).tofile(os.path.join(OUT, f'{nid}.resp.f32')); meta['resp_fs'] = rfs
    for nm, fn, lo, hi in (('SpO2 (CO2)', 'spo2', 50, 100), ('Pulse (CO2)', 'pulse', 20, 250)):
        if sig[nm] is not None:
            x, xfs, _ = sig[nm]; xs = int(round(off * xfs))
            onehz(x[xs: xs + int(n * 30 * xfs)], xfs, lo, hi).tofile(os.path.join(OUT, f'{nid}.{fn}.f64'))
    have = ','.join(f'{sig[w[0]][2]} {sig[w[0]][1]:g} Hz' for w in WANT[1:] if sig[w[0]] is not None)
    meta['source'] = (f'AAUWSS {sid} · {n} epochs · labelled {int((labels >= 0).sum())} · AASM · EDF start {t0} · grid +{off:.1f} s by clock'
                      f' · off-grid rows {int(offgrid)} · ECG {fs:g} Hz · {have}')
    json.dump(meta, open(os.path.join(OUT, nid + '.json'), 'w')); print(meta['source'], flush=True); done += 1; del sig, ecg
print(f'prepared {done} nights -> {OUT}; unknown stage labels {unknown}')
