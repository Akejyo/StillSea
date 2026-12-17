"""Build a sample-accurate timeline from ordinary audio files."""

from stillsea import runtime
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

from stillsea.paths import SCENE as CONFIG
from stillsea.paths import fingerprint, key, read, sha, write

from .envelope import RATE
from .features import features
from .mixing import build_mix


def prepare(spec, base, cache):
    cfg = read(CONFIG / "analysis.json")
    plan = read(CONFIG / "transitions.json")
    version = key(
        cfg,
        fingerprint(Path(__file__).parent, "*.py"),
        np.__version__,
        subprocess.check_output([runtime.tool("ffmpeg"), "-version"]).decode().splitlines()[0],
    )
    rows, gaps, start = [], [], 0
    if not 1 <= len(spec["tracks"]) <= 8:
        raise ValueError("Expected 1 to 8 tracks")
    for idx, row in enumerate(spec["tracks"]):
        if row["id"] not in [f"{i:02}" for i in range(1, 9)]:
            raise ValueError("Track id must be 01 to 08")
        p = (base / row["file"]).resolve()
        if p.suffix.lower() not in {".wav", ".flac", ".mp3", ".m4a", ".ogg"}:
            raise ValueError(p.suffix)
        stem = key(sha(p), version)
        wav, raw = [cache / (stem + ext) for ext in (".wav", ".raw")]
        if not wav.exists() or not raw.exists():
            for path, opts in [(wav, ["-c:a", "pcm_s16le"]), (raw, ["-f", "f32le"])]:
                tmp = path.with_stem(stem + ".part")
                subprocess.run(
                    [
                        runtime.tool("ffmpeg"),
                        "-y",
                        "-v",
                        "error",
                        "-xerror",
                        "-nostdin",
                        "-i",
                        p,
                        "-map",
                        "0:a:0",
                        "-vn",
                        "-ar",
                        str(RATE),
                        "-ac",
                        "2",
                        *opts,
                        tmp,
                    ],
                    check=True,
                )
                tmp.replace(path)
        with wave.open(str(wav)) as f:
            count = f.getnframes()
        if raw.stat().st_size != count * 8 or count < RATE:
            raise ValueError("Invalid PCM or track shorter than 1 second")
        item = dict(artist="", album="")
        item.update(row)
        item.update(
            start=start / RATE, source=str(p), key=stem, wav=str(wav), raw=str(raw), analysis=stem + ".npz"
        )
        if row.get("cover"):
            item["cover"] = str((base / row["cover"]).resolve())
        if any(r["id"] == row["id"] for r in rows):
            raise ValueError("Duplicate track id")
        end = start + count
        gap = 0
        if idx + 1 < len(spec["tracks"]):
            target = spec["tracks"][idx + 1]["id"]
            tag = row["id"] + "-" + target
            section = {**plan["default"], **plan["joins"].get(tag, {})}
            gap = round(section["gap"] * RATE)
            if gap < 0:
                raise ValueError(tag)
            gaps.append(
                dict(
                    id=tag,
                    start_sample=end,
                    end_sample=end + gap,
                    start=end / RATE,
                    end=(end + gap) / RATE,
                    center=(end + gap * 0.5) / RATE,
                    seconds=gap / RATE,
                )
            )
        fades = [float(row.get(k, 0)) for k in ("fade_in", "fade_out")]
        if min(fades) < 0 or sum(fades) > count / RATE:
            raise ValueError("fades " + row["id"])
        item.update(
            samples=count,
            seconds=count / RATE,
            start_sample=start,
            end_sample=end,
            end=end / RATE,
            gap_samples=gap,
            fade_in=fades[0],
            fade_out=fades[1],
        )
        print(
            row["id"],
            row["title"],
            round(start / RATE, 4),
            round(end / RATE, 4),
            gap / RATE,
            "s gap",
            flush=True,
        )
        rows.append(item)
        start = end + gap
    if not rows:
        raise ValueError("empty playlist")
    settings = {"trim_db": float(spec.get("trim_db", -2.5))}
    name = "mix-" + key(rows, settings) + ".wav"
    if not (cache / name).exists():
        build_mix(cache / name, rows, settings)
    with wave.open(str(cache / name)) as w:
        if w.getnframes() != start:
            raise ValueError("Mismatch in mixed sample count")
    for r in rows:
        path = cache / r["analysis"]
        if path.exists():
            continue
        values = features(Path(r["wav"]))
        n = len(values["curves"])
        values["future"] = np.minimum(
            np.arange(n, dtype="i")[:, None] + np.rint(np.array(cfg["lookahead_ms"]) * 0.1).astype("i"),
            n - 1,
        )
        tmp = path.with_suffix(".%d.npz" % os.getpid())
        np.savez_compressed(tmp, **values)
        tmp.replace(path)
    info = dict(rows=rows, total=start / RATE, mix=name, gaps=gaps, settings=cfg, version=version)
    write(cache / "index.json", info)
    return info
