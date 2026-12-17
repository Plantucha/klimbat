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

    python pre-statements/stamp.py selftest        # the proof parser on made-up proofs (no network, no file)

FILE.<service>.tsr is a signed statement of a time stamp service (RFC 3161): "a file with this SHA-256
existed at this time". Two services that do not depend on each other sign each file. `verify` checks, with
OpenSSL and the certificate store of the system, that the stamp is signed by the service and belongs to the
file as it is now, and prints the time. It also reads the organization in the certificate that signed each
stamp: the name of a stamp file must match the organization pinned to it in SERVICES, and a file passes only
with verified stamps of two DIFFERENT organizations. A count of stamp files decides nothing: two stamps of one
company fail.

FILE.ots is an OpenTimestamps proof: the hash is tied into a transaction of the Bitcoin chain, so the time
rests on no company. It takes some hours until a block holds it; `upgrade` then completes the proof file.
`verify` parses the whole proof here, with no network: it runs every operation of the proof from the SHA-256
of the file and reads every attestation at the place where the format puts one, so bytes that look like an
attestation inside the argument of an operation are data; a byte after the end of the proof is refused. It
says whether the proof is a proof of this file and whether it names a Bitcoin block. The block is then
"claimed": that the block exists and holds the value, and its time, is checked with `ots verify FILE.ots`
(the opentimestamps-client package), which asks a Bitcoin node or a block explorer.

A file changed after its stamp fails every check.

The list. TEXTS.sha256 names every stamped text of this folder with its SHA-256. `verify` without a FILE fails when a
text of the list is not in the folder, when a text of the folder is not in the list, and when a stamp or proof file
has no text. `stamp` adds a new text to the list. The history of the repository shows every change of the list.

Order. NAME.result.md is the result of the read that NAME.md states. `verify` reads the time of every stamp and
fails unless every verified stamp of a result is later than every verified stamp of its pre-statement; where both
proofs name a Bitcoin block, the block of the result must not be lower. A note (NAME.note-N.md) is checked as a
file and takes no part in the order: a note can be written before or after the read, and says which. A stamp over
another hash than SHA-256 fails, and so does a file with no Bitcoin proof file. A proof that still waits for a
block passes and is counted apart in the last lines.

