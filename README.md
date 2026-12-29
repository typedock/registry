# TypeDock Registry

Official plugins for [TypeDock](https://github.com/typedock/typedock). Registry v1 is an offline build and verification workflow. The first two packages preserve the original plugin identifiers, versions, and runtime files from [v0.8.1](https://github.com/typedock/typedock/tree/bc6ec46e53e0453a94f988d440e5896123c490e2). Existing TypeDock distributions still include their bundled copies.

| Plugin | Version | Storage and integration |
| --- | --- | --- |
| [Form Block](plugins/form/2.0.1/README.md) | 2.0.1 | Writable KV, personal data, optional email and webhooks |
| [URL Redirects](plugins/redirect/2.0.0/README.md) | 2.0.0 | Writable KV for rules and hit counts |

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

CI builds preview artifacts only. The tests exercise the packaged JavaScript in Node with a mock TypeDock context. They do not verify a live Goja installation, external delivery, or a production site. There is no public update feed or automatic install in this phase.

See the [v1 specification](SPEC.md), [maintainer guide](GUIDELINES.md), and [release hashes](releases.lock.json).
