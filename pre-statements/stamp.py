#!/usr/bin/env python3
# stamp.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Time stamps for the pre-statements and for the results of their reads.

    python pre-statements/stamp.py stamp FILE      # two time stamp services and the Bitcoin calendar servers
    python pre-statements/stamp.py upgrade         # some hours later: fetch the Bitcoin block proofs
    python pre-statements/stamp.py verify          # check every stamp in this folder (no network)
    python pre-statements/stamp.py verify FILE     # check the stamps of one file

Two kinds of stamp, and only the SHA-256 of the file leaves the machine for either.

FILE.<service>.tsr is a signed statement of a time stamp service (RFC 3161): "a file with this SHA-256
existed at this time". Two services that do not depend on each other sign each file. `verify` checks, with
OpenSSL and the certificate store of the system, that the stamp is signed by the service and belongs to the
file as it is now, and prints the time.

FILE.ots is an OpenTimestamps proof: the hash is tied into a transaction of the Bitcoin chain, so the time
rests on no company. It takes some hours until a block holds it; `upgrade` then completes the proof file.
`verify` checks here, with no network, that the proof file is a proof of this file and whether it reaches a
block. That the block exists, and its time, is checked with `ots verify FILE.ots` (the opentimestamps-client
package), which asks a Bitcoin node or a block explorer.

A file changed after its stamp fails every check.

