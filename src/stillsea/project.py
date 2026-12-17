"""Normalize local playlists without assigning meaning to track numbers."""

import math
import re

from .paths import ROOT, read

FORMATS = {".wav", ".mp3", ".flac", ".m4a", ".ogg"}
TRACK = {
    "id",
    "file",
    "title",
    "artist",
    "album",
    "cover",
    "style",
    "gap",
    "fade_in",
    "fade_out",
    "gain_db",
}
FIELDS = {
    "assets",
    "m4a_timing",
    "version",
    "title",
    "artist",
    "subtitle",
    "ending",
    "translation",
    "tracks",
    "directory",
    "typography",
    "playlist_page",
    "trim_db",
    "fade_in",
    "fade_out",
    "gap",
    "style",
    "transition",
    "textures",
}


def check(obj, allowed, path):
    if not isinstance(obj, dict):
        raise ValueError(path + " expected object")
    for k in obj:
        if k not in allowed:
            raise ValueError(path + "." + k + ": unknown field")


def number(v, path, low=0, high=86400):
    if type(v) not in (float, int) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError(f"{path}: expected finite number in [{low},{high}]")
    return v


def string(v, path, empty=False):
    if not isinstance(v, str) or (not empty and not v.strip()) or any(ord(c) < 32 for c in v):
        raise ValueError(path + ": expected single-line text")
    return v.strip()


def natural(f):
    return ([int(p) if p.isdecimal() else p.casefold() for p in re.split(r"(\d+)", f.name)], f.name)


def load(path):
    spec = read(path)
    if (
        not isinstance(spec, dict)
        or type(spec.get("version", 1)) != int
        or spec.get("version", 1) not in (1, 2)
    ):
        raise ValueError("project.version: expected 1 or 2")
    from .assets.manifest import selection

    if spec.get("version", 1) == 1:
        selection(spec)
        return spec
    from .configuration import normalize

    spec, controls = normalize(spec, path)
    selection(spec)
    base = path.parent
    check(spec, FIELDS, "project")
    if ("directory" in spec) == ("tracks" in spec):
        raise ValueError("Specify exactly one of tracks or directory")
    if "directory" in spec:
        folder = base / string(spec["directory"], "directory")
        if not folder.is_dir():
            raise ValueError(f"directory: missing {folder}")
        spec["tracks"] = [
            dict(file=str(p.resolve()))
            for p in sorted(folder.iterdir(), key=natural)
            if p.is_file() and p.suffix.lower() in FORMATS
        ]
    tracks = spec["tracks"]
    if not isinstance(tracks, list) or not tracks:
        raise ValueError("tracks: empty playlist or invalid list")
    for k, default in dict(
        title="StillSea", artist="Independent", subtitle="", ending="", translation=""
    ).items():
        spec[k] = string(spec.get(k, default), k, k in ("artist", "subtitle", "ending", "translation"))
    for k, default in [("typography", False), ("playlist_page", True)]:
        if type(spec.setdefault(k, default)) != bool:
            raise ValueError(k + ": expected boolean")
    for k, n in [("gap", 4), ("fade_in", 0), ("fade_out", 0), ("transition", 45)]:
        number(spec.setdefault(k, n), k, 0.001 if k == "transition" else 0)
    number(spec.setdefault("trim_db", -2.5), "trim_db", -120, 24)
    check(spec.get("textures", {}), {"moon", "stars"}, "textures")
    for k, f in spec.get("textures", {}).items():
        if not (base / string(f, "textures." + k)).is_file():
            raise ValueError("textures." + k + ": missing file")
    if spec.setdefault("m4a_timing", "decoded") not in ("decoded", "packet"):
        raise ValueError("m4a_timing: expected decoded or packet")
    used = set()
    styles = read(ROOT / "presets/styles.json")
    if string(spec.setdefault("style", "deep-night"), "style") not in styles:
        raise ValueError("style: unknown preset")
    for i, r in enumerate(tracks):
        at = f"tracks[{i}]"
        check(r, TRACK, at)
        if "id" in r:
            v = string(r["id"], at + ".id")
            if v in used:
                raise ValueError(at + ".id: duplicate " + v)
            used.add(v)
            r["id"] = v
        for k in ("title", "artist", "album", "cover", "style"):
            if k in r:
                r[k] = string(r[k], at + "." + k, k in ("artist", "album"))
        if r.setdefault("style", spec["style"]) not in styles:
            raise ValueError(at + ".style: unknown preset")
        f = (base / string(r.get("file"), at + ".file")).resolve()
        if f.suffix.lower() not in FORMATS or not f.is_file():
            raise ValueError(f"{at}.file: missing or unsupported audio {f}")
        r["file"] = str(f)
        for k in ("gap", "fade_in", "fade_out"):
            if k in r:
                number(r[k], at + "." + k)
        number(r.setdefault("gain_db", 0), at + ".gain_db", -120, 24)
    for i, r in enumerate(tracks, 1):
        if "id" not in r:
            auto = f"item-{i}"
            while auto in used:
                auto += "-"
            r["id"] = auto
            used.add(auto)
    spec["_controls"] = controls
    return spec
