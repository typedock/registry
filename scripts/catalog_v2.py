"""Create the client-facing v2 tree alongside the v1 preview."""
import argparse
import shutil
from datetime import datetime, timedelta, timezone

from build_catalog import ROOT, build, encode


def disclosures(item):
    data = item['disclosures']
    required = []
    for flag, label in [('requires_account', 'Account required'),
                        ('paid_service_required', 'Paid service required'),
                        ('uses_external_iframe', 'External admin iframe')]:
        if data.get(flag):
            required.append(label)
    requests = [f"{s['name']} ({', '.join(s['domains'])}): {s['purpose']}"
                for s in data.get('external_services', [])]
    return dict(external_requests=requests, required_services=required,
                personal_data='Processes personal data' if data['collects_pii'] else '')


def generate(preview, generation, issued):
    if generation < 1 or issued.tzinfo is None:
        raise ValueError('Expected positive generation and timezone-aware timestamp')
    issued = issued.astimezone(timezone.utc).replace(microsecond=0)
    groups = {'plugin': {}, 'theme': {}}
    items = sorted(preview['items'], key=lambda item: (
        item['slug'], tuple(map(int, item['version'].split('.')))))
    for item in items:
        slug = item['slug']
        entry = groups[item.get('type', 'plugin')].setdefault(slug, dict(slug=slug, releases=[], revoked={}))
        translations = {lang: dict(name=tr['display_name'], summary=tr['tagline'])
                        for lang, tr in item['i18n'].items()}
        entry.update(default_locale=item['default_locale'], translations=translations,
                     author=item['author']['name'], tags=item.get('tags', []),
                     homepage=item.get('links', {}).get('homepage', ''))
        entry['releases'].append(dict(version=item['version'], sha256=item['sha256'],
                                      size=item['size_bytes'], download_path=item['download_url'],
                                      disclosures=disclosures(item), **item['compatibility']))
    for record in preview['revoked']:
        slug = record['slug']
        # Keep a tombstone even when the last downloadable release is withdrawn.
        entry = groups[record.get('type', 'plugin')].setdefault(slug, dict(slug=slug, releases=[], revoked={},
                                   translations={'en': dict(name=slug, summary='Withdrawn')}))
        for version in record['versions']:
            entry['revoked'][version] = dict(reason=record['reason'], revoked_at=record['revoked_at'])
    return dict(schema_version=2, registry_id='typedock-official', generation=generation,
                signature_subject='catalog.json', issued_at=issued.strftime('%Y-%m-%dT%H:%M:%SZ'),
                expires_at=(issued + timedelta(days=7)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                plugins=[groups['plugin'][k] for k in sorted(groups['plugin'])],
                themes=[groups['theme'][k] for k in sorted(groups['theme'])])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generation', type=int, required=True)
    args = parser.parse_args()
    catalog = generate(build(), args.generation, datetime.now(timezone.utc))
    dist = ROOT / 'dist'
    shutil.copytree(dist / 'packages', dist / 'v2/packages')
    (dist / 'v2/catalog.json').write_text(encode(catalog), encoding='utf-8')
