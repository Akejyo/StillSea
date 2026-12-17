"""The only network source list is a release-pinned local manifest."""

from stillsea.paths import ROOT, read, sha

PACKS = ("standard", "astronomical")
MANIFEST = ROOT / "assets/manifests/astronomical-v1.json"
DIGEST = "08e9f3f34c631e5ffee3df9f1ef6ef147b6b9443734828c878a0136e930a9433"
STANDARD = {
    "moon": {
        "bytes": 33554432,
        "sha256": "54ba66497423015403cbff83a396a5a6ffb87e99e50e4d9a5a172d1ad390a3f4",
        "format": "RGBA8_SRGB",
    },
    "stars": {
        "bytes": 67108864,
        "sha256": "ed04280ccbca2d7a3822e5b1a7dafa346081412ffaca23063ddbf1848e4bbfa8",
        "format": "RGBA16F_LE",
    },
}


def manifest(pack):
    if pack == "standard":
        return dict(pack=pack, version="1", recipe="procedural-481-185", files=[], outputs=STANDARD)
    if pack != "astronomical" or sha(MANIFEST) != DIGEST:
        raise ValueError("Unknown pack or changed astronomical-v1.json. Restore the release manifest.")
    return read(MANIFEST)


def selection(project):
    spec = project.get("assets", {})
    if not isinstance(spec, dict) or set(spec) - {"pack", "version"}:
        raise ValueError("assets: expected only pack and version")
    if spec.get("version", "1") != "1":
        raise ValueError("assets.version: expected string '1'")
    pack = spec.get("pack", "standard")
    if pack not in PACKS:
        raise ValueError("assets.pack: expected standard or astronomical")
    if project.get("textures"):
        if pack == "astronomical":
            raise ValueError("assets.pack: remove custom textures to select astronomical")
        return "custom"
    return pack
