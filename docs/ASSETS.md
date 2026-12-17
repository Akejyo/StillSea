# Texture packs and reconstruction

## First run

Standard is seeded, local, automatic and the default, including when assets is absent. Use [the quick start](../README.md). No texture network activity occurs in prepare, validate, inspect, frame, preview, render, resume, doctor, build or unit tests.

## Optional high quality

Review the [sources](ASTRONOMICAL_SOURCES.md) and [rights notes](ASSET_LICENSE_AUDIT.md). Run from the checkout after setup. For an external working directory use the absolute venv interpreter and project filename. Select one workspace with STILLSEA_WORKSPACE or pass --workspace after each subcommand and to the example generator. Use an empty writable workspace for a clean run.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py examples\generate.py
& $py -m stillsea assets list --json
& $py -m stillsea assets install astronomical
& $py -m stillsea assets verify --pack astronomical
$p = "workspace\input\astronomical\project.json"
& $py -m stillsea frame --project $p --time 12 --profile final --output workspace\output\Moon.png
& $py -m stillsea preview --project $p --duration 15
~~~

Set the following top-level object in a v2 project to opt in. The same object is recognized by the legacy loader.

~~~json
{"assets":{"pack":"astronomical","version":"1"}}
~~~

The default version is the string "1". Explicit standard selects the offline base. Existing custom textures retain their meanings and may override either Standard input. An explicit astronomical selection conflicts with custom textures. A missing, altered or stale requested pack stops rendering with repair instructions. Nothing downloads as a result of project JSON.

## Manual installation

Download the three selected files linked in the [inventory](ASTRONOMICAL_SOURCES.md) with their original names into a separate directory. The following commands copy validated bytes into the workspace without changing the import originals.

~~~powershell
& $py -m stillsea assets import --pack astronomical --from ".\official"
& $py -m stillsea assets build --pack astronomical
& $py -m stillsea assets status astronomical --json
& $py -m stillsea assets verify astronomical --json
& $py -m stillsea assets inspect astronomical --json
~~~

For explicit online input acquisition only use assets fetch astronomical. install performs fetch, build and verification. Only fetch and install for astronomical can use HTTPS. If all files already verify they run offline. Network failures retry up to three attempts from byte zero. Redirects are rejected. On server changes verify the official source independently and retain the original pins. Never replace a hash just to accept an unexpected file. Status is informational. Verify exits nonzero on failure. Build and verify also support standard.

## Storage and integrity

The per-workspace assets/downloads folder holds exact source bytes. generated holds immutable recipe directories with moon.bin, stars.bin and provenance.json. Keep the downloads for offline verification. The SHA-256-keyed folder includes source and output hashes, recipe, converter fingerprints, Python, NumPy, Pillow and relevant FFmpeg version. Compare [the manifest](../assets/manifests/astronomical-v1.json). Pin a new version and test its results when changing dependencies or recipes. FFmpeg must expose gbrpf16le. The render signature includes actual texture bytes. Legacy custom maps retain cache/textures.

Allow at least 300 MB of free workspace storage for the optional pack alone. Source bytes total 135,643,143. Each complete pair of converted textures takes 100,663,296 bytes without mipmaps. Preparations check free space before new transfer or conversion. Only validated temporary files are committed with atomic replacements. The last successful provenance record is required. Incomplete or corrupted bytes are rejected on the next check. A workspace lock serializes CLI writes. The scope is local files on a trusted writable volume. Keep your own input directory separate from managed caches.

See tests/unit/test_assets.py for offline fixtures. Run tests/integration/assets.py --from DIR with a local source directory for a real build, corruption and repair. Use --online instead only for an explicit network test. Neither source directory nor generated textures belong in a release archive.

## Custom texture interface


To use your own compatible maps, add the following object at project level. Both keys are optional. Supply individual images at exactly 4096 × 2048. Keep files under a private workspace. Run prepare again. The converter records input and output hashes alongside the binary caches. A bad image size fails before rendering.

```json
{"textures":{"moon":"maps/packed.png","stars":"maps/galactic.exr"}}
```

The packed moon is RGBA8 sRGB with encoded luminance and east/north slopes. An ordinary color photograph is incompatible. The galactic atlas is a 4K EXR read as linear RGB half floats. The new pack reproduces the binary inputs from public sources. See [the numerical recipe](ASTRONOMICAL_SOURCES.md).
