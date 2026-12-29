# TypeDock Registry v1

## Identity and ownership

The unit of distribution is a plugin release identified by `plugin/<slug>@<version>`. Registry v1 accepts official Goja plugins only. The manifest slug stays identical to the runtime slug so that existing settings, routes, events and KV namespaces survive migration. Slugs match `^[a-z0-9][a-z0-9_-]{0,63}$`. Versions are exact non-negative major.minor.patch triples without leading zeros. Range solving and dependencies are out of scope.

Each version lives in `plugins/<slug>/<version>/`. Store the English README and bilingual or single-language listing next to the package. Keep the original plugin.json and plugin.js in package/ along with LICENSE and NOTICE. Only package/ enters the ZIP. Reserved theme and embed schemas are drafts. They do not enable those kinds.

The two initial releases are snapshots of upstream v0.8.1. Upstream remains the bundled source until a separate distribution change. Do not remove existing bundles or change their slug. Coordinate new upstream releases to avoid divergent copies.

## Output contract

Builds produce UTF-8 JSON at `dist/catalog.json`. The root has integer schema_version 1, an items array and a revoked array. Each available version has one item. Ordering implies no priority. Each item carries its [listing](schemas/listing.schema.json), version, sha256 (lowercase hex), size_bytes (ZIP byte length) and download_url. Resolve download_url relative to catalog.json. Example path: `packages/plugins/form/2.0.1.zip`. Compatibility min_typedock_version is the supported baseline, not a claim that older versions fail. The literal domain marker operator-configured denotes a destination chosen by a site administrator.

ZIP entries are sorted by source path, relative to a single slug directory, with forward slashes, a fixed 1980-01-01 timestamp, Unix regular file permissions 0644 and ZIP_STORED. This avoids output drift across compression libraries. Source files and archive each have a 20 MiB aggregate limit. Preserve LF line endings. Exclude links, hidden files, and paths outside the package. Implementations must validate manifests and paths independently of the registry before installing.

Each `releases.lock.json` entry maps an exact plugin identity to its ZIP SHA-256. Existing hashes must never change or disappear. Preserve previous source directories to regenerate older ZIPs. The lock covers package bytes only. Correcting a listing does not require repacking. For a changed runtime or notice, add a new version. Pull request CI compares the lock to the base branch. Require review of lock additions and protect the default branch before accepting outside contributions.

## Withdrawal and trust

Append records to the revoked array in revoked.json. For example:

```json
{"type":"plugin","slug":"form","versions":["2.0.1"],"reason":"Example only","revoked_at":"2026-01-01T00:00:00Z"}
```

List existing versions explicitly. Each version may occur once. A rebuild excludes only matching ZIPs and catalog items, retains their hashes and sources, and carries the advisory in the catalog. Consumers must check revocations first. This cannot remove existing installations, cached downloads or historical Git objects.

A hash from an unsigned catalog alone cannot authenticate a publisher. Preview builds are for review and manual testing. Before automatic network installation, define signed catalog verification, trusted keys, freshness, revocation refresh and failure handling. No public publishing, third-party review pipeline, runtime kill switch or package manager is part of v1.

## V2 integration preview

The preview builds the same immutable ZIPs under v2/packages/ and groups releases by slug in v2/catalog.json. The UTF-8 JSON uses schema_version 2, registry_id typedock-official, signature_subject catalog.json, positive generation, UTC issued_at and expires_at seven days apart. Each plugin has localized translations, metadata from the numerically latest available version and per-release compatibility, disclosure, size, SHA-256 and download_path. Revoked versions are omitted from downloads and retained as plugin-level advisories, including after complete withdrawal.

The reference consumer is [TypeDock 6586d3b](https://github.com/typedock/typedock/tree/6586d3b5aa49634912db30057643ce0593366932/internal/registry). Its default endpoint is https://registry.typedock.com/v2. It verifies catalog.json.sig over the exact catalog bytes using typedock-registry-catalog-v2. The CI run ID is only a preview generation. Never publish the preview as a production catalog.

Before production, provision a dedicated registry key and embed only its public key in TypeDock. Serialize publication, allocate a fresh increasing generation for every distinct signed catalog including retries, sign with the pinned tdsign tool, publish a consistent set of files, and verify from outside. Schedule refresh before expiry and monitor failures. No publishing is enabled by this change.
