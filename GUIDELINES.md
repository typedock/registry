# Maintaining official packages

1. Review one upstream change at a time. Copy a release into a new version directory. Update the manifest version, retain the slug, and preserve license and attribution files. Link to the upstream commit in the README.
2. Update listing.json. Identify external services, recipients, personal data, required accounts, fees and any admin frames. Include at least one of en and ja. Declare the lowest TypeDock version supported by the maintainer. Existing official names such as form are grandfathered.
3. Validate the release with `python scripts/validate_pr.py --item plugins/form/2.0.1` using the new path. Review all JavaScript, including data access, KV mutations and outbound calls. Automated checks provide limited signals and cannot replace this review.
4. Run `python scripts/build_catalog.py --extend-lock` and inspect the new hashes. Never regenerate or edit an old pin. Run the normal build and tests in the README. Compare two clean builds, inspect the ZIP and install it on a disposable TypeDock site before publishing. Check updates against the previous version and existing data.
5. Submit source, listing, documentation and lock in the same change. Exclude dist/. For an urgent withdrawal, follow the [exact version procedure](SPEC.md#withdrawal-and-trust), rebuild and check unaffected downloads. Handle downstream notices separately.

Community submissions, translations by AI, external PR labeling and automatic deployment are deferred. Do not run unreviewed contributions with credentials.

For official themes use `python scripts/validate_pr.py --item themes/kinari/1.1.0` with the release path. Check the default theme dependencies, template syntax and external requests from HTML, CSS and browser scripts. Use the same lock, repeatability and withdrawal procedure with type theme. Test installation and replacement through the theme loader.
