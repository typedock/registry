import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_catalog import build, encode, read


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ['plugins', 'themes', 'embeds']:
            shutil.copytree(ROOT/name, self.root/name)
        for name in ['releases.lock.json', 'revoked.json']:
            shutil.copy(ROOT/name, self.root/name)
        self.form = self.root/'plugins/form/2.0.1'
        self.dist = self.root/'dist'

    def test_repeatable(self):
        def files():
            build(self.root)
            return {p: p.read_bytes() for p in self.dist.rglob('*') if p.is_file()}
        self.assertEqual(files(), files())

    def test_zip_smoke(self):
        # Synthetic fixture independent of any production revocations.
        (self.root/'revoked.json').write_text('{"revoked":[]}')
        extracted = self.root/'test-install'
        for item in build(self.root)['items']:
            path = self.dist/item['download_url']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item['sha256'])
            self.assertEqual(path.stat().st_size, item['size_bytes'])
            slug = item['slug']
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                self.assertTrue(all(n.startswith(slug + '/') for n in z.namelist()))
                self.assertNotIn(slug+'/listing.json', z.namelist())
                if (slug, item['version']) in [('form', '2.0.1'), ('redirect', '2.0.0')]:
                    z.extractall(extracted)
        subprocess.run(['node', str(ROOT/'tests/smoke.cjs'), str(extracted)], check=True)

    def test_immutable(self):
        (self.form/'package/plugin.js').write_text('function boot() {}')
        with self.assertRaisesRegex(ValueError, 'modified'):
            build(self.root, extend=True)

    def test_deleted_release(self):
        shutil.rmtree(self.root/'plugins/form')
        with self.assertRaisesRegex(ValueError, 'Missing'):
            build(self.root, extend=True)

    def test_revoke_exact(self):
        copy = self.form.with_name('99.0.1')
        shutil.copytree(self.form, copy)
        manifest = copy/'package/plugin.json'
        manifest.write_text(encode(dict(read(manifest), version=copy.name)))
        with self.assertRaisesRegex(ValueError, 'extend-lock'):
            build(self.root)
        build(self.root, extend=True)
        rev = dict(type='plugin', slug='form', versions=['2.0.1'],
                   reason='test', revoked_at='2026-01-01T00:00:00Z')
        (self.root/'revoked.json').write_text(encode(dict(revoked=[rev])))
        catalog = build(self.root)
        urls = [r['download_url'] for r in catalog['items']]
        self.assertIn('packages/plugins/form/99.0.1.zip', urls)
        self.assertNotIn('packages/plugins/form/2.0.1.zip', urls)
        self.assertFalse((self.dist/'packages/plugins/form/2.0.1.zip').exists())
        self.assertEqual(catalog['revoked'], [rev])

    def test_symlink(self):
        (self.form/'package/link').symlink_to('plugin.json')
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            build(self.root)

    def test_missing_disclosures(self):
        listing = self.form/'listing.json'
        listing.write_text(encode(dict(read(listing), disclosures={})))
        with self.assertRaisesRegex(ValueError, 'disclosure'):
            build(self.root)

    def test_theme_distribution(self):
        from catalog_v2 import generate
        from datetime import datetime, timezone
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        rev = self.root/'revoked.json'
        rev.write_text('{"revoked":[]}')
        preview = build(self.root)
        v1 = read(self.dist/'catalog.json')
        self.assertTrue(all(i['type'] == 'plugin' for i in v1['items']))
        catalog = generate(preview, 1, now)
        kinari = next(t for t in catalog['themes'] if t['slug'] == 'kinari')
        rel = next(r for r in kinari['releases'] if r['version'] == '1.1.0')
        self.assertEqual(rel['download_path'], 'packages/themes/kinari/1.1.0.zip')
        self.assertIn('fonts.gstatic.com', str(rel['disclosures']))
        path = self.dist/rel['download_path']
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), rel['sha256'])
        rev.write_text(encode(dict(revoked=[dict(type='theme', slug='kinari',
            versions=['1.1.0'], reason='test', revoked_at='2026-12-31T00:00:00Z')])))
        after = generate(build(self.root), 2, now)
        self.assertFalse(path.exists())
        self.assertEqual(catalog['plugins'], after['plugins'])
        self.assertEqual(read(self.dist/'catalog.json'), v1)
        item = next(t for t in after['themes'] if t['slug'] == 'kinari')
        self.assertIn('1.1.0', item['revoked'])

    def test_theme_identity_and_lock(self):
        release = self.root/'themes/kinari/1.1.0'
        manifest = release/'package/theme.json'
        manifest.write_text(encode(dict(read(manifest), version='2.0.0')))
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            build(self.root, extend=True)
        shutil.copy(ROOT/'themes/kinari/1.1.0/package/theme.json', manifest)
        (release/'package/layouts/base.html').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'modified'):
            build(self.root, extend=True)