Needs Python 3 and the `openssl` program; `stamp` and `upgrade` also use the `ots` program when it is
installed. Exit code 0 when every check holds."""
import datetime, glob, hashlib, os, re, subprocess, sys, tempfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# Plain http, as the services publish their addresses: the request holds only the SHA-256 of the file, and the reply
# is a signed statement that OpenSSL verifies, so a changed reply fails.
SERVICES = {'digicert': 'http://timestamp.digicert.com', 'sectigo': 'http://timestamp.sectigo.com'}
# the organization that must stand in the certificate that signed a stamp with this name
PINS = {'digicert': 'DigiCert, Inc.', 'sectigo': 'Sectigo Limited'}
MIN_AUTHORITIES = 2   # different signing organizations a file needs; never a count of stamp files


def ca_args():
    for d in ('/etc/ssl/certs', '/etc/pki/tls/certs'):
        if os.path.isdir(d): return ['-CApath', d]
    import ssl
    f = ssl.get_default_verify_paths().cafile
    if not f: sys.exit('stamp: no certificate store of the system was found, so no stamp can be verified')
    return ['-CAfile', f]


def run(args, data=None):
    return subprocess.run(['openssl', 'ts', *args], input=data, capture_output=True)


def check(path, tsr):
    """(ok, time, text). The stamp belongs to the file and is signed by a service the system trusts."""
    r = run(['-verify', '-data', path, '-in', tsr, *ca_args()])
    t = run(['-reply', '-in', tsr, '-text']).stdout.decode('utf-8', 'replace')
    m = re.search(r'Time stamp: (.+)', t); h = re.search(r'Hash Algorithm: (\S+)', t)
    return r.returncode == 0 and b'Verification: OK' in r.stdout, (m.group(1).strip() if m else '?'), (h.group(1) if h else '?')


MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
RESULT = '.result.md'


def stamp_time(text):
    """The time of a stamp as openssl prints it ("Dec  6 11:11:52 2026 GMT", with or without a fraction of a second),
    in UTC; None when it does not have that form."""
    m = re.fullmatch(r'([A-Z][a-z]{2}) +(\d{1,2}) (\d\d):(\d\d):(\d\d)(?:\.\d+)? (\d{4}) GMT', text.strip())
    if not m or m.group(1) not in MONTHS: return None
    try: return datetime.datetime(int(m.group(6)), MONTHS.index(m.group(1)) + 1, *(int(m.group(i)) for i in (2, 3, 4, 5)))
    except ValueError: return None


def with_pre(paths):
    """The paths, and for each result text among them its pre-statement, so that the order can be checked."""
    out = list(paths)
    for p in paths:
        pre = p[:-len(RESULT)] + '.md'
        if p.endswith(RESULT) and pre not in out and os.path.exists(pre): out.append(pre)
    return out


def order_problems(times, blocks):
    """(pairs, problems). times: {file name: [time of each verified stamp]}; blocks: {file name: lowest Bitcoin block
    of its proof, or None}. One problem for each result text that its stamps do not prove later than its pre-statement."""
    pairs, out = 0, []
    for name in sorted(times):
        if not name.endswith(RESULT): continue
        pre = name[:-len(RESULT)] + '.md'; pairs += 1
        if not times[name] or not times.get(pre):
            out.append(f'{name}: no verified stamp time of the result or of its pre-statement {pre}')
        elif not max(times[pre]) < min(times[name]):
            out.append(f'{name}: its earliest stamp ({min(times[name])}) is not later than the latest stamp of {pre} ({max(times[pre])})')
        elif blocks.get(pre) is not None and blocks.get(name) is not None and blocks[name] < blocks[pre]:
            out.append(f'{name}: its Bitcoin block {blocks[name]} is lower than block {blocks[pre]} of {pre}')
    return pairs, out


def signer(tsr):
    """The organization in the certificate that signed the stamp, or None when the stamp does not name exactly one
    signing certificate with exactly one organization. The chain of that certificate is the business of check()."""
    with tempfile.TemporaryDirectory() as d:
        tok, pem = os.path.join(d, 'token.der'), os.path.join(d, 'signer.pem')
        if run(['-reply', '-in', tsr, '-token_out', '-out', tok]).returncode: return None
        r = subprocess.run(['openssl', 'cms', '-verify', '-inform', 'DER', '-in', tok, '-noverify', '-signer', pem,
                            '-out', os.path.join(d, 'content')], capture_output=True)
        if r.returncode or not os.path.exists(pem): return None
        if open(pem, encoding='ascii', errors='replace').read().count('-----BEGIN CERTIFICATE-----') != 1: return None
        s = subprocess.run(['openssl', 'x509', '-in', pem, '-noout', '-subject', '-nameopt', 'sep_multiline,utf8'], capture_output=True)
        orgs = re.findall(r'^\s+O=(.+)$', s.stdout.decode('utf-8', 'replace'), re.M)
        return orgs[0].strip() if s.returncode == 0 and len(orgs) == 1 else None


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
    r = subprocess.run([prog, 'upgrade', out], capture_output=True, timeout=180)
    if os.path.exists(out + '.bak'): os.remove(out + '.bak')
    _, state = ots_check(path)
    if r.returncode:      # the program failed, or no block holds the value yet: say what it said, not 'ok'
        said = (r.stderr or r.stdout).decode('utf-8', 'replace').strip().replace('\n', ' ')[-160:]
        print(f'  note  {os.path.basename(out)}: `ots upgrade` ended with status {r.returncode} ({said}); the proof file: {state}'); return 0
    print(f'  ok    {os.path.basename(out)}: {state}'); return 0


class OtsError(Exception):
    pass


# the operations of the proof format, by tag; a proof that uses another one is refused
OTS_OPS = {0xf0: 'append', 0xf1: 'prepend', 0xf2: 'reverse', 0xf3: 'hexlify', 0x02: 'sha1', 0x03: 'ripemd160', 0x08: 'sha256'}
OTS_MSG, OTS_PAYLOAD, OTS_URI, OTS_DEPTH = 4096, 8192, 1000, 256   # the limits of the reference client


def parse_ots(buf):
    """(digest, attestations) of a whole OpenTimestamps proof. Every operation is run from the digest of the file and
    every attestation is read where the format puts one, so tag bytes inside the argument of an operation are data.
    An attestation is ('bitcoin', height, message) or ('pending', address) or ('unknown', tag). OtsError on any defect,
    a byte after the end of the proof included."""
    pos = [0]

    def take(n):
        if pos[0] + n > len(buf): raise OtsError('the proof ends early')
        b = buf[pos[0]:pos[0] + n]; pos[0] += n
        return b

    def varuint(read=lambda: take(1)[0]):
        v = shift = 0
        while True:
            if shift > 49: raise OtsError('a variable-length integer is too long')
            b = read(); v |= (b & 0x7f) << shift; shift += 7
            if not b & 0x80: return v

    def varbytes(most, least=0):
        n = varuint()
        if not least <= n <= most: raise OtsError(f'a field of {n} bytes is outside {least}..{most}')
        return take(n)

    if take(len(OTS_MAGIC)) != OTS_MAGIC: raise OtsError('not an OpenTimestamps proof: the header is wrong')
    if varuint() != 1: raise OtsError('the proof version is unknown')
    if take(1) != b'\x08': raise OtsError('the file hash is not SHA-256')
    digest = take(32); found = []

    def attestation(tag, payload, msg):
        at = [0]

        def pbyte():
            if at[0] >= len(payload): raise OtsError('an attestation payload ends early')
            at[0] += 1
            return payload[at[0] - 1]

        if tag == BLOCK_TAG:
            height = varuint(pbyte)
            if len(msg) != 32: raise OtsError(f'the value tied to block {height} is {len(msg)} bytes, not 32')
            a = ('bitcoin', height, msg)
        elif tag == PENDING_TAG:
            n = varuint(pbyte)
            if n > OTS_URI or at[0] + n > len(payload): raise OtsError('a calendar address is too long')
            uri = payload[at[0]:at[0] + n].decode('latin-1'); at[0] += n
            if not re.fullmatch(r'[A-Za-z0-9._/:-]+', uri): raise OtsError('a calendar address holds a character outside the allowed set')
            a = ('pending', uri)
        else:
            found.append(('unknown', tag.hex())); return
        if at[0] != len(payload): raise OtsError('an attestation payload has bytes after its value')
        found.append(a)

    def item(tag, msg, depth):
        if tag == 0x00:
            t = take(8); attestation(t, varbytes(OTS_PAYLOAD), msg); return
        op = OTS_OPS.get(tag)
        if op is None: raise OtsError(f'operation 0x{tag:02x} is unknown')
        if op in ('append', 'prepend'):
            arg = varbytes(OTS_MSG, 1); out = msg + arg if op == 'append' else arg + msg
        elif op == 'reverse': out = msg[::-1]
        elif op == 'hexlify': out = msg.hex().encode('ascii')
        else:
            try: out = hashlib.new(op, msg).digest()
            except ValueError: raise OtsError(f'this Python has no hash {op}') from None
        if len(out) > OTS_MSG: raise OtsError('an operation result is too long')
        walk(out, depth + 1)

    def walk(msg, depth):
        if depth > OTS_DEPTH: raise OtsError('the proof tree is too deep')
        tag = take(1)[0]
        while tag == 0xff:          # 0xff: one more branch follows after this one
            item(take(1)[0], msg, depth); tag = take(1)[0]
        item(tag, msg, depth)

    walk(digest, 0)
    if pos[0] != len(buf): raise OtsError(f'{len(buf) - pos[0]} byte(s) after the end of the proof')
    return digest, found


def ots_state(proof, sha):
    """(ok, state) of the bytes of a proof file against the SHA-256 of a file; no network."""
    try:
        digest, found = parse_ots(proof)
    except OtsError as e:
        return False, f'the proof cannot be parsed: {e}'
    except RecursionError:
        return False, 'the proof cannot be parsed: the proof tree is too deep'
    if digest != sha: return False, 'the proof file is not a proof of this file'
    blocks = sorted(a[1] for a in found if a[0] == 'bitcoin')
    if blocks: return True, f'Bitcoin block {blocks[0]} claimed (the block itself is checked with `ots verify`)'
    if any(a[0] == 'pending' for a in found): return True, 'waits for a block'
    return False, 'no attestation'


def ots_check(path):
    """(ok, state), with no network: the proof file is a proof of THIS file. Whether the block exists is for `ots verify`."""
    return ots_state(open(path + '.ots', 'rb').read(), hashlib.sha256(open(path, 'rb').read()).digest())


def verify(paths):
    bad = n = waits = 0; times, blocks = {}, {}
    for p in paths:
        stamps = sorted(glob.glob(glob.escape(p) + '.*.tsr')); times[os.path.basename(p)] = []; blocks[os.path.basename(p)] = None
        if not stamps: bad += 1; print(f'  FAIL  {os.path.basename(p)}: no stamp'); continue
        sha = hashlib.sha256(open(p, 'rb').read()).hexdigest(); orgs = set()
        for s in stamps:
            name = s[len(p) + 1:-4]; ok, when, alg = check(p, s); org = signer(s); n += 1
            if not ok: why = 'the stamp does not verify against this file'
            elif org is None: ok = False; why = 'the stamp does not name one signing organization'
            elif name not in PINS: ok = False; why = 'no organization is pinned to this name'
            elif org != PINS[name]: ok = False; why = f'"{org}" signed it, not "{PINS[name]}"'
            elif alg.lower() != 'sha256': ok = False; why = f'the stamp is over a {alg} hash, not SHA-256'
            elif stamp_time(when) is None: ok = False; why = 'the time of the stamp cannot be read'
            else: orgs.add(org); times[os.path.basename(p)].append(stamp_time(when)); why = f'signed by {org}'
            bad += not ok
            print('  %-4s %s  %s  %s  sha256 %s  %s' % ('ok' if ok else 'FAIL', os.path.basename(p), name, when, sha[:16], why))
        if len(orgs) < MIN_AUTHORITIES:
            bad += 1; print(f'  FAIL  {os.path.basename(p)}: verified stamps of {len(orgs)} organization(s); {MIN_AUTHORITIES} different ones sign each file')
        if not os.path.exists(p + '.ots'):
            bad += 1; print(f'  FAIL  {os.path.basename(p)}: no Bitcoin proof file (.ots)'); continue
        ok, state = ots_check(p); n += 1; bad += not ok
        m = re.match(r'Bitcoin block (\d+) claimed', state)
        if ok and m: blocks[os.path.basename(p)] = int(m.group(1))
        elif ok: waits += 1
        print('  %-4s %s  bitcoin  %s' % ('ok' if ok else 'FAIL', os.path.basename(p), state))
    pairs, problems = order_problems(times, blocks); bad += len(problems)
    for line in problems: print('  FAIL  order  ' + line)
    print(f'stamp: order: {pairs - len(problems)} of {pairs} result texts are stamped later than their pre-statements')
    if waits: print(f'stamp: {waits} Bitcoin proof(s) wait for a block: run `upgrade` some hours after the stamp')
    return bad, n


LIST = os.path.join(HERE, 'TEXTS.sha256')


def read_list():
    out = {}
    if os.path.exists(LIST):
        for line in open(LIST, encoding='utf-8'):
            if line.strip() and not line.startswith('#'): sha, name = line.split(); out[name] = sha
    return out


def list_problems(listed, texts, proofs):
    """listed: name -> SHA-256 in the list. texts: name -> SHA-256 of the texts in the folder. proofs: the names of the
    stamp and proof files in the folder. Returns one line per problem."""
    out = [f'{n}: in the list, not in the folder' for n in sorted(set(listed) - set(texts))]
    out += [f'{n}: in the folder, not in the list' for n in sorted(set(texts) - set(listed))]
    out += [f'{n}: the text is not the text of the list' for n in sorted(set(listed) & set(texts)) if listed[n] != texts[n]]
    for p in sorted(proofs):
        base = p[:-4] if p.endswith('.ots') else re.sub(r'\.[^.]+\.tsr$', '', p)
        if base not in texts: out.append(f'{p}: a stamp of a text that is not in the folder')
    return out


def add_to_list(paths):
    listed = read_list()
    with open(LIST, 'a', encoding='utf-8') as f:
        for p in paths:
            if os.path.dirname(p) == HERE and os.path.basename(p) not in listed:
                f.write(hashlib.sha256(open(p, 'rb').read()).hexdigest() + '  ' + os.path.basename(p) + '\n')


def selftest():
    """The proof parser on made-up proofs, and the rule of two organizations on made-up answers. No network, no file."""
    def vu(n):
        out = b''
        while True:
            b = n & 0x7f; n >>= 7
            out += bytes([b | (0x80 if n else 0)])
            if not n: return out

    def att(tag, payload): return b'\x00' + tag + vu(len(payload)) + payload
    sha = hashlib.sha256(b'a made-up file').digest(); head = OTS_MAGIC + b'\x01\x08' + sha
    pend = att(PENDING_TAG, vu(len(b'https://calendar.example')) + b'https://calendar.example')
    block = att(BLOCK_TAG, vu(880000))
    good_pending = head + b'\xf0' + vu(4) + b'\x01\x02\x03\x04' + b'\x08' + pend
    good_block = head + b'\xff' + b'\xf1' + vu(2) + b'ab' + b'\x08' + block + b'\x08' + pend      # two branches
    # an attestation tag inside the argument of an append, and no attestation where the format puts one
    hidden = head + b'\xf0' + vu(len(BLOCK_TAG) + 1) + BLOCK_TAG + b'\x00' + b'\x08' + att(b'\x11' * 8, b'')
    ok = {}
    ok['a proof that waits for a block passes'] = ots_state(good_pending, sha) == (True, 'waits for a block')
    ok['a proof with a block and a calendar branch names the block'] = ots_state(good_block, sha)[0] and 'block 880000 claimed' in ots_state(good_block, sha)[1]
    ok['refused: tag bytes inside an argument are not an attestation'] = ots_state(hidden, sha) == (False, 'no attestation') and BLOCK_TAG in hidden
    ok['refused: a byte after the end of the proof'] = not ots_state(good_block + b'\x00', sha)[0] and 'after the end' in ots_state(good_block + b'\x00', sha)[1]
    ok['refused: a proof of another file'] = ots_state(good_block, hashlib.sha256(b'another file').digest()) == (False, 'the proof file is not a proof of this file')
    ok['refused: a proof cut short'] = not ots_state(good_block[:-3], sha)[0]
    ok['refused: an unknown operation'] = not ots_state(head + b'\x55' + pend, sha)[0]
    ok['refused: a block tied to a value that is not 32 bytes'] = not ots_state(head + b'\xf0' + vu(1) + b'x' + block, sha)[0]
    ok['refused: a wrong header'] = not ots_state(b'\x01' + good_pending[1:], sha)[0]
    T = lambda s: datetime.datetime(2026, 1, 1, 0, 0, s)
    ok['a stamp time is read, with and without a fraction of a second'] = (stamp_time('Dec  6 11:11:52 2026 GMT') == datetime.datetime(2026, 12, 6, 11, 11, 52)
                                                                             == stamp_time('Dec 6 11:11:52.250 2026 GMT'))
    ok['refused: a time of another form'] = stamp_time('Dec  6 2026') is None and stamp_time('Foo  6 11:11:52 2026 GMT') is None and stamp_time('?') is None
    ok['a result stamped later than its pre-statement passes'] = order_problems({'a.md': [T(1), T(2)], 'a.result.md': [T(3), T(4)], 'a.note-1.md': [T(9)]}, {}) == (1, [])
    ok['refused: a result with a stamp that is not later'] = len(order_problems({'a.md': [T(1), T(3)], 'a.result.md': [T(3), T(4)]}, {})[1]) == 1
    ok['refused: a result with no pre-statement, or with no verified stamp'] = (len(order_problems({'a.result.md': [T(3)]}, {})[1]) == 1
                                                                                 and len(order_problems({'a.md': [T(1)], 'a.result.md': []}, {})[1]) == 1)
    ok['refused: a result in a lower Bitcoin block than its pre-statement'] = (len(order_problems({'a.md': [T(1)], 'a.result.md': [T(2)]}, {'a.md': 900, 'a.result.md': 899})[1]) == 1
                                                                                and order_problems({'a.md': [T(1)], 'a.result.md': [T(2)]}, {'a.md': 900, 'a.result.md': 900}) == (1, []))
    L = {'a.md': '1', 'a.result.md': '2'}
    ok['the list: a folder that holds the listed texts and their stamps passes'] = list_problems(L, dict(L), ['a.md.x.tsr', 'a.md.ots', 'a.result.md.y.tsr']) == []
    ok['refused: a listed text that is gone, and its stamps left behind'] = len(list_problems(L, {'a.md': '1'}, ['a.result.md.x.tsr', 'a.result.md.ots'])) == 3
    ok['refused: a text that is not in the list'] = len(list_problems(L, dict(L, **{'b.md': '3'}), [])) == 1
    ok['refused: a text that is not the text of the list'] = len(list_problems(L, {'a.md': '1', 'a.result.md': '9'}, [])) == 1
    ok['every service name has a pinned organization, and the pins differ'] = set(PINS) == set(SERVICES) and len(set(PINS.values())) == len(PINS) >= MIN_AUTHORITIES
    for k, v in ok.items(): print(f'  {"ok" if v else "FAIL":4s} {k}')
    print('stamp selftest: ' + ('PASS' if all(ok.values()) else 'FAIL'))
    return 0 if all(ok.values()) else 1


def main(a):
    if a in (['selftest'], ['--selftest']): return selftest()
    if len(a) >= 2 and a[0] == 'stamp':
        ps = [os.path.abspath(p) for p in a[1:]]
        bad = sum(stamp(p) + ots_stamp(p) for p in ps); b2, _ = verify(with_pre(ps)); bad += b2; add_to_list(ps)
    elif len(a) >= 1 and a[0] == 'upgrade':
        ps = [os.path.abspath(p) for p in a[1:]] or sorted(p[:-4] for p in glob.glob(os.path.join(HERE, '*.ots')))
        bad = sum(ots_upgrade(p) for p in ps); b2, _ = verify(with_pre(ps)); bad += b2
    elif a and a[0] == 'verify':
        paths = with_pre([os.path.abspath(p) for p in a[1:]]) or sorted(p for p in glob.glob(os.path.join(HERE, '*.md')) if os.path.basename(p) != 'README.md')
        bad, n = verify(paths); print(f'stamp: {n} stamps of {len(paths)} files checked')
        if len(a) == 1:
            texts = {os.path.basename(p): hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in paths}
            proofs = [os.path.basename(p) for p in glob.glob(os.path.join(HERE, '*.tsr')) + glob.glob(os.path.join(HERE, '*.ots'))]
            probs = list_problems(read_list(), texts, proofs); bad += len(probs)
            for line in probs: print('  FAIL  list  ' + line)
            print(f'stamp: list: {len(texts)} texts in the folder, {len(read_list())} in the list, {len(probs)} problem(s)')
    else:
        print(__doc__); return 2
    print('stamp: ' + ('all checks hold' if not bad else f'{bad} check(s) FAILED')); return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
