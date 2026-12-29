import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalog_v2 import generate


class CatalogV2Tests(unittest.TestCase):
    def test_releases(self):
        def item(version):
            return dict(slug='demo', version=version, default_locale='en', author=dict(name='TypeDock'),
                        sha256='a'*64, size_bytes=1, download_url='packages/plugins/demo/'+version+'.zip',
                        i18n={'en': dict(display_name=version, tagline='Demo release')},
                        disclosures=dict(collects_pii=True, external_services=[]), compatibility={})
        rev = dict(slug='withdrawn', reason='withdrawal', versions=['1.0.0'], revoked_at='2026-01-01T00:00:00Z')
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        src = dict(items=[item('1.10.0'), item('1.2.0')], revoked=[rev])
        out = generate(src, 42, now)
        self.assertEqual(out['expires_at'], '2026-01-08T00:00:00Z')
        self.assertEqual(out['generation'], 42)
        plugin, withdrawn = out['plugins']
        self.assertEqual(plugin['translations']['en']['name'], '1.10.0')
        self.assertEqual([r['version'] for r in plugin['releases']], ['1.2.0','1.10.0'])
        self.assertTrue(plugin['releases'][0]['disclosures']['personal_data'])
        self.assertEqual(withdrawn['releases'], [])
        self.assertEqual(withdrawn['revoked']['1.0.0']['reason'], 'withdrawal')
        with self.assertRaises(ValueError):
            generate(src, 0, now)
