"""Prepare editable input. Keep original files, references and user metadata intact."""

from stillsea import runtime
import json
import math
import re
import runpy
import subprocess as sp
from pathlib import Path

from ..configuration import presets, section
from ..paths import ROOT, read, sha, write
from ..project import FORMATS, natural
from .host import Failure, safe


def folder(base, stem):
    for i in range(1, 100000):
        dest = base / (stem if i == 1 else f"{stem}-{i}")
        try:
            dest.mkdir(parents=True)
            return dest
        except FileExistsError:
            continue
    raise Failure("permission")


def demo(paths):
    recipe = ROOT / "examples/minimal/generate.py"
    marker = sha(recipe) + sha(recipe.with_name("project.json"))
    parent = paths.input / "First Light"
    for candidate in sorted(parent.glob("Tides*/project.json")):
        record = candidate.with_name("generated.json")
        try:
            if read(record) == demo_hash(candidate, marker):
                return candidate
        except (ValueError, OSError):
            pass
    target = folder(parent, "Tides")
    runpy.run_path(str(recipe))["generate"](target)
    project = target / "project.json"
    write(
        project,
        dict(
            version=2,
            title="First Light",
            artist="",
            typography=False,
            tracks=[{"file": "Tides.wav", "cover": "Disc.png"}],
            scene="emerald-aurora",
            music_response="subtle",
        ),
    )
    write(target / "generated.json", demo_hash(project, marker))
    return project


def demo_hash(path, marker):
    return [marker, sha(path), sha(path.with_name("Tides.wav")), sha(path.with_name("Disc.png"))]


def absolute_paths(document, base):
    """Make top-level relative references safe to save in another directory."""

    def tracks(obj):
        if "directory" in obj:
            obj["directory"] = str((base / obj["directory"]).resolve())
        for row in obj.get("tracks", []):
            for key in ("file", "cover"):
                if row.get(key):
                    row[key] = str((base / row[key]).resolve())

    for k in ("scene", "direction", "music_response", "playlist", "typography", "output"):
        x = document.get(k)
        if isinstance(x, str) and x.lower().endswith(".json"):
            document[k] = str((base / x).resolve())
    tracks(document)
    if isinstance(document.get("playlist"), dict):
        tracks(document["playlist"])
    for obj in (document, document.get("scene")):
        if isinstance(obj, dict) and "textures" in obj:
            obj["textures"] = {k: str((base / v).resolve()) for k, v in obj["textures"].items()}
    return document


def order(rows, text):
    nums = [int(i) - 1 for i in re.split(r"[ ,，]+", text.strip())]
    if sorted(nums) != list(range(len(rows))):
        raise ValueError("order")
    return [rows[k] for k in nums]


def arrange(ui, rows):
    if len(rows) < 2:
        return rows
    while True:
        reply = ui.ask("order")
        if not reply:
            return rows
        try:
            rows = order(rows, reply)
            for n, row in enumerate(rows, 1):
                print(n, safe(Path(row["file"]).name))
        except ValueError:
            print(ui.t("invalid"))


def input_paths(line):
    single = Path(line.strip('"'))
    if not line:
        return []
    if '"' not in str(single) and single.exists():
        return [single.resolve()]
    return [Path(n.strip('"')).resolve() for n in re.findall(r'"[^"]+"|[^\s"]+', line)]


