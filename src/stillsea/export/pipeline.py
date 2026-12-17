"""Range-safe export of frame packets and recoverable video parts."""

from stillsea import runtime
import subprocess as sp
from pathlib import Path

from stillsea.paths import ROOT, SCENE, SHADERS, fingerprint, key, read, sha, write

from ..assets.cache import bind
from ..audio.prepare import prepare
from ..timeline.score import Score
from ..timeline.timeline import Timeline
from ..typography.layers import generate
from .encode import FPS, C, command, probe, render, verify_video
from .mux import mux


def setup(paths, project, width):
    import time

    from ..audio.playlist import playlist
    from ..project import load

    begin = time.perf_counter()
    spec = load(project)
    v2 = spec.get("version") == 2
    cfg = dict(
        C,
        title=spec["title"],
        artist=spec["artist"],
        subtitle=spec.get("subtitle", ""),
        ending=spec.get("ending", ""),
        translation=spec.get("translation", ""),
        typography=spec.get("typography", True),
    )
    if not v2 and not cfg["artist"].strip():
        raise ValueError("Supply a credit in artist")
    if v2:
        pages = (len(spec["tracks"]) + 7) // 8 if spec["playlist_page"] else 0
        cfg.update(v2=True, pages=pages, intro=19 + 21 * pages)
    if not cfg["typography"]:
        cfg.update(intro=0, outro=0)
    elif not v2 and (
        not all(cfg[k] for k in ("title", "ending", "subtitle"))
        or any(not r.get("artist") or not r.get("cover") for r in spec["tracks"])
    ):
        raise ValueError("BBCA needs work title, subtitle, ending and track artist/cover")
    if v2:
        spec["_padding"] = cfg["intro"] + cfg["outro"]
        info = playlist(spec, project.parent, paths.cache)
    else:
        info = prepare(spec, project.parent, paths.cache)
    audio = time.perf_counter() - begin
    paths.asset_pack = bind(paths, spec, project.parent)
    q = Timeline(info, paths.cache)
    if v2:
        from ..director import Director

        q.director = Director(q, spec["_controls"])
        info["controls"] = spec["_controls"]
        info["resolved"] = q.director.direction.resolved
        write(paths.cache / "index.json", info)
        for r in q.rows:
            r["bright"] = q.director.state(r["start"])["atmosphere.dawn"] > 0.24
    dest = paths.layers / str(width)
    t = time.perf_counter()
    plates = generate(dest, width, q.rows, cfg)
    timings = {
        "audio_s": audio,
        "layers_s": time.perf_counter() - t,
        "pack_bytes": (dest / "plates.bin").stat().st_size,
    }
    write(paths.logs / "prepare.json", timings)
    s = Score(q, paths, cfg, plates)
    print("Timeline", s.count, "frames", s.count / FPS, "seconds")
    return s, dest / "plates.bin"


def snapshot(paths, score, pack, project, profile):
    files = [
        project,
        *(Path(x) for x in score.q.info.get("controls", {}).get("dependencies", [])),
        pack,
        score.audio,
        paths.exe,
        paths.cache / "index.json",
        *paths.cso.glob("*.cso"),
        *paths.tex.glob("*.bin"),
        *(paths.cache / r["analysis"] for r in score.q.rows),
    ]
    return key(
        profile,
        [(p.name, sha(p)) for p in dict.fromkeys(files)],
        fingerprint(ROOT / "src/stillsea", "*.py"),
        fingerprint(SCENE, "*.json"),
        fingerprint(ROOT / "presets", "*.json"),
        fingerprint(SHADERS, "*"),
        fingerprint(ROOT / "native", "*"),
        sha(ROOT / ("portable.json" if runtime.PORTABLE else "CMakeLists.txt")),
        sp.check_output([runtime.tool("ffmpeg"), "-version"]).decode().splitlines()[0],
    )


def still(score, pack, width, profile, n, dest):
    paths = score.paths
    bits = C["encoders"][profile]["bits"]
    packets = paths.cache / "still.frames"
    score.packets(packets, n, 1)
    raw = sp.check_output(command(paths, packets, pack, width, bits), cwd=SHADERS)
    sp.run(
        [
            runtime.tool("ffmpeg"),
            "-y",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-s",
            f"{width}x{width * 9 // 16}",
            "-pix_fmt",
            "p010le" if bits == 10 else "nv12",
            "-i",
            "pipe:0",
            "-vf",
            "scale=in_range=tv:in_color_matrix=bt709:out_range=pc,format=rgb48le",
            "-frames:v",
            "1",
            dest,
        ],
        input=raw,
        check=True,
    )
    print(dest)


def valid(dest, signature, start, count, width, profile):
    try:
        meta = read(dest.with_suffix(".ok.json"))
        if (meta["signature"], meta["frame"], meta["count"], meta["hash"]) != (
            signature,
            start,
            count,
            sha(dest),
        ):
            return False
        verify_video(probe(dest)["streams"][0], width, profile, count)
        return True
    except (OSError, KeyError, ValueError, AssertionError, sp.CalledProcessError):
        return False


def export(
    score,
    pack,
    project,
    width,
    profile,
    start,
    length,
    seconds,
    dest,
    resume=False,
    stop_after=None,
    selected=None,
):
    paths = score.paths
    signature = snapshot(paths, score, pack, project, profile)
    folder = paths.cache / "segments" / signature
    folder.mkdir(exist_ok=True, parents=True)
    files = []
    from ..progress import Progress

    step = seconds * FPS
    progress = Progress(length, step, dest)
    for n in range(start, start + length, step):
        count = min(step, start + length - n)
        label = f"{profile}-{n:09d}-{count}"
        path = folder / (label + ".mp4")
        files.append(path)
        reuse = resume and valid(path, signature, n, count, width, profile)
        if reuse:
            print("Reusing", label, flush=True)
        else:
            tmp = path.with_suffix(".frames")
            score.packets(tmp, n, count)
            render(paths, label, tmp, pack, width, profile, path, progress)
            write(
                path.with_suffix(".ok.json"),
                dict(signature=signature, frame=n, count=count, hash=sha(path), packets=sha(tmp)),
            )
        progress.finish(count, reuse)
        if stop_after == len(files) and n + count < start + length:
            print("Checkpoint saved. Resume with the same range and profile.")
            return
    if signature != snapshot(paths, score, pack, project, profile):
        raise RuntimeError("Sources changed during export")
    print("Muxing", dest, flush=True)
    score.master()
    if selected and "isolate" in selected:
        from ..preview import isolate

        mux(isolate(score, selected), files, 0, 1, dest, width, profile)
    else:
        mux(score, files, start, length, dest, width, profile)
    print(dest)
