# Contributing

Start with [Build](docs/BUILD.md) and [Architecture](docs/ARCHITECTURE.md). Describe the user-visible behavior and a minimal reproducer using generated audio. Test on an independent writable workspace. Include OS, GPU, driver, Python and media tool versions and specify which profiles you ran.

Run scripts/test.ps1 after setup and build. For shader or control changes also run tests/integration/parameters.py after generating examples. For playlist changes test short tracks, gaps, seeking and resume. Keep the 448-byte packet layout, schema versions and defaults compatible. Regenerate schemas after registry changes.

Keep local media, logs, paths, downloads, generated textures, builds and credentials out of contributions. Use only work you can contribute under the applicable project terms. Document any new dependency and its notices. Never add personal artwork to a bug reproduction. See [Security](SECURITY.md) for sensitive issues.