def collect(ui):
    items = input_paths(ui.ask("source"))
    if len(items) == 1 and items[0].is_file() and items[0].suffix.lower() == ".json":
        return items[0]
    files = []
    for f in items:
        if f.is_dir():
            files.extend(
                p for p in sorted(f.iterdir(), key=natural) if p.is_file() and p.suffix.lower() in FORMATS
            )
        else:
            files.append(f)
    rows = []
    total = 0
    for i, f in enumerate(files, 1):
        print(f"{i}/{len(files)}", safe(f.name), end="  ", flush=True)
        try:
            if not f.is_file() or f.suffix.lower() not in FORMATS:
                raise ValueError
            duration = float(
                sp.check_output(
                    [
                        runtime.tool("ffprobe"),
                        "-v",
                        "error",
                        "-select_streams",
                        "a:0",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "csv=p=0",
                        f,
                    ],
                    stderr=sp.PIPE,
                    timeout=20,
                )
            )
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError
            # Catch corrupt data before the user arranges the playlist.
            ui.run(
                "scan",
                [
                    runtime.tool("ffmpeg"),
                    "-v",
                    "error",
                    "-nostdin",
                    "-xerror",
                    "-i",
                    f,
                    "-map",
                    "0:a:0",
                    "-f",
                    "null",
                    "-",
                ],
            )
        except (ValueError, OSError, sp.SubprocessError, Failure) as e:
            ui.record(repr(e))
            print(ui.t("skip"))
            continue
        rows.append(dict(file=str(f)))
        total += duration
        print(f"#{len(rows)} · {duration:.3f} s")
    if not rows:
        raise Failure("empty")
    print(ui.t("length"), f"{total:.2f} s", ui.t("cover"))
    return dict(version=2, tracks=arrange(ui, rows))


def choice(ui, k, options, default):
    print(ui.t(k), "  ".join(f"{i} {v}" for i, v in enumerate(options, 1)))
    while True:
        reply = ui.ask("select", default)
        if reply in options:
            return reply
        if reply.isdecimal() and 1 <= int(reply) <= len(options):
            return options[int(reply) - 1]
        print(ui.t("invalid"))


def configure(ui, paths, source):
    fresh = isinstance(source, dict)
    doc = source.copy() if fresh else absolute_paths(read(source), source.parent)
    if doc.get("version", 1) != 2:
        path = folder(paths.input / "Projects", "Legacy") / "project.json"
        write(path, doc)
        print(ui.t("legacycopy"), path)
        return path
    if not fresh:
        print(ui.t("copy"))
        if ui.ask("reorder", "n").lower() == "y":
            group = doc
            if "playlist" in doc:
                group = doc["playlist"] = section(
                    doc["playlist"], source.parent, "playlist", [source], []
                )
            if "directory" in group:
                group["tracks"] = [
                    dict(file=str(f))
                    for f in sorted(Path(group.pop("directory")).iterdir(), key=natural)
                    if f.is_file() and f.suffix.lower() in FORMATS
                ]
            for i, row in enumerate(group["tracks"], 1):
                print(i, safe(Path(row["file"]).name))
            group["tracks"] = arrange(ui, group["tracks"])
    keep = ui.t("keep")
    for k, default in [("scene", "emerald-aurora"), ("music_response", "subtle")]:
        opts = presets()[k]
        selected = choice(ui, k, opts if fresh else opts + [keep], default if fresh else keep)
        if selected != keep:
            old = section(doc.get(k, {}), ROOT, k, [], [])
            doc[k] = {**old, "preset": selected} if old else selected
    if doc.get("textures") or section(doc.get("scene", {}), ROOT, "scene", [], []).get("textures"):
        print(ui.t("custom"))
    else:
        pack = choice(
            ui, "pack", ["standard", "astronomical"], doc.get("assets", {}).get("pack", "standard")
        )
        if fresh or pack != doc.get("assets", {}).get("pack", "standard"):
            doc["assets"] = {"pack": pack, "version": "1"}
    typ = section(doc.get("typography", False), ROOT, "typography", [], [])
    enable = choice(ui, "BBCA", ["off", "on"], "on" if typ.get("enabled", True) else "off")
    doc["title"] = ui.ask("title", doc.get("title", "StillSea"))
    previous = typ.get("credit", doc.get("artist", "" if fresh else "Independent"))
    name = ui.ask("credit", previous)
    author = "" if name == "-" else name
    if fresh or author != previous:
        doc["artist"] = author
    edit_credit = "credit" in typ and author != previous
    if fresh or edit_credit or (enable == "on") != typ.get("enabled", True):
        if edit_credit:
            typ.pop("credit", None)
        typ["enabled"] = enable == "on"
        doc["typography"] = typ
    path = folder(paths.input / "Projects", "Film") / "project.json"
    with path.open("x", encoding="utf8") as fp:
        json.dump(doc, fp, ensure_ascii=False, indent=2)
    return path


def sample(info, still=False, custom=None):
    from ..preview import selection
    result = selection(info,still,custom)
    return result["first"]/24, result["frames"]/24
