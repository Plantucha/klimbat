#!/usr/bin/env python3
# fetch_weights.py
# Copyright 2026 Michal Planicka
# SPDX-License-Identifier: Apache-2.0
"""Download the weight files of one kind of signal from the release page, and check them.

    python reproducibility/fetch_weights.py --kind strap                # 4 MB, the smallest archive
    python reproducibility/fetch_weights.py --kind eeg --dest weights   # one archive, into the folder weights/
    python reproducibility/fetch_weights.py --kind all --tag v0.4.5     # the four archives of one named release
    python reproducibility/fetch_weights.py --selftest                  # a made-up release in a temporary folder

What it does, step by step:
  1. Downloads SHA256SUMS and MANIFEST.json, and checks MANIFEST.json against SHA256SUMS.
  2. Downloads the archive of each kind you asked for, and checks it against SHA256SUMS.
     An archive that is in the folder already, with the right checksum, is not downloaded again.
  3. Unpacks the archive beside MANIFEST.json. A member that would land outside the folder stops the run.
  4. Checks the size and the SHA-256 of each unpacked file against MANIFEST.json.

The archives: eeg 808 MB, heart 419 MB, oximeter 274 MB, strap 4 MB. Python 3 only; no other package.
The folder it fills is the one that `reproducibility/reproduce.py --weights DIR` reads."""
import argparse
import hashlib
import json
import os
import sys
import tarfile
import tempfile
import urllib.request

KINDS = ('eeg', 'heart', 'oximeter', 'strap')
RELEASES = 'https://github.com/Plantucha/klimbat/releases/'


def archive_name(kind):
    return 'klimbat-weights-%s.tar' % kind


def sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def download(url, path):
    """Stream url to path through a .part file. Returns the SHA-256 of what arrived."""
    h = hashlib.sha256()
    with urllib.request.urlopen(url) as src, open(path + '.part', 'wb') as dst:
        for block in iter(lambda: src.read(1 << 20), b''):
            h.update(block)
            dst.write(block)
    os.replace(path + '.part', path)
    return h.hexdigest()


def read_sums(path):
    sums = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            parts = line.split()
            if len(parts) == 2:
                sums[parts[1].lstrip('*')] = parts[0]
    return sums


def unpack(archive, dest):
    """Unpack archive into dest. Returns the list of the files it wrote, or None when a member is refused."""
    root = os.path.realpath(dest)
    written = []
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        for m in members:
            target = os.path.realpath(os.path.join(root, m.name))
            inside = target == root or target.startswith(root + os.sep)
            if not inside or not (m.isfile() or m.isdir()):
                print('   refused: member %r of %s is not a plain file inside the folder' % (m.name, os.path.basename(archive)))
                return None
        for m in members:
            if hasattr(tarfile, 'data_filter'):
                tar.extract(m, root, filter='data')
            else:
                tar.extract(m, root)
            if m.isfile():
                written.append(m.name.replace(os.sep, '/').lstrip('./'))
    return written


def fetch(base, dest, kinds):
    """Returns 0 when every file is the released one, 1 otherwise."""
    os.makedirs(dest, exist_ok=True)
    print('1. SHA256SUMS and MANIFEST.json from', base)
    sums_path = os.path.join(dest, 'SHA256SUMS')
    manifest_path = os.path.join(dest, 'MANIFEST.json')
    download(base + 'SHA256SUMS', sums_path)
    sums = read_sums(sums_path)
    got = download(base + 'MANIFEST.json', manifest_path)
    if sums.get('MANIFEST.json') != got:
        print('   MANIFEST.json is DIFFERENT from its line in SHA256SUMS. Stopped.')
        return 1
    with open(manifest_path, encoding='utf-8') as f:
        manifest = json.load(f)
    listed = {e['file']: e for e in manifest['files'] + manifest['configs']}
    print('   ok: the manifest lists %d weight files and %d configuration files' % (len(manifest['files']), len(manifest['configs'])))

    bad = 0
    for kind in kinds:
        name = archive_name(kind)
        path = os.path.join(dest, name)
        print('2. %s' % name)
        if name not in sums:
            print('   SHA256SUMS has no line for it. Stopped.')
            return 1
        if os.path.exists(path) and sha_file(path) == sums[name]:
            print('   in the folder already, checksum ok')
        else:
            print('   downloading (%s)' % (base + name))
            if download(base + name, path) != sums[name]:
                print('   the archive is DIFFERENT from its line in SHA256SUMS. Not unpacked.')
                bad += 1
                continue
            print('   checksum ok')
        print('3. unpack')
        written = unpack(path, dest)
        if written is None:
            bad += 1
            continue
        print('4. check %d files against MANIFEST.json' % len(written))
        wrong = 0
        for rel in written:
            entry = listed.get(rel)
            full = os.path.join(dest, rel)
            if entry is None:
                print('   not in the manifest: %s' % rel)
                wrong += 1
            elif os.path.getsize(full) != entry['bytes'] or sha_file(full) != entry['sha256']:
                print('   DIFFERENT from the manifest: %s' % rel)
                wrong += 1
        print('   %d of %d files are the released ones' % (len(written) - wrong, len(written)))
        bad += wrong
    if bad:
        print('%d difference(s). Do not use this folder.' % bad)
        return 1
    print('done: %s holds the checked weights of: %s' % (dest, ', '.join(kinds)))
    return 0


