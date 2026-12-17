"""Local, revisioned creation steps. No downloads, build or final export."""

import re
from uuid import uuid4
from pathlib import Path
from ..paths import read, write, sha, ROOT
from ..assets.cache import Cache
from ..assets.manifest import selection
from ..export.pipeline import setup
from ..project import load
from ..rendering.build import ready
from ..inspection import summary
from ..preview import plan
from .sources import clone, local
from .music import collect, prose


def token(x):
    if not isinstance(x, str) or not re.fullmatch("[0-9a-f]{32}", x):
        raise ValueError("Expected generated project or revision ID")
    return x


def files(v):
    return {p.name: sha(p) for p in v.glob("*.json") if p.name != "record.json"}


def describe(paths, v):
    v = local(v, [paths.root])
    rec = read(v / "record.json")
    if files(v) != rec["files"]:
        raise ValueError("Revision files changed. Restore or import separately")
    return dict(id=v.parent.name, revision=v.name, project=str(v / "project.json"), **rec)


def prepare(paths, v, roots, record=None):
    # Recheck authorization and media bytes on every open, even after a move.
    import tempfile

    path = v / "project.json"
    if record:
        with tempfile.TemporaryDirectory(dir=paths.cache) as tmp:
            clone(read(path), v, Path(tmp), roots, {}, record["media"])
    spec = load(path)
    if selection(spec) == "astronomical" and not Cache(paths, "astronomical").status()["valid"]:
        raise ValueError(
            "Astronomical unavailable. Use capabilities to inspect sizes and sources, then obtain consent for local import or installation"
        )
    s, pack = setup(paths, path, 1920)
    return s, pack, spec


def execute(paths, req, base, roots):
    op = req["operation"]
    if op == "capabilities":
        astro = Cache(paths, "astronomical")
        return dict(
            source=str(ROOT),
            ready=ready(paths),
            workspace=str(paths.root),
            astronomical=astro.status(),
            sources=astro.info["files"],
        )
    projects = local(paths.root / "creations", [paths.root])
    if op == "list":
        return [
            dict(id=p.name, **read(p / "head.json"))
            for p in projects.glob("*")
            if (p / "head.json").is_file() and not p.is_symlink()
        ]
    creating = op in ("new", "import", "analyze")
    folder = local(projects / (uuid4().hex if creating else token(req["id"])), [projects])
    head = folder / "head.json"
    active = None if creating else token(read(head)["revision"])
    parent = None if creating else token(req.get("revision", active))
    if not creating:
        v = local(folder / parent, [folder])
        if op == "history":
            return dict(
                current=active,
                versions=[
                    dict(revision=f.parent.name, parent=read(f)["parent"], request=read(f)["request"])
                    for f in folder.glob("*/record.json")
                ],
            )
        record = describe(paths, v)
        if op == "status":
            return dict(
                current=active, **record, reviews=[f.parent.name for f in v.glob("reviews/*/result.json")]
            )
        if op == "locate":
            from .story import locate

            return locate(
                read(local(v / "reviews" / token(req["review"]) / "result.json", [v])), req["seconds"]
            )
        if op in ("undo", "edit") and req.get("expected") != active:
            raise ValueError("Stale or absent expected head. Refresh status and choose a base")
        if op == "undo":
            if active != parent or not record["parent"]:
                raise ValueError("Undo requires current revision with a parent")
            prev = folder / token(record["parent"])
            rec = describe(paths, prev)
            prepare(paths, prev, roots, rec)
            write(head, dict(revision=prev.name))
            return dict(id=folder.name, revision=prev.name, undone=active, files=rec["files"])
        if op in ("review", "plan", "compare"):
            from .story import review, compare

            if op != "plan" and not ready(paths):
                raise ValueError("Renderer not ready. Complete First Run before rendering")

            def open_version(x):
                return prepare(paths, x, roots, describe(paths, x))[:2]

            if op == "compare":
                return compare(v, folder / token(req["against"]), open_version, req)
            s, pack = open_version(v)
            return review(v, s, pack, req, read(v / "music.json"))
        if op != "edit":
            raise ValueError("Unknown operation")
    if op == "new" and "project" in req or op == "import" and "config" in req:
        raise ValueError("Choose exactly one project source")
    if op in ("import", "edit") or (op == "analyze" and "project" in req):
        path = local(base / req["project"], roots) if creating else v / "project.json"
        source, base = read(path), path.parent
    else:
        source = {
            "version": 2,
            "scene": "emerald-aurora",
            "music_response": "subtle",
            "artist": "",
            **req["config"],
        }
    if not creating and ("config" in req or "project" in req):
        raise ValueError("Use changes to edit a revision")
    changes = req.get("changes", {})
    dest = folder / uuid4().hex
    dest.mkdir(parents=True)
    media = clone(source, base, dest, roots, changes, None if creating else record["media"])
    s, pack, spec = prepare(paths, dest, roots)
    info = summary(s, 1920, "compat")
    metrics = collect(s, spec)
    write(dest / "music.json", metrics)
    (dest / "音乐摘要.txt").write_text(prose(metrics), encoding="utf8")
    validation = dict(
        schema="v2",
        frames=s.count,
        film_seconds=s.total,
        asset_pack=s.paths.asset_pack,
        artist=s.cfg["artist"],
        mix=sha(s.audio),
        plates=sha(pack),
        resolved=info["resolved"],
        settings=info["settings"],
        quick=plan(info),
    )
    write(dest / "validation.json", validation)
    notes = dict(
        parent=parent,
        request=req["request"],
        assumptions=req.get("assumptions", []),
        choices=req.get("choices", []),
        changes=changes,
        media=media,
        files=files(dest),
        validation=validation,
    )
    if not creating:
        describe(paths, v)
    if op == "analyze":
        return dict(analysis=str(dest), music=metrics, validation=validation)
    write(dest / "record.json", notes)
    result = describe(paths, dest)
    write(head, dict(revision=dest.name))
    return result
