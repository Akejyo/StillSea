# StillSea contributor guide

Read [Architecture](docs/ARCHITECTURE.md), [Build](docs/BUILD.md), [Art direction](docs/ART_DIRECTION.md) and [Contributing](CONTRIBUTING.md). Work from a trusted writable checkout. Use the editable install, UTF-8, pathlib and subprocess argument arrays. Keep Python in src/stillsea, D3D11 in native, HLSL in shaders and reviewed data in presets, scenes, schemas and assets/manifests.

Use a separate STILLSEA_WORKSPACE per writer. Run scripts/setup.ps1, scripts/build.ps1, doctor, examples/generate.py and scripts/test.ps1. Run tests/integration/parameters.py for shader changes. Never adjust reference data to hide differences. Preserve unversioned, v1 and v2 behavior, absolute time, packet layout and visual defaults.

Keep Standard deterministic and offline. Rendering must not download assets. Verify pins and origins before changing them. Keep generated media, logs, local paths, caches, credentials and builds out of source. Follow [media terms](MEDIA_LICENSE.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

For creative work read [Studio](docs/STUDIO.md) and [the project skill](.agents/skills/stillsea/SKILL.md). Keep a single skill source. Test discovery and requests from an independent working directory. A preview request does not authorize final output. Publishing requires the owner’s explicit authorization.
