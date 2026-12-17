"""Clone a v2 project and its sections without following unapproved references."""

import copy
import os
from pathlib import Path
from ..project import FORMATS, natural
from ..paths import read, write, sha
from ..configuration import expand
from .schema import validate

SECTIONS = ("scene", "direction", "playlist", "music_response", "typography", "output")


def local(p, roots):
    p = Path(p)
    if not p.is_absolute() or p.drive.startswith("\\") or ":" in str(p)[len(p.drive) :]:
        raise ValueError("Use a local absolute path under an authorized root")
    p = p.resolve()
    if p.drive.startswith("\\") or not any(p.is_relative_to(root) for root in roots):
        raise ValueError("Path outside authorized roots. Check --allow-root")
    return p


def retime(direction, item):
    obj = {"preset": direction} if isinstance(direction, str) else direction
    if "keyframes" not in obj:
        obj["keyframes"] = expand("direction", obj).get("keyframes", [])
    keys = obj["keyframes"]
    wanted = set(item["channels"])
    moved = []
    for cue in keys:
        if cue["at"] == item["from"]:
            values = {k: cue["values"].pop(k) for k in sorted(wanted & cue["values"].keys())}
            if values:
                wanted -= values.keys()
                moved.append({**cue, "at": item["to"], "values": values})
    if wanted or not moved:
        raise ValueError("Cue or channel not found. Check resolved anchors")
    obj["keyframes"] = [c for c in keys if c["values"]] + moved
    return obj


def clone(source, base, dest, roots, changes, previous=None):
    """Keep section links. Canonicalize targets, freeze order, pin original media by content."""
    spec = copy.deepcopy(source)
    if spec.get("version") != 2:
        raise ValueError("Use legacy validate / inspect for v1. Make an explicit v2 copy before editing")
    validate(spec)
    flat = copy.deepcopy(spec)
    links = {}
    media = {}
    rename = changes.get("relink", {})

    def media_file(value, folder, role):
        file = local((folder / rename[role]) if role in rename else folder / value, roots)
        if not file.is_file():
            raise ValueError(f"Missing {role}. Restore file or relink this slot to identical content")
        media[role] = sha(file)
        if role.startswith("audio"):
            for p in sorted(file.parent.iterdir()):
                if p.stem.lower() in ("cover", "folder", "front", "album") and p.suffix.lower() in (
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".webp",
                ):
                    media["sidecar" + role[5:] + "/" + p.name] = sha(local(p, roots))
        try:
            return Path(os.path.relpath(file, dest)).as_posix()
        except ValueError:
            return file.as_posix()

    folders = {}
    for k in SECTIONS:
        folder = base
        seen = set()
        while isinstance(flat.get(k), str) and flat[k].lower().endswith(".json"):
            if previous is not None:
                if flat[k] != k + ".json" or seen:
                    raise ValueError("Unexpected managed section reference")
                file = local(folder / flat[k], [base])
            else:
                file = local(folder / flat[k], roots)
            if file in seen or len(seen) >= 16:
                raise ValueError("Circular or excessively deep section link")
            seen.add(file)
            flat[k] = read(file)
            folder = file.parent
            links[k] = k + ".json"
        folders[k] = folder
    validate(flat)
    playlist = flat.get("playlist", flat)
    folder = folders["playlist"]
    if "directory" in playlist:
        src = local(folder / playlist.pop("directory"), roots)
        playlist["tracks"] = [
            dict(file=str(local(p, roots)))
            for p in sorted(src.iterdir(), key=natural)
            if p.suffix.lower() in FORMATS and local(p, roots).is_file()
        ]
    tracks = playlist["tracks"]
    used = {t["id"].strip() for t in tracks if "id" in t}
    for i, row in enumerate(tracks, 1):
        if "id" not in row:
            name = f"item-{i}"
            while name in used:
                name += "-"
            row["id"] = name
            used.add(name)
        for k, role in [("file", "audio"), ("cover", "cover")]:
            if k in row:
                row[k] = media_file(row[k], folder, role + str(i))
    for obj, folder in [(flat, base), (flat.get("scene"), folders["scene"])]:
        if isinstance(obj, dict):
            for k, v in obj.get("textures", {}).items():
                obj["textures"][k] = media_file(v, folder, k)
    if set(rename) - media.keys() or (previous is not None and previous != media):
        raise ValueError("Media changed. Restore the original sources or import a separate project")
    for k in changes:
        if k not in {"relink", "typography", "retime", "attenuate", "credit"}:
            raise ValueError("Unsupported edit " + k)
    if "typography" in changes or "credit" in changes:
        typ = flat.get("typography", False)
        if type(typ) == bool:
            typ = dict(enabled=typ)
        if "typography" in changes:
            typ["enabled"] = changes["typography"]
        if "credit" in changes:
            typ["credit"] = changes["credit"]
        flat["typography"] = typ
    if "attenuate" in changes:
        flat.setdefault("occurrence_edits", []).append(changes["attenuate"])
    if "retime" in changes:
        flat["direction"] = retime(flat.get("direction", {}), changes["retime"])
    validate(flat)
    for k, name in links.items():
        write(dest / name, flat[k])
        flat[k] = name
    validate(flat)
    write(dest / "project.json", flat)
    return media