def selftest():
    """A made-up release in a temporary folder: a good fetch, a changed archive, and an archive that climbs out."""
    ok = {}
    with tempfile.TemporaryDirectory() as tmp:
        rel = os.path.join(tmp, 'release')
        src = os.path.join(tmp, 'src')
        os.makedirs(os.path.join(src, 'strap', 'net'))
        os.makedirs(rel)
        payload = {'strap/net/s1-f0.safetensors': b'made-up weights ' * 64, 'strap/net/config.json': b'{"made": "up"}'}
        for name, data in payload.items():
            with open(os.path.join(src, name), 'wb') as f:
                f.write(data)

        def entry(name):
            return {'file': name, 'sha256': hashlib.sha256(payload[name]).hexdigest(), 'bytes': len(payload[name])}

        def release(extra_member=None):
            with tarfile.open(os.path.join(rel, archive_name('strap')), 'w') as tar:
                tar.add(os.path.join(src, 'strap'), arcname='strap')
                if extra_member:
                    tar.add(os.path.join(src, 'strap', 'net', 'config.json'), arcname=extra_member)
            with open(os.path.join(rel, 'MANIFEST.json'), 'w', encoding='utf-8') as f:
                json.dump({'format': 'klimbat-manifest-1', 'files': [entry('strap/net/s1-f0.safetensors')],
                           'configs': [entry('strap/net/config.json')]}, f)
            with open(os.path.join(rel, 'SHA256SUMS'), 'w', encoding='utf-8') as f:
                for name in (archive_name('strap'), 'MANIFEST.json'):
                    f.write('%s  %s\n' % (sha_file(os.path.join(rel, name)), name))

        base = 'file://' + urllib.request.pathname2url(rel) + '/'
        quiet = open(os.devnull, 'w')
        shown, sys.stdout = sys.stdout, quiet
        try:
            release()
            ok['a good release is accepted'] = fetch(base, os.path.join(tmp, 'a'), ['strap']) == 0
            ok['a second run does not download again'] = fetch(base, os.path.join(tmp, 'a'), ['strap']) == 0
            ok['an absent kind is refused'] = fetch(base, os.path.join(tmp, 'a'), ['eeg']) == 1
            with open(os.path.join(rel, archive_name('strap')), 'ab') as f:
                f.write(b'\0' * 512)
            ok['a changed archive is refused'] = fetch(base, os.path.join(tmp, 'b'), ['strap']) == 1
            ok['a changed archive is not unpacked'] = not os.path.exists(os.path.join(tmp, 'b', 'strap'))
            release(extra_member='../outside.json')
            ok['a member that climbs out is refused'] = fetch(base, os.path.join(tmp, 'c', 'd'), ['strap']) == 1
            ok['nothing was written outside'] = not os.path.exists(os.path.join(tmp, 'c', 'outside.json'))
            with open(os.path.join(src, 'strap', 'net', 'config.json'), 'wb') as f:
                f.write(b'{"made": "otherwise"}')
            release()
            ok['a file that differs from the manifest is found'] = fetch(base, os.path.join(tmp, 'e'), ['strap']) == 1
        finally:
            sys.stdout = shown
            quiet.close()
    for name, passed in ok.items():
        print('   %-48s %s' % (name, 'ok' if passed else 'FAILED'))
    print('fetch_weights selftest: ' + ('PASS' if all(ok.values()) else 'FAIL'))
    return 0 if all(ok.values()) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--kind', choices=KINDS + ('all',), help='which archive: one kind of signal, or all four')
    ap.add_argument('--dest', default='weights', help='the folder to fill (default: weights)')
    ap.add_argument('--tag', help='a named release, for example v0.4.5 (default: the latest release)')
    ap.add_argument('--base', help='another address that holds the six release files (a mirror, or a local copy)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.kind:
        ap.error('--kind is needed')
    base = a.base or (RELEASES + ('download/%s/' % a.tag if a.tag else 'latest/download/'))
    if not base.endswith('/'):
        base += '/'
    return fetch(base, a.dest, list(KINDS) if a.kind == 'all' else [a.kind])


if __name__ == '__main__':
    sys.exit(main())
