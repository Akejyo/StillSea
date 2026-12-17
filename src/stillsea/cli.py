"""Public command line for a local source checkout."""

import argparse
from pathlib import Path

from .export.pipeline import FPS, C, export, setup, still
from .paths import Paths
from .rendering.build import build, doctor


def main():
    import sys

    # Windows redirected streams may use a legacy ANSI code page.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")

    if not __debug__:
        raise RuntimeError("Verification requires Python without -O")
    parser = argparse.ArgumentParser(prog="stillsea")
    from . import __version__
    parser.add_argument("--version", action="version", version="StillSea v" + __version__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    assets = subs.add_parser("assets", help="Manage local texture packs")
    assets.add_argument(
        "action", choices=["list", "status", "inspect", "fetch", "import", "build", "verify", "install"]
    )
    assets.add_argument("name", nargs="?", choices=["standard", "astronomical"])
    assets.add_argument("--pack", choices=["standard", "astronomical"])
    assets.add_argument("--from", dest="source", type=Path)
    assets.add_argument("--workspace", type=Path)
    assets.add_argument("--json", action="store_true")
    for name in [
        "presets",
        "validate",
        "inspect",
        "storyboard",
        "compare",
        "doctor",
        "build",
        "prepare",
        "frame",
        "preview",
        "render",
        "resume",
    ]:
        sub = subs.add_parser(name)
        sub.add_argument("--workspace", type=Path)
        if name in ("presets", "validate", "inspect", "storyboard", "compare"):
            sub.add_argument("--json", action="store_true")
        if name == "presets":
            continue
        if name == "doctor":
            continue
        if name == "build":
            sub.add_argument("--force", action="store_true")
            continue
        sub.add_argument("--project", type=Path, required=True)
        sub.add_argument(
            "--profile",
            choices=["preview", "final"],
            default=None,
        )
        if name in ("validate", "inspect", "storyboard", "compare"):
            sub.add_argument("--time", type=float, default=0.0)
            if name == "validate":
                sub.add_argument("--details", action="store_true")
            if name != "validate":
                sub.add_argument("--output", type=Path)
            if name == "inspect":
                sub.add_argument("--curves", type=Path)
            continue
        if name == "prepare":
            continue
        sub.add_argument("--output", type=Path)
        sub.add_argument("--new-output", action="store_true")
        if name == "frame":
            sub.add_argument("--time", type=float, default=0)
        else:
            sub.add_argument("--start", type=float, default=None if name == "preview" else 0)
            sub.add_argument("--duration", type=float)
            if name == "preview":
                sub.add_argument("--mode", choices=["quick", "track"])
                sub.add_argument("--track")
                sub.add_argument("--plan", action="store_true")
                sub.add_argument("--json", action="store_true")
            sub.add_argument("--segment-seconds", type=int, default=None)
            sub.add_argument("--stop-after", type=int)
    a = parser.parse_args()
    from . import runtime

    if runtime.PORTABLE and a.cmd == "doctor":
        from .portable import check

        return check(runtime.workspace(a.workspace))
    import contextlib
    import json
    import subprocess

    from .progress import exclusive

    machine = getattr(a, "json", False)
    try:
        paths = Paths(a.workspace)
        with exclusive(paths, getattr(a, "output", None)):
            if getattr(a, "new_output", False) and (
                not a.output or a.output.exists() or a.output.with_suffix(".partial.mp4").exists()
            ):
                raise ValueError("Choose a new output path")
            with contextlib.redirect_stdout(sys.stderr if machine else sys.stdout):
                result = run(a, parser, paths)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, indent=None if machine else 2))
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        AssertionError,
        subprocess.CalledProcessError,
    ) as exc:
        if machine:
            print(json.dumps(dict(valid=False, error=str(exc)), ensure_ascii=False))
        else:
            print("StillSea error:", exc, file=sys.stderr)
        return 2


def run(a, parser, paths):
    if a.cmd == "assets":
        from .assets.cache import command

        return command(a, paths)
    if a.cmd == "doctor":
        return doctor(paths)
    if a.cmd == "build":
        return build(paths, a.force)
    from .configuration import presets
    from .project import load

    if a.cmd == "presets":
        return presets()
    project = a.project.resolve()
    spec = load(project)
    options = spec.get("_controls", {}).get("output", {})
    a.profile = (
        a.profile or options.get("profile") or ("final" if a.cmd in ("render", "resume") else "preview")
    )
    if getattr(a, "segment_seconds", None) is None:
        a.segment_seconds = options.get("segment_seconds", C["segment_seconds"])
    target = C["full" if a.profile == "final" else "review"]
    w, p = target["width"], target["profile"]
    s, pack = setup(paths, project, w)
    if a.cmd in ("validate", "inspect", "storyboard", "compare"):
        from .inspection import inspect

        return inspect(a, s, pack, w, p)
    if a.cmd == "prepare":
        return
    frame = a.cmd == "frame"
    selected = None
    if a.cmd == "preview":
        from .inspection import summary
        from .preview import plan

        mode = a.mode or ("track" if a.track is not None else "absolute")
        start, duration = a.start, a.duration
        if mode == "absolute":
            start = 0 if start is None else start
            duration = 15 if duration is None else duration
        selected = plan(summary(s, w, p), mode, a.track, start, duration)
        if a.plan:
            return selected
        n = selected["first"]
    else:
        n = round((a.time if frame else a.start) * FPS)
    if not 0 <= n < s.count:
        parser.error("Time outside film")
    suffix = ".png" if frame else ".mp4"
    dest = a.output.resolve() if a.output else paths.output / (f"{project.stem}-{a.profile}-{n}" + suffix)
    if dest.suffix.lower() != suffix:
        parser.error("Output extension must be " + suffix)
    dest.parent.mkdir(exist_ok=True, parents=True)
    build(paths)
    if frame:
        return still(s, pack, w, p, n, dest)
    count = (
        selected["frames"]
        if selected
        else (s.count - n if a.duration is None else min(s.count - n, round(a.duration * FPS)))
    )
    if count < 1 or a.segment_seconds < 1 or (a.stop_after is not None and a.stop_after < 1):
        parser.error("Invalid duration or segment count")
    export(
        s,
        pack,
        project,
        w,
        p,
        n,
        count,
        a.segment_seconds,
        dest,
        a.cmd == "resume",
        a.stop_after,
        selected=selected,
    )
    if selected and (a.json or a.mode or a.track):
        return dict(**selected, output=str(dest) if dest.exists() else None)
