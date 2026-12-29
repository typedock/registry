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