Needs Python 3 and the `openssl` program; `stamp` and `upgrade` also use the `ots` program when it is
installed. Exit code 0 when every check holds."""
import glob, hashlib, os, re, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICES = {'digicert': 'http://timestamp.digicert.com', 'sectigo': 'http://timestamp.sectigo.com'}


def ca_args():
    for d in ('/etc/ssl/certs', '/etc/pki/tls/certs'):
        if os.path.isdir(d): return ['-CApath', d]
    import ssl
    f = ssl.get_default_verify_paths().cafile
    return ['-CAfile', f] if f else []


def run(args, data=None):
    return subprocess.run(['openssl', 'ts', *args], input=data, capture_output=True)


def check(path, tsr):
    """(ok, time, text). The stamp belongs to the file and is signed by a service the system trusts."""
    r = run(['-verify', '-data', path, '-in', tsr, *ca_args()])
    t = run(['-reply', '-in', tsr, '-text']).stdout.decode('utf-8', 'replace')
    m = re.search(r'Time stamp: (.+)', t); h = re.search(r'Hash Algorithm: (\S+)', t)
    return r.returncode == 0 and b'Verification: OK' in r.stdout, (m.group(1).strip() if m else '?'), (h.group(1) if h else '?')


def stamp(path):
    bad = 0
    for name, url in SERVICES.items():
        out = f'{path}.{name}.tsr'
        if os.path.exists(out): print(f'  kept  {os.path.basename(out)} (a stamp is never made twice)'); continue
        q = run(['-query', '-data', path, '-sha256', '-cert']).stdout
        req = urllib.request.Request(url, data=q, headers={'Content-Type': 'application/timestamp-query', 'User-Agent': 'curl'})
        with tempfile.NamedTemporaryFile(dir=os.path.dirname(out) or '.', delete=False) as f:
            f.write(urllib.request.urlopen(req, timeout=40).read()); tmp = f.name
        ok, when, _ = check(path, tmp)
        if ok: os.replace(tmp, out); print(f'  ok    {os.path.basename(out)}: {when}')
        else: os.remove(tmp); bad += 1; print(f'  FAIL  {name}: the reply does not verify')
    return bad


OTS_MAGIC = b'\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94'   # the fixed first 31 bytes of a proof file
BLOCK_TAG = bytes.fromhex('0588960d73d71901')                                          # marks "this is in a Bitcoin block"
PENDING_TAG = bytes.fromhex('83dfe30d2ef90c8e')                                        # marks "a calendar server holds it, no block yet"


def ots_program():
    import shutil
    return os.environ.get('KLIMBAT_OTS') or shutil.which('ots')


def ots_stamp(path):
    """The Bitcoin stamp (OpenTimestamps). Needs the `ots` program; without it this step is left out and said so."""
    out = path + '.ots'; prog = ots_program()
    if os.path.exists(out): print(f'  kept  {os.path.basename(out)} (a stamp is never made twice)'); return 0
    if not prog: print('  note  no `ots` program found: no Bitcoin stamp made (pip install opentimestamps-client)'); return 0
    r = subprocess.run([prog, 'stamp', path], capture_output=True, timeout=180)
    if r.returncode or not os.path.exists(out): print('  FAIL  ots stamp: ' + r.stderr.decode('utf-8', 'replace')[-200:]); return 1
    print(f'  ok    {os.path.basename(out)}: sent to the calendar servers; run `upgrade` some hours later'); return 0


def ots_upgrade(path):
    """Fetch the path into a Bitcoin block from the calendar servers, once a block holds it."""
    out = path + '.ots'; prog = ots_program()
    if not os.path.exists(out) or not prog: print(f'  note  {os.path.basename(out)}: no proof file or no `ots` program'); return 0
    subprocess.run([prog, 'upgrade', out], capture_output=True, timeout=180)
    if os.path.exists(out + '.bak'): os.remove(out + '.bak')
    _, state = ots_check(path); print(f'  ok    {os.path.basename(out)}: {state}'); return 0


def ots_check(path):
    """(ok, state), with no network: the proof file is a proof of THIS file. Whether the block exists is for `ots verify`."""
    b = open(path + '.ots', 'rb').read(); sha = hashlib.sha256(open(path, 'rb').read()).digest()
    ok = b[:31] == OTS_MAGIC and b[31:33] == b'\x01\x08' and b[33:65] == sha
    state = 'in a Bitcoin block' if BLOCK_TAG in b else ('waits for a block' if PENDING_TAG in b else 'no attestation')
    return ok and state != 'no attestation', state


def verify(paths):
    bad = n = 0
    for p in paths:
        stamps = sorted(glob.glob(glob.escape(p) + '.*.tsr'))
        if not stamps: bad += 1; print(f'  FAIL  {os.path.basename(p)}: no stamp'); continue
        sha = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        for s in stamps:
            ok, when, alg = check(p, s); n += 1; bad += not ok
            print('  %-4s %s  %s  %s  sha256 %s' % ('ok' if ok else 'FAIL', os.path.basename(p), s[len(p) + 1:-4], when, sha[:16]))
        if len(stamps) < 2: bad += 1; print(f'  FAIL  {os.path.basename(p)}: one stamp only; two services sign each file')
        if os.path.exists(p + '.ots'):
            ok, state = ots_check(p); n += 1; bad += not ok
            print('  %-4s %s  bitcoin  %s' % ('ok' if ok else 'FAIL', os.path.basename(p), state if ok else 'the proof file is not a proof of this file'))
    return bad, n


def main(a):
    if len(a) >= 2 and a[0] == 'stamp':
        ps = [os.path.abspath(p) for p in a[1:]]
        bad = sum(stamp(p) + ots_stamp(p) for p in ps); b2, _ = verify(ps); bad += b2
    elif len(a) >= 1 and a[0] == 'upgrade':
        ps = [os.path.abspath(p) for p in a[1:]] or sorted(p[:-4] for p in glob.glob(os.path.join(HERE, '*.ots')))
        bad = sum(ots_upgrade(p) for p in ps); b2, _ = verify(ps); bad += b2
    elif a and a[0] == 'verify':
        paths = [os.path.abspath(p) for p in a[1:]] or sorted(p for p in glob.glob(os.path.join(HERE, '*.md')) if os.path.basename(p) != 'README.md')
        bad, n = verify(paths); print(f'stamp: {n} stamps of {len(paths)} files checked')
    else:
        print(__doc__); return 2
    print('stamp: ' + ('all checks hold' if not bad else f'{bad} check(s) FAILED')); return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
