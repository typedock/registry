"""Official registry: validate one immutable package release or all releases."""
import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}')
LIMIT = 20 * 1024 * 1024


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate(directory):
    slug, version = directory.parts[-2:]
    if not VERSION.fullmatch(version) or not re.fullmatch('[a-z0-9][a-z0-9_-]{0,63}', slug):
        raise ValueError(f'Invalid release path {directory}')
    package = directory / 'package'
    if any(p.is_symlink() for p in (directory.parent, directory, *directory.rglob('*'))):
        raise ValueError('Symlink in release')
    listing = read(directory / 'listing.json')
    kind = {'plugins': 'plugin', 'themes': 'theme'}[directory.parts[-3]]
    manifest = read(package / (kind + '.json'))
    for key, obj in [('listing', listing), (kind, manifest)]:
        Draft202012Validator(read(ROOT / 'schemas' / (key + '.schema.json'))).validate(obj)
    if listing['slug'] != slug or listing['type'] != kind or manifest['version'] != version:
        raise ValueError(f'{directory}: package identity mismatch')
    if listing['default_locale'] not in listing['i18n']:
        raise ValueError('Missing default locale')
    if kind == 'plugin':
        if manifest['slug'] != slug or manifest.get('entry', 'plugin.js') != 'plugin.js':
            raise ValueError('Invalid plugin slug or entry')
        entry = package / 'plugin.js'
    else:
        entry = package / 'layouts/base.html'
    for p in [directory / 'README.md', package / 'LICENSE', package / 'NOTICE', entry]:
        if not p.is_file() or not p.stat().st_size:
            raise ValueError(f'Missing or empty {p}')
    for p in package.rglob('*'):
        if not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*', p.name):
            raise ValueError(f'Unsupported path {p}')
    if sum(p.stat().st_size for p in package.rglob('*') if p.is_file()) > LIMIT:
        raise ValueError('Package too large')
    if kind == 'theme':
        return listing
    src = entry.read_text(encoding='utf-8')
    if re.search(r'\bctx\.(http|enqueueWebhook|sendMail)\s*\(', src):
        if not listing.get('disclosures', {}).get('external_services'):
            raise ValueError('Missing external service disclosure')
    return listing


def releases(root):
    if any(p.name != '.gitkeep' for p in (root / 'embeds').glob('*')):
        raise ValueError('embeds not enabled')
    for group in ('plugins', 'themes'):
        base = root / group
        if base.is_symlink():
            raise ValueError(f'Linked {group} root')
        for slug in sorted(base.iterdir()):
            if slug.name == '.gitkeep':
                continue
            if slug.is_symlink() or not slug.is_dir() or not any(slug.iterdir()):
                raise ValueError(f'Invalid package directory {slug}')
            for path in sorted(slug.iterdir()):
                yield path, validate(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--all', action='store_true')
    group.add_argument('--item', type=Path, help='plugins/form/2.0.1')
    args = parser.parse_args()
    if args.item:
        if len(args.item.parts) != 3 or args.item.parts[0] not in ('plugins', 'themes'):
            parser.error('Expected (plugins|themes)/<slug>/<version>')
        validate(ROOT / args.item)
    else:
        print(f'Validated {len(list(releases(ROOT)))} releases')
