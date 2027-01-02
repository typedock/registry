"""Build all pinned releases, excluding individually revoked versions."""
import argparse
import hashlib
import io
import json
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from validate_pr import ROOT, LIMIT, read, releases


def encode(obj):
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + '\n'


def archive(path):
    buf = io.BytesIO()
    package = path / 'package'
    with zipfile.ZipFile(buf, 'w') as z:
        for f in sorted(package.rglob('*')):
            if f.is_file():
                info = zipfile.ZipInfo(path.parent.name + '/' + f.relative_to(package).as_posix())
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, f.read_bytes())
    if buf.tell() > LIMIT:
        raise ValueError('ZIP too large')
    return buf.getvalue()


def revoked_keys(records, keys):
    blocked = set()
    for r in records:
        if r['type'] not in ('plugin', 'theme') or not isinstance(r['versions'], list) or not r['versions']:
            raise ValueError('Expected exact package versions')
        if not r['reason'].strip() or not r['revoked_at'].endswith('Z'):
            raise ValueError('Missing reason or UTC date')
        datetime.fromisoformat(r['revoked_at'].replace('Z', '+00:00'))
        for v in r['versions']:
            key = f"{r['type']}/{r['slug']}@{v}"
            if key not in keys or key in blocked:
                raise ValueError(f'Unknown or duplicate revocation {key}')
            blocked.add(key)
    return blocked


def build(root=ROOT, extend=False):
    lock = root / 'releases.lock.json'
    pinned = read(lock) if lock.exists() else {}
    revoked = read(root / 'revoked.json')['revoked']
    hashes, entries = {}, {}
    dest = root / 'dist'
    if dest.is_symlink():
        raise ValueError('Invalid dist path')
    with tempfile.TemporaryDirectory(dir=root) as temp:
        out = Path(temp)
        for directory, listing in releases(root):
            slug, version = listing['slug'], directory.name
            kind = listing['type']
            key = f'{kind}/{slug}@{version}'
            data = archive(directory)
            sha = hashlib.sha256(data).hexdigest()
            hashes[key] = sha
            url = f'packages/{kind}s/{slug}/{version}.zip'
            target = out / url
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            entries[key] = dict(listing, version=version, sha256=sha,
                                size_bytes=len(data), download_url=url)
        if not hashes or not pinned.items() <= hashes.items():
            raise ValueError('Missing or modified pinned release')
        if not extend and hashes != pinned:
            raise ValueError('Review new versions and run with --extend-lock')
        blocked = revoked_keys(revoked, hashes)
        for key in blocked:
            (out / entries.pop(key)['download_url']).unlink()
        catalog = dict(schema_version=1, items=list(entries.values()), revoked=revoked)
        # Keep the original offline v1 catalog plugin-only.
        v1 = dict(schema_version=1, items=[i for i in catalog['items'] if i['type'] == 'plugin'],
                  revoked=[r for r in revoked if r['type'] == 'plugin'])
        (out / 'catalog.json').write_text(encode(v1), encoding='utf-8')
        if extend:
            lock.write_text(encode(hashes), encoding='utf-8')
        if dest.exists():
            shutil.rmtree(dest)
        out.rename(dest)
    return catalog


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--extend-lock', action='store_true')
    args = parser.parse_args()
    print('Available releases:', len(build(extend=args.extend_lock)['items']))
