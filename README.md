# TypeDock Registry

Official plugins and themes for [TypeDock](https://github.com/typedock/typedock). Registry v1 is an offline build and verification workflow. The first two packages preserve the original plugin identifiers, versions, and runtime files from [v0.8.1](https://github.com/typedock/typedock/tree/bc6ec46e53e0453a94f988d440e5896123c490e2). Existing TypeDock distributions still include their bundled copies.

| Plugin | Version | Storage and integration |
| --- | --- | --- |
| [Form Block](plugins/form/2.0.1/README.md) | 2.0.1 | Writable KV, personal data, optional email and webhooks |
| [URL Redirects](plugins/redirect/2.0.0/README.md) | 2.0.0 | Writable KV for rules and hit counts |

## Themes

[Kinari 1.1.0](themes/kinari/1.1.0/README.md) is a magazine theme in English and Japanese. After publication, find it under `themes` in the [signed v2 catalog](https://registry.typedock.com/v2/catalog.json). Verify the catalog signature and release digest before uploading the ZIP through the theme manager. The 0.9.0 plugin catalog UI does not install themes.

## Build locally

Use Python 3.12 and Node.js 22 for the smoke tests. Run from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/validate_pr.py --all
python scripts/build_catalog.py
python -m unittest discover -s tests -v
```

The build replaces the generated `dist/` directory. Open `dist/catalog.json` and choose an exact version. For a manual install, use the corresponding ZIP under `dist/packages/plugins/`. If the plugin is already bundled, use a disposable test site without that copy to test a fresh install. Keep the same slug when updating an existing installation.

The Registry check builds preview artifacts only. The tests exercise the packaged JavaScript in Node with a mock TypeDock context. They do not verify a live Goja installation, external delivery, or a production site. The separate Signed registry workflow handles v2 distribution.

See the [v1 specification](SPEC.md), [maintainer guide](GUIDELINES.md), and [release hashes](releases.lock.json).

## Registry v2 integration preview

Run `python scripts/catalog_v2.py --generation 1` to rebuild the preview. The v1 output remains at dist/catalog.json. The v2 client uses dist/v2/catalog.json and paths relative to that file. See [the v2 preview contract](SPEC.md#v2-integration-preview).

CI tests the TypeDock client from the merge of typedock/typedock#52. It generates a disposable key in memory, serves the detached signature on a local TLS server, downloads the packages, searches the catalog in Japanese, and installs the [Last Updated block](plugins/last-updated/1.0.0/README.md) on an empty SQLite site. It checks disabled-by-default installation, explicit activation and Goja rendering. CI preview artifacts contain no private key or production signature.

## Production distribution

See [signed delivery](SPEC.md#signed-delivery) for the release environment, Pages prerequisites and first-deployment checks. The production workflow signs only on main. It never publishes preview artifacts.
